# P5q shared access to a learned repair state

2026-12-02. **NOT_DEMONSTRATED** under the frozen discovery rule. The
protocol and implementation were committed at `d16fc37b` before collecting
new trajectories. Five of eight substrates met the incremental forecast
threshold. Five met the intervention specificity threshold. Four met both;
six were required.

## Measurements

All eight substrates passed validity. The second consumer was a fitted
logistic forecast readout with the frozen P5p repair learner's current
state and the observed suffix as inputs. The reference was the better
of the complete observed suffix and the frozen suffix learner's state
together with those observations. Magnitudes are substrate medians.

| Measure | Result |
| --- | ---: |
| FULL-H Brier improvement over strongest tested suffix | +.001104 |
| FULL-H Brier improvement over raw full-history logistic | +.002060 |
| Loss after removing variation along the repair direction | +.025202 |
| Extra loss versus mean equal-norm random perturbation | +.007451 |
| Repair choices altered by the projection | 50.16% |
| Targeted states outside at least one GRU coordinate bound | 62.52% |
| Random-perturbed states outside at least one bound | 66.55% |

The four joint passes were seeds 6301, 6302, 6306 and 6307. Seed 6304
passed transfer, with random perturbations more damaging than the repair
projection. Seed 6305 passed specificity, while the suffix reference
predicted better. This divergence distinguishes information accessible
to a decoder from useful, direction-specific access.

The descriptive offline acceptance score used the fixed threshold .2.
Median payoff per candidate was .47714 for FULL-H, .47563 for SUFFIX-H
and .46218 for FULL-X. It was scored against the same saved targets
without changing the running agent.

## Interpretation

There is a positive tendency toward predictive information in the state
learned for repair. It was reliable under the fixed transfer criterion in
five substrates. The repair-head contrast defines the chosen direction,
so repair-choice changes are a manipulation check. Preferential damage to
the second prediction readout in the targeted versus random comparison
is the independent specificity test. This quantity varied by substrate.

Both perturbation families commonly produced states outside the range of
live GRU coordinates. The study estimates sensitivity of fixed extensions
of the readouts with equal-norm controls. This limits the attribution of
effects to a naturally used shared variable. Swapping intact controller
states or matched earlier evidence can keep the individual representation
on support, though the relation to the recipient's suffix still needs a
match audit. A second task with live, distinct consequences would test
specialist consumption beyond predictability and readout sensitivity.

Q-EXIST and Q-LEARN have exploratory transfer evidence for a newly fitted
readout. Q-CAUSE shows variable exposure of the prediction output to a
direction from the existing repair head. Q-VALUE falls below the frozen
joint gate. N2 of ACO v1 and full workspace organization remain open.
The assessment of all five ACO properties is in
[ACI status](ACI_STATUS_2026-12-02.md).

## Verification

Four CPU workers collected 49,152 fresh lives across 384 donor batches.
There were 12,288 held-out clear targets and 1,547 held-out errors.
Collection and fitting took 54.46 seconds. Nine focused tests passed.
All eight saved decoder evaluations and the report replayed exactly.
Source contents matched normalized design blobs, and source and input
artifact hashes verified. Replay from `lab/` with
`python run_p5q_shared.py --verify`.

The experiment concerns simulated memory. Operator control remains outside
the world, interventions and targets.
