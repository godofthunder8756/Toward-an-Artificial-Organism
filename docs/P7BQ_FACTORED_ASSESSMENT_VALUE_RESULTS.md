# Direct and factored gain both trail the fixed action

P7bq trained on 706 funded offers and scored newly simulated outcomes
on 1,323 further offers after real rewiring. The forecast-movement,
residual and covariance components reproduced the signed Brier gain for
each physical branch and draw. All fitted scorers read the same cues.

| Selected gain per offer | Matched, 707 offers | Shifted, 616 offers |
| --- | ---: | ---: |
| COVARIANCE | −.000597 | −.000397 |
| PRODUCT | −.000019 | +.000383 |
| DIRECT | −.000751 | +.000298 |
| FIXED renewal | +.000483 | +.001201 |

The product model without the learned covariance term had the highest
mean gain of the learned scorers in both cohorts. Fixed renewal had
the lowest regret. COVARIANCE cleared the proposed live-trial margin in
zero substrates under either law.

## Which fitted quantities limit the choice

The exploratory split-draw audit replaced one set of learned moments
with the measured moments from the first 12 held draws. It scored
the changed choices against the independent last 12 draws of those
offers. The replacement values were available to the audit.

| Quantities replaced | Matched mean gain | Shifted mean gain |
| --- | ---: | ---: |
| None | −.000981 | −.000220 |
| Forecast movement | −.000159 | +.000480 |
| Error residual of the withheld-record forecast | +.000132 | +.001139 |
| Conditional covariance | −.000765 | −.000037 |
| All moment sets | +.002428 | +.002802 |
| Fixed renewal on the same evaluation draws | +.000263 | +.001077 |

The residual replacement gave the largest mean improvement among
individual replacements. Replacing all moments cleared the .001 gain
and 40-offer thresholds on six substrates under each law and on five
of the same substrates under both. The estimated moments still depend
on how the hidden plant and completed purchase varied at the offer.
This gap motivates a separately trained estimate of the event frequency
and the forecast that would have been available without the record.

From `lab/`, run
`..\.venv\Scripts\python.exe -m run_p7bq_factored_assessment_value --verify`
and `..\.venv\Scripts\python.exe -m audit_p7bq_moment_replacement`.
The source snapshot is `90504f12`. Independent replay reproduced all
eight archives, their scores and the report against 483 source hashes.

[Frozen protocol](P7BQ_FACTORED_ASSESSMENT_VALUE_PROTOCOL.md) · [Archived report](../lab/p7bq_factored_assessment_value/development/REPORT.md) · [Replacement scores](../lab/p7bq_factored_assessment_value/development/audits/moment_replacement.json)
