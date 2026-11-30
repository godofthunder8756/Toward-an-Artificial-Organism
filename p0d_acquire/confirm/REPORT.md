# P0d confirm: variant ent (iters 7200, gamma 0.99, entropy 0.03, tag offset 0), zero continuation (seeds 6300-6327)

**P0d: LOOP_ACQUIRED_UNDER_DECLARED_OBJECTIVE.** P0a's frozen scorer: MONITOR_DRIVEN_SELF_MAINTENANCE (printed MONITOR_DRIVEN_SELF_MAINTENANCE; at least 20 usable seeds per primary: {'target': True, 'cause': True, 'value': True}).

- learners (targeting >= 0.1 and value > 0): 25/28 (6300, 6301, 6303, 6304, 6305, 6306, 6307, 6308, 6309, 6310, 6311, 6312, 6313, 6314, 6315, 6318, 6319, 6320, 6321, 6322, 6323, 6324, 6325, 6326, 6327)
- weights at 7200 equal S1's p0a_z weights (long variant only): None
- P0a validity: True

## P0a primaries (Holm over three)

- P0A_1 target: 26/28 > 0 (sign p 0.0000, Holm 0.0000; median 0.5279) PRESENT
- P0A_2 cause: 25/28 > 0 (sign p 0.0000, Holm 0.0001; median 0.0010) PRESENT
- P0A_3 value: 25/28 > 0 (sign p 0.0000, Holm 0.0001; median 2.0244) PRESENT
- monitor: 28/28 > 0 (sign p 0.0000, Holm n/a; median 0.7571) PRESENT
- room (gauge - best blind): 28/28 > 0 (sign p 0.0000, Holm n/a; median 2.9717) PRESENT

## Medians

| measure | value |
| --- | --- |
| natural.payoff_life | 17.7871 |
| natural.trials_life | 39.0645 |
| natural.repairs_life | 2.1709 |
| natural.share_worn | 0.0771 |
| natural.pay_trial_ok | 0.4822 |
| natural.pay_trial_worn | 0.1379 |
| natural.prep_ok | 0.0222 |
| natural.prep_worn | 0.4688 |
| natural.repair_ok | 0.0218 |
| natural.repair_worn | 0.4653 |
| natural.prep_clear_conflict | 0.6699 |
| natural.prep_clear_none | 0.0010 |
| natural.prep_unclear_none | 0.0021 |
| natural.abstain_clear | 0.0821 |
| record.abstain_conflict | 0.7703 |
| record.abstain_same | 0.0085 |
| record.prep_conflict | 0.5318 |
| record.prep_same | 0.0019 |
| record.prep_clear_none | 0.0010 |
| record.prep_unclear_none | 0.0023 |
| policy.never | 11.3311 |
| policy.every2 | 12.9072 |
| policy.every3 | 14.2471 |
| policy.every4 | 14.9307 |
| policy.every5 | 15.4404 |
| policy.every6 | 15.5947 |
| policy.every7 | 15.5049 |
| policy.every8 | 15.7217 |
| policy.every10 | 15.7178 |
| policy.every12 | 15.2783 |
| policy.every15 | 15.2148 |
| policy.abstain | 12.7129 |
| policy.oracle | 18.7588 |
| policy.blind_best | 15.7246 |
| push.prep_d | 0.0028 |
| push.prep_r | 0.0012 |
| push.prep_none | 0.0011 |
| push.abstain_d | 0.1044 |
| push.abstain_r | 0.0024 |
| recovery | 0.6849 |

## Per seed

| seed | target | cause | value | M_probe | learned |
| --- | --- | --- | --- | --- | --- |
| 6300 | 0.411 | 0.002 | 1.912 | 0.483 | yes |
| 6301 | 0.626 | 0.022 | 2.074 | 0.777 | yes |
| 6302 | -0.002 | 0.000 | -4.283 | 0.862 | no |
| 6303 | 0.644 | 0.031 | 1.906 | 0.782 | yes |
| 6304 | 0.532 | 0.085 | 2.102 | 0.795 | yes |
| 6305 | 0.437 | 0.000 | 2.301 | 0.520 | yes |
| 6306 | 0.632 | 0.124 | 2.068 | 0.784 | yes |
| 6307 | 0.359 | 0.000 | 1.570 | 0.496 | yes |
| 6308 | 0.428 | 0.032 | 1.895 | 0.582 | yes |
| 6309 | 0.605 | 0.020 | 2.148 | 0.750 | yes |
| 6310 | 0.648 | 0.078 | 2.066 | 0.796 | yes |
| 6311 | 0.551 | 0.001 | 1.990 | 0.722 | yes |
| 6312 | 0.573 | 0.001 | 2.195 | 0.784 | yes |
| 6313 | 0.783 | 0.365 | 2.205 | 0.850 | yes |
| 6314 | 0.658 | 0.003 | 2.180 | 0.831 | yes |
| 6315 | 0.481 | 0.003 | 2.008 | 0.725 | yes |
| 6316 | 0.004 | -0.001 | -1.799 | 0.390 | no |
| 6317 | -0.001 | -0.001 | -3.961 | 0.804 | no |
| 6318 | 0.523 | 0.001 | 1.971 | 0.709 | yes |
| 6319 | 0.690 | -0.000 | 2.193 | 0.824 | yes |
| 6320 | 0.495 | 0.007 | 1.936 | 0.756 | yes |
| 6321 | 0.571 | 0.001 | 2.061 | 0.741 | yes |
| 6322 | 0.501 | 0.001 | 2.000 | 0.739 | yes |
| 6323 | 0.582 | 0.000 | 1.926 | 0.801 | yes |
| 6324 | 0.475 | 0.001 | 2.041 | 0.758 | yes |
| 6325 | 0.572 | 0.000 | 2.109 | 0.770 | yes |
| 6326 | 0.485 | 0.000 | 2.070 | 0.679 | yes |
| 6327 | 0.323 | 0.000 | 1.566 | 0.457 | yes |
