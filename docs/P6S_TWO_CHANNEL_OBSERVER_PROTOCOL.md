# P6s maintain observer calibration with two independent drifts

**Engineering discovery.** P6r reduces the earlier calibration
dependency to a simple bias cancellation under one known
offset direction. Test a physical law with two independent
channel offsets and a limited repair budget. No nonzero
linear combination of the two readings can cancel arbitrary
offsets in both channels.

Use one additional orthogonal direction inside the existing
24-coordinate carrier to store the second calibration. Keep
the two cue directions. Provide two initial scalar reference
measurements (one per channel) plus a dummy pulse, and allow a
saved token to obtain the same three late measurements if the
port opens. Per-channel offsets initially vary uniformly on
[−.65,.65] and drift independently between the two windows
as in P6p. Lesions on the two calibration directions occur
independently at the P6p rates. Keep the same port availability
laws, noisy port signal, 96+96 base writes and one timing
token. During the first repair window four slots protect the
two cue and two calibration directions and two slots hold
calibration witnesses. An early token restores one calibration.
Saving the token allows both to be remeasured at an open
port or sent to a dummy at a closed one.

Fit a prospective controller on both actual paired early
actions and the wait outcome. Fit the P6p logistic port
predictor and the conditional linear expected calibration
loss for each action using the four evidence features of
both channels. Compare choosing the larger discrepancy
immediately, always saving, and an external hindsight choice
that knows the actual late calibration errors. The original
detector is refit per architecture on its available measurement
features from the same development cases.

The main hardware controls are UNCALIBRATED (the same two
raw data readings without estimates), CANCEL (the original
normalized sum), ONE_REFERENCE (one data direction and its
known zero reference), and TWO_REFERENCES (both data witness
directions with zero references). TWO_REFERENCES diverts two
late payload contacts to references, using two payload and
four witness contacts. Power its two acquired cue directions
and give up the two other payload contacts when obtaining
both references. ONE_REFERENCE uses one acquired direction
chosen on development and powers four payload contacts, with
two dedicated to the cues and neither calibration protected.
No reference signal is supplied to
the learned calibration arm beyond scheduled reference pulses.
Every arm pays the same capacity, including unused units.

Develop on P6j trajectories and evaluate P6q world histories
with new draws under both physical access laws. With held-fixed
later observations, score both fault AUROCs, the world query
and original task decision agreement after one late repair
at equal cost. Compare both legacy heads with the same
four-payload healthy reference. The first criterion requires
at least .004 lower mean square calibration loss than both
fixed software strategies in six substrates. The second
requires both AUROCs to improve by .03 and the average query
and legacy mismatch to improve by .003 against both same-
readings controls, in six substrates. Report parity with
the direct reference alternatives separately, including
reference costs to payload. Priors are .85 for parity, .5
for acquisition, and .5 for restored value over same-readings
controls under independent drift.

| Admission | Answer |
| --- | --- |
| Q1 | Determine whether a repairable observer can keep two independent calibration quantities under one timing allowance. |
| Q2 | Does acquired internal upkeep preserve usable two-channel observation when single-direction cancellation cannot separate both offsets? |
| Q3 | Fixed scheduling matches, detection or repair fails against matched information, or direct sensing absorbs the role. |
| Q4 | Same raw readings with no estimate or cancellation; two versions of direct reference sensing under equal total contact work. |
| Q5 | P6r finds the simpler invariant sufficient for one-dimensional drift. |
| Q6 | Test the same hardware live with adaptive selection of which observer component receives upkeep. |
| Q7 | Identify whether the bottleneck is resource allocation, calibration error, or interference with world content. |
| Q8 | Two damaged scalar calibrations in the existing carrier and one three-way early scheduling decision. |
| Q9 | Engineering comparison of observer maintenance under two independent sensor faults. |
| Q10 | Conditional functional role and learnability in held-fixed recurrent replay. |
| Q11 | Tests regulation of multiple parts of a future internal evaluator. |
| Q12 | Two-channel sensing law, intervals, sensitivity, and reference availability remain supplied. |
| Q13 | Separates drift geometry reduction from a stronger need for maintaining an observer component. |

Q-EXIST instantiates the full-rank sensing problem. Q-LEARN
fits timing against paired outcomes. Q-CAUSE compares the
same two readings with and without retained calibration.
Q-NECESSITY/VALUE measures reference-vs-payload tradeoffs and
matching-sensor alternatives.
