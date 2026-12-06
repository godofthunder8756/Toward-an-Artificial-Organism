# P7as internal evaluation of a signed calibration

Audited 8 substrates.

## MATCHED SCHEDULED

predicts 2/8.
dissociates 8/8.
motor_use 7/8.

| Model | Held Brier loss |
| --- | ---: |
| WITNESS | 0.177712 |
| SIGNED | 0.174735 |
| RAW | 0.177452 |

booked 3389.
eligible 2804.
alarm_change 269.
primary_only 1835.
false_alarm 477.
missed 944.
command_change 153.
data_change 18.

Median Brier gain over both controls -0.003332.

## MATCHED ACQUIRED

predicts 2/8.
dissociates 1/8.
motor_use 2/8.

| Model | Held Brier loss |
| --- | ---: |
| WITNESS | 0.199400 |
| SIGNED | 0.198852 |
| RAW | 0.198042 |

booked 524.
eligible 458.
alarm_change 17.
primary_only 277.
false_alarm 95.
missed 158.
command_change 14.
data_change 2.

Median Brier gain over both controls -0.004121.

## SHIFTED SCHEDULED

predicts 1/8.
dissociates 8/8.
motor_use 7/8.

| Model | Held Brier loss |
| --- | ---: |
| WITNESS | 0.202093 |
| SIGNED | 0.193720 |
| RAW | 0.199366 |

booked 3297.
eligible 2544.
alarm_change 280.
primary_only 1493.
false_alarm 614.
missed 907.
command_change 134.
data_change 17.

Median Brier gain over both controls -0.004568.

## SHIFTED ACQUIRED

predicts 1/8.
dissociates 4/8.
motor_use 0/8.

| Model | Held Brier loss |
| --- | ---: |
| WITNESS | 0.195279 |
| SIGNED | 0.191366 |
| RAW | 0.194160 |

booked 507.
eligible 403.
alarm_change 19.
primary_only 231.
false_alarm 98.
missed 139.
command_change 12.
data_change 0.

Median Brier gain over both controls -0.007790.

## Constant-variance scheduled comparison

Prediction gate 1/8.
Median Brier gain -0.000010.
