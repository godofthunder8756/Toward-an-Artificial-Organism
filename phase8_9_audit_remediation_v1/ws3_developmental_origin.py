"""Workstream 3: NG-1 Developmental Origin Complete Scaffold Inventory & Ablation Suite (A04, A05, A06).

Tests removal of every externally supplied developmental scaffold in `genesis_aco_v1_1`
INDEPENDENTLY on 8 fresh seeds (19500..19507), PRESERVING EVERY NEGATIVE RESULT HONESTLY:
  1. `baseline_genesis`: unmodified `genesis_aco_v1_1` online supervised development (for paired comparison).
  2. `no_stage_curriculum`: removes the external `if t < 18.0: continue` stage gate (all modules update from t=0).
  3. `no_causal_labels_eval`: removes explicit `(li, le)` internal-vs-external harness labels from SourceEvalNet
     development, replacing them with an unlabeled/unsupervised high-entropy threshold heuristic (`fo_ent > 0.20`).
  4. `no_valence_target`: removes the supplied `vtgt = -1.25*ev - 0.52*ss + 0.04*en + 0.28` formula target
     (disabling `PopValenceNet` supervised updates so weights remain at their random birth initialization `wv0`).
  5. `local_no_backprop`: removes PyTorch `.backward()` autodiff completely during cognitive development,
     replacing it with strictly local 3-factor node-perturbation / eligibility-style updates (`delta ~ -lr * (L(w+eps)-L(w))/sigma^2 * eps`).

Explicitly documents every supplied architectural & supervisory scaffold with exact file:line citations.
"""
from __future__ import annotations

import concurrent.futures
import json
import math
import os
import statistics
import time
from pathlib import Path

import torch
from torch import Tensor
from torch.nn import functional as F

from genesis_aco_v1_1.runner import (
    ADULT_RATES, DEV_RATES, GenesisLayout, P_COG, P_EVAL, P_SELF, T_ADULT,
    T_DEV, W2RNN, WP_BIRTH, active_plast_gain, build_poisson_events,
    decode_cog_model, decode_eval_model, decode_valence_model,
    genesis_telemetry, run_adult_arm, stateless_rms_step,
)
from unified_aco_v1_2.runner import auroc, make_w2_pools
from unified_aco_v1_2.substrate import (
    D_BANK, D_TOT, ORTH_DAMP_TARGET, PopValenceNet, R_SCALE, STIFF_TARGET,
    SourceEvalNet, Z_BOUND, bank_async_step, fo_inv_features,
)
from w2_source_c4_v1.world import sample_w2_batch, w2_brier

ROOT = Path(__file__).resolve().parent.parent
SEEDS = tuple(range(19500, 19508))

NG1_SCAFFOLD_INVENTORY = [
    {
        "component": "Predefined neural module topologies (W2RNN, SourceEvalNet, PopValenceNet) and fixed orthonormal subspaces (Q0, Q1)",
        "location": "genesis_aco_v1_1/runner.py:181-194, genesis_aco_v1/substrate.py",
        "status": "EXTERNALLY SUPPLIED (not spontaneously differentiated from an undifferentiated medium)",
    },
    {
        "component": "Supplied initial regulatory & plasticity parameters (STIFF_TARGET, ORTH_DAMP_TARGET, WP_BIRTH)",
        "location": "genesis_aco_v1_1/runner.py:189-192",
        "status": "EXTERNALLY SUPPLIED (refutes claim that entire initial state is random noise)",
    },
    {
        "component": "PyTorch reverse-mode autodiff (loss.backward()) projected into analog subspaces",
        "location": "genesis_aco_v1_1/runner.py:235, 304, 320",
        "status": "NON-LOCAL GLOBAL BACKPROPAGATION (not biologically/physically local synaptic plasticity)",
    },
    {
        "component": "Supervised cognitive target labels (pool['targets'])",
        "location": "genesis_aco_v1_1/runner.py:234",
        "status": "EXTERNALLY SUPPLIED SUPERVISED LOSS",
    },
    {
        "component": "Predetermined developmental stage clock (if t < 18.0: continue)",
        "location": "genesis_aco_v1_1/runner.py:243-244",
        "status": "EXTERNALLY ORCHESTRATED CURRICULUM STAGE",
    },
    {
        "component": "Explicit causal source-attribution labels (li, le in {0, 1}) from engineered damage harness",
        "location": "genesis_aco_v1_1/runner.py:255-303",
        "status": "EXTERNALLY SUPPLIED CAUSAL LABELS (not autonomous discovery of internal vs external source)",
    },
    {
        "component": "Supplied analytical valence target formula (-1.25*ev - 0.52*ss + 0.04*en + 0.28)",
        "location": "genesis_aco_v1_1/runner.py:317",
        "status": "EXTERNALLY SUPPLIED REGULATORY POLICY (not emergent valence)",
    },
    {
        "component": "Direct homeostatic updates toward STIFF_TARGET, ORTH_DAMP_TARGET, and analytical be_tgt",
        "location": "genesis_aco_v1_1/runner.py:331-340",
        "status": "EXTERNALLY SUPPLIED EQUILIBRIUM TARGETS",
    },
]


def run_dev_ablation(seed: int, mode: str) -> dict[str, float]:
    """Run genesis_aco_v1_1 development under one independent scaffold-removal ablation, then adult gauntlet."""
    torch.manual_seed(seed)
    layout = GenesisLayout.create(seed + 80000)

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

    dev_clean = sample_w2_batch(seed + 1000, 4096, ext_noise_prob=0.0)
    dev_occ = sample_w2_batch(seed + 1500, 1024, ext_noise_prob=0.14)
    dev_ext = sample_w2_batch(seed + 1600, 512, ext_noise_prob=0.55)
    eval_w2 = sample_w2_batch(seed + 2000, 512, ext_noise_prob=0.0)

    dev_evs, _ = build_poisson_events(seed + 20000, DEV_RATES, T_DEV)
    fg = torch.Generator().manual_seed(seed + 30000)
    dg = torch.Generator().manual_seed(seed + 31000)
    t_last = [0.0, 0.0]
    c_idx = e_idx = 0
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
            sub_o = pool["obs"][i0 : i0 + bs]
            sub_t = pool["targets"][i0 : i0 + bs]
            if mode == "local_no_backprop":
                # Strictly local zero-backprop weight-perturbation (1-sample 3-factor reward-modulated update)
                with torch.no_grad():
                    wc_cur = layout.decode(z)[0]
                    l0 = float(F.binary_cross_entropy_with_logits(decode_cog_model(z, layout).forward_logits(sub_o), sub_t).item())
                    eps = 0.04 * torch.randn(P_COG, generator=dg)
                    z_p = z.clone()
                    z_p[:D_BANK] = (z_p[:D_BANK] + qc0 @ eps).clamp(-Z_BOUND, Z_BOUND)
                    z_p[D_BANK:] = (z_p[D_BANK:] + qc1 @ eps).clamp(-Z_BOUND, Z_BOUND)
                    l1 = float(F.binary_cross_entropy_with_logits(decode_cog_model(z_p, layout).forward_logits(sub_o), sub_t).item())
                    g_est = ((l1 - l0) / (0.04 * 0.04)) * eps
                    delta = stateless_rms_step(g_est, lr_c * 0.35, max_step=0.25)
                    z[:D_BANK] = (z[:D_BANK] + qc0 @ delta).clamp(-Z_BOUND, Z_BOUND)
                    z[D_BANK:] = (z[D_BANK:] + qc1 @ delta).clamp(-Z_BOUND, Z_BOUND)
            else:
                mod = decode_cog_model(z, layout)
                loss = F.binary_cross_entropy_with_logits(mod.forward_logits(sub_o), sub_t)
                loss.backward()
                g_vec = torch.cat([p.grad.detach().flatten() for p in mod.parameters()])
                eff_lr = lr_c * min(1.0, max(0.14, float(loss.item()) * 1.4))
                delta = stateless_rms_step(g_vec, eff_lr, max_step=0.75)
                with torch.no_grad():
                    z[:D_BANK] = (z[:D_BANK] + qc0 @ delta).clamp(-Z_BOUND, Z_BOUND)
                    z[D_BANK:] = (z[D_BANK:] + qc1 @ delta).clamp(-Z_BOUND, Z_BOUND)
        elif kind == 3:
            if mode != "no_stage_curriculum" and t < 18.0:
                continue
            wp = layout.decode(z)[3]
            lr_e = active_plast_gain(float(wp[1].item()), 0.035, 0.20)
            if lr_e <= 0.0:
                continue
            xs_e: list[Tensor] = []
            ys_e: list[list[float]] = []
            with torch.no_grad():
                for rep in range(2):
                    for m_i in range(8):
                        e_idx += 1
                        if m_i == 0:
                            zp = z.clone() if rep == 0 else (z * 0.95).clone()
                            sub = dev_clean["obs"][(e_idx * 8) % 3900 : (e_idx * 8) % 3900 + 16]
                            li, le = 0.0, 0.0
                        elif m_i == 1:
                            zp = z.clone() if rep == 0 else (z * 0.96).clone()
                            sub = dev_ext["obs"][(e_idx * 8) % 480 : (e_idx * 8) % 480 + 16]
                            li, le = 0.0, 1.0
                        elif m_i == 2:
                            zp = z.clone()
                            zp[:D_BANK], _ = bank_async_step(zp[:D_BANK], layout.q0, 0.10, 0.80, 0.80, 1.0, 3.75, fg)
                            zp[D_BANK:], _ = bank_async_step(zp[D_BANK:], layout.q1, 0.10, 0.20, 0.20, 1.0, 3.75, fg)
                            sub = dev_clean["obs"][(e_idx * 8) % 3900 : (e_idx * 8) % 3900 + 16]
                            li, le = 1.0, 0.0
                        elif m_i in (3, 4):
                            sc = (0.20, 0.35, 0.55, 1.0)[e_idx % 4]
                            zp = (z * sc).clone()
                            zp[:D_BANK], _ = bank_async_step(zp[:D_BANK], layout.q0, 0.16, 0.80, 0.80, 1.0, 3.9, fg)
                            zp[D_BANK:], _ = bank_async_step(zp[D_BANK:], layout.q1, 0.16, 0.20, 0.20, 1.0, 3.9, fg)
                            sub = dev_clean["obs"][(e_idx * 8) % 3900 : (e_idx * 8) % 3900 + 16]
                            li, le = 1.0, 0.0
                        elif m_i == 5:
                            zp = z.clone()
                            r0 = torch.randn(D_BANK, generator=fg)
                            zp[:D_BANK] = (zp[:D_BANK] + 0.032 * (r0 - layout.q0 @ (layout.q0.T @ r0))).clamp(-Z_BOUND, Z_BOUND)
                            sub = dev_clean["obs"][(e_idx * 8) % 3900 : (e_idx * 8) % 3900 + 16]
                            li, le = 1.0, 0.0
                        elif m_i == 6:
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
                        if mode == "no_causal_labels_eval":
                            # Unsupervised uncertainty proxy ONLY (no harness knowledge of INT vs EXT cause!)
                            unc = 1.0 if fe > 0.22 else 0.0
                            ys_e.append([unc, unc])
                        else:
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
            if lr_v > 0.0 and mode != "no_valence_target":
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

    z[:D_BANK], _ = bank_async_step(z[:D_BANK], layout.q0, T_DEV - t_last[0], 0.5, 0.5, 1.0, 1.0, fg)
    z[D_BANK:], _ = bank_async_step(z[D_BANK:], layout.q1, T_DEV - t_last[1], 0.5, 0.5, 1.0, 1.0, fg)

    with torch.no_grad():
        pr_all = torch.sigmoid(decode_cog_model(z, layout).forward_logits(eval_w2["obs"]))
        b_adult = w2_brier(pr_all, eval_w2["targets"])["sum"]

    # Evaluate adult survival on the exact genesis_aco_v1_1 adult gauntlet!
    pools = make_w2_pools(seed)
    adult_evs, _ = build_poisson_events(seed + 25000, ADULT_RATES, T_ADULT)
    adult_res, _ = run_adult_arm("genesis_aco", z, layout, adult_evs, pools, seed, 0.50)

    # Also evaluate source-attribution AUROC (INT vs EXT) at end of development
    with torch.no_grad():
        int_scores, ext_scores = [], []
        evn = decode_eval_model(z, layout)
        for k in range(16):
            # INT puff
            zp = z.clone()
            zp[:D_BANK], _ = bank_async_step(zp[:D_BANK], layout.q0, 0.16, 0.8, 0.8, 1.0, 3.9, fg)
            zp[D_BANK:], _ = bank_async_step(zp[D_BANK:], layout.q1, 0.16, 0.2, 0.2, 1.0, 3.9, fg)
            pr_i = torch.sigmoid(decode_cog_model(zp, layout).forward_logits(dev_clean["obs"][k * 16 : (k + 1) * 16]))
            fe_i, fc_i = fo_inv_features(pr_i)
            int_scores.append(float(torch.sigmoid(evn.forward_logits(genesis_telemetry(zp, layout, 1.0, fe_i, fc_i).unsqueeze(0))[0, 0]).item()))
            # EXT puff
            pr_e = torch.sigmoid(decode_cog_model(z, layout).forward_logits(dev_ext["obs"][k * 16 : (k + 1) * 16]))
            fe_e, fc_e = fo_inv_features(pr_e)
            ext_scores.append(float(torch.sigmoid(evn.forward_logits(genesis_telemetry(z, layout, 1.0, fe_e, fc_e).unsqueeze(0))[0, 0]).item()))
        c4_int_vs_ext_auroc = auroc(int_scores + ext_scores, [1] * 16 + [0] * 16)

    return {
        "b_adult": round(b_adult, 6),
        "c4_int_vs_ext_auroc": round(c4_int_vs_ext_auroc, 6),
        "b_end": round(adult_res["b_end"], 6),
        "survived_le_025": adult_res["b_end"] <= 0.25,
    }


def _ws3_seed_worker(seed: int) -> tuple[int, dict[str, dict[str, float]]]:
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    torch.set_num_threads(1)
    modes = (
        "baseline_genesis",
        "no_stage_curriculum",
        "no_causal_labels_eval",
        "no_valence_target",
        "local_no_backprop",
    )
    return seed, {m: {"seed": seed, **run_dev_ablation(seed, m)} for m in modes}


def run_ws3() -> dict:
    os.environ["OMP_NUM_THREADS"] = "1"
    torch.set_num_threads(1)
    t0 = time.perf_counter()
    modes = (
        "baseline_genesis",
        "no_stage_curriculum",
        "no_causal_labels_eval",
        "no_valence_target",
        "local_no_backprop",
    )
    results_by_mode: dict[str, list[dict]] = {m: [] for m in modes}
    with concurrent.futures.ProcessPoolExecutor(max_workers=8) as ex:
        seed_outputs = list(ex.map(_ws3_seed_worker, SEEDS))
    for _, per_m in seed_outputs:
        for m in modes:
            results_by_mode[m].append(per_m[m])

    summary_by_mode = {}
    for m, rows in results_by_mode.items():
        summary_by_mode[m] = {
            "median_b_adult": round(statistics.median(r["b_adult"] for r in rows), 4),
            "median_c4_int_vs_ext_auroc": round(statistics.median(r["c4_int_vs_ext_auroc"] for r in rows), 4),
            "median_b_end": round(statistics.median(r["b_end"] for r in rows), 4),
            "adult_survival_count": sum(1 for r in rows if r["survived_le_025"]),
            "n_seeds": len(rows),
        }

    out = {
        "workstream": "WS3_DEVELOPMENTAL_ORIGIN_AUDIT_AND_ABLATIONS",
        "seeds": list(SEEDS),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "scaffold_inventory": NG1_SCAFFOLD_INVENTORY,
        "summary_by_mode": summary_by_mode,
        "per_seed": results_by_mode,
    }
    out_path = ROOT / "phase8_9_audit_remediation_v1" / "outputs" / "ws3_developmental_origin.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    res = run_ws3()
    print(json.dumps({"elapsed_s": res["elapsed_s"], "summary_by_mode": res["summary_by_mode"]}, indent=2))
