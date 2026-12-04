# P6zv shared maintained state and its live consumers

Audited 8 substrates.

## MATCHED

specialist_gate 0/8.
joint_gate 0/8.
causal_gate 0/8.

| Lane | Fault Brier | Query utility | Query Brier | Joint | Repair rate | Legacy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| FULL | 0.179177 | 0.990284 | 0.008234 | 0.945536 | 0.007812 | 3.051563 |
| RAW | 0.188032 | 0.990169 | 0.008170 | 0.943161 | 0.007812 | 3.051563 |
| PLANNED | 0.179332 | 0.990284 | 0.008204 | 0.945574 | 0.007812 | 3.051563 |
| TARGET | 0.179201 | 0.990284 | 0.008205 | 0.945547 | 0.007812 | 3.051563 |
| FROZEN_FULL | 0.178333 | 0.985483 | 0.011433 | 0.941200 | 0.007812 | 3.051563 |
| REPLACED | 0.179104 | 0.990284 | 0.008172 | 0.945699 | 0.007812 | 3.051563 |

fault_gain -0.000255.
query_gain -0.000420.
joint_gain -0.000073.
switch_rate +0.000000.
confirmation_value -0.000028.

## SHIFTED

specialist_gate 0/8.
joint_gate 0/8.
causal_gate 1/8.

| Lane | Fault Brier | Query utility | Query Brier | Joint | Repair rate | Legacy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| FULL | 0.195208 | 0.989234 | 0.007986 | 0.940466 | 0.008594 | 3.043750 |
| RAW | 0.199979 | 0.989654 | 0.007928 | 0.939942 | 0.008594 | 3.043750 |
| PLANNED | 0.196660 | 0.988923 | 0.007993 | 0.939800 | 0.008594 | 3.043750 |
| TARGET | 0.194667 | 0.989234 | 0.007988 | 0.940583 | 0.008594 | 3.043750 |
| FROZEN_FULL | 0.201673 | 0.986813 | 0.010513 | 0.936581 | 0.008594 | 3.043750 |
| REPLACED | 0.196731 | 0.989234 | 0.008017 | 0.940051 | 0.008594 | 3.043750 |

fault_gain -0.000147.
query_gain -0.000420.
joint_gain -0.000201.
switch_rate +0.000000.
confirmation_value +0.000352.
