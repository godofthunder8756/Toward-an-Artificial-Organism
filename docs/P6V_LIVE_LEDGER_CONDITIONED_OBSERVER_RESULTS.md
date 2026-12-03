# P6v live observer conditioned on its maintenance record

The early action and the current remeasurement event improved
live fault assessment in all eight substrates under both access
laws. The joint live query and payoff criterion passed in zero
of eight under either law. The protocol was frozen at `53842b75`.

| Fault detector | Matched Brier | Shifted Brier |
| --- | ---: | ---: |
| Maintenance context | .16674 | .20677 |
| Raw discrepancy | .18627 | .22440 |
| Swapped maintenance context | .20343 | .24239 |

Swapping only the context at the same observation changed
11.33% and 8.33% of threshold alarms under matched and shifted
access. With identical late spend, it changed 13.80% and 9.51%
of repair assignments. The paired median shifted Brier gain
against the strongest reader control was .01917. At the same
spend, the median query gain against the strongest paired
control was zero and payoff was lower by .00065.

The live early action still came from the actuator record.
Fresh remeasurement remained a supplied event. The run used
six batches of 128 worlds per law and substrate.

[Frozen protocol](P6V_LIVE_LEDGER_CONDITIONED_OBSERVER_PROTOCOL.md) ·
[Full report](../lab/p6v_live_ledger_conditioned_observer/discovery/REPORT.md)
