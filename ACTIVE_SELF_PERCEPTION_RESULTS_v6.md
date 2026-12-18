---
title: "Active self-perception v6: learning a connection did not pay for its acquisition"
description: "Within-run precursor feedback identified the relevant sensor. At registered prices a fixed controller without calibration did better overall."
---

## Verdict

**NEGATIVE_OR_INCOMPLETE, 5/6 registered gates.** The controller identified
the coupled port in both twins on 32/32 seeds, using no correct-port label
or counterfactual training outcome. With the same calibration charges,
it reduced normalized precursor error by 3.93% versus a fixed full pulse.
When the fixed controller could skip calibration, it won on every seed.

The learner tracked an association between a reading and a realized change
in its own resource field. It did not discover an actuator, establish
ownership or show that it caused the supply change. The coupling, schedule,
prior sign, [v5 instrument](./ACTIVE_SELF_PERCEPTION_RESULTS_v5.md) and
mapping from the final bit to a repair were supplied. The online estimator
ran outside the native fields. Two addresses were carried within the
simulation in succession. No sentience or consciousness claim follows.

## Prospective record

The [protocol](./ACTIVE_SELF_PERCEPTION_PROTOCOL_v6.md) and
[28-input manifest](./ACTIVE_SELF_PERCEPTION_FREEZE_v6.json) were committed
locally as `03ae8a7ff894f29448f4bd1ae7386c812ca67613` at 2026-12-18
02:06:06 UTC. The [engineering summary](./active_self_perception_results_v6/engineering/summary.json)
and [engineering archive](./active_self_perception_results_v6/engineering/raw.json.gz)
cover four seeds, 29600 through 29603, stable routing only.

Confirmation ran from 02:06:31 to 02:08:49 UTC on 29700 through 29731.
The 64 histories, 2,048 calibration events, 1,536 transfer cases and
16,896 arm decisions are repeated comparisons on 32 paired seeds.
The variable and switched panels were not used in engineering.

## What the learner acquired

Twins received identical commands and readings. Only the channel
connected to precursor supply differed. On each step the learner sampled
one scheduled port and updated running covariance with the change in its
catalyst-weighted precursor field. It selected the more negative association,
retained that address through 16 transport steps, then read the chosen
port once. A separate bit guided precursor repair after another 16 steps.

| Estimator                         | Correct histories / 64 | Both twins correct / 32 |
|-----------------------------------|------------------------|-------------------------|
| Online covariance                 | 64                     | 32                      |
| Sign of precursor change only     | 64                     | 32                      |
| First eight readings only         | 61                     | 29                      |
| Mean sensor signal, no physiology | 32                     | 0                       |

The sign-only control still uses the measured sensor magnitude and a
running covariance. It reduces the physiological input to one bit, not the
whole learner. Identical sensor histories prevent a sensor-only deterministic
rule from getting both opposite links right. The 32/64 result is structural.

## Registered gates

| Gate                | Result                                                        | Status |
|---------------------|---------------------------------------------------------------|--------|
| Replay              | Both complete endpoint histories and all branch hashes matched | Pass   |
| Acquisition         | 32/32 pairs, against a minimum of 24                          | Pass   |
| Feedback            | Beat sensor-only, exchanged and inverted addresses            | Pass   |
| Transfer            | 3.93% lower than fixed full, 27 wins, four ties and one loss  | Pass   |
| Variable conditions | 0.69686 versus fixed 0.71863                                  | Pass   |
| Net value           | 1.99565 versus 0.70920 without calibration, zero seed wins     | Fail   |

The first set of comparisons holds the physical trajectory and payments
fixed and changes how the readings are used. The final comparison lets
the alternative avoid 32 calibration charges and an address charge. These
are different questions and different normalizations.

## Information at matched expense

Mean precursor error divided by no-repair error on the same paid history.
Lower is better. Only stable and variable cases enter the pooled gates.

| Arm                    | Stable  | Variable | Pooled  | Switched |
|------------------------|---------|----------|---------|----------|
| Acquired               | 0.66520 | 0.69686  | 0.68103 | 0.73137  |
| Sign only              | 0.66520 | 0.69686  | 0.68103 | 0.73137  |
| First block            | 0.66989 | 0.70024  | 0.68507 | 0.72669  |
| Sensor only            | 0.69829 | 0.71863  | 0.70846 | 0.69829  |
| Fixed                  | 0.69829 | 0.71863  | 0.70846 | 0.69829  |
| Fixed full pulse       | 0.69993 | 0.71792  | 0.70893 | 0.69993  |
| Acquired full pulse    | 0.66969 | 0.69680  | 0.68324 | 0.66969  |
| Exchanged or inverted  | 0.73137 | 0.74040  | 0.73589 | 0.66520  |
| Goal only              | 0.70634 | 0.72752  | 0.71693 | 0.70634  |
| Current-link oracle    | 0.66520 | 0.69686  | 0.68103 | 0.66520  |

The acquired address matched the oracle in the 1,024 primary transfer
cases, not necessarily the best repair. Of 154 action differences versus
fixed full, 145 helped. Switching the connection without warning made
the learned address stale. Only 12 of 88 changed actions then helped.
Address exchange and inversion coincide here because both twins learned
opposite links. They are not independent successes.

## Why the overall verdict is negative

Calibration plus final measurement cost `32 * 0.019 + 0.003 + 0.019 = 0.630`
per trajectory. The fixed comparator paid only 0.019. Both experienced
the same supply sequence. Relative to the cheaper path's intact endpoint
and no-repair error, calibration left a larger discrepancy than the repair
could remove. This metric penalizes departures from an uncharged trajectory,
not necessarily damage or loss of viability. The experiment did not test
amortization over many later decisions.

In a retrospective check we selected the lowest common-reference error
over all three repairs separately for every paid primary case. Even this
privileged choice averaged 1.98014, versus 0.70920 for the cheap fixed
controller. It did not beat that controller in any of 1,024 cases.
Better final action selection alone cannot reverse this result on these
recorded states.

## Post hoc calibration schedule check

The [schedule probe](./lab/aci_calibration_budget.py) returned only to
the eight engineering histories. We kept the full supply sequence and
native time steps, charging and updating only on the listed observations.
The accumulator waited outside the organism until the same address deposit
at step 164. The first four schedule takes the first two readings per
port, not necessarily four consecutive steps. The floor is the best
common-reference error in hindsight over three physical actions.

| Readings       | Total paid | Correct links / 8 | Mean error | Floor   |
|----------------|------------|-------------------|------------|---------|
| Skip, fixed    | 0.019      | Not learned       | 0.69562    | N/A     |
| First four     | 0.098      | 7                 | 0.74252    | 0.69259 |
| First eight    | 0.174      | 8                 | 0.84168    | 0.81005 |
| Last eight     | 0.174      | 8                 | 0.93356    | 0.90424 |
| First sixteen  | 0.326      | 8                 | 1.23744    | 1.21480 |
| All thirty-two | 0.630      | 8                 | 2.07037    | 2.05741 |

Earlier and fewer charges helped but no tested paid schedule won on
average. The four-reading floor is slightly below the fixed result.
That is an upper limit on what better selection could achieve here,
not evidence that a feasible learner attained it. The
[schedule records](./lab/aci_calibration_budget_results.json) are
exploratory, not a new confirmation.

## Verification

The [confirmation archive](./active_self_perception_results_v6/confirmatory/raw.json.gz)
has SHA-256 `25a8aac4709d93b381a71bb4c2dae33720c8af7ae7013720c2819448757fdfbe`.
The [scalar evaluator](./active_self_perception_v6/evaluate.py) independently
reconstructed the [summary](./active_self_perception_results_v6/confirmatory/summary.json)
using batch covariance and the logged physiological changes. The two
replays include 1,440 final tensor digests across paid and cheaper branches.
This is deterministic replay, not independent PDE replication. The
[charter](./PRECAUTIONARY_ETHICS_CHARTER_v3.md) remains in force.

```powershell
python -m active_self_perception_v6.runner --verify engineering
python -m active_self_perception_v6.runner --verify confirmatory
python -m pytest -q active_self_perception_v6\test_study.py
python -m lab.aci_calibration_budget
```
