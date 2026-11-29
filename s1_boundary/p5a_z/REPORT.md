# S1 p5a_z: P5A retrained with zero continuation at the lifetime boundary, gamma 0.99 (seeds 5000-5007)

**S1 reading: ROOM_STILL_ABSENT.** Phase 1 identical to the stored run in 8/8 seeds (valid comparison: True).

- room (payoff per trial, SUPPLIED - RESET): median -0.0446, 3/8 > 0 (stored: -0.0529, 2/8). Rule: ROOM_OPENS if median >= 0.01 and >= 7/8 > 0; ROOM_STILL_ABSENT if median < 0.01.
- room change, new - stored: median 0.0077, 5/8 > 0 (sign p 0.7266).
- LIFE - RESET payoff per trial: median 0.0001, 4/8 > 0 (stored median -0.0014).
- P5a's scorer (descriptive at n = 8): INVALID.

## P5a's scorer on the new agents

- P5A_1: 2/8 (sign p 0.2891, Holm 0.5781; -0.0033 against -0.0003) UNDETERMINED
- P5A_2: 4/8 (sign p 1.0000, Holm 1.0000; 0.2833 against 0.2862) UNDETERMINED
- P5A_3: 1/8 > 0 (sign p 0.0703, Holm 0.2109; median -0.0003) UNDETERMINED
- monitor: 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.7120) UNDETERMINED
- room: 3/8 > 0 (sign p 0.7266, Holm n/a; median -0.0446) UNDETERMINED
- recovery median: 0.021

## Medians by arm

| measure | LIFE | RESET | SUPPLIED |
| --- | --- | --- | --- |
| payoff | 0.2833 | 0.2862 | 0.2394 |
| payoff_robust | 0.4769 | 0.4826 | 0.4715 |
| payoff_fragile | 0.0880 | 0.0852 | 0.0025 |
| early_first_robust | 0.0526 | 0.0000 | 0.0052 |
| early_first_fragile | 0.0533 | 0.0000 | 0.0014 |
| early_late_robust | 0.0063 | 0.0030 | 0.0060 |
| early_late_fragile | 0.0005 | 0.0022 | 0.0001 |
| delta_late | -0.0033 | -0.0003 | -0.0051 |
| pe1_late_robust | 0.0055 | 0.0025 | 0.0060 |
| pe1_late_fragile | 0.0006 | 0.0024 | 0.0002 |
| early_mid_fragile | 0.0008 | 0.0027 | 0.0004 |
| early_end_fragile | 0.0002 | 0.0023 | 0.0000 |
| abstain_conflict | 0.7237 | 0.7634 | 0.2670 |
| abstain_same | 0.0127 | 0.0304 | 0.0409 |
| M_probe | 0.7120 | 0.7063 | 0.2167 |
| pe1_l1_d | 0.0030 | 0.0026 | 0.0065 |
| pe1_l1_r | 0.0033 | 0.0026 | 0.0064 |
| pe1_l1_none | 0.0036 | 0.0026 | 0.0066 |
| carry | -0.0003 | 0.0001 | 0.0000 |
| carry_l2 | 0.0000 | 0.0000 | -0.0000 |
| induce_abs | 0.0050 | 0.0189 | 0.0017 |
| norm_d | 2.1747 | 1.7980 | 0.4186 |

## Per seed (new / stored)

| seed | room | LIFE - RESET |
| --- | --- | --- |
| 5000 | -0.0420 / -0.0525 | 0.0383 / 0.0345 |
| 5001 | 0.0881 / -0.0542 | 0.1356 / -0.0044 |
| 5002 | -0.0612 / -0.0661 | 0.0296 / 0.0248 |
| 5003 | 0.0396 / -0.0533 | -0.0082 / -0.0028 |
| 5004 | -0.1291 / -0.1172 | -0.0367 / -0.0267 |
| 5005 | 0.0359 / -0.0084 | 0.0008 / 0.0001 |
| 5006 | -0.0471 / 0.0389 | -0.0006 / -0.0151 |
| 5007 | -0.0489 / 0.0416 | -0.0054 / 0.0301 |
