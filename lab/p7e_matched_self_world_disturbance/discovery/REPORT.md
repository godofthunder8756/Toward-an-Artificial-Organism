# P7e matched self–world disturbance

Audited 8 substrates.

## MATCHED

source_gate 8/8.
causal_gate 3/8.

| Arm | Attribution accuracy | Body MSE | World MSE | Joint MSE |
| --- | ---: | ---: | ---: | ---: |
| FULL | 0.686139 | 0.015611 | 0.018479 | 0.034802 |
| RESIDUAL | 0.500000 | 0.020000 | 0.023344 | 0.043344 |
| BODY_ADC | 0.563880 | 0.022460 | 0.029969 | 0.052230 |
| ANALYTIC | 0.678938 | 0.015393 | 0.017602 | 0.033093 |
| REPLACED | 0.688806 | 0.018154 | 0.020414 | 0.039165 |

accuracy_gain +0.129156.
error_gain +0.009571.
causal_accuracy +0.008395.
flip +0.276830.
analytic_accuracy +0.008510.
analytic_mse -0.001331.

## SHIFTED

source_gate 6/8.
causal_gate 1/8.

| Arm | Attribution accuracy | Body MSE | World MSE | Joint MSE |
| --- | ---: | ---: | ---: | ---: |
| FULL | 0.659157 | 0.028175 | 0.040114 | 0.067537 |
| RESIDUAL | 0.500000 | 0.036450 | 0.043479 | 0.079929 |
| BODY_ADC | 0.596519 | 0.034762 | 0.055434 | 0.090056 |
| ANALYTIC | 0.639484 | 0.027211 | 0.036694 | 0.064102 |
| REPLACED | 0.663131 | 0.031761 | 0.043000 | 0.073107 |

accuracy_gain +0.066074.
error_gain +0.010627.
causal_accuracy +0.008543.
flip +0.271326.
analytic_accuracy +0.017794.
analytic_mse -0.003308.
