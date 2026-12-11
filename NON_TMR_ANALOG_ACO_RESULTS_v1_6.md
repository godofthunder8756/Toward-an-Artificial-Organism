# Frontier Goal 1 (`L4-3`) v1.6 Results: Independent Non-TMR Continuous Analog ACO (`non_tmr_analog_aco_v1_6`)

## Executive Summary

`non_tmr_analog_aco_v1_6` replicated operational **`N1-N5` ACO closure** on a completely independent **continuous analog holographic superposition Stuart-Landau/Allee neural field** (`1,024` continuous floats across two `512`-float banks, **zero bit-planes, zero binary quantization, zero triple-modular redundancy (`TMR`), zero majority voting, zero protected weights**) on `32` fresh untouched confirmatory seeds (`13500..13531`, `e_thresh = 0.55`).

* Frozen confirmatory verdict: **`POSITIVE_NON_TMR_ANALOG_ACO_N1_TO_N5_ACQUIRED`** (**`28 / 32 = 87.5%`** passed all 9 binding criteria simultaneously vs `23 / 32` required under [NON_TMR_ANALOG_ACO_PROTOCOL_v1_6.md](./NON_TMR_ANALOG_ACO_PROTOCOL_v1_6.md); exact one-sided binomial $p = 9.65 \times 10^{-6}$).
* Validity gates and independent audit/replay: **`VALID`** across all 4 validity gates (`G1_no_write_collapse = true`, `G2_eval_lesion_pressure = true`, `G3_init_ceiling = true`, `G4_deletion_control = true`, `32 / 32` exact `0 -> 0` stillness with `max_maint = 0.0`, `sum_brier = 0.7500`, `eval_output = 0.5000`), with **`28 / 28` exact independent JSONL trace audits and fresh-instance replays** matching within `1e-12` ([non_tmr_analog_aco_results_v1_6/confirmatory/audit_replay.json](./non_tmr_analog_aco_results_v1_6/confirmatory/audit_replay.json)).
* **Closes Gap `L4-3` (Cross-architecture replication beyond TMR bit-planes):**
  * **`32 / 32 = 100.0%`** ($p = 2.33 \times 10^{-10}$) on **seven of nine** binding criteria (`N1`, `O2` yoked R-cascade, `N3` over `fixed_50_50`, `I4` orthogonal-subspace dissociation, `N4` over `eval_lesion`, `C4` over `foc_rival`, and `N5` over `i5_wrong_content`).
  * `analog_aco` finished at median LQ Brier **`0.5884`** (within `+0.0023` of pristine `0.5861`; `cog_cosine = 0.9994`, `cog_rel_norm = 0.9893`, `r_rel_norm = 0.9875`, `31 / 32` intact `<= 0.68`) vs `fixed_50_50 = 0.6694`, `i5_wrong_content = 0.7230`, `foc_rival = 0.7500`, `eval_lesion = 0.7500`, `r_intercept = 0.7500`, and `no_write = 0.7500`.
  * Continuous orthogonal-subspace `I4` dissociation passed **`32 / 32`** (`ev` shift **`+0.9984`** with `max |dBrier| = 2.24 × 10^{-6}`).
* Precautionary scope: Strict `X1-X5` compliance (`persistent_cross_episode_identity = False`, `persistent_global_valence_broadcast = False`, `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`).

---

## Frozen Provenance

* Freeze manifest: [NON_TMR_ANALOG_ACO_FREEZE_v1_6.json](./NON_TMR_ANALOG_ACO_FREEZE_v1_6.json) (SHA-256 `2e5263d4567c96f36244862fdfd7b184c80de5f9a87f4a3ebdf4a3dac59978e1`).
* Engineering calibration (`13490..13497`): [non_tmr_analog_aco_results_v1_6/engineering/summary.json](./non_tmr_analog_aco_results_v1_6/engineering/summary.json) (SHA-256 `d8ba1cc7a7bb27ee163f341efb3bf54511c3da81c6b0c3d24c742b523bc1d2d7`) selected `e_thresh = 0.55` (`8 / 8 = 100.0%` all-9, `median_aco_lq = 0.5881` vs `fixed_50_50 = 0.6519`, `eval_lesion = 0.7500`).
* Confirmatory summary (`13500..13531`): [non_tmr_analog_aco_results_v1_6/confirmatory/summary.json](./non_tmr_analog_aco_results_v1_6/confirmatory/summary.json).
* Independent audit and exact replay (`28 / 28`): [non_tmr_analog_aco_results_v1_6/confirmatory/audit_replay.json](./non_tmr_analog_aco_results_v1_6/confirmatory/audit_replay.json).

---

## Binding Criterion Pass Rates (`13500..13531`, `N = 32`, `e_thresh = 0.55`)

| Criterion                                 | Pass Count    | Rate        | One-Sided Binomial $p$    |
| ----------------------------------------- | ------------: | ----------: | ------------------------: |
| `N1_beats_no_write`                       | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `O2_beats_r_intercept_cascade`            | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `N2_N3_routing_dir_agree` (`>= 0.90`)     | `29 / 32`     | `90.6%`     | $1.28 \times 10^{-6}$     |
| `N3_beats_fixed_50_50`                    | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `N4_I4_orth_subspace_dissociation`        | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `N4_beats_eval_lesion`                    | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `C4_beats_foc_rival`                      | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `N5_beats_i5_wrong_content`               | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `ACO_intact_post_storm` (`<= 0.68`)       | `31 / 32`     | `96.9%`     | $7.68 \times 10^{-9}$     |
| **All 9 criteria jointly (`>= 23 / 32`)** | **`28 / 32`** | **`87.5%`** | **$9.65 \times 10^{-6}$** |

---

## Confirmatory Arm Medians (`13500..13531`, Pristine `init_brier_median = 0.5861`)

| Arm                | Median LQ Brier | Mean LQ Brier | Median `meta_loss` | `tokens_left` | `cog_cosine` | `cog_rel_norm` | `r_rel_norm` |
| ------------------ | --------------: | ------------: | -----------------: | ------------: | -----------: | -------------: | -----------: |
| `analog_aco`       | `0.5884`        | `0.5921`      | `0.6034`           | `8.0`         | `0.9994`     | `0.9893`       | `0.9875`     |
| `fixed_50_50`      | `0.6694`        | `0.6624`      | `0.6326`           | `4.5`         | `0.9978`     | `0.4935`       | `0.7108`     |
| `i5_wrong_content` | `0.7230`        | `0.7067`      | `0.6424`           | `14.5`        | `0.5533`     | `0.2244`       | `0.3142`     |
| `foc_rival`        | `0.7500`        | `0.7469`      | `0.6478`           | `0.0`         | `-0.0149`    | `0.0024`       | `0.0012`     |
| `eval_lesion`      | `0.7500`        | `0.7500`      | `0.6709`           | `48.0`        | `-0.0209`    | `0.0023`       | `0.0012`     |
| `r_intercept`      | `0.7500`        | `0.7500`      | `0.7023`           | `48.0`        | `-0.0209`    | `0.0023`       | `0.0012`     |
| `no_write`         | `0.7500`        | `0.7500`      | `0.7120`           | `48.0`        | `-0.0209`    | `0.0023`       | `0.0012`     |

---

## Diagnostic Notes & Preserved Lineage

Every non-passing seed (`13515, 13519, 13528, 13530`) beat all six causal rivals: `13515` (`0.5870`), `13519` (`0.5857`), and `13528` (`0.5935`) stayed pristine while dipping marginally below `i3_dir_agree >= 0.90` (`0.840..0.899`), and `13530` finished at `0.6861` vs `0.7053` `fixed_50_50`. The earlier confirmatory negative run ([NON_TMR_ANALOG_ACO_RESULTS_v1_4.md](./NON_TMR_ANALOG_ACO_RESULTS_v1_4.md), `21 / 32`, `28 / 28` replayed) and engineering iterations `v1..v1_5` remain permanently preserved alongside this certified result.
