# P5c discovery_ent05: variant ent05 (zero continuation True, gamma 0.998, entropy 0.05, tag offset 0), seeds 5000-5007

- LIFE trains (payoff LIFE - RESET >= -0.05): 1/8; median LIFE - RESET -0.0998
- room (SUPPLIED - RESET): median 0.0193, positive 8/8
- P5a validity: False (memory 0.999; monitor UNDETERMINED; room UNDETERMINED; LIFE fitted 2)

## P5a primaries (Holm over three)

- P5A_1 lifetime adaptation (delta_late, LIFE against RESET): 5/8 (sign p 0.7266, Holm 1.0000; -0.0013 against -0.0012) UNDETERMINED
- P5A_2 value (payoff per trial, LIFE against RESET): 0/8 (sign p 0.0078, Holm 0.0234; 0.1804 against 0.2782) UNDETERMINED
- P5A_3 monitor-fed (carry, LIFE): 0/2 > 0 (sign p 0.5000, Holm 1.0000; median -0.0121) UNDETERMINED
- recovery median: -4.930

## Medians by arm

| measure | LIFE | RESET | SUPPLIED |
| --- | --- | --- | --- |
| payoff | 0.1804 | 0.2782 | 0.2982 |
| payoff_robust | 0.1813 | 0.4778 | 0.4312 |
| payoff_fragile | 0.1790 | 0.0795 | 0.1656 |
| early_first_robust | 0.9973 | 0.0240 | 0.0866 |
| early_first_fragile | 0.9974 | 0.0250 | 0.5741 |
| early_late_robust | 0.9964 | 0.0128 | 0.0476 |
| early_late_fragile | 0.9951 | 0.0112 | 0.9479 |
| delta_late | -0.0013 | -0.0012 | 0.8893 |
| pe1_late_robust | 0.9958 | 0.0126 | 0.0452 |
| pe1_late_fragile | 0.9958 | 0.0127 | 0.9477 |
| early_mid_fragile | 0.9961 | 0.0144 | 0.9496 |
| early_end_fragile | 0.9940 | 0.0084 | 0.9437 |
| abstain_conflict | 1.0000 | 0.8262 | 0.0712 |
| abstain_same | 1.0000 | 0.0293 | 0.0664 |
| M_probe | 0.0000 | 0.7970 | -0.0012 |
| pe1_l1_d | 0.0316 | 0.0153 | 0.0449 |
| pe1_l1_r | 0.0437 | 0.0152 | 0.0451 |
| pe1_l1_none | 0.0414 | 0.0153 | 0.0450 |
| carry | -0.0121 | 0.0000 | 0.0002 |
| carry_l2 | -0.0034 | 0.0001 | -0.0000 |
| induce_abs | 0.1316 | 0.2409 | 0.0047 |
| norm_d | 1.6343 | 1.7030 | 0.0271 |

## Per seed

| seed | LIFE | RESET | SUPPLIED | LIFE - RESET | room | LIFE trains | delta_late LIFE | delta_late SUPPLIED |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5000 | 0.180 | 0.286 | 0.303 | -0.106 | 0.017 | no | 0.002 | 0.914 |
| 5001 | 0.181 | 0.274 | 0.300 | -0.094 | 0.026 | no | -0.002 | 0.903 |
| 5002 | 0.260 | 0.278 | 0.297 | -0.018 | 0.019 | yes | -0.013 | 0.838 |
| 5003 | 0.181 | 0.281 | 0.288 | -0.101 | 0.006 | no | -0.001 | 0.847 |
| 5004 | 0.178 | 0.278 | 0.298 | -0.100 | 0.019 | no | -0.001 | 0.940 |
| 5005 | 0.181 | 0.275 | 0.299 | -0.095 | 0.024 | no | -0.002 | 0.875 |
| 5006 | 0.179 | 0.279 | 0.286 | -0.100 | 0.007 | no | 0.002 | 0.842 |
| 5007 | 0.145 | 0.278 | 0.306 | -0.133 | 0.028 | no | -0.002 | 0.951 |
