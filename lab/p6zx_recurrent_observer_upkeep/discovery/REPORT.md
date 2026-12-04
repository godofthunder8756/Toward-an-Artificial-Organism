# P6zx recurrent observer upkeep

Audited 8 substrates.

## MATCHED

action_gate 8/8.
upkeep_gate 7/8.
read_gate 8/8.

| Lane | Maintained target MSE | Revised state MSE | Legacy net | Recommend | Command RMS |
| --- | ---: | ---: | ---: | ---: | ---: |
| FULL | 0.013428 | 0.022330 | 2.930315 | 0.271484 | 0.102673 |
| RAW_ACTION | 0.016661 | 0.049560 | 2.930315 | 0.270508 | 0.111527 |
| LEDGER_ACTION | 0.017078 | 0.025080 | 2.931292 | 0.272461 | 0.113950 |
| NO_ACTION | 0.018057 | 0.021159 | 2.930664 | 0.271484 | 0.000000 |
| PREDICTION_ONLY | 0.013428 | 0.036661 | 2.931292 | 0.269531 | 0.102673 |
| CONFIRMATION_ONLY | 0.013428 | 0.079598 | 2.930315 | 0.276367 | 0.102673 |

command_displacement 0.479124.
actual_displacement 0.476377.
read_displacement 0.888087.
recommendation_change 0.010944.
report_change 0.005572.

action_gain against RAW_ACTION +0.003119.
action_gain against LEDGER_ACTION +0.003196.
action_gain against NO_ACTION +0.004605.
read_gain against PREDICTION_ONLY +0.014866.
read_gain against CONFIRMATION_ONLY +0.059462.

## SHIFTED

action_gate 8/8.
upkeep_gate 6/8.
read_gate 8/8.

| Lane | Maintained target MSE | Revised state MSE | Legacy net | Recommend | Command RMS |
| --- | ---: | ---: | ---: | ---: | ---: |
| FULL | 0.025283 | 0.026408 | 2.943968 | 0.280273 | 0.118011 |
| RAW_ACTION | 0.027968 | 0.053016 | 2.944944 | 0.278320 | 0.123669 |
| LEDGER_ACTION | 0.029639 | 0.028328 | 2.942991 | 0.280273 | 0.122669 |
| NO_ACTION | 0.033893 | 0.025448 | 2.945312 | 0.280273 | 0.000000 |
| PREDICTION_ONLY | 0.025283 | 0.041261 | 2.943968 | 0.278320 | 0.118011 |
| CONFIRMATION_ONLY | 0.025283 | 0.115804 | 2.941038 | 0.286133 | 0.118011 |

command_displacement 0.463452.
actual_displacement 0.458389.
read_displacement 0.882097.
recommendation_change 0.012916.
report_change 0.012920.

action_gain against RAW_ACTION +0.003318.
action_gain against LEDGER_ACTION +0.004066.
action_gain against NO_ACTION +0.008953.
read_gain against PREDICTION_ONLY +0.014364.
read_gain against CONFIRMATION_ONLY +0.087105.
