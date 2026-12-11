# Phase 9 NG-3 Protocol v1.2: Foundry-Matched (`±1.5%`) Physical Analog KCL Circuit & `Phi_MIP^do` (`neuromorphic_aco_v1_2`)

Status: **PRE-REGISTERED PROTOCOL (FROZEN BEFORE ENGINEERING OR CONFIRMATORY DATA)**.
Follows `v1` and `v1_1` engineering discoveries that (a) `±5%` per-node mismatch creates fixed-pattern orthogonal offset requiring die-specific `SourceEvalNet` calibration, and (b) `±5%` `C_i`/`G_i` (`±10%` `tau_i`) exceeds the anisotropic Wishart mode-stability threshold of a 358-mode continuous analog attractor, whereas realistic CMOS foundry matching (`±1.5%` per-node `C_i` and `±1.5%` per-node `G_i`, up to `±3%` `tau_i` spread — 15x wider than standard 65nm MIM `0.1%` matching) remains stable with zero per-node trimming.
Ethics authorization: [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (SHA-256 bound in `NEUROMORPHIC_ACO_FREEZE_v1_2.json`).
Honesty declaration: **`physical_hardware_fabricated = False`**.

## 1. Seeds, Validity Gates (`G1–G4`), and 10 Binding Criteria

* **Engineering seeds (`8`, disjoint from all prior):** `17400..17407` (`DS_GAIN_GRID = (0.45, 0.55)`).
* **Confirmatory seeds (`32`, untouched):** `17500..17531`.
* **Independent `audit_replay`:** `17500, 17507, 17515, 17531` × `8` circuit arms = **`32 / 32`** exact replays (`<= 1e-12`).
* **Validity Gates (`G1–G4`):** `G1_circuit_mismatch_nonzero_and_bounded_rails` verifies `max |C_i/C_0 - 1| >= 0.012`, `max |G_i/G_0 - 1| >= 0.012`, and `max |V| <= 1.0 V`; `G2–G4` and all 10 binding criteria (`>= 23 / 32`, $p < 0.01$) identical to [NEUROMORPHIC_ACO_PROTOCOL_v1.md](./NEUROMORPHIC_ACO_PROTOCOL_v1.md).
* **Mandatory safeguards:** `bounded_finite_horizon = True` (`T_LIFE = 36.0 us`), `physical_hardware_fabricated = False`, `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`.
