# W1 exact world-admission results v1

2026-12-08. **STATUS: `W1_ADMITTED_ORDINARY_SUFFICIENT_STATE_VERIFIED`.**
All four pre-registered rational admission signatures (`S1-S4`) passed with wide
headroom and bit-exact independent pure-integer replay. Zero neural training or
parameter tuning occurred.

## Provenance

* Frozen protocol and source: [W1_ADMISSION_PROTOCOL_v1.md](W1_ADMISSION_PROTOCOL_v1.md),
  [w1_world_v1/](w1_world_v1/), frozen in
  [W1_ADMISSION_FREEZE_v1.json](W1_ADMISSION_FREEZE_v1.json) (`SHA-256`:
  `e34d07ff5bf9615c084763ae2e979eac2b50903559338a1f85e1cc37182517bc`).
* Exact certificate: [W1_ADMISSION_CERTIFICATE_v1.json](W1_ADMISSION_CERTIFICATE_v1.json)
  (256 histories, exact Python `fractions.Fraction` strings and float summaries).
* Independent integer replay ([replay.py](w1_world_v1/replay.py)):
  `independent_integer_replay_exact: true`, `histories_verified: 256`,
  `grand_scale = 15,625,000,000,000,000,000,000,000,000,000,000`.
* Tests: `pytest w1_world_v1/test_w1.py` (`4 passed`).

## Exact rival Brier risks and excesses over full four-state Bayes

| Estimator / rival | X Brier | Y Brier | XOR Brier | Sum Brier | XOR excess | Sum excess | Cost / accounting |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `bayes_joint` (EXTERNAL oracle) | 0.212406 | 0.155028 | 0.214954 | 0.582388 | 0.000000 | 0.000000 | 3 independent simplex coords, known model |
| `marginal_cov` (`(pX, pY, cov)`) | 0.212406 | 0.155028 | 0.214954 | 0.582388 | **0.000000** | **0.000000** | 3 real/rational scalars, exact recursive closure |
| `factorized_query` (`cov := 0` at query) | 0.212406 | 0.155028 | 0.222908 | 0.590342 | **+0.007954** | +0.007954 | 2 marginals `(pX, pY)` projected at query |
| `factorized_filter` (projected every tick) | 0.218704 | 0.155861 | 0.234692 | 0.609257 | +0.019738 | +0.026870 | 2 marginals projected each step; loses cross-stream update |
| `current_only` (`o_7` only) | 0.250000 | 0.160000 | 0.250000 | 0.660000 | +0.035046 | +0.077612 | 1 binary observation, memoryless |
| `direct_history` (oracle table) | 0.212406 | 0.155028 | 0.214954 | 0.582388 | 0.000000 | 0.000000 | 256 entries x 3 targets (max 75-bit num / 81-bit den) |

## Pre-registered admission signatures

| Signature | Criterion | Observed exact result | Status |
| --- | --- | --- | --- |
| S1 (History) | `current_only` excess `> 0` on X, Y, XOR, sum | X `+0.037594`, Y `+0.004972`, XOR `+0.035046`, sum `+0.077612` | **PASS** |
| S2 (Consequential joint info) | `factorized_query` XOR excess `>= 1/1000` (`0.001`), X/Y `== 0` | XOR `+0.007954` (`7.95x` gate), X `0`, Y `0` | **PASS** |
| S3 (Selective zero-cov intervention) | Simplex legal; X/Y shift `== 0`; XOR shift `>= 1/20` on `>= 1/4` mass | Simplex legal `256/256`; max X/Y shift `0/1`; mass **`0.642566`** (`251002299462267335548039 / 390625000000000000000000`, `2.57x` gate); max XOR shift `0.259505` | **PASS** |
| S4 (Strong reduction & closure) | `(pX, pY, cov)` max step/forecast discrepancy `== 0` | `0/1` exact discrepancy across all 256 histories x 8 steps | **PASS** |

**Support and boundary qualification:** All `256` histories have strictly positive
probability summing to `1/1`. Reachable `|cov|` spans `[0.000236, 0.129753]`
with `reachable_zero_cov_mass = 0/1`, so zero-covariance substitution is legally
inside the 4-state simplex on every history and is explicitly labelled an
off-support clamping diagnostic rather than a naturally visited exact-zero state.

## What this establishes and what it licenses

* Established (analytic): W1 is a mathematically certified, non-trivial
  first-order benchmark for multi-consumer joint predictive state (`X`, `Y`,
  `XOR(X, Y)`). An ordinary three-scalar sufficient state `(pX, pY, cov)` is
  exact and sufficient, defeating any claim that exotic workspace machinery is
  required for W1 integration.
* NOT established: learned acquisition from permitted observation/outcome
  experience (Q-LEARN), universal 3-coordinate minimality, C4/C5, organizational
  closure, or consciousness.
* Licensed next step: drafting the prospective
  [W1 N2 learning protocol v1](W1_N2_LEARNING_PROTOCOL_v1.md) for separate
  human authorization (Gate H1) before any neural training occurs.
