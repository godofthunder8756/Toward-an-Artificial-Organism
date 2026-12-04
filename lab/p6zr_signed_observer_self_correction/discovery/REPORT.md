# P6zr signed observer self-correction

Audited 8 substrates.

## MATCHED

calibration_gate 0/8.
value_gate 0/8.

| Lane | Joint | Query utility | Fault Brier | Eligible calibration MSE | Amendment rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| SELF_MODEL | 0.94807 | 0.99234 | 0.18102 | 0.05931 | 0.06055 |
| DIRECT | 0.94810 | 0.99233 | 0.18088 | 0.05928 | 0.05957 |
| PLANNED | 0.94803 | 0.99236 | 0.18124 | 0.05917 | 0.04395 |
| NONE | 0.94793 | 0.99238 | 0.18170 | 0.06070 | 0.00000 |
| REFLECTED | 0.94820 | 0.99234 | 0.18053 | 0.06348 | 0.05371 |

gain -0.00011.
mse_gain -0.00673.
signed_changes +0.18948.
final_changes +0.17826.
reflect_loss +0.00002.
oracle_room +0.00196.

## SHIFTED

calibration_gate 0/8.
value_gate 0/8.

| Lane | Joint | Query utility | Fault Brier | Eligible calibration MSE | Amendment rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| SELF_MODEL | 0.93258 | 0.98862 | 0.22371 | 0.08964 | 0.09863 |
| DIRECT | 0.93244 | 0.98862 | 0.22414 | 0.09117 | 0.09961 |
| PLANNED | 0.93206 | 0.98865 | 0.22534 | 0.09234 | 0.07422 |
| NONE | 0.93181 | 0.98871 | 0.22635 | 0.09739 | 0.00000 |
| REFLECTED | 0.93149 | 0.98862 | 0.22736 | 0.09724 | 0.08984 |

gain -0.00010.
mse_gain +0.01232.
signed_changes +0.35092.
final_changes +0.32280.
reflect_loss +0.00009.
oracle_room +0.00309.
