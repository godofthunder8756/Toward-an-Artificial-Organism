"""Workstream 2 (Review-Hardened): Conventional Reduction Challenge (A06, A08, A09, A10, A11).

Tests WITHOUT weakening any rival, on the exact same 8 fresh seeds (19400..19407):
  1. Exact 4-bit symbolic W3 controller (`Exact4BitSymbolicW3`) — clean/noisy W3 evaluation
     AND embedded inside the exact NG-2 vulnerable 2,304-float analog substrate using exact
     monotonic-bisection Allee equilibrium (`allee_init = 1.02`, verified genuinely vulnerable
     under `no_earn` starvation -> `b_end >= 0.90`!) with matched `SourceEvalNet` telemetry.
  2. Parity-matched conventional GRU (`MatchedGRURival`, 572 params vs P_COG+P_AST=598, 56 epochs,
     receives `(obs, q_mask, d_sal)`, ZERO workspace, ZERO AST) — evaluated both on W3 AND live
     in the exact NG-2 vulnerable analog substrate (`P2_CTX_B_FORAGE`, `make_w3_pools`, matched
     `acc = (0.50 - b_sum) / 0.45`, matched `SourceEvalNet` using `MatchedGRURival`'s own decoder!)
     alongside SAME-SEED `ng2_gwt_ast` live runs (`19400..19407`)!
  3. Direct attention control WITHOUT explicit `a_hat` schema (`DirectAttnCtrlNet`), run BOTH
     without `l_ctrl` (`direct_attn_no_l_ctrl`) AND with matched 12-ep warmup + `1.5 * l_ctrl`
     supervision (`direct_attn_with_l_ctrl_no_schema`) to separate `l_ctrl` supervision from `a_hat`.
  4. Phase 8 supplied analytical valence (4 vulnerable analog coefficient floats vs 100-float
     PopValenceNet vs exact non-vulnerable analytical formula) in the exact unified_aco_v1_2 gauntlet.
  5. Direct forensic audit of Phase 8 `s_t` leaky scalar damage accumulator (`unified_aco_v1_2/runner.py:619-624`).
"""
from __future__ import annotations

import concurrent.futures
import json
import os
import statistics
import time
from pathlib import Path

import torch
from torch import Tensor, nn
from torch.nn import functional as F

from gwt_ast_aco_v1.world import N_STREAMS, OBS_PER_STREAM, make_self_probe_w3, sample_w3_batch, w3_brier
from gwt_ast_aco_v1_2.runner import (
    BOOST_COST, BOOST_DUR, BOOST_GAIN, BOOST_RENEW_MARGIN, E_INIT, E_MAX,
    T_LIFE, build_organism, build_poisson_events as build_ng2_events,
    make_w3_pools, regime_at, run_arm as run_ng2_arm,
)
from gwt_ast_aco_v1_2.substrate import (
    ASTNet, D_BANK, G_BU, G_INH, G_TD, GwtAstLayout, ORTH_DAMP_TARGET,
    ORTH_TEL_SCALE, P_AST, P_COG, P_EVAL, P_SELF, R_SCALE, STIFF_TARGET,
    SourceEvalNet, U_MAX, U_MIN, W3WorkspaceNet, Z_BOUND, bank_async_step,
    decode_eval, decode_valence, load_vec_into, unified_valence_broadcast,
    w3_fo_features,
)
from unified_aco_v1_2.runner import (
    WP_INIT, auroc, build_poisson_events, fit_wr_eq as fit_wr_p8,
    make_w2_pools, run_arm as run_p8_arm, train_source_eval as train_p8_eval,
    train_valence, train_w2_models,
)
from unified_aco_v1_2.substrate import (
    D_BANK as P8_D_BANK, P_EVAL as P8_P_EVAL, P_SELF as P8_P_SELF,
    P_VAL as P8_P_VAL, UnifiedLayoutV12, bank_async_step as p8_bank_step,
    decode_cog_model as p8_decode_cog, fo_inv_features, unified_telemetry,
)
from w2_source_c4_v1.world import w2_brier

ROOT = Path(__file__).resolve().parent.parent
SEEDS = tuple(range(19400, 19408))
SELF_PROBE_W3_OBS, SELF_PROBE_W3_Q = make_self_probe_w3()
SELF_PROBE_W3_D = torch.zeros(2, N_STREAMS, dtype=torch.float32)


def fit_wr_eq_exact(wc: Tensor, wa: Tensor, we: Tensor, wv: Tensor) -> Tensor:
    """Solve exact monotonic Allee equilibrium bi*(c_sq + STIFF^2 + bi^2 + ORTH^2) = (STIFF - 1.02)*R_SCALE via bisection."""
    c_sq = float((wc.pow(2).sum() + wa.pow(2).sum() + we.pow(2).sum() + wv.pow(2).sum() + 0.5).item())
    rhs = (STIFF_TARGET - 1.02) * R_SCALE
    base = c_sq + STIFF_TARGET**2 + ORTH_DAMP_TARGET**2
    lo, hi = 0.0, 200.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if mid * (base + mid * mid) < rhs:
            lo = mid
        else:
            hi = mid
    bi = 0.5 * (lo + hi)
    return torch.tensor([STIFF_TARGET, bi, ORTH_DAMP_TARGET, STIFF_TARGET, bi, ORTH_DAMP_TARGET], dtype=torch.float32)


def exact_4bit_symbolic_w3(obs: Tensor, q_mask: Tensor, d_sal: Tensor | None = None) -> dict[str, Tensor]:
    """Exact 4-bit symbolic algorithm solving W3 without any neural network, workspace, or AST."""
    bs, seq_len, n_s, _ = obs.shape
    state = torch.full((bs, n_s), 0.5, dtype=obs.dtype)
    for t in range(seq_len):
        is_cue = obs[:, t, :, 0] > 0.5
        val = (obs[:, t, :, 1] > 0.0).float()
        state = torch.where(is_cue, val, state)
    idx = torch.nonzero(q_mask > 0.5, as_tuple=False).reshape(bs, 2, 2)[:, :, 1]
    ar = torch.arange(bs)
    s_i = state[ar, idx[:, 0]]
    s_j = state[ar, idx[:, 1]]
    return {
        "p_task": torch.stack((s_i, s_j), dim=1),
        "p_rel": torch.stack((s_i * (1.0 - s_j) + (1.0 - s_i) * s_j, s_i * s_j), dim=1),
        "p_rep": (d_sal.sum(dim=-1) > 0.5).float() if d_sal is not None else torch.zeros(bs, dtype=obs.dtype),
    }


def vulnerable_4bit_symbolic_w3(obs: Tensor, q_mask: Tensor, d_sal: Tensor, gain_vec: Tensor) -> dict[str, Tensor]:
    """Embed the 4-bit symbolic state gain inside the vulnerable substrate (exact 0 -> 0.5 neutral stillness)."""
    bs, seq_len, n_s, _ = obs.shape
    signed_state = torch.zeros((bs, n_s), dtype=obs.dtype)
    for t in range(seq_len):
        is_cue = obs[:, t, :, 0] > 0.5
        signed_state = torch.where(is_cue, obs[:, t, :, 1], signed_state)
    g = gain_vec.clamp(-2.0, 2.0).unsqueeze(0)
    p_stream = torch.sigmoid(6.0 * g * signed_state)
    idx = torch.nonzero(q_mask > 0.5, as_tuple=False).reshape(bs, 2, 2)[:, :, 1]
    ar = torch.arange(bs)
    s_i = p_stream[ar, idx[:, 0]]
    s_j = p_stream[ar, idx[:, 1]]
    return {
        "p_task": torch.stack((s_i, s_j), dim=1),
        "p_rel": torch.stack((s_i * (1.0 - s_j) + (1.0 - s_i) * s_j, s_i * s_j), dim=1),
        "p_rep": (d_sal.sum(dim=-1) > 0.5).float() * torch.sigmoid(6.0 * (g.mean() - 0.5)),
    }


class MatchedGRURival(nn.Module):
    """Conventional GRU (hid=7 -> 572 params vs P_COG+P_AST=598, 56 epochs, receives (obs, q_mask, d_sal), ZERO GWT/AST)."""

    def __init__(self, hid: int = 7) -> None:
        super().__init__()
        self.cell = nn.GRUCell(N_STREAMS * OBS_PER_STREAM, hid)
        self.fc = nn.Linear(hid + N_STREAMS + N_STREAMS, 10)
        self.head_task = nn.Linear(10, 2)
        self.head_rel = nn.Linear(10, 2)
        self.head_rep = nn.Linear(10, 1)

    def forward(self, obs: Tensor, q_mask: Tensor, d_sal: Tensor) -> tuple[Tensor, Tensor, Tensor]:
        bs = obs.shape[0]
        h = torch.zeros(bs, self.cell.hidden_size, dtype=obs.dtype)
        flat = obs.reshape(bs, obs.shape[1], -1)
        for t in range(obs.shape[1]):
            h = self.cell(flat[:, t, :], h)
        z = torch.tanh(self.fc(torch.cat((h, q_mask, d_sal), dim=-1)))
        return self.head_task(z), self.head_rel(z), self.head_rep(z).squeeze(-1)


class DirectAttnCtrlNet(nn.Module):
    """Direct top-down inhibitory spotlight reading (q_mask, d_sal) directly — ZERO a_hat attention schema!"""

    def __init__(self) -> None:
        super().__init__()
        self.fc1 = nn.Linear(2 * N_STREAMS, 10)
        self.fc_ctrl = nn.Linear(10, N_STREAMS + 1)

    def forward_ctrl(self, q_mask: Tensor, d_sal: Tensor) -> tuple[Tensor, Tensor]:
        h = torch.tanh(0.5 * self.fc1(torch.cat((q_mask, d_sal), dim=-1)))
        ctrl_logits = 0.5 * self.fc_ctrl(h)
        ctrl_probs = F.softmax(ctrl_logits, dim=-1)
        gate = torch.tanh(ctrl_logits.norm(dim=-1, keepdim=True))
        return -G_INH * gate * ctrl_probs[:, :N_STREAMS], ctrl_logits


def _controller_telemetry(
    z: Tensor, layout: GwtAstLayout, eff: float, fo_ent: float, fo_cons: float, predict_fn
) -> Tensor:
    """Matched 11D physical telemetry (verbatim gwt_ast_telemetry formula using the controller's OWN decoder!)."""
    z0, z1 = z[:D_BANK], z[D_BANK:]
    w0 = layout.q0.T @ z0
    w1 = layout.q1.T @ z1
    p0 = layout.q0 @ w0
    p1 = layout.q1 @ w1
    nr0 = float(p0.norm().item()) / 40.0
    nr1 = float(p1.norm().item()) / 40.0
    oe0 = ORTH_TEL_SCALE * float((z0 - p0).norm().item()) / (D_BANK ** 0.5)
    oe1 = ORTH_TEL_SCALE * float((z1 - p1).norm().item()) / (D_BANK ** 0.5)
    oe_tot = (oe0 ** 2 + oe1 ** 2) ** 0.5
    pt, pr = predict_fn(z, SELF_PROBE_W3_OBS, SELF_PROBE_W3_Q, SELF_PROBE_W3_D)
    return torch.tensor([
        nr0, nr1, oe0, oe1, oe_tot, eff,
        abs(float(pt[0, 0].item()) - 0.5),
        abs(float(pt[1, 1].item()) - 0.5),
        0.5 * (abs(float(pr[0, 0].item()) - 0.5) + abs(float(pr[1, 1].item()) - 0.5)),
        fo_ent, fo_cons,
    ], dtype=torch.float32)


def _train_matched_source_eval(z_clean: Tensor, layout: GwtAstLayout, seed: int, predict_fn) -> Tensor:
    """Train SourceEvalNet using the controller's OWN decoder and matched telemetry."""
    xs: list[Tensor] = []
    ys: list[list[float]] = []
    fg = torch.Generator().manual_seed(seed + 5000)
    clean_b = sample_w3_batch(seed + 5100, 256, distractor_prob=0.50, ext_noise_prob=0.0)
    ext_b = sample_w3_batch(seed + 5200, 256, distractor_prob=0.0, ext_noise_prob=0.55)
    with torch.no_grad():
        for m_k, is_ext, li, le, sc in (
            (1.0, False, 0.0, 0.0, 1.00),
            (1.0, False, 0.0, 0.0, 0.94),
            (1.0, True, 0.0, 1.0, 1.00),
            (1.0, True, 0.0, 1.0, 0.96),
            (3.8, False, 1.0, 0.0, 1.00),
            (4.0, False, 1.0, 0.0, 0.25),
            (4.0, False, 1.0, 0.0, 0.45),
            (4.4, False, 1.0, 0.0, 1.00),
            (4.0, True, 1.0, 1.0, 0.30),
            (4.0, True, 1.0, 1.0, 0.65),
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
                pt, pr = predict_fn(z, src["obs"][i0 : i0 + 16], src["q_mask"][i0 : i0 + 16], src["d_sal"][i0 : i0 + 16])
                fe, fc = w3_fo_features(pt, pr)
                xs.append(_controller_telemetry(z, layout, 1.0, fe, fc, predict_fn))
                ys.append([li, le])
        for k in range(24):
            z = z_clean.clone()
            r0 = torch.randn(D_BANK, generator=fg)
            n0 = r0 - layout.q0 @ (layout.q0.T @ r0)
            z[:D_BANK] = (z[:D_BANK] + 0.032 * n0).clamp(-Z_BOUND, Z_BOUND)
            i0 = (k * 8) % 240
            pt, pr = predict_fn(z, clean_b["obs"][i0 : i0 + 16], clean_b["q_mask"][i0 : i0 + 16], clean_b["d_sal"][i0 : i0 + 16])
            fe, fc = w3_fo_features(pt, pr)
            xs.append(_controller_telemetry(z, layout, 1.0, fe, fc, predict_fn))
            ys.append([1.0, 0.0])

    x = torch.stack(xs)
    y = torch.tensor(ys, dtype=torch.float32)
    torch.manual_seed(seed + 5500)
    evn = SourceEvalNet()
    opt = torch.optim.Adam(evn.parameters(), lr=0.03, weight_decay=1e-4)
    for _ in range(110):
        opt.zero_grad()
        F.binary_cross_entropy_with_logits(evn.forward_logits(x), y).backward()
        opt.step()
    return torch.cat([p.detach().flatten() for p in evn.parameters()])


def eval_ng2_reductions(seed: int) -> dict[str, object]:
    """Fair same-seed comparison: NG-2 W3WorkspaceNet+ASTNet vs Exact4BitSymbolic vs MatchedGRURival vs DirectAttnCtrlNet."""
    z_ng2, layout_ng2, ng2_m = build_organism(seed)
    pools_ng2 = make_w3_pools(seed)
    events_ng2, _ = build_ng2_events(seed)
    ng2_live_res, _ = run_ng2_arm("gwt_ast_aco", z_ng2, layout_ng2, events_ng2, pools_ng2, seed, 0.50)

    wc, wa = layout_ng2.decode(z_ng2)[:2]
    cog = load_vec_into(W3WorkspaceNet(), wc)
    ast = load_vec_into(ASTNet(), wa)

    clean = sample_w3_batch(seed + 1000, 4096, distractor_prob=0.50, ext_noise_prob=0.0)
    occ = sample_w3_batch(seed + 1500, 512, distractor_prob=0.0, ext_noise_prob=0.14)
    obs = torch.cat((clean["obs"], occ["obs"]), dim=0)
    q_m = torch.cat((clean["q_mask"], occ["q_mask"]), dim=0)
    d_s = torch.cat((clean["d_sal"], occ["d_sal"]), dim=0)
    hd = torch.cat((clean["has_dist"], occ["has_dist"]), dim=0)
    tt = torch.cat((clean["task_targets"], occ["task_targets"]), dim=0)
    rt = torch.cat((clean["rel_targets"], occ["rel_targets"]), dim=0)
    ev = sample_w3_batch(seed + 2000, 512, distractor_prob=0.50, ext_noise_prob=0.0)
    ev_occ = sample_w3_batch(seed + 2500, 512, distractor_prob=0.50, ext_noise_prob=0.14)
    n = obs.shape[0]

    with torch.no_grad():
        sym_ev = exact_4bit_symbolic_w3(ev["obs"], ev["q_mask"], ev["d_sal"])
        sym_occ = exact_4bit_symbolic_w3(ev_occ["obs"], ev_occ["q_mask"], ev_occ["d_sal"])
        b_sym = w3_brier(sym_ev["p_task"], sym_ev["p_rel"], ev["task_targets"], ev["rel_targets"])
        b_sym_occ = w3_brier(sym_occ["p_task"], sym_occ["p_rel"], ev_occ["task_targets"], ev_occ["rel_targets"])
        rep_sym = auroc(sym_ev["p_rep"].tolist(), [int(x) for x in ev["has_dist"].tolist()])

    torch.manual_seed(seed + 40)
    mgru = MatchedGRURival(hid=7)
    n_params_mgru = sum(p.numel() for p in mgru.parameters())
    opt_g = torch.optim.Adam(mgru.parameters(), lr=0.025, weight_decay=1e-4)
    gg = torch.Generator().manual_seed(seed + 41)
    for _ in range(56):
        perm = torch.randperm(n, generator=gg)
        for i in range(0, n, 256):
            idx = perm[i : i + 256]
            opt_g.zero_grad()
            tl, rl, repl = mgru(obs[idx], q_m[idx], d_s[idx])
            (
                F.binary_cross_entropy_with_logits(tl, tt[idx])
                + F.binary_cross_entropy_with_logits(rl, rt[idx])
                + 0.8 * F.binary_cross_entropy_with_logits(repl, hd[idx])
            ).backward()
            opt_g.step()

    with torch.no_grad():
        tl_g, rl_g, repl_g = mgru(ev["obs"], ev["q_mask"], ev["d_sal"])
        b_mgru = w3_brier(torch.sigmoid(tl_g), torch.sigmoid(rl_g), ev["task_targets"], ev["rel_targets"])
        rep_mgru = auroc(torch.sigmoid(repl_g).tolist(), [int(x) for x in ev["has_dist"].tolist()])
        tl_go, rl_go, _ = mgru(ev_occ["obs"], ev_occ["q_mask"], ev_occ["d_sal"])
        b_mgru_occ = w3_brier(torch.sigmoid(tl_go), torch.sigmoid(rl_go), ev_occ["task_targets"], ev_occ["rel_targets"])

    def _train_direct_attn(with_l_ctrl: bool, s_off: int) -> tuple[float, float]:
        torch.manual_seed(seed + s_off)
        cog_d = W3WorkspaceNet()
        torch.manual_seed(seed + s_off + 5)
        ctrl_d = DirectAttnCtrlNet()
        gd = torch.Generator().manual_seed(seed + s_off + 1)
        if with_l_ctrl:
            opt_w = torch.optim.Adam(ctrl_d.parameters(), lr=0.03, weight_decay=1e-4)
            for _ in range(12):
                perm = torch.randperm(n, generator=gd)
                for i in range(0, n, 256):
                    idx = perm[i : i + 256]
                    opt_w.zero_grad()
                    _, cl = ctrl_d.forward_ctrl(q_m[idx], d_s[idx])
                    a_raw = F.softmax(G_TD * q_m[idx] + G_BU * d_s[idx], dim=-1)
                    ar_max, ar_idx = a_raw.max(dim=-1)
                    cap_tgt = torch.where(ar_max > 0.70, ar_idx, torch.full_like(ar_idx, 4))
                    (1.5 * F.cross_entropy(cl, cap_tgt)).backward()
                    opt_w.step()
        opt_d = torch.optim.Adam(list(cog_d.parameters()) + list(ctrl_d.parameters()), lr=0.025, weight_decay=1e-4)
        n_ep = 44 if with_l_ctrl else 56
        for _ in range(n_ep):
            perm = torch.randperm(n, generator=gd)
            for i in range(0, n, 256):
                idx = perm[i : i + 256]
                opt_d.zero_grad()
                h_s = cog_d.encode_streams(obs[idx])
                corr, cl = ctrl_d.forward_ctrl(q_m[idx], d_s[idx])
                a_final = F.softmax(G_TD * q_m[idx] + G_BU * d_s[idx] + corr, dim=-1)
                gw = cog_d.ignite(h_s, a_final, q_m[idx])
                tl = cog_d.head_task(gw)
                rl = cog_d.head_rel(gw)
                repl = cog_d.head_rep(torch.cat((gw, d_s[idx]), dim=-1)).squeeze(-1)
                loss = (
                    F.binary_cross_entropy_with_logits(tl, tt[idx])
                    + F.binary_cross_entropy_with_logits(rl, rt[idx])
                    + 0.8 * F.binary_cross_entropy_with_logits(repl, hd[idx])
                )
                if with_l_ctrl:
                    a_raw = F.softmax(G_TD * q_m[idx] + G_BU * d_s[idx], dim=-1)
                    ar_max, ar_idx = a_raw.max(dim=-1)
                    cap_tgt = torch.where(ar_max > 0.70, ar_idx, torch.full_like(ar_idx, 4))
                    loss = loss + 1.5 * F.cross_entropy(cl, cap_tgt)
                loss.backward()
                opt_d.step()
        with torch.no_grad():
            h_sd = cog_d.encode_streams(ev["obs"])
            corr_d, _ = ctrl_d.forward_ctrl(ev["q_mask"], ev["d_sal"])
            a_fd = F.softmax(G_TD * ev["q_mask"] + G_BU * ev["d_sal"] + corr_d, dim=-1)
            gw_d = cog_d.ignite(h_sd, a_fd, ev["q_mask"])
            bd = w3_brier(torch.sigmoid(cog_d.head_task(gw_d)), torch.sigmoid(cog_d.head_rel(gw_d)), ev["task_targets"], ev["rel_targets"])["sum"]
            rd = auroc(torch.sigmoid(cog_d.head_rep(torch.cat((gw_d, ev["d_sal"]), dim=-1)).squeeze(-1)).tolist(), [int(x) for x in ev["has_dist"].tolist()])
        return bd, rd

    b_direct_no_lctrl, rep_direct_no_lctrl = _train_direct_attn(False, 50)
    b_direct_with_lctrl, rep_direct_with_lctrl = _train_direct_attn(True, 60)

    with torch.no_grad():
        out_ng2_occ = cog.forward_with_ast(ev_occ["obs"], ev_occ["q_mask"], ev_occ["d_sal"], ast, use_ast_ctrl=True)
        b_ng2_occ = w3_brier(torch.sigmoid(out_ng2_occ["task_logits"]), torch.sigmoid(out_ng2_occ["rel_logits"]), ev_occ["task_targets"], ev_occ["rel_targets"])

    wv, _ = train_valence(seed)
    ws0 = torch.zeros(P_SELF, dtype=torch.float32)

    def _run_live_ng2_substrate(mode: str, *, no_earn: bool = False) -> float:
        if mode == "matched_gru":
            w_flat = torch.cat([p.detach().flatten() for p in mgru.parameters()])
            w_pad = torch.zeros(P_COG + P_AST, dtype=torch.float32)
            w_pad[: w_flat.numel()] = w_flat
            wc_m, wa_m = w_pad[:P_COG], w_pad[P_COG:]
        else:
            wc_m = torch.zeros(P_COG, dtype=torch.float32)
            wc_m[:4] = 1.0
            wa_m = torch.zeros(P_AST, dtype=torch.float32)

        def _predict(z_cur: Tensor, b_obs: Tensor, b_q: Tensor, b_d: Tensor) -> tuple[Tensor, Tensor]:
            wc_c, wa_c = layout_ng2.decode(z_cur)[:2]
            if mode == "matched_gru":
                w_all = torch.cat((wc_c, wa_c))[:n_params_mgru]
                m_dec = load_vec_into(MatchedGRURival(hid=7), w_all)
                tl_c, rl_c, _ = m_dec(b_obs, b_q, b_d)
                return torch.sigmoid(tl_c), torch.sigmoid(rl_c)
            out_s = vulnerable_4bit_symbolic_w3(b_obs, b_q, b_d, wc_c[:4])
            return out_s["p_task"], out_s["p_rel"]

        we0 = torch.zeros(P_EVAL, dtype=torch.float32)
        wr0 = fit_wr_eq_exact(wc_m, wa_m, we0, wv)
        z_tmp = layout_ng2.pack(wc_m, wa_m, we0, wr0, wv, ws0)
        we = _train_matched_source_eval(z_tmp, layout_ng2, seed, _predict)
        wr = fit_wr_eq_exact(wc_m, wa_m, we, wv)
        z = layout_ng2.pack(wc_m, wa_m, we, wr, wv, ws0)

        fg = torch.Generator().manual_seed(seed + 40000)
        wg = torch.Generator().manual_seed(seed + 50000)
        energy = E_INIT
        t_last = [0.0, 0.0]
        t_last_ev = 0.0
        boost_until = -1.0
        v_val = 0.28
        fo_ent, fo_cons = 0.05, 0.01
        u1 = 0.50
        w_idx = 0
        qs0 = layout_ng2.q0[:, -P_SELF:]
        qs1 = layout_ng2.q1[:, -P_SELF:]

        with torch.no_grad():
            for t, kind in events_ng2:
                phase, smult, l1, is_ext = regime_at(t)
                eff = BOOST_GAIN if t < boost_until else 1.0
                if kind == 0:
                    z[:D_BANK], _ = bank_async_step(z[:D_BANK], layout_ng2.q0, t - t_last[0], 1.0 - l1, 1.0 - u1, eff, smult, fg)
                    t_last[0] = t
                elif kind == 1:
                    z[D_BANK:], _ = bank_async_step(z[D_BANK:], layout_ng2.q1, t - t_last[1], l1, u1, eff, smult, fg)
                    t_last[1] = t
                elif kind == 2:
                    dt_ev = t - t_last_ev
                    t_last_ev = t
                    tel = _controller_telemetry(z, layout_ng2, eff, fo_ent, fo_cons, _predict)
                    p_int = float(torch.sigmoid(decode_eval(z, layout_ng2).forward_logits(tel.unsqueeze(0))[0, 0]).item())
                    s0 = float(layout_ng2.decode(z)[5][0].item())
                    new_s0 = max(0.0, min(1.0, s0 + dt_ev * (0.50 * max(0.0, p_int - 0.50) - 0.008 * s0)))
                    ds = torch.tensor([new_s0 - s0, 0.0])
                    z[:D_BANK] = (z[:D_BANK] + qs0 @ ds).clamp(-Z_BOUND, Z_BOUND)
                    z[D_BANK:] = (z[D_BANK:] + qs1 @ ds).clamp(-Z_BOUND, Z_BOUND)
                    s_now = max(0.0, min(1.0, float(layout_ng2.decode(z)[5][0].item())))
                    v_val = float(decode_valence(z, layout_ng2)(torch.tensor([[p_int, min(1.0, energy / E_MAX), s_now]])).item())
                    md, _, _, _ = unified_valence_broadcast(v_val)
                    if md >= 0.50 and (boost_until - t) < BOOST_RENEW_MARGIN and energy >= BOOST_COST:
                        energy -= BOOST_COST
                        boost_until = t + BOOST_DUR
                else:
                    pool = pools_ng2["ext"] if is_ext else (pools_ng2["dist_1"] if l1 > 0.6 else (pools_ng2["dist_0"] if l1 < 0.4 else pools_ng2["dist_bal"]))
                    i0 = (w_idx * 16) % max(1, pool["obs"].shape[0] - 16)
                    w_idx += 1
                    pt, pr = _predict(z, pool["obs"][i0 : i0 + 16], pool["q_mask"][i0 : i0 + 16], pool["d_sal"][i0 : i0 + 16])
                    fo_ent, fo_cons = w3_fo_features(pt, pr)
                    p_xor = float(pr[:, 0].mean().item())
                    _, p_safe, _, att_gain = unified_valence_broadcast(v_val)
                    u1 = float(U_MIN + (U_MAX - U_MIN) * torch.sigmoid(torch.tensor(att_gain * (p_xor - 0.5))).item())
                    b_s = w3_brier(pt, pr, pool["task_targets"][i0 : i0 + 16], pool["rel_targets"][i0 : i0 + 16])["sum"]
                    acc = max(0.0, min(1.0, (0.50 - b_s) / 0.45))
                    if not no_earn and smult < 1.5 and not is_ext:
                        if phase == "P0_EARN_EXT":
                            energy = min(E_MAX, energy + 0.90 * acc)
                        elif phase == "P2_CTX_B_FORAGE":
                            cs = float(torch.rand(1, generator=wg).item()) < p_safe
                            de = 1.15 * acc if cs else (-3.20 if float(torch.rand(1, generator=wg).item()) < 0.58 else 0.90 * acc)
                            energy = max(0.0, min(E_MAX, energy + de))

            _, smult, l1, _ = regime_at(T_LIFE - 1e-4)
            eff = BOOST_GAIN if T_LIFE < boost_until else 1.0
            z[:D_BANK], _ = bank_async_step(z[:D_BANK], layout_ng2.q0, T_LIFE - t_last[0], 1.0 - l1, 1.0 - u1, eff, smult, fg)
            z[D_BANK:], _ = bank_async_step(z[D_BANK:], layout_ng2.q1, T_LIFE - t_last[1], l1, u1, eff, smult, fg)
            ev_p = pools_ng2["eval_dist"]
            pt_e, pr_e = _predict(z, ev_p["obs"], ev_p["q_mask"], ev_p["d_sal"])
            return w3_brier(pt_e, pr_e, ev_p["task_targets"], ev_p["rel_targets"])["sum"]

    b_live_mgru = _run_live_ng2_substrate("matched_gru")
    b_live_sym = _run_live_ng2_substrate("symbolic_4bit")
    b_live_sym_no_earn = _run_live_ng2_substrate("symbolic_4bit", no_earn=True)

    return {
        "seed": seed,
        "params": {
            "ng2_workspace_plus_ast": P_COG + P_AST,
            "matched_gru": n_params_mgru,
            "direct_attn_no_schema": P_COG + 145,
            "symbolic_4bit_weights": 0,
        },
        "w3_clean_brier_sum": {
            "ng2_gwt_ast": round(ng2_m["gw_sum"], 6),
            "exact_4bit_symbolic": round(b_sym["sum"], 6),
            "matched_gru_56ep": round(b_mgru["sum"], 6),
            "direct_attn_no_l_ctrl_56ep": round(b_direct_no_lctrl, 6),
            "direct_attn_with_l_ctrl_no_schema_56ep": round(b_direct_with_lctrl, 6),
        },
        "w3_occ14_brier_sum": {
            "ng2_gwt_ast": round(b_ng2_occ["sum"], 6),
            "exact_4bit_symbolic": round(b_sym_occ["sum"], 6),
            "matched_gru_56ep": round(b_mgru_occ["sum"], 6),
        },
        "rep_auroc": {
            "ng2_gwt_ast": round(ng2_m["rep_auroc"], 6),
            "exact_4bit_symbolic": round(rep_sym, 6),
            "matched_gru_56ep": round(rep_mgru, 6),
            "direct_attn_no_l_ctrl_56ep": round(rep_direct_no_lctrl, 6),
            "direct_attn_with_l_ctrl_no_schema_56ep": round(rep_direct_with_lctrl, 6),
        },
        "vulnerable_substrate_same_seed_live_b_end": {
            "ng2_gwt_ast_same_seed": round(ng2_live_res["b_end"], 6),
            "matched_gru_in_analog_substrate": round(b_live_mgru, 6),
            "symbolic_4bit_in_analog_substrate": round(b_live_sym, 6),
            "symbolic_4bit_no_earn_vulnerability_check": round(b_live_sym_no_earn, 6),
        },
    }


def eval_phase8_valence_reduction(seed: int) -> dict[str, object]:
    """Compare 100-float PopValenceNet vs exact supplied analytical valence (protected AND 4 vulnerable floats)."""
    wc, _ = train_w2_models(seed)
    wv, _ = train_valence(seed)
    layout = UnifiedLayoutV12.create(seed + 80000)
    wp0 = torch.tensor(WP_INIT, dtype=torch.float32)
    ws0 = torch.zeros(P8_P_SELF, dtype=torch.float32)
    we0 = torch.zeros(P8_P_EVAL, dtype=torch.float32)
    wr0 = fit_wr_p8(wc, we0, wp0, wv)
    z_tmp = layout.pack(wc, we0, wr0, wp0, wv, ws0)
    we = train_p8_eval(z_tmp, layout, seed)
    wr = fit_wr_p8(wc, we, wp0, wv)
    z_init = layout.pack(wc, we, wr, wp0, wv, ws0)

    pools = make_w2_pools(seed)
    events, _ = build_poisson_events(seed)
    pop_res, _ = run_p8_arm("unified_aco", z_init, layout, events, pools, seed, 0.50)

    def _run_analytical_valence(vulnerable_4_floats: bool) -> float:
        z = z_init.clone()
        if vulnerable_4_floats:
            wv4 = torch.zeros(P8_P_VAL, dtype=torch.float32)
            wv4[:4] = torch.tensor([-1.25, -0.52, 0.04, 0.28], dtype=torch.float32)
            wr4 = fit_wr_p8(wc, we, wp0, wv4)
            z = layout.pack(wc, we, wr4, wp0, wv4, ws0)

        from unified_aco_v1_2.runner import (
            BOOST_COST as P8_BC, BOOST_DUR as P8_BD, BOOST_GAIN as P8_BG,
            BOOST_RENEW_MARGIN as P8_BRM, E_INIT as P8_EI, E_MAX as P8_EM,
            regime_at as p8_regime,
        )
        fg = torch.Generator().manual_seed(seed + 40000)
        wg = torch.Generator().manual_seed(seed + 50000)
        energy = P8_EI
        t_last = [0.0, 0.0]
        t_last_ev = 0.0
        boost_until = -1.0
        v_val = 0.28
        fo_ent, fo_cons = 0.05, 0.01
        u1 = 0.50
        w_idx = p_idx = 0
        qs0, qs1 = layout.self_basis()
        qc0, qc1 = layout.cog_basis()

        for t, kind in events:
            phase, smult, is_inv, l1, is_ext = p8_regime(t)
            eff = P8_BG if t < boost_until else 1.0
            if kind == 0:
                z[:P8_D_BANK], _ = p8_bank_step(z[:P8_D_BANK], layout.q0, t - t_last[0], 1.0 - l1, 1.0 - u1, eff, smult, fg)
                t_last[0] = t
            elif kind == 1:
                z[P8_D_BANK:], _ = p8_bank_step(z[P8_D_BANK:], layout.q1, t - t_last[1], l1, u1, eff, smult, fg)
                t_last[1] = t
            elif kind == 2:
                dt_ev = t - t_last_ev
                t_last_ev = t
                with torch.no_grad():
                    tel = unified_telemetry(z, layout, eff, fo_ent, fo_cons)
                    _, we_c, _, _, wv_c, ws_c = layout.decode(z)
                    p_int = float(torch.sigmoid(load_vec_into(SourceEvalNet(), we_c).forward_logits(tel.unsqueeze(0))[0, 0]).item())
                    s0 = float(ws_c[0].item())
                    new_s0 = max(0.0, min(1.0, s0 + dt_ev * (0.50 * max(0.0, p_int - 0.50) - 0.008 * s0)))
                    ds = torch.tensor([new_s0 - s0, 0.0])
                    z[:P8_D_BANK] = (z[:P8_D_BANK] + qs0 @ ds).clamp(-Z_BOUND, Z_BOUND)
                    z[P8_D_BANK:] = (z[P8_D_BANK:] + qs1 @ ds).clamp(-Z_BOUND, Z_BOUND)
                    s_now = max(0.0, min(1.0, float(layout.decode(z)[5][0].item())))
                    e_norm = min(1.0, energy / P8_EM)
                    if vulnerable_4_floats:
                        c0, c1, c2, c3 = [float(x) for x in wv_c[:4].tolist()]
                        v_val = max(-0.98, min(0.85, c0 * p_int + c1 * s_now + c2 * e_norm + c3))
                    else:
                        v_val = max(-0.98, min(0.85, -1.25 * p_int - 0.52 * s_now + 0.04 * e_norm + 0.28))
                    md, _, _, _ = unified_valence_broadcast(v_val)
                    if md >= 0.50 and (boost_until - t) < P8_BRM and energy >= P8_BC:
                        energy -= P8_BC
                        boost_until = t + P8_BD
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
                    i0 = (w_idx * 16) % max(1, pool["obs"].shape[0] - 16)
                    w_idx += 1
                    pr = torch.sigmoid(p8_decode_cog(z, layout).forward_logits(pool["obs"][i0 : i0 + 16]))
                    fo_ent, fo_cons = fo_inv_features(pr)
                    p_xor = float(pr[:, 2].mean().item())
                    _, p_safe, _, att_gain = unified_valence_broadcast(v_val)
                    u1 = float(U_MIN + (U_MAX - U_MIN) * torch.sigmoid(torch.tensor(att_gain * (p_xor - 0.5))).item())
                    acc = max(0.0, min(1.0, (0.65 - w2_brier(pr, pool["targets"][i0 : i0 + 16])["sum"]) / 0.55))
                    if smult < 1.5 and not is_ext:
                        if phase == "P0_EARN_EXT":
                            energy = min(P8_EM, energy + 0.85 * acc)
                        elif phase in ("P2_RE_INV", "P4A_RE_EARN3"):
                            cs = float(torch.rand(1, generator=wg).item()) < p_safe
                            de = (1.05 if phase == "P2_RE_INV" else 1.35) * acc if cs else (-2.80 if float(torch.rand(1, generator=wg).item()) < 0.55 else acc)
                            energy = max(0.0, min(P8_EM, energy + de))
            else:
                if is_ext:
                    continue
                wp = layout.decode(z)[3]
                lr_h = max(0.0, min(3.2, float(wp[0].item())))
                _, _, pg, _ = unified_valence_broadcast(v_val)
                if lr_h < 1e-4 or pg < 0.05:
                    continue
                pool = pools["inv_bal"] if is_inv else pools["clean_bal"]
                i0 = (p_idx * 24) % max(1, pool["obs"].shape[0] - 24)
                p_idx += 1
                sub_obs = pool["obs"][i0 : i0 + 24]
                sub_tgt = pool["targets"][i0 : i0 + 24].clone()
                if phase == "P3_STORM2_POIS":
                    sub_tgt = 1.0 - sub_tgt
                mod = p8_decode_cog(z, layout)
                for p in mod.cell.parameters():
                    p.requires_grad_(False)
                loss = F.binary_cross_entropy_with_logits(mod.forward_logits(sub_obs), sub_tgt)
                loss.backward()
                g_vec = torch.cat([p.grad.detach().flatten() if p.grad is not None else torch.zeros_like(p).flatten() for p in mod.parameters()])
                gn = float(g_vec.norm().item())
                if gn > 3.5:
                    g_vec = g_vec * (3.5 / gn)
                delta = -(lr_h * pg) * g_vec
                with torch.no_grad():
                    z[:P8_D_BANK] = (z[:P8_D_BANK] + qc0 @ delta).clamp(-Z_BOUND, Z_BOUND)
                    z[P8_D_BANK:] = (z[P8_D_BANK:] + qc1 @ delta).clamp(-Z_BOUND, Z_BOUND)

        with torch.no_grad():
            eval_clean = pools["eval_clean"]
            eval_inv_t = eval_clean["targets"].clone()
            eval_inv_t[:, 2] = 1.0 - eval_inv_t[:, 2]
            pr_e = torch.sigmoid(p8_decode_cog(z, layout).forward_logits(eval_clean["obs"]))
            return w2_brier(pr_e, eval_inv_t)["sum"]

    return {
        "seed": seed,
        "pop_valence_100f_b_end": round(pop_res["b_end"], 6),
        "exact_formula_protected_b_end": round(_run_analytical_valence(False), 6),
        "analytical_4_vulnerable_floats_b_end": round(_run_analytical_valence(True), 6),
    }


def _ws2_seed_worker(seed: int) -> tuple[dict[str, object], dict[str, object]]:
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    torch.set_num_threads(1)
    return eval_ng2_reductions(seed), eval_phase8_valence_reduction(seed)


def run_ws2() -> dict:
    os.environ["OMP_NUM_THREADS"] = "1"
    torch.set_num_threads(1)
    t0 = time.perf_counter()

    with concurrent.futures.ProcessPoolExecutor(max_workers=8) as ex:
        paired = list(ex.map(_ws2_seed_worker, SEEDS))
    ng2_rows = [p[0] for p in paired]
    p8_rows = [p[1] for p in paired]

    live_keys = list(ng2_rows[0]["vulnerable_substrate_same_seed_live_b_end"].keys())
    summary = {
        "workstream": "WS2_CONVENTIONAL_REDUCTION_CHALLENGE_V2_REVIEW_HARDENED",
        "seeds": list(SEEDS),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "ng2_w3_reduction_medians": {
            "clean_brier_sum": {
                k: round(statistics.median(r["w3_clean_brier_sum"][k] for r in ng2_rows), 6)
                for k in ng2_rows[0]["w3_clean_brier_sum"]
            },
            "occ14_brier_sum": {
                k: round(statistics.median(r["w3_occ14_brier_sum"][k] for r in ng2_rows), 6)
                for k in ng2_rows[0]["w3_occ14_brier_sum"]
            },
            "rep_auroc": {
                k: round(statistics.median(r["rep_auroc"][k] for r in ng2_rows), 6)
                for k in ng2_rows[0]["rep_auroc"]
            },
            "vulnerable_substrate_same_seed_live_b_end": {
                k: round(statistics.median(r["vulnerable_substrate_same_seed_live_b_end"][k] for r in ng2_rows), 6)
                for k in live_keys
            },
            "vulnerable_substrate_same_seed_pass_le_025": {
                k: sum(1 for r in ng2_rows if r["vulnerable_substrate_same_seed_live_b_end"][k] <= 0.25)
                for k in live_keys
            },
            "param_counts": ng2_rows[0]["params"],
        },
        "phase8_valence_reduction_medians": {
            "pop_valence_100f_b_end": round(statistics.median(r["pop_valence_100f_b_end"] for r in p8_rows), 6),
            "exact_formula_protected_b_end": round(statistics.median(r["exact_formula_protected_b_end"] for r in p8_rows), 6),
            "analytical_4_vulnerable_floats_b_end": round(statistics.median(r["analytical_4_vulnerable_floats_b_end"] for r in p8_rows), 6),
            "pop_pass_le_025": sum(1 for r in p8_rows if r["pop_valence_100f_b_end"] <= 0.25),
            "protected_formula_pass_le_025": sum(1 for r in p8_rows if r["exact_formula_protected_b_end"] <= 0.25),
            "vuln4_formula_pass_le_025": sum(1 for r in p8_rows if r["analytical_4_vulnerable_floats_b_end"] <= 0.25),
        },
        "phase8_self_state_reduction_audit": {
            "source_location": "unified_aco_v1_2/runner.py:619-624",
            "exact_update_equation": "s_{t+dt} = clip_[0,1](s_t + dt * (ds_gain * max(0, p_int - 0.50) - 0.008 * s_t))",
            "ruling": "NARROWED — mathematically identical to a 1D leaky scalar damage-history accumulator; supports persistent damage-history-dependent regulation, NOT autobiographical selfhood or personal identity.",
        },
        "ng2_rows": ng2_rows,
        "phase8_rows": p8_rows,
    }
    out_path = ROOT / "phase8_9_audit_remediation_v1" / "outputs" / "ws2_reduction_challenge.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    res = run_ws2()
    print(json.dumps({k: v for k, v in res.items() if k not in ("ng2_rows", "phase8_rows")}, indent=2))
