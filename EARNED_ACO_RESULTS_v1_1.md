# Gap-Closure Step 2 v1.1 Results: Earned-Metabolism Vulnerable `N1–N5` Organism (`earned_aco_v1_1`)

## Executive Summary

`earned_aco_v1_1` unified Lineage A's earned-power continuing-life economy with Lineage B's zero-protected-weights `4,095`-trace vulnerable substrate (`W1RNN(4) + EvalNet(9 -> 4 -> 1) + R_maint(21)`), starting strictly from `E_INIT = 0.0` initial boost energy and capping storage at exact 1-cycle capacity (`E_MAX = 3.2`, max `3` boosts) across 3 continuing lives per seed (`9500..9531`).

- Frozen confirmatory verdict: **`NEGATIVE_EARNED_REPEATED_CLOSURE_FAILED`** (`12 / 32` untouched seeds passed all 9 criteria simultaneously vs `23 / 32` required under [EARNED_ACO_PROTOCOL_v1_1.md](./EARNED_ACO_PROTOCOL_v1_1.md)).
- Validity gates and audit/replay: **`VALID`** across all 4 validity gates (`G1_cycle1_cut_pressure = true`, `G2_cycle2_cut_pressure = true`, `G3_init_ceiling = true`, `G4_deletion_control = true`, `32 / 32` exact `0 -> 0` stillness with `0.0` earned income), with **`28 / 28` independent trace audits** and **`28 / 28` exact fresh-instance replays without retraining** matching within `1e-12` ([earned_aco_results_v1_1/confirmatory/audit_replay.json](./earned_aco_results_v1_1/confirmatory/audit_replay.json)).
- Major positive causal milestones established on the untouched `9500..9531` cohort:
  - **`31 / 32`** earned Cycle-1 protection purely from `0.0` initial energy (`E1`, median `w0_earned = 3.20`, `s1_spent = 3.00`).
  - **`24 / 32`** ($p = 0.0035$) proved **`E3_cycle1_cut_destroys_re_earning`**: median `w1_re_earned = 3.000` vs `0.078` under paired `cycle1_earnings_cut`, providing the first replicated causal demonstration inside a zero-protected-weights vulnerable substrate that Cycle-1 earned protection enables same-life Cycle-2 re-earning (directly addressing Lineage A's open `N5` question in [docs/P7BK_ROUTE_CONDITIONED_RENEWAL_RESULTS.md](./docs/P7BK_ROUTE_CONDITIONED_RENEWAL_RESULTS.md)).
  - **`31 / 32`** beat every single causal and baseline rival (`cycle1_earnings_cut = 1.142`, `cycle2_earnings_cut = 0.911`, `eval_lesion = 1.165`, `yoked_degraded_income = 1.165`, `blind_spend_earned = 1.098` vs `earned_aco = 0.718`), and **`27 / 32`** ($p = 5.4 \times 10^{-5}$) beat `fixed_routing_earned` (`0.864`), confirming `N3` predictive routing under earned metabolism.
  - **Exact failure diagnosis (motivating `earned_aco_v1_2`):** `E_THRESH = 0.40` continued firing during post-Surge-1 calm recovery (`e_at_s2 = 2.26` despite `w1_re_earned = 3.00`), reducing Surge-2 spending from `3.0` to `2.0` (`E2 = 21 / 32`) and leaving the median LQ Brier right on the `0.72` threshold (`0.7181`, `E9 = 16 / 32`).

This negative confirmatory verdict is preserved honestly without post-hoc rescue; remediation proceeds prospectively under [EARNED_ACO_PROTOCOL_v1_2.md](./EARNED_ACO_PROTOCOL_v1_2.md) on fresh untouched seeds (`9800..9807` / `9900..9931`).

---

## Frozen Provenance

- Freeze manifest: [EARNED_ACO_FREEZE_v1_1.json](./EARNED_ACO_FREEZE_v1_1.json) (SHA-256 `819135386f2a7bdb5bc568219cf7eb0407847dfe3a0f50298724fc31f5302470`).
- Engineering (`9400..9407`, `B_BASE_GRID = (455, 475)`): [earned_aco_results_v1_1/engineering/summary.json](./earned_aco_results_v1_1/engineering/summary.json) selected `b_base = 475` (`6 / 8` all-9, `8 / 8` `N3`).
- Confirmatory (`9500..9531`, `b_base = 475`): [earned_aco_results_v1_1/confirmatory/summary.json](./earned_aco_results_v1_1/confirmatory/summary.json).

## Confirmatory 7-Arm Medians (`9500..9531`, `b_base = 475`, 3 Lives / Seed)

| Arm | Median LQ Brier | Median `w0_earned` | Median `s1_spent` | Median `w1_re_earned` | Median `e_at_s2` | Median `s2_spent` | Median `w2_re_earned` | Median `cog_intact` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `earned_aco` | `0.7181` | `3.20` | `3.00` | `3.00` | `2.26` | `2.00` | `2.15` | `0.9687` |
| `fixed_routing_earned` | `0.8637` | `3.30` | `2.67` | `2.29` | `1.27` | `1.00` | `0.85` | `0.9632` |
| `cycle2_earnings_cut` | `0.9112` | `3.20` | `3.00` | `0.00` | `0.20` | `0.00` | `0.00` | `0.9150` |
| `blind_spend_earned` | `1.0980` | `4.02` | `0.00` | `0.76` | `0.48` | `0.00` | `0.00` | `0.7820` |
| `cycle1_earnings_cut` | `1.1424` | `0.00` | `0.00` | `0.08` | `0.08` | `0.00` | `0.00` | `0.7622` |
| `eval_lesion` | `1.1655` | `3.20` | `0.00` | `0.00` | `3.20` | `0.00` | `0.00` | `0.7575` |
| `yoked_degraded_income` | `1.1655` | `0.00` | `0.00` | `0.00` | `0.00` | `0.00` | `0.00` | `0.7575` |

## Per-Criterion Confirmatory Counts (Required: `23 / 32`)

| Criterion | Passing |
| --- | ---: |
| `E1_earned_cycle1_from_zero` | `31 / 32` |
| `E2_re_earned_cycle2_same_life` | `21 / 32` |
| `E3_cycle1_cut_destroys_re_earning` | `24 / 32` |
| `E4_beats_cycle1_earnings_cut` | `31 / 32` |
| `E5_beats_cycle2_earnings_cut` | `31 / 32` |
| `E6_beats_eval_lesion` | `31 / 32` |
| `E7_beats_yoked_degraded_income` | `31 / 32` |
| `E8_beats_blind_spend_earned` | `31 / 32` |
| `E9_intact_post_cycle2` (`<= 0.72`) | `16 / 32` |
| **`earned_pass_all_count` (`9 / 9`)** | **`12 / 32`** |
| `n3_fixed_routing_win_count` (diagnostic) | `27 / 32` |
