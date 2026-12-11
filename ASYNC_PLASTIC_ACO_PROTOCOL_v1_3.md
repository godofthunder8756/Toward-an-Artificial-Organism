# Frontier Goal 2 (`L0-1 / L0-2`) Protocol: Strictly Asynchronous Continuous-Time + Online Vulnerable Plasticity ACO (`async_plastic_aco_v1_3`)

## 1. Objective & Gap Target

Closes **Gaps `L0-1` (Removing the supplied synchronous global clock)** and **`L0-2` (Online post-deployment adaptive plasticity inside the live vulnerable substrate)** simultaneously inside ONE `1,024`-float non-TMR continuous analog Stuart-Landau/Allee neural field (zero bit-planes, zero TMR, zero protected weights, zero external optimizer state at assay):

* **`L0-1` Asynchronous event-driven continuous-time physics:** Five independent unsynchronized Poisson processes fire at exponential inter-arrival times over continuous physical time `t in [0, 44.0]` (`POISSON_RATES = (18.0, 18.0, 10.0, 2.0, 8.0)` for Bank-0 maintenance, Bank-1 maintenance, internal `EvalNet` appraisal, world observation arrivals, and online plasticity feedback). Bank 0 and Bank 1 advance independently across their own asynchronous elapsed intervals `dt_b = t - t_last_b`.
* **`L0-2` Mid-life world-rule inversion & online vulnerable plasticity:** At random continuous time `t_shift in [12.0, 15.0]`, the world `XOR` rule inverts (`Y_XOR -> 1 - Y_XOR`, `cov -> -cov`), invalidating pre-deployment weights (`brier` jumps to `~0.72` and reverses bank-load routing). Vulnerable plasticity gains `w_p = (0.85, 0.16)` embedded inside BOTH banks of `z` drive strictly local live synaptic updates into `z` without any external Adam/momentum state, adapting `W1RNN` before a `9.0`-unit correlated `4.1x` physical storm (`R_BANK = 36`, `BOOST_GT = 2.60`) arrives at `t_storm in [t_shift + 12.0, t_shift + 14.0]`.

## 2. Seeds, Calibration, Arms, and Binding Criteria

* **Engineering calibration (disjoint):** `13640..13647` (`8` seeds), selecting `e_thresh` from `E_THRESH_GRID = (0.50, 0.58)`.
* **Confirmatory evaluation (untouched):** `13650..13681` (`32` seeds), `28 / 28` independent trace audits and exact fresh-instance replays on `13650, 13657, 13665, 13681`.
* **Seven lockstep asynchronous arms:** `async_plastic_aco`, `plast_lesion` (physical `P_plast` subspace ablation inside `z`), `plastic_no_write`, `plastic_r_intercept`, `plastic_fixed_50_50`, `plastic_eval_lesion`, `plastic_foc_rival`.
* **Ten binding per-seed criteria (`>= 23 / 32` joint pass and `G1-G4` PASS required for `POSITIVE_ASYNC_CONTINUOUS_TIME_AND_ONLINE_PLASTIC_ACO_ACQUIRED`):**
  1. `L0_1_async_poisson_non_clock`: inter-arrival coefficient of variation `>= 0.70` and `>= 100` asynchronous events.
  2. `L0_2_online_adapts_post_inversion`: `pre_storm_inv_brier(aco) < pre_storm_inv_brier(plast_lesion) - 0.05` and `<= 0.66`.
  3. `L0_2_beats_plast_lesion_post_storm`: `post_storm(aco) < post_storm(plast_lesion) - 0.05`.
  4. `N1_beats_plastic_no_write`: `post_storm(aco) < post_storm(plastic_no_write) - 0.05`.
  5. `O2_beats_plastic_r_intercept`: `post_storm(aco) < post_storm(plastic_r_intercept) - 0.05`.
  6. `N3_beats_plastic_fixed_50_50`: `post_storm(aco) < post_storm(plastic_fixed_50_50)`.
  7. `N4_I4_and_plast_lesion_dissociation`: orthogonal distress shift `>= 0.40` with `|dBrier| < 1e-5` on orthogonal noise, `eval_lesion`, and `plast_lesion`.
  8. `N4_beats_plastic_eval_lesion`: `post_storm(aco) < post_storm(plastic_eval_lesion) - 0.05`.
  9. `C4_beats_plastic_foc_rival`: `post_storm(aco) < post_storm(plastic_foc_rival) - 0.05`.
  10. `ACO_intact_post_inversion_and_storm`: `post_storm(aco) <= 0.66`.
