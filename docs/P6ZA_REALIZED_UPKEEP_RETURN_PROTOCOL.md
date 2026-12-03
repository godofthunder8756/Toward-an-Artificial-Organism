# P6za acquired upkeep from realized continuation costs

P6z beat the greedy policy's final calibration error. Its
learned horizon missed the reserve rule's final calibration
and the combined comparative criterion under both access laws.
Its fitted backup uses the minimum of separately estimated
conditional future costs. Test the same physical replay and
the same action information with targets based on what happens
after the policy actually acts.

Start at the final window and fit all four actions. Work
backward through the complete development tree. For each
feasible branch, evaluate the already fitted continuation on
that actual branch and train on its measured weighted loss.
The actor receives the same evidence as in P6z. The regressors
retain the same features, regularization, and dimensions.
A second method fits the loss difference to waiting in the
same development world. Waiting has known incremental loss
zero by construction and remains legal. The paired fit can
cancel some common disturbance in the regression target.

Use the same four P6z development weather draws for all three
learned policies. Retune greedy and reserve penalties using
P6z's separate validation draws. Evaluate new weather draws
34400 and 34500 with the same matched and shifted laws. As in
P6z, apply terminal calibration to the archived P6x sensory
evidence while holding the carrier and faults fixed. Keep the
exact hindsight comparator for realized headroom.

The primary candidate is paired realized return. To progress
to a live test it must improve weighted error by .004 and final
error by .003 relative to the strongest of original horizon,
tuned greedy and tuned reserve, in at least six of eight
substrates. The unpaired realized-return method diagnoses the
effect of changing the backup alone. Report per-window and
terminal loss, late detector Brier, and active token use. Also
report a descriptive per-life paired comparison restricted to
equal active token counts. That subset is policy-selected and
carries no independent causal interpretation.

Q-EXIST retains the same feasible action tree. Q-LEARN tests
backward fitting with measured returns. Q-CAUSE tests whether
equal inputs and changed return targets improve timing.
Q-NECESSITY/VALUE compares with the original and simple policy
controls. Prior probability for the shifted primary gate is .35.
