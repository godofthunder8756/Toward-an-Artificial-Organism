# P5zs maintained internal integrity witness

**MATCHED CARRIER DISSOCIATION IN 8/8.** Using two of six powered
slots for a prospective compressed internal prediction produces
an integrity alarm that changes at identical current carrier and
task logits. The full partial-fault detection rule passes in 2/8,
short of six. The design was frozen at `96064c06`.

| Condition | Median alarm rate |
| --- | ---: |
| Healthy | 10.35% |
| Six-coordinate donor overwrite | 60.60% |
| Unseen six-coordinate zeroing | 50.59% |
| Witness swapped, data unchanged | 99.02% |
| Whole data carrier swapped, witness unchanged | 98.83% |
| Both data and witness swapped together | 10.35% |

The two memorized values are lossy projections of the carrier
expected after nominal operation. Swapping only those values
changes the alarm while the full task carrier and both task scores
stay identical. The reverse comparison transplants the same data
state with its matching witness and restores the alarm rate to
baseline. This produces false alarms and missed identity violations
under independent interventions. It demonstrates the functional
dissociation of supplied internal bookkeeping from instantaneous
state or task confidence.

Witness AUROC is .7864 for partial overwrite and .7274 for unseen
zeroing. The same learned projections and a fixed discrepancy sum
give .7850 and .7251, respectively. Calibration contributes little
to ranking. Predicting a subsequent decision flip is weaker and
depends on fault family. Witness AUROC is .8283 for overwrite flips
and .7468 for zeroing flips. A confidence control that can read the
later frozen scores gets .7803 and .8781. The detector does not
receive those later observations. Giving up two data slots costs
.76 percentage points in joint agreement at the paired median.

This is a constructive integrity mechanism, comparable to internal
error detection. It does not establish independent emergence of a
higher-order representation or a benefit to the whole agent. The
witness measures consistency with the carrier's own expected
trajectory. Every fit, intervention, readout and alarm score
reproduced exactly on the archived 8,192 intact test observations
and simulated fault conditions.
