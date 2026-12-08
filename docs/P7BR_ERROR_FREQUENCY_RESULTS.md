# Better residual estimates leave the paid choice unresolved

P7br screened 1,272 fresh offers after paid switches. It forecast the
frequency of next-offer errors and the probability the assessor would
assign without the paid record. Their difference supplied the residual
in the existing factored action score.

| Selected gain per offer | Matched, 708 offers | Shifted, 564 offers |
| --- | ---: | ---: |
| EVENT_RISK | +.000046 | −.000530 |
| EVENT_PRODUCT | +.000403 | −.000430 |
| COVARIANCE | −.000130 | −.000768 |
| PRODUCT | +.000470 | −.000987 |
| DIRECT | +.000605 | −.000430 |
| FIXED renewal | +.001812 | +.000658 |

EVENT_RISK cleared the live-trial margin in zero substrates under
either law. Its two residual heads improved the pooled COVARIANCE
result under both laws. Fixed renewal retained the best mean gain
and lowest regret. The fitted frequency alone also had higher Brier
loss than its fixed development frequency under each law.

## Residual error and the choice margin

The post hoc audit scores the older residual after applying its same
inference bound of [−1, 1]. It also multiplies the residual error by
the measured mean forecast movement under each paid action. The
difference of those weighted terms estimates the error contributed
specifically by the mean residual to the renewal-versus-protection
margin, with all other terms held fixed.

| Residual estimator | Matched MSE | Shifted MSE | Matched contribution to margin MSE | Shifted contribution to margin MSE |
| --- | ---: | ---: | ---: | ---: |
| Bounded directly fitted residual | .121192 | .140047 | .000441 | .000712 |
| Separately learned frequency and baseline | .109114 | .111775 | .000449 | .000636 |
| Fixed frequency and learned baseline | .104889 | .115369 | .000363 | .000701 |

Separate heads reduced marginal residual error. The error they
contributed to the choice margin increased slightly in the matched
cohort and decreased in the shifted cohort. Using fixed error
frequency with the learned baseline improved on EVENT_RISK under
matched noise and fell behind it under shifted noise. The directly
measured gain from selected actions stayed below fixed renewal in
both comparisons. A next test can weight the residual head's
training errors by their effects on the two-action margin.

From `lab/`, run
`..\.venv\Scripts\python.exe -m run_p7br_error_frequency_value --verify`
and `..\.venv\Scripts\python.exe -m audit_p7br_action_sensitive_error`.
The source snapshot is `205e686c`. An independent simulation replay
reproduced all eight archives, their scores and report against 487
source hashes. Both post hoc audits also reproduced independently.

[Frozen protocol](P7BR_ERROR_FREQUENCY_PROTOCOL.md) · [Archived report](../lab/p7br_error_frequency_value/development/REPORT.md) · [Action-margin audit](../lab/p7br_error_frequency_value/development/audits/action_sensitive_error.json)
