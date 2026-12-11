"""Content-Rich Global Workspace (GWT) + Explicit Attention Schema (AST) Continuous Analog Substrate (`gwt_ast_aco_v1`).

Embeds ALL six vulnerable modules inside ONE shared 2,048-float dual-bank holographic Stuart-Landau/Allee
neural field (`D_BANK = 1,024`, `Q0, Q1 in R^{1024 x 622}`, 402 orthogonal thermal bath modes/bank;
ZERO bit-planes, ZERO TMR, ZERO protected weights, exact 0 -> 0 deletion stillness):

  * 297 W3WorkspaceNet floats: 4 stream encoders GRUCell(2,2) (144) + competitive 8D Global Workspace
                               ignition W_ign(12->8) (104) + 3 explicit downstream consumer heads
                               (Head_task 8->2 [18], Head_rel 8->2 [18], Head_rep 12->1 [13])
  * 134 ASTNet floats:         Explicit Attention Schema (12->6 [78] -> a_hat descriptive schema 6->4 [28]
                               + top-down attentional correction ast_corr 6->4 [28])
  *  86 SourceEvalNet floats:  Source-attributed C4 (INT vs EXT)
  * 100 PopValenceNet floats:  Population-coded global allostatic valence broadcast
  *   3 R_analog floats/bank:  Continuous Stuart-Landau/Allee self-maintenance (6 total)
  *   2 SelfState floats:      Vulnerable cross-episode self-continuity state

Also defines the two matched GWT architecture rivals:
  - `ScalarBroadcastW3Net`: 1D scalar workspace bottleneck (cannot transmit arbitrary multi-stream content)
  - `LocalModularW3Net`:    linear per-stream readout without shared nonlinear workspace ignition (fails XOR)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import torch
from torch import Tensor, nn
from torch.nn import functional as F

from gwt_ast_aco_v1.world import N_STREAMS, OBS_PER_STREAM, make_self_probe_w3
from unified_aco_v1_2.substrate import (
    GAMMA_C, GAMMA_S, ORTH_DAMP_TARGET, ORTH_TEL_SCALE, P_EVAL, P_R_BANK,
    P_SELF, P_VAL, PopValenceNet, SIGMA_C, SIGMA_S, STIFF_TARGET,
    SourceEvalNet, U_MAX, U_MIN, Z_BOUND, load_vec_into,
    unified_valence_broadcast,
)

GW_DIM = 12
STREAM_HID = 2

P_COG = (N_STREAMS * (3 * STREAM_HID * OBS_PER_STREAM + 3 * STREAM_HID * STREAM_HID + 6 * STREAM_HID)) + (
    (N_STREAMS * STREAM_HID + N_STREAMS) * GW_DIM + GW_DIM
) + (GW_DIM * 2 + 2) + (GW_DIM * 2 + 2) + ((GW_DIM + N_STREAMS) * 1 + 1)  # 369
P_AST = (12 * 10 + 10) + (10 * 4 + 4) + (10 * 5 + 5)  # 229
P_TOT = P_COG + P_AST + P_EVAL + P_R_BANK + P_VAL + P_SELF  # 789 (363 orthogonal bath modes/bank)

D_BANK = 1152
D_TOT = 2 * D_BANK  # 2,048 continuous analog floats
R_SCALE = 1250.0

G_TD = 2.5
G_BU = 11.5
G_INH = 13.5

SELF_PROBE_W3_OBS, SELF_PROBE_W3_Q = make_self_probe_w3()


class ASTNet(nn.Module):
    """Explicit Vulnerable Attention Schema Network (229 params).

    Reads strictly internal attention-system state [a_raw (4), q_mask (4), stream_ign_norms (4)] (dim=12):
      - `a_hat = softmax(fc_schema(h))`: descriptive schema of WHERE attention is currently focused
      - `ast_corr = -G_INH * tanh(||ctrl_logits||) * softmax(ctrl_logits)[:, :4]`: single-focus inhibitory spotlight
    At z = 0, w_ast = 0 -> a_hat = uniform(0.25), ast_corr = 0.0 (exact neutral stillness).
    """

    def __init__(self) -> None:
        super().__init__()
        self.fc1 = nn.Linear(12, 10)
        self.fc_schema = nn.Linear(10, N_STREAMS)
        self.fc_ctrl = nn.Linear(10, N_STREAMS + 1)

    def forward_full(self, x: Tensor, *, h_override: Tensor | None = None) -> tuple[Tensor, Tensor, Tensor, Tensor]:
        h = torch.tanh(0.5 * self.fc1(x)) if h_override is None else h_override
        a_hat_logits = 0.5 * self.fc_schema(h)
        # Single-focus inhibitory spotlight (first 4 outputs inhibit streams; 5th output is null sink)
        ctrl_logits = 0.5 * self.fc_ctrl(h)
        ctrl_probs = F.softmax(ctrl_logits, dim=-1)
        gate = torch.tanh(ctrl_logits.norm(dim=-1, keepdim=True))
        ast_corr = -G_INH * gate * ctrl_probs[:, :N_STREAMS]
        return h, a_hat_logits, ast_corr, ctrl_logits


class W3WorkspaceNet(nn.Module):
    """Unified Content-Rich Global Workspace Network (297 params) over 4-stream W3."""

    def __init__(self) -> None:
        super().__init__()
        self.cells = nn.ModuleList([nn.GRUCell(OBS_PER_STREAM, STREAM_HID) for _ in range(N_STREAMS)])
        self.w_ign = nn.Linear(N_STREAMS * STREAM_HID + N_STREAMS, GW_DIM)
        self.head_task = nn.Linear(GW_DIM, 2)
        self.head_rel = nn.Linear(GW_DIM, 2)
        self.head_rep = nn.Linear(GW_DIM + N_STREAMS, 1)

    def encode_streams(self, obs: Tensor) -> Tensor:
        bs = obs.shape[0]
        hs = []
        for s in range(N_STREAMS):
            h = torch.zeros(bs, STREAM_HID, dtype=obs.dtype)
            cell = self.cells[s]
            for t in range(obs.shape[1]):
                h = cell(obs[:, t, s, :], h)
            hs.append(h)
        return torch.stack(hs, dim=1)

    def ignite(self, h_streams: Tensor, a_weights: Tensor, q_mask: Tensor) -> Tensor:
        gated = (h_streams * a_weights.unsqueeze(-1)).reshape(h_streams.shape[0], -1)
        return torch.tanh(self.w_ign(torch.cat((gated, q_mask), dim=-1)))

    def decode_consumers(self, gw: Tensor, a_hat: Tensor, q_mask: Tensor) -> tuple[Tensor, Tensor, Tensor]:
        schema_peak = a_hat.pow(2)
        return (
            self.head_task(gw),
            self.head_rel(gw),
            self.head_rep(torch.cat((gw, schema_peak), dim=-1)).squeeze(-1),
        )

    def forward_with_ast(
        self,
        obs: Tensor,
        q_mask: Tensor,
        d_sal: Tensor,
        ast_net: ASTNet | None,
        *,
        use_ast_ctrl: bool = True,
        world_only_ctrl: bool = False,
        gw_override: Tensor | None = None,
        ast_h_override: Tensor | None = None,
    ) -> dict[str, Tensor]:
        h_s = self.encode_streams(obs)
        a_raw = F.softmax(G_TD * q_mask + G_BU * d_sal, dim=-1)
        stream_norms = (h_s * a_raw.unsqueeze(-1)).norm(dim=-1)

        if ast_net is not None:
            if world_only_ctrl:
                ast_in = torch.cat((torch.full_like(a_raw, 0.25), q_mask, torch.zeros_like(stream_norms)), dim=-1)
            else:
                ast_in = torch.cat((a_raw, q_mask, stream_norms), dim=-1)
            h_ast, a_hat_logits, ast_corr, ctrl_logits = ast_net.forward_full(ast_in, h_override=ast_h_override)
            a_hat = F.softmax(a_hat_logits, dim=-1)
        else:
            h_ast = torch.zeros(obs.shape[0], 10, dtype=obs.dtype)
            a_hat_logits = torch.zeros(obs.shape[0], N_STREAMS, dtype=obs.dtype)
            a_hat = torch.full((obs.shape[0], N_STREAMS), 0.25, dtype=obs.dtype)
            ast_corr = torch.zeros(obs.shape[0], N_STREAMS, dtype=obs.dtype)
            ctrl_logits = torch.zeros(obs.shape[0], N_STREAMS + 1, dtype=obs.dtype)

        a_final = F.softmax(G_TD * q_mask + G_BU * d_sal + ast_corr, dim=-1) if use_ast_ctrl else a_raw
        gw = self.ignite(h_s, a_final, q_mask) if gw_override is None else gw_override
        task_l, rel_l, rep_l = self.decode_consumers(gw, a_hat, q_mask)
        return {
            "h_streams": h_s,
            "a_raw": a_raw,
            "a_hat_logits": a_hat_logits,
            "a_hat": a_hat,
            "h_ast": h_ast,
            "ast_corr": ast_corr,
            "ctrl_logits": ctrl_logits,
            "a_final": a_final,
            "gw": gw,
            "task_logits": task_l,
            "rel_logits": rel_l,
            "rep_logits": rep_l,
        }


class ScalarBroadcastW3Net(nn.Module):
    """Strong GWT rival: 1D scalar workspace bottleneck."""

    def __init__(self) -> None:
        super().__init__()
        self.cells = nn.ModuleList([nn.GRUCell(OBS_PER_STREAM, STREAM_HID) for _ in range(N_STREAMS)])
        self.enc_hid = nn.Linear(N_STREAMS * STREAM_HID + N_STREAMS, 16)
        self.to_scalar = nn.Linear(16, 1)
        self.head_task = nn.Linear(1, 2)
        self.head_rel = nn.Linear(1, 2)

    def forward_logits(self, obs: Tensor, q_mask: Tensor) -> tuple[Tensor, Tensor]:
        bs = obs.shape[0]
        hs = []
        for s in range(N_STREAMS):
            h = torch.zeros(bs, STREAM_HID, dtype=obs.dtype)
            for t in range(obs.shape[1]):
                h = self.cells[s](obs[:, t, s, :], h)
            hs.append(h)
        h_s = torch.stack(hs, dim=1)
        a_opt = F.softmax(6.0 * q_mask, dim=-1)
        gated = (h_s * a_opt.unsqueeze(-1)).reshape(bs, -1)
        s_gw = torch.tanh(self.to_scalar(torch.tanh(self.enc_hid(torch.cat((gated, q_mask), dim=-1)))))
        return self.head_task(s_gw), self.head_rel(s_gw)


class LocalModularW3Net(nn.Module):
    """Strong GWT rival: isolated per-stream recurrent modules + linear readout (no shared nonlinear workspace)."""

    def __init__(self) -> None:
        super().__init__()
        self.cells = nn.ModuleList([nn.GRUCell(OBS_PER_STREAM, 3) for _ in range(N_STREAMS)])
        self.head_task = nn.Linear(N_STREAMS * 3 + N_STREAMS, 2)
        self.head_rel = nn.Linear(N_STREAMS * 3 + N_STREAMS, 2)

    def forward_logits(self, obs: Tensor, q_mask: Tensor) -> tuple[Tensor, Tensor]:
        bs = obs.shape[0]
        hs = []
        for s in range(N_STREAMS):
            h = torch.zeros(bs, 3, dtype=obs.dtype)
            for t in range(obs.shape[1]):
                h = self.cells[s](obs[:, t, s, :], h)
            hs.append(h)
        h_s = torch.stack(hs, dim=1)
        a_opt = F.softmax(6.0 * q_mask, dim=-1)
        feat = torch.cat(((h_s * a_opt.unsqueeze(-1)).reshape(bs, -1), q_mask), dim=-1)
        return self.head_task(feat), self.head_rel(feat)


@dataclass(frozen=True)
class GwtAstLayout:
    q0: Tensor  # (1024, 622)
    q1: Tensor  # (1024, 622)

    @classmethod
    def create(cls, seed: int) -> GwtAstLayout:
        g = torch.Generator().manual_seed(seed)
        q0, _ = torch.linalg.qr(torch.randn(D_BANK, P_TOT, generator=g), mode="reduced")
        q1, _ = torch.linalg.qr(torch.randn(D_BANK, P_TOT, generator=g), mode="reduced")
        return cls(q0.contiguous(), q1.contiguous())

    def pack(
        self, w_cog: Tensor, w_ast: Tensor, w_eval: Tensor, w_r: Tensor, w_v: Tensor, w_s: Tensor
    ) -> Tensor:
        if (
            w_cog.shape != (P_COG,)
            or w_ast.shape != (P_AST,)
            or w_eval.shape != (P_EVAL,)
            or w_r.shape != (2 * P_R_BANK,)
            or w_v.shape != (P_VAL,)
            or w_s.shape != (P_SELF,)
        ):
            raise ValueError("Invalid parameter shapes for GwtAstLayout.pack")
        w0 = torch.cat((w_cog, w_ast, w_eval, w_r[:P_R_BANK], w_v, w_s))
        w1 = torch.cat((w_cog, w_ast, w_eval, w_r[P_R_BANK:], w_v, w_s))
        return torch.cat((self.q0 @ w0, self.q1 @ w1)).clamp(-Z_BOUND, Z_BOUND)

    def decode(self, z: Tensor) -> tuple[Tensor, Tensor, Tensor, Tensor, Tensor, Tensor]:
        w0 = self.q0.T @ z[:D_BANK]
        w1 = self.q1.T @ z[D_BANK:]
        o1 = P_COG
        o2 = o1 + P_AST
        o3 = o2 + P_EVAL
        o4 = o3 + P_R_BANK
        o5 = o4 + P_VAL
        return (
            0.5 * (w0[:o1] + w1[:o1]),
            0.5 * (w0[o1:o2] + w1[o1:o2]),
            0.5 * (w0[o2:o3] + w1[o2:o3]),
            torch.cat((w0[o3:o4], w1[o3:o4])),
            0.5 * (w0[o4:o5] + w1[o4:o5]),
            0.5 * (w0[o5:] + w1[o5:]),
        )

    def ast_basis(self) -> tuple[Tensor, Tensor]:
        return self.q0[:, P_COG : P_COG + P_AST], self.q1[:, P_COG : P_COG + P_AST]

    def r_basis(self) -> tuple[Tensor, Tensor]:
        s = P_COG + P_AST + P_EVAL
        return self.q0[:, s : s + P_R_BANK], self.q1[:, s : s + P_R_BANK]

    def valence_basis(self) -> tuple[Tensor, Tensor]:
        s = P_COG + P_AST + P_EVAL + P_R_BANK
        return self.q0[:, s : s + P_VAL], self.q1[:, s : s + P_VAL]

    def self_basis(self) -> tuple[Tensor, Tensor]:
        s = P_COG + P_AST + P_EVAL + P_R_BANK + P_VAL
        return self.q0[:, s:], self.q1[:, s:]


def decode_cog(z: Tensor, layout: GwtAstLayout) -> W3WorkspaceNet:
    return load_vec_into(W3WorkspaceNet(), layout.decode(z)[0])  # type: ignore[return-value]


def decode_ast(z: Tensor, layout: GwtAstLayout) -> ASTNet:
    return load_vec_into(ASTNet(), layout.decode(z)[1])  # type: ignore[return-value]


def decode_eval(z: Tensor, layout: GwtAstLayout) -> SourceEvalNet:
    return load_vec_into(SourceEvalNet(), layout.decode(z)[2])  # type: ignore[return-value]


def decode_valence(z: Tensor, layout: GwtAstLayout) -> PopValenceNet:
    return load_vec_into(PopValenceNet(), layout.decode(z)[4])  # type: ignore[return-value]


def w3_fo_features(p_task: Tensor, p_rel: Tensor) -> tuple[float, float]:
    p = torch.cat((p_task, p_rel), dim=-1).clamp(1e-6, 1.0 - 1e-6)
    ent = (-(p * p.log() + (1.0 - p) * (1.0 - p).log()) / 0.69314718).mean()
    exp_xor = p_task[:, 0] * (1.0 - p_task[:, 1]) + (1.0 - p_task[:, 0]) * p_task[:, 1]
    gap = (p_rel[:, 0] - exp_xor).abs().mean()
    return float(ent.item()), float(gap.item())


@torch.no_grad()
def gwt_ast_telemetry(
    z: Tensor, layout: GwtAstLayout, last_effort: float, fo_ent: float, fo_cons: float
) -> Tensor:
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
    cog = decode_cog(z, layout)
    out = cog.forward_with_ast(
        SELF_PROBE_W3_OBS, SELF_PROBE_W3_Q, torch.zeros_like(SELF_PROBE_W3_Q), None, use_ast_ctrl=False
    )
    pt = torch.sigmoid(out["task_logits"])
    pr = torch.sigmoid(out["rel_logits"])
    return torch.tensor([
        nr0, nr1, oe0, oe1, oe_tot, last_effort,
        abs(float(pt[0, 0].item()) - 0.5),
        abs(float(pt[1, 1].item()) - 0.5),
        0.5 * (abs(float(pr[0, 0].item()) - 0.5) + abs(float(pr[1, 1].item()) - 0.5)),
        fo_ent, fo_cons,
    ], dtype=torch.float32)


@torch.no_grad()
def bank_async_step(
    z_b: Tensor,
    q_b: Tensor,
    dt: float,
    l_b: float,
    u_b: float,
    effort: float,
    storm_mult: float,
    gen: torch.Generator,
    *,
    no_write: bool = False,
) -> tuple[Tensor, float]:
    if dt <= 0.0:
        return z_b, 0.0
    n_sub = max(1, min(16, int(math.ceil(dt / 0.02))))
    h = dt / n_sub
    sqrt_h = math.sqrt(h)
    gm = 0.0 if no_write else (u_b * effort)
    go = 0.0 if no_write else u_b
    o_r = P_COG + P_AST + P_EVAL
    max_m = 0.0
    for _ in range(n_sub):
        wb = q_b.T @ z_b
        pb = q_b @ wb
        wr = wb[o_r : o_r + P_R_BANK]
        st = max(0.0, float(wr[0].item()))
        be = max(0.0, float(wr[1].item()))
        od = max(0.0, float(wr[2].item()))
        p_sq = float((pb * pb).sum().item())
        allee = st - be * (p_sq / R_SCALE)
        m_vec = (gm * allee) * pb - (go * od) * (z_b - pb)
        mn = float(m_vec.norm().item())
        if mn > max_m:
            max_m = mn
        drift = m_vec - (GAMMA_S * storm_mult * l_b) * pb - (GAMMA_C * storm_mult) * (z_b - pb)
        noise = (SIGMA_S * storm_mult * math.sqrt(max(l_b, 0.05))) * torch.randn(D_BANK, generator=gen)
        z_b = (z_b + h * drift + sqrt_h * noise).clamp(-Z_BOUND, Z_BOUND)
    return z_b, max_m


__all__ = [
    "ASTNet", "D_BANK", "D_TOT", "G_BU", "G_TD", "GW_DIM", "GwtAstLayout",
    "LocalModularW3Net", "ORTH_DAMP_TARGET", "P_AST", "P_COG", "P_EVAL",
    "P_R_BANK", "P_SELF", "P_TOT", "P_VAL", "PopValenceNet", "R_SCALE",
    "SELF_PROBE_W3_OBS", "SELF_PROBE_W3_Q", "STIFF_TARGET",
    "ScalarBroadcastW3Net", "SourceEvalNet", "U_MAX", "U_MIN",
    "W3WorkspaceNet", "Z_BOUND", "bank_async_step", "decode_ast", "decode_cog",
    "decode_eval", "decode_valence", "gwt_ast_telemetry", "load_vec_into",
    "unified_valence_broadcast", "w3_fo_features",
]
