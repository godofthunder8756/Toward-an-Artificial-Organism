# P6zb causal planning across three upkeep windows

The prospective planner had lower average calibration loss under
both laws, but missed the combined timing criterion in all eight
substrates. The shifted median paired gain against the strongest
control was .00370 on weighted loss, with .01116 higher final loss.
The protocol was frozen at `e68ba54a`.

| Shifted policy | Weighted MSE | Final MSE | Mean active tokens | Late detector Brier |
| --- | ---: | ---: | ---: | ---: |
| Prospective belief | .09362 | .10400 | 1.45247 | .25937 |
| Discard earlier port evidence | .09379 | .10456 | 1.45508 | .25977 |
| Supplied current true offset | .08498 | .09612 | 1.41667 | .25720 |
| Learned horizon | .09921 | .10232 | 1.23503 | .25578 |
| Reserve one | .10371 | .09368 | .94466 | .25446 |
| Exact hindsight | .06702 | .06831 | 1.49284 | .22843 |

On the actual prospective paths, replacing the historical port
belief with the estimate from the current cue changed the middle
decision in 1.17% of matched and 1.37% of shifted lives at the
median. At the final window the current open bit determines
access. Earlier port history has no additional effect there.
Knowing the current true offset helped the supplied planner
under shift. Reserving a token still gave better final calibration
and late detection than that privileged policy. This comparison
uses an approximate planner that assumes the matched law under
shift. The best achievable prospective timing remains unresolved.

The planner tests a Gaussian belief with a supplied physical
model in replay. All arms share available resources, while their
actual active repair counts differ. Fault scores apply replayed
terminal calibration to archived carrier readings.

[Frozen protocol](P6ZB_PROSPECTIVE_UPKEEP_PROTOCOL.md) ·
[Full report](../lab/p6zb_prospective_upkeep/audit/REPORT.md)
