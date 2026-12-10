# SUB-A2 analytic admission check v1: zero-shrinkage burst and sign-flip physics

2026-12-08. **Analytic card: `ADMISSION_STOP_REDUCED_TO_DAMAGE_PROPORTIONAL_REPAIR`.**
Solver-free queueing/overhead analysis plus deterministic fixture-seed tests
(`9001..9008` only). Zero neural training, zero registered-seed runs, and zero
edits to frozen SUB-A0 or SUB-A1 artifacts.

Context: [SUB-A1 calibration results v1](SUB_A1_CAL_RESULTS_v1.md) showed that
under linear shrinkage (`v -> (1 - k * mu) * v`), bank-blind
`witness_disagree_prop_vuln` (`A ~ 0`) beat `witness_priority` (`A ~ +0.25`) on
`21/32` seeds because holding `|v_R| > |v_T|` paid a continuous linear-shrinkage
tax. Option 1b proposed checking whether removing linear shrinkage (`k_shrink = 0`,
zero maintenance cost for intact traces at `+/- M`) makes `R`-priority beat
bank-blind damage-proportional repair.

## 1. Exact queueing and self-indexing overhead analysis

Removing linear shrinkage (`k_shrink = 0`) eliminates the continuous steady-state
shrinkage tax: an intact trace at `+/- 4.0` has `err = 0` and consumes zero
writes. Yet three structural mechanisms still prevent `R`-priority (`A > 0.10`)
from beating matched-vulnerability `DISAGREE_PROP_VULN` (`A ~ 0`) on a symmetric
sign-coded substrate:

1. Pure erasure (`v -> 0`) collapses in one write: moving an erased trace
   from `0` to `+0.05` restores its sign immediately in a single bounded step,
   so even `FIXED` round-robin hits `1.000` (`0` advantage for `R`-priority).
2. Regional burst sign flips (`v -> -v`) create same-tick unrepairable double
   hits: when two replicas of a triplet share one of 8 physical regions, a
   regional burst flips both simultaneously (`EXT_BISTABLE` ceiling drops to
   `0.84-0.91`), defeating any allocator.
3. Under i.i.d. von Neumann component sign flips (`v -> -v`, clean live
   discrepancy `err = relu(|maj - x0| - 0.01)` so intact peers score `0`),
   two deeper reductions still favor bank-blind `DISAGREE_PROP_VULN`:
   * Urgency-queue parity: under `score = |maj - x0|`, every newly flipped
     trace (`err = 2.0`, wrong side of zero) in BOTH `R` and `T` automatically
     preempts every half-repaired safe trace (`err < 1.0`, right side of zero).
     Crossing zero takes `80` writes instead of `160` full-saturation writes, so
     bank-blind `DPv` reaches the physical crossing-time survival ceiling
     (`r ~ 0.95`) without bank labels, whereas `R`-priority spends budget
     finishing already-safe `R` traces (`+0.5 -> +4.0`) ahead of newly flipped
     `T` traces sitting on the wrong side of zero.
   * Self-indexing overhead paradox: by Result B (Exchangeability
     Obstruction) and Result C (Shannon Self-Indexing Bound) of
     [SUB_A1_ANALYTIC_CHECK_v1.md](SUB_A1_ANALYTIC_CHECK_v1.md), a label-free
     `R`-prioritizing circuit must store explicit routing bits (`p_mod`: `20`
     logical bits = `60` traces) inside `R` and protect them under damage,
     whereas bank-blind `DISAGREE_PROP_VULN` needs zero routing bits and devotes
     that write flux directly to `T`.

## 2. Deterministic fixture-seed summary (`seeds 9001..9008`, NOT confirmatory)

Clean-discrepancy zero-shrinkage i.i.d. von Neumann sign-inversion faults
(`rate = 0.00015`, `H = 4096`, `NO_WRITE = 0.727`, `EXT_BISTABLE = 0.877..0.961`,
[sub_a2_v1/witness.py](sub_a2_v1/witness.py)):

| Budget `B` | NW | EXT | `WP` med (mean, `r`, `A`) | `DPv` med (mean, `r`, `A`) | `DPe` med | `FX` med | `WP` vs `DPv` (W/T/L) | Yoked casc |
| ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |
| 8 | 0.727 | 0.877 | 0.723 (0.719, 0.94, +0.470) | **0.738** (0.738, 0.77, -0.142) | 0.723 | 0.727 | 1 / 2 / 5 | +0.000 |
| 12 | 0.727 | 0.959 | 0.803 (0.801, 0.93, +0.335) | **0.803** (0.817, 0.84, -0.050) | 0.811 | 0.727 | 3 / 0 / 5 | -0.003 |
| 16 | 0.727 | 0.961 | 0.873 (0.874, 0.95, +0.201) | **0.932** (0.913, 0.95, -0.066) | 0.926 | 0.727 | 1 / 0 / 7 | +0.034 |
| 20 | 0.727 | 0.961 | 0.916 (0.905, 0.95, +0.102) | **0.938** (0.909, 0.94, -0.047) | 0.920 | 0.727 | 2 / 4 / 2 | +0.096 |

Additional zero-shrinkage checks on `9001..9008`:

* Pure regional erasure (`ep = 0.05, ef = 0.25, H = 1024, B = 64`): `WP = 0.990`,
  `DPv = 0.992`, `FX = 1.000` (`W/L = 0/4`).
* Regional sign-inversion shocks (`ep = 0.0125, ff = 0.17, H = 2048, B = 24`):
  `WP = 0.781`, `DPv = 0.787`, `EXT = 0.895` (`W/T/L = 2/3/3`).

## 3. Disposition: formal closure of symmetric dependence-priority search

**STOP: do NOT draft or run `A2-cal`.** Across BOTH linear-shrinkage
([SUB_A1_CAL_RESULTS_v1.md](SUB_A1_CAL_RESULTS_v1.md), `21/32` seeds) AND three
zero-shrinkage burst/erasure/Poisson-flip fault classes (this card), bank-blind
damage-proportional repair (`DISAGREE_PROP_VULN`, `A ~ 0`) consistently matches
or outperforms module-level `R`-priority (`A > 0.10`) on a symmetric sign-coded
substrate.

This closes the symmetric-substrate dependence-priority question cleanly under
Constitution v3's reduction discipline and directly licenses advancing the O-axis
on the **minimum surviving vulnerable self-maintenance mechanism** (Phase A:
[SUB_A1_PHASE_A_PROTOCOL_v1.md](SUB_A1_PHASE_A_PROTOCOL_v1.md)), without
claiming dependence-priority superiority.

## 4. Thirteen admission answers (constitution v3)

| Q | Answer |
| --- | --- |
| 1 | O-axis C0/C1 prerequisite: does removing linear shrinkage rescue instrumental `R`-priority over bank-blind repair? |
| 2 | Under zero-shrinkage erasure or sign-flip faults, does `witness_priority` (`A > 0.10`) beat `DISAGREE_PROP_VULN` on median and mean accuracy? |
| 3 | `DISAGREE_PROP_VULN` matching or beating `witness_priority` across all tested zero-shrinkage fault classes and budgets (occurred) |
| 4 | Matched-vulnerability `DISAGREE_PROP_VULN`, external `DISAGREE_PROP_EXT`, and `FIXED` |
| 5 | [SUB_A1_CAL_RESULTS_v1.md](SUB_A1_CAL_RESULTS_v1.md) failed G5 under linear shrinkage and recommended Option 1b to test zero-shrinkage physics before any new calibration |
| 6 | Would have drafted `A2-cal` (did not trigger) |
| 7 | Formally close symmetric-substrate dependence-priority and concentrate O-axis on Phase A ordinary vulnerable self-maintenance (triggered) |
| 8 | Analytic queueing/overhead proof plus fixture-seed tests (`sub_a2_v1/test_a2.py`); zero training |
| 9 | Analytic reduction and substrate-validity check |
| 10 | Closes dependence-priority on symmetric sign-coded substrates under both linear-shrinkage and zero-shrinkage erasure/flip laws; does not rule out asymmetric substrates or non-stationary multi-lifetime survival |
| 11 | C0/C1 prerequisite only; Q-LEARN remains open for Phase A |
| 12 | O1/O2-related circuit maintenance; arithmetic, `[-4, +4]` clamp, 3-replica readout, and permuted modules supplied |
| 13 | Refuted the hypothesis that removing linear shrinkage alone makes `R`-priority beat bank-blind repair; revealed urgency-queue parity and the self-indexing overhead paradox |
