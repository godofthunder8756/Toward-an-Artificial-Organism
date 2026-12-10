# W1 N2 multi-specialist learning protocol v2 (Gate H1 v1.1)

2026-12-08. Additive successor to [W1 N2 learning protocol v1](W1_N2_LEARNING_PROTOCOL_v1.md)
on **fresh disjoint seeds** (`5200..5207` engineering, `5300..5331` confirmatory),
motivated by the exact Bayes-floor diagnosis in
[W1 N2 learning results v1](W1_N2_LEARNING_RESULTS_v1.md). Historical v1 files,
hashes, and the frozen v1 verdict (`NEGATIVE_N2_FAILED`) remain unchanged.

## 1. Exact prospective changes from v1

1. Bayes-relative `I2` off-target leakage bounds: on the frozen
   [W1 admission certificate](W1_ADMISSION_CERTIFICATE_v1.json) natural pairs,
   the exact Bayes oracle itself has off-target shift `0.037868` on the `84`
   `I2-cov` pairs and `0.024584` on the `3,748` `I2-marg` pairs (because pairs
   match marginals/XOR within `<= 0.05` rather than `0.00`). v2 replaces the
   uncalibrated absolute `<= 0.05` ceiling with Bayes-relative excess AND
   explicit selectivity ratios:
   * `I2-cov` (`84` pairs): `mean |dS_XOR| >= 0.10`,
     `mean max(|dS_X|, |dS_Y|) <= bayes_cov_xy_floor + 0.04` (`<= 0.077868`),
     AND selectivity `cov_xor_shift / cov_xy_shift >= 2.0`.
   * `I2-marg` (`3,748` pairs): `mean max(|dS_X|, |dS_Y|) >= 0.15`,
     `mean |dS_XOR| <= bayes_marg_xor_floor + 0.04` (`<= 0.064584`),
     AND selectivity `marg_xy_shift / marg_xor_shift >= 5.0`.
2. Training sample size: `N_train = 16,384` independent permitted W1 episodes
   per seed (matched across `W1-RNN`, `R1: factorized_rnn`, `R2: current_only`,
   and `R3: direct_history_empirical`).
3. Fresh disjoint seed sets: engineering `5200..5207` (`8` seeds), confirmatory
   `5300..5331` (`32` seeds), requiring `>= 23 / 32` seeds passing all 7
   criteria (exact two-sided binomial reference `0.02006`).

All 5 competence and rival criteria (`XOR < 0.219908`, `sum <= 0.587388`, beats
`R1` on XOR, beats `R2` on sum, beats `R3` on sum), exact 256-history population
evaluation, `.npz` checkpoint persistence, and independent replay without
retraining remain unchanged from v1.

## 2. Go/no-go disposition

* PASS (`>= 23 / 32`): certifies acquired ACO property **N2** (competent
  multi-specialist consumption of joint predictive state with selective two-way
  `I2` dissociation) on W1, satisfying the C-axis prerequisite for Gate H3
  (`ACO-Bridge`: `N1 + N2 + N3 + N5`).
* FAIL (`< 23 / 32`): keeps C-axis N2 unestablished and blocks `ACO-Bridge`.

## 3. Thirteen admission answers (constitution v3)

| Q | Answer |
| --- | --- |
| 1 | C2/C3 -> ACO property N2: acquired multi-specialist consumption of joint predictive state with selective `I2` dissociation |
| 2 | On fresh seeds with Bayes-relative `I2` bounds and `N_train = 16,384`, does `W1-RNN` pass all 5 competence/rival gates and both selective `I2` criteria in `>= 23/32` seeds? |
| 3 | Fewer than `23/32` confirmatory seeds passing all 7 criteria, or any replay failure |
| 4 | Stream-isolated `factorized_rnn` (`R1`), memoryless `current_only` (`R2`), matched-sample 256-entry empirical lookup (`R3`), and exact `(pX, pY, cov)` oracle |
| 5 | Gate H1 v1 passed all 5 risk/rival gates on `28/32` seeds and `I2` target shifts on `32/32`, failing only an uncalibrated `<= 0.05` off-target bound sitting `0.0121` above the Bayes oracle floor (`0.0379`) |
| 6 | Satisfies the C-axis N2 prerequisite for Gate H3 (`ACO-Bridge`) |
| 7 | Keeps N2 unestablished and investigates representation entanglement before `ACO-Bridge` |
| 8 | Small CPU-only GRU (`4-8` units) on exact 256-history population evaluation + exact replay |
| 9 | Substrate competence and causal N2 prerequisite |
| 10 | Competent acquired first-order multi-consumer latent state on W1; no workspace necessity, C4/C5, O3 closure, or consciousness claim |
| 11 | Addresses C2/C3 (N2); C4, C5, C6 remain unadmitted |
| 12 | O0 supplied neural weights during this stage; vulnerability couples at Gate H3 (`ACO-Bridge`) |
| 13 | Settles whether an ordinary 4-to-8-unit GRU satisfies strict two-way selective N2 dissociation on W1 when off-target leakage is calibrated to the exact Bayes floor |
