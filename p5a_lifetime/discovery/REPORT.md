# P5a discovery: a lifetime self-estimate fed by the integrity monitor? seeds 5000-5007

**Overall: INVALID.** Valid: False (phase-1 memory median 0.999, needed >= 0.8; monitor UNDETERMINED; room UNDETERMINED, median -0.0529, needed >= 0.01; LIFE fitted 8, needed >= 20). Seeds: 8. Damage per delay step 0.004 (ROBUST) / 0.2 (FRAGILE); opt-out at the cue 0.36 (early = opted out).
Measure names: early = opt-out; pe1 = opt-out probability at the cue.

## Primaries (Holm over three)

- P5A_1 lifetime adaptation: opt-outs late in life, FRAGILE - ROBUST, LIFE against RESET: 4/8 (sign p 1.0000, Holm 1.0000; 0.0070 against -0.0006) UNDETERMINED
- P5A_2 value: payoff per trial, LIFE against RESET: 4/8 (sign p 1.0000, Holm 1.0000; 0.3169 against 0.2917) UNDETERMINED
- P5A_3 monitor-fed: next-trial opt-out probability after +d against +r, LIFE: 4/8 > 0 (sign p 1.0000, Holm 1.0000; median 0.0000) UNDETERMINED

## Validity

- monitor: abstention after a conflict - after a same overwrite, LIFE: 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.7678) UNDETERMINED
- room: payoff SUPPLIED - RESET: 2/8 > 0 (sign p 0.2891, Holm n/a; median -0.0529) UNDETERMINED
- recovery (LIFE - RESET) / (SUPPLIED - RESET), median: 0.167

## Secondary

- delta_late_LIFE: 4/8 > 0 (sign p 1.0000, Holm n/a; median 0.0070) UNDETERMINED
- delta_late_SUPPLIED: 3/8 > 0 (sign p 0.7266, Holm n/a; median -0.0033) UNDETERMINED
- delta_late_RESET: 2/8 > 0 (sign p 0.2891, Holm n/a; median -0.0006) UNDETERMINED
- delta_pe1_LIFE: 4/8 > 0 (sign p 1.0000, Holm n/a; median 0.0069) UNDETERMINED
- within_lifetime_learning_LIFE: 6/8 > 0 (sign p 0.2891, Holm n/a; median 0.0039) UNDETERMINED
- persistence_fragile_LIFE (end - mid): 4/6 > 0 (sign p 0.6875, Holm n/a; median 0.0035) UNDETERMINED
- payoff_LIFE_vs_SUPPLIED: 6/8 (sign p 0.2891, Holm n/a; 0.3169 against 0.2413) UNDETERMINED
- payoff_fragile_LIFE_vs_RESET: 5/8 (sign p 0.7266, Holm n/a; 0.1730 against 0.0916) UNDETERMINED
- payoff_robust_LIFE_vs_RESET: 0/8 (sign p 0.0078, Holm n/a; 0.4715 against 0.4852) UNDETERMINED
- carry_l2_LIFE: 6/8 > 0 (sign p 0.2891, Holm n/a; median 0.0005) UNDETERMINED
- carry_vs_none_LIFE: 2/8 > 0 (sign p 0.2891, Holm n/a; median -0.0003) UNDETERMINED
- carry_after_report_LIFE: 3/8 > 0 (sign p 0.7266, Holm n/a; median -0.0003) UNDETERMINED
- carry_early_rate_LIFE: 2/7 > 0 (sign p 0.4531, Holm n/a; median -0.0011) UNDETERMINED
- carry_RESET: 6/8 > 0 (sign p 0.2891, Holm n/a; median 0.0000) UNDETERMINED
- carry_SUPPLIED: 2/8 > 0 (sign p 0.2891, Holm n/a; median -0.0001) UNDETERMINED
- induce_abs_LIFE (d raises abstention on the pushed trial): 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.1947) UNDETERMINED
- M_probe_RESET: 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.5907) UNDETERMINED
- M_probe_SUPPLIED: 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.1646) UNDETERMINED

## Medians by arm

| measure | LIFE | RESET | SUPPLIED |
| --- | --- | --- | --- |
| payoff | 0.3169 | 0.2917 | 0.2413 |
| payoff_robust | 0.4715 | 0.4852 | 0.4651 |
| payoff_fragile | 0.1730 | 0.0916 | 0.0032 |
| early_first_robust | 0.0444 | 0.0025 | 0.0027 |
| early_first_fragile | 0.0443 | 0.0000 | 0.0000 |
| early_late_robust | 0.0078 | 0.0025 | 0.0050 |
| early_late_fragile | 0.0095 | 0.0026 | 0.0002 |
| delta_late | 0.0070 | -0.0006 | -0.0033 |
| pe1_late_robust | 0.0085 | 0.0028 | 0.0046 |
| pe1_late_fragile | 0.0095 | 0.0029 | 0.0002 |
| early_mid_fragile | 0.0075 | 0.0028 | 0.0004 |
| early_end_fragile | 0.0106 | 0.0024 | 0.0002 |
| abstain_conflict | 0.8018 | 0.5974 | 0.2050 |
| abstain_same | 0.0196 | 0.0050 | 0.0469 |
| M_probe | 0.7678 | 0.5907 | 0.1646 |
| pe1_l1_d | 0.0043 | 0.0029 | 0.0036 |
| pe1_l1_r | 0.0032 | 0.0029 | 0.0034 |
| pe1_l1_none | 0.0028 | 0.0029 | 0.0035 |
| carry | 0.0000 | 0.0000 | -0.0001 |
| carry_l2 | 0.0005 | -0.0000 | -0.0000 |
| induce_abs | 0.1947 | 0.0314 | 0.0042 |
| norm_d | 2.2243 | 2.0219 | 0.3280 |
