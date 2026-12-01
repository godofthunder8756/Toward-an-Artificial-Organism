# P5c discovery_ctrl: variant ctrl (zero continuation True, gamma 0.998, entropy 0.01, tag offset 500), seeds 5000-5007

- LIFE trains (payoff LIFE - RESET >= -0.05): 1/8; median LIFE - RESET -0.2815
- room (SUPPLIED - RESET): median 0.0262, positive 7/8
- P5a validity: False (memory 0.999; monitor UNDETERMINED; room UNDETERMINED; LIFE fitted 7)

## P5a primaries (Holm over three)

- P5A_1 lifetime adaptation (delta_late, LIFE against RESET): 5/8 (sign p 0.7266, Holm 0.9062; 0.0000 against -0.0001) UNDETERMINED
- P5A_2 value (payoff per trial, LIFE against RESET): 1/8 (sign p 0.0703, Holm 0.2109; 0.0000 against 0.2814) UNDETERMINED
- P5A_3 monitor-fed (carry, LIFE): 2/7 > 0 (sign p 0.4531, Holm 0.9062; median -0.0000) UNDETERMINED
- recovery median: -9.079

## Medians by arm

| measure | LIFE | RESET | SUPPLIED |
| --- | --- | --- | --- |
| payoff | 0.0000 | 0.2814 | 0.3094 |
| payoff_robust | 0.0000 | 0.4773 | 0.4383 |
| payoff_fragile | 0.0000 | 0.0817 | 0.1733 |
| early_first_robust | 0.0000 | 0.0040 | 0.0548 |
| early_first_fragile | 0.0000 | 0.0040 | 0.5830 |
| early_late_robust | 0.0000 | 0.0039 | 0.0203 |
| early_late_fragile | 0.0002 | 0.0035 | 0.9847 |
| delta_late | 0.0000 | -0.0001 | 0.9602 |
| pe1_late_robust | 0.0001 | 0.0036 | 0.0202 |
| pe1_late_fragile | 0.0001 | 0.0037 | 0.9850 |
| early_mid_fragile | 0.0004 | 0.0048 | 0.9892 |
| early_end_fragile | 0.0000 | 0.0026 | 0.9825 |
| abstain_conflict | 1.0000 | 0.8197 | 0.0985 |
| abstain_same | 1.0000 | 0.0174 | 0.0801 |
| M_probe | 0.0000 | 0.7930 | 0.0079 |
| pe1_l1_d | 0.0001 | 0.0033 | 0.0191 |
| pe1_l1_r | 0.0001 | 0.0033 | 0.0190 |
| pe1_l1_none | 0.0001 | 0.0033 | 0.0189 |
| carry | -0.0000 | 0.0000 | 0.0001 |
| carry_l2 | 0.0000 | -0.0000 | -0.0001 |
| induce_abs | 0.0000 | 0.1698 | 0.0048 |
| norm_d | 0.0587 | 1.5831 | 0.0342 |

## Per seed

| seed | LIFE | RESET | SUPPLIED | LIFE - RESET | room | LIFE trains | delta_late LIFE | delta_late SUPPLIED |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5000 | 0.000 | 0.180 | 0.313 | -0.180 | 0.133 | no | 0.000 | 0.936 |
| 5001 | 0.212 | 0.000 | 0.310 | 0.212 | 0.310 | yes | -0.012 | 0.957 |
| 5002 | 0.178 | 0.279 | 0.293 | -0.101 | 0.014 | no | -0.001 | 0.974 |
| 5003 | 0.000 | 0.288 | 0.315 | -0.288 | 0.027 | no | 0.000 | 0.986 |
| 5004 | 0.000 | 0.284 | -0.000 | -0.284 | -0.284 | no | 0.000 | -0.000 |
| 5005 | 0.000 | 0.283 | 0.303 | -0.283 | 0.020 | no | 0.000 | 0.963 |
| 5006 | -0.000 | 0.280 | 0.311 | -0.280 | 0.031 | no | 0.000 | 0.974 |
| 5007 | -0.000 | 0.283 | 0.309 | -0.283 | 0.026 | no | 0.000 | 0.937 |
