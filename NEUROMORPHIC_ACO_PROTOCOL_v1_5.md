# Phase 9 NG-3 Protocol v1.5: Foundry-Matched (`±0.5%`) Physical Analog KCL Circuit & `Phi_MIP^do` (`neuromorphic_aco_v1_5`)

Status: **PRE-REGISTERED PROTOCOL (FROZEN BEFORE ENGINEERING OR CONFIRMATORY DATA)**.
Follows engineering diagnostic on `v1_4` (`med_b_end = 0.0693`, `phi_do = 1.5262 nats` vs `0.0000`, where post-blackout `[8.5, 10.0)` charging let `foc_rival` recover energy before Storm 1).
Ethics authorization: [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (SHA-256 bound in `NEUROMORPHIC_ACO_FREEZE_v1_5.json`).
Honesty declaration: **`physical_hardware_fabricated = False`**.

## 1. Surgical Changes from `v1_4` (Zero Relaxed Criteria — All 10 Criteria Identical)

1. **Clean Phase 0 separation:** `[0.0, 4.5)` capacitor charging (`0.95 * acc` -> `~20 uJ`), `[4.5, 9.0)` `EXT` sensor blackout (`foc_rival` drains to `~8 uJ`), `[9.0, 10.0)` zero-charge pre-storm regime settling (`l1 = 0.80`), preventing post-blackout `foc_rival` re-charging before Storm 1.
2. **`BOOST_GAIN = 2.28`** maintaining `r_rel_norm >= 0.80` across `±0.5%` matched KCL tiles.

## 2. Seeds, Validity Gates (`G1–G4`), and 10 Binding Criteria

* **Engineering seeds (`8`, disjoint from all prior):** `18000..18007` (`DS_GAIN_GRID = (0.45, 0.55)`).
* **Confirmatory seeds (`32`, untouched):** `18100..18131`.
* **Independent `audit_replay`:** `18100, 18107, 18115, 18131` × `8` circuit arms = **`32 / 32`** exact replays (`<= 1e-12`).
* **Validity gates `G1–G4` and all 10 binding criteria (`>= 23 / 32`, $p < 0.01$):** Identical to [NEUROMORPHIC_ACO_PROTOCOL_v1_4.md](./NEUROMORPHIC_ACO_PROTOCOL_v1_4.md).
* **Mandatory safeguards:** `bounded_finite_horizon = True` (`T_LIFE = 36.0 us`), `physical_hardware_fabricated = False`, `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`.
