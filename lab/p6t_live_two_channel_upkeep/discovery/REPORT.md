# P6t live independent-channel calibration

Complete and valid True.

## MATCHED

timing_gate 8/8 | closed_gate 7/8 | chain_gate 5/8 | joint 0/8

| Policy | Calibration MSE | Overwrite / erasure AUROC | Closed-port AUROC | Query error | Payoff |
| --- | ---: | ---: | ---: | ---: | ---: |
| LEARNED | 0.02486 | 0.7551 / 0.8059 | 0.7149 / 0.7447 | 2.865% | 2.92643 |
| MAX_ERROR | 0.03276 | 0.7385 / 0.7622 | 0.7195 / 0.7530 | 2.865% | 2.92643 |
| ALWAYS_WAIT | 0.04710 | 0.7320 / 0.7669 | 0.6409 / 0.6448 | 3.320% | 2.92383 |
| CALIBRATION_CROSS | 0.03276 | 0.7385 / 0.7622 | 0.7195 / 0.7530 | 2.865% | 2.92643 |
| DIRECT | 0.08073 | 0.8187 / 0.8609 | 0.5985 / 0.5708 | 3.255% | 2.92513 |

mse_gain +0.00771.
alarm_flip +0.10352.
query_gain -0.00130.
payoff_gain -0.00065.

## SHIFTED

timing_gate 8/8 | closed_gate 6/8 | chain_gate 5/8 | joint 0/8

| Policy | Calibration MSE | Overwrite / erasure AUROC | Closed-port AUROC | Query error | Payoff |
| --- | ---: | ---: | ---: | ---: | ---: |
| LEARNED | 0.05670 | 0.6908 / 0.7180 | 0.6179 / 0.6259 | 3.255% | 2.92643 |
| MAX_ERROR | 0.06576 | 0.6397 / 0.6639 | 0.6350 / 0.6490 | 3.190% | 2.92708 |
| ALWAYS_WAIT | 0.08163 | 0.6753 / 0.6968 | 0.5728 / 0.5626 | 3.906% | 2.92969 |
| CALIBRATION_CROSS | 0.06576 | 0.6397 / 0.6639 | 0.6350 / 0.6490 | 3.190% | 2.92708 |
| DIRECT | 0.10870 | 0.7613 / 0.8174 | 0.5781 / 0.5552 | 4.427% | 2.93034 |

mse_gain +0.00983.
alarm_flip +0.13216.
query_gain -0.00000.
payoff_gain -0.00326.
