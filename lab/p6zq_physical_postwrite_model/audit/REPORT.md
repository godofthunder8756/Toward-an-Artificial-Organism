# P6zq physical post-write self-model

Audited 8 substrates.

## MATCHED

Reconstruction criterion 8/8.
value_gate 0/8.
causal_gate 0/8.

| State observation | Reconstruction MSE |
| --- | ---: |
| command_mse | 0.003528 |
| raw_mse | 0.000654 |
| model_mse | 0.000558 |
| relative | 0.843867 |

| Policy | Joint | Query utility | Fault Brier | Cache protection |
| --- | ---: | ---: | ---: | ---: |
| SELF_MODEL | 0.93977 | 0.98350 | 0.17492 | 0.40625 |
| PLANNED | 0.93980 | 0.98350 | 0.17481 | 0.39648 |
| PHYSICS | 0.94011 | 0.98365 | 0.17416 | 0.53906 |
| LIVE | 0.94027 | 0.98365 | 0.17424 | 0.36035 |
| REPLACED | 0.93978 | 0.98350 | 0.17491 | 0.40527 |

gain -0.00019.
moves +0.00684.
replacement_loss +0.00000.

## SHIFTED

Reconstruction criterion 8/8.
value_gate 0/8.
causal_gate 0/8.

| State observation | Reconstruction MSE |
| --- | ---: |
| command_mse | 0.006778 |
| raw_mse | 0.001683 |
| model_mse | 0.001362 |
| relative | 0.800003 |

| Policy | Joint | Query utility | Fault Brier | Cache protection |
| --- | ---: | ---: | ---: | ---: |
| SELF_MODEL | 0.93657 | 0.98725 | 0.20983 | 0.33594 |
| PLANNED | 0.93654 | 0.98725 | 0.20994 | 0.33594 |
| PHYSICS | 0.93678 | 0.98734 | 0.21053 | 0.50098 |
| LIVE | 0.93492 | 0.98612 | 0.21121 | 0.36719 |
| REPLACED | 0.93651 | 0.98725 | 0.21006 | 0.33691 |

gain -0.00035.
moves +0.00781.
replacement_loss +0.00005.
