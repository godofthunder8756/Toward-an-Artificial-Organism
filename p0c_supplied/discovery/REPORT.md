# P0c discovery: does self-maintenance need a self-learned evaluator? seeds 6000-6007

**Overall: INVALID.** Valid: False (phase-1 memory median 1.000, needed >= 0.8; room UNDETERMINED, median 2.898, needed >= 0.5; SUPPLIED learns targeted repair with its analyzer: UNDETERMINED). Design fit (discovery rule): True. Seeds: 8.
SELF = P0a's agent (frozen measures); SUPPLIED = the same network and training with an exact damage analyzer as input, evaluated with it working (on) and silent. Payoffs per lifetime on P0a's lifetimes.

## Primaries (Holm over three)

- P0C_1 gain: payoff SUPPLIED (on) - SELF: 5/8 > 0 (sign p 0.7266, Holm 0.7266; median 0.0205) UNDETERMINED
- P0C_2 brittleness: payoff SELF - SUPPLIED (silent): 8/8 > 0 (sign p 0.0078, Holm 0.0234; median 17.0215) UNDETERMINED
- P0C_3 displacement: targeting SELF - SUPPLIED (silent) (record pass): 8/8 > 0 (sign p 0.0078, Holm 0.0234; median 0.6492) UNDETERMINED

## Validity

- room (P0a): gauge - best blind schedule: 8/8 > 0 (sign p 0.0078, Holm n/a; median 2.8984) UNDETERMINED
- SUPPLIED (on) targeting: repair after a conflict - after a same overwrite: 7/8 > 0 (sign p 0.0703, Holm n/a; median 0.8884) UNDETERMINED

## Secondary

- monitor_displaced: 8/8 > 0 (sign p 0.0078, Holm n/a; median 0.7678) UNDETERMINED
- maint_on: 8/8 > 0 (sign p 0.0078, Holm n/a; median 2.0381) UNDETERMINED
- maint_silent: 0/8 > 0 (sign p 0.0078, Holm n/a; median -13.1924) UNDETERMINED
- silent_vs_never_self: 0/8 > 0 (sign p 0.0078, Holm n/a; median -11.3779) UNDETERMINED
- on_vs_oracle: 0/8 > 0 (sign p 0.0078, Holm n/a; median -0.8125) UNDETERMINED

## Medians

| measure | median |
| --- | --- |
| norm_d_ratio | 0.0231 |
| pay_self | 17.9326 |
| pay_on | 17.9355 |
| pay_silent | 0.0312 |
| target_self | 0.6492 |
| target_on | 0.8884 |
| target_silent | -0.0000 |
| M_self | 0.7688 |
| M_on | 0.9971 |
| M_silent | -0.0002 |
| maint_self | 2.0371 |
| maint_on | 2.0381 |
| maint_silent | -13.1924 |
| repairs_on | 2.2686 |
| repairs_silent | 0.0312 |

## Per seed

| seed | pay SELF | pay on | pay silent | target SELF | target on | target silent | monitor SELF | monitor silent | d norm ratio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6000 | 17.92 | 17.93 | -0.47 | 0.668 | 0.942 | -0.000 | 0.744 | 0.001 | 0.02 |
| 6001 | 17.97 | 15.92 | -0.78 | 0.711 | -0.246 | 0.000 | 0.772 | 0.002 | 0.02 |
| 6002 | 18.14 | 17.81 | 2.39 | 0.715 | 0.715 | -0.000 | 0.766 | 0.000 | 0.02 |
| 6003 | 17.96 | 18.02 | 1.37 | 0.630 | 0.953 | 0.000 | 0.819 | -0.000 | 0.06 |
| 6004 | 17.95 | 17.98 | 2.85 | 0.779 | 0.994 | -0.000 | 0.811 | 0.000 | 0.11 |
| 6005 | 11.77 | 18.10 | -1.60 | 0.000 | 0.835 | -0.000 | 0.841 | -0.000 | 0.01 |
| 6006 | 17.89 | 17.61 | 0.16 | 0.235 | 0.778 | -0.000 | 0.168 | -0.002 | 0.02 |
| 6007 | 17.36 | 17.94 | -0.10 | 0.324 | 0.980 | -0.000 | 0.673 | -0.000 | 0.03 |
