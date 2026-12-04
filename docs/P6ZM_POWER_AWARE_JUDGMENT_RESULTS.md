# P6zm judgment reliability with explicit physical power history

The route-aware reader missed the joint reliability and utility
criterion in all eight substrates in both laws, for both the
balanced set of forced routes and the learned route. The design
was frozen at `d776d44b` and evaluated at `c59c3edb` after its
upstream analysis was archived.

| Shifted reader on the learned route | Brier | Conflict Brier | Query utility |
| --- | ---: | ---: | ---: |
| Route-aware refit | .01289 | .13419 | .98646 |
| Frozen inherited reader | .01074 | .08105 | .98596 |
| Refitted current evidence | .01300 | .13237 | .98685 |
| Analytic cue shrinkage | .01370 | .13591 | .98646 |
| Route-aware with power history swapped | .01265 | .13694 | .98685 |

Swapping the recorded power variables at fixed answers and read
values changed about .10% of decisions on the learned route
under shift. The paired Brier gain against the strongest reader
was −.00081 and the utility difference was −.00060. On the four
forced routes, the aware model had lower aggregate shifted Brier
than the frozen reader but greater Brier on conflicting answers.
The matched-refit controls and within-stratum swap do not support
a reliable gain from this explicit physical history.

The archive already compensates for mean decay. These new readers
use the actual power assignment to estimate residual noise above
that compensation. The result concerns the fitted readout and the
physical evidence in this assay.

[Frozen protocol](P6ZM_POWER_AWARE_JUDGMENT_PROTOCOL.md) ·
[Full report](../lab/p6zm_power_aware_judgment/audit/REPORT.md)
