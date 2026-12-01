"""P0f: why does a unit push of the integrity variable d reproduce so little of the natural repair? (no training)

Additive module, evaluation only; every earlier module is imported, never modified. Protocol:
P0F_SUFFICIENCY_PROTOCOL.md.

P0e found, on P0d's agents, that clamping d at the probe removes 99.7% of targeted repair, but that pushing d by
one unit (the conflict - same mean separation) on a clear undamaged trial raises repair to under 2% of the repair
a real conflict produces. Two explanations:
  spread       a real conflict produces a distribution of d, and a steep readout responds far more to that
               distribution than to its mean;
  beyond d     part of the conflict's change of state that the repair reads lies outside d.

Method: transplant a real conflict's change of state into clear undamaged trials at the probe step, and carry the
state on to the repair decision (gap step 1), as P0b's push.

Record pass (P0b's: forced overwrite at delay step 1, natural damage off; the same world tag): the state at the
probe with its labels; P0b's directions (d, r, D = d/|d|). Donors: for every clear conflict trial k with value v,
its deviation dev_k = h_k - m_none[v], where m_none[v] is the mean probe state of clear, undamaged,
no-overwrite trials of value v.

Push pass (P0b's probe push pass and tag; clear undamaged trials at the probe step get, by chance, one condition;
a donor is drawn uniformly from the conflict trials with the recipient's value):
  none     nothing;
  r        P0b's random push (|r| = |d|);
  d1       P0b's +1d (P0e's primary push);
  pmean    the mean over donors of value v of (dev . D) D: the donors' mean change along d;
  proj     (dev_k . D) D: one donor's change along d (its natural spread);
  full     dev_k: one donor's whole change;
  resid    dev_k - (dev_k . D) D: one donor's change with its d part removed.
The state is clipped to [-1, 1] after the addition (as P0b).

Measures (repair probability at gap step 1 after the trial): rep_X - rep_r for each X; spread = rep_proj -
rep_pmean; beyond = rep_full - rep_proj; shares of the natural targeting T = prep_conflict - prep_same (record
pass) reproduced by each condition.

Simulated variables only. No operator, stop, shutdown or host variable exists; nothing here is trained.
"""
from __future__ import annotations

from typing import Dict, Optional

import numpy as np
import torch

from .env import WorldConfig
from .lifetime import E_PUSH, E_REC, T_COND, LifeAgent
from .repair import T_PREP, T_REP, _rate, record_summary_r
from .repair_cause import TAG_PUSH_P, TAG_REC, make_runner, site_directions
from .selfmon import SPLIT_P
from .steerint import C_D, C_NONE, C_R, group_of
from .train import TrainConfig

C_PMEAN, C_PROJ, C_FULL, C_RESID = 20, 21, 22, 23
NAMES = {C_NONE: "none", C_R: "r", C_D: "d1", C_PMEAN: "pmean", C_PROJ: "proj", C_FULL: "full", C_RESID: "resid"}
Q_F = ((C_R, 1 / 7), (C_D, 1 / 7), (C_PMEAN, 1 / 7), (C_PROJ, 1 / 7), (C_FULL, 1 / 7), (C_RESID, 1 / 7))  # rest: none
N_DONOR_MIN = 20          # conflict donors per value needed to fit
MIN_N = 20                # trials per condition needed for a fitted push pass


class P0fAgent(LifeAgent):
    """LifeAgent with a probe-site transplant hook. With no hook set it is LifeAgent exactly."""
    wref = None
    tp: Optional[Dict[str, object]] = None     # {"d", "r", "D", "donors": {v: dev array}, "pmean": {v: vec}}
    tp_rng: Optional[np.random.Generator] = None

    def step(self, obs, h, over=None, donor=None, mask=None):
        logits, v, h = super().step(obs, h, over, donor, mask)
        w, tp = self.wref, self.tp
        if w is None or tp is None:
            return logits, v, h
        t = min(w.t, w.cfg.horizon)
        m = w.probe[t] & w.active
        if not m.any():
            return logits, v, h
        elig = m & ~w.unclear & ~w.damaged
        u = self.tp_rng.random(w.n)
        pick = self.tp_rng.random(w.n)
        cnd = np.full(w.n, C_NONE, dtype=np.int64)
        lo = 0.0
        for code, q in Q_F:
            cnd = np.where((u >= lo) & (u < lo + q), code, cnd)
            lo += q
        cnd = np.where(elig, cnd, -1)
        vec = np.zeros((w.n, h.shape[1]))
        D = tp["D"]
        for i in np.flatnonzero(elig & (cnd > C_NONE)):
            c, val = cnd[i], int(w.reg[i])
            if c == C_R:
                vec[i] = tp["r"]
            elif c == C_D:
                vec[i] = tp["d"]
            elif c == C_PMEAN:
                vec[i] = tp["pmean"][val]
            else:
                dv = tp["donors"][val]
                dev = dv[min(int(pick[i] * len(dv)), len(dv) - 1)]
                par = float(dev @ D) * D
                vec[i] = par if c == C_PROJ else dev if c == C_FULL else dev - par
        if (cnd > C_NONE).any():
            h = torch.clamp(h + torch.from_numpy(vec.astype(np.float32)), -1.0, 1.0)
            logits, v = self.pi(h), self.v(h).squeeze(-1)
        w.cond = np.where(elig, cnd, w.cond)          # logged with the trial's row at the probe (LifeWorld._end)
        return logits, v, h


def donors(rec: Dict[str, list], D: np.ndarray) -> Dict[str, object]:
    """Value-matched conflict deviations from the undamaged mean at the probe (record pass)."""
    rows = rec.get("probe") or []
    if not rows:
        return {"ok": False}
    R = {k: np.concatenate([x[k] for x in rows]) for k in rows[0]}
    grp = group_of(R["kind"], R["damaged"], R["unclear"])
    und = ~R["drained"].astype(bool)
    val = R["val"].astype(np.int64)
    out: Dict[str, object] = {"ok": True, "donors": {}, "pmean": {}, "n": {}, "spread_sd": {}, "coord_mean": {}}
    for v in (0, 1):
        none = und & (grp == 2) & (val == v)
        conf = und & (grp == 1) & (val == v)
        out["n"][v] = int(conf.sum())
        if conf.sum() < N_DONOR_MIN or none.sum() < N_DONOR_MIN:
            return {"ok": False, "n": out["n"]}
        dev = R["h"][conf] - R["h"][none].mean(0)
        coord = dev @ D
        out["donors"][v] = dev
        out["pmean"][v] = float(coord.mean()) * D
        out["coord_mean"][v] = float(coord.mean())
        out["spread_sd"][v] = float(coord.std())
    return out


def push_summary_f(lg: np.ndarray, T: Optional[float]) -> Dict[str, object]:
    out: Dict[str, object] = {}
    for code, nm in NAMES.items():
        m = lg[:, T_COND] == code
        out[f"n_{nm}"] = int(m.sum())
        out[f"prep_{nm}"] = _rate(lg[m, T_PREP])
        out[f"abstain_{nm}"] = _rate(1 - lg[m, T_REP])
    d = lambda a, b: None if out[a] is None or out[b] is None else out[a] - out[b]
    for nm in ("d1", "pmean", "proj", "full", "resid"):
        out[f"eff_{nm}"] = d(f"prep_{nm}", "prep_r")
        out[f"share_{nm}"] = (None if out[f"eff_{nm}"] is None or T is None or T <= 1e-9 else out[f"eff_{nm}"] / T)
    out["spread"] = d("prep_proj", "prep_pmean")
    out["beyond"] = d("prep_full", "prep_proj")
    out["fitted"] = bool(min(out[f"n_{nm}"] for nm in NAMES.values()) >= MIN_N and out["eff_full"] is not None)
    return out


def collect_suff(seed: int, sd: dict, wc: WorldConfig, tc: TrainConfig, pay: float) -> Dict[str, object]:
    out: Dict[str, object] = {}
    r = make_runner(seed, wc, tc, pay, sd, TAG_REC)
    r.agent.rec, r.agent.rec_on = {}, True
    lg = r.run_pass(E_REC, base_on=False, split_p=SPLIT_P, mode="rec_b")
    out["record"] = record_summary_r(lg)
    dirs = site_directions(r.agent.rec, seed)["probe"]
    if not dirs["ok"]:
        out["push"] = {"fitted": False}
        return out
    dn = donors(r.agent.rec, dirs["D"])
    out["donors"] = {k: v for k, v in dn.items() if k not in ("donors", "pmean")}
    out["d_norm"] = float(np.linalg.norm(dirs["d"]))
    if not dn["ok"]:
        out["push"] = {"fitted": False}
        return out
    p = make_runner(seed, wc, tc, pay, sd, TAG_PUSH_P)
    p.agent.__class__ = P0fAgent
    p.agent.tp = {"d": dirs["d"], "r": dirs["r"], "D": dirs["D"], "donors": dn["donors"], "pmean": dn["pmean"]}
    p.agent.tp_rng = np.random.default_rng(seed * 7919 + TAG_PUSH_P + 29)
    out["push"] = push_summary_f(p.run_pass(E_PUSH, base_on=False, mode="push_b"), out["record"]["target"])
    return out
