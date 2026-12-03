# P6r drift-invariant observer

Audited 8 substrates.

## MATCHED

Calibrated superiority 0/8. Invariant equivalence 6/8.

| Sensor | Overwrite / erasure AUROC | Query error | Legacy mismatch | Joint error |
| --- | ---: | ---: | ---: | ---: |
| CALIBRATED | 0.7612 / 0.8443 | 2.604% | 3.320% | 2.783% |
| CANCEL | 0.8955 / 0.9418 | 3.125% | 2.018% | 2.490% |
| REFERENCE | 0.8942 / 0.9305 | 2.865% | 2.344% | 2.425% |
| EXTRA_REFERENCE | 0.9190 / 0.9846 | 2.539% | 2.832% | 2.409% |

## SHIFTED

Calibrated superiority 0/8. Invariant equivalence 8/8.

| Sensor | Overwrite / erasure AUROC | Query error | Legacy mismatch | Joint error |
| --- | ---: | ---: | ---: | ---: |
| CALIBRATED | 0.6957 / 0.7537 | 3.451% | 3.548% | 3.223% |
| CANCEL | 0.9016 / 0.9537 | 2.930% | 2.409% | 2.637% |
| REFERENCE | 0.8741 / 0.9118 | 2.344% | 2.734% | 2.555% |
| EXTRA_REFERENCE | 0.9180 / 0.9820 | 2.083% | 3.385% | 2.425% |
