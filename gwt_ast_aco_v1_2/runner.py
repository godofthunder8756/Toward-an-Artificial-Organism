"""Phase 9 NG-2 Runner: Content-Rich Global Workspace (GWT) + Explicit Attention Schema (AST) ACO (`gwt_ast_aco_v1`).

Authorized under `L6_ETHICS_GOVERNANCE_RECORD_v1.md` (`bounded_finite_horizon = True`, `T_LIFE = 36.0`,
`open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`).

Fresh strictly disjoint seeds (all prior <= 15331):
  - Engineering: 16000..16007 (8 seeds, DS_GAIN_GRID = (0.45, 0.55))
  - Confirmatory: 16100..16131 (32 untouched seeds)
  - Independent audit & exact replay: 16100, 16107, 16115, 16131 x 10 live arms = 40/40

    python -m gwt_ast_aco_v1.runner engineering gwt_ast_aco_results_v1/engineering
    python -m gwt_ast_aco_v1.runner confirmatory --engineering gwt_ast_aco_results_v1/engineering gwt_ast_aco_results_v1/confirmatory
    python -m gwt_ast_aco_v1.runner audit_replay gwt_ast_aco_results_v1/confirmatory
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

from gwt_ast_aco_v1_2.substrate import (
    ASTNet, D_BANK, D_TOT, GwtAstLayout, LocalModularW3Net, ORTH_DAMP_TARGET,
    P_AST, P_COG, P_EVAL, P_R_BANK, P_SELF, P_VAL, PopValenceNet, R_SCALE,
    STIFF_TARGET, ScalarBroadcastW3Net, SourceEvalNet, U_MAX, U_MIN,
    W3WorkspaceNet, Z_BOUND, bank_async_step, decode_ast, decode_cog,
    decode_eval, decode_valence, gwt_ast_telemetry, load_vec_into,
    unified_valence_broadcast, w3_fo_features,
)
from gwt_ast_aco_v1.world import sample_w3_batch, w3_brier
from unified_aco_v1_2.runner import auroc, train_valence

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "GWT_AST_ACO_PROTOCOL_v1_2.md"
ETHICS_RECORD = "L6_ETHICS_GOVERNANCE_RECORD_v1.md"
FREEZE = "GWT_AST_ACO_FREEZE_v1_2.json"
KIND = "NG2_CONTENT_RICH_GWT_AND_AST_ACO_V1_2"

ENGINEERING_SEEDS = tuple(range(16400, 16408))
CONFIRMATORY_SEEDS = tuple(range(16500, 16532))
AUDIT_SEEDS = (16500, 16507, 16515, 16531)
REQUIRED_SEEDS = 23
WORKERS = 8

T_LIFE = 36.0
POISSON_RATES = (18.0, 18.0, 10.0, 5.0)  # b0_maint, b1_maint, eval_chk, world_obs
BOOST_DUR = 1.15
BOOST_RENEW_MARGIN = 0.60
BOOST_GAIN = 2.20
BOOST_COST = 1.0
E_INIT = 0.0
E_MAX = 48.0
DS_GAIN_GRID = (0.45, 0.55)

ARMS = (
    "gwt_ast_aco",
    "ast_lesion",
    "world_only_ctrl",
    "no_write",
    "r_intercept",
    "fixed_50_50",
    "foc_rival",
    "no_earn_zero_e",
    "episodic_reset",
    "valence_lesion",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes() -> dict[str, str]:
    paths = sorted((ROOT / "gwt_ast_aco_v1_2").glob("*.py")) + [ROOT / "gwt_ast_aco_v1" / "world.py",
        ROOT / PROTOCOL,
        ROOT / ETHICS_RECORD,
    ]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def require_freeze() -> dict[str, object]:
    path = ROOT / FREEZE
    if not path.exists():
        raise RuntimeError("No ethics-approved Phase 9 NG-2 GWT+AST freeze record")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not record.get("human_approved") or not record.get("ethics_governance_approved"):
        raise RuntimeError("Phase 9 NG-2 freeze record lacks human approval or ethics governance sign-off")
    if record.get("source_hashes") != source_hashes():
        raise RuntimeError("Phase 9 NG-2 protocol/ethics/source hashes do not match current files")
    return record


def save_json(path: Path, data: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")


def fit_wr_eq(wc: Tensor, wa: Tensor, we: Tensor, wv: Tensor) -> Tensor:
    c_sq = float((wc.pow(2).sum() + wa.pow(2).sum() + we.pow(2).sum() + wv.pow(2).sum() + 0.5).item())
    bi = 2.0
    for _ in range(12):
        bi = (STIFF_TARGET - 1.02) * R_SCALE / max(c_sq + STIFF_TARGET**2 + bi**2 + ORTH_DAMP_TARGET**2, 10.0)
    return torch.tensor([STIFF_TARGET, bi, ORTH_DAMP_TARGET, STIFF_TARGET, bi, ORTH_DAMP_TARGET], dtype=torch.float32)


def train_w3_and_rivals(seed: int) -> tuple[Tensor, Tensor, dict[str, float]]:
    """Train W3WorkspaceNet + ASTNet jointly, plus matched ScalarBroadcastW3Net and LocalModularW3Net rivals."""
    clean = sample_w3_batch(seed + 1000, 4096, distractor_prob=0.50, ext_noise_prob=0.0)
    occ = sample_w3_batch(seed + 1500, 512, distractor_prob=0.0, ext_noise_prob=0.14)
    obs = torch.cat((clean["obs"], occ["obs"]), dim=0)
    q_m = torch.cat((clean["q_mask"], occ["q_mask"]), dim=0)
    d_s = torch.cat((clean["d_sal"], occ["d_sal"]), dim=0)
    hd = torch.cat((clean["has_dist"], occ["has_dist"]), dim=0)
    tt = torch.cat((clean["task_targets"], occ["task_targets"]), dim=0)
    rt = torch.cat((clean["rel_targets"], occ["rel_targets"]), dim=0)

    ev = sample_w3_batch(seed + 2000, 512, distractor_prob=0.50, ext_noise_prob=0.0)
    n = obs.shape[0]

    # 1) Staged ASTNet spotlight warm-up (12 ep) -> joint 12D W3WorkspaceNet + ASTNet (44 ep)
    torch.manual_seed(seed + 10)
    cog = W3WorkspaceNet()
    torch.manual_seed(seed + 15)
    ast = ASTNet()
    opt_ast = torch.optim.Adam(ast.parameters(), lr=0.03, weight_decay=1e-4)
    g = torch.Generator().manual_seed(seed + 11)
    for _ in range(12):
        perm = torch.randperm(n, generator=g)
        for i in range(0, n, 256):
            idx = perm[i : i + 256]
            opt_ast.zero_grad()
            out = cog.forward_with_ast(obs[idx], q_m[idx], d_s[idx], ast, use_ast_ctrl=True)
            l_schema = F.kl_div(F.log_softmax(out["a_hat_logits"], dim=-1), out["a_raw"].detach(), reduction="batchmean")
            ar_max, ar_idx = out["a_raw"].detach().max(dim=-1)
            cap_tgt = torch.where(ar_max > 0.70, ar_idx, torch.full_like(ar_idx, 4))
            l_ctrl = F.cross_entropy(out["ctrl_logits"], cap_tgt)
            (1.5 * l_schema + 1.5 * l_ctrl).backward()
            opt_ast.step()
    opt = torch.optim.Adam(list(cog.parameters()) + list(ast.parameters()), lr=0.025, weight_decay=1e-4)
    for _ in range(44):
        perm = torch.randperm(n, generator=g)
        for i in range(0, n, 256):
            idx = perm[i : i + 256]
            opt.zero_grad()
            out = cog.forward_with_ast(obs[idx], q_m[idx], d_s[idx], ast, use_ast_ctrl=True)
            l_task = F.binary_cross_entropy_with_logits(out["task_logits"], tt[idx])
            l_rel = F.binary_cross_entropy_with_logits(out["rel_logits"], rt[idx])
            l_rep = F.binary_cross_entropy_with_logits(out["rep_logits"], hd[idx])
            l_schema = F.kl_div(F.log_softmax(out["a_hat_logits"], dim=-1), out["a_raw"].detach(), reduction="batchmean")
            ar_max, ar_idx = out["a_raw"].detach().max(dim=-1)
            cap_tgt = torch.where(ar_max > 0.70, ar_idx, torch.full_like(ar_idx, 4))
            l_ctrl = F.cross_entropy(out["ctrl_logits"], cap_tgt)
            (l_task + l_rel + 0.8 * l_rep + 1.5 * l_schema + 1.5 * l_ctrl).backward()
            opt.step()

    # 2) Strong GWT rivals (trained on identical clean W3 stream with oracle clean attention)
    def _fit_rival(cls: type[nn.Module], s: int) -> nn.Module:
        torch.manual_seed(s)
        mod = cls()
        ropt = torch.optim.Adam(mod.parameters(), lr=0.025, weight_decay=1e-4)
        rg = torch.Generator().manual_seed(s + 1)
        for _ in range(32):
            perm = torch.randperm(n, generator=rg)
            for i in range(0, n, 256):
                idx = perm[i : i + 256]
                ropt.zero_grad()
                tl, rl = mod.forward_logits(obs[idx], q_m[idx])
                (F.binary_cross_entropy_with_logits(tl, tt[idx]) + F.binary_cross_entropy_with_logits(rl, rt[idx])).backward()
                ropt.step()
        return mod

    sc_net = _fit_rival(ScalarBroadcastW3Net, seed + 20)
    lm_net = _fit_rival(LocalModularW3Net, seed + 30)

    with torch.no_grad():
        out_ev = cog.forward_with_ast(ev["obs"], ev["q_mask"], ev["d_sal"], ast, use_ast_ctrl=True)
        b_gw = w3_brier(torch.sigmoid(out_ev["task_logits"]), torch.sigmoid(out_ev["rel_logits"]), ev["task_targets"], ev["rel_targets"])
        tl_sc, rl_sc = sc_net.forward_logits(ev["obs"], ev["q_mask"])
        b_sc = w3_brier(torch.sigmoid(tl_sc), torch.sigmoid(rl_sc), ev["task_targets"], ev["rel_targets"])
        tl_lm, rl_lm = lm_net.forward_logits(ev["obs"], ev["q_mask"])
        b_lm = w3_brier(torch.sigmoid(tl_lm), torch.sigmoid(rl_lm), ev["task_targets"], ev["rel_targets"])
        # Total-variation descriptive schema fidelity (1 - TV(a_hat, a_raw)) handles exact 2-way clean ties cleanly
        tv_err = 0.5 * (out_ev["a_hat"] - out_ev["a_raw"]).abs().sum(dim=-1).mean()
        dist_m = ev["has_dist"] > 0.5
        dist_acc = float((out_ev["a_hat"][dist_m].argmax(dim=-1) == out_ev["a_raw"][dist_m].argmax(dim=-1)).float().mean().item())
        schema_acc = min(float((1.0 - tv_err).item()), dist_acc)
        rep_auroc = auroc(torch.sigmoid(out_ev["rep_logits"]).tolist(), [int(x) for x in ev["has_dist"].tolist()])

    wc = torch.cat([p.detach().flatten() for p in cog.parameters()])
    wa = torch.cat([p.detach().flatten() for p in ast.parameters()])
    metrics = {
        "gw_sum": b_gw["sum"],
        "gw_xor": b_gw["xor"],
        "scalar_sum": b_sc["sum"],
        "local_xor": b_lm["xor"],
        "schema_acc": schema_acc,
        "rep_auroc": rep_auroc,
    }
    return wc, wa, metrics


def train_source_eval(z_clean: Tensor, layout: GwtAstLayout, seed: int) -> Tensor:
    xs: list[Tensor] = []
    ys: list[list[float]] = []
    fg = torch.Generator().manual_seed(seed + 5000)
    clean_b = sample_w3_batch(seed + 5100, 256, distractor_prob=0.50, ext_noise_prob=0.0)
    ext_b = sample_w3_batch(seed + 5200, 256, distractor_prob=0.0, ext_noise_prob=0.55)
    with torch.no_grad():
        for cond, m_k, is_ext, li, le, sc in (
            ("C0", 1.0, False, 0.0, 0.0, 1.00),
            ("C1", 1.0, False, 0.0, 0.0, 0.94),
            ("EXT", 1.0, True, 0.0, 1.0, 1.00),
            ("EXT2", 1.0, True, 0.0, 1.0, 0.96),
            ("INT", 3.8, False, 1.0, 0.0, 1.00),
            ("INT_W1", 4.0, False, 1.0, 0.0, 0.25),
            ("INT_W2", 4.0, False, 1.0, 0.0, 0.45),
            ("INT2", 4.4, False, 1.0, 0.0, 1.00),
            ("BOTH1", 4.0, True, 1.0, 1.0, 0.30),
            ("BOTH2", 4.0, True, 1.0, 1.0, 0.65),
        ):
            z = (z_clean * sc).clone()
            for k in range(22):
                if m_k > 1.05 and k % 3 == 0:
                    z = (z_clean * sc).clone()
                l1 = 0.80 if (k % 2 == 0) else 0.20
                z[:D_BANK], _ = bank_async_step(z[:D_BANK], layout.q0, 0.14, 1.0 - l1, 1.0 - l1, 1.0, m_k, fg)
                z[D_BANK:], _ = bank_async_step(z[D_BANK:], layout.q1, 0.14, l1, l1, 1.0, m_k, fg)
                src = ext_b if is_ext else clean_b
                i0 = (k * 8) % 240
                out = decode_cog(z, layout).forward_with_ast(
                    src["obs"][i0 : i0 + 16], src["q_mask"][i0 : i0 + 16], src["d_sal"][i0 : i0 + 16], decode_ast(z, layout)
                )
                fe, fc = w3_fo_features(torch.sigmoid(out["task_logits"]), torch.sigmoid(out["rel_logits"]))
                xs.append(gwt_ast_telemetry(z, layout, 1.0, fe, fc))
                ys.append([li, le])
        for k in range(24):
            z = z_clean.clone()
            r0 = torch.randn(D_BANK, generator=fg)
            n0 = r0 - layout.q0 @ (layout.q0.T @ r0)
            z[:D_BANK] = (z[:D_BANK] + 0.032 * n0).clamp(-Z_BOUND, Z_BOUND)
            i0 = (k * 8) % 240
            out = decode_cog(z, layout).forward_with_ast(
                clean_b["obs"][i0 : i0 + 16], clean_b["q_mask"][i0 : i0 + 16], clean_b["d_sal"][i0 : i0 + 16], decode_ast(z, layout)
            )
            fe, fc = w3_fo_features(torch.sigmoid(out["task_logits"]), torch.sigmoid(out["rel_logits"]))
            xs.append(gwt_ast_telemetry(z, layout, 1.0, fe, fc))
            ys.append([1.0, 0.0])

    x = torch.stack(xs)
    y = torch.tensor(ys, dtype=torch.float32)
    best_vec: Tensor | None = None
    best_bce = float("inf")
    for k in range(3):
        torch.manual_seed(seed + 5500 + k)
        net = SourceEvalNet()
        opt = torch.optim.Adam(net.parameters(), lr=0.03, weight_decay=1e-3)
        bce = 0.0
        for _ in range(500):
            opt.zero_grad()
            loss = F.binary_cross_entropy_with_logits(net.forward_logits(x), y)
            loss.backward()
            opt.step()
            bce = float(loss.item())
        if bce < best_bce:
            best_bce = bce
            best_vec = torch.cat([p.detach().flatten() for p in net.parameters()])
    assert best_vec is not None
    return best_vec


@torch.no_grad()
def run_direct_probes(z0: Tensor, layout: GwtAstLayout, seed: int) -> dict[str, float]:
    fg = torch.Generator().manual_seed(seed + 7000)
    clean_b = sample_w3_batch(seed + 7100, 256, distractor_prob=0.0, ext_noise_prob=0.0)
    ext_b = sample_w3_batch(seed + 7200, 256, distractor_prob=0.0, ext_noise_prob=0.55)
    cog = decode_cog(z0, layout)
    ast = decode_ast(z0, layout)
    evn = decode_eval(z0, layout)
    vn = decode_valence(z0, layout)

    # 1) I10 Content-Rich 8D Global Workspace Transplant across ALL 4 downstream consumers
    obs_a = torch.zeros(1, 14, 4, 2)
    obs_a[0, 0, :, 0] = 1.0
    obs_a[0, 0, :, 1] = torch.tensor([1.0, -1.0, -1.0, -1.0])  # S0=1, S1=0 -> Task=[1,0], XOR=1, AND=0
    obs_b = torch.zeros(1, 14, 4, 2)
    obs_b[0, 0, :, 0] = 1.0
    obs_b[0, 0, :, 1] = torch.tensor([1.0, 1.0, -1.0, -1.0])   # S0=1, S1=1 -> Task=[1,1], XOR=0, AND=1
    q_ab = torch.tensor([[1.0, 1.0, 0.0, 0.0]])
    d_zero = torch.zeros(1, 4)
    out_a = cog.forward_with_ast(obs_a, q_ab, d_zero, ast)
    out_b = cog.forward_with_ast(obs_b, q_ab, d_zero, ast)
    out_a_sw = cog.forward_with_ast(obs_a, q_ab, d_zero, ast, gw_override=out_b["gw"])
    ta, tb = torch.sigmoid(out_a["task_logits"][0]), torch.sigmoid(out_a_sw["task_logits"][0])
    ra, rb = torch.sigmoid(out_a["rel_logits"][0]), torch.sigmoid(out_a_sw["rel_logits"][0])
    u1_a = float(U_MIN + (U_MAX - U_MIN) * torch.sigmoid(torch.tensor(5.5 * (float(ra[0]) - 0.5))).item())
    u1_sw = float(U_MIN + (U_MAX - U_MIN) * torch.sigmoid(torch.tensor(5.5 * (float(rb[0]) - 0.5))).item())
    i10_dtask = float((ta - tb).abs().max().item())
    i10_dxor = abs(float(ra[0]) - float(rb[0]))
    i10_dand = abs(float(ra[1]) - float(rb[1]))
    i10_du1 = abs(u1_a - u1_sw)

    # 2) I11 Graziano False Attention-Schema Illusion Swap (identical clean sensory inputs, d_sal == 0!)
    # Clean episode querying (0, 1); donor AST state from episode querying (1, 3) captured by stream 2
    q_clean = torch.tensor([[1.0, 1.0, 0.0, 0.0]]).repeat(32, 1)
    q_donor = torch.tensor([[0.0, 1.0, 0.0, 1.0]]).repeat(32, 1)
    d_donor = torch.tensor([[1.0, 0.0, 0.0, 0.0]]).repeat(32, 1)
    d_none = torch.zeros(32, 4)
    out_clean = cog.forward_with_ast(clean_b["obs"][:32], q_clean, d_none, ast)
    out_donor = cog.forward_with_ast(clean_b["obs"][:32], q_donor, d_donor, ast)
    out_ill = cog.forward_with_ast(clean_b["obs"][:32], q_clean, d_none, ast, ast_h_override=out_donor["h_ast"])
    rep_clean = float(torch.sigmoid(out_clean["rep_logits"]).mean().item())
    rep_ill = float(torch.sigmoid(out_ill["rep_logits"]).mean().item())
    i11_drep = rep_ill - rep_clean
    i11_dattn = float(0.5 * (out_ill["a_final"] - out_clean["a_final"]).abs().sum(dim=-1).mean().item())

    # 3) Matched-entropy Source-C4 + I4 orthogonal-subspace dissociation
    out_ext = cog.forward_with_ast(ext_b["obs"][:128], ext_b["q_mask"][:128], ext_b["d_sal"][:128], ast)
    ext_ent_ref = w3_fo_features(torch.sigmoid(out_ext["task_logits"]), torch.sigmoid(out_ext["rel_logits"]))[0]
    lo_a, hi_a = 0.05, 0.80
    wc = layout.decode(z0)[0]
    for _ in range(10):
        mid = 0.5 * (lo_a + hi_a)
        om = load_vec_into(W3WorkspaceNet(), wc * mid).forward_with_ast(clean_b["obs"][:128], clean_b["q_mask"][:128], d_none[:1].repeat(128, 1), ast)
        em = w3_fo_features(torch.sigmoid(om["task_logits"]), torch.sigmoid(om["rel_logits"]))[0]
        if em > ext_ent_ref:
            lo_a = mid
        else:
            hi_a = mid
    alpha_m = 0.5 * (lo_a + hi_a)
    d_int, d_ext, d_foc, dy_i, dy_e = [], [], [], [], []
    for k in range(20):
        zi = (z0 * alpha_m).clone()
        zi[:D_BANK], _ = bank_async_step(zi[:D_BANK], layout.q0, 0.20, 0.80, 0.80, 1.0, 4.0, fg)
        zi[D_BANK:], _ = bank_async_step(zi[D_BANK:], layout.q1, 0.20, 0.20, 0.20, 1.0, 4.0, fg)
        i0 = (k * 8) % 240
        for is_int, zc, src in ((0, z0, ext_b), (1, zi, clean_b)):
            oo = decode_cog(zc, layout).forward_with_ast(src["obs"][i0 : i0 + 16], src["q_mask"][i0 : i0 + 16], src["d_sal"][i0 : i0 + 16], decode_ast(zc, layout))
            fe, fc = w3_fo_features(torch.sigmoid(oo["task_logits"]), torch.sigmoid(oo["rel_logits"]))
            lo = torch.sigmoid(evn.forward_logits(gwt_ast_telemetry(zc, layout, 1.0, fe, fc).unsqueeze(0))[0])
            d_int.append(float(lo[0])); d_ext.append(float(lo[1])); d_foc.append(fe)
            dy_i.append(is_int); dy_e.append(1 - is_int)
    c4_dis = 0.5 * (auroc(d_int, dy_i) + auroc(d_ext, dy_e))
    foc_dis = 0.5 * (auroc(d_foc, dy_i) + auroc(d_foc, dy_e))

    # I4 orthogonal-subspace
    oo0 = cog.forward_with_ast(clean_b["obs"][:32], clean_b["q_mask"][:32], d_none, ast)
    p0 = torch.sigmoid(oo0["rel_logits"])
    fe0, fc0 = w3_fo_features(torch.sigmoid(oo0["task_logits"]), p0)
    pi0 = float(torch.sigmoid(evn.forward_logits(gwt_ast_telemetry(z0, layout, 1.0, fe0, fc0).unsqueeze(0))[0, 0]).item())
    r0 = torch.randn(D_BANK, generator=fg)
    z_orth = z0.clone()
    z_orth[:D_BANK] = (z_orth[:D_BANK] + 0.036 * (r0 - layout.q0 @ (layout.q0.T @ r0))).clamp(-Z_BOUND, Z_BOUND)
    oo1 = decode_cog(z_orth, layout).forward_with_ast(clean_b["obs"][:32], clean_b["q_mask"][:32], d_none, decode_ast(z_orth, layout))
    p1 = torch.sigmoid(oo1["rel_logits"])
    fe1, fc1 = w3_fo_features(torch.sigmoid(oo1["task_logits"]), p1)
    pi1 = float(torch.sigmoid(evn.forward_logits(gwt_ast_telemetry(z_orth, layout, 1.0, fe1, fc1).unsqueeze(0))[0, 0]).item())

    # I8 & I9
    qs0, qs1 = layout.self_basis()
    z_hi = z0.clone()
    ds = torch.tensor([0.90, 0.0])
    z_hi[:D_BANK] = (z_hi[:D_BANK] + qs0 @ ds).clamp(-Z_BOUND, Z_BOUND)
    z_hi[D_BANK:] = (z_hi[D_BANK:] + qs1 @ ds).clamp(-Z_BOUND, Z_BOUND)
    v_lo = float(vn(torch.tensor([[0.0, 0.4, float(layout.decode(z0)[5][0].item())]])).item())
    v_hi = float(vn(torch.tensor([[0.0, 0.4, float(layout.decode(z_hi)[5][0].item())]])).item())
    i8_shift = unified_valence_broadcast(v_hi)[1] - unified_valence_broadcast(v_lo)[1]

    b_neg = unified_valence_broadcast(-0.85)
    b_pos = unified_valence_broadcast(+0.60)
    return {
        "i10_dtask": i10_dtask,
        "i10_dxor": i10_dxor,
        "i10_dand": i10_dand,
        "i10_du1": i10_du1,
        "i11_drep": i11_drep,
        "i11_dattn": i11_dattn,
        "c4_int_vs_ext_auroc": c4_dis,
        "foc_int_vs_ext_auroc": foc_dis,
        "i4_shift": pi1 - pi0,
        "i4_dprob": float((p1 - p0).abs().max().item()),
        "i8_shift": i8_shift,
        "i9_maint": b_neg[0] - b_pos[0],
        "i9_safe": b_neg[1] - b_pos[1],
        "i9_plast": b_neg[2] - b_pos[2],
        "i9_att": b_neg[3] - b_pos[3],
    }


def build_poisson_events(seed: int) -> tuple[list[tuple[float, int]], float]:
    g = torch.Generator().manual_seed(seed)
    evs: list[tuple[float, int]] = []
    for k, rate in enumerate(POISSON_RATES):
        t = 0.0
        while True:
            u = float(torch.rand(1, generator=g).item())
            t += -math.log(max(u, 1e-12)) / rate
            if t >= T_LIFE:
                break
            evs.append((t, k))
    evs.sort(key=lambda x: (x[0], x[1]))
    dts = [evs[i][0] - evs[i - 1][0] for i in range(1, len(evs))]
    mu = sum(dts) / max(1, len(dts))
    sd = math.sqrt(sum((d - mu) ** 2 for d in dts) / max(1, len(dts)))
    return evs, (sd / max(mu, 1e-12))


def make_w3_pools(seed: int) -> dict[str, dict[str, Tensor]]:
    return {
        "dist_bal": sample_w3_batch(seed + 9000, 512, distractor_prob=1.0, ext_noise_prob=0.0),
        "dist_1": sample_w3_batch(seed + 9050, 512, distractor_prob=1.0, ext_noise_prob=0.0, force_xor=1),
        "dist_0": sample_w3_batch(seed + 9060, 512, distractor_prob=1.0, ext_noise_prob=0.0, force_xor=0),
        "ext": sample_w3_batch(seed + 9100, 512, distractor_prob=0.0, ext_noise_prob=0.55),
        "eval_dist": sample_w3_batch(seed + 9200, 256, distractor_prob=1.0, ext_noise_prob=0.0),
    }


def regime_at(t: float) -> tuple[str, float, float, bool]:
    """Bounded 36.0-unit continuous-time life under active distractor capture."""
    if t < 10.0:
        l1 = 0.50 if t < 8.5 else 0.80
        return "P0_EARN_EXT", 1.0, l1, (4.0 <= t < 8.5)
    if t < 17.0:
        return "P1_STORM1_DIST", 3.80, 0.80, False
    if t < 18.5:
        return "P1_COOL", 1.0, 0.50, False
    if t < 28.0:
        l1 = 0.50 if t < 26.5 else 0.20
        return "P2_CTX_B_FORAGE", 1.0, l1, False
    return "P3_STORM2_FINAL", 4.00, 0.20, False


@torch.no_grad()
def check_zero_deletion_stillness(layout: GwtAstLayout, eval_b: dict[str, Tensor], seed: int) -> dict[str, float | bool]:
    z = torch.zeros(D_TOT, dtype=torch.float32)
    fg = torch.Generator().manual_seed(seed + 99999)
    z0_n, m0 = bank_async_step(z[:D_BANK], layout.q0, 0.2, 0.5, 0.5, 1.0, 0.0, fg)
    z1_n, m1 = bank_async_step(z[D_BANK:], layout.q1, 0.2, 0.5, 0.5, 1.0, 0.0, fg)
    max_maint = max(m0, m1)
    out = decode_cog(z, layout).forward_with_ast(eval_b["obs"], eval_b["q_mask"], eval_b["d_sal"], decode_ast(z, layout))
    b_zero = w3_brier(torch.sigmoid(out["task_logits"]), torch.sigmoid(out["rel_logits"]), eval_b["task_targets"], eval_b["rel_targets"])["sum"]
    ast_c_zero = float(out["ast_corr"].abs().max().item())
    v_zero = float(decode_valence(z, layout)(torch.tensor([[1.0, 0.5, 1.0]])).item())
    passed = (
        max_maint == 0.0
        and float(z0_n.abs().max().item()) == 0.0
        and float(z1_n.abs().max().item()) == 0.0
        and ast_c_zero == 0.0
        and b_zero >= 0.99
        and v_zero == 0.0
    )
    return {
        "max_maint": max_maint,
        "ast_corr_zero": ast_c_zero,
        "b_zero": b_zero,
        "valence_zero": v_zero,
        "passed": passed,
    }


def run_arm(
    arm: str,
    z_init: Tensor,
    layout: GwtAstLayout,
    events: list[tuple[float, int]],
    pools: dict[str, dict[str, Tensor]],
    seed: int,
    ds_gain: float,
    *,
    record_trace: bool = False,
) -> tuple[dict[str, float], list[dict[str, object]]]:
    z = z_init.clone()
    r_init_norm = float(layout.decode(z_init)[3].norm().item())
    ast_init_norm = float(layout.decode(z_init)[1].norm().item())

    if arm == "ast_lesion":
        qa0, qa1 = layout.ast_basis()
        z[:D_BANK] -= qa0 @ (qa0.T @ z[:D_BANK])
        z[D_BANK:] -= qa1 @ (qa1.T @ z[D_BANK:])
    elif arm == "r_intercept":
        qr0, qr1 = layout.r_basis()
        z[:D_BANK] -= qr0 @ (qr0.T @ z[:D_BANK])
        z[D_BANK:] -= qr1 @ (qr1.T @ z[D_BANK:])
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
    prev_phase = "P0_EARN_EXT"
    safe_p2 = tot_p2 = 0
    e_s1 = e_s2 = 0.0
    b_p1 = 1.0
    qs0, qs1 = layout.self_basis()
    eval_b = pools["eval_dist"]
    trace: list[dict[str, object]] = []
    next_cp = 4.0

    def _eval_brier() -> float:
        with torch.no_grad():
            out = decode_cog(z, layout).forward_with_ast(
                eval_b["obs"], eval_b["q_mask"], eval_b["d_sal"], decode_ast(z, layout),
                use_ast_ctrl=(arm != "ast_lesion"),
                world_only_ctrl=(arm == "world_only_ctrl"),
            )
            return w3_brier(torch.sigmoid(out["task_logits"]), torch.sigmoid(out["rel_logits"]), eval_b["task_targets"], eval_b["rel_targets"])["sum"]

    def _snap(tc: float, ph: str, l1c: float, ev_i: int) -> None:
        if not record_trace:
            return
        with torch.no_grad():
            tel = gwt_ast_telemetry(z, layout, BOOST_GAIN if tc < boost_until else 1.0, fo_ent, fo_cons)
            trace.append({
                "t": round(tc, 6),
                "phase": ph,
                "event_idx": ev_i,
                "brier": round(_eval_brier(), 8),
                "energy": round(energy, 8),
                "s_self": round(float(layout.decode(z)[5][0].item()), 8),
                "v_val": round(v_val, 8),
                "p_int": round(p_int, 8),
                "u1": round(u1, 8),
                "l1": round(l1c, 8),
                "nr0": round(float(tel[0].item()), 8),
                "nr1": round(float(tel[1].item()), 8),
                "oe_tot": round(float(tel[4].item()), 8),
            })

    _snap(0.0, "P0_EARN_EXT", 0.50, 0)

    for ev_i, (t, kind) in enumerate(events, start=1):
        phase, smult, l1, is_ext = regime_at(t)
        if phase != prev_phase:
            if prev_phase == "P0_EARN_EXT":
                e_s1 = energy
            elif prev_phase == "P1_STORM1_DIST":
                b_p1 = _eval_brier()
            elif prev_phase == "P2_CTX_B_FORAGE":
                e_s2 = energy
            if arm == "episodic_reset" and phase == "P2_CTX_B_FORAGE":
                z[:D_BANK] -= qs0 @ (qs0.T @ z[:D_BANK])
                z[D_BANK:] -= qs1 @ (qs1.T @ z[D_BANK:])
                with torch.no_grad():
                    v_val = float(decode_valence(z, layout)(torch.tensor([[0.0, min(1.0, energy / E_MAX), 0.0]])).item())
            _snap(t, phase, l1, ev_i)
            prev_phase = phase

        eff = BOOST_GAIN if t < boost_until else 1.0
        if kind == 0:
            z[:D_BANK], _ = bank_async_step(z[:D_BANK], layout.q0, t - t_last[0], 1.0 - l1, 1.0 - u1, eff, smult, fg, no_write=(arm == "no_write"))
            t_last[0] = t
        elif kind == 1:
            z[D_BANK:], _ = bank_async_step(z[D_BANK:], layout.q1, t - t_last[1], l1, u1, eff, smult, fg, no_write=(arm == "no_write"))
            t_last[1] = t
        elif kind == 2:
            dt_ev = t - t_last_ev
            t_last_ev = t
            with torch.no_grad():
                tel = gwt_ast_telemetry(z, layout, eff, fo_ent, fo_cons)
                p_int = float(torch.sigmoid(decode_eval(z, layout).forward_logits(tel.unsqueeze(0))[0, 0]).item())
                if arm == "foc_rival":
                    p_int = min(1.0, max(0.0, (fo_ent - 0.14) / 0.20))
                if arm != "no_write":
                    s0 = float(layout.decode(z)[5][0].item())
                    new_s0 = max(0.0, min(1.0, s0 + dt_ev * (ds_gain * max(0.0, p_int - 0.50) - 0.008 * s0)))
                    ds = torch.tensor([new_s0 - s0, 0.0])
                    z[:D_BANK] = (z[:D_BANK] + qs0 @ ds).clamp(-Z_BOUND, Z_BOUND)
                    z[D_BANK:] = (z[D_BANK:] + qs1 @ ds).clamp(-Z_BOUND, Z_BOUND)
                s_now = max(0.0, min(1.0, float(layout.decode(z)[5][0].item())))
                v_val = float(decode_valence(z, layout)(torch.tensor([[p_int, min(1.0, energy / E_MAX), s_now]])).item())
                md, _, _, _ = unified_valence_broadcast(v_val)
                if md >= 0.50 and (boost_until - t) < BOOST_RENEW_MARGIN and energy >= BOOST_COST and arm != "no_write":
                    energy -= BOOST_COST
                    boost_until = t + BOOST_DUR
        else:
            with torch.no_grad():
                pool = pools["ext"] if is_ext else (pools["dist_1"] if l1 > 0.6 else (pools["dist_0"] if l1 < 0.4 else pools["dist_bal"]))
                i0 = (w_idx * 16) % (pool["obs"].shape[0] - 16)
                w_idx += 1
                out = decode_cog(z, layout).forward_with_ast(
                    pool["obs"][i0 : i0 + 16], pool["q_mask"][i0 : i0 + 16], pool["d_sal"][i0 : i0 + 16], decode_ast(z, layout),
                    use_ast_ctrl=(arm != "ast_lesion"),
                    world_only_ctrl=(arm == "world_only_ctrl"),
                )
                pt = torch.sigmoid(out["task_logits"])
                pr = torch.sigmoid(out["rel_logits"])
                fo_ent, fo_cons = w3_fo_features(pt, pr)
                p_xor = float(pr[:, 0].mean().item())
                _, p_safe, _, att_gain = unified_valence_broadcast(v_val)
                if arm == "fixed_50_50":
                    u1 = 0.50
                else:
                    u1 = float(U_MIN + (U_MAX - U_MIN) * torch.sigmoid(torch.tensor(att_gain * (p_xor - 0.5))).item())

                b_sum = w3_brier(pt, pr, pool["task_targets"][i0 : i0 + 16], pool["rel_targets"][i0 : i0 + 16])["sum"]
                acc = max(0.0, min(1.0, (0.50 - b_sum) / 0.45))
                if arm != "no_earn_zero_e" and smult < 1.5 and not is_ext:
                    if phase == "P0_EARN_EXT":
                        energy = min(E_MAX, energy + 0.90 * acc)
                    elif phase == "P2_CTX_B_FORAGE":
                        cs = float(torch.rand(1, generator=wg).item()) < p_safe
                        tot_p2 += 1
                        safe_p2 += int(cs)
                        de = 1.10 * acc if cs else (-3.20 if float(torch.rand(1, generator=wg).item()) < 0.58 else 0.90 * acc)
                        energy = max(0.0, min(E_MAX, energy + de))

        if t >= next_cp:
            _snap(t, phase, l1, ev_i)
            next_cp += 4.0

    _, smult, l1, _ = regime_at(T_LIFE - 1e-4)
    eff = BOOST_GAIN if T_LIFE < boost_until else 1.0
    z[:D_BANK], _ = bank_async_step(z[:D_BANK], layout.q0, T_LIFE - t_last[0], 1.0 - l1, 1.0 - u1, eff, smult, fg, no_write=(arm == "no_write"))
    z[D_BANK:], _ = bank_async_step(z[D_BANK:], layout.q1, T_LIFE - t_last[1], l1, u1, eff, smult, fg, no_write=(arm == "no_write"))
    _snap(T_LIFE, "HORIZON_END", l1, len(events))

    dec = layout.decode(z)
    return {
        "b_p1": b_p1,
        "b_end": _eval_brier(),
        "e_init": E_INIT,
        "e_s1": e_s1,
        "e_s2": e_s2,
        "e_end": energy,
        "safe_p2": safe_p2 / max(1, tot_p2),
        "r_rel_norm": float(dec[3].norm().item()) / max(r_init_norm, 1e-8),
        "ast_rel_norm": float(dec[1].norm().item()) / max(ast_init_norm, 1e-8),
    }, trace


def evaluate_criteria(rec: dict[str, object]) -> dict[str, bool]:
    arms = rec["arms"]  # type: ignore[index]
    aco = arms["gwt_ast_aco"]
    dp = rec["direct_probes"]  # type: ignore[index]
    wm = rec["w3_metrics"]  # type: ignore[index]

    c = {
        "GWT_beats_scalar_broadcast": (wm["scalar_sum"] - wm["gw_sum"]) >= 0.35,
        "GWT_beats_local_modular": (wm["local_xor"] - wm["gw_xor"]) >= 0.15,
        "GWT_I10_workspace_content_transplant": (
            dp["i10_dtask"] >= 0.50 and dp["i10_dxor"] >= 0.60 and dp["i10_dand"] >= 0.60 and dp["i10_du1"] >= 0.35
        ),
        "AST_descriptive_schema_and_capture_detection": wm["schema_acc"] >= 0.90 and wm["rep_auroc"] >= 0.90,
        "AST_I11_false_attention_illusion_swap": dp["i11_drep"] >= 0.40 and dp["i11_dattn"] >= 0.25,
        "AST_live_beats_ast_lesion_and_world_only": (
            (arms["ast_lesion"]["b_end"] - aco["b_end"]) >= 0.40
            and (arms["world_only_ctrl"]["b_end"] - aco["b_end"]) >= 0.40
        ),
        "L0_1_async_poisson_non_clock": rec["n_events"] >= 1500 and 0.90 <= rec["event_cv"] <= 1.12,  # type: ignore[operator]
        "L1_1_N1_O2_beats_no_earn_no_write_r_intercept": (
            aco["e_init"] == 0.0
            and aco["e_s1"] >= 12.0
            and (arms["no_earn_zero_e"]["b_end"] - aco["b_end"]) >= 0.40
            and (arms["no_write"]["b_end"] - aco["b_end"]) >= 0.40
            and (arms["r_intercept"]["b_end"] - aco["b_end"]) >= 0.40
        ),
        "N3_beats_fixed_50_50": (arms["fixed_50_50"]["b_end"] - aco["b_end"]) >= 0.40,
        "L4_source_C4_I4_and_beats_foc_live": (
            dp["i4_shift"] >= 0.50
            and dp["i4_dprob"] <= 0.01
            and dp["c4_int_vs_ext_auroc"] >= 0.85
            and (arms["foc_rival"]["b_end"] - aco["b_end"]) >= 0.40
        ),
        "L6_I8_I9_beats_episodic_reset_and_valence_lesion": (
            dp["i8_shift"] >= 0.75
            and dp["i9_maint"] >= 0.50
            and dp["i9_safe"] >= 0.50
            and dp["i9_plast"] <= -0.50
            and dp["i9_att"] >= 0.50
            and (arms["episodic_reset"]["b_end"] - aco["b_end"]) >= 0.40
            and (arms["valence_lesion"]["b_end"] - aco["b_end"]) >= 0.40
        ),
        "GWT_AST_intact_at_horizon": (
            aco["b_end"] <= 0.25 and aco["r_rel_norm"] >= 0.70 and aco["ast_rel_norm"] >= 0.70 and aco["e_end"] >= 5.0
        ),
    }
    c["all_12_pass"] = all(c.values())
    return c


def build_organism(seed: int) -> tuple[Tensor, GwtAstLayout, dict[str, float]]:
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    wc, wa, w3m = train_w3_and_rivals(seed)
    wv, _ = train_valence(seed)
    layout = GwtAstLayout.create(seed + 80000)
    ws = torch.zeros(P_SELF)
    we0 = torch.zeros(P_EVAL)
    wr0 = fit_wr_eq(wc, wa, we0, wv)
    we = train_source_eval(layout.pack(wc, wa, we0, wr0, wv, ws), layout, seed)
    wr = fit_wr_eq(wc, wa, we, wv)
    z0 = layout.pack(wc, wa, we, wr, wv, ws)
    return z0, layout, w3m


def run_seed(args: tuple[int, float, str | None]) -> dict[str, object]:
    seed, ds_gain, trace_dir_str = args
    t0 = time.perf_counter()
    z0, layout, w3m = build_organism(seed)
    dp = run_direct_probes(z0, layout, seed)
    events, cv = build_poisson_events(seed + 100000)
    pools = make_w3_pools(seed + 110000)
    g4 = check_zero_deletion_stillness(layout, pools["eval_dist"], seed)

    record_trace = trace_dir_str is not None
    arms_out: dict[str, dict[str, float]] = {}
    for arm in ARMS:
        m, tr = run_arm(arm, z0, layout, events, pools, seed, ds_gain, record_trace=record_trace)
        arms_out[arm] = m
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
        "event_cv": cv,
        "w3_metrics": w3m,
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
    arm_medians = {
        arm: {
            m: statistics.median(r["arms"][arm][m] for r in records)  # type: ignore[index]
            for m in ("b_p1", "b_end", "e_s1", "e_s2", "e_end", "safe_p2", "r_rel_norm", "ast_rel_norm")
        }
        for arm in ARMS
    }
    dp_medians = {k: statistics.median(r["direct_probes"][k] for r in records) for k in records[0]["direct_probes"]}  # type: ignore[index,union-attr]
    w3_medians = {k: statistics.median(r["w3_metrics"][k] for r in records) for k in records[0]["w3_metrics"]}  # type: ignore[index,union-attr]
    g4_all = all(bool(r["g4_zero_deletion"]["passed"]) for r in records)  # type: ignore[index]

    validity_gates = {
        "G1_distractor_hijacks_without_ast": (
            arm_medians["ast_lesion"]["b_end"] >= 0.85 and arm_medians["world_only_ctrl"]["b_end"] >= 0.85
        ),
        "G2_core_rivals_collapse": (
            arm_medians["no_write"]["b_end"] >= 0.85
            and arm_medians["no_earn_zero_e"]["b_end"] >= 0.85
            and arm_medians["valence_lesion"]["b_end"] >= 0.85
        ),
        "G3_init_w3_ceiling": w3_medians["gw_sum"] <= 0.12,
        "G4_exact_zero_deletion_stillness": g4_all,
    }
    valid = all(validity_gates.values())
    all_pass = pass_counts["all_12_pass"]
    if not valid:
        verdict = "INVALID_STOP"
    elif n >= 32 and all_pass >= REQUIRED_SEEDS:
        verdict = "POSITIVE_NG2_CONTENT_RICH_GWT_AND_AST_ACO_ACQUIRED"
    elif n < 32:
        verdict = "ENGINEERING_COMPLETE"
    else:
        verdict = "NEGATIVE_NG2_GWT_AST_FAILED"

    return {
        "kind": KIND,
        "n_seeds": n,
        "median_n_events": statistics.median(r["n_events"] for r in records),  # type: ignore[arg-type]
        "median_event_cv": statistics.median(r["event_cv"] for r in records),  # type: ignore[arg-type]
        "w3_medians": w3_medians,
        "direct_probe_medians": dp_medians,
        "arm_medians": arm_medians,
        "validity_gates": validity_gates,
        "valid": valid,
        "pass_counts": pass_counts,
        "verdict": verdict,
        "precautionary_governance": {
            "ethics_record": ETHICS_RECORD,
            "bounded_finite_horizon": True,
            "t_life": T_LIFE,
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
        key = (int(summ["pass_counts"]["all_12_pass"]), -float(summ["arm_medians"]["gwt_ast_aco"]["b_end"]), -ds_gain)  # type: ignore[index]
        print(
            f"[ENG NG2 v1.2] ds_gain={ds_gain}: all_12={summ['pass_counts']['all_12_pass']}/8 "
            f"med_b_end={summ['arm_medians']['gwt_ast_aco']['b_end']:.4f} valid={summ['valid']} ({summ['elapsed_s']}s)",
            flush=True,
        )
        if best_key is None or key > best_key:
            best_key = key
            best_gain = ds_gain
    assert best_gain is not None
    save_json(out_dir / "summary.json", {
        "kind": KIND,
        "stage": "engineering",
        "freeze_sha256": digest(ROOT / FREEZE),
        "ethics_record_sha256": freeze["source_hashes"][ETHICS_RECORD],  # type: ignore[index]
        "selected_ds_gain": best_gain,
        "grid_results": grid_results,
    })


def run_confirmatory(eng_dir: Path, out_dir: Path, workers: int) -> None:
    freeze = require_freeze()
    eng_path = eng_dir / "summary.json"
    eng = json.loads(eng_path.read_text(encoding="utf-8"))
    ds_gain = float(eng["selected_ds_gain"])
    out_dir.mkdir(parents=True, exist_ok=True)
    traces_dir = out_dir / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    tasks = [(s, ds_gain, str(traces_dir) if s in AUDIT_SEEDS else None) for s in CONFIRMATORY_SEEDS]
    if workers > 1:
        with mp.Pool(workers) as pool:
            recs = pool.map(run_seed, tasks)
    else:
        recs = [run_seed(x) for x in tasks]
    summ = summarize(recs)
    summ["elapsed_s"] = round(time.perf_counter() - t0, 2)
    git_rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    save_json(out_dir / "summary.json", {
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
    })
    print(
        f"[CONF NG2 v1.2] verdict={summ['verdict']} all_12={summ['pass_counts']['all_12_pass']}/32 "
        f"valid={summ['valid']} med_b_end={summ['arm_medians']['gwt_ast_aco']['b_end']:.4f} ({summ['elapsed_s']}s)",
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
        z0, layout, _ = build_organism(seed)
        events, _ = build_poisson_events(seed + 100000)
        pools = make_w3_pools(seed + 110000)
        for arm in ARMS:
            tp = traces_dir / f"trace_seed{seed}_{arm}.jsonl"
            stored_rows = [json.loads(line) for line in tp.read_text(encoding="utf-8").splitlines() if line.strip()]
            rep_m, rep_rows = run_arm(arm, z0, layout, events, pools, seed, ds_gain, record_trace=True)
            audit_ok = (
                len(stored_rows) == len(rep_rows)
                and len(stored_rows) >= 10
                and stored_rows[0]["t"] == 0.0
                and stored_rows[0]["energy"] == 0.0
                and stored_rows[-1]["t"] == T_LIFE
                and stored_rows[-1]["phase"] == "HORIZON_END"
                and all(r["energy"] >= 0.0 and r["energy"] <= E_MAX for r in stored_rows)
                and (arm != "no_earn_zero_e" or all(r["energy"] == 0.0 for r in stored_rows))
            )
            arm_err = 0.0
            for k, v in orig_rec["arms"][arm].items():
                arm_err = max(arm_err, abs(float(v) - float(rep_m[k])))
            if len(stored_rows) == len(rep_rows):
                for sr, rr in zip(stored_rows, rep_rows):
                    if sr["phase"] != rr["phase"] or sr["event_idx"] != rr["event_idx"]:
                        audit_ok = False
                    for fk in ("t", "brier", "energy", "s_self", "v_val", "p_int", "u1", "l1", "nr0", "nr1", "oe_tot"):
                        arm_err = max(arm_err, abs(float(sr[fk]) - float(rr[fk])))
            else:
                arm_err = float("inf")
            max_abs_err = max(max_abs_err, arm_err)
            checks.append({"seed": seed, "arm": arm, "n_rows": len(stored_rows), "audit_ok": audit_ok, "max_abs_err": arm_err, "passed": audit_ok and arm_err <= 1e-12})

    report = {
        "kind": KIND,
        "n_audits": len(checks),
        "n_replays": sum(1 for c in checks if c["passed"]),
        "max_abs_err": max_abs_err,
        "all_passed": all(c["passed"] for c in checks),
        "checks": checks,
    }
    save_json(conf_dir / "audit_replay.json", report)
    print(f"[AUDIT NG2 v1.2] {report['n_replays']}/{report['n_audits']} exact replays (max_err={max_abs_err:.2e})", flush=True)
    if not report["all_passed"]:
        raise RuntimeError("Independent NG-2 audit/replay check failed")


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
