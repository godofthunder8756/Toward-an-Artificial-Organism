# P0d discovery_ctrl: variant ctrl (iters 7200, gamma 0.99, entropy 0.01, tag offset 500), zero continuation (seeds 6104-6123)

- learners (targeting >= 0.1 and value > 0): 3/8 (6104, 6106, 6110)
- weights at 7200 equal S1's p0a_z weights (long variant only): None
- P0a validity: False

## P0a primaries (Holm over three)

- P0A_1 target: 3/8 > 0 (sign p 0.7266, Holm 1.0000; median -0.0008) UNDETERMINED
- P0A_2 cause: 5/8 > 0 (sign p 0.7266, Holm 1.0000; median 0.0019) UNDETERMINED
- P0A_3 value: 3/8 > 0 (sign p 0.7266, Holm 1.0000; median -0.5947) UNDETERMINED
- monitor: 7/8 > 0 (sign p 0.0703, Holm n/a; median 0.7506) UNDETERMINED
- room (gauge - best blind): 7/8 > 0 (sign p 0.0703, Holm n/a; median 2.8545) UNDETERMINED

## Medians

| measure | value |
| --- | --- |
| natural.payoff_life | 14.0605 |
| natural.trials_life | 39.9229 |
| natural.repairs_life | 1.3301 |
| natural.share_worn | 0.2407 |
| natural.pay_trial_ok | 0.4826 |
| natural.pay_trial_worn | 0.0958 |
| natural.prep_ok | 0.0126 |
| natural.prep_worn | 0.1093 |
| natural.repair_ok | 0.0125 |
| natural.repair_worn | 0.1102 |
| natural.prep_clear_conflict | 0.1690 |
| natural.prep_clear_none | 0.0132 |
| natural.prep_unclear_none | 0.0023 |
| natural.abstain_clear | 0.2956 |
| record.abstain_conflict | 0.7953 |
| record.abstain_same | 0.0050 |
| record.prep_conflict | 0.1703 |
| record.prep_same | 0.0361 |
| record.prep_clear_none | 0.0432 |
| record.prep_unclear_none | 0.0026 |
| policy.never | 11.6543 |
| policy.every2 | 12.9834 |
| policy.every3 | 14.1885 |
| policy.every4 | 14.9531 |
| policy.every5 | 15.4766 |
| policy.every6 | 15.6807 |
| policy.every7 | 15.5771 |
| policy.every8 | 15.7920 |
| policy.every10 | 15.7393 |
| policy.every12 | 15.2646 |
| policy.every15 | 15.2666 |
| policy.abstain | 12.7617 |
| policy.oracle | 18.7607 |
| policy.blind_best | 15.8350 |
| push.prep_d | 0.0092 |
| push.prep_r | 0.0034 |
| push.prep_none | 0.0049 |
| push.abstain_d | 0.2517 |
| push.abstain_r | 0.0037 |
| recovery | -0.4042 |

## Per seed

| seed | target | cause | value | M_probe | learned |
| --- | --- | --- | --- | --- | --- |
| 6104 | 0.651 | 0.006 | 2.098 | 0.768 | yes |
| 6106 | 0.224 | 0.087 | 0.672 | 0.437 | yes |
| 6109 | -0.000 | -0.000 | -4.023 | 0.818 | no |
| 6110 | 0.419 | 0.003 | 1.883 | 0.556 | yes |
| 6114 | -0.001 | 0.001 | -4.846 | 0.845 | no |
| 6116 | -0.126 | -0.025 | -1.170 | 0.813 | no |
| 6120 | -0.002 | -0.006 | -0.020 | -0.001 | no |
| 6123 | -0.056 | 0.008 | -2.180 | 0.733 | no |
