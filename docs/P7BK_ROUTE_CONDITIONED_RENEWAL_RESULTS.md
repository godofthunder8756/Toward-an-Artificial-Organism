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

## Reproduction

The result uses the frozen design `d3dde850`. The source and archive verifier
checked 474 source files, verified all eight archive hashes, rescored the
arrays and reproduced the report. The local test suite passed 576 tests.
Run these commands from `lab/` with the environment described in the handoff.

```powershell
..\.venv\Scripts\python.exe -m tools.verify_handoff_study p7bk --check-archives
..\.venv\Scripts\python.exe -m tools.verify_handoff_study p7bk
```

[Frozen protocol](P7BK_ROUTE_CONDITIONED_RENEWAL_PROTOCOL.md) · [Full report](../lab/p7bk_route_conditioned_renewal/discovery/REPORT.md)
