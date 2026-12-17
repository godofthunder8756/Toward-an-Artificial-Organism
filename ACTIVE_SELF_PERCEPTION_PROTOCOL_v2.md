---
title: "Active self-perception v2: measuring whether a diagnostic route still works"
description: "Prospective, bounded paired-phase study of attribution under unknown signal routing, including silent loss of calibration."
---

## Question

Can the controller establish whether it has an informative measurement
before it repairs an internal sensor rather than compensating an external
change? In [v1](./ACTIVE_SELF_PERCEPTION_RESULTS_v1.md), moving the live
port made both causes look internal. We replace the single positive
reading with a finite signed pulse sequence. This changes the instrument,
not the frozen organism. It supplies a diagnostic action, not a healthy-path
flag, cause label, learned world model or evidence of sentience.

## Invariants

The [charter](./PRECAUTIONARY_ETHICS_CHARTER_v3.md) and all v1 governance
flags apply. Local, finite software simulation only. No new drives, physical
deployment, phenomenal claims or open-ended behavior. Reuse the frozen
[v1 carrier and repair](./active_self_perception_v1/study.py) and the F1
prefix. Step 180 is the fork. Measure only the two passively identical
single changes: `(sensor, world)` gains `(0.6, 1)` or `(1, 0.6)`.
Each passive product is 0.6. The controller knows this pair of possible
causes. It gets the nominal address and its own pulse returns only.

All arms debit 0.016 for a unit of signal capacity and 0.003 for receipt
storage from local precursor into waste at peak catalyst. Unspent capacity
is reserved, not refunded. Use at most six readings and total absolute
amplitude at most one. Each subreading has independent pseudorandom bounded
additive error, shared by ordinal reading across paired conditions.
The count, time resolution and phase control differ from v1. Equal amplitude
and declared charges do not imply equal information, thermodynamic cost,
or a measurement-efficiency improvement over v1.

## Instrument and decision

For amplitude `a`, phase `h` in `{-1, +1}`, sensor gain `s` and hidden bypass
fraction `r`, the measured value is
`a * (0.6 * (1-r) + h * s * r) + error`, with absolute error at most 0.055.
Only the bypass contribution changes sign. This sign inversion is a new
supplied capability. The controller has no direct read of `r`.

1. Start at the nominal port and decrement modulo four. Send a negative-phase
   pulse of amplitude 1/8 per port and stop at the first negative return.
   If none of four returns is negative, abstain.
2. Spend two thirds of the remaining amplitude in positive phase and one
   third in negative phase at that port. For each possible gain, intersect
   the bypass fractions compatible with both readings, the noise bound
   and `[0,1]`. Commit only if exactly one gain is feasible. No fit and
   multiple fits both cause abstention. Tolerance is `1e-12`.
3. Deposit the decision in a nonnegative addressed field before 16 steps of
   native advection, diffusion and decay. Decode by maximum catalyst-weighted
   mass above `1e-6`. At step 197 the selected repair adds 0.4 to the
   relevant multiplier, either self-motion cancellation or nutrient input.
   Compare motor polarization and precursor fields after step 198 to the
   paired intact reference with identical debit. Abstention makes no repair.

An early engineering-only equal split left two internal cases unresolved
on seed 28800. We changed to the positive-heavy split before any reserved
case. The positive reading constrains an external change independently
of a sensor-only response. We make no optimality claim for the ratio.

## Challenges

For each seed use `Random(9137 * seed)`, draw a nominal port with `randrange(4)`,
a remote offset from `(2,3)`, then six uniform errors on `[-0.055,0.055]`.
Use identical draws across arms and families. Other ports have zero bypass.

* Direct: the nominal port has full bypass.
* Rotated: full bypass moves one position backward without notice.
* Blocked: all ports have zero bypass.
* Distant: full bypass moves backward by the remote offset.
* Switch: the nominal port is live for the first reading, then the active
  port advances by one. The verification pair at the old location is blocked.
* Leak: the remote port has bypass 0.75. A weak scan may miss it.
* Interleaved: the nominal bypass is 0.75, then zero, then 0.75 for all
  subsequent readings. This deliberately breaks the constant-path assumption
  inside the verification pair. An external change can imitate an intact
  direct route with an internal change. Report this adversarial boundary
  separately without exempting it from the overall verdict.

## Comparators

All arms receive the same passive ambiguity, address and maximum budget.
No arm needs to spend the full amplitude.

* `paired`: scan and check both signs as described above.
* `nominal`: one positive pulse at the nominal address.
* `split_two`: half-amplitude positive pulses on the nominal and previous
  ports. Threshold their sum at 0.7, choosing world at or above threshold.
  Unlike the earlier analytical example, noise enters both readings.
* `scan_only`: scan, then take one positive reading assuming full bypass.
* `signed`: scan, then take one negative reading assuming full bypass.
* `parallel`: four quarter-amplitude negative readings, classify the
  largest negated return assuming full bypass.
* `paired_fixed`: use both phases without scanning at the nominal address.
* `reverse_order`: same scan and amplitudes as paired, negative test first.
* `erased` and `inverted`: same as paired, but erase the transported receipt
  or exchange the two decision addresses before decoding.

Single-reading classifiers accept only a unique match to the two full-bypass
responses within the noise bound. Report simpler reductions even if the
registered gates pass. Correct repair is exact by construction and does
not demonstrate acquisition of motor control or a survival advantage.

## Frozen gates

Engineering seeds 28800 through 28803 use direct, rotated and blocked only
(240 rows). Confirmation seeds 28900 through 28931 use all seven families
(4,480 rows). Distant, switch, leak and interleaved are reserved. The unit
is the paired seed, not each correlated arm. No pooled significance test.
All registration checks and all applicable gates must pass for `PASS`.
Otherwise report `NEGATIVE_OR_INCOMPLETE`. Engineering is never certification.

1. At least 75% of pairs must have both decisions correct in each of direct
   and rotated.
2. No wrong paired decisions outside interleaved. Abstentions are not correct.
3. All blocked paired cases must abstain.
4. Every correct paired decision must restore both errors below `1e-12`
   from baseline above `1e-8`. Erasure must abstain and leave baseline
   unchanged. Inversion must produce motor error above `1e-8`.
5. Both endpoint seeds must replay exactly including all final tensor hashes.
6. In each of distant and leak, at least 50% of individual paired-arm
   decisions must be correct. Report complete pair counts separately.
7. All switched paired cases must abstain.
8. No wrong paired decisions under interleaving. This is the stronger
   within-pair robustness claim, not a requirement for the narrower
   constant-path finding.

The last three gates apply only to confirmation. The
[independent scalar evaluator](./active_self_perception_v2/evaluate.py)
reconstructs the pulse sequences and uses line-segment intersection with
the measurement error box, not the implementation's interval intersection.
It validates outcomes and grids but is not an independent PDE solver.
The [runner](./active_self_perception_v2/runner.py) hashes the complete
parent project-source list plus the v2 protocol, implementation and tests.
Commit the local freeze before one-time confirmation. Archive both results
without overwriting previous studies. Replay is not external replication.

```powershell
python -m pytest -q active_self_perception_v2\test_study.py
python -m active_self_perception_v2.runner --run engineering
python -m active_self_perception_v2.runner --seal
# Commit the local freeze before executing the following command.
python -m active_self_perception_v2.runner --run confirmatory
python -m active_self_perception_v2.runner --verify confirmatory
```
