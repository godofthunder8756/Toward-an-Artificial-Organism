# P6s observer upkeep under independent channel offsets

Audited 8 substrates.

## MATCHED

Timing gate 8/8. Readout gate 7/8.

| Arm | Calibration MSE | Overwrite / erasure AUROC | Query error | Legacy mismatch | Joint error |
| --- | ---: | ---: | ---: | ---: | ---: |
| CALIBRATED | 0.02544 | 0.7647 / 0.7945 | 3.320% | 3.223% | 2.979% |
| MAX_ERROR | 0.03191 | 0.7439 / 0.7476 | 3.516% | 3.516% | 2.930% |
| ALWAYS_WAIT | 0.04744 | 0.7569 / 0.7773 | 4.232% | 3.646% | 3.548% |
| HINDSIGHT | 0.01444 | 0.8012 / 0.8584 | 3.125% | 2.865% | 2.734% |
| UNCALIBRATED | — | 0.6035 / 0.5331 | 8.854% | 5.990% | 6.380% |
| CANCEL | — | 0.5893 / 0.5460 | 6.315% | 4.753% | 4.818% |
| ONE_REFERENCE | — | 0.8804 / 0.9169 | 2.865% | 4.004% | 3.027% |
| TWO_REFERENCES | — | 0.9106 / 0.9867 | 2.604% | 1.595% | 2.181% |

## SHIFTED

Timing gate 8/8. Readout gate 7/8.

| Arm | Calibration MSE | Overwrite / erasure AUROC | Query error | Legacy mismatch | Joint error |
| --- | ---: | ---: | ---: | ---: | ---: |
| CALIBRATED | 0.05364 | 0.6984 / 0.7267 | 4.427% | 3.516% | 3.711% |
| MAX_ERROR | 0.06447 | 0.6758 / 0.6779 | 4.948% | 4.134% | 4.183% |
| ALWAYS_WAIT | 0.08187 | 0.7122 / 0.7133 | 5.794% | 3.711% | 4.248% |
| HINDSIGHT | 0.03142 | 0.7593 / 0.7963 | 3.320% | 2.962% | 2.881% |
| UNCALIBRATED | — | 0.5683 / 0.5604 | 9.049% | 5.990% | 6.641% |
| CANCEL | — | 0.5842 / 0.5536 | 7.227% | 4.688% | 4.850% |
| ONE_REFERENCE | — | 0.8939 / 0.9044 | 2.279% | 3.288% | 2.523% |
| TWO_REFERENCES | — | 0.9103 / 0.9732 | 2.539% | 1.823% | 1.953% |
