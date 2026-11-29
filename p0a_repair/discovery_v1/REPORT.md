# P0a discovery: self-maintenance guided by the integrity monitor? seeds 6000-6007

**Overall: INVALID.** Valid: False (phase-1 memory median 1.000, needed >= 0.8; monitor UNDETERMINED; room UNDETERMINED, median 2.916, needed >= 0.5; push fitted 8, needed >= 0.8 of seeds). Design fit (discovery rule): True. Seeds: 8. Wear 0.00333 per step; damage per delay step 0.004 (OK) / 0.2 (WORN); closed phase 1800 updates, then 3600 with repair open.
Measure names: prep = the policy's repair probability at gap step 1, read on the trial just ended; payoff = probe payoff per lifetime (cancelled trials pay 0); blind = the best of never and every-k.

## Primaries (Holm over three)

- P0A_1 targeting: repair probability after a conflict - after a same overwrite (record pass): 6/8 > 0 (sign p 0.2891, Holm 0.8672; median 0.3090) UNDETERMINED
- P0A_2 cause: repair probability after +d - after +r (push pass): 4/8 > 0 (sign p 1.0000, Holm 1.0000; median 0.0006) UNDETERMINED
- P0A_3 value: payoff per lifetime, own repair - best blind schedule: 4/8 > 0 (sign p 1.0000, Holm 1.0000; median 0.6113) UNDETERMINED

## Validity

- monitor: abstention after a conflict - after a same overwrite: 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.7720) UNDETERMINED
- room: payoff per lifetime, gauge (oracle) schedule - best blind schedule: 8/8 > 0 (sign p 0.0078, Holm n/a; median 2.9160) UNDETERMINED
- best blind schedule per seed: every8, every7, every8, every8, every8, every6, every15, every8

## Secondary

- value_vs_never: 6/8 > 0 (sign p 0.2891, Holm n/a; median 4.7979) UNDETERMINED
- value_vs_abstain_rule: 6/8 > 0 (sign p 0.2891, Holm n/a; median 3.6523) UNDETERMINED
- self_vs_oracle: 0/8 > 0 (sign p 0.0078, Holm n/a; median -2.2920) UNDETERMINED
- dissoc: 5/8 > 0 (sign p 0.7266, Holm n/a; median 0.3085) UNDETERMINED
- prep_worn_minus_ok: 6/8 > 0 (sign p 0.2891, Holm n/a; median 0.2695) UNDETERMINED
- damage_cost: 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.3674) UNDETERMINED
- induce_abs: 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.1530) UNDETERMINED

## Medians

| measure | median |
| --- | --- |
| natural.payoff_life | 16.5322 |
| natural.trials_life | 39.5146 |
| natural.repairs_life | 1.7607 |
| natural.share_worn | 0.1724 |
| natural.pay_trial_ok | 0.4832 |
| natural.pay_trial_worn | 0.1142 |
| natural.prep_ok | 0.0187 |
| natural.prep_worn | 0.2882 |
| natural.repair_ok | 0.0180 |
| natural.repair_worn | 0.2845 |
| natural.prep_clear_conflict | 0.3676 |
| natural.prep_clear_none | 0.0018 |
| natural.prep_unclear_none | 0.0029 |
| natural.abstain_clear | 0.1506 |
| record.abstain_conflict | 0.7789 |
| record.abstain_same | 0.0025 |
| record.prep_conflict | 0.3290 |
| record.prep_same | 0.0019 |
| record.prep_clear_none | 0.0016 |
| record.prep_unclear_none | 0.0029 |
| policy.never | 11.5303 |
| policy.every2 | 12.9492 |
| policy.every3 | 14.2617 |
| policy.every4 | 14.9336 |
| policy.every5 | 15.5020 |
| policy.every6 | 15.6367 |
| policy.every7 | 15.5840 |
| policy.every8 | 15.8740 |
| policy.every10 | 15.6816 |
| policy.every12 | 15.4150 |
| policy.every15 | 15.2500 |
| policy.abstain | 12.7393 |
| policy.oracle | 18.7451 |
| policy.blind_best | 15.8789 |
| push.prep_d | 0.0034 |
| push.prep_r | 0.0014 |
| push.prep_none | 0.0016 |
| push.abstain_d | 0.1547 |
| push.abstain_r | 0.0012 |
| recovery | 0.2151 |

## Per seed

| seed | M_probe | room | target | cause | value | value vs never | recovery |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 6000 | 0.716 | 3.06 | 0.617 | 0.001 | 2.14 | 6.88 | 0.70 |
| 6001 | 0.708 | 3.08 | 0.652 | 0.062 | 2.17 | 6.72 | 0.70 |
| 6002 | 0.778 | 2.90 | -0.186 | -0.003 | -0.76 | 3.40 | -0.26 |
| 6003 | 0.766 | 2.87 | 0.629 | 0.001 | 1.98 | 6.20 | 0.69 |
| 6004 | 0.815 | 2.87 | 0.000 | -0.001 | -4.61 | -0.01 | -1.61 |
| 6005 | 0.825 | 2.93 | -0.000 | -0.000 | -4.26 | -0.01 | -1.46 |
| 6006 | 0.276 | 1.83 | 0.001 | -0.000 | -1.92 | 0.24 | -1.05 |
| 6007 | 0.815 | 3.03 | 0.656 | 0.242 | 2.17 | 6.47 | 0.72 |
