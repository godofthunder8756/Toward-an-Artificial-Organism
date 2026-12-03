# P6u uncertainty about the observer's own calibration

**FULL COMPARATIVE GATE MISSES IN BOTH LAWS.** The learned
uncertainty estimate improves prediction of calibration
error and influences the damage alarm. Simpler grouped
uncertainty and direct context detection both yield better
fault Brier scores. The design was frozen at `137ea4cc`.

| Input to shifted detector | Fault Brier | Overwrite / erasure AUROC |
| --- | ---: | ---: |
| Absolute discrepancies | .22701 | .6908 / .7181 |
| Action- and remeasurement-group variance | .20817 | .7252 / .7599 |
| Direct same-context detector | .20623 | .7318 / .7630 |
| Learned calibration-risk forecast | .21502 | .7124 / .7425 |
| Risk swapped within groups | .21798 | .7103 / .7368 |

The fine risk estimate reduces shifted calibration-risk MSE
from .01070 to .00899 at the median. Permuting only its value
within the same action and remeasurement groups changes 6.77%
of threshold alarms and worsens Brier by .00303 at the
paired median. This demonstrates sensitivity to additional
evidence at fixed raw residuals. It leaves a strong reduction
to control context and a simpler group-based readout.

Only archived actions are scored. The analysis harness
transports the first-window evidence, with no added
maintained memory or new live action. Both trained readouts,
risk estimates and information-matched swaps replay.
