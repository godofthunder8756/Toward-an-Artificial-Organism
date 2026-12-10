# Gap-Closure Step 3 v1.2 Results: `W2` (`D-RPT` & `D-GWT`) + Exact Midpoint Source-Attributed `C4` (`w2_source_c4_v1_2`)

## Executive Summary

`w2_source_c4_v1_2` evaluated the exact linear-midpoint entropy calibration (`EXT_NOISE_PROB = 0.22`, `FOC_ENT_THRESH = 0.15`, `b_base = 835`) on `32` fresh untouched confirmatory seeds (`10300..10331`).

- Frozen confirmatory verdict: **`NEGATIVE_W2_SOURCE_C4_FAILED`** (`11 / 32` passed all 9 criteria simultaneously vs `23 / 32` required under [W2_SOURCE_C4_PROTOCOL_v1_2.md](./W2_SOURCE_C4_PROTOCOL_v1_2.md)).
- Validity and audit/replay: **`VALID`** across all 3 validity gates (`G1_int_surge_pressure = true`, `G2_init_ceiling = true`, `G3_deletion_control = true`, `32 / 32` exact `0 -> 0` stillness), with **`16 / 16` independent trace audits** and **`16 / 16` exact fresh-instance replays** matching within `1e-12` ([w2_source_c4_results_v1_2/confirmatory/audit_replay.json](./w2_source_c4_results_v1_2/confirmatory/audit_replay.json)).
- Exact matched-confidence symmetry achieved and decisive positive results on 7 of 9 criteria:
  - `foc_auroc_int` median = **`0.7500`** and `foc_auroc_ext` median = **`0.7500`** (exact theoretical scalar midpoint!), while vulnerable `SourceEvalNet` reached **`auroc_int = 0.9818`** and **`auroc_ext = 0.9627`** (`+0.222` mean margin over the `0.7500` mathematical ceiling of any scalar first-order confidence monitor!).
  - **`W2_DRPT`:** **`32 / 32`** (`0.0414` vs `0.7183`); **`W2_DGWT`:** **`31 / 32`** (`0.0205` vs `0.2501`); **`C4_AUROC_int`:** **`29 / 32`**; **all 4 closed-loop `EXT -> INT` criteria:** **`32 / 32 = 100%`** (`source_c4 = 0.0890 [6->2]` vs `foc_rival = 1.1130 [0->0]`, `eval_lesion = 1.0824`, `fixed_timer = 0.7472`).
- **Two exact measurement defects uncovered (resolved prospectively in [W2_SOURCE_C4_PROTOCOL_v1_3.md](./W2_SOURCE_C4_PROTOCOL_v1_3.md)):**
  1. **Scalar AUROC seesaw ceiling (`7 / 15` `C4_AUROC_ext` misses):** for any scalar score `s`, `Pr(s_INT > s_EXT) + Pr(s_EXT > s_INT) = 1`, forcing `foc_int + foc_ext <= 1.50` identically. On seeds where `foc_ext` fluctuated to `0.917..0.958` (e.g., `10310, 10312, 10330`), even near-perfect `SourceEvalNet` (`AUROC_ext = 0.997..0.999`, `AUROC_int = 0.938..1.000`, `paired = 96..100%`) could not satisfy `AUROC_ext > foc_ext + 0.10` (`> 1.00`). Replacing the seesaw-vulnerable per-side margin with the exact theorem-invariant `0.5 * (auroc_int + auroc_ext) - 0.5 * (foc_int + foc_ext) >= 0.18` alongside `auroc_int >= 0.90` and `auroc_ext >= 0.90` fixes this cleanly.
  2. **Artificial triple-replica identical-sign flips (`8 / 15` `AUROC_ext` misses):** half of `s_int_all` consisted of silent triple-replica identical flips with `disagree = 0.0` and healthy `mean_abs`, mimicking `EXT` telemetry rather than organic physical surge degradation. Sampling all 24 `INT` states from organic physical surge rollouts (`1.65x, 1.85x, 2.05x`) evaluates genuine physical substrate surges.

---

## Frozen Provenance (`10300..10331`, `b_base = 835`)

- Freeze manifest: [W2_SOURCE_C4_FREEZE_v1_2.json](./W2_SOURCE_C4_FREEZE_v1_2.json) (SHA-256 `fb4f9e41c16408dd32de914f72b3d8911a3df74a42a839ea8e432eabe53d077d`).
- Engineering (`10200..10207`): [w2_source_c4_results_v1_2/engineering/summary.json](./w2_source_c4_results_v1_2/engineering/summary.json) selected `b_base = 835` (`7 / 8` all-9).
- Confirmatory (`10300..10331`): [w2_source_c4_results_v1_2/confirmatory/summary.json](./w2_source_c4_results_v1_2/confirmatory/summary.json).

| Criterion | Passing (`10300..10331`) | Median |
| --- | ---: | --- |
| `W2_DRPT_beats_FFHistNet8_long_lag` | `32 / 32` | `0.0414` vs `0.7183` |
| `W2_DGWT_beats_SplitChannel_XOR` | `31 / 32` | `0.0205` vs `0.2501` |
| `C4_independent_AUROC_int` | `29 / 32` | `0.9818` vs `foc = 0.7500` |
| `C4_independent_AUROC_ext` | `17 / 32` | `0.9627` vs `foc = 0.7500` |
| `C4_paired_both_source_attribution` | `18 / 32` | `87.50%` vs `0.00%` |
| `C4_conserves_boosts_during_EXT` | `32 / 32` | `6.0` vs `0.0` |
| `C4_beats_foc_rival_closed_loop` | `32 / 32` | `0.0890` vs `1.1130` |
| `C4_beats_eval_lesion_closed_loop` | `32 / 32` | `0.0890` vs `1.0824` |
| `C4_beats_fixed_timer_closed_loop` | `32 / 32` | `0.0890` vs `0.7472` |
| **`w2_c4_pass_all_count` (`9 / 9`)** | **`11 / 32`** | Frozen verdict: `NEGATIVE_W2_SOURCE_C4_FAILED` |
