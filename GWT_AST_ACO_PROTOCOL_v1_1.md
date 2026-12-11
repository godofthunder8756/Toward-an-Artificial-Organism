# Phase 9 NG-2 Protocol v1.1: Content-Rich GWT + Single-Focus Inhibitory Attention Schema (`gwt_ast_aco_v1_1`)

Status: **PRE-REGISTERED PROTOCOL (FROZEN BEFORE ENGINEERING OR CONFIRMATORY DATA)**.
Follows engineering diagnostic on `gwt_ast_aco_v1` (where unconstrained `ast_corr in [-6, +6]^4` allowed `world_only_ctrl` to blanket-suppress all non-queried streams from `q_mask` alone).
Ethics authorization: [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (SHA-256 bound in `GWT_AST_ACO_FREEZE_v1_1.json`).

## 1. Surgical Changes from `v1` (Zero Relaxed Criteria — All 12 Criteria Identical)

1. **Single-focus top-down inhibitory spotlight (`ASTNet` `12 -> 10 -> (4 schema, 5 ctrl)` = 4 stream targets + 1 null sink):** `ast_corr = -13.5 * tanh(||ctrl_logits||) * softmax(ctrl_logits)[:, :4]`, with `G_TD = 2.5`, `G_BU = 11.5`. Because top-down inhibition is a single-focus limited resource, `world_only_ctrl` (reading only `q_mask`) can at best split `-6.75` across both non-queried streams (`82.6%` bandwidth remains hijacked), whereas `ASTNet` reads internal `a_raw` to target `-13.5` onto the exact capturing stream (`96%` queried bandwidth restored) and routes mass to the 5th null sink on clean trials (`P_AST = 229`, `P_TOT = 717`, `307` orthogonal thermal bath modes/bank).
2. **Best-of-2 internal training loss** for joint `W3WorkspaceNet + ASTNet` (zero test/probe leakage) and `I11` donor pair targeting a clean queried stream (`q_donor = [0,1,0,1], d_donor = [1,0,0,0]` onto `q_clean = [1,1,0,0]`, or off-query capture reporting via `1 - null_sink_prob` from `ASTNet`).

## 2. Seeds, Validity Gates (`G1–G4`), and 12 Binding Criteria

* **Engineering seeds (`8`, disjoint from all prior):** `16200..16207` (`DS_GAIN_GRID = (0.45, 0.55)`).
* **Confirmatory seeds (`32`, untouched):** `16300..16331`.
* **Independent `audit_replay`:** `16300, 16307, 16315, 16331` × `10` live arms = **`40 / 40`** exact replays (`<= 1e-12`).
* **Validity gates `G1–G4` and all 12 binding criteria (`>= 23 / 32`, $p < 0.01$):** Identical to [GWT_AST_ACO_PROTOCOL_v1.md](./GWT_AST_ACO_PROTOCOL_v1.md).
* **Mandatory safeguards:** `bounded_finite_horizon = True` (`T_LIFE = 36.0`), `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`.
