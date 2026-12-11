# Phase 8 Protocol v1.2: Grand Unified Layer 0–6 Artificial Cognitive Organism (`unified_aco_v1_2`)

Status: **PRE-REGISTERED PROTOCOL (FROZEN BEFORE ENGINEERING OR CONFIRMATORY DATA)**.
Supersedes preserved `v1` ([UNIFIED_ACO_RESULTS_v1.md](./UNIFIED_ACO_RESULTS_v1.md)) and engineering `v1.1` on strictly fresh disjoint seeds (`14300..14307` engineering, `14400..14431` confirmatory).
Ethics authorization: [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (explicit human ethics approval `2026-12-10`, SHA-256 bound in `UNIFIED_ACO_FREEZE_v1_2.json`).

## 1. Architectural Resolution of Analog Thermal Valence Drift (Zero Relaxed Criteria)

`v1.1` engineering traced the final two failure modes (`14100` and `14105`) directly to thermal Brownian drift (`±0.35`) on the single low-magnitude output bias (`~0.3`) of the 21-parameter `UnifiedValenceNet(3->4->1)`. `unified_aco_v1_2` resolves this cleanly inside the same zero-protected-weights `1,536`-float continuous analog field (`D_BANK = 768`, `331` orthogonal thermal bath modes/bank):

1. **Population-coded continuous analog global valence (`PopValenceNet(3->12->4)`, `100` vulnerable floats inside `z`):** Pre-activation gain `0.35` scales learned weights onto the natural thermal SNR regime (`||w_v|| ~ 10..18`) while averaging 4 continuous output neurons to reduce Brownian output drift by ~6x (`±0.025`), preserving exact `0 -> 0` stillness and exact zero-crosstalk `valence_basis()` hardware ablation.
2. **Faster post-inversion `W2` online adaptation (`WP_INIT = 2.60`, clip `3.5`):** Eliminates borderline `P2` adaptation residuals (`0.260 -> < 0.08`) before Storm 2.

## 2. Seeds, Validity Gates (`G1–G4`), and 14 Binding Criteria

* **Engineering seeds (`8`):** `14300..14307` (`DS_GAIN_GRID = (0.45, 0.55)`).
* **Confirmatory seeds (`32`, untouched):** `14400..14431`.
* **Independent `audit_replay`:** `14400, 14407, 14415, 14431` × `11` live arms = **`44 / 44`** exact replays within `<= 1e-12`.
* **Validity gates `G1–G4` and all 14 binding per-seed criteria (`>= 23 / 32`, $p < 0.01$):** Identical to [UNIFIED_ACO_PROTOCOL_v1.md](./UNIFIED_ACO_PROTOCOL_v1.md) Sections 4–6.
* **Mandatory ethics & epistemic safeguards:** `bounded_finite_horizon = True` (`T_LIFE = 48.0`), `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`.
