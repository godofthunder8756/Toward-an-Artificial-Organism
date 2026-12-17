---
title: "Active self-perception v4: when is another reading worth its cost?"
description: "Prospective native cost and information controls for ambiguous repairs, with a late objective and an unannounced routing exchange."
---

## Claim under test

The [v3 counterexample](./ACI_GAIN_ALIAS_DISCOVERY_v1.md) produced identical
readings with different optimal precursor repairs. Test whether paying for
one extra reading after the goal is known lowers native error relative to
not reading, reading unconditionally and paying without receiving evidence.
Distinguish choosing when to ask from using the first memory to decide how
to act. This protocol does not require either mechanism to be complex.

The [charter](./PRECAUTIONARY_ETHICS_CHARTER_v3.md) remains binding.
Use the [v1 carrier](./active_self_perception_v1/study.py) and
[v3 intervention](./active_self_perception_v3/study.py) on bounded F1
prefixes only. No new drives, persistent operation, physical actions,
distress objectives or claims about experience.

## Two ways for observations to coincide

Use Python `Random(3109 * seed)` for each paired unit. Draw `q` uniformly
from `[0.71, 0.73]`, then two independent uniform errors on `[-0.055, 0.055]`.
Share these draws across all within-seed conditions. Define `p = q^2`.
The sensor gain is `s = q*k`, world gain `w = q/k`. The wide case has
`k = 0.75`, the near case `k = 0.90`. In both, the sensor is weaker.
The question is which repair helps, not which stage has the smaller gain.

For contrast `d`, the initial bypass is `r = d/(1-k)`. Use the v3
square-root setting `q`. The first signal is `p*(1-d) + error1`.
Thus within contrast, wide and near have identical first evidence.
After 16 steps one may measure the same chamber with bypass gain zero,
receiving `blank = p*(1-r2) + error2`. Round both readings to 12 decimal
places to suppress label leakage from equivalent floating-point expressions.

* Stable: contrasts 0.04 and 0.10. The second path remains `r2 = r`.
  For near at 0.04 and wide at 0.10, the second reading is also identical.
  Thus neither reading alone can always identify the assignment.
* Intermediate: confirmation only. Draw contrasts independently in
  `[0.045, 0.065]` and `[0.075, 0.095]` after the errors, with stable routing.
* Exchanged: confirmation stress only. Use the two stable contrasts, but
  change the second bypass to the opposite twin's initial bypass.
  The controller is not notified. Report separately; no claim of transfer
  under arbitrary changes between readings.

The experimenter specifies the gain families, ambiguity and observation
law. The controller is not told the family, gains, contrast or bypass.
The stable design tests disambiguation within this support. A blank
reading estimates routing, not a general-purpose measurement of need.

## Budget and chronology of action

1. Run 180 steps. Charge 0.019 precursor into waste at peak catalyst for
   the initial observation and deposit. Store one bit for whether
   `p - first > 0.07*p`, a threshold midway between nominal contrasts.
2. Transport the two possible addresses through 16 native steps. Require
   an intact catalyst-weighted signal above `1e-6`. Only the decoded bit
   remains available from the original measurement.
3. Reveal the repair goal (motor or precursor) and extra price (low 0.004,
   high 0.016). A purchase transfers this amount from local precursor to
   waste at the new peak catalyst. Question selection cannot read the
   answer. The simulator precomputes potential responses and paid states
   for matched branches, but exposes a response only to a buying policy.
   A matched sham buys and receives no reading.
4. Bin the blank as high bypass below 0.15, middle below 0.37 and low
   otherwise. Commit the action before simulating outcomes. Choose sensor
   repair, world repair or no repair. As in v3, restore half the missing
   portion of one gain, not necessarily equal absolute changes.
5. Evaluate step 197 under the altered gains and step 198 normally.
   Compute Euclidean errors in the motor polarization and precursor
   fields against an intact reference that paid for the first reading
   only. Normalize by the error of no repair and no second reading for
   that seed, assignment and goal. Require denominators above `1e-9`.
   Changing the extra charge can itself change movement; do not infer
   information value from a paid versus unpaid comparison alone.

Each seed needs 18 outcome branches: two assignments, three payments
(none, low, high), three actions. Reuse these across chambers and policies.
Prices debit real simulation fields, not an extra synthetic penalty.
The computational work of the selector and physical energy are not measured.

## Fit and comparisons

Fit tables only on engineering data with full counterfactual supervision
outside the organism. At each price and goal, fit separately for bit zero,
bit one and for pooled observations. Minimize mean normalized error,
breaking exact ties in sensor, world, reserve order. Fit the best unpaid
action, the best paid action ignoring evidence and the best paid action
per reading bin. Reject unsupported cells. Buy only when the fitted
informed error is strictly below both unpaid and paid-blind errors.
Do not refit after registration.

* `selective`: the fitted purchase rule and actions for the transported bit
* `never`: the corresponding best unpaid action
* `always`: purchase and use the bit and blank bin in every case
* `goal_only`: pool over bits for the purchase decision but retain the bit
  for the repair decision
* `blank_only`: always buy and ignore first memory in choosing repair
* `no_memory`: pool over bits for both purchase and repair
* `inverted`: exchange the read bit before both decisions
* `sham`: copy the selective purchases, using the paid-blind action on
  purchases and the unpaid action otherwise
* `simple`: buy only for low-priced precursor decisions. Repair world
  when the purchased blank is below 0.15, otherwise sensor.

## Registered conditions

Engineering uses 29200 through 29207 and stable cases only. Confirmation
uses 29300 through 29331, all three families. Sum: 384 chamber cases,
13,824 policy decisions across two goals, two prices and nine policies.
The paired unit is the seed. Compare mean normalized losses with cases,
goals and prices equally weighted. The primary comparison pools stable
and intermediate conditions. Keep exchanged routing as a separate stress
panel. The engineering pilot checked native price effects and cell support.

The [runner](./active_self_perception_v4/runner.py) must freeze the complete
project-source closure, protocol, fitted policy and raw training hash in Git
before confirmation. The [independent scalar check](./active_self_perception_v4/evaluate.py)
reconstructs both signals, twin identity, receipts, payments, choices,
outcome grid and verdict. Reject malformed archives. It does not independently
solve the native PDE. Replays are not external replication.

The first two gates also apply during engineering:

1. Exact full-record equality for both endpoint replays.
2. Identical purchase decisions between selective and sham on every branch.
3. At least 1% lower pooled error than never, with strict improvement on
   more than half the seeds.
4. At least 1% lower pooled error than the matched sham.
5. At least one purchase, at most half as many as always, with no higher
   pooled error than always.
6. Strictly lower error than never on intermediate cases alone.

Require all six for `PASS`; otherwise `NEGATIVE_OR_INCOMPLETE`. Report
ties with simpler rules even on a pass. A positive finding would concern
the supplied task and architecture, not spontaneous self-awareness.

```powershell
python -m pytest -q active_self_perception_v4\test_study.py
python -m active_self_perception_v4.runner --run engineering
python -m active_self_perception_v4.runner --seal
# Commit the registration before one-time confirmation.
python -m active_self_perception_v4.runner --run confirmatory
python -m active_self_perception_v4.runner --verify confirmatory
```
