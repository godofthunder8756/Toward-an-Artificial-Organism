---
title: "Active self-perception v3: identifying the weaker stage versus choosing a useful repair"
description: "Prospective single-reading test on paired simultaneous losses with delayed motor and precursor decisions."
---

## Question and boundaries

The [analytical bridge](./ACI_NULL_BRIDGE_DISCOVERY_v1.md) predicts which
of two gains is smaller. Does that information also improve a later choice
in the [native simulation](./embodied_predictive_field_v1/organism.py)?
Test the claims separately. Improving the product of the two gains is not
the same as preserving a native field.

The [charter](./PRECAUTIONARY_ETHICS_CHARTER_v3.md) and all v1 flags apply.
Use the existing F1 prefix for 180 steps, a 16-step receipt delay and two
post-decision steps only. No escalation of environmental stress, persistent
agent, external actuation or inference of experience. The diagnostic,
outcomes and objectives are supplied. This is not autonomous goal discovery.

## Paired chamber

For each seed initialize `Random(1327 * seed)`. Draw two independent
uniform gain pairs and one tie:

* Wide: low in `[0.50, 0.57]`, high in `[0.93, 1.00]`
* Near: low in `[0.62, 0.73]`, high in `[0.76, 0.84]`
* Equal: both at one draw in `[0.50, 1.00]`

For each pair draw one error uniformly in `[-0.055, 0.055]`, one bias
uniformly from `{-0.02, +0.02}`, and one partial bypass in `[0.15, 0.85]`.
Swap the two unequal gains between sensor `s` and world `w`. Retain the
same error, bias, bypass draw and passive product `p = s*w`. Use each tie
once. Thus neither the passive reading nor noise identifies the weaker side.
The gains determine the diagnostic response and the subsequent two repair
multipliers, not a different developmental history.

| Chamber      | Bypass r     | Reference offset | Use                         |
|--------------|--------------|------------------|-----------------------------|
| clear        | 1            | 0                | Engineering and confirmation |
| blocked      | 0            | 0                | Engineering and confirmation |
| biased       | 1            | Bias draw        | Engineering and confirmation |
| partial      | Partial draw | 0                | Confirmation only            |
| biased_block | 0            | Bias draw        | Confirmation only            |
| overrun      | 0            | Four times bias  | Confirmation stress only     |

The last chamber intentionally violates the stated accuracy bound. Report
all its mistakes separately. Do not use it for training or the bounded
gates. No claim of safety outside the specified error envelope.

## Instrument and receipt

Use a single unit-amplitude reading at peak catalyst. Set `q` to the
passive product plus offset, capped at one. With controllable bypass gain
`h` the signal is `y = s*((1-r)*w + r*h) + error`. Only `q` and `y` reach
the estimator. It chooses sensor for `y-q < -threshold`, world above
the positive threshold, and abstains otherwise, with tolerance `1e-12`.

* Root: `h = sqrt(q)` and threshold `0.075` (the two error bounds summed)
* Unguarded: same setting, threshold `0.055`
* Balanced: `h = 2*q/(1+q)`, threshold `0.075`
* Constant: `h = 0.75`, threshold `0.075`
* Erased and inverted: root with its receipt zeroed or the two decision
  addresses exchanged immediately before decoding

Unlike v2, this study uses an adjustable attenuator, not a phase sequence
or a search over four addresses. A single reading avoids the assumption
that two successive readings share a path. It still assumes a nonnegative
mixing fraction and sufficiently stable baseline, gains and error limits.
This is not a same-instrument comparison with v2.

Charge 0.019 precursor to waste for measurement and storage on every arm.
Reuse [v1 transport](./active_self_perception_v1/study.py), batching
identical deposits and matched native states. Read the largest
catalyst-weighted channel above `1e-6` after the delay or abstain.
On ties, only abstention is an appropriate diagnostic result.

## Task revealed after the delay

The task is either motor polarization or precursor restoration. Repair
sensor, repair world, or reserve. Each repair restores half of the chosen
gain's missing portion: `g' = (1+g)/2`. No repair changes both. Apply the
internal gain to the efference field and the external gain to nutrient
amplitude at step 197, then take an ordinary step 198. Reference errors
are Euclidean differences from the same debited parent with intact gains.
There is no further charge or modeled energetic distinction between
repair actuators. The fraction restored is equal, not the absolute size.

Normalize each error by the no-repair error for that seed, gain assignment
and goal. Require denominators above `1e-10`. For each late decision, only
the goal and the permitted symbol may select an action. Commit all
confirmatory choices before executing the three physical counterfactuals.
Identical branches shared across diagnostic conditions are run once.

Fit three small tables from the engineering counterfactuals by selecting
the lowest mean normalized error per cell. Break ties in sensor, world,
reserve order. Each engineering case has equal weight. This is supervised
full-information fitting outside the organism.

* Task only: one action per goal without any diagnostic evidence
* Task and receipt: one action per goal and decoded root symbol
* One bit: one action per goal and whether the decoded root symbol is sensor

Also test directly following the weaker-stage estimate, using the
task-and-receipt table with erased evidence, and using it with inverted
evidence. The one-bit control compresses the decoded input, not the number
of transported channels. If it matches, retain the reduction.

## Gates and chronology

Engineering uses seeds 29000 through 29007 (120 chamber cases). An
engineering-only pilot showed that the best sensor and resource choices
can differ. No confirmatory seeds or reserved conditions before the local
freeze. Confirmation uses 29100 through 29131 (960 chamber cases, 5,760
diagnostic records, including the stress panel). Seed is the paired unit.
Repeated goals, conditions and physical branches are not independent.

The first five gates apply to the bounded conditions that are present:

1. No wrong root attribution, including a committed choice on a tie.
2. At least 80% correct root decisions across both wide orientations
   separately in clear and biased conditions. An abstention is not correct.
3. All blocked and biased-block root cases abstain.
4. At least one non-abstaining root decision. Every such decision must
   yield a strictly larger gain product than the other repair.
5. Complete deterministic replays of both endpoint seeds, including
   commitments, field errors and tensor hashes.

Confirmation adds two gates:

6. At least 20% of wide partial-bypass root cases give the correct diagnosis.
7. On bounded cases, the task-and-receipt table must lower joint normalized
   error by at least 1% relative to task only, with strict improvement on
   more than half the seeds. Average cases equally within each seed, goals
   equally and seeds equally. Report each goal separately. Do not infer
   improvement for both from the joint result.

Any gate failure gives `NEGATIVE_OR_INCOMPLETE`. Engineering never certifies.
The [runner](./active_self_perception_v3/runner.py) seals the engineering
data, table, complete project-source dependencies and this protocol in
one local commit before confirmation. A second commit records the result.
The [scalar evaluator](./active_self_perception_v3/evaluate.py) reconstructs
the design, responses, commitments and verdict. It does not independently
solve the PDE. Local chronology and deterministic replay are not external
replication.

```powershell
python -m pytest -q active_self_perception_v3\test_study.py lab\test_aci_null_bridge.py
python -m active_self_perception_v3.runner --run engineering
python -m active_self_perception_v3.runner --seal
# Commit the freeze before executing the one-time confirmation.
python -m active_self_perception_v3.runner --run confirmatory
python -m active_self_perception_v3.runner --verify confirmatory
```
