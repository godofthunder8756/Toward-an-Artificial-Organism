# W1 N2 multi-specialist learning protocol v1 (DRAFT)

2026-12-08. **DRAFT. NOT FROZEN. NO NEURAL TRAINING IS AUTHORIZED (HUMAN GATE H1).**
Card class: **confirmatory design draft** (C-axis C2/C3 -> ACO property N2).
Follows certified world admission in [W1_ADMISSION_RESULTS_v1.md](W1_ADMISSION_RESULTS_v1.md)
and [W1_ADMISSION_CERTIFICATE_v1.json](W1_ADMISSION_CERTIFICATE_v1.json).

## 1. Question

> Trained ONLY from permitted observation and terminal outcome experience in the
> admitted W1 two-stream world (with zero access to latent `(X, Y)` during
> rollouts and zero supplied transition parameters), does a minimal recurrent
> neural state acquire joint predictive content consumed flexibly by three
> distinct specialists (`X`, `Y`, and `XOR(X, Y)`), beating factorized-marginal
> and current-only rivals while approaching the exact `(pX, pY, cov)` sufficient
> statistic, and passing selective representation-level interventions (`I2`)?

## 2. Candidate and strong rivals (matched experience and compute)

Every learned model receives ONLY the length-8 binary observation sequence
`(o_0, ..., o_7)` and is trained by proper Brier/BCE loss on sampled terminal
outcomes `(X_7, Y_7, XOR(X_7, Y_7))` (no latent state, no transition parameters):

* Candidate (minimal ordinary recurrent estimator `W1-RNN`): small GRU
  (`hidden_dim in {4, 8}`, selected on engineering seeds `5000..5007` only)
  feeding three separate linear/1-hidden specialist readout heads (`S_X`, `S_Y`,
  `S_XOR`). Not a workspace novelty claim: per Constitution v3, an ordinary
  sufficient-state recurrent mechanism is the target C2/C3 anchor.
* R1 (`factorized_rnn`): two separate stream-isolated GRUs (one reading X
  observations, one reading Y observations, no cross-stream recurrent state),
  producing `pX`, `pY` and factorized `pXOR = pX + pY - 2 pX pY`.
* R2 (`current_only`): memoryless MLP reading only `o_7`.
* R3 (`direct_history_empirical`): empirical frequency lookup table over all
  256 length-8 histories estimated from the exact same finite training sample.
* EXTERNAL analytical ceilings: exact `bayes_joint` (`0.582388`),
  `factorized_query` (`0.590342`), `factorized_filter` (`0.609257`), and
  `current_only` (`0.660000`) from
  [W1_ADMISSION_CERTIFICATE_v1.json](W1_ADMISSION_CERTIFICATE_v1.json).

## 3. Prospective endpoints and N2 interventions (`I2`)

Evaluated on the exact population law over all 256 histories (`0` sampling
noise at evaluation) across `32` independent seeds (`5100..5131`, requiring
`>= 23/32` seeds; exact two-sided binomial reference `0.02006`):

1. Competence and joint-state margin: `W1-RNN` beats `factorized_query` on
   exact population `XOR` Brier risk (`XOR_risk < 0.222908 - 0.003 = 0.219908`)
   AND sits within `0.005` of exact Bayes sum risk (`sum_risk <= 0.587388`).
2. N2 multi-specialist selective intervention (`I2`): swap the latent state
   `h_7` between paired histories `(h_a, h_b)` that share the SAME final
   observation `o_7` and near-matched `pX, pY` (within `0.05`) but opposite-sign
   covariance (`cov_a * cov_b < 0`, `|pXOR_a - pXOR_b| >= 0.15`), and separately
   between histories matched on `pXOR` with differing `pX` or `pY`. Credit N2
   only if:
   * swapping `h_7` on covariance-contrasting pairs shifts `S_XOR` by `>= 0.10`
     while shifting `S_X` and `S_Y` by `<= 0.05`;
   * swapping `h_7` on marginal-contrasting pairs shifts `S_X`/`S_Y` by `>= 0.15`
     while shifting `S_XOR` by `<= 0.05`;
   * matched linear/MLP readouts confirm `h_7` carries `(pX, pY, cov)` linearly
     without copying raw history lookup (`R3` comparison at matched sample size).

## 4. Go/no-go disposition

* PASS (`>= 23/32`): establishes competent acquired `N2` first-order
  multi-consumer latent cognition on W1, licensing Phase 3 (`ACO-Bridge`:
  coupling W1 latent state into a vulnerable self-maintaining substrate for
  `N1 + N2 + N3 + N5`).
* FAIL: separates W1 Q-EXIST (already proved) from Q-LEARN; do not append
  higher-order C4/C5 or workspace machinery until first-order acquisition works.

## 5. Thirteen admission answers (constitution v3)

| Q | Answer |
| --- | --- |
| 1 | C2/C3 foundation for ACO property N2: acquired multi-specialist consumption of joint predictive content |
| 2 | Can an ordinary small RNN learn W1's `(pX, pY, cov)` structure from permitted experience and pass selective N2 interventions `I2`? |
| 3 | Failure to beat `factorized_query` on XOR Brier or failure of two-way selective `I2` dissociation in `>= 23/32` seeds |
| 4 | `factorized_rnn`, `current_only`, empirical 256-entry `direct_history` table, and exact `(pX, pY, cov)` oracle |
| 5 | W1 passed exact rational admission in [W1_ADMISSION_RESULTS_v1.md](W1_ADMISSION_RESULTS_v1.md); Phase III-B left acquired C2/C3 unestablished |
| 6 | Proceed to Gate H3 (`ACO-Bridge`: making W1's learned state vulnerable and causally coupled to maintenance) |
| 7 | Debug first-order learning/sample efficiency before adding any maintenance or metacognitive layer |
| 8 | Small CPU-only GRU (`4-8` units) on exact 256-history population evaluation; awaits Gate H1 approval |
| 9 | Substrate competence and causal N2 prerequisite |
| 10 | Competent acquired first-order multi-consumer state on W1; no workspace necessity, C4/C5, O3 closure, or consciousness claim |
| 11 | Addresses C2/C3 (N2); C4, C5, C6 remain unadmitted |
| 12 | O0 supplied neural weights during this stage; vulnerability enters at Phase 3 (`ACO-Bridge`) |
| 13 | Establishes whether a clean first-order C2/C3 substrate can be reliably acquired before coupling to O-axis maintenance |
