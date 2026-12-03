# P6za learned timing from realized continuation losses

Both realized-return learners missed the joint timing gate in
all eight substrates under both access laws. The paired return
learner reduced weighted calibration error at the paired
median and increased final error. The new weather draws kept
the replay independent of the P6z evaluation draws. The
protocol was frozen at `131a3d66`.

| Shifted policy | Weighted MSE | Final MSE | Mean active tokens | Late detector Brier |
| --- | ---: | ---: | ---: | ---: |
| Paired realized return | .09918 | .11866 | 1.42318 | .27568 |
| Absolute realized return | .09824 | .11994 | 1.38867 | .27600 |
| Original learned horizon | .10375 | .10552 | 1.21940 | .25988 |
| Tuned greedy | .10458 | .13346 | 1.22266 | .28192 |
| Reserve one | .11021 | .10197 | .92122 | .25260 |
| Exact hindsight | .06976 | .07295 | 1.47526 | .23211 |

For the primary learner, the paired median gain against the
strongest prospective control was .00254 on weighted error.
Final error was .01833 higher. Within the subset of lives
with the same active token count as the reserve rule, the
paired learner's shifted weighted and final errors were
higher by .01560 and .04980. The policy determines membership
in that subset, so this comparison is descriptive.

The realized targets improve the earlier-window trade-off
at the cost of preserving a late repair. A test of prospective
headroom needs to estimate the best timing available from the
current witness, port cue and ledger. The hindsight bound on
its own cannot identify that headroom. As in P6z, the detector
score uses archived live sensor evidence and the new upkeep
choices run in physical replay.

[Frozen protocol](P6ZA_REALIZED_UPKEEP_RETURN_PROTOCOL.md) ·
[Full report](../lab/p6za_realized_upkeep_return/audit/REPORT.md)
