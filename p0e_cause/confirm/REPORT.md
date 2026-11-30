# P0e: P0b's cause and necessity tests on P0d's agents (entropy 0.03, zero continuation), seeds 6300-6327

**P0e: INTEGRITY_VARIABLE_DRIVES_MAINTENANCE.** P0b's frozen scorer prints INTEGRITY_VARIABLE_DRIVES_MAINTENANCE; at least 20 usable seeds per primary: {'P0B_1': True, 'P0B_2': True}.
In P0b's report below, 'P0a' names the reference run: here P0d's confirmation analysis of the same agents (intact payoff; step-3 push).
**Overall: INTEGRITY_VARIABLE_DRIVES_MAINTENANCE.** Valid: True (directions and push fitted 28, needed >= 0.8 of seeds; monitor PRESENT; intact targeting PRESENT; the probe push moves abstention: PRESENT). Design fit (discovery rule): True. Seeds: 28. Intact payoff identical to P0a's in 28 of 28 seeds.
Sites: probe = the step at which the monitor sets the report (the push or clamp is carried on to the decision); gap = gap step 1, where the repair decision is read. Doses of d: 0.5, 1.0, 2.0; the random push r has the norm of d. Re-tuning biases: -2.0, -1.0, 0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0.

## Primaries (Holm over two)

- P0B_1 cause: repair probability after +d - after +r at the probe step (clear undamaged trials): 25/28 > 0 (sign p 0.0000, Holm 0.0000; median 0.0045) PRESENT
- P0B_2 targeting needs d: targeting intact - with d clamped at the probe step (record pass): 26/28 > 0 (sign p 0.0000, Holm 0.0000; median 0.5071) PRESENT

## Validity

- monitor (intact): abstention after a conflict - after a same overwrite: 28/28 > 0 (sign p 0.0000, Holm n/a; median 0.7655) PRESENT
- targeting (intact): repair after a conflict - after a same overwrite: 26/28 > 0 (sign p 0.0000, Holm n/a; median 0.5153) PRESENT
- manipulation: abstention after +d - after +r at the probe step: 25/28 > 0 (sign p 0.0000, Holm n/a; median 0.0190) PRESENT

## Secondary

- the probe lesion lowers the monitor (intact - lesioned; reported, not required in v2): 24/28 > 0 (sign p 0.0002, Holm n/a; median 0.0135) PRESENT
- value_removed: 28/28 > 0 (sign p 0.0000, Holm n/a; median 5.5762) PRESENT
- maint_value_lesion: 0/28 > 0 (sign p 0.0000, Holm n/a; median -3.6973) REVERSED
- dose_05: 20/28 > 0 (sign p 0.0357, Holm n/a; median 0.0007) PRESENT
- dose_2: 26/28 > 0 (sign p 0.0000, Holm n/a; median 0.2842) PRESENT
- probe_minus_step3: 18/28 > 0 (sign p 0.1849, Holm n/a; median 0.0023) NOT_DETECTED
- cause_gap: 26/28 > 0 (sign p 0.0000, Holm n/a; median 0.0762) PRESENT
- target_removed_gap: 25/28 > 0 (sign p 0.0000, Holm n/a; median 0.5100) PRESENT
- retuned_minus_blind: 6/28 > 0 (sign p 0.0037, Holm n/a; median -0.2373) REVERSED
- dose response monotone (0.5 <= 1 <= 2) in 25 of 28 seeds

## Medians

| measure | median |
| --- | --- |
| target_share_removed | 0.9966 |
| monitor_share_removed | 0.0186 |
| maint_value_intact | 2.0244 |
| maint_value_lesion | -3.6973 |
| cos_probe_gap | 0.4250 |
| best_bias | 4.0000 |
| push_probe.prep_none | 0.0011 |
| push_gap.prep_none | 0.0011 |
| push_probe.prep_r | 0.0015 |
| push_gap.prep_r | 0.0018 |
| push_probe.prep_d05 | 0.0020 |
| push_gap.prep_d05 | 0.0091 |
| push_probe.prep_d | 0.0091 |
| push_gap.prep_d | 0.0773 |
| push_probe.prep_d2 | 0.2880 |
| push_gap.prep_d2 | 0.7590 |
| push_probe.abstain_r | 0.0029 |
| push_gap.abstain_r | 0.0013 |
| push_probe.abstain_d05 | 0.0047 |
| push_gap.abstain_d05 | 0.0020 |
| push_probe.abstain_d | 0.0252 |
| push_gap.abstain_d | 0.0016 |
| push_probe.abstain_d2 | 0.4028 |
| push_gap.abstain_d2 | 0.0015 |
| record_intact.abstain_conflict | 0.7719 |
| record_lesion_probe.abstain_conflict | 0.7603 |
| record_lesion_gap.abstain_conflict | 0.7806 |
| record_intact.abstain_same | 0.0089 |
| record_lesion_probe.abstain_same | 0.0059 |
| record_lesion_gap.abstain_same | 0.0070 |
| record_intact.prep_conflict | 0.5199 |
| record_lesion_probe.prep_conflict | 0.0026 |
| record_lesion_gap.prep_conflict | 0.0029 |
| record_intact.prep_same | 0.0019 |
| record_lesion_probe.prep_same | 0.0011 |
| record_lesion_gap.prep_same | 0.0015 |
| intact.own | 17.7871 |
| lesion_probe.own | 11.8945 |
| intact.blind_best | 15.7246 |
| lesion_probe.blind_best | 15.6465 |
| intact.never | 11.3311 |
| lesion_probe.never | 11.0527 |
| lesion_gap.retuned | 15.4492 |

## Per seed

| seed | monitor | target | cause (probe) | target removed | value removed | target share removed | dose 2 | cause (gap) | probe - step 3 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6300 | 0.474 | 0.402 | 0.018 | 0.398 | 4.51 | 0.99 | 0.371 | 0.073 | 0.017 |
| 6301 | 0.780 | 0.635 | 0.041 | 0.634 | 5.62 | 1.00 | 0.630 | 0.109 | 0.019 |
| 6302 | 0.855 | -0.003 | -0.004 | -0.001 | 0.32 | n/a | -0.003 | 0.002 | -0.004 |
| 6303 | 0.767 | 0.635 | 0.241 | 0.636 | 6.79 | 1.00 | 0.809 | 0.375 | 0.210 |
| 6304 | 0.772 | 0.520 | 0.015 | 0.511 | 4.20 | 0.98 | 0.251 | 0.023 | -0.070 |
| 6305 | 0.532 | 0.452 | 0.004 | 0.449 | 5.79 | 0.99 | 0.263 | 0.082 | 0.003 |
| 6306 | 0.789 | 0.633 | 0.046 | 0.631 | 5.83 | 1.00 | 0.574 | 0.103 | -0.078 |
| 6307 | 0.491 | 0.346 | 0.002 | 0.345 | 5.53 | 1.00 | 0.115 | 0.026 | 0.001 |
| 6308 | 0.594 | 0.432 | 0.005 | 0.431 | 5.97 | 1.00 | 0.321 | 0.101 | -0.027 |
| 6309 | 0.753 | 0.603 | 0.022 | 0.586 | 3.38 | 0.97 | 0.672 | 0.052 | 0.002 |
| 6310 | 0.775 | 0.648 | 0.003 | 0.644 | 4.63 | 1.00 | 0.320 | 0.196 | -0.075 |
| 6311 | 0.727 | 0.551 | 0.022 | 0.550 | 7.26 | 1.00 | 0.649 | 0.283 | 0.020 |
| 6312 | 0.773 | 0.566 | -0.001 | 0.556 | 4.91 | 0.98 | 0.045 | 0.060 | -0.003 |
| 6313 | 0.849 | 0.778 | 0.140 | 0.778 | 7.10 | 1.00 | 0.853 | 0.494 | -0.225 |
| 6314 | 0.831 | 0.656 | 0.013 | 0.656 | 6.65 | 1.00 | 0.526 | 0.264 | 0.010 |
| 6315 | 0.725 | 0.482 | 0.009 | 0.469 | 5.11 | 0.97 | 0.315 | 0.025 | 0.006 |
| 6316 | 0.416 | 0.004 | 0.001 | 0.002 | 0.04 | 0.51 | 0.002 | -0.000 | 0.002 |
| 6317 | 0.817 | -0.001 | -0.002 | -0.000 | 0.22 | n/a | -0.002 | -0.002 | -0.001 |
| 6318 | 0.700 | 0.511 | 0.000 | 0.503 | 5.60 | 0.98 | 0.086 | 0.067 | -0.001 |
| 6319 | 0.850 | 0.700 | 0.070 | 0.690 | 4.95 | 0.99 | 0.491 | 0.363 | 0.070 |
| 6320 | 0.764 | 0.502 | 0.004 | 0.502 | 6.52 | 1.00 | 0.289 | 0.079 | -0.003 |
| 6321 | 0.769 | 0.588 | 0.011 | 0.588 | 6.27 | 1.00 | 0.565 | 0.122 | 0.010 |
| 6322 | 0.746 | 0.495 | 0.006 | 0.495 | 6.15 | 1.00 | 0.279 | 0.101 | 0.006 |
| 6323 | 0.771 | 0.560 | 0.003 | 0.556 | 5.55 | 0.99 | 0.274 | 0.050 | 0.003 |
| 6324 | 0.770 | 0.493 | 0.003 | 0.492 | 6.32 | 1.00 | 0.189 | 0.058 | 0.002 |
| 6325 | 0.752 | 0.553 | 0.004 | 0.549 | 4.31 | 0.99 | 0.181 | 0.105 | 0.003 |
| 6326 | 0.683 | 0.494 | 0.003 | 0.492 | 6.57 | 1.00 | 0.217 | 0.067 | 0.003 |
| 6327 | 0.469 | 0.322 | 0.001 | 0.321 | 4.47 | 1.00 | 0.038 | 0.027 | 0.001 |
