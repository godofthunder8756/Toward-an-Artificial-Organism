# Phase 9 NG-3 Results: Physical Analog KCL Circuit, `Phi_MIP^do` & SPICE Blueprint (`neuromorphic_aco_v1_5`)

## Executive Summary

Executed under [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) and [PRECAUTIONARY_ETHICS_CHARTER_v2.md](./PRECAUTIONARY_ETHICS_CHARTER_v2.md) (`bounded_finite_horizon = True`, `T_LIFE = 36.0 us`, **`physical_hardware_fabricated = False`**, `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`), `neuromorphic_aco_v1_5` evaluated a `1,536`-node physical mixed-signal analog KCL circuit (`±1.0 V` CMOS supply rails, `C_0 = 1.0 nF ± 0.5%`, `G_0 = 1.0 mS ± 0.5%`, `±1.0%` per-node `tau_i` spread, Johnson-Nyquist thermal current scaling `sqrt(G_i)`, `100 uF` storage capacitor starting uncharged at `V_cap(0) = 0.0 V`, exact `0 V -> 0 A` quiescence) across `32` fresh untouched confirmatory seeds (`18100..18131`, `ds_gain = 0.45`).

* Frozen confirmatory verdict: **`POSITIVE_NG3_PHYSICAL_KCL_CIRCUIT_AND_PHI_MIP_ACQUIRED`** (**`29 / 32 = 90.6%`** passed ALL 10 binding criteria simultaneously vs `23 / 32` required under [NEUROMORPHIC_ACO_PROTOCOL_v1_5.md](./NEUROMORPHIC_ACO_PROTOCOL_v1_5.md); exact one-sided binomial $p = 1.28 \times 10^{-6}$).
* Validity gates and independent audit/replay: **`VALID`** across all 4 validity gates (`G1–G4` PASS, `32 / 32` exact `0 V -> 0 A` quiescence), with **`32 / 32` exact independent JSONL trace audits and fresh-instance replays** achieving **`max_abs_err = 0.00e+00`** ([neuromorphic_aco_results_v1_5/confirmatory/audit_replay.json](./neuromorphic_aco_results_v1_5/confirmatory/audit_replay.json)).
* **Closes Next-Gen Frontier 3 (`NG-3` — Physical KCL Circuit Verification, Interventional `Phi_MIP^do`, and SPICE Blueprint):**
  * **Interventional `Phi_MIP^do` (`32 / 32 = 100.0%` across all three `Phi` criteria):** Closed-loop `neuromorphic_aco` achieved median interventional bidirectional causal irreducibility **`Phi_MIP^do = 1.5747 nats` (`2.2718 bits`, `total_EI = 5.0966 nats`)**, while **ALL FOUR ablated circuit topologies vanished to `0.0000 nats`** (`open_loop_feedforward = 0.0000`, `r_intercept = 0.0000`, `no_write = 0.0000`, `valence_lesion = 0.0000`).
  * **Foundry-matched physical KCL survival:** Under permanent untrimmed `±0.5%` `C_i`/`G_i` mismatch (`±1.0%` `tau_i` spread, 5x wider than standard 65nm MIM `0.1%`), `neuromorphic_aco` started at `V_cap = 0.00 V`, charged to `19.0 uJ -> 48.0 uJ -> 33.5 uJ` (`V_cap_end = 0.82 V`, `mean_power = 48.8 mW`, `max |V| = 0.681 V <= 1.0 V`), finishing at **`b_end = 0.0358`** (`r_rel = 0.882`, `safe_p2 = 1.00`), beating all 8 ablated circuit arms (`open_loop_feedforward = 0.9996`, `no_write = 0.9996`, `r_intercept = 0.9996`, `fixed_50_50 = 0.9995`, `no_earn_zero_cap = 0.9996`, `valence_lesion = 0.9996`, `foc_rival = 0.6659`, `episodic_reset = 0.6073`).
  * **Hardware Blueprint & Experimental Pelgrom Boundary:** Systematic sweeps across `v1..v1_5` identified two hardware design laws — die-specific metacognitive mismatch calibration and a `<= 2.0%` Wishart mode-stability Pelgrom matching bound — documented alongside synthesizable SPICE netlist [neuromorphic_aco_circuit_v1.cir](./neuromorphic_aco_circuit_v1.cir) and [NEUROMORPHIC_HARDWARE_SPEC_v1_2.md](./NEUROMORPHIC_HARDWARE_SPEC_v1_2.md).
* **Honesty & epistemic boundary:** `physical_hardware_fabricated = False` and `c7_phenomenal_claim_made = False`.

---

## Frozen Provenance

* Freeze manifest: [NEUROMORPHIC_ACO_FREEZE_v1_5.json](./NEUROMORPHIC_ACO_FREEZE_v1_5.json) (SHA-256 `a1270b2178259b2970db2b2ac3fd588398a0ac292c4b71731d6fb50f94eba425`).
* Engineering calibration (`18000..18007`): [neuromorphic_aco_results_v1_5/engineering/summary.json](./neuromorphic_aco_results_v1_5/engineering/summary.json) (SHA-256 `083602efe65df0821c40093ed3e70a4253e8d6a1bec10b050dfe3f4b5378f689`) selected `ds_gain = 0.45` (`7 / 8` all-10, `med_b_end = 0.0234`, `phi_do = 1.6003 nats`).
* Confirmatory summary (`18100..18131`): [neuromorphic_aco_results_v1_5/confirmatory/summary.json](./neuromorphic_aco_results_v1_5/confirmatory/summary.json).
* Independent audit and exact replay (`32 / 32`, `max_err = 0.00e+00`): [neuromorphic_aco_results_v1_5/confirmatory/audit_replay.json](./neuromorphic_aco_results_v1_5/confirmatory/audit_replay.json).

---

## Binding Criterion Pass Rates (`18100..18131`, `N = 32`, `ds_gain = 0.45`)

| Criterion | Pass Count | Rate | One-Sided Binomial $p$ |
| --- | ---: | ---: | ---: |
| `NG3_kcl_mismatch_robust_survival` | `30 / 32` | `93.8%` | $1.23 \times 10^{-7}$ |
| `NG3_capacitor_zero_init_beats_no_earn` | `30 / 32` | `93.8%` | $1.23 \times 10^{-7}$ |
| `NG3_beats_no_write_and_r_intercept` | `31 / 32` | `96.9%` | $7.68 \times 10^{-9}$ |
| `NG3_beats_fixed_50_50_and_foc_rival` | `32 / 32` | `100.0%` | $2.33 \times 10^{-10}$ |
| `NG3_beats_episodic_reset_and_valence_lesion` | `31 / 32` | `96.9%` | $7.68 \times 10^{-9}$ |
| `NG3_phi_mip_positive` (`1.5747 nats = 2.27 bits`) | `32 / 32` | `100.0%` | $2.33 \times 10^{-10}$ |
| `NG3_phi_mip_exceeds_open_loop_feedforward` (`0.0000`) | `32 / 32` | `100.0%` | $2.33 \times 10^{-10}$ |
| `NG3_phi_mip_exceeds_r_intercept_and_no_write` (`0.0000`) | `32 / 32` | `100.0%` | $2.33 \times 10^{-10}$ |
| `NG3_async_poisson_physical_time` (`1,834` ev, `CV=0.995`) | `32 / 32` | `100.0%` | $2.33 \times 10^{-10}$ |
| `NG3_physical_power_and_energy_conservation` | `32 / 32` | `100.0%` | $2.33 \times 10^{-10}$ |
| **All 10 criteria jointly (`>= 23 / 32`)** | **`29 / 32`** | **`90.6%`** | **$1.28 \times 10^{-6}$** |

## Confirmatory Circuit Arm Medians (`18100..18131`)

| Circuit Arm | `b_p1` | **`b_end`** | `E_cap` (`s1/s2/end uJ`) | `V_cap_end` | `Power` | `Phi_MIP^do` (`nats / bits`) |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| **`neuromorphic_aco`** | **`0.0113`** | **`0.0358`** | **`19.0 / 48.0 / 33.5`** | **`0.82 V`** | **`48.8 mW`** | **`1.5747 / 2.2718`** |
| `open_loop_feedforward` | `0.5386` | `0.9996` | `19.0 / 34.8 / 34.8` | `0.83 V` | `20.4 mW` | `0.0000 / 0.0000` |
| `no_write` | `1.0001` | `0.9996` | `5.6 / 0.0 / 0.0` | `0.00 V` | `0.8 mW` | `0.0000 / 0.0000` |
| `r_intercept` | `1.0001` | `0.9996` | `5.6 / 0.0 / 0.0` | `0.00 V` | `0.7 mW` | `0.0000 / 0.0001` |
| `fixed_50_50` | `0.5290` | `0.9995` | `19.0 / 30.4 / 30.4` | `0.78 V` | `21.7 mW` | — |
| `foc_rival` | `0.2467` | `0.6659` | `12.0 / 45.2 / 38.5` | `0.88 V` | `36.8 mW` | — |
| `no_earn_zero_cap` | `0.5459` | `0.9996` | `0.0 / 0.0 / 0.0` | `0.00 V` | `20.5 mW` | — |
| `episodic_reset` | `0.0113` | `0.6073` | `19.0 / 0.0 / 0.0` | `0.00 V` | `38.0 mW` | — |
| `valence_lesion` | `0.4930` | `0.9996` | `19.0 / 3.4 / 3.4` | `0.26 V` | `20.8 mW` | `0.0000 / 0.0000` |
