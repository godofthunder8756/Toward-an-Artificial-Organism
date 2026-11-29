# P0b: is self-maintenance read off the integrity variable? seeds 6100-6127

**Overall: INTEGRITY_VARIABLE_DRIVES_MAINTENANCE.** Valid: True (directions and push fitted 28, needed >= 0.8 of seeds; monitor PRESENT; intact targeting PRESENT; the probe push moves abstention: PRESENT). Design fit (discovery rule): True. Seeds: 28. Intact payoff identical to P0a's in 28 of 28 seeds.
Sites: probe = the step at which the monitor sets the report (the push or clamp is carried on to the decision); gap = gap step 1, where the repair decision is read. Doses of d: 0.5, 1.0, 2.0; the random push r has the norm of d. Re-tuning biases: -2.0, -1.0, 0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0.

## Primaries (Holm over two)

- P0B_1 cause: repair probability after +d - after +r at the probe step (clear undamaged trials): 25/28 > 0 (sign p 0.0000, Holm 0.0000; median 0.0424) PRESENT
- P0B_2 targeting needs d: targeting intact - with d clamped at the probe step (record pass): 26/28 > 0 (sign p 0.0000, Holm 0.0000; median 0.6409) PRESENT

## Validity

- monitor (intact): abstention after a conflict - after a same overwrite: 28/28 > 0 (sign p 0.0000, Holm n/a; median 0.7296) PRESENT
- targeting (intact): repair after a conflict - after a same overwrite: 25/28 > 0 (sign p 0.0000, Holm n/a; median 0.6417) PRESENT
- manipulation: abstention after +d - after +r at the probe step: 23/27 > 0 (sign p 0.0003, Holm n/a; median 0.0105) PRESENT

## Secondary

- the probe lesion lowers the monitor (intact - lesioned; reported, not required in v2): 21/28 > 0 (sign p 0.0125, Holm n/a; median 0.0120) PRESENT
- value_removed: 27/28 > 0 (sign p 0.0000, Holm n/a; median 6.0107) PRESENT
- maint_value_lesion: 0/28 > 0 (sign p 0.0000, Holm n/a; median -4.1846) REVERSED
- dose_05: 24/28 > 0 (sign p 0.0002, Holm n/a; median 0.0017) PRESENT
- dose_2: 25/28 > 0 (sign p 0.0000, Holm n/a; median 0.5239) PRESENT
- probe_minus_step3: 16/28 > 0 (sign p 0.5716, Holm n/a; median 0.0042) NOT_DETECTED
- cause_gap: 25/28 > 0 (sign p 0.0000, Holm n/a; median 0.2413) PRESENT
- target_removed_gap: 25/28 > 0 (sign p 0.0000, Holm n/a; median 0.6415) PRESENT
- retuned_minus_blind: 2/28 > 0 (sign p 0.0000, Holm n/a; median -0.8691) REVERSED
- dose response monotone (0.5 <= 1 <= 2) in 26 of 28 seeds

## Medians

| measure | median |
| --- | --- |
| target_share_removed | 0.9999 |
| monitor_share_removed | 0.0186 |
| maint_value_intact | 1.9736 |
| maint_value_lesion | -4.1846 |
| cos_probe_gap | 0.5563 |
| best_bias | 5.0000 |
| push_probe.prep_none | 0.0008 |
| push_gap.prep_none | 0.0007 |
| push_probe.prep_r | 0.0013 |
| push_gap.prep_r | 0.0014 |
| push_probe.prep_d05 | 0.0036 |
| push_gap.prep_d05 | 0.0198 |
| push_probe.prep_d | 0.0477 |
| push_gap.prep_d | 0.2437 |
| push_probe.prep_d2 | 0.5264 |
| push_gap.prep_d2 | 0.8829 |
| push_probe.abstain_r | 0.0042 |
| push_gap.abstain_r | 0.0007 |
| push_probe.abstain_d05 | 0.0029 |
| push_gap.abstain_d05 | 0.0010 |
| push_probe.abstain_d | 0.0129 |
| push_gap.abstain_d | 0.0007 |
| push_probe.abstain_d2 | 0.3009 |
| push_gap.abstain_d2 | 0.0010 |
| record_intact.abstain_conflict | 0.7544 |
| record_lesion_probe.abstain_conflict | 0.7303 |
| record_lesion_gap.abstain_conflict | 0.7548 |
| record_intact.abstain_same | 0.0062 |
| record_lesion_probe.abstain_same | 0.0053 |
| record_lesion_gap.abstain_same | 0.0059 |
| record_intact.prep_conflict | 0.6452 |
| record_lesion_probe.prep_conflict | 0.0007 |
| record_lesion_gap.prep_conflict | 0.0011 |
| record_intact.prep_same | 0.0025 |
| record_lesion_probe.prep_same | 0.0007 |
| record_lesion_gap.prep_same | 0.0008 |
| intact.own | 17.8867 |
| lesion_probe.own | 11.5049 |
| intact.blind_best | 15.8916 |
| lesion_probe.blind_best | 15.7832 |
| intact.never | 11.5205 |
| lesion_probe.never | 11.2998 |
| lesion_gap.retuned | 14.9600 |

## Per seed

| seed | monitor | target | cause (probe) | target removed | value removed | target share removed | dose 2 | cause (gap) | probe - step 3 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6100 | 0.760 | -0.001 | -0.002 | -0.000 | -0.00 | n/a | -0.002 | -0.000 | -0.002 |
| 6101 | 0.258 | 0.331 | 0.045 | 0.328 | 2.94 | 0.99 | 0.324 | 0.027 | 0.015 |
| 6102 | 0.698 | 0.686 | 0.282 | 0.686 | 6.83 | 1.00 | 0.871 | 0.501 | 0.208 |
| 6103 | 0.793 | 0.704 | 0.040 | 0.704 | 6.83 | 1.00 | 0.633 | 0.489 | 0.030 |
| 6104 | 0.710 | 0.570 | 0.077 | 0.567 | 5.33 | 0.99 | 0.554 | 0.250 | 0.076 |
| 6105 | 0.759 | 0.680 | 0.013 | 0.678 | 6.42 | 1.00 | 0.519 | 0.172 | -0.320 |
| 6106 | 0.437 | 0.425 | 0.009 | 0.425 | 5.71 | 1.00 | 0.516 | 0.025 | 0.009 |
| 6107 | 0.731 | 0.669 | 0.120 | 0.669 | 7.10 | 1.00 | 0.617 | 0.462 | -0.006 |
| 6108 | 0.730 | 0.656 | 0.171 | 0.657 | 8.09 | 1.00 | 0.907 | 0.307 | -0.007 |
| 6109 | 0.819 | 0.778 | 0.336 | 0.776 | 5.84 | 1.00 | 0.908 | 0.351 | -0.027 |
| 6110 | 0.532 | 0.491 | 0.034 | 0.489 | 3.97 | 1.00 | 0.502 | 0.145 | 0.004 |
| 6111 | 0.842 | 0.800 | 0.163 | 0.790 | 5.44 | 0.99 | 0.886 | 0.705 | -0.131 |
| 6112 | 0.604 | 0.541 | 0.006 | 0.542 | 5.86 | 1.00 | 0.552 | 0.072 | 0.006 |
| 6113 | 0.791 | 0.669 | 0.023 | 0.665 | 5.27 | 0.99 | 0.436 | 0.246 | 0.020 |
| 6114 | 0.691 | 0.234 | 0.021 | 0.235 | 6.91 | 1.01 | 0.249 | 0.079 | 0.020 |
| 6115 | 0.784 | 0.566 | 0.000 | 0.566 | 6.34 | 1.00 | 0.081 | 0.155 | -0.051 |
| 6116 | 0.784 | 0.733 | 0.076 | 0.732 | 6.62 | 1.00 | 0.615 | 0.455 | 0.025 |
| 6117 | 0.730 | 0.596 | 0.005 | 0.595 | 5.95 | 1.00 | 0.213 | 0.123 | 0.003 |
| 6118 | 0.617 | 0.639 | 0.484 | 0.638 | 6.03 | 1.00 | 0.942 | 0.274 | 0.482 |
| 6119 | 0.804 | 0.603 | 0.052 | 0.603 | 6.13 | 1.00 | 0.481 | 0.160 | 0.052 |
| 6120 | 0.703 | 0.645 | 0.007 | 0.643 | 5.91 | 1.00 | 0.338 | 0.208 | 0.006 |
| 6121 | 0.693 | 0.599 | 0.005 | 0.600 | 6.00 | 1.00 | 0.305 | 0.253 | 0.004 |
| 6122 | 0.713 | 0.659 | 0.084 | 0.658 | 6.32 | 1.00 | 0.859 | 0.237 | -0.065 |
| 6123 | 0.806 | 0.744 | 0.216 | 0.745 | 6.50 | 1.00 | 0.893 | 0.613 | -0.047 |
| 6124 | 0.845 | 0.805 | 0.436 | 0.805 | 7.29 | 1.00 | 0.966 | 0.726 | 0.349 |
| 6125 | 0.133 | -0.000 | -0.000 | 0.000 | 0.18 | n/a | -0.000 | -0.000 | -0.000 |
| 6126 | 0.574 | 0.750 | 0.353 | 0.750 | 6.32 | 1.00 | 0.529 | 0.549 | -0.010 |
| 6127 | 0.759 | -0.000 | -0.000 | -0.000 | 0.16 | n/a | -0.000 | -0.000 | -0.000 |
