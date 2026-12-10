# SUB-A1 supplied-substrate boundary v1

2026-12-08. **DRAFT PROPOSAL PENDING HUMAN APPROVAL.** Additive successor to the
frozen [SUB-A0 substrate boundary v1](SUB_A0_SUBSTRATE_BOUNDARY_v1.md), implementing
Option 2 recommended in [SUB-A0 calibration results v2](SUB_A0_CAL_RESULTS_v2.md).
Historical SUB-A0 files, freezes, results, errata, Phase III-B verdict B, and A6
UNRESOLVED remain unchanged. This boundary authorizes no calibration execution,
training, or final run.

## 1. Reason for substrate revision

Two findings from the SUB-A0 lineage motivate revising the substrate before any
further candidate training:

* The [R-repairability analytic check](SUB_A0_R_REPAIRABILITY_CHECK_v1.md) proved
  that real-valued performing magnitudes are not identifiable from live state under
  common-mode shrinkage. Any A0 re-test with real-valued R weights is predicted to
  fail by substrate decay rather than by allocation.
* [Engineering errata v2](SUB_A0_ENGINEERING_ERRATA_v2.md) (E4) disclosed a 16x
  initial magnitude disparity between acquired task coefficients (4.449) and
  performing weights (~0.278) under a shared absolute fault scale.
* The [SUB-A1 analytic check](SUB_A1_ANALYTIC_CHECK_v1.md) additionally proves that
  making R bistable inside A0's coordinate-wise triplet-only updater would create
  an exact exchangeability obstruction (`E[A] = E[D] = 0` while R is intact), and
  that per-triplet random self-indexing violates the Shannon bound whenever
  `N_R < 3.40 * N_T`.

SUB-A1 removes both substrate obstructions by placing T and R on an identical
sign-coded bistable storage law with permuted functional-module wiring.

## 2. Supplied physics

The host provides only generic, content-blind execution primitives declared in
advance and identical across all banks and matched rivals:

* Generic arithmetic (`+`, `-`, `*`, matrix multiplication), fixed nonlinearities
  (`tanh`, `relu`, `abs`, `sign`), scalar comparison, indexing, clock, and random
  draws.
* Uniform bounded analog storage domain `v in [-M, +M]` with declared physics-set
  bound `M = 4.0`, applied uniformly during damage dynamics and writes.
* Uniform 3-replica sign-of-mean readout `sign(mean(v_1, v_2, v_3))` (returning
  `0` when the mean is `0`) for every learned logical bit in both T and R.
* Uniform write primitive accepting a live-computed delta and top-B selection mask
  with step bound `|delta| <= 0.05`, write budget `B` per tick (calibrated before
  candidate runs), and domain clamping to `[-M, +M]` on written coordinates only.
* Fixed uniform activation gains (`DELTA_INPUT_GAIN = 2.0`, `DELTA_OUTPUT_GAIN = 4.0`,
  `PRIORITY_BONUS_GAIN = 0.5`) that carry zero learned or bank-specific content.
* Uniform per-destination random permutation across the 8 physical damage regions
  (guaranteeing identical marginal fault exposure for T and R) and uniform random
  permutation of functional module IDs across all `G = 20` modules of 16 logical
  bits each (`16` task cue-row modules and `4` performing modules). Module IDs
  carry no R/T bank label.

The write primitive never chooses targets, computes repair values, compares live
values against originals, privileges performing circuitry, or consults labels.

## 3. Performing machinery

Every learned parameter participating in computing repair updates (`delta`) or
allocation priorities (`score`) is performing machinery R and must reside inside
the vulnerable, self-writable storage domain at initial magnitude `M = 4.0`:

* Total learned logical bits: `320` (`256` task bits in T, `64` performing bits
  in R), stored as `3` live traces each (`960` physical destinations: `768` T
  and `192` R). Zero unused padding bits exist.
* The 64 logical R bits comprise all delta-head weights (`18` bits for 9 ternary
  entries of `W_d1`, `3` binary bits for `w_d2`), all damage-sensor weights (`18`
  bits for 9 ternary entries of `W_s1`, `3` binary bits for `w_s2`, `1` binary
  bias bit `b_one`), all `20` binary permuted-module priority bits (`p_mod`), and
  `1` binary priority-gate bit (`b_gain`).
* Ternary weights `{-1, 0, +1}` are decoded uniformly as `(b_a + b_b) / 2` from
  pairs of ordinary 3-replica sign bits. No weight holds a continuous magnitude.
* The runtime wiring object passed to `propose` (`ProposeWiring` in
  [model.py](sub_a1_v1/model.py)) omits `repair_mask` and evaluator labels by
  type definition.
* Complete deletion of live state (`values == 0`) yields `decode_r == 0`,
  `delta == 0`, and `score == 0`, so zero state remains strictly zero forever.
* External repairers (`ext_bistable`) and external-allocator references
  (`disagree_prop_ext`) are explicitly labelled EXTERNAL and never count as
  endogenous performing repair.

## 4. Content, development, and evaluator separation

* Initial task bits T are acquired from declared fair random cue/output bits and
  deployed at exact `+/- M`. In any future approved learning run, performing bits
  R must also be binarized to exact `+/- M` at assay entry, discarding all outer
  optimizer state and pre-sign continuous logits.
* Once an assay begins, no clean checkpoint, target array, teacher cache, label,
  or answer-bearing feedback is accessible to the updater.
* True damage events, `repair_mask`, `module_perm`, intact counterfactual states,
  and task labels belong exclusively to the read-only evaluator.
* No learned bit may be reclassified as supplied physics after observing failure.

## 5. Claim ceiling and immutability

Generic arithmetic, uniform storage saturation `[-M, +M]`, 3-replica wiring, and
permuted module grouping remain supplied physics. Nothing in SUB-A1 can establish
hardware independence, spontaneous non-instrumental values, unqualified production
closure, or phenomenal consciousness.

After human review and SHA-256 recording in a freeze record, this boundary becomes
immutable. Any revision requires a new versioned file.
