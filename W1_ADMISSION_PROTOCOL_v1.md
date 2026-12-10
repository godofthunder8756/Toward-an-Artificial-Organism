# W1 exact world-admission protocol v1

2026-12-08. Card class: **analytic**. Solver-free exact rational enumeration of
the two-stream binary world specified in
[ACI next-experiment decision package v1](ACI_NEXT_EXPERIMENT_DECISION_v1.md).
Zero neural training, zero gradient fitting, zero parameter sweep, and zero
edits to any historical artifact.

## 1. Question

> Does the fixed correlated two-stream binary world W1 require retaining joint
> first-order predictive information beyond a factorized marginal estimate, and
> does an ordinary three-scalar state `(pX, pY, cov)` exactly close under
> recursive updates and match the full four-state Bayes oracle?

## 2. Fixed world specification (frozen before enumeration)

* Latent state `(X, Y) in {0, 1}^2`, initialized uniformly (`1/4` each).
* Transitions between observations (`t = 0..6`): independent common flip
  `C ~ Bernoulli(1/5)`, private flips `Dx ~ Bernoulli(1/50)` and
  `Dy ~ Bernoulli(1/40)`, updating `X' = X xor C xor Dx`, `Y' = Y xor C xor Dy`.
* Observations (`t = 0..7`): eight alternating observations (`X` on even `t`,
  `Y` on odd `t`), each through independent `BSC(1/5)`. Observe at state `t`,
  then transition before `t + 1`; no transition after `t = 7` before terminal
  queries.
* Terminal queries: `X_7`, `Y_7`, and `XOR(X_7, Y_7)` scored by exact expected
  proper Brier loss.

## 3. Exact rivals

1. Full joint four-state Bayes filter (EXTERNAL oracle).
2. Query-time factorized projection (`cov := 0`, preserving exact `pX`, `pY`,
   forecasting `pXOR = pX + pY - 2 * pX * pY`) plus filter-time factorized
   diagnostic.
3. Marginals plus one covariance statistic `(pX, pY, cov)` with closed-form
   recursive updates (ordinary sufficient-state rival).
4. Current-observation-only Bayes filter (reading `o_7` only).
5. Direct-history lookup table over all `256` histories, charging `256` entries
   and exact rational numerator/denominator bit lengths.

## 4. Pre-registered admission signatures

All four must hold in exact `fractions.Fraction` arithmetic and pass independent
pure-integer replay ([replay.py](w1_world_v1/replay.py)):

* S1 (History): `current_only` exact Brier excess over full Bayes is strictly
  positive on `X`, `Y`, `XOR`, and their sum.
* S2 (Consequential joint information): `factorized_query` exact XOR Brier
  excess is `>= 1/1000` (with `0` excess on `X` and `Y`).
* S3 (Selective content consequence): zero-covariance substitution stays inside
  the legal 4-state probability simplex on all `256` histories, changes `XOR`
  forecast by `>= 1/20` on `>= 1/4` of total history probability mass, and
  leaves `X` and `Y` forecasts identically unchanged (`0` shift).
* S4 (Strong reduction and update closure): `(pX, pY, cov)` reproduces every
  exact step update and terminal forecast with `0` discrepancy.

## 5. Claim ceiling and thirteen admission answers (constitution v3)

Admission certifies ONLY that W1 has identifiable first-order history/correlation
consequences and an ordinary sufficient-state realization. It does NOT establish
learned acquisition, workspace necessity, universal 3-coordinate minimality,
C4/C5, organizational closure, or consciousness.

| Q | Answer |
| --- | --- |
| 1 | C2/C3 first-order prerequisite for ACO property N2 (multi-specialist consumption of joint predictive content) |
| 2 | Does fixed W1 satisfy S1-S4 in exact rational arithmetic while reducing cleanly to `(pX, pY, cov)`? |
| 3 | Failure of any of S1-S4, zero-probability histories, simplex violation, or replay mismatch |
| 4 | Ordinary three-scalar filter `(pX, pY, cov)`, factorized marginals, current-only filter, and 256-entry direct-history table |
| 5 | A6 closed UNRESOLVED; [ACI_NEXT_EXPERIMENT_DECISION_v1.md](ACI_NEXT_EXPERIMENT_DECISION_v1.md) recommends W1 world admission before any new learner |
| 6 | Draft a prospective W1 N2 learning protocol for separate human training approval |
| 7 | Reject W1 without post-hoc parameter tuning |
| 8 | Exact rational enumeration over 256 histories plus independent integer replay; zero training |
| 9 | Analytic first-order substrate validity |
| 10 | Exact world identifiability and sufficient-state reduction; zero learning, workspace, or consciousness claims |
| 11 | Prepares C2/C3 (N2); acquisition, C4, C5, C6 remain unsupported |
| 12 | O0 analytic world only; generator and filters are supplied |
| 13 | Confirms whether W1 is a mathematically valid benchmark for acquired multi-consumer joint state without requiring exotic workspace machinery |
