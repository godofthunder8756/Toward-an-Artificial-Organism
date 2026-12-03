# P6s acquired calibration allocation with independent sensor offsets

**TIMING GATE IN 8/8 AND MATCHED-SENSOR READOUT GATE IN
7/8 IN EACH LAW.** The observer maintains two calibration
values inside the same 24-coordinate state. It learns whether
to restore one value or save its token for remeasurement.
The design was frozen at `ec74722c`.

| Shifted mode | Calibration MSE | Overwrite / erasure AUROC | Joint error |
| --- | ---: | ---: | ---: |
| Learned calibration | .05364 | .6984 / .7267 | 3.711% |
| Restore larger discrepancy | .06447 | .6758 / .6779 | 4.183% |
| Always wait | .08187 | .7122 / .7133 | 4.248% |
| Uncalibrated readings | — | .5683 / .5604 | 6.641% |
| Same-readings cancellation | — | .5842 / .5536 | 4.850% |
| One direct reference | — | .8939 / .9044 | 2.523% |
| Two direct references | — | .9103 / .9732 | 1.953% |

Two arbitrary offsets have no nonzero linear combination that
cancels both. The learned scheduler recovers a useful two-channel
observer relative to controls receiving the same raw readings.
Two direct reference measurements do better in the supplied
setting even with two fewer payload contacts. Those measurements
provide separate physical access to the two offsets.

All late candidate repairs are assessed at fixed subsequent
observations. The paired reconstruction, scheduling decisions
and reference comparisons replay exactly.
