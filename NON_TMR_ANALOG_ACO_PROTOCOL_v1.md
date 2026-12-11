# Frontier Goal 1 (`L4-3`) Protocol: Independent Non-TMR Continuous Analog ACO (`non_tmr_analog_aco_v1`)

## 1. Objective & Gap Target

Closes **Gap `L4-3` (Cross-architecture replication on an independent non-TMR physical substrate)** by testing operational `N1-N5` ACO closure inside a **continuous analog holographic Stuart-Landau / Allee neural field** with:

* **Zero bit-planes**, **zero binary quantization**, **zero triple-modular bit copies (`TMR`)**, **zero majority voting**, and **zero protected weights**.
* **State space:** `z in [-4.0, +4.0]^{1024}` (`2` continuous analog banks of `D_BANK = 512` floats each).
* **Holographic orthonormal subspace encoding (`Q0, Q1 in R^{512 x 87}`):** All `174` continuous parameters (`123` `W1RNN` + `45` `EvalNet` + `6` vulnerable `R_analog` homeostatic parameters `(a_b, b_b, c_b)`) are encoded as continuous linear projections `w = Q^T z` and undergo coupled Langevin SDE decay and noise.
* **Self-coupled Allee / saddle-node physics:** Because `R_analog` lives inside `z` itself, restoring force `m_b(z_b) = gain_b * (a_b(z_b) p_b - b_b(z_b) (||p_b||^2 / 500) p_b - c_b(z_b) n_b)` vanishes identically at `z = 0` (exact deletion control) and exhibits a genuine continuous supercritical collapse bifurcation when unmaintained, misrouted, or `R`-intercepted.

## 2. Seeds, Calibration, Arms, and Binding Criteria

* **Engineering calibration (disjoint):** `13300..13307` (`8` seeds), selecting `e_thresh` from `E_THRESH_GRID = (0.50, 0.58)`.
* **Confirmatory evaluation (untouched):** `13400..13431` (`32` seeds), `60`-epoch continuous Langevin assay (`12` substeps/epoch, `dt = 0.04`, `10`-epoch `2.5x` storm starting at random `t_s in [18, 32]`, `R_BANK = 22`).
* **Independent audit & exact replay:** `4` audit seeds (`13400, 13407, 13415, 13431`) × `7` arms = **`28 / 28`** JSONL trace audits + exact fresh-instance replays (`< 1e-12`).
* **Seven lockstep arms:** `analog_aco`, `no_write`, `r_intercept` (projects out self-maintenance strictly on the 6-float `R_analog` subspace), `fixed_50_50`, `eval_lesion` (projects out the 45-float `EvalNet` subspace cleanly), `foc_rival`, `i5_wrong_content`.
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
