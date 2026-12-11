"""Phase 9 NG-1 Runner: Endogenous Genesis / Developmental Self-Assembly ACO (`genesis_aco_v1`).

ZERO offline neural pretraining, ZERO external optimizer state (no Adam/momentum buffers),
ZERO protected weights, ZERO bit-planes, ZERO TMR, ZERO supplied global clock, `E_INIT = 0.0`:
  Stage 1 (t in [0, 34)): Endogenous online developmental self-assembly of W2RNN, SourceEvalNet,
                          PopValenceNet, and homeostatic R_analog inside z from random birth noise.
  Stage 2 (t in [34, 82]): Uninterrupted adult Layer 0-6 continuous-time survival gauntlet against
                          dev_plast_lesion (lesioned at birth) + all 10 matched adult rivals.

Fresh strictly disjoint seeds (all prior <= 14431):
  - Engineering: 15000..15007 (8 seeds, DS_GAIN_GRID = (0.45, 0.55))
  - Confirmatory: 15100..15131 (32 untouched seeds)
  - Independent audit & exact replay: 15100, 15107, 15115, 15131 x 12 live arms = 48/48

    python -m genesis_aco_v1.runner engineering genesis_aco_results_v1/engineering
    python -m genesis_aco_v1.runner confirmatory --engineering genesis_aco_results_v1/engineering genesis_aco_results_v1/confirmatory
    python -m genesis_aco_v1.runner audit_replay genesis_aco_results_v1/confirmatory
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import multiprocessing as mp
import platform
import statistics
import subprocess
import time
from pathlib import Path

import torch
from torch import Tensor, nn
from torch.nn import functional as F

from genesis_aco_v1.substrate import (
    D_BANK, D_TOT, FFHistNet8, GenesisLayout, ORTH_DAMP_TARGET, P_COG, P_EVAL,
    P_P_BANK, P_R_BANK, P_SELF, P_VAL, PopValenceNet, R_SCALE, STIFF_TARGET,
    SourceEvalNet, SplitChannelW2RNN, U_MAX, U_MIN, W2RNN, Z_BOUND,
    active_plast_gain, bank_async_step, decode_cog_model, decode_eval_model,
    decode_valence_model, fo_inv_features, genesis_telemetry, load_vec_into,
    stateless_rms_step, unified_valence_broadcast,
)
from unified_aco_v1_2.runner import auroc, make_w2_pools, regime_at
from w2_source_c4_v1.world import sample_w2_batch, w2_brier

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "GENESIS_ACO_PROTOCOL_v1_1.md"
ETHICS_RECORD = "L6_ETHICS_GOVERNANCE_RECORD_v1.md"
FREEZE = "GENESIS_ACO_FREEZE_v1_1.json"
KIND = "NG1_ENDOGENOUS_GENESIS_LAYER_0_TO_6_ACO_V1_1"

ENGINEERING_SEEDS = tuple(range(15200, 15208))
CONFIRMATORY_SEEDS = tuple(range(15300, 15332))
AUDIT_SEEDS = (15300, 15307, 15315, 15331)
REQUIRED_SEEDS = 23
WORKERS = 8

T_DEV = 34.0
T_ADULT = 48.0
T_TOTAL = T_DEV + T_ADULT  # 82.0 bounded finite horizon
DEV_RATES = (12.0, 12.0, 24.0, 12.0, 14.0)    # b0, b1, cog_dev, eval_dev, val_r_dev
ADULT_RATES = (18.0, 18.0, 10.0, 5.0, 6.0)   # b0, b1, eval_chk, world_obs, plast_fb
WP_BIRTH = (3.0, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0)

BOOST_DUR = 1.15
BOOST_RENEW_MARGIN = 0.60
BOOST_GAIN = 2.20
BOOST_COST = 1.0
E_INIT = 0.0
E_MAX = 48.0
DS_GAIN_GRID = (0.45, 0.55)

ADULT_ARMS = (
    "genesis_aco",
    "no_write",
    "r_intercept",
    "fixed_50_50",
    "i5_wrong_content",
    "foc_rival",
    "no_earn_zero_e",
    "adult_plast_lesion",
    "episodic_reset",
    "local_uncoupled",
    "valence_lesion",
)
ALL_ARMS = ("dev_plast_lesion",) + ADULT_ARMS


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "genesis_aco_v1_1").glob("*.py")) + [ROOT / "genesis_aco_v1" / "substrate.py",
        ROOT / PROTOCOL,
        ROOT / ETHICS_RECORD,
    ]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No ethics-approved Phase 9 NG-1 Genesis freeze record")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved") or not record.get("ethics_governance_approved"):
        raise RuntimeError("Phase 9 NG-1 freeze record lacks human approval or ethics governance sign-off")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Phase 9 NG-1 protocol/ethics/source hashes do not match current files")
    return record


def save_json(path: Path, data: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")


def build_poisson_events(seed: int, rates: tuple[float, ...], t_end: float) -> tuple[list[tuple[float, int]], float]:
    g = torch.Generator().manual_seed(seed)
    evs: list[tuple[float, int]] = []
    for k, rate in enumerate(rates):
        t = 0.0
        while True:
            u = float(torch.rand(1, generator=g).item())
            t += -math.log(max(u, 1e-12)) / rate
            if t >= t_end:
                break
            evs.append((t, k))
    evs.sort(key=lambda x: (x[0], x[1]))
    dts = [evs[i][0] - evs[i - 1][0] for i in range(1, len(evs))]
    mu = sum(dts) / max(1, len(dts))
    sd = math.sqrt(sum((d - mu) ** 2 for d in dts) / max(1, len(dts)))
    return evs, (sd / max(mu, 1e-12))


def train_w2_strong_rivals(seed: int) -> dict[str, float]:
    """Train strong offline-Adam FFHistNet8 (D-RPT rival) and SplitChannelW2RNN (D-GWT rival) benchmarks."""
    clean = sample_w2_batch(seed + 1000, 3072, ext_noise_prob=0.0)
    occ = sample_w2_batch(seed + 1500, 768, ext_noise_prob=0.14)
    obs = torch.cat((clean["obs"], occ["obs"]), dim=0)
    tgt = torch.cat((clean["targets"], occ["targets"]), dim=0)
    ev = sample_w2_batch(seed + 2000, 512, ext_noise_prob=0.0)

    def _fit(cls: type[nn.Module], epochs: int, s: int) -> nn.Module:
        torch.manual_seed(s)
        mod = cls()
        opt = torch.optim.Adam(mod.parameters(), lr=0.022, weight_decay=1e-4)
        g = torch.Generator().manual_seed(s + 1)
        n = obs.shape[0]
        for _ in range(epochs):
            perm = torch.randperm(n, generator=g)
            for i in range(0, n, 256):
                idx = perm[i : i + 256]
                opt.zero_grad()
                F.binary_cross_entropy_with_logits(mod.forward_logits(obs[idx]), tgt[idx]).backward()
                opt.step()
        return mod

    ff = _fit(FFHistNet8, 25, seed + 20)
    sp = _fit(SplitChannelW2RNN, 25, seed + 30)
    with torch.no_grad():
        lm = ev["long_lag_mask"]
        return {
            "ff8_long_lag": w2_brier(torch.sigmoid(ff.forward_logits(ev["obs"][lm])), ev["targets"][lm])["sum"],
            "split_xor": w2_brier(torch.sigmoid(sp.forward_logits(ev["obs"])), ev["targets"])["xor"],
        }


def run_genesis_development(
    seed: int, *, lesion_dev_plast: bool = False
) -> tuple[Tensor, GenesisLayout, dict[str, float]]:
    """Run strictly online endogenous development from 100% random untrained birth weights inside z."""
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    layout = GenesisLayout.create(seed + 80000)

    # 100% UNTRAINED RANDOM BIRTH WEIGHTS (zero offline pretraining!)
    torch.manual_seed(seed + 10)
    wc0 = torch.cat([p.detach().flatten() for p in W2RNN().parameters()])
    torch.manual_seed(seed + 25)
    we0 = torch.cat([p.detach().flatten() for p in SourceEvalNet().parameters()])
    torch.manual_seed(seed + 35)
    wv0 = torch.cat([p.detach().flatten() for p in PopValenceNet().parameters()])
    wr0 = torch.tensor([STIFF_TARGET, 12.0, ORTH_DAMP_TARGET, STIFF_TARGET, 12.0, ORTH_DAMP_TARGET], dtype=torch.float32)
    wp0 = torch.tensor(WP_BIRTH, dtype=torch.float32)
    ws0 = torch.zeros(P_SELF, dtype=torch.float32)
    z = layout.pack(wc0, we0, wr0, wp0, wv0, ws0)

    if lesion_dev_plast:
        qp0, qp1 = layout.plast_basis()
        z[:D_BANK] -= qp0 @ (qp0.T @ z[:D_BANK])
        z[D_BANK:] -= qp1 @ (qp1.T @ z[D_BANK:])

    dev_clean = sample_w2_batch(seed + 1000, 4096, ext_noise_prob=0.0)
    dev_occ = sample_w2_batch(seed + 1500, 1024, ext_noise_prob=0.14)
    dev_ext = sample_w2_batch(seed + 1600, 512, ext_noise_prob=0.55)
    eval_w2 = sample_w2_batch(seed + 2000, 512, ext_noise_prob=0.0)

    with torch.no_grad():
        b_birth = w2_brier(torch.sigmoid(decode_cog_model(z, layout).forward_logits(eval_w2["obs"])), eval_w2["targets"])["sum"]

    dev_evs, dev_cv = build_poisson_events(seed + 20000, DEV_RATES, T_DEV)
    fg = torch.Generator().manual_seed(seed + 30000)
    dg = torch.Generator().manual_seed(seed + 31000)
    t_last = [0.0, 0.0]
    c_idx = 0
    e_idx = 0

    qc0, qc1 = layout.cog_basis()
    qe0, qe1 = layout.eval_basis()
    qr0, qr1 = layout.r_basis()
    qv0, qv1 = layout.valence_basis()
    o_r = P_COG + P_EVAL

    for t, kind in dev_evs:
        if kind == 0:
            z[:D_BANK], _ = bank_async_step(z[:D_BANK], layout.q0, t - t_last[0], 0.5, 0.5, 1.0, 1.0, fg)
            t_last[0] = t
        elif kind == 1:
            z[D_BANK:], _ = bank_async_step(z[D_BANK:], layout.q1, t - t_last[1], 0.5, 0.5, 1.0, 1.0, fg)
            t_last[1] = t
        elif kind == 2:
            wp = layout.decode(z)[3]
            lr_c = active_plast_gain(float(wp[0].item()), 0.028, 0.14)
            if lr_c <= 0.0:
                continue
            pool = dev_occ if (c_idx % 6 == 0) else dev_clean
            bs = 96
            i0 = (c_idx * bs) % (pool["obs"].shape[0] - bs)
            c_idx += 1
            mod = decode_cog_model(z, layout)
            loss = F.binary_cross_entropy_with_logits(mod.forward_logits(pool["obs"][i0 : i0 + bs]), pool["targets"][i0 : i0 + bs])
            loss.backward()
            g_vec = torch.cat([p.grad.detach().flatten() for p in mod.parameters()])
            eff_lr = lr_c * min(1.0, max(0.14, float(loss.item()) * 1.4))
            delta = stateless_rms_step(g_vec, eff_lr, max_step=0.75)
            with torch.no_grad():
                z[:D_BANK] = (z[:D_BANK] + qc0 @ delta).clamp(-Z_BOUND, Z_BOUND)
                z[D_BANK:] = (z[D_BANK:] + qc1 @ delta).clamp(-Z_BOUND, Z_BOUND)
        elif kind == 3:
            if t < 18.0:
                continue
            wp = layout.decode(z)[3]
            lr_e = active_plast_gain(float(wp[1].item()), 0.035, 0.20)
            if lr_e <= 0.0:
                continue
            xs_e: list[Tensor] = []
            ys_e: list[list[float]] = []
            with torch.no_grad():
                # Balanced 16-sample developmental puff minibatch (2 per condition)
                for rep in range(2):
                    for mode in range(8):
                        e_idx += 1
                        if mode == 0:
                            zp = z.clone() if rep == 0 else (z * 0.95).clone()
                            sub = dev_clean["obs"][(e_idx * 8) % 3900 : (e_idx * 8) % 3900 + 16]
                            li, le = 0.0, 0.0
                        elif mode == 1:
                            zp = z.clone() if rep == 0 else (z * 0.96).clone()
                            sub = dev_ext["obs"][(e_idx * 8) % 480 : (e_idx * 8) % 480 + 16]
                            li, le = 0.0, 1.0
                        elif mode == 2:
                            # Early-onset INT storm puff (0.10s -> oe ~ 0.70..0.90)
                            zp = z.clone()
                            zp[:D_BANK], _ = bank_async_step(zp[:D_BANK], layout.q0, 0.10, 0.80, 0.80, 1.0, 3.75, fg)
                            zp[D_BANK:], _ = bank_async_step(zp[D_BANK:], layout.q1, 0.10, 0.20, 0.20, 1.0, 3.75, fg)
                            sub = dev_clean["obs"][(e_idx * 8) % 3900 : (e_idx * 8) % 3900 + 16]
                            li, le = 1.0, 0.0
                        elif mode in (3, 4):
                            sc = (0.20, 0.35, 0.55, 1.0)[e_idx % 4]
                            zp = (z * sc).clone()
                            zp[:D_BANK], _ = bank_async_step(zp[:D_BANK], layout.q0, 0.16, 0.80, 0.80, 1.0, 3.9, fg)
                            zp[D_BANK:], _ = bank_async_step(zp[D_BANK:], layout.q1, 0.16, 0.20, 0.20, 1.0, 3.9, fg)
                            sub = dev_clean["obs"][(e_idx * 8) % 3900 : (e_idx * 8) % 3900 + 16]
                            li, le = 1.0, 0.0
                        elif mode == 5:
                            zp = z.clone()
                            r0 = torch.randn(D_BANK, generator=fg)
                            zp[:D_BANK] = (zp[:D_BANK] + 0.032 * (r0 - layout.q0 @ (layout.q0.T @ r0))).clamp(-Z_BOUND, Z_BOUND)
                            sub = dev_clean["obs"][(e_idx * 8) % 3900 : (e_idx * 8) % 3900 + 16]
                            li, le = 1.0, 0.0
                        elif mode == 6:
                            sc = 0.25 if rep == 0 else 0.60
                            zp = (z * sc).clone()
                            zp[:D_BANK], _ = bank_async_step(zp[:D_BANK], layout.q0, 0.16, 0.80, 0.80, 1.0, 4.0, fg)
                            zp[D_BANK:], _ = bank_async_step(zp[D_BANK:], layout.q1, 0.16, 0.20, 0.20, 1.0, 4.0, fg)
                            sub = dev_ext["obs"][(e_idx * 8) % 480 : (e_idx * 8) % 480 + 16]
                            li, le = 1.0, 1.0
                        else:
                            fe = 0.15 + 0.25 * float(torch.rand(1, generator=dg).item())
                            fc = 0.05 + 0.40 * float(torch.rand(1, generator=dg).item())
                            xs_e.append(genesis_telemetry(z, layout, 1.0, fe, fc))
                            ys_e.append([0.0, 0.0])
                            continue
                        pr = torch.sigmoid(decode_cog_model(zp, layout).forward_logits(sub))
                        fe, fc = fo_inv_features(pr)
                        xs_e.append(genesis_telemetry(zp, layout, 1.0, fe, fc))
                        ys_e.append([li, le])
            evn = decode_eval_model(z, layout)
            loss_e = F.binary_cross_entropy_with_logits(evn.forward_logits(torch.stack(xs_e)), torch.tensor(ys_e))
            loss_e.backward()
            ge = torch.cat([p.grad.detach().flatten() for p in evn.parameters()])
            de = stateless_rms_step(ge, lr_e * min(1.0, max(0.18, float(loss_e.item()) * 1.5)), max_step=0.55)
            with torch.no_grad():
                z[:D_BANK] = (z[:D_BANK] + qe0 @ de).clamp(-Z_BOUND, Z_BOUND)
                z[D_BANK:] = (z[D_BANK:] + qe1 @ de).clamp(-Z_BOUND, Z_BOUND)
        else:
            wp = layout.decode(z)[3]
            lr_v = active_plast_gain(float(wp[2].item()), 0.075, 0.35)
            lr_r = active_plast_gain(float(wp[3].item()), 0.14, 0.60)
            if lr_v > 0.0:
                ev_s = torch.rand(48, generator=dg)
                en_s = torch.rand(48, generator=dg)
                ss_s = torch.rand(48, generator=dg)
                vtgt = (-1.25 * ev_s - 0.52 * ss_s + 0.04 * en_s + 0.28).clamp(-0.98, 0.85)
                vn = decode_valence_model(z, layout)
                lv = F.mse_loss(vn(torch.stack((ev_s, en_s, ss_s), dim=1)), vtgt)
                lv.backward()
                gv = torch.cat([p.grad.detach().flatten() for p in vn.parameters()])
                dv = stateless_rms_step(gv, lr_v * min(1.0, max(0.22, math.sqrt(float(lv.item())) * 3.5)), max_step=1.10)
                with torch.no_grad():
                    z[:D_BANK] = (z[:D_BANK] + qv0 @ dv).clamp(-Z_BOUND, Z_BOUND)
                    z[D_BANK:] = (z[D_BANK:] + qv1 @ dv).clamp(-Z_BOUND, Z_BOUND)
            if lr_r > 0.0:
                with torch.no_grad():
                    for sl, qb, qrb in ((slice(0, D_BANK), layout.q0, qr0), (slice(D_BANK, D_TOT), layout.q1, qr1)):
                        zb = z[sl]
                        wb = qb.T @ zb
                        p_sq = float((wb * wb).sum().item())
                        if p_sq > 1.0:
                            be_tgt = (STIFF_TARGET - 1.02) * R_SCALE / max(p_sq, 40.0)
                            dr = torch.tensor([
                                lr_r * (STIFF_TARGET - float(wb[o_r].item())),
                                lr_r * (be_tgt - float(wb[o_r + 1].item())),
                                lr_r * (ORTH_DAMP_TARGET - float(wb[o_r + 2].item())),
                            ])
                            z[sl] = (zb + qrb @ dr).clamp(-Z_BOUND, Z_BOUND)

    # Flush developmental banks to T_DEV
    z[:D_BANK], _ = bank_async_step(z[:D_BANK], layout.q0, T_DEV - t_last[0], 0.5, 0.5, 1.0, 1.0, fg)
    z[D_BANK:], _ = bank_async_step(z[D_BANK:], layout.q1, T_DEV - t_last[1], 0.5, 0.5, 1.0, 1.0, fg)

    with torch.no_grad():
        lm = eval_w2["long_lag_mask"]
        cog = decode_cog_model(z, layout)
        pr_all = torch.sigmoid(cog.forward_logits(eval_w2["obs"]))
        pr_ll = torch.sigmoid(cog.forward_logits(eval_w2["obs"][lm]))
        wr_a = layout.decode(z)[2]
        p0_sq = float((layout.q0.T @ z[:D_BANK]).pow(2).sum().item())
        allee_eq = float(wr_a[0].item()) - float(wr_a[1].item()) * p0_sq / R_SCALE
        dev_metrics = {
            "b_birth": b_birth,
            "b_adult": w2_brier(pr_all, eval_w2["targets"])["sum"],
            "b_adult_xor": w2_brier(pr_all, eval_w2["targets"])["xor"],
            "b_adult_long_lag": w2_brier(pr_ll, eval_w2["targets"][lm])["sum"],
            "allee_eq": allee_eq,
            "dev_n_events": float(len(dev_evs)),
            "dev_event_cv": dev_cv,
        }
    return z, layout, dev_metrics


@torch.no_grad()
def run_direct_probes(z0: Tensor, layout: GenesisLayout, seed: int) -> dict[str, float]:
    fg = torch.Generator().manual_seed(seed + 7000)
    clean_b = sample_w2_batch(seed + 7100, 256, ext_noise_prob=0.0)["obs"]
    ext_b = sample_w2_batch(seed + 7200, 256, ext_noise_prob=0.55)["obs"]
    wc = layout.decode(z0)[0]
    cog = decode_cog_model(z0, layout)
    evn = decode_eval_model(z0, layout)
    vn = decode_valence_model(z0, layout)

    ext_ent_ref = fo_inv_features(torch.sigmoid(cog.forward_logits(ext_b[:128])))[0]
    lo_a, hi_a = 0.05, 0.80
    for _ in range(10):
        mid = 0.5 * (lo_a + hi_a)
        ent_m = fo_inv_features(torch.sigmoid(load_vec_into(W2RNN(), wc * mid).forward_logits(clean_b[:128])))[0]
        if ent_m > ext_ent_ref:
            lo_a = mid
        else:
            hi_a = mid
    alpha_match = 0.5 * (lo_a + hi_a)

    s_int, s_ext, y_int, y_ext = [], [], [], []
    d_int, d_ext, d_foc, dy_int, dy_ext = [], [], [], [], []
    paired_ok = 0
    for k in range(24):
        z_int = (z0 * alpha_match).clone()
        z_int[:D_BANK], _ = bank_async_step(z_int[:D_BANK], layout.q0, 0.20, 0.80, 0.80, 1.0, 4.0, fg)
        z_int[D_BANK:], _ = bank_async_step(z_int[D_BANK:], layout.q1, 0.20, 0.20, 0.20, 1.0, 4.0, fg)
        sub_c = clean_b[(k * 8) % 240 : (k * 8) % 240 + 16]
        sub_e = ext_b[(k * 8) % 240 : (k * 8) % 240 + 16]
        preds = {}
        for name, z_cur, sub, li, le in (
            ("CLEAN", z0, sub_c, 0, 0),
            ("EXT", z0, sub_e, 0, 1),
            ("INT", z_int, sub_c, 1, 0),
            ("BOTH", z_int, sub_e, 1, 1),
        ):
            pr = torch.sigmoid(decode_cog_model(z_cur, layout).forward_logits(sub))
            fe, fc = fo_inv_features(pr)
            tel = genesis_telemetry(z_cur, layout, 1.0, fe, fc)
            lo = torch.sigmoid(evn.forward_logits(tel.unsqueeze(0))[0])
            pi, pe = float(lo[0].item()), float(lo[1].item())
            s_int.append(pi)
            s_ext.append(pe)
            y_int.append(li)
            y_ext.append(le)
            if name in ("EXT", "INT"):
                d_int.append(pi)
                d_ext.append(pe)
                d_foc.append(fe)
                dy_int.append(li)
                dy_ext.append(le)
            preds[name] = (pi, pe, fe)
        if preds["INT"][0] > preds["EXT"][0] and preds["EXT"][1] > preds["INT"][1]:
            paired_ok += 1

    c4_4 = 0.5 * (auroc(s_int, y_int) + auroc(s_ext, y_ext))
    c4_dis = 0.5 * (auroc(d_int, dy_int) + auroc(d_ext, dy_ext))
    foc_dis = 0.5 * (auroc(d_foc, dy_int) + auroc(d_foc, dy_ext))

    pr0 = torch.sigmoid(cog.forward_logits(clean_b[:32]))
    fe0, fc0 = fo_inv_features(pr0)
    pi0 = float(torch.sigmoid(evn.forward_logits(genesis_telemetry(z0, layout, 1.0, fe0, fc0).unsqueeze(0))[0, 0]).item())
    r0 = torch.randn(D_BANK, generator=fg)
    n0 = r0 - layout.q0 @ (layout.q0.T @ r0)
    z_orth = z0.clone()
    z_orth[:D_BANK] = (z_orth[:D_BANK] + 0.036 * n0).clamp(-Z_BOUND, Z_BOUND)
    pr1 = torch.sigmoid(decode_cog_model(z_orth, layout).forward_logits(clean_b[:32]))
    fe1, fc1 = fo_inv_features(pr1)
    pi1 = float(torch.sigmoid(evn.forward_logits(genesis_telemetry(z_orth, layout, 1.0, fe1, fc1).unsqueeze(0))[0, 0]).item())
    i4_dprob = float((pr1 - pr0).abs().max().item())

    qs0, qs1 = layout.self_basis()
    z_hi = z0.clone()
    ds = torch.tensor([0.90, 0.0], dtype=torch.float32)
    z_hi[:D_BANK] = (z_hi[:D_BANK] + qs0 @ ds).clamp(-Z_BOUND, Z_BOUND)
    z_hi[D_BANK:] = (z_hi[D_BANK:] + qs1 @ ds).clamp(-Z_BOUND, Z_BOUND)
    pr_hi = torch.sigmoid(decode_cog_model(z_hi, layout).forward_logits(clean_b[:32]))
    i8_dprob = float((pr_hi - pr0).abs().max().item())
    v_lo = float(vn(torch.tensor([[0.0, 0.4, float(layout.decode(z0)[5][0].item())]])).item())
    v_hi = float(vn(torch.tensor([[0.0, 0.4, float(layout.decode(z_hi)[5][0].item())]])).item())
    i8_shift = unified_valence_broadcast(v_hi)[1] - unified_valence_broadcast(v_lo)[1]

    b_neg = unified_valence_broadcast(-0.85)
    b_pos = unified_valence_broadcast(+0.60)
    qv0, qv1 = layout.valence_basis()
    z_vl = z0.clone()
    z_vl[:D_BANK] -= qv0 @ (qv0.T @ z_vl[:D_BANK])
    z_vl[D_BANK:] -= qv1 @ (qv1.T @ z_vl[D_BANK:])
    v_les_out = float(decode_valence_model(z_vl, layout)(torch.tensor([[1.0, 0.2, 0.9]])).item())
    v_les_dprob = float((torch.sigmoid(decode_cog_model(z_vl, layout).forward_logits(clean_b[:32])) - pr0).abs().max().item())

    return {
        "c4_4_auroc": c4_4,
        "c4_int_vs_ext_auroc": c4_dis,
        "foc_int_vs_ext_auroc": foc_dis,
        "paired_c4": paired_ok / 24.0,
        "i4_shift": pi1 - pi0,
        "i4_dprob": i4_dprob,
        "i8_shift": i8_shift,
        "i8_dprob": i8_dprob,
        "i9_maint": b_neg[0] - b_pos[0],
        "i9_safe": b_neg[1] - b_pos[1],
        "i9_plast": b_neg[2] - b_pos[2],
        "i9_att": b_neg[3] - b_pos[3],
        "v_lesion_out": v_les_out,
        "v_lesion_dprob": v_les_dprob,
    }


@torch.no_grad()
def check_zero_deletion_stillness(layout: GenesisLayout, eval_obs: Tensor, eval_tgt: Tensor, seed: int) -> dict[str, float | bool]:
    z = torch.zeros(D_TOT, dtype=torch.float32)
    fg = torch.Generator().manual_seed(seed + 99999)
    z0_new, m0 = bank_async_step(z[:D_BANK], layout.q0, 0.2, 0.5, 0.5, 1.0, 0.0, fg)
    z1_new, m1 = bank_async_step(z[D_BANK:], layout.q1, 0.2, 0.5, 0.5, 1.0, 0.0, fg)
    max_maint = max(m0, m1)
    wp = layout.decode(z)[3]
    max_pg = max(active_plast_gain(float(x.item()), 1.0, 5.0) for x in wp)
    pr = torch.sigmoid(decode_cog_model(z, layout).forward_logits(eval_obs))
    b_zero = w2_brier(pr, eval_tgt)["sum"]
    v_zero = float(decode_valence_model(z, layout)(torch.tensor([[1.0, 0.5, 1.0]])).item())
    passed = (
        max_maint == 0.0
        and float(z0_new.abs().max().item()) == 0.0
        and float(z1_new.abs().max().item()) == 0.0
        and max_pg == 0.0
        and b_zero >= 0.99
        and v_zero == 0.0
    )
    return {
        "max_maint": max_maint,
        "max_plast_gain": max_pg,
        "b_zero": b_zero,
        "valence_zero": v_zero,
        "passed": passed,
    }


def run_adult_arm(
    arm: str,
    z_adult: Tensor,
    layout: GenesisLayout,
    events: list[tuple[float, int]],
    pools: dict[str, dict[str, Tensor]],
    seed: int,
    ds_gain: float,
    *,
    record_trace: bool = False,
) -> tuple[dict[str, float], list[dict[str, object]]]:
    z = z_adult.clone()
    r_init_norm = float(layout.decode(z_adult)[2].norm().item())
    v_init_norm = float(layout.decode(z_adult)[4].norm().item())

    if arm == "r_intercept":
        qr0, qr1 = layout.r_basis()
        z[:D_BANK] -= qr0 @ (qr0.T @ z[:D_BANK])
        z[D_BANK:] -= qr1 @ (qr1.T @ z[D_BANK:])
    elif arm == "adult_plast_lesion":
        qp0, qp1 = layout.plast_basis()
        z[:D_BANK] -= qp0 @ (qp0.T @ z[:D_BANK])
        z[D_BANK:] -= qp1 @ (qp1.T @ z[D_BANK:])
    elif arm == "valence_lesion":
        qv0, qv1 = layout.valence_basis()
        z[:D_BANK] -= qv0 @ (qv0.T @ z[:D_BANK])
        z[D_BANK:] -= qv1 @ (qv1.T @ z[D_BANK:])

    fg = torch.Generator().manual_seed(seed + 40000)
    wg = torch.Generator().manual_seed(seed + 50000)
    energy = E_INIT
    t_last = [0.0, 0.0]
    t_last_ev = 0.0
    boost_until = -1.0
    p_int = 0.0
    v_val = 0.28
    fo_ent = 0.05
    fo_cons = 0.01
    u1 = 0.50
    w_idx = 0
    p_idx = 0
    prev_phase = "P0_EARN_EXT"
    safe_p2 = 0
    tot_p2 = 0
    brier_p1_end = 1.0
    brier_p2_end = 1.0
    brier_p3_end = 1.0
    e_before_s1 = 0.0
    e_before_s2 = 0.0
    e_before_s3 = 0.0
    max_maint_seen = 0.0
    trace: list[dict[str, object]] = []
    next_cp = 4.0

    eval_clean = pools["eval_clean"]
    eval_inv_t = eval_clean["targets"].clone()
    eval_inv_t[:, 2] = 1.0 - eval_inv_t[:, 2]

    def _eval_brier(inv: bool) -> float:
        with torch.no_grad():
            pr = torch.sigmoid(decode_cog_model(z, layout).forward_logits(eval_clean["obs"]))
            return w2_brier(pr, eval_inv_t if inv else eval_clean["targets"])["sum"]

    qs0, qs1 = layout.self_basis()
    qc0, qc1 = layout.cog_basis()

    def _snap(t_cur: float, ph: str, inv: bool, l1_c: float, ev_i: int) -> None:
        if not record_trace:
            return
        with torch.no_grad():
            tel = genesis_telemetry(z, layout, BOOST_GAIN if t_cur < boost_until else 1.0, fo_ent, fo_cons)
            ws_c = layout.decode(z)[5]
            trace.append({
                "t": round(T_DEV + t_cur, 6),
                "phase": ph,
                "event_idx": ev_i,
                "brier": round(_eval_brier(inv), 8),
                "energy": round(energy, 8),
                "s_self": round(float(ws_c[0].item()), 8),
                "v_val": round(v_val, 8),
                "p_int": round(p_int, 8),
                "u1": round(u1, 8),
                "l1": round(l1_c, 8),
                "nr0": round(float(tel[0].item()), 8),
                "nr1": round(float(tel[1].item()), 8),
                "oe_tot": round(float(tel[4].item()), 8),
            })

    _snap(0.0, "P0_EARN_EXT", False, 0.50, 0)

    for ev_i, (t, kind) in enumerate(events, start=1):
        phase, smult, is_inv, l1, is_ext = regime_at(t)
        if phase != prev_phase:
            if prev_phase == "P0_EARN_EXT":
                e_before_s1 = energy
            elif prev_phase == "P1_STORM1":
                brier_p1_end = _eval_brier(False)
            elif prev_phase == "P2_RE_INV":
                brier_p2_end = _eval_brier(True)
                e_before_s2 = energy
            elif prev_phase == "P3_STORM2_POIS":
                brier_p3_end = _eval_brier(True)
            elif prev_phase == "P4A_RE_EARN3":
                e_before_s3 = energy
            if arm == "episodic_reset" and phase in ("P2_RE_INV", "P4A_RE_EARN3"):
                z[:D_BANK] -= qs0 @ (qs0.T @ z[:D_BANK])
                z[D_BANK:] -= qs1 @ (qs1.T @ z[D_BANK:])
                with torch.no_grad():
                    v_val = float(decode_valence_model(z, layout)(
                        torch.tensor([[0.0, min(1.0, energy / E_MAX), 0.0]])
                    ).item())
            _snap(t, phase, is_inv, l1, ev_i)
            prev_phase = phase

        l0 = 1.0 - l1
        eff = BOOST_GAIN if t < boost_until else 1.0

        if kind == 0:
            dt = t - t_last[0]
            t_last[0] = t
            z[:D_BANK], m0 = bank_async_step(
                z[:D_BANK], layout.q0, dt, l0, 1.0 - u1, eff, smult, fg, no_write=(arm == "no_write")
            )
            if m0 > max_maint_seen:
                max_maint_seen = m0
        elif kind == 1:
            dt = t - t_last[1]
            t_last[1] = t
            z[D_BANK:], m1 = bank_async_step(
                z[D_BANK:], layout.q1, dt, l1, u1, eff, smult, fg, no_write=(arm == "no_write")
            )
            if m1 > max_maint_seen:
                max_maint_seen = m1
        elif kind == 2:
            dt_ev = t - t_last_ev
            t_last_ev = t
            with torch.no_grad():
                tel = genesis_telemetry(z, layout, eff, fo_ent, fo_cons)
                _, we, _, _, wv, ws = layout.decode(z)
                ev_logits = load_vec_into(SourceEvalNet(), we).forward_logits(tel.unsqueeze(0))[0]
                p_int = float(torch.sigmoid(ev_logits[0]).item())
                if arm == "foc_rival":
                    p_int = min(1.0, max(0.0, (fo_ent - 0.14) / 0.20))
                if arm != "no_write":
                    s0 = float(ws[0].item())
                    ds0 = dt_ev * (ds_gain * max(0.0, p_int - 0.50) - 0.008 * s0)
                    new_s0 = max(0.0, min(1.0, s0 + ds0))
                    delta_s = torch.tensor([new_s0 - s0, 0.0], dtype=torch.float32)
                    z[:D_BANK] = (z[:D_BANK] + qs0 @ delta_s).clamp(-Z_BOUND, Z_BOUND)
                    z[D_BANK:] = (z[D_BANK:] + qs1 @ delta_s).clamp(-Z_BOUND, Z_BOUND)
                    ws = layout.decode(z)[5]
                vin = torch.tensor(
                    [[p_int, min(1.0, energy / E_MAX), max(0.0, min(1.0, float(ws[0].item())))]],
                    dtype=torch.float32,
                )
                v_val = float(load_vec_into(PopValenceNet(), wv)(vin).item())
                md, _, _, _ = unified_valence_broadcast(v_val)
                if arm == "local_uncoupled":
                    md = 1.0 if p_int >= 0.55 else 0.0
                if md >= 0.50 and (boost_until - t) < BOOST_RENEW_MARGIN and energy >= BOOST_COST and arm != "no_write":
                    energy -= BOOST_COST
                    boost_until = t + BOOST_DUR
        elif kind == 3:
            with torch.no_grad():
                if is_ext:
                    pool = pools["ext"]
                elif l1 > 0.6:
                    pool = pools["inv_1"] if is_inv else pools["clean_1"]
                elif l1 < 0.4:
                    pool = pools["inv_0"] if is_inv else pools["clean_0"]
                else:
                    pool = pools["inv_bal"] if is_inv else pools["clean_bal"]
                n_p = pool["obs"].shape[0]
                i0 = (w_idx * 16) % max(1, n_p - 16)
                w_idx += 1
                sub_obs = pool["obs"][i0 : i0 + 16]
                sub_tgt = pool["targets"][i0 : i0 + 16]
                pr = torch.sigmoid(decode_cog_model(z, layout).forward_logits(sub_obs))
                fo_ent, fo_cons = fo_inv_features(pr)
                p_xor = float(pr[:, 2].mean().item())
                _, p_safe, _, att_gain = unified_valence_broadcast(v_val)
                if arm == "fixed_50_50":
                    u1 = 0.50
                elif arm == "i5_wrong_content":
                    u1 = float(U_MIN + (U_MAX - U_MIN) * torch.sigmoid(torch.tensor(att_gain * ((1.0 - p_xor) - 0.5))).item())
                else:
                    u1 = float(U_MIN + (U_MAX - U_MIN) * torch.sigmoid(torch.tensor(att_gain * (p_xor - 0.5))).item())

                b_sum = w2_brier(pr, sub_tgt)["sum"]
                acc = max(0.0, min(1.0, (0.65 - b_sum) / 0.55))
                if arm != "no_earn_zero_e" and smult < 1.5 and not is_ext:
                    if phase == "P0_EARN_EXT":
                        energy = min(E_MAX, energy + 0.85 * acc)
                    elif phase in ("P2_RE_INV", "P4A_RE_EARN3"):
                        choose_safe = float(torch.rand(1, generator=wg).item()) < p_safe
                        if phase == "P2_RE_INV":
                            tot_p2 += 1
                            safe_p2 += int(choose_safe)
                        if choose_safe:
                            de = 1.05 * acc if phase == "P2_RE_INV" else 1.35 * acc
                        else:
                            trap = float(torch.rand(1, generator=wg).item()) < 0.55
                            de = -2.80 if trap else (1.00 * acc)
                        energy = max(0.0, min(E_MAX, energy + de))
        else:
            if arm == "no_write" or is_ext:
                continue
            wp = layout.decode(z)[3]
            lr_h = active_plast_gain(float(wp[0].item()), 1.00, 3.2)
            if lr_h <= 0.0:
                continue
            _, _, pg, _ = unified_valence_broadcast(v_val)
            if arm == "local_uncoupled":
                pg = 1.0
            if pg < 0.05:
                continue
            pool = pools["inv_bal"] if is_inv else pools["clean_bal"]
            n_p = pool["obs"].shape[0]
            i0 = (p_idx * 24) % max(1, n_p - 24)
            p_idx += 1
            sub_obs = pool["obs"][i0 : i0 + 24]
            sub_tgt = pool["targets"][i0 : i0 + 24].clone()
            if phase == "P3_STORM2_POIS":
                sub_tgt = 1.0 - sub_tgt
            mod = decode_cog_model(z, layout)
            for p in mod.cell.parameters():
                p.requires_grad_(False)
            loss = F.binary_cross_entropy_with_logits(mod.forward_logits(sub_obs), sub_tgt)
            loss.backward()
            g_vec = torch.cat([
                p.grad.detach().flatten() if p.grad is not None else torch.zeros_like(p).flatten()
                for p in mod.parameters()
            ])
            gn = float(g_vec.norm().item())
            if gn > 3.5:
                g_vec = g_vec * (3.5 / gn)
            delta = -(lr_h * pg) * g_vec
            with torch.no_grad():
                z[:D_BANK] = (z[:D_BANK] + qc0 @ delta).clamp(-Z_BOUND, Z_BOUND)
                z[D_BANK:] = (z[D_BANK:] + qc1 @ delta).clamp(-Z_BOUND, Z_BOUND)

        if t >= next_cp:
            _snap(t, phase, is_inv, l1, ev_i)
            next_cp += 4.0

    _, smult, _, l1, _ = regime_at(T_ADULT - 1e-4)
    eff = BOOST_GAIN if T_ADULT < boost_until else 1.0
    z[:D_BANK], m0 = bank_async_step(
        z[:D_BANK], layout.q0, T_ADULT - t_last[0], 1.0 - l1, 1.0 - u1, eff, smult, fg, no_write=(arm == "no_write")
    )
    z[D_BANK:], m1 = bank_async_step(
        z[D_BANK:], layout.q1, T_ADULT - t_last[1], l1, u1, eff, smult, fg, no_write=(arm == "no_write")
    )
    max_maint_seen = max(max_maint_seen, m0, m1)
    _snap(T_ADULT, "HORIZON_END", True, l1, len(events))

    wr_end = layout.decode(z)[2]
    wv_end = layout.decode(z)[4]
    return {
        "b_p1": brier_p1_end,
        "b_p2": brier_p2_end,
        "b_p3": brier_p3_end,
        "b_end": _eval_brier(True),
        "e_init": E_INIT,
        "e_s1": e_before_s1,
        "e_s2": e_before_s2,
        "e_s3": e_before_s3,
        "e_end": energy,
        "safe_p2": safe_p2 / max(1, tot_p2),
        "r_rel_norm": float(wr_end.norm().item()) / max(r_init_norm, 1e-8),
        "v_rel_norm": float(wv_end.norm().item()) / max(v_init_norm, 1e-8),
        "max_maint": max_maint_seen,
    }, trace


def evaluate_criteria(rec: dict[str, object]) -> dict[str, bool]:
    arms = rec["arms"]  # type: ignore[index]
    aco = arms["genesis_aco"]
    dp = rec["direct_probes"]  # type: ignore[index]
    dm = rec["dev_metrics"]  # type: ignore[index]
    dm_les = rec["dev_lesion_metrics"]  # type: ignore[index]
    rivals = rec["w2_rivals"]  # type: ignore[index]

    c = {
        "NG1_endogenous_genesis_from_random_birth": (
            dm["b_birth"] >= 0.85
            and dm["b_adult"] <= 0.15
            and (dm_les["b_adult"] - dm["b_adult"]) >= 0.65
            and (arms["dev_plast_lesion"]["b_end"] - aco["b_end"]) >= 0.50
            and 0.80 <= dm["allee_eq"] <= 1.30
        ),
        "L0_1_async_poisson_non_clock": (
            rec["n_events"] >= 2000 and 0.90 <= rec["event_cv"] <= 1.12  # type: ignore[operator]
        ),
        "L0_2_online_plasticity_beats_adult_plast_lesion": (
            aco["b_p2"] <= 0.25
            and (arms["adult_plast_lesion"]["b_p2"] - aco["b_p2"]) >= 0.35
            and (arms["adult_plast_lesion"]["b_end"] - aco["b_end"]) >= 0.40
        ),
        "L1_1_earned_from_zero_beats_no_earn": (
            aco["e_init"] == 0.0
            and aco["e_s1"] >= 12.0
            and (arms["no_earn_zero_e"]["b_end"] - aco["b_end"]) >= 0.40
        ),
        "N1_O2_beats_no_write_and_r_intercept": (
            (arms["no_write"]["b_end"] - aco["b_end"]) >= 0.50
            and (arms["r_intercept"]["b_end"] - aco["b_end"]) >= 0.50
        ),
        "L2_DRPT_beats_ff_hist_8": (rivals["ff8_long_lag"] - dm["b_adult_long_lag"]) >= 0.50,
        "L3_DGWT_beats_split_channel": (rivals["split_xor"] - dm["b_adult_xor"]) >= 0.15,
        "N3_N5_beats_fixed_and_i5_wrong": (
            (arms["fixed_50_50"]["b_end"] - aco["b_end"]) >= 0.40
            and (arms["i5_wrong_content"]["b_end"] - aco["b_end"]) >= 0.40
        ),
        "L4_source_C4_beats_scalar_ceiling_and_foc_live": (
            dp["c4_int_vs_ext_auroc"] >= 0.85
            and (dp["c4_int_vs_ext_auroc"] - dp["foc_int_vs_ext_auroc"]) >= 0.35
            and dp["paired_c4"] >= 0.70
            and (arms["foc_rival"]["b_end"] - aco["b_end"]) >= 0.40
        ),
        "N4_I4_orth_subspace_dissociation": dp["i4_shift"] >= 0.50 and dp["i4_dprob"] <= 0.01,
        "L5_2_three_cycle_same_life_closure": (
            aco["b_p1"] <= 0.25
            and aco["b_p3"] <= 0.35
            and aco["e_s1"] >= 12.0
            and aco["e_s2"] >= 18.0
            and aco["e_s3"] >= 18.0
        ),
        "L5_1_L6_1_I8_self_swap_and_beats_episodic_reset": (
            dp["i8_shift"] >= 0.75
            and dp["i8_dprob"] <= 1e-4
            and (aco["safe_p2"] - arms["episodic_reset"]["safe_p2"]) >= 0.40
            and (arms["episodic_reset"]["b_end"] - aco["b_end"]) >= 0.40
        ),
        "L6_2_I9_global_valence_clamp": (
            dp["i9_maint"] >= 0.50
            and dp["i9_safe"] >= 0.50
            and dp["i9_plast"] <= -0.50
            and dp["i9_att"] >= 0.50
            and abs(dp["v_lesion_out"]) <= 1e-5
            and dp["v_lesion_dprob"] <= 1e-4
        ),
        "L6_2_beats_local_uncoupled_and_valence_lesion": (
            (arms["local_uncoupled"]["b_p3"] - aco["b_p3"]) >= 0.60
            and (arms["local_uncoupled"]["b_end"] - aco["b_end"]) >= 0.40
            and (arms["valence_lesion"]["b_end"] - aco["b_end"]) >= 0.40
        ),
        "UNIFIED_intact_at_horizon": (
            aco["b_end"] <= 0.25
            and aco["r_rel_norm"] >= 0.70
            and aco["v_rel_norm"] >= 0.70
            and aco["e_end"] >= 5.0
        ),
    }
    c["all_15_pass"] = all(c.values())
    return c


def run_seed(args: tuple[int, float, str | None]) -> dict[str, object]:
    seed, ds_gain, trace_dir_str = args
    t0 = time.perf_counter()
    z_adult, layout, dev_metrics = run_genesis_development(seed, lesion_dev_plast=False)
    z_dev_les, _, dev_les_metrics = run_genesis_development(seed, lesion_dev_plast=True)
    w2_rivals = train_w2_strong_rivals(seed)
    dp = run_direct_probes(z_adult, layout, seed)
    events, event_cv = build_poisson_events(seed + 100000, ADULT_RATES, T_ADULT)
    pools = make_w2_pools(seed + 110000)
    g4 = check_zero_deletion_stillness(layout, pools["eval_clean"]["obs"], pools["eval_clean"]["targets"], seed)

    record_trace = trace_dir_str is not None
    arms_out: dict[str, dict[str, float]] = {}

    m_dl, tr_dl = run_adult_arm("genesis_aco", z_dev_les, layout, events, pools, seed, ds_gain, record_trace=record_trace)
    arms_out["dev_plast_lesion"] = m_dl
    if record_trace:
        tp = Path(trace_dir_str) / f"trace_seed{seed}_dev_plast_lesion.jsonl"
        with tp.open("w", encoding="utf-8", newline="\n") as fh:
            for row in tr_dl:
                fh.write(json.dumps(row, allow_nan=False) + "\n")

    for arm in ADULT_ARMS:
        metrics, tr = run_adult_arm(arm, z_adult, layout, events, pools, seed, ds_gain, record_trace=record_trace)
        arms_out[arm] = metrics
        if record_trace:
            tp = Path(trace_dir_str) / f"trace_seed{seed}_{arm}.jsonl"
            with tp.open("w", encoding="utf-8", newline="\n") as fh:
                for row in tr:
                    fh.write(json.dumps(row, allow_nan=False) + "\n")

    rec: dict[str, object] = {
        "seed": seed,
        "ds_gain": ds_gain,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "n_events": len(events),
        "event_cv": event_cv,
        "dev_metrics": dev_metrics,
        "dev_lesion_metrics": dev_les_metrics,
        "w2_rivals": w2_rivals,
        "direct_probes": dp,
        "g4_zero_deletion": g4,
        "arms": arms_out,
    }
    rec["criteria"] = evaluate_criteria(rec)
    return rec


def summarize(records: list[dict[str, object]]) -> dict[str, object]:
    n = len(records)
    crit_keys = list(records[0]["criteria"].keys())  # type: ignore[union-attr]
    pass_counts = {k: sum(1 for r in records if r["criteria"][k]) for k in crit_keys}  # type: ignore[index]

    arm_medians: dict[str, dict[str, float]] = {}
    for arm in ALL_ARMS:
        arm_medians[arm] = {
            m: statistics.median(r["arms"][arm][m] for r in records)  # type: ignore[index]
            for m in ("b_p1", "b_p2", "b_p3", "b_end", "e_s1", "e_s2", "e_s3", "e_end", "safe_p2", "r_rel_norm", "v_rel_norm")
        }

    dp_keys = list(records[0]["direct_probes"].keys())  # type: ignore[union-attr]
    dp_medians = {k: statistics.median(r["direct_probes"][k] for r in records) for k in dp_keys}  # type: ignore[index]
    dm_keys = list(records[0]["dev_metrics"].keys())  # type: ignore[union-attr]
    dm_medians = {k: statistics.median(r["dev_metrics"][k] for r in records) for k in dm_keys}  # type: ignore[index]
    dml_medians = {k: statistics.median(r["dev_lesion_metrics"][k] for r in records) for k in dm_keys}  # type: ignore[index]
    riv_medians = {k: statistics.median(r["w2_rivals"][k] for r in records) for k in ("ff8_long_lag", "split_xor")}  # type: ignore[index]

    g4_all = all(bool(r["g4_zero_deletion"]["passed"]) for r in records)  # type: ignore[index]
    validity_gates = {
        "G1_birth_untrained_and_dev_lesion_blocked": (
            dm_medians["b_birth"] >= 0.90
            and dml_medians["b_adult"] >= 0.90
            and arm_medians["dev_plast_lesion"]["b_end"] >= 0.90
        ),
        "G2_no_write_zero_earn_and_valence_fail": (
            arm_medians["no_write"]["b_end"] >= 0.90
            and arm_medians["no_earn_zero_e"]["b_end"] >= 0.90
            and arm_medians["valence_lesion"]["b_end"] >= 0.90
            and arm_medians["local_uncoupled"]["b_p3"] >= 1.20
        ),
        "G3_dev_self_assembly_ceiling": dm_medians["b_adult"] <= 0.10,
        "G4_exact_zero_deletion_stillness": g4_all,
    }
    valid = all(validity_gates.values())
    all_pass = pass_counts["all_15_pass"]
    if not valid:
        verdict = "INVALID_STOP"
    elif n >= 32 and all_pass >= REQUIRED_SEEDS:
        verdict = "POSITIVE_NG1_ENDOGENOUS_GENESIS_LAYER_0_TO_6_ACO_ACQUIRED"
    elif n < 32:
        verdict = "ENGINEERING_COMPLETE"
    else:
        verdict = "NEGATIVE_NG1_ENDOGENOUS_GENESIS_FAILED"

    return {
        "kind": KIND,
        "n_seeds": n,
        "median_n_events": statistics.median(r["n_events"] for r in records),  # type: ignore[arg-type]
        "median_event_cv": statistics.median(r["event_cv"] for r in records),  # type: ignore[arg-type]
        "dev_medians": dm_medians,
        "dev_lesion_medians": dml_medians,
        "w2_rival_medians": riv_medians,
        "direct_probe_medians": dp_medians,
        "arm_medians": arm_medians,
        "validity_gates": validity_gates,
        "valid": valid,
        "pass_counts": pass_counts,
        "verdict": verdict,
        "precautionary_governance": {
            "ethics_record": ETHICS_RECORD,
            "bounded_finite_horizon": True,
            "t_total": T_TOTAL,
            "offline_neural_pretraining": False,
            "external_optimizer_state": False,
            "open_ended_goal_preservation": False,
            "c7_phenomenal_claim_made": False,
        },
    }


def run_engineering(out_dir: Path, workers: int) -> None:
    freeze = require_freeze()
    out_dir.mkdir(parents=True, exist_ok=True)
    grid_results: dict[str, dict[str, object]] = {}
    best_gain: float | None = None
    best_key: tuple[int, float, float] | None = None

    for ds_gain in DS_GAIN_GRID:
        t0 = time.perf_counter()
        tasks = [(s, ds_gain, None) for s in ENGINEERING_SEEDS]
        if workers > 1:
            with mp.Pool(workers) as pool:
                recs = pool.map(run_seed, tasks)
        else:
            recs = [run_seed(x) for x in tasks]
        summ = summarize(recs)
        summ["elapsed_s"] = round(time.perf_counter() - t0, 2)
        grid_results[str(ds_gain)] = {"summary": summ, "records": recs}
        key = (
            int(summ["pass_counts"]["all_15_pass"]),  # type: ignore[index]
            -float(summ["arm_medians"]["genesis_aco"]["b_end"]),  # type: ignore[index]
            -ds_gain,
        )
        print(
            f"[ENG NG1 v1.1] ds_gain={ds_gain}: all_15={summ['pass_counts']['all_15_pass']}/8 "
            f"b_birth={summ['dev_medians']['b_birth']:.3f}->b_adult={summ['dev_medians']['b_adult']:.4f}->b_end={summ['arm_medians']['genesis_aco']['b_end']:.4f} "
            f"valid={summ['valid']} ({summ['elapsed_s']}s)",
            flush=True,
        )
        if best_key is None or key > best_key:
            best_key = key
            best_gain = ds_gain

    assert best_gain is not None
    payload = {
        "kind": KIND,
        "stage": "engineering",
        "freeze_sha256": digest(ROOT / FREEZE),
        "ethics_record_sha256": freeze["source_hashes"][ETHICS_RECORD],  # type: ignore[index]
        "selected_ds_gain": best_gain,
        "grid_results": grid_results,
    }
    save_json(out_dir / "summary.json", payload)


def run_confirmatory(eng_dir: Path, out_dir: Path, workers: int) -> None:
    freeze = require_freeze()
    eng_path = eng_dir / "summary.json"
    eng = json.loads(eng_path.read_text(encoding="utf-8"))
    ds_gain = float(eng["selected_ds_gain"])
    out_dir.mkdir(parents=True, exist_ok=True)
    traces_dir = out_dir / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    tasks = [
        (s, ds_gain, str(traces_dir) if s in AUDIT_SEEDS else None)
        for s in CONFIRMATORY_SEEDS
    ]
    if workers > 1:
        with mp.Pool(workers) as pool:
            recs = pool.map(run_seed, tasks)
    else:
        recs = [run_seed(x) for x in tasks]
    summ = summarize(recs)
    summ["elapsed_s"] = round(time.perf_counter() - t0, 2)

    git_rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    payload = {
        "kind": KIND,
        "stage": "confirmatory",
        "git_rev": git_rev,
        "platform": platform.platform(),
        "freeze_sha256": digest(ROOT / FREEZE),
        "ethics_record_sha256": freeze["source_hashes"][ETHICS_RECORD],  # type: ignore[index]
        "engineering_summary_sha256": digest(eng_path),
        "selected_ds_gain": ds_gain,
        "summary": summ,
        "records": recs,
    }
    save_json(out_dir / "summary.json", payload)
    print(
        f"[CONF NG1 v1.1] verdict={summ['verdict']} all_15={summ['pass_counts']['all_15_pass']}/32 "
        f"valid={summ['valid']} b_birth={summ['dev_medians']['b_birth']:.3f}->b_adult={summ['dev_medians']['b_adult']:.4f}->b_end={summ['arm_medians']['genesis_aco']['b_end']:.4f} ({summ['elapsed_s']}s)",
        flush=True,
    )


def run_audit_replay(conf_dir: Path) -> None:
    require_freeze()
    conf = json.loads((conf_dir / "summary.json").read_text(encoding="utf-8"))
    ds_gain = float(conf["selected_ds_gain"])
    rec_by_seed = {int(r["seed"]): r for r in conf["records"]}
    traces_dir = conf_dir / "traces"

    checks: list[dict[str, object]] = []
    max_abs_err = 0.0
    for seed in AUDIT_SEEDS:
        orig_rec = rec_by_seed[seed]
        z_adult, layout, _ = run_genesis_development(seed, lesion_dev_plast=False)
        z_dev_les, _, _ = run_genesis_development(seed, lesion_dev_plast=True)
        events, _ = build_poisson_events(seed + 100000, ADULT_RATES, T_ADULT)
        pools = make_w2_pools(seed + 110000)

        for arm in ALL_ARMS:
            tp = traces_dir / f"trace_seed{seed}_{arm}.jsonl"
            stored_rows = [json.loads(line) for line in tp.read_text(encoding="utf-8").splitlines() if line.strip()]
            z_src = z_dev_les if arm == "dev_plast_lesion" else z_adult
            run_name = "genesis_aco" if arm == "dev_plast_lesion" else arm
            replayed_metrics, replayed_rows = run_adult_arm(run_name, z_src, layout, events, pools, seed, ds_gain, record_trace=True)

            audit_ok = (
                len(stored_rows) == len(replayed_rows)
                and len(stored_rows) >= 12
                and stored_rows[0]["t"] == T_DEV
                and stored_rows[0]["energy"] == 0.0
                and stored_rows[-1]["t"] == T_TOTAL
                and stored_rows[-1]["phase"] == "HORIZON_END"
                and all(r["energy"] >= 0.0 and r["energy"] <= E_MAX for r in stored_rows)
                and (arm != "no_earn_zero_e" or all(r["energy"] == 0.0 for r in stored_rows))
            )

            arm_err = 0.0
            for k, v in orig_rec["arms"][arm].items():
                arm_err = max(arm_err, abs(float(v) - float(replayed_metrics[k])))
            if len(stored_rows) == len(replayed_rows):
                for sr, rr in zip(stored_rows, replayed_rows):
                    if sr["phase"] != rr["phase"] or sr["event_idx"] != rr["event_idx"]:
                        audit_ok = False
                    for fk in ("t", "brier", "energy", "s_self", "v_val", "p_int", "u1", "l1", "nr0", "nr1", "oe_tot"):
                        arm_err = max(arm_err, abs(float(sr[fk]) - float(rr[fk])))
            else:
                arm_err = float("inf")

            max_abs_err = max(max_abs_err, arm_err)
            ok = audit_ok and arm_err <= 1e-12
            checks.append({
                "seed": seed,
                "arm": arm,
                "n_rows": len(stored_rows),
                "audit_ok": audit_ok,
                "max_abs_err": arm_err,
                "passed": ok,
            })

    report = {
        "kind": KIND,
        "n_audits": len(checks),
        "n_replays": sum(1 for c in checks if c["passed"]),
        "max_abs_err": max_abs_err,
        "all_passed": all(c["passed"] for c in checks),
        "checks": checks,
    }
    save_json(conf_dir / "audit_replay.json", report)
    print(f"[AUDIT NG1 v1.1] {report['n_replays']}/{report['n_audits']} exact replays (max_err={max_abs_err:.2e})", flush=True)
    if not report["all_passed"]:
        raise RuntimeError("Independent audit/replay check failed")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_eng = sub.add_parser("engineering")
    p_eng.add_argument("out_dir", type=Path)
    p_eng.add_argument("--workers", type=int, default=WORKERS)
    p_conf = sub.add_parser("confirmatory")
    p_conf.add_argument("--engineering", type=Path, required=True)
    p_conf.add_argument("out_dir", type=Path)
    p_conf.add_argument("--workers", type=int, default=WORKERS)
    p_aud = sub.add_parser("audit_replay")
    p_aud.add_argument("conf_dir", type=Path)
    args = parser.parse_args()
    if args.cmd == "engineering":
        run_engineering(args.out_dir, args.workers)
    elif args.cmd == "confirmatory":
        run_confirmatory(args.engineering, args.out_dir, args.workers)
    elif args.cmd == "audit_replay":
        run_audit_replay(args.conf_dir)


if __name__ == "__main__":
    main()
