# P6zd assessment of a particular judgment at fixed answers

The maintained action record changed priced choices at fixed
first-order answers and confidence. It did not improve reliability
and decision utility by the registered margins in any of the eight
substrates under either law. The protocol was frozen at `69686ee1`.

| Shifted reliability reader | Brier | Error at 75% acceptance | Mean utility across price and fallback levels |
| --- | ---: | ---: | ---: |
| Query confidence | .02895 | .260% | .98795 |
| Query confidence and fault evidence | .02818 | .347% | .99090 |
| Also read the maintenance record | .02790 | .260% | .99090 |
| Maintenance record swapped | .02810 | .260% | .99075 |

Swapping only the maintenance context changed 2.33% of priced
choices in matched conditions and 3.32% under shift. The shifted
paired median Brier advantage relative to the stronger confidence
or fault fit on each substrate was −.00027. Utility differences
were −.00013 and −.00016 at the low and high repair prices. The
small favorable difference between marginal Brier medians does
not carry over to the registered paired comparison.

Training used P6v live pairs. Evaluation used P6x live pairs with
exact powered action decoding. The decisions to submit, repair or
defer were scored from the paired archived outcomes. The replay
isolates the effect of changing the risk reader while preserving
both answers, and leaves the live use of judgment reliability open.

The action identity supports fault diagnosis. These tests provide
no reliable evidence that it also describes whether the particular
judgment should be trusted. The next architectural discriminator
is a separately perturbable witness of that judgment's reliability,
with the first-order answer, confidence and reported fault risk
held fixed in both the query and maintenance tests.

[Frozen protocol](P6ZD_JUDGMENT_RELIABILITY_PROTOCOL.md) ·
[Full report](../lab/p6zd_judgment_reliability/audit/REPORT.md)
