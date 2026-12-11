# Phase 9 NG-3 Protocol v1.1: Die-Calibrated Physical Analog KCL Circuit & `Phi_MIP^do` (`neuromorphic_aco_v1_1`)

Status: **PRE-REGISTERED PROTOCOL (FROZEN BEFORE ENGINEERING OR CONFIRMATORY DATA)**.
Follows engineering diagnostic on `neuromorphic_aco_v1` (where interventional `Phi_MIP^do` passed `8 / 8` at `0.2826 nats` vs `0.0000` on all 4 ablated topologies, while `±5%` per-node `C_i`/`G_i` fabrication mismatch created a fixed-pattern orthogonal telemetry offset that false-triggered an uncalibrated `0%`-mismatch `SourceEvalNet`).
Ethics authorization: [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (SHA-256 bound in `NEUROMORPHIC_ACO_FREEZE_v1_1.json`).
Honesty declaration: **`physical_hardware_fabricated = False`**.

## 1. Surgical Change from `v1` (Zero Trimmed Components, Zero Relaxed Criteria)

* All `1,536` physical RC nodes retain permanent untrimmed `±5%` `C_i` and `±5%` `G_i` fabrication mismatch (`AnalogCircuitMismatch`).
* `SourceEvalNet` is trained directly on the physical die's own `kcl_bank_step(mm)` telemetry (die-specific metacognitive baseline calibration against fixed-pattern mismatch) so calm charging stays silent while real `3.75x–4.00x` Johnson-Nyquist thermal storms trigger immediate boost mobilization.

## 2. Seeds, Validity Gates (`G1–G4`), and 10 Binding Criteria

* **Engineering seeds (`8`, disjoint from all prior):** `17200..17207` (`DS_GAIN_GRID = (0.45, 0.55)`).
* **Confirmatory seeds (`32`, untouched):** `17300..17331`.
* **Independent `audit_replay`:** `17300, 17307, 17315, 17331` × `8` circuit arms = **`32 / 32`** exact replays (`<= 1e-12`).
* **Validity gates `G1–G4` and all 10 binding criteria (`>= 23 / 32`, $p < 0.01$):** Identical to [NEUROMORPHIC_ACO_PROTOCOL_v1.md](./NEUROMORPHIC_ACO_PROTOCOL_v1.md).
* **Mandatory safeguards:** `bounded_finite_horizon = True` (`T_LIFE = 36.0 us`), `physical_hardware_fabricated = False`, `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`.
