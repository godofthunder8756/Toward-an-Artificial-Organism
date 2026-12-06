# P7aj discrimination of unreliable readings on aged calibration

ROC area is the fraction of positive-negative disagreement pairs ranked correctly, giving half credit to ties.
The constant forecast uses each contact's actual disagreement rate in the matched development data.
Values are medians on eligible test decisions. ROC area requires both labels in a substrate. This comparison is exploratory.

| Law | Booking | Model | ROC area | Brier gain over development base rate |
| --- | --- | --- | ---: | ---: |
| MATCHED | SCHEDULED | INHERITED | 0.866901 | +0.066178 |
| MATCHED | SCHEDULED | HISTORY | 0.945977 | +0.115597 |
| MATCHED | SCHEDULED | WITNESS | 0.947797 | +0.113434 |
| MATCHED | ACQUIRED | INHERITED | 0.872793 | +0.073876 |
| MATCHED | ACQUIRED | HISTORY | 0.969050 | +0.138113 |
| MATCHED | ACQUIRED | WITNESS | 0.960517 | +0.138347 |
| SHIFTED | SCHEDULED | INHERITED | 0.789981 | +0.042875 |
| SHIFTED | SCHEDULED | HISTORY | 0.913427 | +0.142204 |
| SHIFTED | SCHEDULED | WITNESS | 0.899217 | +0.135646 |
| SHIFTED | ACQUIRED | INHERITED | 0.782223 | +0.046273 |
| SHIFTED | ACQUIRED | HISTORY | 0.925472 | +0.144425 |
| SHIFTED | ACQUIRED | WITNESS | 0.931844 | +0.144483 |
