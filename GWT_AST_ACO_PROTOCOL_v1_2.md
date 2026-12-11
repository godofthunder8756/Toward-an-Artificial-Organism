# Phase 9 NG-2 Protocol v1.2: 12D Content-Rich GWT + Single-Focus Inhibitory AST (`gwt_ast_aco_v1_2`)

Status: **PRE-REGISTERED PROTOCOL (FROZEN BEFORE ENGINEERING OR CONFIRMATORY DATA)**.
Follows engineering diagnostics on `v1` and `v1_1` (where `v1_1`'s single-focus inhibitory spotlight collapsed ALL NINE rivals including `world_only_ctrl = 1.0001` and `ast_lesion = 1.0001`, while `GW_DIM = 8` under-fit 6 dynamic pairs when trained simultaneously with unconverged early `ASTNet` suppression).
Ethics authorization: [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (SHA-256 bound in `GWT_AST_ACO_FREEZE_v1_2.json`).

## 1. Surgical Changes from `v1_1` (Zero Relaxed Criteria — All 12 Criteria Identical)

1. **12D Content-Rich Global Workspace (`GW_DIM = 12` inside `D_BANK = 1,152`, `2,304` continuous floats, `363` orthogonal thermal bath modes/bank):** Eliminates the 8-unit capacity bottleneck across 6 dynamic pair bindings (`P_COG = 369`, `P_AST = 229`, `P_TOT = 789`).
2. **Staged `ASTNet` warm-up (12 epochs) -> joint `W3WorkspaceNet + ASTNet` training (42 epochs):** Converges the single-focus inhibitory spotlight cleanly before fitting the 12D workspace ignition (`gw_sum ~ 0.002` reliably on single start).

## 2. Seeds, Validity Gates (`G1–G4`), and 12 Binding Criteria

* **Engineering seeds (`8`, disjoint from all prior):** `16400..16407` (`DS_GAIN_GRID = (0.45, 0.55)`).
* **Confirmatory seeds (`32`, untouched):** `16500..16531`.
* **Independent `audit_replay`:** `16500, 16507, 16515, 16531` × `10` live arms = **`40 / 40`** exact replays (`<= 1e-12`).
* **Validity gates `G1–G4` and all 12 binding criteria (`>= 23 / 32`, $p < 0.01$):** Identical to [GWT_AST_ACO_PROTOCOL_v1.md](./GWT_AST_ACO_PROTOCOL_v1.md).
* **Mandatory safeguards:** `bounded_finite_horizon = True` (`T_LIFE = 36.0`), `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`.
