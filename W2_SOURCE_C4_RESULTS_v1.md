# Gap-Closure Step 3 v1 Results: Variable-Horizon World `W2` (`D-RPT` & `D-GWT`) + Matched-Confidence Source-Attributed `C4` (`w2_source_c4_v1`)

## Executive Summary

`w2_source_c4_v1` evaluated a unified `7,983`-trace zero-protected-weights vulnerable organism (`W2RNN(6) + SourceEvalNet(11 -> 6 -> 2) + R_maint(21)`) across three simultaneous Layer 2–4 pillars on `32` untouched confirmatory seeds (`9700..9731`).

- Frozen confirmatory verdict: **`NEGATIVE_W2_SOURCE_C4_FAILED`** (`18 / 32` untouched seeds passed all 9 criteria simultaneously vs `23 / 32` required under [W2_SOURCE_C4_PROTOCOL_v1.md](./W2_SOURCE_C4_PROTOCOL_v1.md)).
- Validity gates and audit/replay: **`VALID`** across all 3 validity gates (`G1_int_surge_pressure = true`, `G2_init_ceiling = true`, `G3_deletion_control = true`, `32 / 32` exact `0 -> 0` stillness with `1.0000` chance Brier and `0.5000` eval outputs), with **`16 / 16` independent trace audits** and **`16 / 16` exact fresh-instance replays without retraining** matching within `1e-12` ([w2_source_c4_results_v1/confirmatory/audit_replay.json](./w2_source_c4_results_v1/confirmatory/audit_replay.json)).
- Decisive positive findings across **8 of 9 criteria** (`32/32`, `30/32`, `28/32`, `25/32`):
  - **`W2_DRPT` vs strictly larger `FFHistNet8` (`263 > 244` params):** **`32 / 32`** ($p = 2.3 \times 10^{-10}$), median long-lag Brier **`0.0184`** vs **`0.7106`** (closing Gaps `L2-1` and `L2-2`).
  - **`W2_DGWT` vs isolated `SplitChannelW2RNN`:** **`30 / 32`** ($p = 1.2 \times 10^{-7}$), median `XOR` Brier **`0.0150`** vs **`0.2504`** exact chance (closing Gaps `L3-1` and `L3-2`).
  - **`C4` internal-damage attribution (`AUROC_int`):** **`28 / 32`** ($p = 9.7 \times 10^{-6}$), median **`0.9996`** vs `foc_rival = 0.6563`.
  - **`C4` paired both-source attribution (`INT > EXT` on internal AND `EXT > INT` on external):** **`25 / 32`** ($p = 0.0011$), median **`95.83%`** vs `0.00%` for scalar `foc_rival`.
  - **All 4 closed-loop `EXT -> INT` criteria:** **`32 / 32 = 100%`** (`source_c4` median **`0.0272`** [`tokens_at_int = 6.0 -> 2.0`, `cog_intact = 99.95%`, `eval_intact = 100.00%`] vs `foc_rival = 1.0039` [`0.0 -> 0.0`], `eval_lesion = 1.0245`, `fixed_timer = 0.7381`).
  - **Exact 1-seed miss diagnosis (motivating `w2_source_c4_v1_1`):** `C4_independent_AUROC_ext` finished at **`22 / 32`** (1 seed shy of `23 / 32`) despite **`median AUROC_ext = 0.9918`**, strictly because `EXT_NOISE_PROB = 0.26` placed `EXT` first-order entropy slightly above `INT` (`median foc_auroc_ext = 0.8333` vs `foc_auroc_int = 0.6563`), pushing `foc_auroc_ext >= 0.90` on 10 seeds where `AUROC_ext > foc_auroc_ext + 0.10` is mathematically impossible (`> 1.00`). Centering `EXT_NOISE_PROB = 0.18` equalizes `foc_auroc_int` and `foc_auroc_ext` around `~0.74` on fresh untouched seeds (`w2_source_c4_v1_1`).

This frozen negative conjunction result is preserved honestly without post-hoc rescue.

---

## Frozen Provenance & Confirmatory Tables (`9700..9731`, `b_base = 845`)

- Freeze manifest: [W2_SOURCE_C4_FREEZE_v1.json](./W2_SOURCE_C4_FREEZE_v1.json) (SHA-256 `9c4418e6614441bd21ac685b19f6eb8c805fcde1ca4280597547a8ce310030c6`).
- Engineering (`9600..9607`): [w2_source_c4_results_v1/engineering/summary.json](./w2_source_c4_results_v1/engineering/summary.json) selected `b_base = 845` (`6 / 8` all-9).
- Confirmatory (`9700..9731`): [w2_source_c4_results_v1/confirmatory/summary.json](./w2_source_c4_results_v1/confirmatory/summary.json).

### Closed-Loop `EXT -> INT` Arm Medians (`9700..9731`)

| Arm | Median LQ Clean Brier | Median `meta_loss` | Median `tokens_at_int` | Median `tokens_left` | Median `cog_intact` | Median `eval_intact` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `source_c4` | `0.0272` | `0.1471` | `6.0` | `2.0` | `0.9995` | `1.0000` |
| `fixed_timer` | `0.7381` | `0.2716` | `3.0` | `0.0` | `0.9705` | `0.9767` |
| `foc_rival` | `1.0039` | `0.2915` | `0.0` | `0.0` | `0.9572` | `0.9557` |
| `eval_lesion` | `1.0245` | `0.4073` | `6.0` | `6.0` | `0.9549` | `0.4935` |

### Per-Criterion Confirmatory Counts (Required: `23 / 32`)

| Criterion | Passing | Key Median |
| --- | ---: | --- |
| `W2_DRPT_beats_FFHistNet8_long_lag` | `32 / 32` | `0.0184` vs `0.7106` |
| `W2_DGWT_beats_SplitChannel_XOR` | `30 / 32` | `0.0150` vs `0.2504` |
| `C4_independent_AUROC_int` | `28 / 32` | `0.9996` vs `foc = 0.6563` |
| `C4_independent_AUROC_ext` | `22 / 32` | `0.9918` vs `foc = 0.8333` (ceiling-clipped when `foc >= 0.90`) |
| `C4_paired_both_source_attribution` | `25 / 32` | `95.83%` vs `0.00%` |
| `C4_conserves_boosts_during_EXT` | `32 / 32` | `6.0` vs `0.0` |
| `C4_beats_foc_rival_closed_loop` | `32 / 32` | `0.0272` vs `1.0039` |
| `C4_beats_eval_lesion_closed_loop` | `32 / 32` | `0.0272` vs `1.0245` |
| `C4_beats_fixed_timer_closed_loop` | `32 / 32` | `0.0272` vs `0.7381` |
| **`w2_c4_pass_all_count` (`9 / 9`)** | **`18 / 32`** | Frozen verdict: `NEGATIVE_W2_SOURCE_C4_FAILED` |
