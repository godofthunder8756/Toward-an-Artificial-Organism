# Training on the action margin still trails fixed renewal

P7bs compared three ways to correct the incumbent scorer's predictions
on 1,210 fresh funded post-switch offers. PROJECTED optimized the
forecast-weighted residual correction. UNWEIGHTED fit the same target
components without the weights. MARGIN fit the scalar correction
directly.

| Selected gain per offer | Matched, 628 offers | Shifted, 582 offers |
| --- | ---: | ---: |
| PROJECTED | −.000942 | −.000555 |
| UNWEIGHTED | −.000630 | +.000154 |
| MARGIN | −.001489 | −.001015 |
| COVARIANCE | −.000943 | +.000152 |
| PRODUCT | −.000254 | +.000113 |
| EVENT_RISK | −.000641 | −.000308 |
| DIRECT | −.000875 | +.000039 |
| FIXED renewal | −.000019 | +.001416 |

The projected correction reduced shifted-law margin MSE from .004353
for COVARIANCE to .002715. Its selected gain fell in that cohort,
and matched-law margin MSE increased slightly. Fixed renewal had the
lowest margin MSE and highest selected gain under each law. The
strongest controls were not beaten at the required margin in any
substrate. These are fixed-offer comparisons. The result motivates a
live test of whether direct access to a maintained record's source can
guide continued work at a changed physical port.

From `lab/`, run
`..\.venv\Scripts\python.exe -m run_p7bs_decision_weighted_residual --verify`.
The source snapshot is `b4dd5fa5`. An independent replay reproduced all
eight archives, every score and the report against 490 source hashes.

[Frozen protocol](P7BS_DECISION_WEIGHTED_RESIDUAL_PROTOCOL.md) · [Archived report](../lab/p7bs_decision_weighted_residual/development/REPORT.md)
