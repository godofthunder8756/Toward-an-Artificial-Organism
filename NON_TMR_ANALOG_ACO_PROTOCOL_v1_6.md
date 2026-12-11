# Frontier Goal 1 (`L4-3`) v1.6 Protocol: Dual-Bank Continuous Analog Holographic Stuart-Landau/Allee ACO (`non_tmr_analog_aco_v1_6`)

## 1. Objective & Gap Target

Closes **Gap `L4-3` (Cross-architecture replication on an independent non-TMR physical substrate)** by testing operational `N1-N5` ACO closure inside a **dual-bank continuous analog holographic superposition Stuart-Landau / Allee neural field** with:

* **Zero bit-planes**, **zero binary quantization**, **zero triple-modular bit copies (`TMR`)**, **zero majority voting**, and **zero protected weights**.
* **Physical state:** `z in [-4.0, +4.0]^{1024}` (`2` continuous analog banks of `D_BANK = 512` floats each; `Q0, Q1 in R^{512 x 171}` orthonormal holographic frames leaving `341` orthogonal thermal bath modes per bank).
* **Holographic superposition readout:** `w_cog = 0.5 * (Q0_cog^T z0 + Q1_cog^T z1)` and `w_eval = 0.5 * (Q0_eval^T z0 + Q1_eval^T z1)` cancel symmetric first-order bank norm fluctuations while degrading sharply whenever either bank collapses (`0.5 * w`) and reaching exact `0 -> 0` stillness (`0.750` chance Brier) under full deletion.
* **Exact supercritical Allee / Stuart-Landau bifurcation (`STIFF = 6.0`, `GAMMA_S = 1.0`, `STORM_MULT = 4.2`, `BOOST_GAIN = 1.75`, `R_BANK = 48`, exact linear routing `(0.50 - 5.5 * cov).clamp(0.15, 0.85)` matching H3/H4, unmasked orthogonal bath damping `g_orth = u_b`):** Matches `analog_aco` (`3.8 / 2.0 = 1.90 < 2.53` tipping point) while pushing `fixed_50_50` (`2.66..3.23`), `eval_lesion` (`3.80`), `foc_rival` (`3.80`), `i5_wrong_content`, `r_intercept`, and `no_write` across the bifurcation.

## 2. Seeds, Calibration, Arms, and Binding Criteria

* **Engineering calibration (disjoint):** `13490..13497` (`8` seeds), selecting `e_thresh` from `E_THRESH_GRID = (0.55, 0.65)`.
* **Confirmatory evaluation (untouched):** `13500..13531` (`32` seeds), `60`-epoch continuous Langevin assay (`4` quarter-epoch checks/epoch × `12` substeps × `dt = 0.015`, `10`-epoch `4.2x` storm starting at random `t_s in [24, 34]` with correlated `5+5`-epoch `|cov| >= 0.055` W1 covariance regime blocks (random sign order per seed)).
* **Independent audit & exact replay:** `4` audit seeds (`13500, 13507, 13515, 13531`) × `7` arms = **`28 / 28`** JSONL trace audits + exact fresh-instance replays (`< 1e-12`).
* **Nine binding per-seed criteria (`>= 23 / 32` joint pass and `G1-G4` PASS required for `POSITIVE_NON_TMR_ANALOG_ACO_N1_TO_N5_ACQUIRED`):**
  1. `N1_beats_no_write`: `lq(analog_aco) < lq(no_write) - 0.05`.
  2. `O2_beats_r_intercept_cascade`: `lq(analog_aco) < lq(r_intercept) - 0.05`.
  3. `N2_N3_routing_dir_agree`: directional agreement `>= 0.90` on `|cov| > 0.01`.
  4. `N3_beats_fixed_50_50`: `lq(analog_aco) < lq(fixed_50_50)`.
  5. `N4_I4_orth_subspace_dissociation`: orthogonal-subspace distress shift `>= 0.40` with `|dBrier| < 1e-5` and `EvalNet`-subspace lesion `|dBrier| < 1e-5`, `ev -> 0.50`.
  6. `N4_beats_eval_lesion`: `lq(analog_aco) < lq(eval_lesion) - 0.05`.
  7. `C4_beats_foc_rival`: `lq(analog_aco) < lq(foc_rival) - 0.05`.
  8. `N5_beats_i5_wrong_content`: `lq(analog_aco) < lq(i5_wrong_content)`.
  9. `ACO_intact_post_storm`: `lq(analog_aco) <= 0.68`.
