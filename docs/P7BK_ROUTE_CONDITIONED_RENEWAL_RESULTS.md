# P7bk increases paid sensing after rewiring

The frozen comparison covered 1,839 eligible held lives across eight substrates,
two noise laws and two booking procedures. Each arm used the same charged
carrier, world reader, motor and incumbent allocator. ROUTED learned the
evaluation value of a new measurement from post-switch offers. POOLED trained
on all funded offers. MEAN used a constant development credit after switching
and FROZEN kept the inherited scores.

| Arm | Probes after funded switches | Mean Brier improvement per purchase | Original earnings-funded probes | Protection-dependent first probes | First probes that changed later wiring |
| --- | ---: | ---: | ---: | ---: | ---: |
| ROUTED | 869 / 3,023 | .001388 | 6 | 2 | 1 |
| POOLED | 698 / 3,042 | .003620 | 4 | 1 | 1 |
| MEAN | 569 / 3,083 | .001012 | 6 | 2 | 2 |
| FROZEN | 579 / 3,094 | .001351 | 5 | 2 | 1 |

The Brier column pools the signed next-offer improvement attributable to the
new record over each arm's actual purchases. Positive values indicate lower
error. The arms can reach different offers after they start choosing different
work. ROUTED took 28.7% of its funded post-switch offers, compared with 18.7%
under FROZEN. Its purchases in the shifted scheduled cohort increased mean
Brier loss by .000963 per purchase. POOLED had the largest mean improvement per
purchase in each of the four law and booking combinations.

## Matched-offer audit

The post hoc audit replayed the inherited policy's trajectories and measured
the value of buying a probe at each of its 3,094 funded post-switch offers.
The same one-unit probe was tested with and without its new record at fixed
next-offer error targets. Each policy chose independently on these same
offers. The audit reproduced the inherited funded-offer and purchase counts
for every archived life.

| Arm | Would buy | Mean Brier improvement per selected probe | Value prediction RMSE |
| --- | ---: | ---: | ---: |
| ROUTED | 895 | .000982 | .042919 |
| POOLED | 722 | .004378 | .034045 |
| MEAN | 562 | .001195 | .032833 |
| FROZEN | 579 | .001351 | — |

Of the 3,094 available probes, 1,398 improved the next assessment and 1,358
worsened it by more than .000001. POOLED again selected the most useful set
on average. Its score predicted the sign of the Brier change on 52.8% of
offers that crossed that threshold. MEAN had the lowest value prediction
RMSE. The ranking of purchases and the calibration of the predicted gain
therefore provide different evidence about the policies.

[Matched-offer data](../lab/p7bk_route_conditioned_renewal/discovery/audits/matched_probe_value.json)

## Same-life return

All four arms recorded zero second assessment returns through a changed
physical address or earlier probe time, including both tested follow-up
offers. The strict path and the protection-dependent second-return path each
had zero qualifying cases. The observed wiring and protection effects were
separate. The first-probe events below use the initiating world round and
zero-based row in the paired archive.

| Case | Arms | Observed path |
| --- | --- | --- |
| 6300 matched acquired, offset 7041, row 2748, round 14 | ROUTED, MEAN, FROZEN | Paid protection enabled an earnings-funded first probe. |
| 6307 matched acquired, offset 7013, row 360, round 13 | All four | Paid protection enabled an earnings-funded first probe. |
| 6304 shifted scheduled, offset 7004, row 463, round 15 | ROUTED, MEAN | The first probe changed wiring at the first follow-up offer. |
| 6306 matched scheduled, offset 7000, row 13, round 13 | POOLED, MEAN, FROZEN | The first probe changed wiring at the second follow-up offer. |

The matched acquired protection cases extend the upstream P7bj result to
acquired booking under the matched law. The open N5 question is whether the
same protection-dependent, earned record can change a subsequent sensing
path and drive another paid evaluation return during ordinary operation.

The [earned second-probe audit](P7BK_EARNED_SECOND_PROBE_AUDIT.md) finds two
distinct scheduled lives where both branches could afford a second probe
and a physical port rescue verified a new assessment return. One life
chose the beneficial probe without intervention. The reciprocal causal
tests on the choice itself leave the registered timing criterion open.

## Reproduction

The result uses the frozen design `d3dde850`. The source and archive verifier
checked 474 source files, verified all eight archive hashes, rescored the
arrays and reproduced the report. The same check passed in a fresh LF
checkout with 21 source files verified against their frozen line-ending
equivalents. Independent simulation replay reproduced every archived
array, score and the report. The local test suite passed 576 tests.
Run these commands from `lab/` with the environment described in the handoff.

```powershell
..\.venv\Scripts\python.exe -m tools.verify_handoff_study p7bk --check-archives
..\.venv\Scripts\python.exe -m tools.verify_handoff_study p7bk
..\.venv\Scripts\python.exe -m audit_p7bk_matched_probe_value
```

[Frozen protocol](P7BK_ROUTE_CONDITIONED_RENEWAL_PROTOCOL.md) · [Full report](../lab/p7bk_route_conditioned_renewal/discovery/REPORT.md)
