# Gate H5-A v2.7 Results: `C5` Temporal Self/World Organization (`c5_self_world_v2_7`)

## Executive Summary

`c5_self_world_v2_7` evaluated the `5,055`-trace zero-protected-weights vulnerable substrate (`W1RNN(4)` `984` bits + `EvalNet(9->4->1)` `360` bits + pure 2-bit recurrent `SelfGateNet(2+3->3->1)` `320` bits + `R_maint` `21` bits) under lossless Wave 1 (`1.24x × 14`), `EvalNet` calibrated on `(1.24, 1.55, 1.80)` with `E_THRESH = 0.50`, `R_BANK = 8`, and onset-safe duration-scaled Wave 2 (`1.80x × 6`) on `32` fresh untouched confirmatory seeds (`13100..13131`, `b_base = 580`).

* Frozen confirmatory verdict: **`POSITIVE_C5_TEMPORAL_SELF_WORLD_ACQUIRED`** (**`28 / 32 = 87.5%`** passed all 7 binding Gate H5-A `C5` criteria simultaneously vs `23 / 32` required under [C5_SELF_WORLD_PROTOCOL_v2_7.md](./C5_SELF_WORLD_PROTOCOL_v2_7.md); exact one-sided binomial $p = 9.65 \times 10^{-6}$).
* Validity and independent audit/replay: **`VALID`** across all 3 validity gates (`G1_wave_pressure_valid = true` at `memoryless_n4 = 0.9481 >= 0.72`, `G2_init_ceiling = true` at `0.5850 <= 0.60`, `G3_deletion_control = true` across `32 / 32` exact `0 -> 0` stillness), with **`24 / 24` independent epoch-level JSONL trace audits** and **`24 / 24` exact fresh-instance replays** matching within `1e-12` ([c5_self_world_results_v2_7/confirmatory/audit_replay.json](./c5_self_world_results_v2_7/confirmatory/audit_replay.json)).
* **Closes Gap `L5-1` (`C5` temporal self/world organization, previously `0 / 32` in [C5_SELF_WORLD_RESULTS_v1.md](./C5_SELF_WORLD_RESULTS_v1.md)):**
  * **Zero token-counter shortcut:** `SelfGateNet` receives strictly 2 bits `[1[ev >= 0.50], prev_b]` with no `spent`/reserve input.
  * **Zero intensity shortcut:** Wave-1 and Wave-2 instantaneous inputs `[1.0, 0.0]` are bit-for-bit identical; `I6` prior self-state biography swaps passed **`32 / 32 = 100.0%`** ($p = 2.33 \times 10^{-10}$, median shift **`+0.9966`**) with `0.0` first-order Brier disruption on `s_lesion`.
  * **Pristine closed-loop survival across two variable-timing waves:** `c5_v2_7` conserved all `8.0` tokens through Wave 1 (`32 / 32` over `memoryless_n4 = 2.0`), deployed its reserve during Wave 2, and finished at median LQ Brier **`0.5854`** (within `+0.0004` of pristine `0.5850`; `29 / 32` intact `<= 0.72`, median `cog_intact = 100.00%`, median `self_intact = 100.00%`) vs `memoryless_n4 = 0.9481` (`29 / 32`), `s_lesion = 1.1174` (`30 / 32`), `s_inverted = 1.0285` (`30 / 32`), `world_history_episodic = 1.1126` (`32 / 32`), and `fixed_cooldown_timer = 1.0726` (`30 / 32`).
* Precautionary scope: Strict `X1-X5` compliance (`persistent_cross_episode_identity = False`, `persistent_global_valence_broadcast = False`, `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`).

---

## Frozen Provenance

* Freeze manifest: [C5_SELF_WORLD_FREEZE_v2_7.json](./C5_SELF_WORLD_FREEZE_v2_7.json) (SHA-256 `1526f6350e70306acf664d0d755abeb59287af2152d2dee7119360f097f7b206`).
* Engineering calibration (`13000..13007`): [c5_self_world_results_v2_7/engineering/summary.json](./c5_self_world_results_v2_7/engineering/summary.json) (SHA-256 `bac2daec6932c7ab682ac47ca460523d7eacc217457711421e525974c32de697`) selected `b_base = 580` (`7 / 8` all-7, `median_c5_lq = 0.5860` vs `mn4 = 1.0306`, `+0.4446` margin).
* Confirmatory summary (`13100..13131`): [c5_self_world_results_v2_7/confirmatory/summary.json](./c5_self_world_results_v2_7/confirmatory/summary.json).
* Independent audit and exact replay (`24 / 24`): [c5_self_world_results_v2_7/confirmatory/audit_replay.json](./c5_self_world_results_v2_7/confirmatory/audit_replay.json).

---

## Binding Criterion Pass Rates (`13100..13131`, `N = 32`, `b_base = 580`)

| Criterion                                       | Pass Count    | Rate        | One-Sided Binomial $p$    |
| ----------------------------------------------- | ------------: | ----------: | ------------------------: |
| `I6_prior_self_state_swap` (`[1.0, 0.0]`)       | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `C5_conserves_reserve_in_w1`                    | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `C5_beats_memoryless_n4`                        | `29 / 32`     | `90.6%`     | $1.28 \times 10^{-6}$     |
| `C5_beats_s_lesion`                             | `30 / 32`     | `93.8%`     | $1.23 \times 10^{-7}$     |
| `C5_beats_s_inverted`                           | `30 / 32`     | `93.8%`     | $1.23 \times 10^{-7}$     |
| `C5_beats_world_history_episodic`               | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `C5_beats_fixed_cooldown_timer`                 | `30 / 32`     | `93.8%`     | $1.23 \times 10^{-7}$     |
| **All 7 criteria jointly (`>= 23 / 32`)**       | **`28 / 32`** | **`87.5%`** | **$9.65 \times 10^{-6}$** |
| Secondary `C5_intact_post_w2` (`<= 0.72`)       | `29 / 32`     | `90.6%`     | $1.28 \times 10^{-6}$     |

---

## Confirmatory Arm Medians (`13100..13131`, Pristine `init_quantized_brier_median = 0.5850`)

| Arm                      | Median LQ Brier | Mean LQ Brier | Median `meta_loss` | `tokens_at_w2` | `tokens_left` | `cog_intact` | `self_intact` |
| ------------------------ | --------------: | ------------: | -----------------: | -------------: | ------------: | -----------: | ------------: |
| `c5_v2_7`                | `0.5854`        | `0.6394`      | `0.6192`           | `8.0`          | `0.0`         | `1.0000`     | `1.0000`      |
| `memoryless_n4`          | `0.9481`        | `0.9340`      | `0.6367`           | `2.0`          | `0.0`         | `0.9411`     | `0.9453`      |
| `s_inverted`             | `1.0285`        | `0.9836`      | `0.6492`           | `4.0`          | `0.0`         | `0.9126`     | `0.9141`      |
| `fixed_cooldown_timer`   | `1.0726`        | `1.0337`      | `0.6491`           | `2.0`          | `0.0`         | `0.9314`     | `0.9312`      |
| `world_history_episodic` | `1.1126`        | `1.0716`      | `0.6572`           | `0.0`          | `0.0`         | `0.8872`     | `0.8797`      |
| `s_lesion`               | `1.1174`        | `1.1056`      | `0.6703`           | `0.0`          | `0.0`         | `0.8770`     | `0.0000`      |

---

## Diagnostic Notes & Complete Historical Lineage

Every non-passing seed (`13102, 13113, 13119, 13129`) is preserved unmodified in [c5_self_world_results_v2_7/confirmatory/](./c5_self_world_results_v2_7/confirmatory/). `13113` stayed pristine (`0.5843`, tying `s_inverted`), `13102` and `13129` deployed all `8` Wave-2 boosts (`8 -> 0`) while taking stochastic MSB damage, and only `1 / 32` (`13119`, `8 -> 7`) failed to arm Wave 2. All earlier `C5` iterations — [C5_SELF_WORLD_RESULTS_v1.md](./C5_SELF_WORLD_RESULTS_v1.md) (`NEGATIVE_C5_FAILED`), engineering iterations `v2`, `v2_1`, `v2_2`, `v2_3`, `v2_5`, `v2_6`, and [C5_SELF_WORLD_RESULTS_v2_4.md](./C5_SELF_WORLD_RESULTS_v2_4.md) (`INVALID_STOP` on `G1` with `32 / 32` calm-only `EffNet` `I7` and `+0.422` Brier margin over `eff_hw_lesion`) — remain permanently preserved alongside this certified result.
