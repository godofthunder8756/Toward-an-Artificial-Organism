# S1 p0a_z: P0A retrained with zero continuation at the lifetime boundary, gamma 0.99 (seeds 6100-6127)

**S1 reading: P0A_RESULT_DEPENDS_ON_BOUNDARY.** Phase 1 identical to the stored run in 28/28 seeds (valid comparison: True).

- P0a's frozen scorer on the zero-continuation agents: **NO_TARGETED_REPAIR** (printed NO_TARGETED_REPAIR; at least 20 usable seeds per primary: {'target': True, 'cause': True, 'value': True}). Stored: MONITOR_DRIVEN_SELF_MAINTENANCE.

## P0a primaries, new agents (Holm over three)

- P0A_1 target: 18/28 > 0 (sign p 0.1849, Holm 0.3699; median 0.5858) NOT_DETECTED
- P0A_2 cause: 22/28 > 0 (sign p 0.0037, Holm 0.0112; median 0.0081) PRESENT
- P0A_3 value: 17/28 > 0 (sign p 0.3449, Holm 0.3699; median 1.9268) NOT_DETECTED
- monitor: 28/28 > 0 (sign p 0.0000, Holm n/a; median 0.7689) PRESENT
- room (gauge - best blind): 28/28 > 0 (sign p 0.0000, Holm n/a; median 2.9238) PRESENT

## Paired change, new - stored (Holm over three)

- target: 8/28 > 0 (sign p 0.0357, Holm 0.0714; median -0.0400) NO_CHANGE_DETECTED
- cause: 7/28 > 0 (sign p 0.0125, Holm 0.0376; median -0.0016) Z_LOWER
- value: 10/28 > 0 (sign p 0.1849, Holm 0.1849; median -0.1055) NO_CHANGE_DETECTED

## Medians, new against stored

| measure | new | stored |
| --- | --- | --- |
| natural.payoff_life | 17.6533 | 17.8867 |
| natural.trials_life | 39.1689 | 39.0254 |
| natural.repairs_life | 2.0557 | 2.2178 |
| natural.share_worn | 0.0772 | 0.0712 |
| natural.pay_trial_ok | 0.4821 | 0.4833 |
| natural.pay_trial_worn | 0.1369 | 0.1403 |
| natural.prep_ok | 0.0196 | 0.0227 |
| natural.prep_worn | 0.4502 | 0.5274 |
| natural.repair_ok | 0.0194 | 0.0226 |
| natural.repair_worn | 0.4472 | 0.5263 |
| natural.prep_clear_conflict | 0.7019 | 0.7434 |
| natural.prep_clear_none | 0.0008 | 0.0007 |
| natural.prep_unclear_none | 0.0011 | 0.0009 |
| natural.abstain_clear | 0.0859 | 0.0781 |
| record.abstain_conflict | 0.7839 | 0.7674 |
| record.abstain_same | 0.0127 | 0.0071 |
| record.prep_conflict | 0.5967 | 0.6553 |
| record.prep_same | 0.0020 | 0.0022 |
| record.prep_clear_none | 0.0008 | 0.0007 |
| record.prep_unclear_none | 0.0010 | 0.0010 |
| policy.never | 11.4131 | 11.5205 |
| policy.every2 | 13.0098 | 13.0107 |
| policy.every3 | 14.2754 | 14.2822 |
| policy.every4 | 14.9717 | 14.9980 |
| policy.every5 | 15.5127 | 15.4824 |
| policy.every6 | 15.6865 | 15.6318 |
| policy.every7 | 15.6357 | 15.6543 |
| policy.every8 | 15.8281 | 15.8516 |
| policy.every10 | 15.7822 | 15.7402 |
| policy.every12 | 15.3232 | 15.3281 |
| policy.every15 | 15.2930 | 15.3262 |
| policy.abstain | 12.7559 | 12.7646 |
| policy.oracle | 18.8105 | 18.8057 |
| policy.blind_best | 15.8652 | 15.8916 |
| push.prep_d | 0.0138 | 0.0213 |
| push.prep_r | 0.0012 | 0.0008 |
| push.prep_none | 0.0007 | 0.0007 |
| push.abstain_d | 0.2088 | 0.1215 |
| push.abstain_r | 0.0043 | 0.0022 |
| recovery | 0.6716 | 0.6903 |

## Per seed (new / stored)

| seed | target | cause | value | M_probe |
| --- | --- | --- | --- | --- |
| 6100 | -0.001 / -0.001 | -0.000 / -0.000 | -4.312 / -4.193 | 0.806 / 0.759 |
| 6101 | 0.732 / 0.344 | 0.142 / 0.029 | 2.070 / 0.721 | 0.773 / 0.248 |
| 6102 | 0.731 / 0.706 | 0.127 / 0.074 | 2.297 / 2.127 | 0.792 / 0.719 |
| 6103 | 0.601 / 0.697 | 0.008 / 0.011 | 2.066 / 2.160 | 0.823 / 0.789 |
| 6104 | -0.002 / 0.554 | 0.000 / 0.001 | -3.682 / 1.842 | 0.697 / 0.689 |
| 6105 | 0.664 / 0.701 | 0.018 / 0.333 | 2.076 / 2.193 | 0.769 / 0.776 |
| 6106 | -0.000 / 0.439 | -0.000 / -0.000 | -3.059 / 1.490 | 0.490 / 0.451 |
| 6107 | 0.737 / 0.669 | 0.239 / 0.126 | 2.184 / 2.158 | 0.827 / 0.725 |
| 6108 | 0.648 / 0.666 | 0.053 / 0.178 | 2.043 / 2.023 | 0.770 / 0.738 |
| 6109 | -0.086 / 0.787 | 0.008 / 0.362 | -1.232 / 2.141 | 0.846 / 0.823 |
| 6110 | 0.000 / 0.491 | 0.000 / 0.030 | -2.445 / 1.695 | 0.455 / 0.528 |
| 6111 | 0.605 / 0.811 | 0.016 / 0.295 | 2.004 / 2.252 | 0.779 / 0.850 |
| 6112 | 0.593 / 0.538 | 0.072 / -0.000 | 1.986 / 1.912 | 0.706 / 0.603 |
| 6113 | 0.555 / 0.678 | 0.001 / 0.003 | 1.828 / 2.051 | 0.740 / 0.785 |
| 6114 | -0.000 / 0.227 | 0.000 / 0.001 | -4.803 / 0.949 | 0.752 / 0.680 |
| 6115 | 0.669 / 0.563 | 0.023 / 0.052 | 2.170 / 2.156 | 0.769 / 0.769 |
| 6116 | -0.000 / 0.729 | -0.000 / 0.051 | -4.795 / 2.082 | 0.813 / 0.786 |
| 6117 | 0.539 / 0.625 | 0.000 / 0.001 | 1.975 / 1.977 | 0.707 / 0.745 |
| 6118 | 0.630 / 0.653 | 0.000 / 0.002 | 2.189 / 1.934 | 0.731 / 0.643 |
| 6119 | 0.628 / 0.587 | 0.138 / 0.000 | 1.875 / 1.773 | 0.755 / 0.794 |
| 6120 | -0.001 / 0.655 | -0.001 / 0.000 | -2.182 / 1.971 | 0.274 / 0.716 |
| 6121 | 0.579 / 0.622 | 0.246 / 0.000 | 1.879 / 1.943 | 0.709 / 0.703 |
| 6122 | 0.682 / 0.662 | 0.004 / 0.150 | 2.170 / 2.201 | 0.750 / 0.711 |
| 6123 | -0.000 / 0.759 | -0.001 / 0.263 | -4.076 / 2.236 | 0.798 / 0.819 |
| 6124 | -0.095 / 0.804 | 0.078 / 0.087 | -1.428 / 2.004 | 0.796 / 0.845 |
| 6125 | -0.001 / -0.000 | -0.000 / -0.000 | -3.670 / -0.512 | 0.553 / 0.129 |
| 6126 | 0.713 / 0.748 | 0.229 / 0.363 | 1.980 / 1.855 | 0.792 / 0.582 |
| 6127 | 0.762 / -0.000 | 0.482 / -0.000 | 2.176 / -4.770 | 0.834 / 0.749 |
