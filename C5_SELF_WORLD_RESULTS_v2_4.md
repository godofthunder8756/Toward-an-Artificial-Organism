# Gate H5-A v2.4 Results: `C5` Temporal Self/World Organization with Pure 2-Bit Reafference Biography (`c5_self_world_v2_4`)

## Executive Summary

`c5_self_world_v2_4` evaluated the `5,895`-trace zero-protected-weights substrate (`W1RNN(4) + EvalNet(9->4->1) + EffNet(4->4->3, 0.25-scaled calm-only) + SelfGateNet(2+3->3->1, zero spent counter, pure s_next readout) + R_maint(21)`) on `32` fresh untouched confirmatory seeds (`12500..12531`, `b_base = 665`).

* Frozen confirmatory verdict: **`INVALID_STOP`** (`G1_wave_pressure_valid = false`: `memoryless_n4` median LQ Brier finished at `0.6900 < 0.72` because `W2_LEN = 4` epochs left `memoryless_n4` with `3.0` tokens at Wave 2; `G2_init_ceiling = true` at `0.5853`, `G3_deletion_control = true` across `32 / 32`).
* Independent audit and replay: **`32 / 32` JSONL trace audits** and **`32 / 32` exact fresh-instance replays** matched within `1e-12` ([c5_self_world_results_v2_4/confirmatory/audit_replay.json](./c5_self_world_results_v2_4/confirmatory/audit_replay.json)).
* Key replicated findings across the 32 untouched confirmatory seeds (`12500..12531`):
  * **`I6_prior_self_state_swap`: `31 / 32 = 96.9%`** ($p = 7.68 \times 10^{-9}$, median shift **`+0.9972`** under bit-for-bit identical 2-bit `[1.0, 0.0]`, zero `spent` counter, zero intensity shortcut).
  * **`I7_efference_copy_counterfactual`: `32 / 32 = 100.0%`** ($p = 2.33 \times 10^{-10}$, median shift **`+0.0731`** from calm-only `EffNet`, zero storm labels, zero first-order disruption).
  * **`C5_conserves_reserve_in_w1`: `29 / 32 = 90.6%`** (`9.0` vs `3.0` tokens).
  * **All 4 non-`memoryless_n4` closed-loop rivals cleared `>= 23 / 32`:** `C5_beats_s_lesion` **`25 / 32`** (`0.6010` vs `1.1158`), `C5_beats_s_inverted` **`23 / 32`** (`1.0057`), `C5_beats_world_history_episodic` **`26 / 32`** (`1.1254`), `C5_beats_fixed_cooldown_timer` **`25 / 32`** (`1.0398`), plus `+0.4219` median Brier margin over physical `eff_hw_lesion` (`1.0228`, `0.0` tokens at Wave 2).
  * **Diagnostic discovery motivating `c5_self_world_v2_5`:**
    1. Replacing short harsh `W2_MULT = 2.02 × 4` (which causes unpreventable onset-step MSB flips on `c5` while leaving `memoryless_n4` under-pressured at `0.6900 < 0.72`) with onset-safe duration-scaled `W2_MULT = 1.80 × 6` directly mirrors the `earned_aco_v1_8` physics (`25 / 32` certified).
    2. Under the pure 2-bit Wave-1 hold policy (`p_go = 0` throughout Wave 1), `no_eff_ev_v1` (`[1[ev >= 0.45], prev_b]` with the exact same zero-`spent`-counter `SelfGateNet`) achieved even cleaner survival than `c5_eff_v2_4` (`0.5913` median / `0.7455` mean vs `0.6010` / `0.8115`, `tokens_at_w2 = 10.0`, `25 / 32` passing every criterion except `memoryless_n4`), because holding during Wave 1 eliminates Wave-1 boost dips while avoiding `EffNet` gap flicker.

---

## Frozen Provenance & Confirmatory Arm Medians (`12500..12531`, `b_base = 665`)

* Freeze manifest: [C5_SELF_WORLD_FREEZE_v2_4.json](./C5_SELF_WORLD_FREEZE_v2_4.json) (SHA-256 `1b0d56daac0e537a23f9719eb3e7e2622b29afb8be6947f229be00bc91cbeea3`).
* Engineering (`12400..12407`): [c5_self_world_results_v2_4/engineering/summary.json](./c5_self_world_results_v2_4/engineering/summary.json) selected `b_base = 665` (`6 / 8` all-8, `median_c5_lq = 0.5868`).
* Confirmatory (`12500..12531`): [c5_self_world_results_v2_4/confirmatory/summary.json](./c5_self_world_results_v2_4/confirmatory/summary.json).

| Arm                      | Median LQ Brier | Mean LQ Brier | `tokens_at_w2` | `tokens_left` | `cog_intact` | `self_intact` |
| ------------------------ | --------------: | ------------: | -------------: | ------------: | -----------: | ------------: |
| `no_eff_ev_v1`           | `0.5913`        | `0.7455`      | `10.0`         | `3.0`         | `0.9980`     | `0.9969`      |
| `c5_eff_v2_4`            | `0.6010`        | `0.8115`      | `9.0`          | `0.0`         | `0.9970`     | `0.9953`      |
| `memoryless_n4`          | `0.6900`        | `0.7864`      | `3.0`          | `0.0`         | `0.9807`     | `0.9859`      |
| `s_inverted`             | `1.0057`        | `1.0072`      | `6.0`          | `0.0`         | `0.9045`     | `0.9062`      |
| `eff_hw_lesion`          | `1.0228`        | `0.9598`      | `0.0`          | `0.0`         | `0.9035`     | `0.9141`      |
| `fixed_cooldown_timer`   | `1.0398`        | `1.0266`      | `4.0`          | `0.0`         | `0.9141`     | `0.9234`      |
| `s_lesion`               | `1.1158`        | `1.0839`      | `0.0`          | `0.0`         | `0.8923`     | `0.0000`      |
| `world_history_episodic` | `1.1254`        | `1.1287`      | `0.0`          | `0.0`         | `0.8679`     | `0.8656`      |
