---
title: "Active self-perception v5: select the first measurement for the later repair"
description: "Can one early pulse and one transported bit improve a later native repair when routing no longer predicts the right action?"
---

## Why change the instrument

The [v4 bound](./ACTIVE_SELF_PERCEPTION_RESULTS_v4.md) applies to the
old readings and decision cells. Here we change the gain of the first
measurement, not the storage capacity. The question is whether engineering
selection can find a useful early measurement for an objective revealed
after the delay. We do not fit a new controller per confirmation condition.

The [charter](./PRECAUTIONARY_ETHICS_CHARTER_v3.md) and all v1 governance
flags apply. This is a finite 198-step software experiment, with no new
drives, physical deployment, open-ended behavior or phenomenal inference.
The measurement family, reward criteria and training data are supplied.
The policy is fit offline, not acquired autonomously by the organism.

## Instrument

Write the passive product as `p = q^2`. The internal gain is `s = q*k`
and the external gain is `w = q/k`. A single unit pulse with setting `h`
and unknown bypass fraction `r` yields:

```text
y = p + r * (h*s - p) + noise
```

The readout rounds `y` to 12 decimals and deposits one bit for
`y - p > threshold`. A setting `h = q/k0` puts the noiseless deviation
at zero when `k = k0`, regardless of the path. It need not be the best
setting for a native goal. Compare the following in the listed tie order:

1. `root`: `q`, the first v4 instrument, with a newly fitted threshold
2. `boundary`: `q/0.825`, centered between the two engineering gain ratios
3. `wide_null`: `q/0.75`
4. `near_null`: `q/0.90`
5. `full`: constant 1, a conventional full-strength pulse
6. `blank`: constant 0, a bypass-only comparison

The calibrated `root` comparison is not the whole v4 policy. All v5
arms have exactly one measurement opportunity, not a second paid probe.
At deployment the setting depends at most on the passive product. No arm
has access to the hidden gains, bypass, condition name or noise sample.

## Matched challenges

Use Python `Random(7907 * seed)`, drawing `q` uniformly from `[0.71, 0.73]`
and two errors independently and uniformly from `[-0.055, 0.055]`. Use
one error per index, shared across twins, settings and conditions. Each
condition has two indices (0 and 1) and two possible gain ratios per index.
Unless specified, the ratios `k` are 0.75 (wide) and 0.90 (near).

* Aliased: `r = d/(1-k)` with `d` equal to 0.04 and 0.10 at the two
  indices, capped at one. The root reading is identical across twins.
* Matched: both twins have the same bypass, 0.25 and 0.85 at the two
  indices. A pure path reading is identical across twins.
* Continuous: draw the wide ratio from `[0.74, 0.79]` and the near ratio
  from `[0.86, 0.94]`, then two bypass fractions independently from
  `[0.1, 1]`, one per index shared across twins. All draws are uniform.
* Reversed: exchange the two aliased bypass fractions at each index.
  Score the loss against goal-only separately.
* Blocked: `r = 0` for both twins. This is a negative information control.
  A bit is still deposited; it may reflect noise. No claim of source
  identification is possible here.

Only aliased and matched are allowed in engineering. The remaining
conditions are reserved. Neither twin changes the native prefix before
repair. Gains, routing and pulse laws are mathematical interventions.

## Engineering fit

Engineering seeds 29400 through 29415 contribute 128 cases. Measure all
six candidate signals in calibration only. For each setting try thresholds
in this order: `0, 0.025, -0.025, 0.055, -0.055, 0.075, -0.075, 0.10,
-0.10, -0.20, -0.30, -0.40`. For each bit and late goal choose the action
with least mean normalized error, breaking ties in sensor, world, abstain
order. For an unsupported bit use the goal-only choice, fitted across all
engineering cases without a bit.

Rank by the larger of the two engineering condition mean errors, then the
mean of the two, then grid order. Each condition weights both goals equally.
Keep the best threshold for every setting, then the best setting under
the same ranking. Freeze the complete table and training record before
confirmation. This uses full counterfactual supervision outside the carrier.

## Native test and ablations

Run the frozen [F1 simulator](./embodied_predictive_field_v1/organism.py)
through step 180. At peak catalyst debit 0.019 precursor to waste for
the pulse and storage. Use [v1 receipt transport](./active_self_perception_v1/study.py)
for 16 steps. Batch the two possible deposits on the same native trajectory.
Decode by the larger catalyst-weighted channel with mass above `1e-6`.
Apply the fitted late action for each goal, without access to the original
reading, and record all choices before computing repair branches.

Use the [v3 intervention](./active_self_perception_v3/study.py): restore
half of the selected gain's deficit, or abstain. Compare motor polarization
and precursor fields at step 198 with an intact reference paying the
same charge. Divide each error norm by the no-repair error for that
assignment and goal. Reject denominators at or below `1e-9`.
No additional repair price is modeled.

Compare ten arms: selected policy, goal-only choice ignoring the selected
bit, the six individually calibrated settings, selected bit inverted, and
selected bit clamped to zero. The selected setting appears again as its
named arm for comparison transparency, not an independent replicate.
Preserve simple reductions and all failures.

## Registration

Confirmation uses 29500 through 29531, with five conditions and 20 cases
per seed, 640 cases total. The 12,800 goal-specific choices share native
branches. The independent paired unit is the seed. Pool aliased, matched
and continuous equally as primary conditions. Average both goals and both
assignments equally within each seed. Report reversal and blocked separately.

The [runner](./active_self_perception_v5/runner.py) requires the committed
source closure, raw engineering digest and policy. The
[independent evaluator](./active_self_perception_v5/evaluate.py) reconstructs
the chamber, decisions, grids, native error ratios and gates. Malformed
records are invalid. Only the replay gate is used for engineering.

1. Exact first and last seed replays including all outcome hashes.
2. At least 1% lower pooled error than goal-only, with strict improvement
   on more than half the paired seeds.
3. At least 1% lower pooled error than the recalibrated root instrument.
4. Strictly lower error than goal-only separately in matched and continuous.
5. Strictly lower pooled error than both inverted and constant-bit cuts.
6. Reversed error no greater than goal-only error on reversed cases.

All six are required for `PASS`; otherwise report `NEGATIVE_OR_INCOMPLETE`.
No superiority over a fixed setting is implied by passing. The analytical
and deterministic checks are not independent PDE replication. Do not
rewrite the earlier v4 verdict or compare campaigns as if paired by seed.

```powershell
python -m pytest -q active_self_perception_v5\test_study.py
python -m active_self_perception_v5.runner --run engineering
python -m active_self_perception_v5.runner --seal
# Commit the local registration before the one-time fresh execution.
python -m active_self_perception_v5.runner --run confirmatory
python -m active_self_perception_v5.runner --verify confirmatory
```
