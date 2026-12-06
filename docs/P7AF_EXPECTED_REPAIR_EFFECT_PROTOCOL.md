# P7af learn the expected movement from one's own corrective command

Route selection alone leaves the corrective movement to a previously
trained controller. Test whether explicitly predicting the effects of
its own candidate repairs lets the carrier choose both a destination
and a sign. The predicted movement should reduce the measured departure
from the previous register reading.

Use the same four-round carrier, booked quick probe and physically
retained response as P7ac. Use the same current two-contact read circuit
as P7ae. During development, physically force once on each paired state
all four combinations of actuator address and signed .18 command.
All four share the same actual probe, starting data, world conditions
and two-unit booking. The learner predicts the immediate change in the
addressed noisy voltage for each candidate, using the actual post-repair
read minus the observed damaged value. Factor the model into a midpoint
offset and a command slope for each addressed actuator. Train the slope
on the paired observed voltage difference across the two signs. Train
the shared offset on their mean. Bound the fitted slope to [0, 1.4] and
the offset to [-.15, .15] at deployment. All values use the normalized
register coordinates and the same measurements as the paired motion
targets.

`MOTOR` learns from the noisy current observations and stored probe
readouts. `CURRENT` learns the same targets, omitting the probe record
from its features. Choose the candidate that predicts the greatest
reduction in squared error from the earlier noisy register reading.
Compare direct signed displacement, direct prediction from the product
of the command and receipt, and the inherited gain route and inherited
ordinary command. The inherited command has its original magnitude.
All newly signed candidates have equal magnitude and reserve the same
actual world-funded work. Test both scheduled and acquired quick buys.
Use paired physically forced endpoints to verify that each live command
does what the selected candidate would do at the same state.

Divert the physical probe record with starting data, probe and charge
matched. Restore only the paired receipt readout and recover the
original sign, route and subsequent effects. Report actual voltage
forecast error, immediate restoration against the physical pre-wear
state, terminal register error and earned payments separately.

Develop on matched offsets 5610–5615. Test on fresh 5620–5625 under
both laws on eight substrates. A substrate needs 25 booked lives for
each of the following criteria.

- The receipt improves learned immediate movement prediction by at
  least .0004 MSE relative to the equal-experience current-only model.
- The receipt diversion changes the sign or address of at least .10
  of the repairs, and changes final register error in at least .02.
- Immediate physical reconstruction loss improves by at least .001
  over each equal-magnitude current-only, direct and need alternative.
- Final truth-relative error improves by at least .01 over each of the
  three equal-magnitude alternatives and the inherited command.

Require six of eight for each criterion under each law. The estimated
pass probabilities for both laws in the scheduled assay are .75, .60,
.45 and .25 respectively. For the acquired assay use .65, .50, .35 and
.15. Treat a useful direct motor estimate as an architectural control,
and report its absolute error separately from the trained gain over
`CURRENT`. The candidate signs, sensor placement, physical integrator
and preservation target remain supplied.

| Admission | Answer |
| --- | --- |
| Q1 | Can the carrier learn a usable prediction of what its own prospective paid corrective pulse will do? |
| Q2 | Test actual counterfactual movement and interrupt the physically retained evidence before fixing its command and destination. |
| Q3 | History may add no predictive value, or its use may leave actual continuity unchanged. |
| Q4 | Same-information direct response, same-experience current-only, signed need and inherited command. |
| Q5 | P7ac and P7ad saw useful actuator identification with weak ongoing benefits. |
| Q6 | Learn to combine sensory consequences of the system's own commands with the state it is trying to restore. |
| Q7 | Distinguish forecast calibration, physical use, immediate restoration and continuing integrity. |
| Q8 | Learn a signed motor readout on the paid repair mechanism already embedded in the live carrier. |
| Q9 | Test an operational model of the system's own action, measured separately from the content being protected. |
| Q10 | Bounded functional discovery. |
| Q11 | Couples N4 evaluation to actual regulation of later first-order data and reports the N5 effect independently. |
| Q12 | Integrator, fixed action magnitude, candidate destinations and pre-wear comparison are specified by the experiment. |
| Q13 | Learn when forecast uncertainty warrants changing work, and test delayed access if this mechanism restores data at the margin. |
