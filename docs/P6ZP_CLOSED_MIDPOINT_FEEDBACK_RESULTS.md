# P6zp actual write confirmation changes what the carrier preserves

Replacing the physical readback with the commanded write changed
5.96% of subsequent shifted protection decisions at the median,
and changed the held final cue in the same fraction. The preceding
write choices were identical. Among actual writes without a later
refresh, the replacement changed 6.82% of shifted routes. The
protocol was frozen at `361f214d`.

| Shifted live policy | Joint utility | Query utility | Fault Brier | Cache protected |
| --- | ---: | ---: | ---: | ---: |
| Actual confirmation | .93492 | .98612 | .21121 | 36.72% |
| Command-based plan | .93468 | .98612 | .21197 | 35.64% |
| Physical variance threshold | .93678 | .98734 | .21053 | 50.10% |
| Replace confirmation with its command | .93494 | .98612 | .21163 | 36.91% |

The joint value gate passed in zero of eight under both access
laws. The causal value gate passed in two of eight under each.
The shifted paired median joint difference against the strongest
comparison was −.00098. Replacing confirmation showed a paired
median utility loss of .00002 on the joint objective, while the
median late query and repair change rates were zero.

This is a causal path from the observed outcome of a physical
observer write to the upkeep and retained value of a different
neural direction. The improved-regulation claim remains open.
Both policies had the same measurements, physical costs, and
success signals. The learned routing effect rarely reached the
overt query or repair choice.

[Frozen protocol](P6ZP_CLOSED_MIDPOINT_FEEDBACK_PROTOCOL.md) ·
[Full report](../lab/p6zp_closed_midpoint_feedback/discovery/REPORT.md)
