# P0b discovery: is self-maintenance read off the monitor's variable? seeds 6000-6007

**Overall: INVALID.** Valid: False (directions and push fitted 8, needed >= 0.8 of seeds; monitor UNDETERMINED; intact targeting UNDETERMINED; the probe push moves abstention: UNDETERMINED; the probe lesion lowers the monitor: UNDETERMINED). Design fit (discovery rule): False. Seeds: 8. Intact payoff identical to P0a's in 8 of 8 seeds.
Sites: probe = the step at which the monitor sets the report (the push or clamp is carried on to the decision); gap = gap step 1, where the repair decision is read. Doses of d: 0.5, 1.0, 2.0; the random push r has the norm of d. Re-tuning biases: -2.0, -1.0, 0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0.

## Primaries (Holm over two)

- P0B_1 cause: repair probability after +d - after +r at the probe step (clear undamaged trials): 7/8 > 0 (sign p 0.0703, Holm 0.0703; median 0.0530) UNDETERMINED
- P0B_2 targeting needs d: targeting intact - with d clamped at the probe step (record pass): 8/8 > 0 (sign p 0.0078, Holm 0.0156; median 0.6630) UNDETERMINED

## Validity

- monitor (intact): abstention after a conflict - after a same overwrite: 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.7661) UNDETERMINED
- targeting (intact): repair after a conflict - after a same overwrite: 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.6636) UNDETERMINED
- manipulation: abstention after +d - after +r at the probe step: 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.0460) UNDETERMINED
- manipulation: monitor intact - with d clamped at the probe step: 6/8 > 0 (sign p 0.2891, Holm n/a; median 0.0106) UNDETERMINED

## Secondary

- value_removed: 8/8 > 0 (sign p 0.0078, Holm n/a; median 6.1953) UNDETERMINED
- maint_value_lesion: 0/8 > 0 (sign p 0.0078, Holm n/a; median -4.3252) UNDETERMINED
- dose_05: 7/8 > 0 (sign p 0.0703, Holm n/a; median 0.0011) UNDETERMINED
- dose_2: 7/8 > 0 (sign p 0.0703, Holm n/a; median 0.7563) UNDETERMINED
- probe_minus_step3: 5/8 > 0 (sign p 0.7266, Holm n/a; median 0.0121) UNDETERMINED
- cause_gap: 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.2378) UNDETERMINED
- target_removed_gap: 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.6611) UNDETERMINED
- retuned_minus_blind: 0/8 > 0 (sign p 0.0078, Holm n/a; median -0.9268) UNDETERMINED
- dose response monotone (0.5 <= 1 <= 2) in 8 of 8 seeds

## Medians

| measure | median |
| --- | --- |
| target_share_removed | 0.9996 |
| monitor_share_removed | 0.0131 |
| maint_value_intact | 2.0371 |
| maint_value_lesion | -4.3252 |
| cos_probe_gap | 0.5999 |
| best_bias | 5.0000 |
| push_probe.prep_none | 0.0012 |
| push_gap.prep_none | 0.0013 |
| push_probe.prep_r | 0.0019 |
| push_gap.prep_r | 0.0016 |
| push_probe.prep_d05 | 0.0035 |
| push_gap.prep_d05 | 0.0113 |
| push_probe.prep_d | 0.0539 |
| push_gap.prep_d | 0.2406 |
| push_probe.prep_d2 | 0.7581 |
| push_gap.prep_d2 | 0.9526 |
| push_probe.abstain_r | 0.0026 |
| push_gap.abstain_r | 0.0016 |
| push_probe.abstain_d05 | 0.0040 |
| push_gap.abstain_d05 | 0.0005 |
| push_probe.abstain_d | 0.0523 |
| push_gap.abstain_d | 0.0014 |
| push_probe.abstain_d2 | 0.4856 |
| push_gap.abstain_d2 | 0.0015 |
| record_intact.abstain_conflict | 0.7693 |
| record_lesion_probe.abstain_conflict | 0.7562 |
| record_lesion_gap.abstain_conflict | 0.7610 |
| record_intact.abstain_same | 0.0028 |
| record_lesion_probe.abstain_same | 0.0036 |
| record_lesion_gap.abstain_same | 0.0029 |
| record_intact.prep_conflict | 0.6653 |
| record_lesion_probe.prep_conflict | 0.0016 |
| record_lesion_gap.prep_conflict | 0.0012 |
| record_intact.prep_same | 0.0021 |
| record_lesion_probe.prep_same | 0.0012 |
| record_lesion_gap.prep_same | 0.0016 |
| intact.own | 17.9326 |
| lesion_probe.own | 11.5586 |
| intact.blind_best | 15.9180 |
| lesion_probe.blind_best | 15.8916 |
| intact.never | 11.5283 |
| lesion_probe.never | 11.4336 |
| lesion_gap.retuned | 14.8691 |

## Per seed

| seed | monitor | target | cause (probe) | target removed | value removed | target share removed | dose 2 | cause (gap) | probe - step 3 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6000 | 0.758 | 0.682 | 0.097 | 0.682 | 9.73 | 1.00 | 0.856 | 0.308 | 0.094 |
| 6001 | 0.765 | 0.700 | 0.049 | 0.700 | 6.66 | 1.00 | 0.919 | 0.252 | 0.043 |
| 6002 | 0.767 | 0.712 | 0.170 | 0.711 | 6.22 | 1.00 | 0.948 | 0.451 | 0.144 |
| 6003 | 0.837 | 0.645 | 0.057 | 0.644 | 5.91 | 1.00 | 0.657 | 0.224 | -0.048 |
| 6004 | 0.818 | 0.790 | 0.084 | 0.789 | 6.49 | 1.00 | 0.976 | 0.666 | -0.332 |
| 6005 | 0.838 | 0.000 | -0.003 | 0.000 | 0.06 | 6.67 | -0.002 | 0.000 | -0.002 |
| 6006 | 0.165 | 0.222 | 0.039 | 0.220 | 2.93 | 0.99 | 0.305 | 0.011 | 0.021 |
| 6007 | 0.666 | 0.313 | 0.003 | 0.312 | 6.17 | 1.00 | 0.058 | 0.033 | 0.004 |
