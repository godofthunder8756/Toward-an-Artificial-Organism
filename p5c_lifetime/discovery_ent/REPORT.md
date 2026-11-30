# P5c discovery_ent: variant ent (zero continuation True, gamma 0.998, entropy 0.03, tag offset 0), seeds 5000-5007

- LIFE trains (payoff LIFE - RESET >= -0.05): 3/8; median LIFE - RESET -0.1090
- room (SUPPLIED - RESET): median 0.0227, positive 7/8
- P5a validity: False (memory 0.999; monitor UNDETERMINED; room UNDETERMINED; LIFE fitted 7)

## P5a primaries (Holm over three)

- P5A_1 lifetime adaptation (delta_late, LIFE against RESET): 4/8 (sign p 1.0000, Holm 1.0000; 0.0000 against -0.0013) UNDETERMINED
- P5A_2 value (payoff per trial, LIFE against RESET): 0/8 (sign p 0.0078, Holm 0.0234; 0.1708 against 0.2798) UNDETERMINED
- P5A_3 monitor-fed (carry, LIFE): 3/7 > 0 (sign p 1.0000, Holm 1.0000; median -0.0000) UNDETERMINED
- recovery median: -4.352

## Medians by arm

| measure | LIFE | RESET | SUPPLIED |
| --- | --- | --- | --- |
| payoff | 0.1708 | 0.2798 | 0.3046 |
| payoff_robust | 0.2352 | 0.4794 | 0.4346 |
| payoff_fragile | 0.0306 | 0.0814 | 0.1705 |
| early_first_robust | 0.0623 | 0.0098 | 0.0778 |
| early_first_fragile | 0.0597 | 0.0132 | 0.5861 |
| early_late_robust | 0.0081 | 0.0061 | 0.0524 |
| early_late_fragile | 0.0021 | 0.0042 | 0.9730 |
| delta_late | 0.0000 | -0.0013 | 0.9280 |
| pe1_late_robust | 0.0068 | 0.0041 | 0.0502 |
| pe1_late_fragile | 0.0013 | 0.0042 | 0.9747 |
| early_mid_fragile | 0.0020 | 0.0063 | 0.9778 |
| early_end_fragile | 0.0019 | 0.0032 | 0.9693 |
| abstain_conflict | 0.9736 | 0.8428 | 0.0600 |
| abstain_same | 0.7681 | 0.0346 | 0.0632 |
| M_probe | 0.2056 | 0.8120 | -0.0023 |
| pe1_l1_d | 0.0011 | 0.0051 | 0.0488 |
| pe1_l1_r | 0.0046 | 0.0053 | 0.0491 |
| pe1_l1_none | 0.0052 | 0.0053 | 0.0486 |
| carry | -0.0000 | 0.0000 | 0.0002 |
| carry_l2 | -0.0000 | -0.0000 | -0.0000 |
| induce_abs | 0.1612 | 0.4244 | 0.0024 |
| norm_d | 1.3633 | 1.7226 | 0.0275 |

## Per seed

| seed | LIFE | RESET | SUPPLIED | LIFE - RESET | room | LIFE trains | delta_late LIFE | delta_late SUPPLIED |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5000 | -0.001 | 0.290 | 0.313 | -0.291 | 0.023 | no | 0.000 | 0.978 |
| 5001 | 0.000 | 0.275 | 0.177 | -0.275 | -0.098 | no | 0.000 | -0.060 |
| 5002 | 0.272 | 0.278 | 0.307 | -0.006 | 0.029 | yes | 0.115 | 0.945 |
| 5003 | -0.001 | 0.278 | 0.306 | -0.279 | 0.028 | no | 0.000 | 0.946 |
| 5004 | 0.233 | 0.281 | 0.303 | -0.048 | 0.022 | yes | -0.071 | 0.906 |
| 5005 | 0.180 | 0.279 | 0.302 | -0.099 | 0.023 | no | 0.001 | 0.916 |
| 5006 | 0.253 | 0.281 | 0.291 | -0.028 | 0.010 | yes | -0.007 | 0.915 |
| 5007 | 0.162 | 0.281 | 0.306 | -0.119 | 0.026 | no | -0.005 | 0.940 |
