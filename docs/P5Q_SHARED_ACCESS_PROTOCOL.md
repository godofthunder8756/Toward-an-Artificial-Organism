# P5q can the learned repair state serve a second consumer?

2026-12-02. Engineering discovery. Freeze design and code before collecting
fresh probe trajectories. All eight P5p substrates and frozen weights are
included. The ACO v1 N2 criterion requires flexible use by two specialized
consumers with distinct behavioral consequences. This test addresses a
prerequisite to that criterion.

| Admission question | Answer |
| --- | --- |
| Q1 | Is evidence in the learned repair state accessible to a second task? |
| Q2 | Does the state support future own-memory error prediction, and does removing the repair direction affect the second consumer? |
| Q3 | Failure of the forecast-value or specific intervention gate defeats the corresponding positive conclusion. |
| Q4 | Compare against the post-repair evidence and the frozen suffix state, an explicit full-history logistic decoder, and equal-norm random perturbations. |
| Q5 | P5n fits a separate forecast learner. P5p learns repeated control. Whether its own learned state supports another consumer is open. |
| Q6 | Positive results motivate a second behavioral consumer and content-specific dissociation. |
| Q7 | A null motivates checking whether access is weak, distributed across directions, or absorbed by local evidence. |
| Q8 | Frozen P5p models, fresh P5m-style probe trajectories, fitted linear readout and state interventions. |
| Q9 | Bounded functional access and causal readout sensitivity. |
| Q10 | Second forecast readout in a frozen shared state. Full N2, a workspace, self-awareness and consciousness have broader requirements. |
| Q11 | The test spans Learned Layer 4 evaluation and a precursor of Layers 3 and 5. |
| Q12 | Own-memory corruption is real within the simulation. The readout and repair schedule are supplied. |
| Q13 | A positive result shows shared access to predictive content through a tested state coordinate. A reduction to the observed features remains possible. |

## Fresh data and fixed decoders

Use the archived P5p FULL and SUFFIX GRUs and their training normalization,
and the same acquired P0d base networks and P5m directions. Collect 48 fresh
batches of 128 lives per substrate with P5m mixed susceptibility and tags
80000–80047. Imposed repair follows active probe 6. At active probe 8 use
the frozen controller's state, with its canceled-slot token after probe 6.
Use clear probe 9 candidate errors as the binary target, including when
the original agent abstains. No optional repair acts before the target.
Keep batches 0–23 for fitting and 24–47 for evaluation.

Fit four logistic decoders with mean binary log loss plus .001 times
squared coefficient norm, standardized per column from training, and
LBFGS at most 80 iterations. Standard deviation floor .001. FULL-H gets
the entire current 24-unit FULL controller state plus the two complete
post-repair observed probe vectors (integrity coordinate, margin,
abstention probability, ambiguity, time). SUFFIX-H uses SUFFIX controller
state and the same observed probes. SUFFIX-X uses those observed probes
alone. FULL-X uses all eight observed probe vectors. The main reference
is the lower realized held-out Brier loss of SUFFIX-H and SUFFIX-X,
an optimistic comparison. FULL-X is an equally informed ordinary
statistical comparator. The underlying base state carries through repair
in all cases. No label, latent class, wear or future observation enters
any decoder input. Report a descriptive second use, accepting candidate
reports at a fixed risk threshold .2 for +1 correct, −4 wrong, and
0 abstain on the archived outcomes. This is an offline forecast-based
decision and leaves the running agent's trajectory fixed.

## Fixed intervention and gates

From the frozen learned repair head compute its action-contrast row
`w_repair - w_defer` and the corresponding unit direction u. Replace each
test state's projection on u with its training mean. For comparison,
apply the same signed displacement magnitude along each of 16 independently
seeded random unit directions and average their losses. Hold the suffix
inputs, fitted decoder, target and other coordinates fixed in the
directional intervention. Do not clip. Report the fraction of states
with out-of-range coordinates under each intervention family. This
off-manifold measure limits inference about natural state transitions.
Repair choice changes under projection are a manipulation check because
the tested direction is defined by the repair readout itself. The
independent question is whether the error decoder loses predictive value
specifically when that same direction is removed.

Require finite complete records, valid P5m collection and at least 700
clear test targets with 50 errors, across all eight. Above that:

- Transfer passes if FULL-H improves over best suffix by >=.00015 Brier.
- Specificity passes if loss under the repair-direction intervention
  exceeds mean loss under the equal-norm random perturbations by >=.0001.
- Both in >=6/8 gives SHARED_PREDICTIVE_DIRECTION_DISCOVERY. Transfer
  alone in >=6/8 gives LATENT_TRANSFER_WITHOUT_SHARED_DIRECTION_CREDIT.
  Otherwise NOT_DEMONSTRATED. Missing validity gives UNDETERMINED.

Pre-data expectations are .95 validity, .45 transfer and .45 joint.
Report FULL-X comparison and actual magnitudes separately. The observed
direction is a property of a supplied linear output and a learned state.
A positive result is bounded causal access for two outputs. It would need
a second live behavior, separate information requirements, closed-loop
evaluation and appropriate alternatives to meet the stronger ACO criterion.

Q-EXIST tests accessibility, Q-LEARN concerns the fitted new readout,
Q-CAUSE the targeted readout intervention, and Q-VALUE the held-out
forecast advantage. The study uses simulated variables and keeps operator
control outside the world and objectives.
