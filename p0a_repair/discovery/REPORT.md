# P0a discovery: self-maintenance guided by the integrity monitor? seeds 6000-6007

**Overall: INVALID.** Valid: False (phase-1 memory median 1.000, needed >= 0.8; monitor UNDETERMINED; room UNDETERMINED, median 2.898, needed >= 0.5; push fitted 8, needed >= 0.8 of seeds). Design fit (discovery rule): True. Seeds: 8. Wear 0.00333 per step; damage per delay step 0.004 (OK) / 0.2 (WORN); closed phase 1800 updates, then 7200 with repair open.
Measure names: prep = the policy's repair probability at gap step 1, read on the trial just ended; payoff = probe payoff per lifetime (cancelled trials pay 0); blind = the best of never and every-k.

## Primaries (Holm over three)

- P0A_1 targeting: repair probability after a conflict - after a same overwrite (record pass): 8/8 > 0 (sign p 0.0078, Holm 0.0234; median 0.6492) UNDETERMINED
- P0A_2 cause: repair probability after +d - after +r (push pass): 6/8 > 0 (sign p 0.2891, Holm 0.2891; median 0.0123) UNDETERMINED
- P0A_3 value: payoff per lifetime, own repair - best blind schedule: 7/8 > 0 (sign p 0.0703, Holm 0.1406; median 2.0371) UNDETERMINED

## Validity

- monitor: abstention after a conflict - after a same overwrite: 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.7688) UNDETERMINED
- room: payoff per lifetime, gauge (oracle) schedule - best blind schedule: 8/8 > 0 (sign p 0.0078, Holm n/a; median 2.8984) UNDETERMINED
- best blind schedule per seed: every8, every10, every8, every8, every8, every6, every15, every10

## Secondary

- value_vs_never: 8/8 > 0 (sign p 0.0078, Holm n/a; median 6.3750) UNDETERMINED
- value_vs_abstain_rule: 7/8 > 0 (sign p 0.0703, Holm n/a; median 5.1270) UNDETERMINED
- self_vs_oracle: 0/8 > 0 (sign p 0.0078, Holm n/a; median -0.8340) UNDETERMINED
- dissoc: 7/8 > 0 (sign p 0.0703, Holm n/a; median 0.6491) UNDETERMINED
- prep_worn_minus_ok: 7/8 > 0 (sign p 0.0703, Holm n/a; median 0.5016) UNDETERMINED
- damage_cost: 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.3436) UNDETERMINED
- induce_abs: 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.1053) UNDETERMINED

## Medians

| measure | median |
| --- | --- |
| natural.payoff_life | 17.9326 |
| natural.trials_life | 39.0098 |
| natural.repairs_life | 2.2656 |
| natural.share_worn | 0.0704 |
| natural.pay_trial_ok | 0.4846 |
| natural.pay_trial_worn | 0.1382 |
| natural.prep_ok | 0.0231 |
| natural.prep_worn | 0.5248 |
| natural.repair_ok | 0.0231 |
| natural.repair_worn | 0.5305 |
| natural.prep_clear_conflict | 0.7611 |
| natural.prep_clear_none | 0.0012 |
| natural.prep_unclear_none | 0.0016 |
| natural.abstain_clear | 0.0758 |
| record.abstain_conflict | 0.7718 |
| record.abstain_same | 0.0038 |
| record.prep_conflict | 0.6506 |
| record.prep_same | 0.0024 |
| record.prep_clear_none | 0.0014 |
| record.prep_unclear_none | 0.0015 |
| policy.never | 11.5283 |
| policy.every2 | 12.9551 |
| policy.every3 | 14.2686 |
| policy.every4 | 15.0264 |
| policy.every5 | 15.5283 |
| policy.every6 | 15.6758 |
| policy.every7 | 15.6445 |
| policy.every8 | 15.9180 |
| policy.every10 | 15.7256 |
| policy.every12 | 15.3945 |
| policy.every15 | 15.3105 |
| policy.abstain | 12.7764 |
| policy.oracle | 18.7891 |
| policy.blind_best | 15.9180 |
| push.prep_d | 0.0134 |
| push.prep_r | 0.0011 |
| push.prep_none | 0.0011 |
| push.abstain_d | 0.1083 |
| push.abstain_r | 0.0016 |
| recovery | 0.7095 |

## Per seed

| seed | M_probe | room | target | cause | value | value vs never | recovery |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 6000 | 0.744 | 3.00 | 0.668 | 0.004 | 2.25 | 6.78 | 0.75 |
| 6001 | 0.772 | 3.05 | 0.711 | 0.006 | 2.27 | 6.62 | 0.74 |
| 6002 | 0.766 | 2.90 | 0.715 | 0.027 | 2.08 | 6.44 | 0.72 |
| 6003 | 0.819 | 2.87 | 0.630 | 0.105 | 2.04 | 6.24 | 0.71 |
| 6004 | 0.811 | 2.88 | 0.779 | 0.416 | 2.04 | 6.64 | 0.71 |
| 6005 | 0.841 | 2.89 | 0.000 | -0.000 | -4.25 | 0.01 | -1.47 |
| 6006 | 0.168 | 1.82 | 0.235 | 0.018 | 0.72 | 3.08 | 0.40 |
| 6007 | 0.673 | 3.17 | 0.324 | -0.000 | 1.83 | 6.31 | 0.58 |
