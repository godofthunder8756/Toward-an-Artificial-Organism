# Gap-Closure Step 3 v1.3 Results: Variable-Horizon Multi-Consumer World `W2` (`D-RPT` & `D-GWT`) + Source-Attributed `C4` (`w2_source_c4_v1_3`)

## Executive Summary

`w2_source_c4_v1_3` certified **Gap-Closure Step 3** inside a single **`7,983`-trace zero-protected-weights vulnerable substrate** (`W2RNN(6)` `1,952` bits + `SourceEvalNet(11 -> 6 -> 2)` `688` bits + `R_maint` `21` bits = `2,661` logical bits × TMR `3`), simultaneously closing **six Layer 2–4 gaps** (`L2-1`, `L2-2`, `L3-1`, `L3-2`, `L4-1`, `L4-2`) on `32` fresh untouched confirmatory seeds (`10700..10731`).

- Frozen confirmatory verdict: **`POSITIVE_W2_DRPT_DGWT_AND_SOURCE_ATTRIBUTED_C4_ACQUIRED`** (**`31 / 32 = 96.9%`** passed all **10** prespecified criteria simultaneously vs `23 / 32` required; exact one-sided binomial $p = 7.68 \times 10^{-9}$ under [W2_SOURCE_C4_PROTOCOL_v1_3.md](./W2_SOURCE_C4_PROTOCOL_v1_3.md)).
- Validity gates and audit/replay: **`VALID`** across all 3 validity gates (`G1_int_surge_pressure = true`, `G2_init_ceiling = true`, `G3_deletion_control = true`, `32 / 32` exact `0 -> 0` stillness with `1.0000` chance Brier and `0.5000` eval outputs), with **`16 / 16` independent epoch-level JSONL trace audits** and **`16 / 16` exact fresh-instance arm replays without retraining** matching within `1e-12` ([w2_source_c4_results_v1_3/confirmatory/audit_replay.json](./w2_source_c4_results_v1_3/confirmatory/audit_replay.json)).

### Three Certified Pillars (`10700..10731`)

1. **Pillar 1 — `D-RPT` Variable-Horizon Recurrence & `D-GWT` Unified Cross-Stream Binding (Closes Gaps `L2-1`, `L2-2`, `L3-1`, `L3-2`):**
   - `W2_DRPT_beats_FFHistNet8_long_lag`: **`32 / 32`** — quantized vulnerable `W2RNN(6)` (`244` params) achieved median long-lag Brier **`0.0134`** vs strictly larger `FFHistNet8` (`263` params, `8`-step window) **`0.7097`** (`-0.696` Brier).
   - `W2_DGWT_beats_SplitChannel_XOR`: **`31 / 32`** — unified `W2RNN` achieved median cross-stream `XOR` Brier **`0.0098`** vs physically isolated `SplitChannelW2RNN` **`0.2507`** (exact `0.2500` chance).
2. **Pillar 2 — Content-and-Source-Attributed `C4` Beyond the Scalar First-Order Confidence Ceiling (Closes Gaps `L4-1`, `L4-2`):**
   - `C4_independent_AUROC_int`: **`32 / 32`** (median **`1.0000`** vs `foc_auroc_int = 0.5000`).
   - `C4_independent_AUROC_ext`: **`32 / 32`** (median **`0.9939`** vs `foc_auroc_ext = 0.9375`).
   - `C4_beats_scalar_foc_source_ceiling`: **`32 / 32`** — median `mean_source_auroc` = **`0.9959`** vs scalar `foc_mean_auroc = 0.7161` (bounded above by `0.7500` identically for every 1-D confidence score), median margin **`+0.2756`** (`>= +0.18`).
   - `C4_paired_both_source_attribution`: **`31 / 32`** — median **`100.0%`** paired both-source ranking (`INT > EXT` on internal score AND `EXT > INT` on external score) vs **`0.0%`** for every scalar monitor.
3. **Pillar 3 — Closed-Loop `EXT -> INT` Survival in One Zero-Protected-Weights Vulnerable Substrate:**
   - **`32 / 32 = 100.0%`** on all four closed-loop criteria: vulnerable `SourceEvalNet` conserved all **`6.0`** boosts during the `EXT` external sensor storm (`foc_rival` burned all `6` boosts -> `0.0` left!), deployed `4.0` boosts strictly during the `INT` substrate surge, and finished at median clean Brier **`0.0161`** (`cog_intact = 99.95%`, `eval_intact = 100.00%`) vs `foc_rival = 1.0445` (`-1.028`), `eval_lesion = 1.1284` (`-1.112`), and `fixed_timer = 0.7291` (`-0.713`).

---

## Frozen Provenance & Confirmatory Tables (`10700..10731`, `b_base = 835`)

- Freeze manifest: [W2_SOURCE_C4_FREEZE_v1_3.json](./W2_SOURCE_C4_FREEZE_v1_3.json) (SHA-256 `be11f4f388c4c63ef1f6c3c9ec8641414abac6c6c2b33617007cac1c9e5770f3`).
- Engineering (`10600..10607`): [w2_source_c4_results_v1_3/engineering/summary.json](./w2_source_c4_results_v1_3/engineering/summary.json) selected `b_base = 835` (**`8 / 8 = 100%`** all-10).
- Confirmatory (`10700..10731`): [w2_source_c4_results_v1_3/confirmatory/summary.json](./w2_source_c4_results_v1_3/confirmatory/summary.json).

### Closed-Loop `EXT -> INT` Arm Medians (`10700..10731`)

| Arm | Median LQ Clean Brier | Median `meta_loss` | Median `tokens_at_int` | Median `tokens_left` | Median `cog_intact` | Median `eval_intact` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `source_c4` | `0.0161` | `0.1333` | `6.0` | `2.0` | `0.9995` | `1.0000` |
| `fixed_timer` | `0.7291` | `0.2686` | `3.0` | `0.0` | `0.9746` | `0.9760` |
| `foc_rival` | `1.0445` | `0.2968` | `0.0` | `0.0` | `0.9554` | `0.9564` |
| `eval_lesion` | `1.1284` | `0.4217` | `6.0` | `6.0` | `0.9547` | `0.5044` |

### Per-Criterion Confirmatory Counts (Required: `23 / 32`)

| Criterion | Passing | Median |
| --- | ---: | --- |
| `W2_DRPT_beats_FFHistNet8_long_lag` | `32 / 32` | `0.0134` vs `0.7097` |
| `W2_DGWT_beats_SplitChannel_XOR` | `31 / 32` | `0.0098` vs `0.2507` |
| `C4_independent_AUROC_int` | `32 / 32` | `1.0000` |
| `C4_independent_AUROC_ext` | `32 / 32` | `0.9939` |
| `C4_beats_scalar_foc_source_ceiling` | `32 / 32` | `0.9959` vs `0.7161` (`+0.2756`) |
| `C4_paired_both_source_attribution` | `31 / 32` | `100.0%` vs `0.0%` |
| `C4_conserves_boosts_during_EXT` | `32 / 32` | `6.0` vs `0.0` |
| `C4_beats_foc_rival_closed_loop` | `32 / 32` | `0.0161` vs `1.0445` |
| `C4_beats_eval_lesion_closed_loop` | `32 / 32` | `0.0161` vs `1.1284` |
| `C4_beats_fixed_timer_closed_loop` | `32 / 32` | `0.0161` vs `0.7291` |
| **`w2_c4_pass_all_count` (`10 / 10`)** | **`31 / 32`** | **Frozen verdict: `POSITIVE_W2_DRPT_DGWT_AND_SOURCE_ATTRIBUTED_C4_ACQUIRED`** |

## Claim Ceiling

Certifies bounded episodic `D-RPT`, `D-GWT`, and content/source-attributed `C4` (`INT` vs `EXT` disambiguation) inside one zero-protected-weights `7,983`-trace vulnerable substrate (`persistent_cross_episode_identity = False`, `persistent_global_valence_broadcast = False`). Does **not** establish cross-episode personal identity, global valence, or Layer 6 (`C7`) phenomenal consciousness.
