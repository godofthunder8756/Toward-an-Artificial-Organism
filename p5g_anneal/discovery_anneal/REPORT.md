# P5g discovery_anneal: LIFE = LIFE_anneal (stage B: reset probability 1 -> 0 over 2400 of 3600 open updates, gamma 0.998, zero continuation), seeds 5000-5007

- LIFE trains (payoff LIFE - RESET >= -0.05): 4/8; median LIFE - RESET -0.0661
- room (SUPPLIED - RESET): median 0.0289, positive 8/8
- P5a validity: False (memory 0.999; monitor UNDETERMINED; room UNDETERMINED; LIFE fitted 6)

## P5a primaries (Holm over three)

- P5A_1 lifetime adaptation (delta_late, LIFE against RESET): 1/8 (sign p 0.0703, Holm 0.2109; -0.0024 against -0.0001) UNDETERMINED
- P5A_2 value (payoff per trial, LIFE against RESET): 1/8 (sign p 0.0703, Holm 0.2109; 0.1805 against 0.2813) UNDETERMINED
- P5A_3 monitor-fed (carry, LIFE): 1/6 > 0 (sign p 0.2188, Holm 0.2188; median -0.0007) UNDETERMINED
- recovery median: -2.801

## Medians by arm

| measure | LIFE | RESET | SUPPLIED |
| --- | --- | --- | --- |
| payoff | 0.1805 | 0.2813 | 0.3095 |
| payoff_robust | 0.2095 | 0.4794 | 0.4459 |
| payoff_fragile | 0.0650 | 0.0804 | 0.1734 |
| early_first_robust | 0.0112 | 0.0040 | 0.0486 |
| early_first_fragile | 0.0028 | 0.0026 | 0.6078 |
| early_late_robust | 0.0073 | 0.0017 | 0.0241 |
| early_late_fragile | 0.0000 | 0.0010 | 0.9924 |
| delta_late | -0.0024 | -0.0001 | 0.9693 |
| pe1_late_robust | 0.0064 | 0.0015 | 0.0240 |
| pe1_late_fragile | 0.0002 | 0.0015 | 0.9937 |
| early_mid_fragile | 0.0000 | 0.0016 | 0.9938 |
| early_end_fragile | 0.0000 | 0.0009 | 0.9925 |
| abstain_conflict | 0.8048 | 0.8530 | 0.0558 |
| abstain_same | 0.4904 | 0.0457 | 0.0545 |
| M_probe | 0.3424 | 0.8113 | -0.0001 |
| pe1_l1_d | 0.0037 | 0.0014 | 0.0214 |
| pe1_l1_r | 0.0044 | 0.0014 | 0.0214 |
| pe1_l1_none | 0.0058 | 0.0014 | 0.0214 |
| carry | -0.0007 | -0.0000 | 0.0000 |
| carry_l2 | -0.0001 | 0.0000 | -0.0000 |
| induce_abs | 0.0035 | 0.5416 | 0.0014 |
| norm_d | 1.5688 | 1.6862 | 0.0380 |

## Per seed

| seed | LIFE | RESET | SUPPLIED | LIFE - RESET | room | LIFE trains | delta_late LIFE | delta_late SUPPLIED |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5000 | 0.181 | 0.291 | 0.303 | -0.110 | 0.011 | no | 0.001 | 0.970 |
| 5001 | 0.253 | 0.275 | 0.312 | -0.022 | 0.037 | yes | -0.005 | 0.973 |
| 5002 | 0.275 | 0.277 | 0.309 | -0.003 | 0.032 | yes | -0.005 | 0.974 |
| 5003 | 0.138 | 0.286 | 0.315 | -0.148 | 0.029 | no | -0.073 | 0.969 |
| 5004 | -0.000 | 0.282 | 0.305 | -0.283 | 0.023 | no | 0.000 | 0.925 |
| 5005 | 0.000 | 0.281 | 0.313 | -0.281 | 0.032 | no | 0.000 | 0.974 |
| 5006 | 0.180 | 0.180 | 0.180 | 0.000 | 0.000 | yes | 0.000 | 0.002 |
| 5007 | 0.271 | 0.282 | 0.310 | -0.011 | 0.028 | yes | -0.009 | 0.927 |
