---
title: "Active self-perception v3: a correct diagnosis need not pick the best repair"
description: "Prospective single-reading attribution results, delayed task-dependent repair and a one-bit reduction on fresh F1 prefixes."
---

## Verdict and interpretation

**PASS, 7/7 registered gates.** In the bounded conditions, the guarded
diagnostic made 196 correct attributions, zero wrong attributions and
604 abstentions. The receipt lowered average joint native error by 2.60%
compared with knowing only the task. All the benefit came from precursor
recovery. A one-bit readout reproduced every task-and-receipt choice.

This is a bounded result about an engineered measurement and a supplied
decision problem, not a self-model learned by the organism. It does not
supersede the [v2 failure](./ACTIVE_SELF_PERCEPTION_RESULTS_v2.md),
establish ecological generalization or imply sentience. The instrument
changed. The [charter](./PRECAUTIONARY_ETHICS_CHARTER_v3.md) remains in force.

## Chronology

The [protocol](./ACTIVE_SELF_PERCEPTION_PROTOCOL_v3.md) and the
[21-entry freeze](./ACTIVE_SELF_PERCEPTION_FREEZE_v3.json) were committed
locally at `dc47ccd9e3ceb57ca509a51c1aeb9b8ec8ee6d94`, December 17, 2026,
18:42:42 UTC. The manifest includes the compressed
[engineering observations](./active_self_perception_results_v3/engineering/raw.json.gz)
and the fitted tables. The [engineering panel](./active_self_perception_results_v3/engineering/summary.json)
used 29000 through 29007, with only clear, blocked and biased paths.

Confirmation started at 18:43:15 UTC and ended at 18:44:26 UTC. The 32
fresh seeds 29100 through 29131 contributed 960 cases and 5,760 diagnostic
records. These are repeated interventions, not independent trials.
Each seed has five distinct gain assignments and three possible repairs.
The 480 simulated branches are shared across instruments and measurement
conditions with identical starting states and charges. The late decisions
were recorded before those branches were evaluated.

## Gate reconciliation

| Gate                       | Confirmatory result                                    |
|----------------------------|--------------------------------------------------------|
| No wrong bounded decisions | 0/800 wrong, 604 abstained                             |
| Wide coverage              | 63/64 clear, 61/64 biased, both above 80%             |
| No-path abstention         | 160/160 blocked and 160/160 biased-blocked             |
| Better stage product       | 196/196 committed diagnoses favored the larger product |
| Deterministic replay       | Both endpoint records matched, 300 tensor digests      |
| Partial wide coverage      | 39/64 correct, above 20%                               |
| Native value               | Joint error 0.597025 to 0.581521, 31 seed wins, 1 tie  |

The selector takes a passive product and one mixed reading. Its gain is
the square root of the measured product. Within the stated bounds, unknown
bypass strength can attenuate the diagnostic signal without reversing its
ideal sign. The guarded rule declines to act on small residuals. See the
[analytical derivation](./ACI_NULL_BRIDGE_DISCOVERY_v1.md).

## Accuracy and coverage

Each cell gives correct / wrong / abstained. There are 160 cases per row,
including 32 equal-gain cases where a committed attribution counts as wrong.

| Condition       | Guarded root | Unguarded root | Balanced   | Constant 0.75 |
|-----------------|--------------|----------------|------------|---------------|
| Clear           | 77/0/83      | 94/0/66        | 85/4/71    | 70/17/73      |
| Blocked         | 0/0/160      | 0/0/160        | 0/0/160    | 0/0/160       |
| Biased          | 75/0/85      | 94/6/60        | 85/5/70    | 69/16/75      |
| Partial         | 44/0/116     | 61/0/99        | 43/1/116   | 42/8/110      |
| Biased blocked  | 0/0/160      | 11/17/132      | 0/0/160    | 0/0/160       |
| Overrun, stress | 35/52/73     | 47/73/40       | 35/52/73   | 35/52/73      |

On the 640 bounded unequal cases, the guarded controller committed in
196 (30.6%). Of 320 wide cases it answered 163, versus 33 of 320 near
cases. Coverage is part of the result. The registered stress panel moves
the passive offset from 0.02 to 0.08 and blocks the path. The instrument
then committed 52 errors. With both unequal twins receiving the same
reading, correct guesses in this condition are not discrimination.

## Transfer to a late task

The [carrier](./active_self_perception_v3/study.py) paid 0.019 local
precursor units and retained the diagnostic symbol for 16 steps. The
engineering table used full counterfactual supervision outside the organism.
It chose the sensor for the motor goal regardless of diagnosis. For the
resource goal it chose the world unless the receipt said sensor.
Abstention by the diagnostic did **not** mean abstention by the table.
The controller could still use its default repair.

Mean errors are relative to the no-repair reference for each case and goal.
The joint score averages goals and seeds equally. Lower is better.

| Policy                  | Motor    | Precursor | Joint    |
|-------------------------|----------|-----------|----------|
| Follow weaker stage     | 0.929567 | 0.895624  | 0.912596 |
| Task only               | 0.535999 | 0.658051  | 0.597025 |
| Task and receipt        | 0.535999 | 0.627043  | 0.581521 |
| Task and one bit        | 0.535999 | 0.627043  | 0.581521 |
| Erase receipt           | 0.535999 | 0.658051  | 0.597025 |
| Invert receipt          | 0.535999 | 0.713176  | 0.624587 |

Precursor error declined by 4.71%. Seed 29124 tied the task-only rule.
The one-bit alternative matched 1,920/1,920 decisions including the stress
panel. It compresses the decoded input, not the stored representation.
The weakest-stage repair was the best native choice for motor error in
116/196 and for precursor error in 169/196 committed cases, despite always
improving the stage product more than the opposite repair.

## Additional paired analysis, not registered gates

Compare only the 104 bounded cases in which the receipt changed the
task-only action. They were all precursor decisions. All 77 changes on
wide pairs helped; all 27 changes on near pairs hurt. Knowing the side
of a loss did not identify whether it was large enough to repair.

In another retrospective comparison we gave an ideal passive rule the
best single repair in hindsight for each unequal twin pair, requiring
the same action on the two passively identical sides. Across 320 pairs
the task-and-receipt precursor error was 0.63144 versus 0.67012 for
this pair-specific passive bound. Exchanging the two receipts gave
0.74413. The active policy won on 77 pairs, tied on 211 and lost on 32.
This comparison is restricted to those three discrete interventions,
the recorded case weights and the declared passive observations.

## Audit

The [confirmation summary](./active_self_perception_results_v3/confirmatory/summary.json)
and [raw records](./active_self_perception_results_v3/confirmatory/raw.json.gz)
are additive. The compressed confirmation SHA-256 is
`d2c8d3b4674e249587c6ccb6c6ae7bd8daab9580c1d60090c68fba8bd098946b`.
The [scalar evaluator](./active_self_perception_v3/evaluate.py) independently
reconstructed the chamber arithmetic, actions, table and verdict. Replays
used the same simulator. Neither check constitutes external replication.

```powershell
python -m active_self_perception_v3.runner --verify engineering
python -m active_self_perception_v3.runner --verify confirmatory
python -m pytest -q active_self_perception_v3\test_study.py lab\test_aci_null_bridge.py
```
