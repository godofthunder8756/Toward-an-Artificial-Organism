# Gate H3 Results: ACO-Bridge Coupled O3 Closure (`aco_bridge_v1`)

## Executive Summary

Gate H3 (`aco_bridge_v1`) executed the first end-to-end coupled test combining vulnerable active self-maintenance (`N1`), selective joint-state representation (`N2`), endogenous self-regulation (`N3`), and coupled persistence (`N5`) inside a single `2,367`-trace vulnerable bistable substrate with zero protected weights.

- Frozen confirmatory verdict: `NEGATIVE_O3_CLOSURE_FAILED` (`10 / 32` seeds passed all 9 criteria; `14 / 32` passed the 6 core criteria; `23 / 32` required under `ACO_BRIDGE_PROTOCOL_v1.md`).
- Validity and audit status: `VALID` across all 3 validity gates (`G1_pressure = true`, `G2_immortal_ceiling = true`, `G3_deletion_control = true`, `32 / 32` zero-state stays zero with exact Brier `0.7500`), with `40 / 40` audited epoch JSONL traces matching their SHA-256 digests and `40 / 40` independent arm replays matching exactly without retraining.
- Major coupled-mechanism milestones demonstrated inside one vulnerable `2,367`-trace cognitive substrate:
  - Deployed 6-bit vulnerable `BridgeCogNet(4)` passed `N2 I2-cov` on `32 / 32` seeds (median selectivity `3.21x`) and `N2 I2-marg` on `31 / 32` seeds (median selectivity `10.38x`).
  - Endogenous `I3` state intervention shifted bank-write regulation in the predicted direction on `30 / 32` seeds (median `|du| = 0.1812`, median direction agreement `1.000`, minimum `0.9881`; `fixed_50_50` and `obs_only_reflex` shift `0.000`).
  - Vulnerable 21-bit `R_maint` yoked cascade replicated on `31 / 32` seeds (`r_intercept - sham_int_yoked` median `+0.5612`, `r_intercept - t_int_yoked` median `+0.5504`).
  - Active vulnerable maintenance persisted cognitive performance over `no_write` on `32 / 32` seeds (`no_write - pressure` median `+0.6597`, `N1_active_persistence` passing `27 / 32` with `pressure_lq <= 0.72`).
  - Semantic wrong-content intervention (`i5_wrong_content`) degraded `pressure` on `23 / 32` seeds (median `+0.0828`, mean `+0.1024`; `17 / 32 >= 0.05`).
- Exact root cause of the negative `N5` storm-allocation verdict (`N5_beats_fixed_50_50 = 16 / 32`, `N5_beats_factorized_reg = 13 / 32`): three quantitatively verified mechanisms, namely (M1) engineering tie-breaking pushed `selected_budget = 210` into ceiling saturation (`cog_intact = 0.9961` to `0.9987` across `pressure`, `fixed_50_50`, and `factorized_reg`), (M2) single-draw `Z_bank = X_next ^ Y_next` carries an exact `34.36%` irreducible Bayes error rate in `W1` that causes irreversible sign-flip ruin on confident allocators below saturation (convexity of ruin), and (M3) population-weighted `E[|p_XOR - p_XOR_fac|]` is only `0.0697` (`RMS = 0.0892`), limiting contrast against `factorized_reg` when storms track `XOR` rather than pure latent covariance `cov(h)`.

This report preserves the frozen verdict without post-hoc modification. Proposed revisions for `ACO-Bridge v1.1` are drafted separately in [ACO_BRIDGE_PROTOCOL_v1_1.md](./ACO_BRIDGE_PROTOCOL_v1_1.md) and remain unfrozen pending explicit human approval.

---

## Frozen Provenance and Configuration

- Freeze manifest: [ACO_BRIDGE_FREEZE_v1.json](./ACO_BRIDGE_FREEZE_v1.json) (SHA-256 `a212a815c412d7bf6ee0c5ffe327964701076fcf1a90bc05291b096f35967501`, `human_approved: true`).
- Protocol: [ACO_BRIDGE_PROTOCOL_v1.md](./ACO_BRIDGE_PROTOCOL_v1.md) (SHA-256 `c551498bcc67b3c5ee392cc69df8db329945268ed6fa229fbe0b6cee16c2ed13`).
- Git commit at execution: `b7e7cae834f8d811e8858fc0399cb3fb18964a4f`.
- World certificate: [W1_ADMISSION_CERTIFICATE_v1.json](./W1_ADMISSION_CERTIFICATE_v1.json) (SHA-256 `2ff266501a82caedd8fcef35f014a2c221b292a9eb46db9f6c07c6a76636efcd`).
- Coupled substrate: `BridgeCogNet(4)` (`128` scalar weights quantized in `K = 6` signed bipolar bit-planes = `768` logical cognitive bits) plus `21`-bit `R_maint` = `789` logical bits (`2,367` physical traces split into Bank 0 `1,182` and Bank 1 `1,185`, zero protected weights).
- Assay physics: `24` epochs x `96` ticks = `2,304` ticks; `storm_shrink = 0.0055`, `storm_drift = 0.055`, `calm_shrink = 0.0001`, `calm_drift = 0.001`; write allocation `b1 = round(B * u)`, `b0 = B - b1`, with `u = sigmoid(reg_logit)`.
- Environment: Python `3.13.3`, PyTorch `2.7.0+cpu`, NumPy `2.2.6`, CPU deterministic mode (`WORKERS = 8`, `torch.set_num_threads(1)`).
- Compute wall time: engineering (`7000..7007`, 3 budgets) `261.83 s`; confirmatory (`7100..7131`, 32 seeds x 10 arms) `816.39 s` (cumulative single-thread training time `5,654.79 s`, median `179.30 s` per seed).

---

## Engineering Budget Selection (`7000..7007`)

Engineering summary artifact: [aco_bridge_results_v1/engineering/summary.json](./aco_bridge_results_v1/engineering/summary.json) (SHA-256 `01b872fddddf1aaf789ce23c0cbd6f7ccaf8d64432917d273f77583ec5f2196c`).

| Budget `B` | Median `pressure` LQ Brier | Median `fixed_50_50` LQ Brier | Margin (`fixed - pressure`) | Median `i5_wrong_content` LQ Brier | Engineering `seeds_pass_all` |
| --- | ---: | ---: | ---: | ---: | ---: |
| `180` | `0.7367` | `0.8217` | `+0.0850` | `0.8946` | `2 / 8` |
| `195` | `0.6974` | `0.7233` | `+0.0259` | `0.8601` | `2 / 8` |
| `210` (selected) | `0.6694` | `0.6857` | `+0.0163` | `0.8023` | `2 / 8` |

All three budgets tied at `2 / 8` engineering seeds passing all 9 criteria, so the frozen tie-breaker (lowest `median_pressure_lq`) selected `B = 210` even though `B = 180` had a `5.2x` larger median margin over `fixed_50_50` (`+0.0850` vs `+0.0163`).

---

## Confirmatory Results (`7100..7131`, `B = 210`, 32 Untouched Seeds)

Confirmatory summary artifact: [aco_bridge_results_v1/confirmatory/summary.json](./aco_bridge_results_v1/confirmatory/summary.json).

### 10-Arm Performance Table

| Arm | Median LQ Sum Brier | Mean LQ Sum Brier | Median Whole Sum Brier | Median End Sum Brier | Median `cog_intact` | Median `r_intact` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `immortal` | `0.5872` | `0.5879` | `0.5872` | `0.5872` | `1.0000` | `1.0000` |
| `pressure` | `0.5906` | `0.6498` | `0.5898` | `0.5924` | `0.9987` | `1.0000` |
| `sham_int_yoked` | `0.5950` | `0.6583` | `0.5903` | `0.5976` | `0.9974` | `1.0000` |
| `t_int_yoked` | `0.5965` | `0.6603` | `0.5924` | `0.6000` | `0.9974` | `1.0000` |
| `factorized_reg` | `0.5978` | `0.6643` | `0.5912` | `0.5989` | `0.9974` | `1.0000` |
| `fixed_50_50` | `0.5993` | `0.6613` | `0.5938` | `0.6004` | `0.9961` | `1.0000` |
| `obs_only_reflex` | `0.6262` | `0.7265` | `0.6030` | `0.7088` | `0.9915` | `1.0000` |
| `i5_wrong_content` | `0.7006` | `0.7522` | `0.6283` | `0.7276` | `0.9889` | `1.0000` |
| `r_intercept` | `1.1884` | `1.1801` | `0.8639` | `1.1883` | `0.5475` | `0.4762` |
| `no_write` | `1.2667` | `1.2623` | `1.0739` | `1.2466` | `0.5163` | `0.4762` |

### Pairwise Contrasts (`rival - pressure`, Positive Means `pressure` Lower Brier)

| Contrast | Median Difference | Mean Difference | Seeds `> 0` (or Threshold) |
| --- | ---: | ---: | ---: |
| `no_write - pressure` | `+0.6597` | `+0.6125` | `32 / 32` (`> 0`) |
| `r_intercept - pressure` | `+0.5730` | `+0.5304` | `32 / 32` (`> 0`) |
| `r_intercept - sham_int_yoked` | `+0.5612` | `+0.5219` | `31 / 32` (`>= 0.05`) |
| `r_intercept - t_int_yoked` | `+0.5504` | `+0.5199` | `31 / 32` (`>= 0.05`) |
| `i5_wrong_content - pressure` | `+0.0828` | `+0.1024` | `23 / 32` (`> 0`), `17 / 32` (`>= 0.05`) |
| `obs_only_reflex - pressure` | `+0.0100` | `+0.0768` | `20 / 32` (`> 0`) |
| `fixed_50_50 - pressure` | `+0.0000` | `+0.0115` | `16 / 32` (`> 0`) |
| `factorized_reg - pressure` | `+0.0000` | `+0.0145` | `13 / 32` (`> 0`) |

### Per-Criterion Confirmatory Counts (Required: `23 / 32`)

| Criterion | Property | Seeds Passing | Threshold / Metric Detail |
| --- | --- | ---: | --- |
| `N1_active_persistence` | `N1` | `27 / 32` | `no_write - pressure >= 0.10` and `pressure_lq <= 0.72` |
| `N2_i2_cov_pass` | `N2` | `32 / 32` | Median `xor_shift = 0.1812`, `xy_shift = 0.0548`, selectivity `3.21x` |
| `N2_i2_marg_pass` | `N2` | `31 / 32` | Median `xy_shift = 0.4788`, `xor_shift = 0.0454`, selectivity `10.38x` |
| `N3_endogenous_regulation` | `N3` | `30 / 32` | Median `i3_u_shift = 0.1812` (min `0.1492`), median `dir_agree = 1.000` (min `0.9881`) |
| `N5_vulnerable_r_cascade` | `N1+N5` | `31 / 32` | `r_intercept - sham_int_yoked >= 0.05` (median `+0.5612`) |
| `N5_i5_wrong_content_harm` | `N5` | `17 / 32` | `i5_wrong_content - pressure >= 0.05` (`23 / 32 > 0`, median `+0.0828`) |
| `N5_beats_obs_only_reflex` | `N5` | `20 / 32` | `pressure_lq < obs_only_reflex_lq` |
| `N5_beats_fixed_50_50` | `N5` | `16 / 32` | `pressure_lq < fixed_50_50_lq` |
| `N5_beats_factorized_reg` | `N5` | `13 / 32` | `pressure_lq < factorized_reg_lq` |
| `core_pass_count` | Core `N1+N2+N3+I5` | `14 / 32` | Below `23 / 32` threshold |
| `all_pass_count` | Full O3 (`9 / 9`) | `10 / 32` | Frozen verdict: `NEGATIVE_O3_CLOSURE_FAILED` |

### Independent Trace Audit and Replay Verification

Artifact: [aco_bridge_results_v1/audit_replay.log](./aco_bridge_results_v1/audit_replay.log).

- Audited seeds: `7100, 7107, 7115, 7131` (40 full-epoch JSONL files across all 10 arms).
- Trace audit: `40 / 40` passed normalized-LF SHA-256 equality and exact LQ / whole / end Brier recomputation within `1e-12`.
- Fresh-instance replay without retraining: `40 / 40` arm evaluations reproduced identical `trace_sha256` and exact floating-point metrics from saved `acquired_<seed>.npz` checkpoints.
- Deployed deletion control (`G3`): `32 / 32` seeds satisfied exact `0 -> 0` self-maintenance stillness and exact chance Brier `0.7500`.

---

## Mechanistic Diagnosis (Strictly Exploratory, Zero Retraining)

To isolate why `pressure` achieved lower mean Brier (`0.6498`) than every rival and passed `N2` (`32/32`, `31/32`), `N3` (`30/32`), `R`-cascade (`31/32`), and `N1` (`27/32`) yet tied `fixed_50_50` (`16/32`) and `factorized_reg` (`13/32`), we analyzed the exact `W1` population table and ran read-only zero-retraining diagnostics on four saved confirmatory checkpoints (`7100..7103`). No frozen files were modified.

1. Cause M1 (budget-selector ceiling saturation at `B = 210`): At `B = 210`, `pressure`, `fixed_50_50`, and `factorized_reg` all retained `99.61%` to `99.87%` cognitive bit integrity (`0.5906`, `0.5993`, `0.5978` vs immortal `0.5872`), collapsing median pairwise margins to `0.0000`.
2. Cause M2 (convexity of irreversible sign-flip ruin under `W1` single-draw `XOR` noise): Exact `W1` population calculation shows that a single binary draw `Z_bank = X_next ^ Y_next` carries an irreducible Bayes error rate of `34.36%` (`E[min(p_XOR, 1 - p_XOR)] = 0.3436`). Because bistable sign-coded memory suffers permanent sign-flip extinction below its critical write rate (`R_maint` actively preserves flipped `-4.0` bits), testing saved checkpoints `7100..7103` at tighter budgets (`B = 150, 165, 180` averaged over `M = 4` independent 24-epoch storm rollouts) confirmed that `pressure` (`u in [0.19, 0.86]`) lost to the more timid `fixed_50_50` (`u = 0.50`) and `factorized_reg` (`u in [0.31, 0.69]`) on `3 / 4` seeds at `B = 180` (`pr = 0.8000, 0.6797, 0.6478, 0.6897` vs `fx = 0.7328, 0.6554, 0.6803, 0.6808`) even while still beating `i5_wrong_content` (`0.7770, 0.9523, 0.7754, 0.9006`).
3. Cause M3 (small population-weighted `XOR` contrast vs pure latent covariance): On `W1`, `E[|p_XOR - p_XOR_fac|] = 0.0697` (`RMS = 0.0892`), because `p_XOR = pX + pY - 2 pX pY - 2 cov` is dominated by the factorized marginal terms (`E[|p_XOR_fac - 0.5|] = 0.1132`) on low-`|cov|` histories. Even under continuous latent `p_XOR` storm load (`sh = 0.0055, dr = 0.055, B = 125`), `pressure` (`0.6429, 0.5856, 0.5906, 0.5853`) separated cleanly from `fixed_50_50` (`0.6735, 0.5902, 0.7869, 0.5853`), `obs_only_reflex` (`0.9723, 0.6447, 0.7377, 0.6115`), and `i5_wrong_content` (`1.0557, 0.5909, 0.9488, 0.6082`), while `factorized_reg` (`0.6715, 0.5856, 0.5891, 0.5853`) stayed close on low-`|cov|` draws. By contrast, `W1`'s latent covariance `cov(h) in [-0.1298, +0.1298]` is identically invisible (`cov_fac(h) = 0`) to any factorized rival.

---

## Epistemic Boundary and Next Gate

Gate H3 v1 proves for the first time in this program that `N1`, `N2` (`I2`), `N3` (`I3`), and the vulnerable `R`-cascade coexist stably inside a single `2,367`-trace vulnerable substrate without protected weights, while honestly recording `NEGATIVE_O3_CLOSURE_FAILED` on the `N5` storm-allocation rival criteria. No claim of full O3 closure, `N4`, or `C7` phenomenal consciousness is made. The exact three-part remediation (`M1 + M2 + M3`, replacing noisy binary `Z_bank` with continuous latent covariance-driven hazard load and fixing the budget tie-breaker) is drafted for human review in [ACO_BRIDGE_PROTOCOL_v1_1.md](./ACO_BRIDGE_PROTOCOL_v1_1.md).
