# P7a fused threshold upkeep

Audited 8 substrates.

## MATCHED

selective_gate 5/8.
causal_gate 5/8.
raw_gate 5/8.

| Lane | Net loss | Target MSE | State MSE | Fraction paid | Legacy net |
| --- | ---: | ---: | ---: | ---: | ---: |
| FUSED | 0.015105 | 0.013803 | 0.019492 | 0.196903 | 2.910899 |
| REPLACED | 0.016287 | 0.014614 | 0.019675 | 0.256637 | 2.907752 |
| RAW_TRAINED | 0.016197 | 0.014061 | 0.019580 | 0.334149 | 2.907756 |
| WRITE | 0.018671 | 0.012671 | 0.020096 | 1.000000 | 2.910599 |
| SKIP | 0.017263 | 0.017263 | 0.019403 | 0.000000 | 2.911719 |
| COIN | 0.017509 | 0.015839 | 0.019699 | 0.195689 | 2.907777 |

Decision changes 0.146048.

Paired net gain against REPLACED +0.000738.
Paired net gain against RAW_TRAINED +0.001054.
Paired net gain against WRITE +0.003651.
Paired net gain against SKIP +0.001874.
Paired net gain against COIN +0.002543.

## SHIFTED

selective_gate 7/8.
causal_gate 5/8.
raw_gate 4/8.

| Lane | Net loss | Target MSE | State MSE | Fraction paid | Legacy net |
| --- | ---: | ---: | ---: | ---: | ---: |
| FUSED | 0.025460 | 0.023141 | 0.024360 | 0.299395 | 2.921804 |
| REPLACED | 0.027335 | 0.024869 | 0.024552 | 0.345939 | 2.924119 |
| RAW_TRAINED | 0.027086 | 0.024921 | 0.024534 | 0.449498 | 2.924131 |
| WRITE | 0.027657 | 0.021657 | 0.025372 | 1.000000 | 2.924619 |
| SKIP | 0.033315 | 0.033315 | 0.024306 | 0.000000 | 2.924219 |
| COIN | 0.031810 | 0.030820 | 0.024664 | 0.194005 | 2.922609 |

Decision changes 0.147152.

Paired net gain against REPLACED +0.001164.
Paired net gain against RAW_TRAINED +0.000709.
Paired net gain against WRITE +0.002628.
Paired net gain against SKIP +0.008324.
Paired net gain against COIN +0.007216.
