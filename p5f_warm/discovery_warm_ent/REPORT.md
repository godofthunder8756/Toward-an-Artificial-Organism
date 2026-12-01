# P5f discovery_warm_ent: LIFE = LIFE_warm_ent (stage B: gamma 0.998, zero continuation, 3600 open updates, tag offset 1000), seeds 5000-5007

- LIFE trains (payoff LIFE - RESET >= -0.05): 2/8; median LIFE - RESET -0.1054
- room (SUPPLIED - RESET): median 0.0289, positive 8/8
- P5a validity: False (memory 0.999; monitor UNDETERMINED; room UNDETERMINED; LIFE fitted 4)

## P5a primaries (Holm over three)

- P5A_1 lifetime adaptation (delta_late, LIFE against RESET): 5/8 (sign p 0.7266, Holm 1.0000; 0.0000 against -0.0001) UNDETERMINED
- P5A_2 value (payoff per trial, LIFE against RESET): 0/8 (sign p 0.0078, Holm 0.0234; 0.1782 against 0.2813) UNDETERMINED
- P5A_3 monitor-fed (carry, LIFE): 2/4 > 0 (sign p 1.0000, Holm 1.0000; median 0.0001) UNDETERMINED
- recovery median: -3.651

## Medians by arm

| measure | LIFE | RESET | SUPPLIED |
| --- | --- | --- | --- |
| payoff | 0.1782 | 0.2813 | 0.3095 |
| payoff_robust | 0.1785 | 0.4794 | 0.4459 |
| payoff_fragile | 0.1179 | 0.0804 | 0.1734 |
| early_first_robust | 0.5299 | 0.0040 | 0.0486 |
| early_first_fragile | 0.5413 | 0.0026 | 0.6078 |
| early_late_robust | 0.4928 | 0.0017 | 0.0241 |
| early_late_fragile | 0.4944 | 0.0010 | 0.9924 |
| delta_late | 0.0000 | -0.0001 | 0.9693 |
| pe1_late_robust | 0.4911 | 0.0015 | 0.0240 |
| pe1_late_fragile | 0.4953 | 0.0015 | 0.9937 |
| early_mid_fragile | 0.5033 | 0.0016 | 0.9938 |
| early_end_fragile | 0.4869 | 0.0009 | 0.9925 |
| abstain_conflict | 0.9998 | 0.8530 | 0.0558 |
| abstain_same | 1.0000 | 0.0457 | 0.0545 |
| M_probe | 0.0000 | 0.8113 | -0.0001 |
| pe1_l1_d | 0.0045 | 0.0014 | 0.0214 |
| pe1_l1_r | 0.0027 | 0.0014 | 0.0214 |
| pe1_l1_none | 0.0038 | 0.0014 | 0.0214 |
| carry | 0.0001 | -0.0000 | 0.0000 |
| carry_l2 | -0.0000 | 0.0000 | -0.0000 |
| induce_abs | 0.0023 | 0.5416 | 0.0014 |
| norm_d | 0.1326 | 1.6862 | 0.0380 |

## Per seed

| seed | LIFE | RESET | SUPPLIED | LIFE - RESET | room | LIFE trains | delta_late LIFE | delta_late SUPPLIED |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5000 | 0.008 | 0.291 | 0.303 | -0.283 | 0.011 | no | -0.002 | 0.970 |
| 5001 | 0.252 | 0.275 | 0.312 | -0.023 | 0.037 | yes | -0.008 | 0.973 |
| 5002 | 0.178 | 0.277 | 0.309 | -0.099 | 0.032 | no | 0.007 | 0.974 |
| 5003 | 0.178 | 0.286 | 0.315 | -0.107 | 0.029 | no | -0.000 | 0.969 |
| 5004 | -0.001 | 0.282 | 0.305 | -0.283 | 0.023 | no | 0.000 | 0.925 |
| 5005 | 0.000 | 0.281 | 0.313 | -0.281 | 0.032 | no | 0.000 | 0.974 |
| 5006 | 0.180 | 0.180 | 0.180 | -0.000 | 0.000 | yes | 0.001 | 0.002 |
| 5007 | 0.179 | 0.282 | 0.310 | -0.103 | 0.028 | no | 0.000 | 0.927 |
