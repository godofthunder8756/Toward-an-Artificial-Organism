# P6zb prospective upkeep with explicit sensor beliefs

**Engineering discovery.** P6z and P6za found that reserving a
token gave stronger final calibration than the learned policies.
Hindsight had a larger advantage. Test whether an explicit model
can recover a useful part of that advantage without seeing future
wear, access, truth, replenishment or reference measurements.

Use the P6z action tree, cost weights and two evaluation laws.
Track independent beliefs about the two calibration offsets and
the persistent port regime. Initialize offset beliefs from the
first witness, increase their variance at each drift step, and
update with a reference pulse only after paying. Use a Gaussian
approximation and cap predicted mean offsets at physical limits.
Update the regime belief from the visible port bit and noisy
cue. Plan by drawing hypothetical future windows from the matched
law. Use 16 paired scenario samples at each remaining forecast
depth. At the final window minimize posterior expected loss over
feasible actions. All parameters and draws are supplied.

Compare the prospective policy to two versions of the same
planner. One discards prior port evidence before each window,
retaining the same current cue and offset belief. The other gets
the current true offset at each window, including hypothetical
windows in its own forecast. It never gets the actual future.
Its performance is a privileged comparator, with no optimality
claim. Also compare the original horizon, paired realized return,
tuned greedy, tuned reserve-one and exact hindsight policies.
Use the original four development draws and tuning split for the
inherited comparators. Use fresh matched and shifted streams
34600 and 34700 for the eight inherited substrates. Late sensor
scores reuse the P6z held-carrier evaluation. All arms share
available tokens, with unused tokens charged as dummy work.
Report actual paid spend separately.

The main criterion is .004 lower weighted calibration loss and
.003 lower final loss than each unprivileged P6za comparator, in
six of eight substrates under each law. Report median gains against
the strongest comparator on each substrate. Test port-history use
at fixed current measurements, offset beliefs and available tokens
by replacing only the current regime posterior with its memoryless
counterpart at the decision. Report flips on the prospective policy's
own paths before divergence. Verify causal timing by perturbing all
future fields and current unpaid measurements while holding the
visible decision input fixed.

| Admission | Answer |
| --- | --- |
| Q1 | Seek repeated regulation of the system's future fault observer. |
| Q2 | Does supplied probabilistic lookahead beat strong comparable policies using available evidence? |
| Q3 | Miss .004 weighted or .003 final gain against a prospective control in either law. |
| Q4 | Same replay and information timing with fixed reserve, prior learned policies and port-memory intervention. |
| Q5 | P6z and P6za miss the gate, while exact hindsight leaves room. |
| Q6 | Transfer the successful policy into real carrier windows, with independent belief and final-observer interventions. |
| Q7 | Compare privileged current sensing and hindsight to locate where information or planning still binds. |
| Q8 | Explicit replay of the existing physical assay with causal evidence restriction. |
| Q9 | Engineering prerequisite for repeated regulation. |
| Q10 | Prospective policy value and causal use of port history in replay. |
| Q11 | Tests scheduling of an observer. Acquisition and lifetime self-organization stay open. |
| Q12 | Physics, belief channels, numerical planner and access remain supplied. |
| Q13 | Tests whether a richer observer state and future model improve the same repair interface. |

Q-EXIST uses the existing feasible tree. Q-LEARN concerns inherited
policies only. Q-CAUSE intervenes on the prospective port belief.
Q-NECESSITY/VALUE evaluates calibration and sensing against the
simple controls. Prior for the main shifted criterion is .40.
