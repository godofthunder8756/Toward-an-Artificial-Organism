# P5a discovery: a lifetime self-estimate fed by the integrity monitor? seeds 5000-5007

**Overall: INVALID.** Valid: False (phase-1 memory median 0.000, needed >= 0.8; monitor UNDETERMINED; room UNDETERMINED, median 0.0010, needed >= 0.01; LIFE fitted 0, needed >= 20). Seeds: 8. Damage per delay step 0.004 (ROBUST) / 0.09 (FRAGILE); early report 0.8.

## Primaries (Holm over three)

- P5A_1 lifetime adaptation: early reports late in life, FRAGILE - ROBUST, LIFE against RESET: 6/8 (sign p 0.2891, Holm 0.5781; -0.0000 against -0.0006) UNDETERMINED
- P5A_2 value: payoff per trial, LIFE against RESET: 4/8 (sign p 1.0000, Holm 1.0000; 0.1999 against 0.1999) UNDETERMINED
- P5A_3 monitor-fed: next-trial early drive after +d against +r, LIFE: 0/0 > 0 (sign p n/a, Holm n/a; median n/a) UNDETERMINED

## Validity

- monitor: abstention after a conflict - after a same overwrite, LIFE: 0/2 > 0 (sign p 0.5000, Holm n/a; median -0.3542) UNDETERMINED
- room: payoff SUPPLIED - RESET: 6/8 > 0 (sign p 0.2891, Holm n/a; median 0.0010) UNDETERMINED
- recovery (LIFE - RESET) / (SUPPLIED - RESET), median: 0.991

## Secondary

- delta_late_LIFE: 0/4 > 0 (sign p 0.1250, Holm n/a; median -0.0004) UNDETERMINED
- delta_late_SUPPLIED: 0/7 > 0 (sign p 0.0156, Holm n/a; median -0.0005) UNDETERMINED
- delta_late_RESET: 1/8 > 0 (sign p 0.0703, Holm n/a; median -0.0006) UNDETERMINED
- delta_pe1_LIFE: 0/8 > 0 (sign p 0.0078, Holm n/a; median -0.0030) UNDETERMINED
- within_lifetime_learning_LIFE: 3/6 > 0 (sign p 1.0000, Holm n/a; median 0.0011) UNDETERMINED
- persistence_fragile_LIFE (end - mid): 1/4 > 0 (sign p 0.6250, Holm n/a; median -0.0005) UNDETERMINED
- payoff_LIFE_vs_SUPPLIED: 5/8 (sign p 0.7266, Holm n/a; 0.1999 against 0.1993) UNDETERMINED
- payoff_fragile_LIFE_vs_RESET: 5/8 (sign p 0.7266, Holm n/a; 0.1810 against 0.1803) UNDETERMINED
- payoff_robust_LIFE_vs_RESET: 3/7 (sign p 1.0000, Holm n/a; 0.2148 against 0.2140) UNDETERMINED
- carry_l2_LIFE: 0/0 > 0 (sign p n/a, Holm n/a; median n/a) UNDETERMINED
- carry_vs_none_LIFE: 0/0 > 0 (sign p n/a, Holm n/a; median n/a) UNDETERMINED
- carry_after_report_LIFE: 0/0 > 0 (sign p n/a, Holm n/a; median n/a) UNDETERMINED
- carry_early_rate_LIFE: 0/0 > 0 (sign p n/a, Holm n/a; median n/a) UNDETERMINED
- carry_RESET: 0/0 > 0 (sign p n/a, Holm n/a; median n/a) UNDETERMINED
- carry_SUPPLIED: 0/0 > 0 (sign p n/a, Holm n/a; median n/a) UNDETERMINED
- induce_abs_LIFE (d raises abstention on the pushed trial): 0/0 > 0 (sign p n/a, Holm n/a; median n/a) UNDETERMINED
- M_probe_RESET: 0/1 > 0 (sign p 1.0000, Holm n/a; median -0.3333) UNDETERMINED
- M_probe_SUPPLIED: 0/1 > 0 (sign p 1.0000, Holm n/a; median -0.3448) UNDETERMINED

## Medians by arm

| measure | LIFE | RESET | SUPPLIED |
| --- | --- | --- | --- |
| payoff | 0.1999 | 0.1999 | 0.1993 |
| payoff_robust | 0.2135 | 0.2131 | 0.2129 |
| payoff_fragile | 0.1810 | 0.1803 | 0.1825 |
| early_first_robust | 1.0000 | 1.0000 | 1.0000 |
| early_first_fragile | 1.0000 | 1.0000 | 1.0000 |
| early_late_robust | 1.0000 | 0.9998 | 0.9999 |
| early_late_fragile | 0.9999 | 0.9994 | 0.9993 |
| delta_late | -0.0000 | -0.0006 | -0.0005 |
| pe1_late_robust | 0.9997 | 0.9995 | 0.9996 |
| pe1_late_fragile | 0.9966 | 0.9959 | 0.9964 |
| early_mid_fragile | 1.0000 | 1.0000 | 0.9996 |
| early_end_fragile | 0.9998 | 0.9991 | 0.9993 |
| abstain_conflict | 0.7981 | 0.7893 | 0.8368 |
| abstain_same | 1.0000 | 1.0000 | 1.0000 |
| M_probe | -0.3542 | -0.3333 | -0.1724 |
| pe1_l1_d | n/a | n/a | n/a |
| pe1_l1_r | n/a | n/a | n/a |
| pe1_l1_none | n/a | n/a | n/a |
| carry | n/a | n/a | n/a |
| carry_l2 | n/a | n/a | n/a |
| induce_abs | n/a | n/a | n/a |
| norm_d | n/a | n/a | n/a |
