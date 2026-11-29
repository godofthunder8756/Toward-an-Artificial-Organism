# S1 p5a_zg: P5A retrained with zero continuation at the lifetime boundary, gamma 0.998 (seeds 5000-5007)

**S1 reading: ROOM_OPENS.** Phase 1 identical to the stored run in 8/8 seeds (valid comparison: True).

- room (payoff per trial, SUPPLIED - RESET): median 0.0218, 7/8 > 0 (stored: -0.0529, 2/8). Rule: ROOM_OPENS if median >= 0.01 and >= 7/8 > 0; ROOM_STILL_ABSENT if median < 0.01.
- room change, new - stored: median 0.0730, 6/8 > 0 (sign p 0.2891).
- LIFE - RESET payoff per trial: median -0.2773, 0/8 > 0 (stored median -0.0014).
- P5a's scorer (descriptive at n = 8): INVALID.

## P5a's scorer on the new agents

- P5A_1: 3/8 (sign p 0.7266, Holm 0.9062; 0.0000 against -0.0001) UNDETERMINED
- P5A_2: 0/8 (sign p 0.0078, Holm 0.0234; 0.0000 against 0.2802) UNDETERMINED
- P5A_3: 5/7 > 0 (sign p 0.4531, Holm 0.9062; median 0.0000) UNDETERMINED
- monitor: 0/1 > 0 (sign p 1.0000, Holm n/a; median -0.0004) UNDETERMINED
- room: 7/8 > 0 (sign p 0.0703, Holm n/a; median 0.0218) UNDETERMINED
- recovery median: -10.382

## Medians by arm

| measure | LIFE | RESET | SUPPLIED |
| --- | --- | --- | --- |
| payoff | 0.0000 | 0.2802 | 0.3035 |
| payoff_robust | 0.0000 | 0.4779 | 0.4298 |
| payoff_fragile | 0.0000 | 0.0816 | 0.1725 |
| early_first_robust | 0.0000 | 0.0086 | 0.0780 |
| early_first_fragile | 0.0000 | 0.0042 | 0.6013 |
| early_late_robust | 0.0000 | 0.0034 | 0.0446 |
| early_late_fragile | 0.0000 | 0.0022 | 0.9845 |
| delta_late | 0.0000 | -0.0001 | 0.9215 |
| pe1_late_robust | 0.0000 | 0.0027 | 0.0440 |
| pe1_late_fragile | 0.0000 | 0.0027 | 0.9857 |
| early_mid_fragile | 0.0000 | 0.0028 | 0.9838 |
| early_end_fragile | 0.0000 | 0.0016 | 0.9845 |
| abstain_conflict | 1.0000 | 0.8558 | 0.0969 |
| abstain_same | 1.0000 | 0.0530 | 0.0935 |
| M_probe | 0.0000 | 0.8052 | 0.0051 |
| pe1_l1_d | 0.0000 | 0.0030 | 0.0390 |
| pe1_l1_r | 0.0000 | 0.0029 | 0.0389 |
| pe1_l1_none | 0.0000 | 0.0030 | 0.0388 |
| carry | 0.0000 | 0.0000 | -0.0001 |
| carry_l2 | -0.0000 | 0.0000 | 0.0000 |
| induce_abs | 0.0000 | 0.5327 | 0.0025 |
| norm_d | 0.0539 | 1.6569 | 0.0348 |

## Per seed (new / stored)

| seed | room | LIFE - RESET |
| --- | --- | --- |
| 5000 | 0.0128 / -0.0525 | -0.2918 / 0.0345 |
| 5001 | 0.0266 / -0.0542 | -0.2759 / -0.0044 |
| 5002 | 0.0295 / -0.0661 | -0.2781 / 0.0248 |
| 5003 | 0.0316 / -0.0533 | -0.2823 / -0.0028 |
| 5004 | 0.0223 / -0.1172 | -0.1034 / -0.0267 |
| 5005 | 0.0213 / -0.0084 | -0.2765 / 0.0001 |
| 5006 | 0.0004 / 0.0389 | -0.1796 / -0.0151 |
| 5007 | -0.0613 / 0.0416 | -0.2844 / 0.0301 |
