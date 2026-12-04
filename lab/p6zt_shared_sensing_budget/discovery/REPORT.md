# P6zt shared sensing budget

Audited 8 substrates.

## MATCHED

value_gate 0/8.
causal_gate 2/8.

| Lane | Joint | Query utility | Fault Brier | Calibration MSE | Extra reference rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| FULL | 0.94297 | 0.98590 | 0.17443 | 0.04788 | 0.46746 |
| BLIND | 0.94290 | 0.98590 | 0.17451 | 0.04798 | 0.45639 |
| VARIANCE | 0.94318 | 0.98565 | 0.17502 | 0.04682 | 0.60918 |
| REFERENCE | 0.94235 | 0.98575 | 0.17462 | 0.05832 | 1.00000 |
| READ | 0.94281 | 0.98565 | 0.17440 | 0.04337 | 0.00000 |
| REPLACED | 0.94312 | 0.98590 | 0.17375 | 0.04798 | 0.44624 |
| NONE | 0.94212 | 0.98611 | 0.17593 | 0.06150 | 0.00000 |

gain -0.00008.
flip +0.12960.
confirmation_value +0.00005.
oracle_room +0.00229.

## SHIFTED

value_gate 0/8.
causal_gate 1/8.

| Lane | Joint | Query utility | Fault Brier | Calibration MSE | Extra reference rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| FULL | 0.92808 | 0.98357 | 0.22361 | 0.07609 | 0.51580 |
| BLIND | 0.92796 | 0.98357 | 0.22342 | 0.07536 | 0.47692 |
| VARIANCE | 0.92800 | 0.98357 | 0.22312 | 0.07610 | 0.62833 |
| REFERENCE | 0.92745 | 0.98381 | 0.22330 | 0.08694 | 1.00000 |
| READ | 0.92793 | 0.98357 | 0.22396 | 0.07400 | 0.00000 |
| REPLACED | 0.92785 | 0.98357 | 0.22351 | 0.07541 | 0.44975 |
| NONE | 0.92741 | 0.98420 | 0.22627 | 0.09721 | 0.00000 |

gain -0.00025.
flip +0.18544.
confirmation_value +0.00014.
oracle_room +0.00279.
