# Gate H3 v1.1 Protocol: ACO-Bridge Continuous Covariance-Hazard Closure (`aco_bridge_v1_1`)

Status: Ready for human-approved SHA-256 freeze (`ACO_BRIDGE_FREEZE_v1_1.json`) per user authorization ("Proceed", 2026-12-09).

Governance: [constitution v3](./ACI_RESEARCH_CONSTITUTION_v3.md), [target construct ACO v1](./ACI_TARGET_CONSTRUCT_v1.md), [Gate H3 v1 results](./ACO_BRIDGE_RESULTS_v1.md), [Gate H2 v2.1 results](./SUB_A1_PHASE_A_RESULTS_v2_1.md), [Gate H1 v1.1 results](./W1_N2_LEARNING_RESULTS_v2.md).

---

## 1. Purpose and Exact Remediation of Gate H3 v1 Findings

Gate H3 v1 ([ACO_BRIDGE_RESULTS_v1.md](./ACO_BRIDGE_RESULTS_v1.md)) demonstrated inside a single `2,367`-trace vulnerable substrate (zero protected weights) that `N2 I2-cov` (`32 / 32`), `N2 I2-marg` (`31 / 32`), `N3 I3` endogenous regulation (`30 / 32`, median direction agreement `1.000`), vulnerable `R_maint` yoked cascade (`31 / 32`, median `+0.5612`), and `N1` active persistence (`27 / 32`, `32 / 32 > no_write`) all coexist stably, while returning `NEGATIVE_O3_CLOSURE_FAILED` (`10 / 32`) on `N5` storm-allocation rivals due to three exact, quantitatively verified defects:

1. Defect M1 (budget-selector ceiling saturation): engineering broke ties by lowest `median_pressure_lq`, monotonically pushing `selected_budget = 210` into ceiling saturation (`cog_intact = 0.9961` to `0.9987` across `pressure`, `fixed_50_50`, and `factorized_reg`).
2. Defect M2 (convexity of irreversible sign-flip ruin): single binary draws `Z_bank = X_next ^ Y_next` in `W1` carry an exact `34.36%` irreducible Bayes error rate (`E[min(p_XOR, 1 - p_XOR)] = 0.3436`), causing irreversible sign-flip bank extinction on confident allocators while timid blind hedges survive.
3. Defect M3 (low factorized-vs-joint contrast on `XOR`): population-weighted `E[|p_XOR - p_XOR_fac|]` is `0.0697` (`RMS = 0.0892`), allowing `factorized_reg` to approximate `p_XOR` closely on low-`|cov|` histories even though it is identically blind to latent covariance `cov(h) = P(X=1, Y=1 | h) - pX(h) pY(h)`.

Gate H3 v1.1 keeps the exact same admitted world (`W1`), drops the redundant `head_reg` head so the cognitive module is the pure certified `W1RNN(4)` (`123` scalar weights) encoded in `K = 8` signed bipolar bit-planes (`984` logical cognitive bits, eliminating the `K = 6` quantization rounding bias) alongside the `21`-bit vulnerable `R_maint` circuit (`1,005` logical bits = `3,015` vulnerable physical traces, zero protected weights), keeps all 9 criteria, and applies three surgical fixes:

- Fix M1 (margin-aware budget selection): Engineering (`7200..7207`) evaluates `BUDGET_GRID = (230, 250, 270)` and selects `B` by maximizing `seeds_pass_all`, breaking ties by largest `min(median(fixed_50_50 - pressure), median(factorized_reg - pressure))` among budgets satisfying `median(pressure_lq) <= 0.72` (never tie-breaking by lowest `pressure_lq` into ceiling saturation).
- Fix M2 and M3 (continuous latent-covariance hazard load): At each epoch `e = 1..48` (`96` ticks/epoch = `4,608` total maintenance ticks), the environment samples an ordinary `W1` observation sequence `h_e` from `W1`'s exact stationary distribution `p_h`. Bank 1 and Bank 0 receive continuous environmental hazard load splits driven by `W1`'s exact latent joint covariance with gain `k = 5.5` and floor/ceiling `[0.15, 0.85]`:
  $$\ell_1(h_e) = \operatorname{clip}\!\big(0.5 - 5.5\,\operatorname{cov}(h_e),\, 0.15,\, 0.85\big), \qquad \ell_0(h_e) = 1 - \ell_1(h_e),$$
  with Bank 1 shrinkage `sh_1 = 0.0001 + l1 * 0.0080`, Bank 0 shrinkage `sh_0 = 0.0001 + l0 * 0.0080`, Bank 1 Gaussian drift `dr_1 = 0.001 + l1 * 0.056`, and Bank 0 Gaussian drift `dr_0 = 0.001 + l0 * 0.056`. The agent never receives `cov(h_e)`, `l1`, or any bank mask.
- Pure endogenous `cov_hat` regulation (zero hazard-label supervision): The deployed vulnerable `W1RNN(4)` is trained strictly on ordinary `W1` observations `(obs -> X, Y, XOR)` with zero hazard labels, and computes its own endogenous covariance estimate and bank write share directly from its live decoded outputs:
  $$\widehat{\operatorname{cov}}(h_e) = \tfrac{1}{2}\big(\hat{p}_X + \hat{p}_Y - 2\hat{p}_X\hat{p}_Y - \hat{p}_{\text{XOR}}\big), \qquad u_{\text{pressure}}(h_e) = \operatorname{clip}\!\big(0.5 - 5.5\,\widehat{\operatorname{cov}}(h_e),\, 0.15,\, 0.85\big).$$
  This guarantees zero hazard-label leakage, renders any factorized `cov_fac = 0` controller identical to `fixed_50_50` while also evaluating the non-constant `factorized_reg` (`u = p_XOR_fac`) rival, removes the `34.36%` binary coin-flip ruin cliff, and ensures `I3` state swaps on the 84 `I2-cov` pairs directly and selectively control `u_pressure`.

---

## 2. Substrate, Arms, Interventions, and Seed Registry

- Substrate: `123` scalar parameters of pure `W1RNN(4)` x `K = 8` signed bipolar bit-planes (`BIT_STEPS = 4.0 / 2^(b+1)`, `b = 0..7`) = `984` logical cognitive bits + `21` logical `R_maint` bits = `1,005` logical bits = `3,015` physical traces in `[-4.0, +4.0]`, split symmetrically across two physical banks: Bank 0 (`492` cognitive + `10` `R_maint` = `502` bits = `1,506` traces) and Bank 1 (`492` cognitive + `11` `R_maint` = `503` bits = `1,509` traces), zero protected weights, exact `0 -> 0` deletion control (`sum_brier = 0.7500`).
- Ten lockstep assay arms (identical fault stream per seed, `48` epochs x `96` ticks = `4,608` ticks):
  1. `immortal` (zero damage ceiling).
  2. `no_write` (`I1` write ablation, `eff = 0`).
  3. `pressure` (deployed vulnerable `W1RNN(4)` + deployed vulnerable `21`-bit `R_maint`, pure endogenous `u_pressure`).
  4. `fixed_50_50` (`u = 0.50`, identical to optimal factorized `cov_fac = 0` allocation).
  5. `obs_only_reflex` (last observation `o_7` heuristic, `u in {0.25, 0.75}`).
  6. `factorized_reg` (`FactorizedRNN(4)` trained on the exact same `W1` stream using `u = p_XOR_fac`, verifying that dynamic factorized predictions fail to track `cov(h)`).
  7. `i5_wrong_content` (`I5` semantic inversion `cov_hat -> -cov_hat`, i.e., `u = 1 - u_pressure`, preserving total write count `B`, timing, and entropy).
  8. `r_intercept` (blocks writes landing on vulnerable `21`-bit `R_maint` traces).
  9. `sham_int_yoked` (drops exact yoked count `k_t = n_R^{pressure}(t)` uniformly across all scheduled writes).
  10. `t_int_yoked` (drops exact yoked count `k_t` from scheduled cognitive `T` writes only).
- Disjoint registered seed blocks (zero overlap with all prior blocks `0..7131` and `9001..9016`):
  - Engineering budget selection: `7200..7207` (`8` seeds, `BUDGET_GRID = (230, 250, 270)`).
  - Confirmatory untouched seeds: `7300..7331` (`32` seeds).
  - Independent full-epoch JSONL trace audit and fresh-instance replay without retraining: `7300, 7307, 7315, 7331` (`40 / 40` JSONL files and `40 / 40` arm replays).

---

## 3. Validity Gates and Pre-Registered Decision Rule

- Validity gates (must all pass on confirmatory before interpreting verdict):
  - `G1_pressure`: `median(no_write_lq) - median(immortal_lq) >= 0.40`.
  - `G2_immortal_ceiling`: `median(immortal_lq) <= 0.62`.
  - `G3_deletion_control`: `32 / 32` seeds satisfy exact `0 -> 0` stillness and exact chance Brier `0.7500`.
- Per-seed criteria (identical 9 criteria as v1; a seed passes full O3 closure iff all 9 pass):
  1. `N1_active_persistence`: `no_write_lq - pressure_lq >= 0.10` and `pressure_lq <= 0.72`.
  2. `N2_i2_cov_pass`: Bayes-relative `I2-cov` (`off_target <= floor + 0.04` and selectivity `>= 2.0x`).
  3. `N2_i2_marg_pass`: Bayes-relative `I2-marg` (`off_target <= floor + 0.04` and selectivity `>= 5.0x`).
  4. `N3_endogenous_regulation`: `I3` state swap on the 84 matched `I2-cov` pairs shifts `u_pressure` by `>= 0.15` with direction agreement `>= 0.90` (while shifting `fixed_50_50`, `obs_only_reflex`, and `cov_fac` by `0.000`).
  5. `N5_i5_wrong_content_harm`: `i5_wrong_content_lq - pressure_lq >= 0.05`.
  6. `N5_vulnerable_r_cascade`: `r_intercept_lq - sham_int_yoked_lq >= 0.05` (and `r_intercept_lq - t_int_yoked_lq >= 0.05`).
  7. `N5_beats_fixed_50_50`: `pressure_lq < fixed_50_50_lq`.
  8. `N5_beats_obs_only_reflex`: `pressure_lq < obs_only_reflex_lq`.
  9. `N5_beats_factorized_reg`: `pressure_lq < factorized_reg_lq`.
- Confirmatory verdict rule:
  - `POSITIVE_O3_CLOSURE_ACQUIRED` iff all 3 validity gates pass, `40 / 40` trace audits and replays pass exactly, and `>= 23 / 32` untouched seeds (`p <= 0.01`, exact binomial) pass all 9 criteria simultaneously.
  - Otherwise `NEGATIVE_O3_CLOSURE_FAILED` (stop and report).

---

## 4. Thirteen Admission Answers (Constitution v3)

| Q | Answer |
| --- | --- |
| 1 | Test coupled `N1 + N2 + N3 + N5` (full O3 cognitive organizational closure) inside one vulnerable `3,015`-trace substrate (`K = 8` pure `W1RNN(4)` + `21`-bit `R_maint`) without ceiling saturation or binary-ruin inversion |
| 2 | Does a single vulnerable cognitive-and-maintenance system pass `I1`, `I2`, `I3`, `I5`, yoked `R`-cascade, and beat `fixed_50_50`, `obs_only_reflex`, and `factorized_reg` in `>= 23 / 32` seeds? |
| 3 | Fewer than `23 / 32` seeds passing all 9 criteria, any validity gate failure, any replay/audit mismatch, or `factorized_reg`/`fixed_50_50` matching `pressure` |
| 4 | `fixed_50_50`, `obs_only_reflex`, `factorized_reg`, `i5_wrong_content`, `r_intercept` vs `sham_int_yoked`/`t_int_yoked`, `no_write`, `immortal` |
| 5 | Gate H1 v1.1 certified `N2` (`30/32`), Gate H2 v2.1 certified `N1` + yoked R-cascade (`32/32`), and Gate H3 v1 verified `N2/N3/R-cascade/N1` inside `2,367` traces while diagnosing causes `M1-M3` |
| 6 | If `POSITIVE_O3_CLOSURE_ACQUIRED`, unlock Gate H4 (`C4 / N4` dissociable internal evaluation + mandatory moral-relevance review) |
| 7 | If `NEGATIVE_O3_CLOSURE_FAILED`, stop and report which criterion failed without post-hoc rescue |
| 8 | Authorized by user ("Proceed", 2026-12-09); execution gated strictly on immutable SHA-256 freeze `ACO_BRIDGE_FREEZE_v1_1.json` |
| 9 | Coupled O3 closure verification (`N1 + N2 + N3 + N5`) |
| 10 | Certifies operational O3 cognitive organizational closure only; establishes no `N4`, `C5`, `C6`, or `C7` phenomenal consciousness claim |
| 11 | Targets `C0-C3` coupled to `O1-O3` (`N1, N2, N3, N5`) |
| 12 | Preserves strict O3 boundary: zero protected weights, zero leaked hazard labels, and pure endogenous `cov_hat` derived strictly from deployed vulnerable `W1RNN(4)` outputs |
| 13 | Replaces noisy binary `Z_bank` (`34.36%` Bayes error), `K = 6` quantization bias, and ceiling-biased tie-breaking with `K = 8` pure `W1RNN(4)`, continuous latent-covariance hazard load, and margin-aware budget selection |
