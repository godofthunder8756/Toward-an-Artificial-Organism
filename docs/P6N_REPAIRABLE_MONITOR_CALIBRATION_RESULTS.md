# P6n repair of a vulnerable observer component

**JOINT OBSERVER GATE PASSES IN 8/8 IN RECURRENT REPLAY.**
Repairing a calibration value in the carrier preserves the
second detector's ability to interpret its own readings.
Calibration-only swaps carry the effect at fixed current data
and raw witness. The design was frozen at `45354146`.

| Early repair and later calibration | Calibration squared error | Overwrite / erasure AUROC | Late carrier error removed |
| --- | ---: | ---: | ---: |
| Own early repair | .00064 | .9203 / .9756 | 18.30% |
| Yoked early repair | .02812 | .8327 / .8483 | 10.98% |
| Own history with yoked calibration | .02812 | .8327 / .8483 | 10.98% |
| Yoked history with own calibration | .00064 | .9203 / .9756 | 18.30% |
| Zero calibration | .13950 | .6143 / .5779 | −11.38% |

Paired AUROC gains are .09985 for overwrite and .11410 for
erasure. The calibration-only swaps reproduce those gains at
the displayed precision. The stricter late data-repair benefit
passes in 4/8. The pulse estimator and the ordinary mean of
reference-pulse errors produce median squared errors of .00043
and .00041. The calibration channel, lesion, and sensor
offset are supplied. This shows recovery of a component of an
observer with a conventional interpretation.

The first launcher stopped while serializing the human-readable
report after saving all eight raw results and artifacts. The
writer fix at `2e50126e` changes a single serialization line.
The original arrays and scored rows were preserved and match
the rerun exactly. The corrected runner also replayed the
entire assay independently.
