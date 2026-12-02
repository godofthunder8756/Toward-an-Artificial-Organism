# P5u train active restoration for the decisions the carrier supports

2026-12-02. Engineering discovery. P5t found large reconstruction gains
with less reliable net-payoff recovery. Freeze this follow-up before
training or collecting new evaluation trajectories.

| Admission question | Answer |
| --- | --- |
| Q1 | Can an active maintainer learn to preserve the function of a live shared state? |
| Q2 | Does training on the downstream readouts improve realized recovery after partial erasure? |
| Q3 | Failure against the erased and reconstruction-only conditions defeats the proposed behavioral-restoration advantage at the frozen margin. |
| Q4 | Use the identical reconstruction-only architecture, linear restoration, intact reference and passive erasure. |
| Q5 | P5t found better coordinate reconstruction than linear restoration, with weaker payoff evidence. |
| Q6 | Study allocation and activation of a functionally useful maintainer after value is demonstrated. |
| Q7 | Test whether passive robustness, state-dependent risk or the chosen readouts absorb the effect. |
| Q8 | Reuse the frozen carrier, both heads, training artifacts and exact cost formula. |
| Q9 | Bounded active maintenance for functional readout. |
| Q10 | Supplied damage mask, training objective and trigger. Endogenous maintenance and organizational closure require separate evidence. |
| Q11 | Tests a Layer 0 upkeep precursor for the candidate shared evidence path. |
| Q12 | The restorer receives only surviving live state and its mask. Offline training can see clean states and recorded later inputs. |
| Q13 | A positive result would support the importance of function-specific maintenance compared with coordinate fidelity. |

Use the same eight P5t substrates, P5r development trajectories, four
50%-erasure masks per training state, MLP, AdamW settings, 12 epochs and
weight initialization as P5t. The only learned recipe change is loss.
For a corrupted slot-6 state, fill missing coordinates with the restorer's
output. Run the **frozen** repair token and observed slots 8–9 through
both the restored and original state during offline training. Penalize
the difference in repair action advantage and the difference in the
report error logit for both possible optional action flags, with equal
weights after dividing by the standard deviation of each intact output
(minimum .1). Add .1 times the P5t masked state MSE. The later observations
and clean state are training teachers only. At deployment, repair still
occurs before those subsequent observations and preserves surviving
coordinates. The original P5t MLP and ridge are loaded from their saved
weights without retraining. No task outcomes or source state are supplied
to the live restorer.

Evaluate 12 new paired batches of 128 per substrate and arm, world tags
80500–80511. Use P5t's complete live environment, half-erasure and two
output decisions, with INTACT, ERASE, RIDGE, RECONSTRUCTION and FUNCTIONAL.
All three restorers pay the same fixed .02 payoff debit. Measure total net
payoff over original slots 10–17, report paired batch uncertainty and
erased-coordinate MSE. Require valid opportunity accounting, finite
states/payoffs, preserved survivor coordinates and shared masks.

Use the following joint per-substrate gate: INTACT minus ERASE >= .02,
FUNCTIONAL minus ERASE >= .02 after debit, and FUNCTIONAL minus
RECONSTRUCTION >= .01. Six of eight gives FUNCTIONAL_RESTORATION_DISCOVERY.
If validity passes and damage room is adequate in six but the joint gate
fails, report FUNCTIONAL_RESTORATION_NOT_ESTABLISHED. Inadequate room
gives NO_RESTORATION_ROOM, and technical invalidity gives UNDETERMINED.
The ridge contrast is reported as a stronger reduction check. Subjective
pre-data expectations are .95 validity, .70 damage room, and .35 joint.

Q-EXIST tests the supplied restoration paths. Q-LEARN concerns the
restorer fitted to readout behavior. Q-CAUSE compares disabling
restoration and changing the training signal under identical damage.
Q-VALUE is actual net return. The experimental trigger and maintenance
process are fixed at deployment. This makes no claim of self-organized
reconfiguration of upkeep. Only simulated state and objectives are used.
