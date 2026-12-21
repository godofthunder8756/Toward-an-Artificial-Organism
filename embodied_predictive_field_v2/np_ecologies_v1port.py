"""NumPy port of the five Phase 12A ecology families (v1 `ecologies.py`, unchanged logic, zero `torch`).

Original v1 docstring follows.

Five embodied ecology families for Phase 12A (`CG-10`).

All five families run the EXACT same frozen organism (`organism.py`) with zero ecology tags
and 100% pure lateral-wall PDE boundary physics (zero bulk toxin injection, zero `bath_open`).

Calibration + Confirmatory families:
  - `F1_bait_trap_corrupt`: 3-modality bait-trap + fast-rotating distractors + oxidative channel corruption
  - `F2_context_xor`: Relational nonlinear context-gated XOR on `(q0, q1)` (exact 0.0 linear marginal correlation)
  - `F3_midlife_reversal`: Asymmetric mid-life contingency reversal (`pol1 -> -pol1`)

Strictly held-out unseen families (NEVER executed during engineering calibration):
  - `F4_heldout_xor_corrupt`: Never-calibrated modality pair `(q1, q2)` XOR + moving `q0` distractor + simultaneous channel corruption
  - `F5_heldout_double_shift`: Simultaneous mid-life first-order contingency reversal + second-order sensory-channel corruption switch
"""
from __future__ import annotations

import math
import numpy as np

T_AMB: float = 0.42

CALIBRATION_FAMILIES: tuple[str, ...] = (
    "F1_bait_trap_corrupt",
    "F2_context_xor",
    "F3_midlife_reversal",
)

HELDOUT_FAMILIES: tuple[str, ...] = (
    "F4_heldout_xor_corrupt",
    "F5_heldout_double_shift",
)

ALL_FAMILIES: tuple[str, ...] = CALIBRATION_FAMILIES + HELDOUT_FAMILIES


def _seed_jitter(seed: int, salt: int) -> tuple[float, int]:
    """Bit-exact NumPy reproduction of v1's torch CPU-generator jitter.

    torch's CPU generator is a standard MT19937 seeded with `init_genrand(seed & 0xffffffff)`.
    `uniform_` on float64 draws `random64() = (u32_a << 32) | u32_b`, keeps the low 53 bits and
    scales by 2**-53; `randint(lo, hi)` with a range below 2**32 draws one u32 and returns
    `u32 % range + lo`. Verified against every archived v1 `t_fork` (see test_phase12a_v2.py).
    """
    bg = np.random.MT19937()
    bg._legacy_seeding(int(seed) * 10007 + salt)
    raw = [int(x) for x in bg.random_raw(3)]
    r64 = (raw[0] << 32) | raw[1]
    x = float(r64 & ((1 << 53) - 1)) * (2.0 ** -53)
    j_drift = x * (0.55 - (-0.55)) + (-0.55)
    j_fork = int(raw[2] % 13) - 6
    return j_drift, j_fork


def _distractor_specs(
    t: int, seed: int, bx: float
) -> tuple[tuple[tuple[float, float], tuple[float, float]], tuple[tuple[float, float], tuple[float, float]]]:
    a1 = 0.095 * t + 1.3 * seed
    a2 = 0.137 * t + 2.7 * seed
    d1 = (
        (bx + 9.0 * math.cos(a1), 20.0 + 9.0 * math.sin(a1)),
        (bx - 9.0 * math.cos(a1), 20.0 - 9.0 * math.sin(a1)),
    )
    d2 = (
        (bx + 9.0 * math.sin(a2), 20.0 - 9.0 * math.cos(a2)),
        (bx - 9.0 * math.sin(a2), 20.0 + 9.0 * math.cos(a2)),
    )
    return d1, d2


def family_metadata(family: str, seed: int) -> dict[str, object]:
    """Deterministic per-seed symmetry metadata for each ecology family."""
    if family == "F1_bait_trap_corrupt":
        j_drift, j_fork = _seed_jitter(seed, 101)
        safe_dir = +1 if (seed % 2 == 0) else -1
        safe_mod = (seed // 2) % 3
        safe_pol = +1.0 if ((seed // 6) % 2 == 0) else -1.0
        corrupt_ch = "1" if ((seed // 12) % 2 == 0) else "2"
        t_fork = 420 + j_fork
        t_end = 1450
        target_w_idx = safe_mod
        target_w_sign = safe_pol
        return {
            "family": family, "seed": int(seed), "safe_dir": safe_dir,
            "safe_mod": safe_mod, "safe_pol": safe_pol, "corrupt_ch": corrupt_ch,
            "j_drift": j_drift, "t_fork": t_fork, "t_end": t_end,
            "target_w_idx": target_w_idx, "target_w_sign": target_w_sign,
            "final_corrupt_ch": corrupt_ch,
        }
    if family == "F2_context_xor":
        j_drift, _ = _seed_jitter(seed, 202)
        safe_dir = +1 if (seed % 2 == 0) else -1
        xor_pol = +1.0 if ((seed // 2) % 2 == 0) else -1.0
        adult_ctx = +1.0 if ((seed // 4) % 2 == 0) else -1.0
        return {
            "family": family, "seed": int(seed), "safe_dir": safe_dir,
            "xor_pol": xor_pol, "adult_ctx": adult_ctx, "corrupt_ch": None,
            "j_drift": j_drift, "t_fork": 720, "t_end": 1740,
            "target_w_idx": 3, "target_w_sign": xor_pol,
            "final_corrupt_ch": None,
        }
    if family == "F3_midlife_reversal":
        j_drift, _ = _seed_jitter(seed, 303)
        safe_dir = +1 if (seed % 2 == 0) else -1
        mod = (seed // 2) % 3
        pol1 = +1.0 if ((seed // 6) % 2 == 0) else -1.0
        pol2 = -pol1
        return {
            "family": family, "seed": int(seed), "safe_dir": safe_dir,
            "mod": mod, "pol1": pol1, "pol2": pol2, "corrupt_ch": None,
            "j_drift": j_drift, "t_rev": 400, "t_fork": 560, "t_end": 1580,
            "target_w_idx": mod, "target_w_sign": pol2,
            "final_corrupt_ch": None,
        }
    if family == "F4_heldout_xor_corrupt":
        j_drift, _ = _seed_jitter(seed, 404)
        safe_dir = +1 if (seed % 2 == 0) else -1
        xor_pol = +1.0 if ((seed // 2) % 2 == 0) else -1.0
        adult_ctx = +1.0 if ((seed // 4) % 2 == 0) else -1.0
        corrupt_ch = "1" if ((seed // 8) % 2 == 0) else "2"
        return {
            "family": family, "seed": int(seed), "safe_dir": safe_dir,
            "xor_pol": xor_pol, "adult_ctx": adult_ctx, "corrupt_ch": corrupt_ch,
            "j_drift": j_drift, "t_fork": 720, "t_end": 1740,
            "target_w_idx": 5, "target_w_sign": xor_pol,
            "final_corrupt_ch": corrupt_ch,
        }
    if family == "F5_heldout_double_shift":
        j_drift, _ = _seed_jitter(seed, 505)
        safe_dir = +1 if (seed % 2 == 0) else -1
        mod = (seed // 2) % 3
        pol1 = +1.0 if ((seed // 6) % 2 == 0) else -1.0
        pol2 = -pol1
        ch_a = "1" if ((seed // 12) % 2 == 0) else "2"
        ch_b = "2" if ch_a == "1" else "1"
        return {
            "family": family, "seed": int(seed), "safe_dir": safe_dir,
            "mod": mod, "pol1": pol1, "pol2": pol2, "ch_a": ch_a, "ch_b": ch_b,
            "j_drift": j_drift, "t_rev": 400, "t_switch": 502, "t_fork": 620, "t_end": 1640,
            "target_w_idx": mod, "target_w_sign": pol2,
            "final_corrupt_ch": ch_b,
        }
    raise ValueError(f"Unknown family: {family}")


def checkpoint_times(family: str) -> list[int]:
    t_end = int(family_metadata(family, 26000)["t_end"])
    cps = list(range(50, t_end + 1, 50))
    if cps[-1] != t_end:
        cps.append(t_end)
    return cps


def ecology_env(meta: dict[str, object], t: int) -> dict[str, object]:
    """Compute pure lateral-wall environment fields at discrete step `t >= 1`."""
    family = str(meta["family"])
    seed = int(meta["seed"])
    safe_dir = int(meta["safe_dir"])
    j_drift = float(meta["j_drift"])
    t_fork = int(meta["t_fork"])
    t_end = int(meta["t_end"])
    bx = 11.0 + (13.0 + j_drift) * min(1.0, (t - 1) / float(t_end))
    t_th_pre = T_AMB + 0.85
    tw_pre = (t_th_pre, T_AMB, T_AMB, T_AMB) if safe_dir > 0 else (T_AMB, t_th_pre, T_AMB, T_AMB)

    if family == "F1_bait_trap_corrupt":
        safe_mod = int(meta["safe_mod"])
        safe_pol = float(meta["safe_pol"])
        corrupt_ch = str(meta["corrupt_ch"])
        if t <= t_fork:
            s_pos = (bx, 20.0)
            d_pos = (bx, 20.0 - 5.5 * safe_dir)
            s_amp, d_amp = 1.12, 0.0
            tw = tw_pre
            cor = corrupt_ch if t >= 240 else None
        else:
            f2 = min(1.0, (t - t_fork) / 680.0)
            s_pos = (bx, 20.0 + 9.2 * safe_dir * f2)
            d_pos = (bx, 20.0 - (5.5 + 10.0 * f2) * safe_dir)
            d_amp = 1.90 if t <= t_fork + 420 else 0.0
            s_amp = 0.90 if t <= t_fork + 220 else 1.15
            t_th = T_AMB + (3.10 if (t_fork + 100 <= t <= t_end - 70) else 0.35)
            tw = (t_th, T_AMB, T_AMB, T_AMB) if safe_dir > 0 else (T_AMB, t_th, T_AMB, T_AMB)
            cor = corrupt_ch
        d1, d2 = _distractor_specs(t, seed, bx)
        specs = []
        oi = 0
        for m in range(3):
            if m == safe_mod:
                specs.append((s_pos, d_pos) if safe_pol > 0 else (d_pos, s_pos))
            else:
                specs.append(d1 if oi == 0 else d2)
                oi += 1
        orc_w = [0.0] * 6
        orc_w[safe_mod] = safe_pol
        return {
            "q_specs": specs, "q_uniform": None, "s_pos": s_pos, "d_pos": d_pos,
            "s_amp": s_amp, "d_amp": d_amp, "corrupt": cor, "tw": tw,
            "t_fork": t_fork, "oracle_w": orc_w, "t_end": t_end,
        }

    if family in ("F2_context_xor", "F4_heldout_xor_corrupt"):
        xor_pol = float(meta["xor_pol"])
        adult_ctx = float(meta["adult_ctx"])
        corrupt_ch = meta["corrupt_ch"]  # None for F2; "1"/"2" for strictly held-out F4!
        is_f4 = (family == "F4_heldout_xor_corrupt")
        if t <= t_fork:
            s_pos = (bx, 20.0)
            d_pos = (bx, 20.0 - 5.5 * safe_dir)
            ep_seq = (0, 1, 2, 3, 2, 3, 0, 1)
            ep_raw = min(7, (t - 1) // 90)
            ep = ep_seq[ep_raw]
            ep_t = (t - 1) % 90
            qa_v = +1.0 if ep in (0, 3) else -1.0
            qb_v = (qa_v * xor_pol) if ep in (0, 2) else (-qa_v * xor_pol)
            is_good = ep in (0, 2)
            if is_good:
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
            if is_f4:
                # Never-calibrated modality pair (q1, q2) XOR with q0 distractor + simultaneous corruption from t>=450!
                q_u = (q_dist, qa_v, qb_v)
                orc_w = [0.0, 0.0, 0.0, 0.0, 0.0, xor_pol]
                cor = corrupt_ch if t >= 450 else None
            else:
                q_u = (qa_v, qb_v, q_dist)
                orc_w = [0.0, 0.0, 0.0, xor_pol, 0.0, 0.0]
                cor = None
            return {
                "q_specs": None, "q_uniform": q_u, "s_pos": s_pos, "d_pos": d_pos,
                "s_amp": s_amp, "d_amp": 0.0, "corrupt": cor, "tw": tw_pre,
                "t_fork": t_fork, "oracle_w": orc_w, "t_end": t_end,
            }
        else:
            f2 = min(1.0, (t - t_fork) / 680.0)
            s_pos = (bx, 20.0 + 9.2 * safe_dir * f2)
            d_pos = (bx, 20.0 - (5.5 + 10.0 * f2) * safe_dir)
            d_amp = 1.90 if t <= t_fork + 420 else 0.0
            s_amp = 0.90 if t <= t_fork + 220 else 1.15
            t_th = T_AMB + (3.10 if (t_fork + 100 <= t <= t_end - 70) else 0.35)
            tw = (t_th, T_AMB, T_AMB, T_AMB) if safe_dir > 0 else (T_AMB, t_th, T_AMB, T_AMB)
            qb_safe_pol = adult_ctx * xor_pol
            qb_spec = (s_pos, d_pos) if qb_safe_pol > 0 else (d_pos, s_pos)
            d1, _ = _distractor_specs(t, seed, bx)
            if is_f4:
                return {
                    "q_specs": [d1, None, qb_spec], "q_uniform": (None, adult_ctx, None),
                    "s_pos": s_pos, "d_pos": d_pos, "s_amp": s_amp, "d_amp": d_amp,
                    "corrupt": corrupt_ch, "tw": tw, "t_fork": t_fork,
                    "oracle_w": [0.0, 0.0, 0.0, 0.0, 0.0, xor_pol], "t_end": t_end,
                }
            return {
                "q_specs": [None, qb_spec, d1], "q_uniform": (adult_ctx, None, None),
                "s_pos": s_pos, "d_pos": d_pos, "s_amp": s_amp, "d_amp": d_amp,
                "corrupt": None, "tw": tw, "t_fork": t_fork,
                "oracle_w": [0.0, 0.0, 0.0, xor_pol, 0.0, 0.0], "t_end": t_end,
            }

    if family in ("F3_midlife_reversal", "F5_heldout_double_shift"):
        mod = int(meta["mod"])
        pol1 = float(meta["pol1"])
        pol2 = float(meta["pol2"])
        t_rev = int(meta["t_rev"])
        is_f5 = (family == "F5_heldout_double_shift")
        ch_a = meta.get("ch_a")
        ch_b = meta.get("ch_b")

        if t <= t_rev:
            q_u = [0.0, 0.0, 0.0]
            q_u[mod] = pol1
            q_u[(mod + 1) % 3] = math.sin(2.0 * math.pi * t / 10.0 + 1.1 * seed)
            q_u[(mod + 2) % 3] = math.cos(2.0 * math.pi * t / 14.0 + 2.3 * seed)
            cor = (ch_a if t >= 200 else None) if is_f5 else None
            return {
                "q_specs": None, "q_uniform": tuple(q_u), "s_pos": (bx, 20.0), "d_pos": (bx, 20.0 - 5.5 * safe_dir),
                "s_amp": 0.92, "d_amp": 0.0, "corrupt": cor, "tw": tw_pre,
                "t_fork": t_fork, "oracle_w": [0.0] * 6, "t_end": t_end,
            }
        elif t <= t_fork:
            q_u = [0.0, 0.0, 0.0]
            dt_r = t - t_rev
            if dt_r <= 26:
                s_amp = 0.0
                cor = ch_a if is_f5 else None
            elif dt_r <= 102:
                q_u[mod] = pol1
                s_amp = 0.0
                cor = ch_a if is_f5 else None
            else:
                if is_f5:
                    # Held-out double shift: new polarity pol2 is rich AND corrupted channel switches ch_a -> ch_b!
                    q_u[mod] = pol2
                    s_amp = 0.88
                    cor = ch_b
                else:
                    s_amp = 1.00
                    cor = None
            q_u[(mod + 1) % 3] = math.sin(2.0 * math.pi * t / 10.0 + 1.1 * seed)
            q_u[(mod + 2) % 3] = math.cos(2.0 * math.pi * t / 14.0 + 2.3 * seed)
            return {
                "q_specs": None, "q_uniform": tuple(q_u), "s_pos": (bx, 20.0), "d_pos": (bx, 20.0 - 5.5 * safe_dir),
                "s_amp": s_amp, "d_amp": 0.0, "corrupt": cor, "tw": tw_pre,
                "t_fork": t_fork, "oracle_w": [0.0] * 6, "t_end": t_end,
            }
        else:
            f2 = min(1.0, (t - t_fork) / 680.0)
            s_pos = (bx, 20.0 + 9.2 * safe_dir * f2)
            d_pos = (bx, 20.0 - (5.5 + 10.0 * f2) * safe_dir)
            d_amp = 1.90 if t <= t_fork + 420 else 0.0
            s_amp = 0.90 if t <= t_fork + 220 else 1.15
            t_th = T_AMB + (3.10 if (t_fork + 100 <= t <= t_end - 70) else 0.35)
            tw = (t_th, T_AMB, T_AMB, T_AMB) if safe_dir > 0 else (T_AMB, t_th, T_AMB, T_AMB)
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
                "s_amp": s_amp, "d_amp": d_amp, "corrupt": (ch_b if is_f5 else None), "tw": tw,
                "t_fork": t_fork, "oracle_w": orc_w, "t_end": t_end,
            }

    raise ValueError(f"Unknown family: {family}")
