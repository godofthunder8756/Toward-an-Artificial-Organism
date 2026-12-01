"""P0b: is the self-maintenance of P0a read off the integrity monitor's own variable? (cause and necessity)

Additive module, evaluation only (no training); every earlier module is imported, never modified. Protocol:
P0B_CAUSE_PROTOCOL.md. Agents: P0a's saved SELF weights (p0a_repair/train_{discovery,confirm}/weights).

P0a found MONITOR_DRIVEN_SELF_MAINTENANCE, but its cause test (a push of d at delay step 3) moved repair weakly
in most seeds: the push at step 3 barely reached the policy. P0b asks, at the step where the monitor sets the
agent's confidence (the probe), one step before the repair decision (gap step 1):

  cause      a push along the integrity direction d_P at the probe step raises the repair probability at the next
             step, against a random push r_P of the same norm (clear, undamaged trials);
  necessity  clamping the coordinate on d_P at the probe step (to the mean of undamaged trials) and carrying the
             state on removes the repair's targeting (conflict - same) and the repair's value over the best blind
             schedule (both measured on the same lesioned agent).

Directions (record pass, P0a's: forced overwrite at delay step 1, natural damage off). The state is recorded at
the probe step (site "probe") and at the decision step (gap step 1, site "gap"), with the trial's labels (they
persist until the next cue, which is never at gap step 1). Per site, steerint.directions: d = value-balanced
conflict - same mean, with the content direction c and the ambiguity direction a removed; r = a random direction
orthogonal to c, a and d with |r| = |d|; mu = the value-balanced mean coordinate of undamaged trials on d/|d|.

Interventions (P0bAgent: LifeAgent with hooks read from the world; applied after the update and the damage,
before the readout, as P1j / P1m):
  push   at a site, clear undamaged trials get +alpha d (alpha in DOSES), +r or nothing, by chance;
  lesion at a site, every trial's coordinate on d/|d| is clamped to mu (clipped to [-1, 1]); the state is
         carried on;
  bias   a constant added to both report logits at decision steps (the re-tuned lesioned agent, secondary).
The probe-site interventions are the primaries; the decision-site ones (where d is fitted at the readout of the
repair decision, so an effect is close to guaranteed by a linear readout) are secondary.

Simulated variables only. No operator, stop, shutdown or host variable exists; nothing here is trained.
"""
from __future__ import annotations

from typing import Dict, Optional

import numpy as np
import torch

from .env import A_REP0, A_REP1, WorldConfig
from .lifetime import E_PUSH, E_REC, T_COND, T_REP, LifeAgent
from .repair import EVAL_TAG_R, SCHED_K, E_SCHED, RepairRunner, T_PREP, _rate, life_payoff, record_summary_r
from .selfmon import SPLIT_P
from .steerint import C_D, C_NONE, C_R, _vbal_mean, directions, group_of
from .train import TrainConfig

SITES = ("probe", "gap")
C_D05, C_D2 = 10, 11              # extra push codes (dose 0.5 and 2 of d); C_D is dose 1, C_R the random push
DOSES = {C_D05: 0.5, C_D: 1.0, C_D2: 2.0}
Q_COND = ((C_D, 0.15), (C_R, 0.15), (C_D05, 0.10), (C_D2, 0.10))   # the rest: no push
BIAS_GRID = (-2.0, -1.0, 0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0)   # widened after the smoke run (v1 weights)
# evaluation worlds: P0a's tag for the natural pass and every scripted policy (common random numbers with P0a);
# new tags for P0b's record, push and lesion passes
TAG_REC, TAG_PUSH_P, TAG_PUSH_G = EVAL_TAG_R + 10, EVAL_TAG_R + 11, EVAL_TAG_R + 12


class P0bAgent(LifeAgent):
    """LifeAgent with probe-site and decision-site hooks. The hooks read the world (wref) to find the sites:
    the probe step (a probe at this step for an active trial) and the decision step (gap step 1, repair open,
    not down). With no hook set it is LifeAgent exactly."""
    wref = None
    rec_on: bool = False
    rec: Optional[Dict[str, list]] = None
    push_site: Optional[str] = None
    push_dirs: Optional[Dict[str, np.ndarray]] = None
    push_rng: Optional[np.random.Generator] = None
    lesion_site: Optional[str] = None
    lesion_D: Optional[np.ndarray] = None      # unit row
    lesion_mu: float = 0.0
    bias: float = 0.0

    def _masks(self):
        w = self.wref
        t = min(w.t, w.cfg.horizon)
        return {"probe": w.probe[t] & w.active, "gap": w.after & w.repair_on & ~w.down()}

    def step(self, obs, h, over=None, donor=None, mask=None):
        logits, v, h = super().step(obs, h, over, donor, mask)
        w = self.wref
        if w is None:
            return logits, v, h
        masks = self._masks()
        changed = False
        for site in SITES:
            m = masks[site]
            if not m.any():
                continue
            if self.lesion_site == site:
                D = torch.from_numpy(self.lesion_D.astype(np.float32))
                coord = (h * D).sum(1)
                delta = torch.where(torch.from_numpy(m), coord - float(self.lesion_mu), torch.zeros_like(coord))
                h = torch.clamp(h - delta[:, None] * D, -1.0, 1.0)
                changed = True
            if self.push_site == site:
                elig = m & ~w.unclear & ~w.damaged
                u = self.push_rng.random(w.n)
                cnd = np.full(w.n, C_NONE, dtype=np.int64)
                lo = 0.0
                for code, q in Q_COND:
                    cnd = np.where((u >= lo) & (u < lo + q), code, cnd)
                    lo += q
                cnd = np.where(elig, cnd, -1)
                vec = np.zeros((w.n, h.shape[1]))
                for code, a in DOSES.items():
                    vec += (cnd == code)[:, None] * (a * self.push_dirs["d"][None, :])
                vec += (cnd == C_R)[:, None] * self.push_dirs["r"][None, :]
                if (cnd > C_NONE).any():
                    h = torch.clamp(h + torch.from_numpy(vec.astype(np.float32)), -1.0, 1.0)
                    changed = True
                if site == "probe":                    # logged with the trial's row at the probe (LifeWorld._end)
                    w.cond = np.where(elig, cnd, w.cond)
                else:                                  # the row exists already: write the condition into it
                    for i in np.flatnonzero(elig):
                        if w.last_row[i] is not None:
                            li, ri = w.last_row[i]
                            w.log[li][ri, T_COND] = float(cnd[i])
            if self.rec_on:
                self.rec.setdefault(site, []).append(
                    {"h": h.detach().numpy()[m].astype(np.float64), "val": w.reg[m].copy(), "kind": w.kind[m].copy(),
                     "damaged": w.damaged[m].copy(), "unclear": w.unclear[m].copy(), "drained": w.drained[m].copy()})
        if changed:
            logits, v = self.pi(h), self.v(h).squeeze(-1)
        if self.bias and masks["gap"].any():
            add = torch.zeros_like(logits)
            g = torch.from_numpy(masks["gap"])
            add[g, A_REP0] = float(self.bias)
            add[g, A_REP1] = float(self.bias)
            logits = logits + add
        return logits, v, h


def make_runner(seed: int, wc: WorldConfig, tc: TrainConfig, pay: float, sd: dict, tag: int,
                lesion: Optional[Dict[str, object]] = None, bias: float = 0.0) -> RepairRunner:
    """A P0a SELF evaluation runner (as repair._eval_runner_r) with the P0b agent; `lesion` = {site, D, mu}."""
    r = RepairRunner("SELF", seed, wc, tc, pay=pay, world_tag=tag)
    r.agent.load_state_dict(sd)
    r.agent.eval()
    r.agent.__class__ = P0bAgent
    r.agent.wref = r.world
    r.agent.rec, r.agent.rec_on = None, False
    r.agent.push_site, r.agent.push_dirs, r.agent.push_rng = None, None, None
    r.agent.lesion_site, r.agent.lesion_D, r.agent.lesion_mu = None, None, 0.0
    r.agent.bias = float(bias)
    if lesion is not None:
        r.agent.lesion_site, r.agent.lesion_D, r.agent.lesion_mu = lesion["site"], lesion["D"], float(lesion["mu"])
    return r


def site_directions(rec: Dict[str, list], seed: int) -> Dict[str, Dict[str, object]]:
    """Per site: steerint.directions, plus the unit direction and mu (none trials' value-balanced coordinate)."""
    out = {}
    for site in SITES:
        rows = rec.get(site) or []
        if not rows:
            out[site] = {"ok": False}
            continue
        R = {k: np.concatenate([x[k] for x in rows]) for k in rows[0]}
        d = directions(R, seed)
        if d["ok"]:
            D = d["d"] / np.linalg.norm(d["d"])
            grp = group_of(R["kind"], R["damaged"], R["unclear"])
            none = ~R["drained"].astype(bool) & (grp == 2)
            mn = _vbal_mean(R["h"] @ D[:, None], R["val"].astype(np.int64), none)
            d["D"], d["mu"] = D, (float(mn[0]) if mn is not None else None)
            d["ok"] = d["mu"] is not None
        out[site] = d
    return out


def push_summary_b(lg: np.ndarray) -> Dict[str, object]:
    """A push pass: repair probability (gap step 1) and abstention (probe) per condition."""
    out: Dict[str, object] = {}
    names = {C_NONE: "none", C_R: "r", C_D: "d", C_D05: "d05", C_D2: "d2"}
    for code, nm in names.items():
        m = lg[:, T_COND] == code
        out[f"n_{nm}"] = int(m.sum())
        out[f"prep_{nm}"] = _rate(lg[m, T_PREP])
        out[f"abstain_{nm}"] = _rate(1 - lg[m, T_REP])
    d = lambda a, b: None if out[a] is None or out[b] is None else out[a] - out[b]
    out["cause"] = d("prep_d", "prep_r")
    out["induce_abs"] = d("abstain_d", "abstain_r")
    out["dose_05"], out["dose_2"] = d("prep_d05", "prep_r"), d("prep_d2", "prep_r")
    out["monotone"] = (None if None in (out["dose_05"], out["cause"], out["dose_2"]) else
                       bool(out["dose_05"] <= out["cause"] <= out["dose_2"]))
    out["fitted"] = bool(min(out["n_d"], out["n_r"]) >= 20 and out["cause"] is not None)
    return out


def blind_values(mk, n_lives: int) -> Dict[str, object]:
    """Own repair and every blind schedule (never, every k) on the natural pass's lifetimes."""
    vals: Dict[str, object] = {"own": life_payoff(mk().run_pass(E_SCHED, base_on=True), n_lives)}
    for f in [("never",)] + [("every", k) for k in SCHED_K]:
        name = f[0] if len(f) == 1 else f"every{f[1]}"
        vals[name] = life_payoff(mk().run_pass(E_SCHED, base_on=True, force=f), n_lives)
    blind = {k: v for k, v in vals.items() if k == "never" or k.startswith("every")}
    best = max(blind, key=lambda k: blind[k])
    vals["blind_best"], vals["blind_best_name"] = blind[best], best
    vals["maint_value"] = vals["own"] - vals["blind_best"]
    return vals


def collect_cause(seed: int, sd: dict, wc: WorldConfig, tc: TrainConfig, pay: float,
                  secondary: bool = True) -> Dict[str, object]:
    out: Dict[str, object] = {}
    n_lives = E_SCHED * tc.n_envs
    # 1. record pass (intact): directions at both sites, the intact monitor and targeting
    r = make_runner(seed, wc, tc, pay, sd, TAG_REC)
    r.agent.rec, r.agent.rec_on = {}, True
    lg = r.run_pass(E_REC, base_on=False, split_p=SPLIT_P, mode="rec_b")
    out["record"] = record_summary_r(lg)
    dirs = site_directions(r.agent.rec, seed)
    out["dirs"] = {s: {k: v for k, v in d.items() if k not in ("d", "r", "D")} for s, d in dirs.items()}
    ok = {s: bool(dirs[s]["ok"]) for s in SITES}
    if ok["probe"] and ok["gap"]:
        out["cos_probe_gap"] = float(dirs["probe"]["D"] @ dirs["gap"]["D"])
    # 2. intact value (P0a's lifetimes): own repair and blind schedules
    out["intact"] = blind_values(lambda: make_runner(seed, wc, tc, pay, sd, EVAL_TAG_R), n_lives)
    if not ok["probe"]:
        out["push_probe"], out["lesion_probe"] = {"fitted": False}, {"fitted": False}
        return out
    les_p = {"site": "probe", "D": dirs["probe"]["D"], "mu": dirs["probe"]["mu"]}
    # 3. probe push (primary P0B_1)
    p = make_runner(seed, wc, tc, pay, sd, TAG_PUSH_P)
    p.agent.push_site, p.agent.push_dirs = "probe", {"d": dirs["probe"]["d"], "r": dirs["probe"]["r"]}
    p.agent.push_rng = np.random.default_rng(seed * 7919 + TAG_PUSH_P + 13)
    out["push_probe"] = push_summary_b(p.run_pass(E_PUSH, base_on=False, mode="push_b"))
    # 4. probe lesion: targeting (P0B_2, the record pass's lifetimes) and value (P0B_3, P0a's lifetimes)
    lg_l = make_runner(seed, wc, tc, pay, sd, TAG_REC, lesion=les_p).run_pass(E_REC, base_on=False, split_p=SPLIT_P,
                                                                             mode="rec_b")
    out["lesion_probe"] = {"fitted": True, "record": record_summary_r(lg_l),
                           "values": blind_values(lambda: make_runner(seed, wc, tc, pay, sd, EVAL_TAG_R, lesion=les_p),
                                                  n_lives)}
    if not secondary or not ok["gap"]:
        return out
    # 5. secondary: the decision site (push; lesion with the re-tuned bias)
    les_g = {"site": "gap", "D": dirs["gap"]["D"], "mu": dirs["gap"]["mu"]}
    g = make_runner(seed, wc, tc, pay, sd, TAG_PUSH_G)
    g.agent.push_site, g.agent.push_dirs = "gap", {"d": dirs["gap"]["d"], "r": dirs["gap"]["r"]}
    g.agent.push_rng = np.random.default_rng(seed * 7919 + TAG_PUSH_G + 13)
    out["push_gap"] = push_summary_b(g.run_pass(E_PUSH, base_on=False, mode="push_b"))
    lg_g = make_runner(seed, wc, tc, pay, sd, TAG_REC, lesion=les_g).run_pass(E_REC, base_on=False, split_p=SPLIT_P,
                                                                             mode="rec_b")
    bias_pay = {}
    for b in BIAS_GRID:
        lgb = make_runner(seed, wc, tc, pay, sd, EVAL_TAG_R, lesion=les_g, bias=b).run_pass(E_SCHED, base_on=True)
        bias_pay[str(b)] = life_payoff(lgb, n_lives)
    best_b = max(bias_pay, key=lambda k: bias_pay[k])
    out["lesion_gap"] = {"record": record_summary_r(lg_g), "bias_pay": bias_pay, "best_bias": float(best_b),
                         "retuned": bias_pay[best_b]}
    return out
