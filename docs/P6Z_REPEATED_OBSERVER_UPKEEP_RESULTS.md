# P6z three-window observer upkeep with replenishment

The learned horizon policy missed the combined timing criterion
in all eight substrates under both access laws. Under shift it
had .00387 lower weighted calibration error than the strongest
prospective timing control at the paired median, and .00483
higher final error. The initial design was frozen at `04098752`.
Two integration fixes culminated in `f81789bc` before outcomes
were recorded. They reconstruct the original live sensor offset
from frozen world seeds and validate the archived absolute error.

| Shifted policy | Weighted MSE | Final MSE | Mean active tokens | Late detector Brier |
| --- | ---: | ---: | ---: | ---: |
| Learned horizon | .10042 | .10288 | 1.23828 | .25322 |
| Tuned greedy | .10601 | .13418 | 1.22852 | .28816 |
| Reserve one | .10383 | .09541 | .96940 | .24886 |
| Balance hidden | .11171 | .10994 | .81380 | .25716 |
| Exact hindsight | .06642 | .06788 | 1.48438 | .23200 |

Each row shares its starting supply and replenishment across
policies. Unused tokens count as dummy work in the accounting.
The resulting active upkeep counts differ. Replacing the
balance input with one, while keeping each action's actual
feasibility, changed 18.58% of window decisions on matched
access and 14.87% under shift. Hindsight establishes headroom
if future events are supplied. Achievable headroom from the
available evidence remains open.

Calibration decisions and wear occurred in branching replay.
The diagnostic applied the terminal calibration to archived
live P6x readings, using the same raw carrier contribution and
faults for every arm. The task queries and world decisions
remain archived outputs.

[Frozen protocol](P6Z_REPEATED_OBSERVER_UPKEEP_PROTOCOL.md) ·
[Full report](../lab/p6z_repeated_observer_upkeep/audit/REPORT.md)
