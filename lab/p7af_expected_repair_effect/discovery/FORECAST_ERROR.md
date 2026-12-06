# P7af error common to both signs and error in the signed response

Average the residuals across the two signs to isolate error in the predicted offset.
Take half their difference to isolate error in the predicted signed response.
Their squared contributions sum to the exact recorded forecast MSE before aggregating across substrates.
Only booked repairs enter the paired substrate medians. This analysis is exploratory.

| Law | Booking | Predictor | Offset MSE | Signed response MSE | Share from offset | Share of offset error in worst 5% of bookings |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| MATCHED | SCHEDULED | MOTOR | 1.042786 | 0.003170 | 99.72% | 95.46% |
| MATCHED | SCHEDULED | CURRENT | 1.042786 | 0.006054 | 99.43% | 95.46% |
| MATCHED | SCHEDULED | DIRECT | 1.082869 | 0.005052 | 99.55% | 95.47% |
| MATCHED | ACQUIRED | MOTOR | 0.927318 | 0.003016 | 99.74% | 77.67% |
| MATCHED | ACQUIRED | CURRENT | 0.927318 | 0.005949 | 99.36% | 77.67% |
| MATCHED | ACQUIRED | DIRECT | 0.985340 | 0.004756 | 99.58% | 76.38% |
| SHIFTED | SCHEDULED | MOTOR | 15.458807 | 0.003219 | 99.97% | 96.07% |
| SHIFTED | SCHEDULED | CURRENT | 15.458807 | 0.002653 | 99.98% | 96.07% |
| SHIFTED | SCHEDULED | DIRECT | 15.601827 | 0.004650 | 99.96% | 95.74% |
| SHIFTED | ACQUIRED | MOTOR | 5.661484 | 0.002916 | 99.94% | 79.46% |
| SHIFTED | ACQUIRED | CURRENT | 5.661484 | 0.002509 | 99.95% | 79.46% |
| SHIFTED | ACQUIRED | DIRECT | 5.791624 | 0.004304 | 99.92% | 78.59% |
