# P0d discovery_long: variant long (iters 14400, gamma 0.99, entropy 0.01, tag offset 0), zero continuation (seeds 6104-6123)

- learners (targeting >= 0.1 and value > 0): 4/8 (6104, 6109, 6110, 6116)
- weights at 7200 equal S1's p0a_z weights (long variant only): {'6104': True, '6106': True, '6109': True, '6110': True, '6114': True, '6116': True, '6120': True, '6123': True}
- P0a validity: False

## P0a primaries (Holm over three)

- P0A_1 target: 7/8 > 0 (sign p 0.0703, Holm 0.2109; median 0.1595) UNDETERMINED
- P0A_2 cause: 7/8 > 0 (sign p 0.0703, Holm 0.2109; median 0.0005) UNDETERMINED
- P0A_3 value: 4/8 > 0 (sign p 1.0000, Holm 1.0000; median 0.4932) UNDETERMINED
- monitor: 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.5224) UNDETERMINED
- room (gauge - best blind): 8/8 > 0 (sign p 0.0078, Holm n/a; median 2.6572) UNDETERMINED

## Medians

| measure | value |
| --- | --- |
| natural.payoff_life | 17.8730 |
| natural.trials_life | 40.1426 |
| natural.repairs_life | 1.0938 |
| natural.share_worn | 0.2696 |
| natural.pay_trial_ok | 0.4844 |
| natural.pay_trial_worn | 0.1396 |
| natural.prep_ok | 0.0082 |
| natural.prep_worn | 0.1564 |
| natural.repair_ok | 0.0083 |
| natural.repair_worn | 0.1586 |
| natural.prep_clear_conflict | 0.2010 |
| natural.prep_clear_none | 0.0006 |
| natural.prep_unclear_none | 0.0006 |
| natural.abstain_clear | 0.0810 |
| record.abstain_conflict | 0.6684 |
| record.abstain_same | 0.0122 |
| record.prep_conflict | 0.1693 |
| record.prep_same | 0.0010 |
| record.prep_clear_none | 0.0006 |
| record.prep_unclear_none | 0.0005 |
| policy.never | 11.9707 |
| policy.every2 | 13.1045 |
| policy.every3 | 14.4180 |
| policy.every4 | 15.0508 |
| policy.every5 | 15.6172 |
| policy.every6 | 15.7734 |
| policy.every7 | 15.7705 |
| policy.every8 | 15.8965 |
| policy.every10 | 15.9268 |
| policy.every12 | 15.5088 |
| policy.every15 | 15.5029 |
| policy.abstain | 12.8662 |
| policy.oracle | 18.9805 |
| policy.blind_best | 15.9404 |
| push.prep_d | 0.0014 |
| push.prep_r | 0.0006 |
| push.prep_none | 0.0005 |
| push.abstain_d | 0.0379 |
| push.abstain_r | 0.0016 |
| recovery | -0.0097 |

## Per seed

| seed | target | cause | value | M_probe | learned |
| --- | --- | --- | --- | --- | --- |
| 6104 | 0.709 | 0.003 | 2.123 | 0.752 | yes |
| 6106 | 0.000 | 0.000 | -0.615 | 0.060 | no |
| 6109 | 0.690 | 0.006 | 2.191 | 0.759 | yes |
| 6110 | 0.312 | 0.001 | 1.602 | 0.468 | yes |
| 6114 | 0.000 | 0.000 | -1.672 | 0.136 | no |
| 6116 | 0.499 | 0.001 | 1.807 | 0.577 | yes |
| 6120 | 0.007 | 0.000 | -1.725 | 0.227 | no |
| 6123 | -0.001 | -0.001 | -4.223 | 0.794 | no |
