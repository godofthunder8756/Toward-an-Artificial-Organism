# Phase 9 NG-1 Protocol v1.1: Endogenous Genesis / Developmental Self-Assembly ACO (`genesis_aco_v1_1`)

Status: **PRE-REGISTERED PROTOCOL (FROZEN BEFORE ENGINEERING OR CONFIRMATORY DATA)**.
Follows engineering diagnostic on `genesis_aco_v1` (where all 8 seeds achieved `b_birth = 1.015 -> b_adult = 0.0194`, `C4 = 0.994`, `I4 = +0.996`, `I8 = +0.987`, `allee_eq = 1.004`, while Storm 1 onset lagged due to imbalanced `SourceEvalNet` developmental puffs and under-grown `|wv| = 8.05`).
Ethics authorization: [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (SHA-256 bound in `GENESIS_ACO_FREEZE_v1_1.json`).

## 1. Surgical Changes from `v1` (Zero Relaxed Criteria — All 15 Criteria Identical)

1. **Balanced early-onset developmental `SourceEvalNet` puffs:** Includes `0.10s` early-onset `INT` puffs alongside multi-scale wear (`0.20, 0.35, 0.55, 1.0`), `ORTH_I4`, `BOTH`, `EXT`, `CLEAN`, and `CALM_XOR` (5 positive `INT` vs 3 negative `INT` per 16-sample developmental minibatch), enabling rapid Storm-1 onset detection at `oe ~ 0.75`.
2. **Full-SNR developmental `PopValenceNet` growth:** `DEV_RATES = (12, 12, 24, 12, 14)` and `lr_v` scale `0.075` (`max_step = 1.1`), growing `|w_v|` online from random noise to full thermal-SNR amplitude (`~14..17`) inside `z`.

## 2. Seeds, Validity Gates (`G1–G4`), and 15 Binding Criteria

* **Engineering seeds (`8`, disjoint from all prior):** `15200..15207` (`DS_GAIN_GRID = (0.45, 0.55)`).
* **Confirmatory seeds (`32`, untouched):** `15300..15331`.
* **Independent `audit_replay`:** `15300, 15307, 15315, 15331` × `12` live arms = **`48 / 48`** exact replays (`<= 1e-12`).
* **Validity gates `G1–G4` and all 15 binding criteria (`>= 23 / 32`, $p < 0.01$):** Identical to [GENESIS_ACO_PROTOCOL_v1.md](./GENESIS_ACO_PROTOCOL_v1.md).
* **Mandatory safeguards:** `bounded_finite_horizon = True` (`T_TOTAL = 82.0`), `offline_neural_pretraining = False`, `external_optimizer_state = False`, `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`.
