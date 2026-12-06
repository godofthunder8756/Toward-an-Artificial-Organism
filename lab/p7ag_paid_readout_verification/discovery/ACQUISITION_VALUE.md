# P7ag value of an independent read by actual primary disagreement

Each booked pair buys either the actuator probe or an independent reading at the same price.
Group pairs by observed disagreement in the forced independent-read branch.
Disagreement is unavailable before purchase. The four rate and gain columns are substrate medians.
Positive differences favor purchasing the independent reading. This analysis is exploratory.

| Law | Booking | Disagreement at least .30 | Lives | Learned second-read buys | Verification loss gain | Terminal error gain | Lives with lower verification loss |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| MATCHED | SCHEDULED | No | 2212 | 50.33% | +0.002175 | -0.004630 | 32.31% |
| MATCHED | SCHEDULED | Yes | 661 | 52.97% | +0.002877 | -0.002525 | 40.95% |
| MATCHED | ACQUIRED | No | 288 | 56.47% | +0.002295 | +0.000000 | 40.04% |
| MATCHED | ACQUIRED | Yes | 107 | 59.17% | +0.009284 | +0.017857 | 42.26% |
| SHIFTED | SCHEDULED | No | 1619 | 50.52% | -0.001963 | -0.003153 | 31.47% |
| SHIFTED | SCHEDULED | Yes | 1098 | 49.19% | +0.005912 | +0.005419 | 40.83% |
| SHIFTED | ACQUIRED | No | 244 | 56.69% | +0.001495 | +0.015909 | 30.93% |
| SHIFTED | ACQUIRED | Yes | 168 | 47.37% | +0.010675 | +0.008929 | 46.05% |

## Replaying purchases using forecast risk alone

The ranking assigns the original number of reads to the highest held risks using all risks in that assay.
The threshold uses only matched development pairs to choose a cutoff for later individual decisions.
Both use already executed forced branches and recover the original policy exactly when given its choices.
Gains are relative to the original learned purchase and use paired substrate medians.

| Law | Booking | Replay rule | Second reads | Verification loss gain | Final error gain | Earned unit gain |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| MATCHED | SCHEDULED | Equal-count ranking | 48.52% | +0.000307 | +0.001263 | -0.000903 |
| MATCHED | SCHEDULED | Development threshold | 34.22% | +0.000110 | +0.000735 | -0.000031 |
| MATCHED | ACQUIRED | Equal-count ranking | 58.80% | +0.000259 | -0.003906 | +0.000000 |
| MATCHED | ACQUIRED | Development threshold | 35.23% | -0.000046 | -0.003906 | +0.002646 |
| SHIFTED | SCHEDULED | Equal-count ranking | 51.10% | -0.000838 | -0.001381 | +0.000000 |
| SHIFTED | SCHEDULED | Development threshold | 51.93% | -0.000478 | +0.003570 | +0.000460 |
| SHIFTED | ACQUIRED | Equal-count ranking | 56.27% | +0.003002 | +0.000000 | +0.002564 |
| SHIFTED | ACQUIRED | Development threshold | 58.88% | +0.001155 | +0.000000 | +0.002564 |
