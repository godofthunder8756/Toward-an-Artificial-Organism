# P6u uncertainty about the observer

Audited 8 substrates.

## MATCHED

Full gate 0/8.

| Mode | Fault Brier | Overwrite / erasure AUROC |
| --- | ---: | ---: |
| RAW | 0.18795 | 0.7552 / 0.8054 |
| STRATIFIED | 0.17089 | 0.7877 / 0.8439 |
| CONTEXT | 0.16730 | 0.7848 / 0.8467 |
| FORECAST | 0.17598 | 0.7720 / 0.8227 |
| SWAP | 0.20212 | 0.7391 / 0.7762 |
| WITHIN_GROUP_SWAP | 0.17965 | 0.7704 / 0.8188 |

Risk MSE forecast / stratified 0.00225 / 0.00299.
Alarm switches overall / within groups 14.06% / 7.88%.

## SHIFTED

Full gate 0/8.

| Mode | Fault Brier | Overwrite / erasure AUROC |
| --- | ---: | ---: |
| RAW | 0.22701 | 0.6908 / 0.7181 |
| STRATIFIED | 0.20817 | 0.7252 / 0.7599 |
| CONTEXT | 0.20623 | 0.7318 / 0.7630 |
| FORECAST | 0.21502 | 0.7124 / 0.7425 |
| SWAP | 0.24385 | 0.6671 / 0.7085 |
| WITHIN_GROUP_SWAP | 0.21798 | 0.7103 / 0.7368 |

Risk MSE forecast / stratified 0.00899 / 0.01070.
Alarm switches overall / within groups 11.72% / 6.77%.
