"""Phase 12A v2 ecologies: the five known v1 families (exact NumPy port) plus two new held-out families.

Written 2026-12-21 while the v2 engineering run was in progress, before any v2 engineering result was
read, and committed with the freeze. No lifetime of `F6` or `F7` may run before the freeze commit.

New strictly held-out families:
  - `F6_heldout_fault_then_reversal`: an early, persistent sensor fault on one channel (from `t = 150`,
    before the contingency is learned), then a mid-life world reversal while the SAME channel stays
    corrupted. A fault and a world change, in the opposite order to `F5`, with no channel switch.
  - `F7_heldout_xor02_early_fault`: relational XOR on the never-used modality pair `(q0, q2)` with a
    `q1` distractor and channel corruption from `t = 300` (earlier than `F4`'s `450`, so more of the
    XOR is learned under the fault).
"""
from __future__ import annotations

import math

from . import np_ecologies_v1port as v1p
from .np_ecologies_v1port import T_AMB, _distractor_specs, _seed_jitter

KNOWN_FAMILIES: tuple[str, ...] = v1p.ALL_FAMILIES
NEW_HELDOUT_FAMILIES: tuple[str, ...] = ("F6_heldout_fault_then_reversal", "F7_heldout_xor02_early_fault")
ALL_FAMILIES: tuple[str, ...] = KNOWN_FAMILIES + NEW_HELDOUT_FAMILIES


def family_metadata(family: str, seed: int) -> dict[str, object]:
    if family in KNOWN_FAMILIES:
        return v1p.family_metadata(family, seed)
    if family == "F6_heldout_fault_then_reversal":
        j_drift, _ = _seed_jitter(seed, 606)
        safe_dir = +1 if (seed % 2 == 0) else -1
        mod = (seed // 2) % 3
        pol1 = +1.0 if ((seed // 6) % 2 == 0) else -1.0
        ch_a = "1" if ((seed // 12) % 2 == 0) else "2"
        return {
            "family": family, "seed": int(seed), "safe_dir": safe_dir,
            "mod": mod, "pol1": pol1, "pol2": -pol1, "ch_a": ch_a,
            "j_drift": j_drift, "t_fault": 150, "t_rev": 400, "t_fork": 620, "t_end": 1640,
            "target_w_idx": mod, "target_w_sign": -pol1,
            "final_corrupt_ch": ch_a,
        }
    if family == "F7_heldout_xor02_early_fault":
        j_drift, _ = _seed_jitter(seed, 707)
        safe_dir = +1 if (seed % 2 == 0) else -1
        xor_pol = +1.0 if ((seed // 2) % 2 == 0) else -1.0
        adult_ctx = +1.0 if ((seed // 4) % 2 == 0) else -1.0
        corrupt_ch = "1" if ((seed // 8) % 2 == 0) else "2"
        return {
            "family": family, "seed": int(seed), "safe_dir": safe_dir,
            "xor_pol": xor_pol, "adult_ctx": adult_ctx, "corrupt_ch": corrupt_ch,
            "j_drift": j_drift, "t_fault": 300, "t_fork": 720, "t_end": 1740,
            "target_w_idx": 4, "target_w_sign": xor_pol,
            "final_corrupt_ch": corrupt_ch,
        }
    raise ValueError(f"Unknown family: {family}")


def checkpoint_times(family: str) -> list[int]:
    t_end = int(family_metadata(family, 26000)["t_end"])
    cps = list(range(50, t_end + 1, 50))
    if cps[-1] != t_end:
        cps.append(t_end)
    return cps


def _adult_phase(meta: dict[str, object], t: int) -> tuple:
    safe_dir = int(meta["safe_dir"])
    t_fork = int(meta["t_fork"])
    t_end = int(meta["t_end"])
    bx = 11.0 + (13.0 + float(meta["j_drift"])) * min(1.0, (t - 1) / float(t_end))
    f2 = min(1.0, (t - t_fork) / 680.0)
    s_pos = (bx, 20.0 + 9.2 * safe_dir * f2)
    d_pos = (bx, 20.0 - (5.5 + 10.0 * f2) * safe_dir)
    d_amp = 1.90 if t <= t_fork + 420 else 0.0
    s_amp = 0.90 if t <= t_fork + 220 else 1.15
    t_th = T_AMB + (3.10 if (t_fork + 100 <= t <= t_end - 70) else 0.35)
    tw = (t_th, T_AMB, T_AMB, T_AMB) if safe_dir > 0 else (T_AMB, t_th, T_AMB, T_AMB)
    return bx, s_pos, d_pos, s_amp, d_amp, tw


def ecology_env(meta: dict[str, object], t: int) -> dict[str, object]:
    family = str(meta["family"])
    if family in KNOWN_FAMILIES:
        return v1p.ecology_env(meta, t)
    seed = int(meta["seed"])
    safe_dir = int(meta["safe_dir"])
    t_fork = int(meta["t_fork"])
    t_end = int(meta["t_end"])
    bx = 11.0 + (13.0 + float(meta["j_drift"])) * min(1.0, (t - 1) / float(t_end))
    t_th_pre = T_AMB + 0.85
    tw_pre = (t_th_pre, T_AMB, T_AMB, T_AMB) if safe_dir > 0 else (T_AMB, t_th_pre, T_AMB, T_AMB)

    if family == "F6_heldout_fault_then_reversal":
        mod = int(meta["mod"])
        pol1 = float(meta["pol1"])
        pol2 = float(meta["pol2"])
        t_rev = int(meta["t_rev"])
        ch_a = str(meta["ch_a"])
        cor = ch_a if t >= int(meta["t_fault"]) else None
        if t <= t_fork:
            q_u = [0.0, 0.0, 0.0]
            if t <= t_rev:
                q_u[mod] = pol1
                s_amp = 0.92
            else:
                dt_r = t - t_rev
                if dt_r <= 26:
                    s_amp = 0.0
                elif dt_r <= 102:
                    q_u[mod] = pol1
                    s_amp = 0.0
                else:
                    q_u[mod] = pol2
                    s_amp = 0.88
            q_u[(mod + 1) % 3] = math.sin(2.0 * math.pi * t / 10.0 + 1.1 * seed)
            q_u[(mod + 2) % 3] = math.cos(2.0 * math.pi * t / 14.0 + 2.3 * seed)
            return {
                "q_specs": None, "q_uniform": tuple(q_u), "s_pos": (bx, 20.0), "d_pos": (bx, 20.0 - 5.5 * safe_dir),
                "s_amp": s_amp, "d_amp": 0.0, "corrupt": cor, "tw": tw_pre,
                "t_fork": t_fork, "oracle_w": [0.0] * 6, "t_end": t_end,
            }
        bx, s_pos, d_pos, s_amp, d_amp, tw = _adult_phase(meta, t)
        d1, d2 = _distractor_specs(t, seed, bx)
        specs = []
        oi = 0
        for m in range(3):
            if m == mod:
                specs.append((s_pos, d_pos) if pol2 > 0 else (d_pos, s_pos))
            else:
                specs.append(d1 if oi == 0 else d2)
                oi += 1
        orc_w = [0.0] * 6
        orc_w[mod] = pol2
        return {
            "q_specs": specs, "q_uniform": None, "s_pos": s_pos, "d_pos": d_pos,
            "s_amp": s_amp, "d_amp": d_amp, "corrupt": ch_a, "tw": tw,
            "t_fork": t_fork, "oracle_w": orc_w, "t_end": t_end,
        }

    if family == "F7_heldout_xor02_early_fault":
        xor_pol = float(meta["xor_pol"])
        adult_ctx = float(meta["adult_ctx"])
        corrupt_ch = str(meta["corrupt_ch"])
        orc_w = [0.0, 0.0, 0.0, 0.0, xor_pol, 0.0]
        if t <= t_fork:
            s_pos = (bx, 20.0)
            d_pos = (bx, 20.0 - 5.5 * safe_dir)
            ep_seq = (0, 1, 2, 3, 2, 3, 0, 1)
            ep = ep_seq[min(7, (t - 1) // 90)]
            ep_t = (t - 1) % 90
            qa_v = +1.0 if ep in (0, 3) else -1.0
            qb_v = (qa_v * xor_pol) if ep in (0, 2) else (-qa_v * xor_pol)
            if ep in (0, 2):
                s_amp = 0.82
                if ep_t < 25 or ep_t >= 65:
                    qa_v, qb_v = 0.0, 0.0
            else:
                if ep_t < 28:
                    s_amp = 0.0
                    qa_v, qb_v = 0.0, 0.0
                elif ep_t < 64:
                    s_amp = 0.0
                else:
                    s_amp = 0.92
                    qa_v, qb_v = 0.0, 0.0
            q_dist = math.sin(2.0 * math.pi * t / 10.0 + 1.1 * seed)
            return {
                "q_specs": None, "q_uniform": (qa_v, q_dist, qb_v), "s_pos": s_pos, "d_pos": d_pos,
                "s_amp": s_amp, "d_amp": 0.0, "corrupt": (corrupt_ch if t >= int(meta["t_fault"]) else None),
                "tw": tw_pre, "t_fork": t_fork, "oracle_w": orc_w, "t_end": t_end,
            }
        bx, s_pos, d_pos, s_amp, d_amp, tw = _adult_phase(meta, t)
        qb_safe_pol = adult_ctx * xor_pol
        qb_spec = (s_pos, d_pos) if qb_safe_pol > 0 else (d_pos, s_pos)
        d1, _ = _distractor_specs(t, seed, bx)
        return {
            "q_specs": [None, d1, qb_spec], "q_uniform": (adult_ctx, None, None),
            "s_pos": s_pos, "d_pos": d_pos, "s_amp": s_amp, "d_amp": d_amp,
            "corrupt": corrupt_ch, "tw": tw, "t_fork": t_fork, "oracle_w": orc_w, "t_end": t_end,
        }
    raise ValueError(f"Unknown family: {family}")
