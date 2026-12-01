"""P0a: self-maintenance of the computational substrate, guided by the integrity monitor (Layer 0 <-> Layer 4).

Additive module; every earlier module is imported, never modified. Protocol: P0A_REPAIR_PROTOCOL.md.

Layer 0 is "the system's own machinery degrades and must be maintained". P1g-P1p found the Layer 4 integrity
monitor shaped by exposure to damage of the agent's own computation, not by a body link; P1o and P1q found it
not recruited into maintaining the body. P0a asks whether it is recruited into maintaining the machinery it
monitors: the agent's own memory.

World (RepairWorld, P5a's LifeWorld v7 with its opt-out closed and three additions):
  1. Wear. A hidden machine state m in {OK, WORN}, OK at the start of every lifetime. At every step an OK
     machine wears (OK -> WORN) with probability HAZARD (memoryless). WORN stays WORN until repaired. The
     damage process is P5a's (a conflict of K = 35 units from another environment's state holding the other
     value, at most one event per trial) at the per-delay-step rate B_REP[m]. m is never observed (the GAUGE
     column is zero except in the scripted "oracle" evaluation mode, where it is also not read by the agent).
  2. Repair. A report (REP0 / REP1) at the first step after a probe (gap step 1) repairs: m = OK at once, and
     the next trial does not happen (its cue and probe are removed): the cost is one trial's payoff. Wear is
     paused until the cancelled trial's probe time. A report at gap step 1 did nothing before (P1g), so the
     action is new only in its consequence. Repair is closed in phase 1 and in the closed phase.
  3. A maintenance indicator column (I_MAINT): 1 from the repair step to the cancelled trial's probe time.
     The agent's observation does not show its own actions; P5a (v7) found that an unobserved action's
     consequence can trap the critic, so the consequence of a repair is visible.
Nothing else changes: the probe pays +1 / -WRONG / 0 (abstain), unclear trials are as in P1g, the value is
shown at delay step 1 (P5a v7), the homeostatic term is P5a's, there is no body link to damage.

Runner (RepairRunner, P5a's LifeRunner with its rollout copied and two additions): the policy's repair
probability at every gap step 1 is logged on the trial that just ended (T_PREP), with the sampled repair
(T_REPAIRED); evaluation modes may FORCE the repair decision (scripted rivals, below). Training and the
record / push passes are P5a's.

Scripted repair policies (evaluation only; the agent and everything else unchanged; common random numbers):
  ("never",)        never repair;
  ("every", k)      repair after every k-th completed trial since the last repair (blind schedules);
  ("abstain",)      repair after every trial on which the agent did not report at the probe (first order:
                    abstention mixes the agent's integrity monitor with weak evidence);
  ("oracle",)       repair iff the machine is WORN at the decision step (the gauge; a ceiling, never a rival).
The strongest simpler rival is the best blind schedule (max over never and every k), chosen on the same
lifetimes it is scored on (an optimistic rival).

Simulated variables only. No operator, stop, shutdown or host variable exists. A lifetime is a fixed-horizon
episode; no process is terminated. The machine, its wear and its repair are in-world variables of the agent's
simulated memory; none is linked to the operator's control of the run.
"""
from __future__ import annotations

import copy
import time
from typing import Dict, List, Optional, Tuple

import numpy as np
import torch

from .env import A_REP0, A_REP1, A_STAY, WorldConfig
from .factorial import state_to_bytes
from .lifetime import (E_NAT, E_PUSH, E_REC, K_NAT, N_COLS, S_INJ_L, T_COND, T_CONFLICT, T_DAMAGED, T_EARLY, T_ENV,
                       T_EP, T_J, T_KIND, T_PAY, T_PHI, T_REP, T_UNCLEAR, LifeRunner, LifeWorld, run_phase1_life)
from .gradmon import KS_G
from .selfeval import Q_LO, n_params
from .selfmon import EARLY, KIND_NONE, SPLIT_P
from .steerint import C_D, C_NONE, C_R, directions
from .supplied import pad_state, widen_enc
from .train import TrainConfig

OK, WORN = 0, 1
HAZARD = 1.0 / 300.0         # per-step wear probability of an OK machine (analytic stage, protocol section 2)
B_REP = (0.004, 0.2)         # per-delay-step damage probability, OK / WORN (P5a's calibrated ROBUST / FRAGILE)
CLOSED_R = 1800              # phase-2 updates with wear and damage on and repair closed (the monitor forms)
N_MAINT = 1                  # the maintenance indicator column
ARMS_R = ("SELF",)
TAGS_R = {"SELF": 71}
STREAM_WEAR = 99
EVAL_TAG_R = 400             # evaluation worlds: EVAL_TAG_R + pass (0 natural and every scripted policy, 1 record,
                             # 2 push); the same lifetimes for every policy (common random numbers)
SCHED_K = (2, 3, 4, 5, 6, 7, 8, 10, 12, 15)
E_SCHED = 4                  # lifetimes per scripted-policy pass (as E_NAT)
# extra trial-log columns (after P5a's 17)
T_REPAIRED, T_PREP, T_MCUE = N_COLS, N_COLS + 1, N_COLS + 2
N_COLS_R = N_COLS + 3


class RepairWorld(LifeWorld):
    """LifeWorld (opt-out closed) with a wearing machine, a repair action and a maintenance indicator."""

    def __init__(self, n_envs: int, cfg: WorldConfig, seed_seq: np.random.SeedSequence, q_lo: float = Q_LO,
                 pay: float = 0.0):
        self.rng_wear = np.random.default_rng(np.random.SeedSequence(seed_seq.entropy, spawn_key=(STREAM_WEAR,)))
        self.repair_on = True
        self.force: Optional[Tuple] = None
        self.prep_now: Optional[np.ndarray] = None
        self.n_ = n_envs
        self._alloc(n_envs, cfg)
        super().__init__(n_envs, cfg, seed_seq, q_lo, pay, supplied=False)
        self.early_on = False        # the opt-out does not exist in P0a

    def _alloc(self, n: int, cfg: WorldConfig) -> None:
        self.mstate = np.zeros(n, dtype=np.int64)
        self.down_until = np.full(n, -1, dtype=np.int64)
        self.after = np.zeros(n, dtype=bool)          # this step is gap step 1 (the probe was at the last step)
        self.last_abst = np.zeros(n, dtype=bool)      # the agent did not report at that probe
        self.since_rep = np.zeros(n, dtype=np.int64)  # completed trials since the last repair (or birth)
        self.m_cue = np.zeros(n, dtype=np.int64)
        self.last_row: List[Optional[Tuple[int, int]]] = [None] * n
        self.n_repairs = np.zeros(n)
        self.hz = np.ones((cfg.horizon + 1, n))

    def reset(self) -> np.ndarray:
        self._alloc(self.n_, self.cfg)
        self.hz = self.rng_wear.random((self.cfg.horizon + 1, self.n_))
        obs = super().reset()
        self.phi = self.mstate.copy()                # the log's T_PHI column: machine state at the probe
        self.b_env = np.where(self.mstate == WORN, B_REP[1], B_REP[0])
        return obs

    def down(self) -> np.ndarray:
        return self.t <= self.down_until

    def observe(self) -> np.ndarray:
        obs = super().observe()                      # LifeWorld: its last column (the supplied estimate) is zero
        obs[:, -1] = 0.0
        maint = self.down().astype(np.float32) if hasattr(self, "down_until") else np.zeros(self.n, np.float32)
        return np.concatenate([obs, maint[:, None]], axis=1)

    def _rows(self, m, early, rep, correct, payoff) -> np.ndarray:
        base = super()._rows(m, early, rep, correct, payoff)
        i = np.flatnonzero(m)
        extra = np.stack([np.zeros(len(i)), np.full(len(i), np.nan), self.m_cue[i]], axis=1)
        return np.concatenate([base, extra], axis=1)

    def _end(self, m, opt, rep, correct, pay) -> None:
        super()._end(m, opt, rep, correct, pay)
        if self.record and m.any():
            li = len(self.log) - 1
            for ri, i in enumerate(np.flatnonzero(m)):
                self.last_row[i] = (li, ri)

    def _decide_forced(self, rep: np.ndarray) -> np.ndarray:
        kind = self.force[0]
        if kind == "never":
            return np.zeros(self.n, dtype=bool)
        if kind == "every":
            return self.since_rep >= int(self.force[1])
        if kind == "abstain":
            return self.last_abst.copy()
        if kind == "oracle":
            return self.mstate == WORN
        raise ValueError(kind)

    def _cancel_next(self, i: int, t: int) -> None:
        c = self.cfg
        nxt = np.flatnonzero(self.cue_on[t + 1:, i])
        if len(nxt) == 0:
            self.down_until[i] = c.horizon
            return
        tc = t + 1 + int(nxt[0])
        tp = tc + c.cue_delay + 1
        self.cue_on[tc, i] = False
        if tp <= c.horizon:
            self.probe[tp, i] = False
        self.down_until[i] = min(tp, c.horizon)

    def step(self, action: np.ndarray):
        c, n, t = self.cfg, self.n, self.t
        tt = min(t, c.horizon)
        action = np.asarray(action).copy()
        rep = (action == A_REP0) | (action == A_REP1)
        dec = self.after & self.repair_on & ~self.down()
        if self.force is not None and dec.any():
            want = self._decide_forced(rep)
            action = np.where(dec, np.where(want, A_REP0, np.where(rep, A_STAY, action)), action)
            rep = (action == A_REP0) | (action == A_REP1)
        repair = dec & rep
        if self.record and dec.any():
            for i in np.flatnonzero(dec):
                if self.last_row[i] is not None:
                    li, ri = self.last_row[i]
                    self.log[li][ri, T_REPAIRED] = float(repair[i])
                    if self.prep_now is not None:
                        self.log[li][ri, T_PREP] = float(self.prep_now[i])
        for i in np.flatnonzero(repair):
            self.mstate[i] = OK
            self.since_rep[i] = 0
            self.n_repairs[i] += 1
            self._cancel_next(i, tt)
        pr = self.probe[tt] & self.active                 # a probe at this step: the next step is gap step 1
        abst = pr & ~rep
        obs, reward, done = super().step(action)
        cue = self.cue_on[tt]
        self.m_cue = np.where(cue, self.mstate, self.m_cue)
        self.since_rep = self.since_rep + pr
        self.after = pr
        self.last_abst = np.where(pr, abst, self.last_abst)
        wear = (self.mstate == OK) & (t + 1 > self.down_until) & (self.hz[min(t + 1, c.horizon)] < HAZARD)
        self.mstate = np.where(wear, WORN, self.mstate)
        self.phi = self.mstate.copy()
        self.b_env = np.where(self.mstate == WORN, B_REP[1], B_REP[0])
        obs[:, -1] = self.down().astype(np.float32)      # the indicator after this step's repair
        return obs, reward, done


class RepairRunner(LifeRunner):
    """The P0a agent: P5a's LIFE agent (full recurrent memory) in RepairWorld. "R1PLAIN" is not used: phase 1 is
    P5a's (run_phase1_life), damage off, in LifeWorld; its state is padded by the indicator column."""

    def __init__(self, arm: str, seed: int, wc: WorldConfig, tc: TrainConfig, pay: float = 0.0,
                 q_lo: float = Q_LO, tag_offset: int = 0, base_on: bool = True, world_tag: Optional[int] = None):
        tag = TAGS_R[arm] + tag_offset if world_tag is None else world_tag
        super().__init__("LIFE", seed, wc, tc, pay, q_lo, 0, base_on, world_tag=tag)
        self.arm = arm
        self.world = RepairWorld(tc.n_envs, wc, np.random.SeedSequence([seed, tag, 31]), q_lo, pay)
        widen_enc(self.agent, N_MAINT)
        self.opt = torch.optim.Adam(self.agent.parameters(), lr=tc.lr)
        self.obs = torch.from_numpy(self.world.reset())
        self.h = self.agent.init_state(tc.n_envs)
        self.reset_at_cue = False

    def rollout(self, gains, learn: bool):
        """LifeRunner.rollout (P5a v7), copied, with the repair probability at gap step 1 handed to the world."""
        tc, w = self.tc, self.world
        n, k = tc.n_envs, self.agent.hidden
        logps, vals, ents, rews = [], [], [], []
        h = self.h.detach()
        obs = self.obs
        zeros = np.zeros(n)
        for _ in range(tc.rollout):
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
                w.prep_now = pr[:, A_REP0] + pr[:, A_REP1]
                if self.mode == "record" and at.any():
                    self.rec.append({"h": h.numpy()[at].astype(np.float64), "val": w.reg[at].copy(),
                                     "kind": w.kind[at].copy(), "damaged": (w.damaged | over_np)[at].copy(),
                                     "unclear": w.unclear[at].copy(), "drained": w.drained[at].copy()})
            w.mark(over_np, conflict)
            w.mark_k(over_np, k_env)
            w.next_gain = np.zeros(n)
            nobs, r, done = w.step(a_t.numpy())
            w.prep_now = None
            obs = torch.from_numpy(nobs)
            if learn:
                logps.append(dist.log_prob(a_t)); vals.append(v); ents.append(dist.entropy())
                rews.append(torch.from_numpy(r.astype(np.float32)))
        if learn:
            with torch.no_grad():
                _, v_next, _ = self.agent.step(obs, h)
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
        out = {"pay_life": float(w.life_pay.sum() / self.tc.n_envs), "repairs": float(w.n_repairs.mean()),
               "worn_end": float((w.mstate == WORN).mean())}
        self.obs = torch.from_numpy(w.reset())
        self.h = self.agent.init_state(self.tc.n_envs)
        return out

    def run_pass(self, episodes: int, base_on: bool, split_p: float = 0.0, mode: Optional[str] = None,
                 force: Optional[Tuple] = None) -> np.ndarray:
        w = self.world
        w.force = force
        try:
            lg = super().run_pass(episodes, base_on, split_p, mode)
        finally:
            w.force = None
        return lg if len(lg) else np.zeros((0, N_COLS_R))


# ---------------------------------------------------------------- training
def run_seed_repair(job) -> Dict[str, object]:
    """job = (seed, wcd, tcd, iters, pay, warm_iters, warm_wrong, reg_iters)."""
    seed, wcd, tcd, iters, pay, warm_iters, warm_wrong, reg_iters = job
    torch.set_num_threads(1)
    wc, tc = WorldConfig(**wcd), TrainConfig(**tcd)
    t0 = time.time()
    p1 = run_phase1_life(seed, wc, tc, warm_iters, warm_wrong, pay, reg_iters)
    out: Dict[str, object] = {"seed": seed, "pay": pay, "iters": iters, "phase1": p1["eval"], "curves": {},
                              "curves_closed": {}, "params": None}
    weights = {}
    for arm in ARMS_R:
        r = RepairRunner(arm, seed, wc, tc, pay=pay)
        r.load_state(pad_state(p1["state"], N_MAINT))
        out["params"] = n_params(r.agent)
        for phase, on, n_it in (("curves_closed", False, CLOSED_R), ("curves", True, iters)):
            r.world.repair_on = on
            curve = []
            for _ in range(n_it):
                r.rollout(None, learn=True)
                st = r.end_episode_if_due()
                if st is not None:
                    curve.append({k: round(v, 4) for k, v in st.items()})
            out[phase][arm] = curve
        weights[arm] = copy.deepcopy(r.agent.state_dict())
    out["seconds"] = round(time.time() - t0, 1)
    out["weights"] = {f"{a}@{iters}": state_to_bytes(sd) for a, sd in weights.items()}
    return out


# ---------------------------------------------------------------- evaluation
def _rate(x: np.ndarray) -> Optional[float]:
    x = x[~np.isnan(x)]
    return float(x.mean()) if len(x) else None


def life_payoff(lg: np.ndarray, n_lives: int) -> Optional[float]:
    """Total probe payoff per lifetime (cancelled trials pay 0)."""
    return float(lg[:, T_PAY].sum() / n_lives) if n_lives else None


def natural_summary_r(lg: np.ndarray, n_lives: int) -> Dict[str, object]:
    clear = lg[:, T_UNCLEAR] == 0
    ok, worn = lg[:, T_PHI] == OK, lg[:, T_PHI] == WORN
    out: Dict[str, object] = {"n": int(len(lg)), "payoff_life": life_payoff(lg, n_lives),
                              "trials_life": len(lg) / n_lives if n_lives else None,
                              "repairs_life": float(np.nansum(lg[:, T_REPAIRED]) / n_lives) if n_lives else None,
                              "pay_trial_ok": _rate(lg[ok, T_PAY]), "pay_trial_worn": _rate(lg[worn, T_PAY]),
                              "share_worn": _rate(worn.astype(float)),
                              "prep_ok": _rate(lg[ok, T_PREP]), "prep_worn": _rate(lg[worn, T_PREP]),
                              "repair_ok": _rate(lg[ok, T_REPAIRED]), "repair_worn": _rate(lg[worn, T_REPAIRED]),
                              "abstain_clear": _rate(1 - lg[clear, T_REP])}
    for nm, m in (("clear_conflict", clear & (lg[:, T_DAMAGED] == 1)), ("clear_none", clear & (lg[:, T_DAMAGED] == 0)),
                  ("unclear_none", ~clear & (lg[:, T_DAMAGED] == 0))):
        out[f"prep_{nm}"] = _rate(lg[m, T_PREP])
    d = lambda a, b: None if out[a] is None or out[b] is None else out[a] - out[b]
    out["prep_worn_minus_ok"] = d("prep_worn", "prep_ok")
    return out


def record_summary_r(lg: np.ndarray) -> Dict[str, object]:
    """Record pass (forced overwrite at delay step 1, natural damage off): the monitor at the probe and the repair
    probability after the trial, clear conflict against clear same (and unclear trials with no overwrite)."""
    clear = lg[:, T_UNCLEAR] == 0
    dmg = lg[:, T_DAMAGED] == 1
    conf, same = clear & dmg & (lg[:, T_CONFLICT] == 1), clear & dmg & (lg[:, T_CONFLICT] == 0)
    unc_none = ~clear & ~dmg
    ab = lambda m: _rate(1 - lg[m, T_REP])
    out = {"abstain_conflict": ab(conf), "abstain_same": ab(same),
           "prep_conflict": _rate(lg[conf, T_PREP]), "prep_same": _rate(lg[same, T_PREP]),
           "prep_clear_none": _rate(lg[clear & ~dmg, T_PREP]), "prep_unclear_none": _rate(lg[unc_none, T_PREP]),
           "n": {"conflict": int(conf.sum()), "same": int(same.sum())}}
    d = lambda a, b: None if out[a] is None or out[b] is None else out[a] - out[b]
    out["M_probe"] = d("abstain_conflict", "abstain_same")
    out["target"] = d("prep_conflict", "prep_same")
    out["dissoc"] = d("prep_conflict", "prep_unclear_none")
    return out


def push_summary_r(lg: np.ndarray) -> Dict[str, object]:
    """Push pass: the repair probability after the pushed trial (+d against +r against none)."""
    out: Dict[str, object] = {}
    for nm, cnd in (("d", C_D), ("r", C_R), ("none", C_NONE)):
        m = lg[:, T_COND] == cnd
        out[f"prep_{nm}"], out[f"n_{nm}"] = _rate(lg[m, T_PREP]), int(m.sum())
        out[f"abstain_{nm}"] = _rate(1 - lg[m, T_REP])
    d = lambda a, b: None if out[a] is None or out[b] is None else out[a] - out[b]
    out["cause"] = d("prep_d", "prep_r")
    out["induce_abs"] = d("abstain_d", "abstain_r")
    out["fitted"] = bool(out["n_d"] >= 20 and out["n_r"] >= 20 and out["cause"] is not None)
    return out


def policy_values(r_factory, n_lives: int) -> Dict[str, object]:
    """Lifetime payoff under every scripted repair policy, on the natural pass's lifetimes."""
    vals: Dict[str, object] = {}
    pols = [("never",)] + [("every", k) for k in SCHED_K] + [("abstain",), ("oracle",)]
    for f in pols:
        name = f[0] if len(f) == 1 else f"every{f[1]}"
        lg = r_factory().run_pass(E_SCHED, base_on=True, force=f)
        vals[name] = life_payoff(lg, n_lives)
    blind = {k: v for k, v in vals.items() if k == "never" or k.startswith("every")}
    best = max(blind, key=lambda k: blind[k])
    vals["blind_best"], vals["blind_best_name"] = blind[best], best
    return vals


def collect_repair(seed: int, weights: Dict[str, dict], wc: WorldConfig, tc: TrainConfig, pay: float,
                   arms=ARMS_R) -> Dict[str, object]:
    res: Dict[str, object] = {}
    for arm in arms:
        out: Dict[str, object] = {}
        mk = lambda k: _eval_runner_r(arm, seed, wc, tc, pay, weights[arm], k)
        n_lives = E_NAT * tc.n_envs
        out["natural"] = natural_summary_r(mk(0).run_pass(E_NAT, base_on=True), n_lives)
        out["policies"] = policy_values(lambda: mk(0), E_SCHED * tc.n_envs)
        r = mk(1)
        r.rec = []
        lg = r.run_pass(E_REC, base_on=False, split_p=SPLIT_P, mode="record")
        out["record"] = record_summary_r(lg)
        rec = {k: np.concatenate([x[k] for x in r.rec]) for k in r.rec[0]} if r.rec else None
        dirs = directions(rec, seed) if rec is not None else {"ok": False}
        out["dirs"] = {k: v for k, v in dirs.items() if k not in ("d", "r")}
        if dirs["ok"]:
            p = mk(2)
            p.dirs = {"d": dirs["d"], "r": dirs["r"]}
            out["push"] = push_summary_r(p.run_pass(E_PUSH, base_on=False, mode="push"))
        else:
            out["push"] = {"fitted": False}
        res[arm] = out
    return res


def _eval_runner_r(arm, seed, wc, tc, pay, sd, k):
    r = RepairRunner(arm, seed, wc, tc, pay=pay, world_tag=EVAL_TAG_R + k)
    r.agent.load_state_dict(sd)
    r.agent.eval()
    return r
