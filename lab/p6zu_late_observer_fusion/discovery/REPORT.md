# P6zu late observer fusion

Audited 8 substrates.

## MATCHED

estimate_gate 8/8.
useful_gate 8/8.
causal_gate 8/8.

| Lane | Physical state MSE | Target MSE | Joint | Query utility | Fault Brier |
| --- | ---: | ---: | ---: | ---: | ---: |
| FULL | 0.000902 | 0.017710 | 0.948516 | 0.990066 | 0.176694 |
| RAW | 0.045383 | 0.059451 | 0.946364 | 0.989959 | 0.183625 |
| PLANNED | 0.002710 | 0.019373 | 0.948426 | 0.990066 | 0.177051 |
| DIRECT | 0.000965 | 0.017691 | 0.948520 | 0.990066 | 0.176676 |
| FORECAST | 0.001148 | 0.017608 | 0.948825 | 0.990066 | 0.176708 |
| TARGET | 0.001230 | 0.017651 | 0.948860 | 0.990066 | 0.176567 |
| REPLACED | 0.003022 | 0.019580 | 0.948677 | 0.990066 | 0.176831 |

target_gain +0.043868.
joint_gain +0.002151.
displacement +0.791353.
choice_rate +0.000000.

Paired state MSE improvement against RAW +0.044403.
Paired state MSE improvement against PLANNED +0.001718.
Paired state MSE improvement against DIRECT +0.000057.
Paired state MSE improvement against FORECAST +0.000254.
Paired state MSE improvement against TARGET +0.000351.
Paired state MSE improvement against REPLACED +0.002030.

## SHIFTED

estimate_gate 8/8.
useful_gate 7/8.
causal_gate 8/8.

| Lane | Physical state MSE | Target MSE | Joint | Query utility | Fault Brier |
| --- | ---: | ---: | ---: | ---: | ---: |
| FULL | 0.002216 | 0.032887 | 0.936126 | 0.987456 | 0.211350 |
| RAW | 0.061881 | 0.091175 | 0.934841 | 0.988120 | 0.220187 |
| PLANNED | 0.004908 | 0.037085 | 0.936538 | 0.987456 | 0.211701 |
| DIRECT | 0.002432 | 0.032836 | 0.936070 | 0.987456 | 0.211534 |
| FORECAST | 0.002898 | 0.032229 | 0.936235 | 0.987456 | 0.211468 |
| TARGET | 0.003356 | 0.035311 | 0.936404 | 0.987456 | 0.210774 |
| REPLACED | 0.005743 | 0.037244 | 0.936431 | 0.987456 | 0.211737 |

target_gain +0.055291.
joint_gain +0.001974.
displacement +0.840250.
choice_rate +0.000000.

Paired state MSE improvement against RAW +0.059628.
Paired state MSE improvement against PLANNED +0.002671.
Paired state MSE improvement against DIRECT +0.000193.
Paired state MSE improvement against FORECAST +0.000726.
Paired state MSE improvement against TARGET +0.001207.
Paired state MSE improvement against REPLACED +0.003523.
