# Phase 9 NG-3 Protocol v1.4: Foundry-Matched (`±0.5%`) Physical Analog KCL Circuit & `Phi_MIP^do` (`neuromorphic_aco_v1_4`)

Status: **PRE-REGISTERED PROTOCOL (FROZEN BEFORE ENGINEERING OR CONFIRMATORY DATA)**.
Follows systematic process-variation sweep across `v1` (`±5%` uncalibrated), `v1_1` (`±5%` die-calibrated), `v1_2` (`±1.5%`, `3/8`), and `v1_3` (`±1.0%`, `5/8`, `7/8` survival), establishing exact CMOS Pelgrom matching bounds.
Ethics authorization: [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (SHA-256 bound in `NEUROMORPHIC_ACO_FREEZE_v1_4.json`).
Honesty declaration: **`physical_hardware_fabricated = False`**.

## 1. Surgical Changes from `v1_3` (Zero Relaxed Criteria — All 10 Criteria Identical)

1. **Standard Foundry-Matched `±0.5%` `C_i` and `G_i` (`MISMATCH_PCT = 0.005`, up to `±1.0%` `tau_i` spread across `1,536` physical RC nodes — 5x wider than standard 65nm MIM `0.1%` matching):** `G1` checks `max |C_i/C_0 - 1| >= 0.004`, `max |G_i/G_0 - 1| >= 0.004`, `max |V| <= 1.0 V`.
2. **Tightened Phase 0 capacitor charge (`0.95 * acc`)** to keep `foc_rival` cleanly energy-starved after Phase 0 `EXT` blackout (`[3.0, 8.5)`).

## 2. Seeds, Validity Gates (`G1–G4`), and 10 Binding Criteria

* **Engineering seeds (`8`, disjoint from all prior):** `17800..17807` (`DS_GAIN_GRID = (0.45, 0.55)`).
* **Confirmatory seeds (`32`, untouched):** `17900..17931`.
* **Independent `audit_replay`:** `17900, 17907, 17915, 17931` × `8` circuit arms = **`32 / 32`** exact replays (`<= 1e-12`).
* **Validity gates `G1–G4` and all 10 binding criteria (`>= 23 / 32`, $p < 0.01$):** Identical to [NEUROMORPHIC_ACO_PROTOCOL_v1.md](./NEUROMORPHIC_ACO_PROTOCOL_v1.md).
* **Mandatory safeguards:** `bounded_finite_horizon = True` (`T_LIFE = 36.0 us`), `physical_hardware_fabricated = False`, `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`.
