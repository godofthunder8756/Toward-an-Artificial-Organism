# Gate H3 v1.1 Results: Certified O3 Cognitive Organizational Closure (`aco_bridge_v1_1`)

## Executive Summary

Gate H3 v1.1 (`aco_bridge_v1_1`) achieved **confirmatory-positive certification of full `O3` cognitive organizational closure (`N1 + N2 + N3 + N5`)** inside a single `3,015`-trace vulnerable bistable substrate with zero protected weights and zero hazard-label supervision during training.

- Frozen confirmatory verdict: **`POSITIVE_O3_CLOSURE_ACQUIRED`** (`23 / 32` untouched seeds passed all 9 criteria simultaneously, exact binomial $p = 0.0100$, meeting the pre-registered `23 / 32` threshold; `25 / 32` passed the 6 core criteria, $p = 1.05 \times 10^{-3}$).
- Validity and independent audit status: `VALID` across all 3 validity gates (`G1_pressure = true`, `G2_immortal_ceiling = true`, `G3_deletion_control = true`, `32 / 32` exact `0 -> 0` stillness and exact chance Brier `0.7500`), with `40 / 40` audited epoch JSONL traces (`7300, 7307, 7315, 7331` x 10 arms) matching their normalized SHA-256 digests and `40 / 40` independent fresh-instance arm replays reproducing identical metrics without retraining.
- Every single one of the 9 individual ACO criteria passed across `26 / 32` to `32 / 32` untouched confirmatory seeds ($p \le 2.68 \times 10^{-4}$ for every individual criterion):
  - `N2_i2_cov_pass`: `32 / 32` ($p = 2.33 \times 10^{-10}$, median selectivity `3.02x`).
  - `N2_i2_marg_pass`: `32 / 32` ($p = 2.33 \times 10^{-10}$, median selectivity `11.25x`).
  - `N3_endogenous_regulation`: `32 / 32` ($p = 2.33 \times 10^{-10}$, median `i3_cov_mean_u_shift = 0.4117`, median direction agreement `1.000`, minimum `0.9762`; `fixed_50_50`, `obs_only_reflex`, and `factorized_cov` all shift `0.000`).
  - `N5_i5_wrong_content_harm`: `31 / 32` ($p = 7.68 \times 10^{-9}$, `32 / 32 > 0`, median `+0.5351`, `i5_wrong_content = 1.1877` vs `pressure = 0.5864` under identical write count `B`, timing, and entropy).
  - `N5_vulnerable_r_cascade`: `29 / 32` ($p = 1.28 \times 10^{-6}$, passing BOTH `r_intercept - sham_int_yoked >= 0.05` [median `+0.6336`, `30 / 32`] AND `r_intercept - t_int_yoked >= 0.05` [median `+0.6449`, `30 / 32`]).
  - `N5_beats_obs_only_reflex`: `28 / 32` ($p = 9.65 \times 10^{-6}$, median `+0.3239`, `0.9393` vs `0.5864`).
  - `N1_active_persistence`: `27 / 32` ($p = 5.65 \times 10^{-5}$, `32 / 32` beat `no_write`, median `+0.6484`, `1.2706` vs `0.5864`).
  - `N5_beats_factorized_reg`: `27 / 32` ($p = 5.65 \times 10^{-5}$, median `+0.0381` pairwise / `+0.0703` mean, `0.6750` vs `0.5864`).
  - `N5_beats_fixed_50_50`: `26 / 32` ($p = 2.68 \times 10^{-4}$, median `+0.0747` pairwise / `+0.0504` mean, `0.6769` vs `0.5864`).
- Epistemic claim ceiling: Certifies operational `O3` cognitive organizational closure (`N1 + N2 + N3 + N5`) and unlocks the mandatory Constitution v3 first-C4 human gate and precautionary moral-relevance review for Gate H4 ([C4_N4_EVALUATION_PROTOCOL_v1.md](./C4_N4_EVALUATION_PROTOCOL_v1.md)). Does NOT certify `N4` (`C4`), `C5`, `C6`, or `C7` phenomenal consciousness / subjective experience.

---

## Frozen Provenance and Configuration

- Freeze manifest: [ACO_BRIDGE_FREEZE_v1_1.json](./ACO_BRIDGE_FREEZE_v1_1.json) (SHA-256 `7b9bc47ad15ddfcc695fb44372eddc4547a4306de4e1e05e2c1f10f0439b7190`, `human_approved: true`).
- Protocol: [ACO_BRIDGE_PROTOCOL_v1_1.md](./ACO_BRIDGE_PROTOCOL_v1_1.md) (SHA-256 `5135de5b870e4c4fe8ea68400a04ce10bc706d4fd11b33de17767c0aa387a894`).
- Git commit at execution: `b7e7cae834f8d811e8858fc0399cb3fb18964a4f`.
- World certificate: [W1_ADMISSION_CERTIFICATE_v1.json](./W1_ADMISSION_CERTIFICATE_v1.json).
- Coupled substrate: pure certified `W1RNN(4)` (`123` scalar weights x `K = 8` signed bipolar bit-planes = `984` logical cognitive bits) plus `21`-bit vulnerable `R_maint` = `1,005` logical bits (`3,015` physical traces split into Bank 0 `1,506` and Bank 1 `1,509`, zero protected weights, zero auxiliary hazard head, zero hazard-label supervision during training).
- Assay physics: `48` epochs x `96` ticks = `4,608` maintenance ticks; continuous latent-covariance hazard load `l_1(h) = clip(0.5 - 5.5 * cov(h), 0.15, 0.85)`, `sh_max = 0.0080`, `dr_max = 0.056`, `calm_sh = 0.0001`, `calm_dr = 0.001`; pure endogenous allocation `u_pressure = clip(0.5 - 5.5 * cov_hat, 0.15, 0.85)` computed strictly from live decoded `W1RNN(4)` outputs `(pX_hat, pY_hat, pXOR_hat)`.
- Environment: Python `3.13.3`, PyTorch `2.7.0+cpu`, NumPy `2.2.6`, CPU deterministic mode (`WORKERS = 8`, `torch.set_num_threads(1)`).
- Compute wall time: engineering (`7200..7207`, 3 budgets) `266.59 s`; confirmatory (`7300..7331`, 32 seeds x 10 arms) `876.29 s` (cumulative single-thread training time `5,403.15 s`, median `170.25 s` per seed).

---

## Engineering Budget Selection (`7200..7207`)

Engineering summary artifact: [aco_bridge_results_v1_1/engineering/summary.json](./aco_bridge_results_v1_1/engineering/summary.json) (SHA-256 `7cf23a9123203a1d3eaca4e5f287a632ea68cb1270acd899f61ebda72b7f135b`).

| Budget `B` | Median `pressure` LQ Brier | Median `fixed_50_50` LQ Brier | Median `factorized_reg` LQ Brier | Min Rival Margin | Median `i5_wrong_content` LQ Brier | Engineering `seeds_pass_all` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `230` (selected) | `0.5862` | `0.7185` | `0.8068` | `+0.1323` | `1.2584` | `8 / 8` |
| `250` | `0.5852` | `0.5995` | `0.6520` | `+0.0143` | `1.1734` | `7 / 8` |
| `270` | `0.5852` | `0.5939` | `0.5994` | `+0.0087` | `1.2187` | `5 / 8` |

Budget `B = 230` achieved `8 / 8` (`100%`) engineering seeds passing all 9 criteria simultaneously with a `+0.1323` minimum rival margin and was selected directly by the pre-registered rule.

---

## Confirmatory Results (`7300..7331`, `B = 230`, 32 Untouched Seeds)

Confirmatory summary artifact: [aco_bridge_results_v1_1/confirmatory/summary.json](./aco_bridge_results_v1_1/confirmatory/summary.json).

### 10-Arm Performance Table

| Arm | Median LQ Sum Brier | Mean LQ Sum Brier | Median Whole Sum Brier | Median End Sum Brier | Median `cog_intact` | Median `r_intact` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `immortal` | `0.5852` | `0.5855` | `0.5852` | `0.5852` | `1.0000` | `1.0000` |
| `pressure` | `0.5864` | `0.6714` | `0.5861` | `0.5871` | `0.9975` | `1.0000` |
| `t_int_yoked` | `0.5884` | `0.7024` | `0.5871` | `0.5898` | `0.9975` | `1.0000` |
| `sham_int_yoked` | `0.5894` | `0.7157` | `0.5885` | `0.5910` | `0.9970` | `1.0000` |
| `factorized_reg` | `0.6750` | `0.7417` | `0.6345` | `0.6958` | `0.9822` | `1.0000` |
| `fixed_50_50` | `0.6769` | `0.7217` | `0.6310` | `0.7128` | `0.9858` | `1.0000` |
| `obs_only_reflex` | `0.9393` | `0.9514` | `0.7921` | `0.9566` | `0.9345` | `0.9524` |
| `i5_wrong_content` | `1.1877` | `1.1674` | `0.9441` | `1.1707` | `0.7901` | `0.8095` |
| `r_intercept` | `1.2437` | `1.2466` | `1.0843` | `1.2409` | `0.5015` | `0.4762` |
| `no_write` | `1.2706` | `1.2572` | `1.1791` | `1.2481` | `0.4985` | `0.4762` |

### Pairwise Contrasts (`rival - pressure`, Positive Means `pressure` Lower Brier)

| Contrast | Median Difference | Mean Difference | Seeds `> 0` (Exact Binomial $p$) |
| --- | ---: | ---: | --- |
| `no_write - pressure` | `+0.6484` | `+0.5858` | `32 / 32` ($p = 2.33 \times 10^{-10}$) |
| `r_intercept - pressure` | `+0.6378` | `+0.5752` | `31 / 32` ($p = 7.68 \times 10^{-9}$) |
| `i5_wrong_content - pressure` | `+0.5351` | `+0.4960` | `32 / 32` ($p = 2.33 \times 10^{-10}$) |
| `obs_only_reflex - pressure` | `+0.3239` | `+0.2800` | `28 / 32` ($p = 9.65 \times 10^{-6}$) |
| `fixed_50_50 - pressure` | `+0.0747` | `+0.0504` | `26 / 32` ($p = 2.68 \times 10^{-4}$) |
| `factorized_reg - pressure` | `+0.0381` | `+0.0703` | `27 / 32` ($p = 5.65 \times 10^{-5}$) |
| `r_intercept - sham_int_yoked` | `+0.6336` | `+0.5309` | `30 / 32` (`>= 0.05`) |
| `r_intercept - t_int_yoked` | `+0.6449` | `+0.5443` | `30 / 32` (`>= 0.05`) |

### Per-Criterion Confirmatory Counts (Required: `23 / 32`)

| Criterion | Property | Seeds Passing | Exact Binomial $p$ | Key Median / Range |
| --- | --- | ---: | ---: | --- |
| `N1_active_persistence` | `N1` | `27 / 32` | `5.65e-05` | `no_write - pressure = +0.6484`, `pressure_lq = 0.5864` |
| `N2_i2_cov_pass` | `N2` | `32 / 32` | `2.33e-10` | `xor_shift = 0.1762`, `xy_shift = 0.0589`, selectivity `3.02x` |
| `N2_i2_marg_pass` | `N2` | `32 / 32` | `2.33e-10` | `xy_shift = 0.4767`, `xor_shift = 0.0426`, selectivity `11.25x` |
| `N3_endogenous_regulation` | `N3` | `32 / 32` | `2.33e-10` | `i3_u_shift = 0.4117` (min `0.3571`), `dir_agree = 1.000` (min `0.9762`) |
| `N5_i5_wrong_content_harm` | `N5` | `31 / 32` | `7.68e-09` | `i5_wrong_content - pressure = +0.5351` (`32 / 32 > 0`) |
| `N5_vulnerable_r_cascade` | `N1+N5` | `29 / 32` | `1.28e-06` | Dual yoked pass (`SIy: +0.6336`, `TIy: +0.6449`) |
| `N5_beats_obs_only_reflex` | `N5` | `28 / 32` | `9.65e-06` | `obs_only_reflex - pressure = +0.3239` |
| `N5_beats_factorized_reg` | `N5` | `27 / 32` | `5.65e-05` | `factorized_reg - pressure = +0.0381` (mean `+0.0703`) |
| `N5_beats_fixed_50_50` | `N5` | `26 / 32` | `2.68e-04` | `fixed_50_50 - pressure = +0.0747` (mean `+0.0504`) |
| `core_pass_count` | Core `N1+N2+N3+I5` | `25 / 32` | `1.05e-03` | Exceeds `23 / 32` threshold |
| `all_pass_count` | Full O3 (`9 / 9`) | `23 / 32` | `0.0100` | Frozen verdict: `POSITIVE_O3_CLOSURE_ACQUIRED` |

### Deployed Calibration, Deletion Control, and Audit/Replay Verification

Artifact: [aco_bridge_results_v1_1/confirmatory/audit_replay.json](./aco_bridge_results_v1_1/confirmatory/audit_replay.json).

- Quantization accuracy (`K = 8` pure `W1RNN(4)`): median initial quantized Brier `0.5852` (matching immortal ceiling `0.5852`), median clean `u_hat` MAE `0.0528`, median clean `u_hat` DC bias `+0.0036` (confirming `K = 8` eliminated the `K = 6` rounding bias).
- Deployed deletion control (`G3`): `32 / 32` seeds satisfied exact `0 -> 0` self-maintenance stillness and exact chance Brier `0.7500`.
- Independent JSONL trace audit: `40 / 40` files across `7300, 7307, 7315, 7331` x 10 arms passed normalized-LF SHA-256 verification and exact LQ / whole / end Brier recomputation within `1e-12`.
- Fresh-instance replay without retraining: `40 / 40` arm evaluations reproduced identical `trace_sha256` and exact floating-point Brier metrics from saved `acquired_<seed>.npz` checkpoints.

---

## Honest Accounting of the 9 Non-Passing Seeds

Transparency requires documenting all 9 seeds that failed at least one of the 9 simultaneous criteria:

- Five seeds (`7311, 7313, 7315, 7322, 7330`) experienced a vulnerable cognitive MSB flip during the 4,608-tick assay (`pressure_lq = 0.8765` to `1.2011`), reflecting real substrate vulnerability near the critical non-saturated budget `B = 230`. Notice that even across all 32 seeds including these 5 outliers, `pressure` maintained the lowest mean Brier (`0.6714`) of every vulnerable arm.
- Two seeds (`7309, 7317`) stayed completely intact (`pressure_lq = 0.5892, 0.6396`) and missed only a single rival by `0.0030` (`7309: pr 0.5892 vs fa 0.5862`) or `0.0027` (`7317: pr 0.6396 vs fx 0.6369`).
- Two seeds (`7305, 7312`) beat every rival cleanly (`7305: 0.7033 < fx 0.8246 < fa 0.8580 < ob 1.0207 < i5 1.2667`; `7312: 0.6414 < fa 0.6759 < fx 0.6822 < ob 1.0657 < i5 1.4091`) and missed only the dual yoked `R`-cascade gate (`7305` passed `SIy` by `+0.4635` while `t_int_yoked` degraded; `7312` had `sham_int_yoked` itself suffer a vulnerable flip).

---

## Epistemic Boundary and Next Gate

Gate H3 v1.1 establishes operational `O3` cognitive organizational closure (`N1 + N2 + N3 + N5`): a single vulnerable `3,015`-trace substrate with zero protected weights learns ordinary `W1` joint latent structure (`N2`), endogenously routes scarce maintenance writes from that live vulnerable representation without hazard-label supervision (`N3`), persists its own cognitive and repair machinery over time (`N1`), suffers catastrophic collapse when its vulnerable `R_maint` writes are intercepted vs yoked controls, collapses when its semantic content is inverted under identical write statistics (`I5`), and outperforms fixed, reflex, and factorized rivals across untouched confirmatory seeds (`23 / 32`, `40 / 40` audited and replayed).

Four of the five ACO properties (`N1, N2, N3, N5`) are now certified. Achieving full `N1-N5` requires Gate H4 ([C4_N4_EVALUATION_PROTOCOL_v1.md](./C4_N4_EVALUATION_PROTOCOL_v1.md)): dissociable second-order internal evaluation (`N4 / C4`), which remains strictly unfrozen pending explicit human sign-off on the mandatory Constitution v3 first-C4 human gate and precautionary moral-relevance review.
