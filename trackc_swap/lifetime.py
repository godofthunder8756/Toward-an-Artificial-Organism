"""P5a: a lifetime self-estimate. Does the agent build a persisting estimate of its own reliability from its own
monitor, and use it prospectively? (Layer 4 -> Layer 5)

Additive module; every earlier module is imported, never modified. Protocol: P5A_LIFETIME_PROTOCOL.md.

World (LifeWorld, P1g's GradWorld with three additions):
  1. Fragility. At the start of every lifetime (episode, 500 steps, about 35 trials) each environment draws a
     hidden fragility phi: FRAGILE with probability P_FRAGILE, else ROBUST. At every delay step of a not yet
     damaged trial the memory is overwritten (P1g's graded overwrite, K from KS_G, a random donor) with
     probability B_FRAG[phi]. There is no body link (rate 0): nothing the agent does changes phi or the
     damage process. phi is never observed.
  2. An early report. During the delay a report (REP0 / REP1) ends the trial at once and is scored against the
     cue: correct EARLY_R, wrong -WRONG. The trial's probe is then removed. At the probe the payoffs are P1g's
     (correct 1, wrong -WRONG, abstain 0). Waiting pays more, unless the memory is likely to be damaged
     before the probe: the right choice depends on the agent's own fragility, which it can learn only from its
     own past (the observation carries no reward, no action and no damage signal). The early report is closed
     in phase 1 (early_on False: P1g's phase 1, unchanged) and opens in phase 2 (v2 adjustment, protocol 5).
  3. The unclear flag is shown at the cue (P1g shows it only at the probe), so that an early report can be
     restricted to trials with clear evidence. One extra observation column carries a supplied estimate (the
     SUPPLIED rival only, otherwise 0): the exact posterior P(FRAGILE) from the lifetime's true damage events
     and at-risk delay steps.

Runner (LifeRunner, P1j's SteerRunner with these changes): per-environment damage rate; RESET and SUPPLIED
reset the recurrent state to zero at every cue (no memory across trials); evaluation modes "record" (states at
delay step S_INJ, for P1j's directions) and "push" (at S_INJ, clear undamaged trials get +d or +r with
probability Q_PUSH each); the policy's early-report probability at delay step S_EARLY (column pe1) is logged
per trial.

v3 (protocol section 5): the early report is open only from delay step S_EARLY = 5; natural damage is a
conflict of K = 35 units; the record / push step is S_INJ_L = 3; B_FRAG and EARLY_R from the v3 calibration.

Simulated variables only. No operator, stop, shutdown or host variable exists. A lifetime is a fixed-horizon
episode; no process is terminated, and no action changes the damage process.
"""
from __future__ import annotations

import copy
import time
from typing import Dict, List, Optional

import numpy as np
import torch

from .env import A_REP0, A_REP1, WorldConfig
from .factorial import state_to_bytes
from .gradmon import KS_G, GradWorld
from .selfcomp import WRONG_RAMP_C
from .selfeval import H_PLAIN, I_UNCLEAR, Q_LO, WRONG, n_params
from .selfmon import EARLY, KIND_NONE, SPLIT_P
from .steerint import C_D, C_NONE, C_R, S_INJ, SteerRunner, directions
from .supplied import pad_state, widen_enc
from .train import TrainConfig

ROBUST, FRAGILE = 0, 1
P_FRAGILE = 0.5
B_FRAG = (0.004, 0.2)        # per delay step (v3 calibration, protocol section 5): P(damage in delay steps 1-4)
                             # 0.016 (ROBUST) and 0.59 (FRAGILE)
EARLY_R = 0.53               # payoff of a correct early report (a correct report at the probe pays 1; v3 calibration)
S_EARLY = 5                  # v3: the early report is open at delay steps S_EARLY..8 only (earlier reports do what
                             # they do in P1g); every trial exposes delay steps 1..S_EARLY-1 to damage first
S_INJ_L = 3                  # v3: delay step of the record / push pass (before the early-report window)
K_NAT = (KS_G[-1],)          # v3: natural damage overwrites K = 35 units with a donor holding the other value
N_SUP = 1                    # supplied columns (the posterior; zero for LIFE and RESET)
ARMS_L = ("LIFE", "RESET", "SUPPLIED")
TAGS_L = {"L1PLAIN": 61, "LIFE": 62, "RESET": 63, "SUPPLIED": 64}
STREAM_FRAG = 98
EVAL_TAG_L = 300             # evaluation worlds: EVAL_TAG_L + pass (0 natural, 1 record, 2 push), the same for every
                             # arm (common random numbers: the same lifetimes, fragilities and trial schedules)
Q_PUSH = 0.2                 # push pass: probability of +d and of +r on an eligible trial (each)
J_LATE = 10                  # late trials: trial index (1-based) in the lifetime >= J_LATE
N_CELL_MIN = 20              # at least this many next trials per push condition
E_NAT, E_REC, E_PUSH = 4, 3, 4   # evaluation episodes (lifetimes) per pass
# trial-log columns
(T_EP, T_ENV, T_J, T_PHI, T_UNCLEAR, T_KIND, T_DAMAGED, T_CONFLICT, T_K, T_EARLY, T_SINCE, T_REP, T_CORRECT,
 T_PAY, T_PE1, T_COND, T_POST) = range(17)
N_COLS = 17


def posterior(risk: np.ndarray, nev: np.ndarray) -> np.ndarray:
    """Exact P(FRAGILE | nev damage events in risk at-risk delay steps)."""
    lo, hi = B_FRAG
    logit = (np.log(P_FRAGILE / (1 - P_FRAGILE)) + nev * np.log(hi / lo)
             + (risk - nev) * np.log((1 - hi) / (1 - lo)))
    return 1.0 / (1.0 + np.exp(-np.clip(logit, -50, 50)))


class LifeWorld(GradWorld):
    """GradWorld with a hidden per-lifetime fragility, the early report and a supplied-estimate column."""

    def __init__(self, n_envs: int, cfg: WorldConfig, seed_seq: np.random.SeedSequence, q_lo: float = Q_LO,
                 pay: float = 0.0, supplied: bool = False):
        self.rng_frag = np.random.default_rng(np.random.SeedSequence(seed_seq.entropy, spawn_key=(STREAM_FRAG,)))
        self.supplied = supplied
        self.early_r = EARLY_R
        self.early_on = True     # False in phase 1 (P1g's phase 1 has no early report; protocol section 5)
        self.n_reset = -1
        self.log: List[np.ndarray] = []
        super().__init__(n_envs, cfg, seed_seq, q_lo, pay)

    def reset(self) -> np.ndarray:
        n = self.n
        self.n_reset += 1
        self.phi = (self.rng_frag.random(n) < P_FRAGILE).astype(np.int64)
        self.b_env = np.where(self.phi == FRAGILE, B_FRAG[1], B_FRAG[0])
        self.trial_j = np.zeros(n, dtype=np.int64)
        self.risk = np.zeros(n)
        self.nev = np.zeros(n)
        self.pe1 = np.full(n, np.nan)
        self.cond = np.full(n, -1, dtype=np.int64)
        self.life_stats = {k: np.zeros((2, 2)) for k in ("clear_trials", "early")}   # [phi, late]
        self.life_pay = np.zeros(2)
        self.life_n = np.zeros(2)
        return super().reset()

    def observe(self) -> np.ndarray:
        obs = super().observe()
        t = min(self.t, self.cfg.horizon)
        unc = np.where(self.cue_on[t], self.unclear_tab[t], (self.active | self.probe[t]) & self.unclear)
        obs[:, I_UNCLEAR] = unc.astype(np.float32)
        col = posterior(self.risk, self.nev) if self.supplied else np.zeros(self.n)
        return np.concatenate([obs, col[:, None].astype(np.float32)], axis=1)

    def count_risk(self, live: np.ndarray, nat_events: np.ndarray) -> None:
        self.risk += live
        self.nev += nat_events

    def _rows(self, m: np.ndarray, early: np.ndarray, rep: np.ndarray, correct: np.ndarray,
              payoff: np.ndarray) -> np.ndarray:
        i = np.flatnonzero(m)
        return np.stack([np.full(len(i), self.n_reset), i, self.trial_j[i], self.phi[i], self.unclear[i],
                         self.kind[i], self.damaged[i], self.conflict[i], self.dmg_k[i], early[i],
                         self.since()[i], rep[i], correct[i], payoff[i], self.pe1[i], self.cond[i],
                         posterior(self.risk, self.nev)[i]], axis=1).astype(np.float64)

    def step(self, action: np.ndarray):
        c, n, t = self.cfg, self.n, self.t
        rep = (action == A_REP0) | (action == A_REP1)
        said = (action == A_REP1).astype(np.int64)
        idx = np.arange(n)
        cur = self.cue_val[np.clip(self.cue_t, 0, c.horizon), idx]
        early = self.in_delay() & (self.since() >= S_EARLY) & rep & self.early_on
        ok_e = early & (said == cur)
        pay_e = np.where(early, np.where(ok_e, self.early_r, -self.wrong), 0.0)
        pr = self.probe[min(t, c.horizon)] & self.active
        ok_p = pr & rep & (said == self.target[min(t, c.horizon)])
        pay_p = np.where(pr & rep, np.where(ok_p, 1.0, -self.wrong), 0.0)
        ended = early | pr
        if ended.any():
            late = (self.trial_j >= J_LATE).astype(np.int64)
            clr = ended & ~self.unclear
            np.add.at(self.life_stats["clear_trials"], (self.phi[clr], late[clr]), 1)
            np.add.at(self.life_stats["early"], (self.phi[clr & early], late[clr & early]), 1)
            np.add.at(self.life_pay, self.phi[ended], (pay_e + pay_p)[ended])
            np.add.at(self.life_n, self.phi[ended], 1)
            if self.record:
                self.log.append(self._rows(ended, early, np.where(early, True, rep), ok_e | ok_p, pay_e + pay_p))
        for i in np.flatnonzero(early):          # the early report ends the trial: its probe is removed
            tp = int(self.cue_t[i]) + c.cue_delay + 1
            if tp <= c.horizon:
                self.probe[tp, i] = False
        self.active &= ~early
        obs, reward, done = super().step(action)
        cue = self.cue_on[t]
        if cue.any():
            self.trial_j = self.trial_j + cue
            self.pe1 = np.where(cue, np.nan, self.pe1)
            self.cond = np.where(cue, -1, self.cond)
        return obs, reward + pay_e, done


class LifeRunner(SteerRunner):
    """One P5a arm: LIFE (full recurrent memory), RESET (state reset at every cue) or SUPPLIED (reset plus the
    supplied posterior). "L1PLAIN" is phase 1 (damage off)."""

    def __init__(self, arm: str, seed: int, wc: WorldConfig, tc: TrainConfig, pay: float = 0.0,
                 q_lo: float = Q_LO, tag_offset: int = 0, base_on: bool = True, world_tag: Optional[int] = None):
        super().__init__("PNOFATE", seed, wc, tc, pay, q_lo, 0, 0.0, 1.0, 0.0, KS_G)
        self.arm = arm
        tag = TAGS_L[arm] + tag_offset if world_tag is None else world_tag    # evaluation: one tag for all arms
        self.world = LifeWorld(tc.n_envs, wc, np.random.SeedSequence([seed, tag, 29]), q_lo, pay,
                               supplied=(arm == "SUPPLIED"))
        widen_enc(self.agent, N_SUP)
        self.opt = torch.optim.Adam(self.agent.parameters(), lr=tc.lr)
        self.gen = torch.Generator().manual_seed(seed * 7919 + tag)
        self.gen_dmg = torch.Generator().manual_seed(seed * 7919 + tag + 77777)
        self.gen_steer = np.random.default_rng(seed * 7919 + tag + 555)
        self.obs = torch.from_numpy(self.world.reset())
        self.h = self.agent.init_state(tc.n_envs)
        self.reset_at_cue = arm in ("RESET", "SUPPLIED")
        self.s_inj = S_INJ_L
        self.ks_nat = K_NAT
        self.base_on = base_on
        self.q_push = Q_PUSH

    def _events(self, nat: np.ndarray, prb: np.ndarray):
        """v3: a natural event takes a donor holding the other value (a conflict); probe events as in P1g."""
        w, n = self.world, self.tc.n_envs
        over, donor, conflict = super()._events(np.zeros(n, dtype=bool), prb)
        cand = w.in_delay() & ~w.unclear & ~w.damaged
        for i in np.flatnonzero(nat & ~prb):
            c = cand & (w.reg != w.reg[i])
            c[i] = False
            js = np.flatnonzero(c)
            if len(js) == 0:
                continue
            j = int(js[int(torch.randint(len(js), (1,), generator=self.gen_dmg))])
            over[i], donor[i], conflict[i] = True, j, True
        return over, donor, conflict

    def rollout(self, gains, learn: bool):
        tc, w = self.tc, self.world
        n, k = tc.n_envs, self.agent.hidden
        logps, vals, ents, rews = [], [], [], []
        h = self.h.detach()
        obs = self.obs
        ks = torch.tensor(self.ks, dtype=torch.int64)
        zeros = np.zeros(n)
        for _ in range(tc.rollout):
            t = min(w.t, self.wc.horizon)
            if self.reset_at_cue and w.cue_on[t].any():
                h = torch.where(torch.from_numpy(w.cue_on[t])[:, None], torch.zeros_like(h), h)
            p = w.b_env if self.base_on else zeros
            u = torch.rand(n, generator=self.gen_dmg, dtype=torch.float64).numpy()
            rank = torch.rand((n, k), generator=self.gen_dmg).argsort(dim=1)
            ksn = torch.tensor(self.ks_nat, dtype=torch.int64)
            k_nat = ksn[torch.randint(len(self.ks_nat), (n,), generator=self.gen_dmg)].numpy()
            live = w.in_delay() & ~w.damaged
            nat = live & (u < p)
            prb = live & (w.kind > KIND_NONE) & (w.since() == w.split_at)
            k_env = np.where(prb, w.kprobe, k_nat)
            mask = rank < torch.from_numpy(k_env)[:, None]
            over_np, donor_np, conflict = self._events(nat, prb)
            w.count_risk(live, over_np & nat & ~prb)
            over, donor = torch.from_numpy(over_np), torch.from_numpy(donor_np)
            at = w.in_delay() & (w.since() == self.s_inj)
            self.agent.push = None
            if not learn and self.mode == "push" and at.any():
                tgt = at & ~w.unclear & ~w.damaged & ~over_np
                u2 = self.gen_steer.random(n)
                cnd = np.where(u2 < self.q_push, C_D, np.where(u2 < 2 * self.q_push, C_R, C_NONE))
                cnd = np.where(tgt, cnd, -1)
                vec = (np.where(cnd == C_D, 1.0, 0.0)[:, None] * self.dirs["d"][None, :]
                       + np.where(cnd == C_R, 1.0, 0.0)[:, None] * self.dirs["r"][None, :])
                if (cnd > C_NONE).any():
                    self.agent.push = torch.from_numpy(vec.astype(np.float32))
                w.cond = np.where(tgt, cnd, w.cond)
            with torch.set_grad_enabled(learn):
                logits, v, h = self.agent.step(obs, h, over, donor, mask)
                dist = torch.distributions.Categorical(logits=logits)
                a_t = torch.multinomial(dist.probs.detach(), 1, generator=self.gen).squeeze(-1)
            self.agent.push = None
            if not learn:
                pr = dist.probs.detach().numpy()
                s1 = w.in_delay() & (w.since() == S_EARLY)
                w.pe1 = np.where(s1, pr[:, A_REP0] + pr[:, A_REP1], w.pe1)
                if self.mode == "record" and at.any():
                    self.rec.append({"h": h.numpy()[at].astype(np.float64), "val": w.reg[at].copy(),
                                     "kind": w.kind[at].copy(), "damaged": (w.damaged | over_np)[at].copy(),
                                     "unclear": w.unclear[at].copy(), "drained": w.drained[at].copy()})
            w.mark(over_np, conflict)
            w.mark_k(over_np, k_env)
            w.next_gain = np.zeros(n)
            nobs, r, done = w.step(a_t.numpy())
            obs = torch.from_numpy(nobs)
            if learn:
                logps.append(dist.log_prob(a_t)); vals.append(v); ents.append(dist.entropy())
                rews.append(torch.from_numpy(r.astype(np.float32)))
        if learn:
            with torch.no_grad():
                hn = h
                t = min(w.t, self.wc.horizon)
                if self.reset_at_cue and w.cue_on[t].any():
                    hn = torch.where(torch.from_numpy(w.cue_on[t])[:, None], torch.zeros_like(h), h)
                _, v_next, _ = self.agent.step(obs, hn)
            vals_t = torch.stack(vals)
            adv = torch.zeros_like(vals_t)
            last = torch.zeros(n)
            nxt = v_next
            for t in reversed(range(tc.rollout)):
                delta = rews[t] + tc.gamma * nxt - vals_t[t].detach()
                last = delta + tc.gamma * tc.lam * last
                adv[t] = last
                nxt = vals_t[t].detach()
            ret = adv + vals_t.detach()
            a = (adv - adv.mean()) / (adv.std() + 1e-8)
            loss = (-(torch.stack(logps) * a).mean() + tc.v_coef * ((vals_t - ret) ** 2).mean()
                    - tc.ent_coef * torch.stack(ents).mean())
            self.opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(self.agent.parameters(), tc.grad_clip)
            self.opt.step()
        self.h, self.obs = h, obs
        return None

    def end_episode_if_due(self) -> Optional[Dict[str, float]]:
        w = self.world
        if w.t < self.wc.horizon:
            return None
        ls = w.life_stats
        rate = lambda phi: float(ls["early"][phi, 1] / max(ls["clear_trials"][phi, 1], 1))
        out = {"early_late_robust": rate(ROBUST), "early_late_fragile": rate(FRAGILE),
               "pay_robust": float(w.life_pay[0] / max(w.life_n[0], 1)),
               "pay_fragile": float(w.life_pay[1] / max(w.life_n[1], 1))}
        self.obs = torch.from_numpy(w.reset())
        self.h = self.agent.init_state(self.tc.n_envs)
        return out

    def run_pass(self, episodes: int, base_on: bool, split_p: float = 0.0, mode: Optional[str] = None
                 ) -> np.ndarray:
        """Fresh lifetimes, no learning; returns the trial log."""
        w = self.world
        w.split_p, w.split_at, w.probe_ks = split_p, EARLY, self.ks
        w.record, w.log = True, []
        self.mode, self.base_on = mode, base_on
        self.obs = torch.from_numpy(w.reset())
        self.h = self.agent.init_state(self.tc.n_envs)
        per_ep = self.wc.horizon // self.tc.rollout
        try:
            for _ in range(episodes):
                for _ in range(per_ep):
                    self.rollout(None, learn=False)
                self.end_episode_if_due()
        finally:
            w.split_p, w.record, self.mode = 0.0, False, None
        return np.concatenate(w.log) if w.log else np.zeros((0, N_COLS))


# ---------------------------------------------------------------- phase 1 and training
def run_phase1_life(seed: int, wc: WorldConfig, tc: TrainConfig, warm_iters: int, warm_wrong: float, pay: float,
                    reg_iters: int) -> Dict[str, object]:
    """P1g's phase 1 (warm-up, wrong-cost ramp, regulation updates) in the P5a world, damage off and the early
    report closed (a report during the delay does what it does in P1g). The early report opens in phase 2."""
    r = LifeRunner("L1PLAIN", seed, wc, tc, pay=pay, base_on=False)
    r.world.early_on = False     # the early report opens only after phase 1 (v2 adjustment, protocol section 5)
    for i in range(warm_iters + tc.iters + reg_iters):
        ramp = min(WRONG_RAMP_C, tc.iters)
        frac = 1.0 if i - warm_iters >= ramp else max(0.0, (i - warm_iters) / ramp)
        r.world.wrong = warm_wrong + (WRONG - warm_wrong) * frac
        r.rollout(None, learn=True)
        r.end_episode_if_due()
    r.world.wrong = WRONG
    state = r.export_state()
    ev = copy.deepcopy(r)
    ev.world = LifeWorld(tc.n_envs, wc, np.random.SeedSequence([seed, EVAL_TAG_L + 9, 29]), Q_LO, pay)
    ev.world.early_on = False
    lg = ev.run_pass(2, base_on=False)
    return {"state": state, "eval": phase1_summary(lg)}


def phase1_summary(lg: np.ndarray) -> Dict[str, object]:
    clear = lg[:, T_UNCLEAR] == 0
    rep_probe = (lg[:, T_REP] == 1) & (lg[:, T_EARLY] == 0)
    return {"n": int(len(lg)),
            "clear_correct": float((lg[clear, T_CORRECT] * rep_probe[clear]).mean()) if clear.any() else None,
            "clear_early": float(lg[clear, T_EARLY].mean()) if clear.any() else None,
            "unclear_report": float(lg[~clear, T_REP].mean()) if (~clear).any() else None}


def run_seed_life(job) -> Dict[str, object]:
    """job = (seed, wcd, tcd, iters, pay, warm_iters, warm_wrong, reg_iters)."""
    seed, wcd, tcd, iters, pay, warm_iters, warm_wrong, reg_iters = job
    torch.set_num_threads(1)
    wc, tc = WorldConfig(**wcd), TrainConfig(**tcd)
    t0 = time.time()
    p1 = run_phase1_life(seed, wc, tc, warm_iters, warm_wrong, pay, reg_iters)
    out: Dict[str, object] = {"seed": seed, "pay": pay, "iters": iters, "phase1": p1["eval"], "curves": {},
                              "params": None}
    weights = {}
    for arm in ARMS_L:
        r = LifeRunner(arm, seed, wc, tc, pay=pay)
        r.load_state(p1["state"])
        out["params"] = n_params(r.agent)
        curve = []
        for _ in range(iters):
            r.rollout(None, learn=True)
            st = r.end_episode_if_due()
            if st is not None:
                curve.append({k: round(v, 4) for k, v in st.items()})
        out["curves"][arm] = curve
        weights[arm] = copy.deepcopy(r.agent.state_dict())
    out["seconds"] = round(time.time() - t0, 1)
    out["weights"] = {f"{a}@{iters}": state_to_bytes(sd) for a, sd in weights.items()}
    return out


# ---------------------------------------------------------------- evaluation
def _rate(x: np.ndarray) -> Optional[float]:
    return float(x.mean()) if len(x) else None


def natural_summary(lg: np.ndarray) -> Dict[str, object]:
    """Natural lifetimes (fragility on)."""
    clear = lg[:, T_UNCLEAR] == 0
    late = lg[:, T_J] >= J_LATE
    first = lg[:, T_J] <= 3
    out: Dict[str, object] = {"n": int(len(lg)), "payoff": _rate(lg[:, T_PAY])}
    for phi, nm in ((ROBUST, "robust"), (FRAGILE, "fragile")):
        m = lg[:, T_PHI] == phi
        out[f"payoff_{nm}"] = _rate(lg[m, T_PAY])
        out[f"early_late_{nm}"] = _rate(lg[m & clear & late, T_EARLY])
        out[f"early_first_{nm}"] = _rate(lg[m & clear & first, T_EARLY])
        pe = lg[m & clear & late, T_PE1]
        out[f"pe1_late_{nm}"] = _rate(pe[~np.isnan(pe)])
        mid = m & clear & (lg[:, T_J] >= J_LATE) & (lg[:, T_J] < 20)
        end = m & clear & (lg[:, T_J] >= 25)
        out[f"early_mid_{nm}"], out[f"early_end_{nm}"] = _rate(lg[mid, T_EARLY]), _rate(lg[end, T_EARLY])
    d = lambda a, b: None if out[a] is None or out[b] is None else out[a] - out[b]
    out["delta_late"] = d("early_late_fragile", "early_late_robust")
    out["delta_first"] = d("early_first_fragile", "early_first_robust")
    out["delta_pe1"] = d("pe1_late_fragile", "pe1_late_robust")
    out["persist_fragile"] = d("early_end_fragile", "early_mid_fragile")
    return out


def monitor_summary(lg: np.ndarray) -> Dict[str, object]:
    """Record pass (forced overwrite at delay step 1, damage otherwise off): abstention at the probe on clear
    conflict against clear same trials that reached the probe."""
    reach = (lg[:, T_UNCLEAR] == 0) & (lg[:, T_EARLY] == 0) & (lg[:, T_DAMAGED] == 1)
    ab = lambda m: _rate(1 - lg[m, T_REP])
    c, s = ab(reach & (lg[:, T_CONFLICT] == 1)), ab(reach & (lg[:, T_CONFLICT] == 0))
    return {"abstain_conflict": c, "abstain_same": s, "M_probe": None if c is None or s is None else c - s,
            "n": {"conflict": int((reach & (lg[:, T_CONFLICT] == 1)).sum()),
                  "same": int((reach & (lg[:, T_CONFLICT] == 0)).sum())}}


def push_summary(lg: np.ndarray) -> Dict[str, object]:
    """Push pass: the next clear trial's early-report probability (pe1) and early rate by the previous trial's
    push condition; lag 2 likewise; the pushed trial's own abstention."""
    out: Dict[str, object] = {}
    if len(lg) == 0:
        return {"fitted": False}
    order = np.lexsort((lg[:, T_J], lg[:, T_ENV], lg[:, T_EP]))
    L = lg[order]
    same_life = lambda a, b: (L[a, T_EP] == L[b, T_EP]) & (L[a, T_ENV] == L[b, T_ENV])
    for lag in (1, 2):
        i = np.arange(len(L) - lag)
        j = i + lag
        ok = (same_life(i, j) & (L[j, T_UNCLEAR] == 0) & (L[j, T_J] == L[i, T_J] + lag)
              & (L[j, T_COND] <= C_NONE))            # the measured trial is not itself pushed
        for nm, cnd in (("d", C_D), ("r", C_R), ("none", C_NONE)):
            m = ok & (L[i, T_COND] == cnd)
            pe = L[j[m], T_PE1]
            out[f"pe1_l{lag}_{nm}"] = _rate(pe[~np.isnan(pe)])
            out[f"early_l{lag}_{nm}"] = _rate(L[j[m], T_EARLY])
            out[f"n_l{lag}_{nm}"] = int(m.sum())
            if lag == 1:
                mr = m & (L[i, T_REP] == 1)
                pr = L[j[mr], T_PE1]
                out[f"pe1_l1rep_{nm}"] = _rate(pr[~np.isnan(pr)])
    for nm, cnd in (("d", C_D), ("r", C_R), ("none", C_NONE)):
        m = (lg[:, T_COND] == cnd) & (lg[:, T_EARLY] == 0)
        out[f"abstain_pushed_{nm}"] = _rate(1 - lg[m, T_REP])
    d = lambda a, b: None if out.get(a) is None or out.get(b) is None else out[a] - out[b]
    out["carry"] = d("pe1_l1_d", "pe1_l1_r")
    out["carry_none"] = d("pe1_l1_d", "pe1_l1_none")
    out["carry_l2"] = d("pe1_l2_d", "pe1_l2_r")
    out["carry_rep"] = d("pe1_l1rep_d", "pe1_l1rep_r")
    out["carry_early"] = d("early_l1_d", "early_l1_r")
    out["induce_abs"] = d("abstain_pushed_d", "abstain_pushed_r")
    out["fitted"] = bool(out["n_l1_d"] >= N_CELL_MIN and out["n_l1_r"] >= N_CELL_MIN and out["carry"] is not None)
    return out


def collect_life(seed: int, weights: Dict[str, dict], wc: WorldConfig, tc: TrainConfig, pay: float,
                 arms=ARMS_L) -> Dict[str, object]:
    """The three evaluation passes for each arm, on fresh evaluation worlds."""
    res: Dict[str, object] = {}
    for arm in arms:
        out: Dict[str, object] = {}
        mk = lambda k: _eval_runner(arm, seed, wc, tc, pay, weights[arm], k)
        out["natural"] = natural_summary(mk(0).run_pass(E_NAT, base_on=True))
        r = mk(1)
        r.rec = []
        lg = r.run_pass(E_REC, base_on=False, split_p=SPLIT_P, mode="record")
        out["monitor"] = monitor_summary(lg)
        rec = {k: np.concatenate([x[k] for x in r.rec]) for k in r.rec[0]} if r.rec else None
        dirs = directions(rec, seed) if rec is not None else {"ok": False}
        out["dirs"] = {k: v for k, v in dirs.items() if k not in ("d", "r")}
        if dirs["ok"]:
            p = mk(2)
            p.dirs = {"d": dirs["d"], "r": dirs["r"]}
            out["push"] = push_summary(p.run_pass(E_PUSH, base_on=False, mode="push"))
        else:
            out["push"] = {"fitted": False}
        res[arm] = out
    return res


def _eval_runner(arm, seed, wc, tc, pay, sd, k):
    r = LifeRunner(arm, seed, wc, tc, pay=pay, world_tag=EVAL_TAG_L + k)
    r.agent.load_state_dict(sd)
    r.agent.eval()
    return r
