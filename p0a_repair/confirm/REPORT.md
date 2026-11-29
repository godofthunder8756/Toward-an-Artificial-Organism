# P0a: self-maintenance guided by the integrity monitor? seeds 6100-6127

**Overall: MONITOR_DRIVEN_SELF_MAINTENANCE.** Valid: True (phase-1 memory median 0.999, needed >= 0.8; monitor PRESENT; room PRESENT, median 2.912, needed >= 0.5; push fitted 28, needed >= 0.8 of seeds). Design fit (discovery rule): True. Seeds: 28. Wear 0.00333 per step; damage per delay step 0.004 (OK) / 0.2 (WORN); closed phase 1800 updates, then 7200 with repair open.
Measure names: prep = the policy's repair probability at gap step 1, read on the trial just ended; payoff = probe payoff per lifetime (cancelled trials pay 0); blind = the best of never and every-k.

## Primaries (Holm over three)

- P0A_1 targeting: repair probability after a conflict - after a same overwrite (record pass): 25/28 > 0 (sign p 0.0000, Holm 0.0001; median 0.6537) PRESENT
- P0A_2 cause: repair probability after +d - after +r (push pass): 23/28 > 0 (sign p 0.0009, Holm 0.0009; median 0.0200) PRESENT
- P0A_3 value: payoff per lifetime, own repair - best blind schedule: 25/28 > 0 (sign p 0.0000, Holm 0.0001; median 1.9736) PRESENT

## Validity

- monitor: abstention after a conflict - after a same overwrite: 28/28 > 0 (sign p 0.0000, Holm n/a; median 0.7314) PRESENT
- room: payoff per lifetime, gauge (oracle) schedule - best blind schedule: 28/28 > 0 (sign p 0.0000, Holm n/a; median 2.9121) PRESENT
- best blind schedule per seed: every8, every8, every8, every8, every8, every8, every8, every8, every8, every8, every10, every8, every8, every10, every8, every8, every10, every10, every6, every8, every8, every8, every10, every8, every10, every15, every8, every8

## Secondary

- value_vs_never: 26/28 > 0 (sign p 0.0000, Holm n/a; median 6.2588) PRESENT
- value_vs_abstain_rule: 26/28 > 0 (sign p 0.0000, Holm n/a; median 5.1357) PRESENT
- self_vs_oracle: 0/28 > 0 (sign p 0.0000, Holm n/a; median -0.9033) REVERSED
- dissoc: 25/28 > 0 (sign p 0.0000, Holm n/a; median 0.6543) PRESENT
- prep_worn_minus_ok: 25/28 > 0 (sign p 0.0000, Holm n/a; median 0.5038) PRESENT
- damage_cost: 28/28 > 0 (sign p 0.0000, Holm n/a; median 0.3378) PRESENT
- induce_abs: 25/28 > 0 (sign p 0.0000, Holm n/a; median 0.0749) PRESENT

## Medians

| measure | median |
| --- | --- |
| natural.payoff_life | 17.8867 |
| natural.trials_life | 39.0254 |
| natural.repairs_life | 2.2178 |
| natural.share_worn | 0.0712 |
| natural.pay_trial_ok | 0.4833 |
| natural.pay_trial_worn | 0.1403 |
| natural.prep_ok | 0.0227 |
| natural.prep_worn | 0.5274 |
| natural.repair_ok | 0.0226 |
| natural.repair_worn | 0.5263 |
| natural.prep_clear_conflict | 0.7434 |
| natural.prep_clear_none | 0.0007 |
| natural.prep_unclear_none | 0.0009 |
| natural.abstain_clear | 0.0781 |
| record.abstain_conflict | 0.7674 |
| record.abstain_same | 0.0071 |
| record.prep_conflict | 0.6553 |
| record.prep_same | 0.0022 |
| record.prep_clear_none | 0.0007 |
| record.prep_unclear_none | 0.0010 |
| policy.never | 11.5205 |
| policy.every2 | 13.0107 |
| policy.every3 | 14.2822 |
| policy.every4 | 14.9980 |
| policy.every5 | 15.4824 |
| policy.every6 | 15.6318 |
| policy.every7 | 15.6543 |
| policy.every8 | 15.8516 |
| policy.every10 | 15.7402 |
| policy.every12 | 15.3281 |
| policy.every15 | 15.3262 |
| policy.abstain | 12.7646 |
| policy.oracle | 18.8057 |
| policy.blind_best | 15.8916 |
| push.prep_d | 0.0213 |
| push.prep_r | 0.0008 |
| push.prep_none | 0.0007 |
| push.abstain_d | 0.1215 |
| push.abstain_r | 0.0022 |
| recovery | 0.6903 |

## Per seed

| seed | M_probe | room | target | cause | value | value vs never | recovery |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 6100 | 0.759 | 2.84 | -0.001 | -0.000 | -4.19 | -0.04 | -1.48 |
| 6101 | 0.248 | 1.45 | 0.344 | 0.029 | 0.72 | 3.11 | 0.50 |
| 6102 | 0.719 | 2.92 | 0.706 | 0.074 | 2.13 | 6.92 | 0.73 |
| 6103 | 0.789 | 3.00 | 0.697 | 0.011 | 2.16 | 6.67 | 0.72 |
| 6104 | 0.689 | 3.11 | 0.554 | 0.001 | 1.84 | 5.84 | 0.59 |
| 6105 | 0.776 | 2.87 | 0.701 | 0.333 | 2.19 | 7.16 | 0.76 |
| 6106 | 0.451 | 2.66 | 0.439 | -0.000 | 1.49 | 5.78 | 0.56 |
| 6107 | 0.725 | 3.04 | 0.669 | 0.126 | 2.16 | 6.85 | 0.71 |
| 6108 | 0.738 | 2.92 | 0.666 | 0.178 | 2.02 | 6.35 | 0.69 |
| 6109 | 0.823 | 3.07 | 0.787 | 0.362 | 2.14 | 6.24 | 0.70 |
| 6110 | 0.528 | 2.68 | 0.491 | 0.030 | 1.70 | 4.89 | 0.63 |
| 6111 | 0.850 | 3.02 | 0.811 | 0.295 | 2.25 | 6.79 | 0.75 |
| 6112 | 0.603 | 2.87 | 0.538 | -0.000 | 1.91 | 6.00 | 0.67 |
| 6113 | 0.785 | 2.90 | 0.678 | 0.003 | 2.05 | 6.50 | 0.71 |
| 6114 | 0.680 | 2.98 | 0.227 | 0.001 | 0.95 | 6.17 | 0.32 |
| 6115 | 0.769 | 3.00 | 0.563 | 0.052 | 2.16 | 6.31 | 0.72 |
| 6116 | 0.786 | 2.95 | 0.729 | 0.051 | 2.08 | 6.72 | 0.71 |
| 6117 | 0.745 | 2.91 | 0.625 | 0.001 | 1.98 | 6.65 | 0.68 |
| 6118 | 0.643 | 2.86 | 0.653 | 0.002 | 1.93 | 6.24 | 0.68 |
| 6119 | 0.794 | 2.80 | 0.587 | 0.000 | 1.77 | 6.16 | 0.63 |
| 6120 | 0.716 | 2.79 | 0.655 | 0.000 | 1.97 | 6.28 | 0.71 |
| 6121 | 0.703 | 2.69 | 0.622 | 0.000 | 1.94 | 6.13 | 0.72 |
| 6122 | 0.711 | 3.03 | 0.662 | 0.150 | 2.20 | 6.46 | 0.73 |
| 6123 | 0.819 | 3.04 | 0.759 | 0.263 | 2.24 | 6.41 | 0.73 |
| 6124 | 0.845 | 2.92 | 0.804 | 0.087 | 2.00 | 6.46 | 0.69 |
| 6125 | 0.129 | 0.99 | -0.000 | -0.000 | -0.51 | -0.04 | -0.52 |
| 6126 | 0.582 | 2.88 | 0.748 | 0.363 | 1.86 | 6.21 | 0.64 |
| 6127 | 0.749 | 3.08 | -0.000 | -0.000 | -4.77 | 0.15 | -1.55 |
