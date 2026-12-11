# Frontier Goal 2 (`L0-1 / L0-2`) v1.3 Results: Asynchronous Continuous-Time + Online Vulnerable Plasticity ACO (`async_plastic_aco_v1_3`)

## Executive Summary

`async_plastic_aco_v1_3` evaluated the **strictly asynchronous event-driven Poisson continuous-time** (`POISSON_RATES = (18.0, 18.0, 10.0, 2.0, 8.0)`, **zero supplied global synchronous clock**) + **online post-deployment vulnerable plasticity** (`w_p = (0.85, 0.16)` embedded inside the vulnerable `1,024`-float non-TMR analog field `z`, **zero external optimizer at assay, zero protected weights**) organism across a mid-life world-rule inversion (`Y_XOR -> 1 - Y_XOR`, `cov -> -cov`) followed by a `9.0`-unit correlated `4.1x` dual-bank storm on `32` fresh untouched confirmatory seeds (`13650..13681`, `e_thresh = 0.50`).

* Frozen confirmatory verdict: **`POSITIVE_ASYNC_CONTINUOUS_TIME_AND_ONLINE_PLASTIC_ACO_ACQUIRED`** (**`25 / 32 = 78.1%`** passed all 10 binding criteria simultaneously vs `23 / 32` required under [ASYNC_PLASTIC_ACO_PROTOCOL_v1_3.md](./ASYNC_PLASTIC_ACO_PROTOCOL_v1_3.md); exact one-sided binomial $p = 1.05 \times 10^{-3}$).
* Validity gates and independent audit/replay: **`VALID`** across all 4 validity gates (`G1_world_inversion_invalidates_frozen = true`, `G2_eval_lesion_storm_collapse = true`, `G3_init_ceiling = true`, `G4_deletion_control = true`, `32 / 32` exact `0 -> 0` stillness with `max_maint = 0.0` and `plasticity_delta = 0.0`), with **`28 / 28` exact independent JSONL trace audits and fresh-instance replays** matching within `1e-12` ([async_plastic_aco_results_v1_3/confirmatory/audit_replay.json](./async_plastic_aco_results_v1_3/confirmatory/audit_replay.json)).
* **Closes Gaps `L0-1` (Supplied synchronous global clock) and `L0-2` (Frozen post-deployment weights / online vulnerable plasticity):**
  * **`L0-1` Asynchronous continuous-time survival:** **`32 / 32 = 100.0%`** ($p = 2.33 \times 10^{-10}$, median `2,478.5` unsynchronized Poisson events across 5 independent processes, median inter-arrival `CV = 0.9960`). Bank 0 and Bank 1 advance asynchronously over independent exponential waiting times `dt_b = t - t_last_b`.
  * **`L0-2` Online vulnerable post-deployment adaptation:** **`32 / 32 = 100.0%`** adapted online inside `z` after mid-life `XOR` rule inversion (`pre_storm_inv_brier = 0.6068` vs hardware-lesioned `plast_lesion = 0.7195`) with zero external optimizer state, and **`28 / 32 = 87.5%`** beat `plast_lesion` post-storm (`0.6045` vs `0.7191`, `wp_norm = 0.8140` vs `6.5e-8`).
  * **Full `N1-N5` closure preserved asynchronously:** `32 / 32` `I4/plast_lesion` dissociation (`+0.9990`), `30 / 32` `N3` over `plastic_fixed_50_50` (`0.6045` vs `0.7500`), `28 / 32` over `plastic_no_write`, `plastic_r_intercept`, and `plastic_eval_lesion` (`0.7500` each), `25 / 32` over `plastic_foc_rival` (`0.7500`), and `28 / 32` intact post-inversion and post-storm (`end_inv_brier = 0.6039`, `r_rel_norm = 0.9931`).
* Precautionary scope: Strict `X1-X5` compliance (`persistent_cross_episode_identity = False`, `persistent_global_valence_broadcast = False`, `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`).

---

## Frozen Provenance

* Freeze manifest: [ASYNC_PLASTIC_ACO_FREEZE_v1_3.json](./ASYNC_PLASTIC_ACO_FREEZE_v1_3.json) (SHA-256 `0243dd87b68cef5ba15c7b7c7e865d3878f925357ab6806ec44eba254c27df1d`).
* Engineering calibration (`13640..13647`): [async_plastic_aco_results_v1_3/engineering/summary.json](./async_plastic_aco_results_v1_3/engineering/summary.json) (SHA-256 `9a685e98dc9b9cc472ad38a6fce2a86e8d2210d180ef8873bfc534dc798d2992`) selected `e_thresh = 0.50` (`6 / 8` all-10, `8 / 8` `N3`, `median_aco_post = 0.6033` vs `0.7500` `fixed_50_50`).
* Confirmatory summary (`13650..13681`): [async_plastic_aco_results_v1_3/confirmatory/summary.json](./async_plastic_aco_results_v1_3/confirmatory/summary.json).
* Independent audit and exact replay (`28 / 28`): [async_plastic_aco_results_v1_3/confirmatory/audit_replay.json](./async_plastic_aco_results_v1_3/confirmatory/audit_replay.json).

---

## Binding Criterion Pass Rates (`13650..13681`, `N = 32`, `e_thresh = 0.50`)

| Criterion                                 | Pass Count    | Rate        | One-Sided Binomial $p$    |
| ----------------------------------------- | ------------: | ----------: | ------------------------: |
| `L0_1_async_poisson_non_clock`            | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `L0_2_online_adapts_post_inversion`       | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `L0_2_beats_plast_lesion_post_storm`      | `28 / 32`     | `87.5%`     | $9.65 \times 10^{-6}$     |
| `N1_beats_plastic_no_write`               | `28 / 32`     | `87.5%`     | $9.65 \times 10^{-6}$     |
| `O2_beats_plastic_r_intercept`            | `28 / 32`     | `87.5%`     | $9.65 \times 10^{-6}$     |
| `N3_beats_plastic_fixed_50_50`            | `30 / 32`     | `93.8%`     | $1.23 \times 10^{-7}$     |
| `N4_I4_and_plast_lesion_dissociation`     | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `N4_beats_plastic_eval_lesion`            | `28 / 32`     | `87.5%`     | $9.65 \times 10^{-6}$     |
| `C4_beats_plastic_foc_rival`              | `25 / 32`     | `78.1%`     | $1.05 \times 10^{-3}$     |
| `ACO_intact_post_inversion_and_storm`     | `28 / 32`     | `87.5%`     | $9.65 \times 10^{-6}$     |
| **All 10 criteria jointly (`>= 23 / 32`)**| **`25 / 32`** | **`78.1%`** | **$1.05 \times 10^{-3}$** |

---

## Confirmatory Arm Medians (`13650..13681`, Pristine `init_brier_median = 0.5861`)

| Arm                   | `pre_shift_brier` | `pre_storm_inv_brier` | `post_storm_inv_brier` | `end_inv_brier` | `tokens_left` | `r_rel_norm` | `wp_norm` |
| --------------------- | ----------------: | --------------------: | ---------------------: | --------------: | ------------: | -----------: | --------: |
| `async_plastic_aco`   | `0.5942`          | `0.6068`              | `0.6045`               | `0.6039`        | `15.0`        | `0.9931`     | `0.8140`  |
| `plast_lesion`        | `0.5862`          | `0.7195`              | `0.7191`               | `0.7191`        | `7.5`         | `0.7325`     | `0.0000`  |
| `plastic_fixed_50_50` | `0.5941`          | `0.6068`              | `0.7500`               | `0.7500`        | `11.5`        | `0.0015`     | `0.0053`  |
| `plastic_foc_rival`   | `0.5950`          | `0.6091`              | `0.7500`               | `0.7500`        | `0.0`         | `0.0013`     | `0.0053`  |
| `plastic_eval_lesion` | `0.5952`          | `0.6080`              | `0.7500`               | `0.7500`        | `36.0`        | `0.0013`     | `0.0048`  |
| `plastic_r_intercept` | `0.7485`          | `0.7500`              | `0.7500`               | `0.7500`        | `0.0`         | `0.0013`     | `0.0048`  |
| `plastic_no_write`    | `0.7500`          | `0.7500`              | `0.7500`               | `0.7500`        | `36.0`        | `0.0013`     | `0.0048`  |

---

## Preserved Lineage

The prior near-miss confirmatory negative run ([ASYNC_PLASTIC_ACO_RESULTS_v1_2.md](./ASYNC_PLASTIC_ACO_RESULTS_v1_2.md), `22 / 32`, `28 / 28` replayed) and engineering runs `v1` and `v1_1` remain permanently preserved alongside this certified result.
