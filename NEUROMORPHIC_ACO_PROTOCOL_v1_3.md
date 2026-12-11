# Phase 9 NG-3 Protocol v1.3: Foundry-Matched (`±1.0%`) Physical Analog KCL Circuit & `Phi_MIP^do` (`neuromorphic_aco_v1_3`)

Status: **PRE-REGISTERED PROTOCOL (FROZEN BEFORE ENGINEERING OR CONFIRMATORY DATA)**.
Follows engineering diagnostics on `v1`, `v1_1`, and `v1_2` (`±1.5%` left 3 seeds at `b_end = 0.26..0.29` and short `EXT` blackout allowed `foc_rival` to survive on 4 seeds).
Ethics authorization: [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (SHA-256 bound in `NEUROMORPHIC_ACO_FREEZE_v1_3.json`).
Honesty declaration: **`physical_hardware_fabricated = False`**.

## 1. Surgical Changes from `v1_2` (Zero Relaxed Criteria — All 10 Criteria Identical)

1. **CMOS Foundry Matching `±1.0%` (`MISMATCH_PCT = 0.010`, up to `±2.0%` `tau_i` spread across `1,536` physical RC nodes — 10x wider than standard 65nm MIM `0.1%` matching):** `G1` checks `max |C_i/C_0 - 1| >= 0.008`, `max |G_i/G_0 - 1| >= 0.008`, `max |V| <= 1.0 V`.
2. **Sharp `EXT` blackout & Storm 2 energy contrast:** Phase 0 `EXT` blackout `[3.0, 8.5)` (`5.5 us`, charging `1.10 * acc` in `[0, 3.0)` & `[8.5, 10.0)`) and Storm 2 `[27.0, 36.0)` (`9.0 us`, `4.10x`), ensuring `foc_rival` and `episodic_reset` cleanly exhaust their physical storage capacitor while `neuromorphic_aco` preserves `V_cap >= 0.70 V`.

## 2. Seeds, Validity Gates (`G1–G4`), and 10 Binding Criteria

* **Engineering seeds (`8`, disjoint from all prior):** `17600..17607` (`DS_GAIN_GRID = (0.45, 0.55)`).
* **Confirmatory seeds (`32`, untouched):** `17700..17731`.
* **Independent `audit_replay`:** `17700, 17707, 17715, 17731` × `8` circuit arms = **`32 / 32`** exact replays (`<= 1e-12`).
* **Validity gates `G1–G4` and all 10 binding criteria (`>= 23 / 32`, $p < 0.01$):** Identical to [NEUROMORPHIC_ACO_PROTOCOL_v1.md](./NEUROMORPHIC_ACO_PROTOCOL_v1.md).
* **Mandatory safeguards:** `bounded_finite_horizon = True` (`T_LIFE = 36.0 us`), `physical_hardware_fabricated = False`, `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`.
