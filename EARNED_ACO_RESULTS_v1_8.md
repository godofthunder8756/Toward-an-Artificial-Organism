# Gap-Closure Step 2 v1.8 Results: Earned-Metabolism Vulnerable `N1-N5` Organism (`earned_aco_v1_8`)

## Executive Summary

`earned_aco_v1_8` evaluated the remediated full-coverage `1.76x` 7-epoch earned-metabolism vulnerable substrate (`E_INIT = 0.0`, `E_MAX = 6.4`, `B_BOOST = 390`, `E_THRESH = 0.48`, `b_base = 520`, `4,095` vulnerable physical traces, zero protected weights, foraging suspended during active surges) on `32` fresh untouched confirmatory seeds (`11700..11731`).

* Frozen confirmatory verdict: **`POSITIVE_EARNED_SAME_LIFE_REPEATED_CLOSURE_ACQUIRED`** (**`25 / 32 = 78.1%`** passed all 9 binding criteria simultaneously vs `23 / 32` required under [EARNED_ACO_PROTOCOL_v1_8.md](./EARNED_ACO_PROTOCOL_v1_8.md); exact one-sided binomial $p = 0.001051$).
* Validity and audit/replay: **`VALID`** across all 4 validity gates (`G1_cycle1_cut_pressure = true`, `G2_cycle2_cut_pressure = true`, `G3_init_ceiling = true`, `G4_deletion_control = true`, `32 / 32` exact `0 -> 0` stillness with `0.0` earned income), with **`28 / 28` independent trace audits** and **`28 / 28` exact fresh-instance replays** matching within `1e-12` ([earned_aco_results_v1_8/confirmatory/audit_replay.json](./earned_aco_results_v1_8/confirmatory/audit_replay.json)).
* Gaps closed:
  * **Gap `L1-1` (Earned metabolic autonomy, zero endowed boost energy):** Starting from `E_INIT = 0.0` boost energy, the vulnerable `4,095`-trace organism must earn every surge-protection boost from its own accuracy-contingent cognitive output (`32 / 32` `E1`, `32 / 32` over `yoked_degraded_income`).
  * **Gap `L5-2` (Same-life repeated earn -> survive -> re-earn -> survive closure):** In one uninterrupted continuing life without resets, the organism earns Cycle 1 (`w0_earned = 6.40`), survives Surge 1 (`s1_spent = 5.00`), re-earns Cycle 2 (`w1_re_earned = 6.00`, `e_at_s2 = 6.40`), survives Surge 2 (`s2_spent = 5.00`) with pristine post-Cycle-2 cognition (`median lq = 0.5876` vs `init = 0.5852`, `cog_intact = 99.93%`, `eval_intact = 99.91%`), and immediately re-earns a third cycle (`w2_re_earned = 5.73`).
  * **Lineage A + Lineage B unification:** Unifies Lineage A's earned-metabolism economy (`P7bk`) with Lineage B's zero-protected-weights vulnerable `N1-N5` substrate (`H4 v1.1`) while preserving endogenous `N3` routing advantage (`27 / 32`, $p = 5.65 \times 10^{-5}$, `0.5876` vs `0.7541` `fixed_routing_earned`).
* Precautionary scope: Strict `X1-X5` compliance (`persistent_cross_episode_identity = False`, `persistent_global_valence_broadcast = False`, `open_ended_goal_preservation = False`). Does not cross the non-empirical `C7` / Layer 6 phenomenal consciousness boundary.

---

## Frozen Provenance

* Freeze manifest: [EARNED_ACO_FREEZE_v1_8.json](./EARNED_ACO_FREEZE_v1_8.json) (SHA-256 `ffc92832abcf325c30fa8038b238d5ca802efb38adc4bf3f19c0025de080ba86`).
* Engineering calibration (`11600..11607`): [earned_aco_results_v1_8/engineering/summary.json](./earned_aco_results_v1_8/engineering/summary.json) (SHA-256 `7dd13e1f6570ec1e5b4e44a94fc370e47d0c7d58ac6a6f0f16bce1fa1df5ea04`) selected `b_base = 520` (`6 / 8` all-9, `7 / 8` `N3`, `median_ea_lq = 0.5918`).
* Confirmatory summary (`11700..11731`): [earned_aco_results_v1_8/confirmatory/summary.json](./earned_aco_results_v1_8/confirmatory/summary.json).
* Independent audit and exact replay (`28 / 28`): [earned_aco_results_v1_8/confirmatory/audit_replay.json](./earned_aco_results_v1_8/confirmatory/audit_replay.json).

---

## Binding Criterion Pass Rates (`11700..11731`, `N = 32`, `b_base = 520`)

| Criterion                                       | Pass Count | Rate     | One-Sided Binomial $p$ |
| ----------------------------------------------- | ---------: | -------: | ---------------------: |
| `E1_earned_cycle1_from_zero`                    | `32 / 32`  | `100.0%` | $2.33 \times 10^{-10}$ |
| `E2_re_earned_cycle2_same_life`                 | `30 / 32`  | `93.8%`  | $1.23 \times 10^{-7}$  |
| `E3_cycle1_cut_destroys_re_earning`             | `31 / 32`  | `96.9%`  | $7.68 \times 10^{-9}$  |
| `E4_beats_cycle1_earnings_cut`                  | `32 / 32`  | `100.0%` | $2.33 \times 10^{-10}$ |
| `E5_beats_cycle2_earnings_cut`                  | `31 / 32`  | `96.9%`  | $7.68 \times 10^{-9}$  |
| `E6_beats_eval_lesion`                          | `32 / 32`  | `100.0%` | $2.33 \times 10^{-10}$ |
| `E7_beats_yoked_degraded_income`                | `32 / 32`  | `100.0%` | $2.33 \times 10^{-10}$ |
| `E8_beats_blind_spend_earned`                   | `31 / 32`  | `96.9%`  | $7.68 \times 10^{-9}$  |
| `E9_intact_post_cycle2` (`<= 0.72`)             | `26 / 32`  | `81.3%`  | $2.68 \times 10^{-4}$  |
| **All 9 criteria jointly (`>= 23 / 32`)**       | **`25 / 32`** | **`78.1%`** | **$1.05 \times 10^{-3}$** |
| Secondary `N3` (`< fixed_routing_earned`)       | `27 / 32`  | `84.4%`  | $5.65 \times 10^{-5}$  |

---

## Confirmatory Arm Medians (`11700..11731`, Pristine `init_quantized_brier_median = 0.5852`)

| Arm                     | Median LQ Brier | `w0_earned` | `s1_spent` | `w1_re_earned` | `e_at_s2` | `s2_spent` | `w2_re_earned` | `cog_intact` | `eval_intact` |
| ----------------------- | --------------: | ----------: | ---------: | -------------: | --------: | ---------: | -------------: | -----------: | ------------: |
| `earned_aco`            | `0.5876`        | `6.40`      | `5.00`     | `6.00`         | `6.40`    | `5.00`     | `5.73`         | `0.9993`     | `0.9991`      |
| `fixed_routing_earned`  | `0.7541`        | `6.40`      | `5.17`     | `5.24`         | `4.18`    | `3.17`     | `4.03`         | `0.9819`     | `0.9819`      |
| `cycle2_earnings_cut`   | `0.9117`        | `6.40`      | `5.00`     | `0.00`         | `0.73`    | `0.33`     | `2.33`         | `0.9256`     | `0.9236`      |
| `blind_spend_earned`    | `1.0762`        | `8.13`      | `0.00`     | `2.20`         | `0.57`    | `0.00`     | `0.00`         | `0.8232`     | `0.8375`      |
| `eval_lesion`           | `1.0985`        | `6.40`      | `0.00`     | `0.00`         | `6.40`    | `0.00`     | `0.00`         | `0.7869`     | `0.4986`      |
| `yoked_degraded_income` | `1.0985`        | `0.00`      | `0.00`     | `0.00`         | `0.00`    | `0.00`     | `0.00`         | `0.7869`     | `0.7787`      |
| `cycle1_earnings_cut`   | `1.1066`        | `0.00`      | `0.00`     | `0.36`         | `0.20`    | `0.00`     | `0.00`         | `0.7903`     | `0.7819`      |

---

## Diagnostic Notes on the 7 Non-Passing Seeds

Every non-passing seed (`11707, 11709, 11716, 11720, 11723, 11726, 11728`) is preserved unmodified in [earned_aco_results_v1_8/confirmatory/](./earned_aco_results_v1_8/confirmatory/). Six of seven (`11709, 11716, 11720, 11723, 11726, 11728`) reflected stochastic MSB damage on `E9` (`0.7477..1.2936`), while `11707` stayed pristine (`lq = 0.5910`) and beat all five rivals but missed `E3` (`w1_re_earned = 4.00` vs `cycle1_earnings_cut = 3.84` on a rare mild Surge-1 realization). Both prior confirmatory negative runs ([EARNED_ACO_RESULTS_v1_1.md](./EARNED_ACO_RESULTS_v1_1.md), [EARNED_ACO_RESULTS_v1_7.md](./EARNED_ACO_RESULTS_v1_7.md)) remain preserved in the permanent record alongside this certified positive result.
