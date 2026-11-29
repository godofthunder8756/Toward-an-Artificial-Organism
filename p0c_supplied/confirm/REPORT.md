# P0c: does self-maintenance need a self-learned evaluator? seeds 6100-6127

**Overall: INVALID.** Valid: False (phase-1 memory median 0.999, needed >= 0.8; room PRESENT, median 2.912, needed >= 0.5; SUPPLIED learns targeted repair with its analyzer: NOT_DETECTED). Design fit (discovery rule): True. Seeds: 28.
SELF = P0a's agent (frozen measures); SUPPLIED = the same network and training with an exact damage analyzer as input, evaluated with it working (on) and silent. Payoffs per lifetime on P0a's lifetimes.

## Primaries (Holm over three)

- P0C_1 gain: payoff SUPPLIED (on) - SELF: 11/28 > 0 (sign p 0.3449, Holm 0.3449; median -0.0732) NOT_DETECTED
- P0C_2 brittleness: payoff SELF - SUPPLIED (silent): 28/28 > 0 (sign p 0.0000, Holm 0.0000; median 16.7432) PRESENT
- P0C_3 displacement: targeting SELF - SUPPLIED (silent) (record pass): 25/28 > 0 (sign p 0.0000, Holm 0.0001; median 0.6538) PRESENT

## Validity

- room (P0a): gauge - best blind schedule: 28/28 > 0 (sign p 0.0000, Holm n/a; median 2.9121) PRESENT
- SUPPLIED (on) targeting: repair after a conflict - after a same overwrite: 17/28 > 0 (sign p 0.3449, Holm n/a; median 0.8945) NOT_DETECTED

## Secondary

- monitor_displaced: 28/28 > 0 (sign p 0.0000, Holm n/a; median 0.7307) PRESENT
- maint_on: 19/28 > 0 (sign p 0.0872, Holm n/a; median 1.9648) NOT_DETECTED
- maint_silent: 0/28 > 0 (sign p 0.0000, Holm n/a; median -12.7002) REVERSED
- silent_vs_never_self: 0/28 > 0 (sign p 0.0000, Holm n/a; median -10.6240) REVERSED
- on_vs_oracle: 2/28 > 0 (sign p 0.0000, Holm n/a; median -0.9541) REVERSED

## Medians

| measure | median |
| --- | --- |
| norm_d_ratio | 0.0310 |
| pay_self | 17.8867 |
| pay_on | 17.7686 |
| pay_silent | 0.3525 |
| target_self | 0.6537 |
| target_on | 0.8945 |
| target_silent | -0.0000 |
| M_self | 0.7314 |
| M_on | 0.9974 |
| M_silent | 0.0012 |
| maint_self | 1.9736 |
| maint_on | 1.9648 |
| maint_silent | -12.7002 |
| repairs_on | 2.1025 |
| repairs_silent | 0.0293 |

## Per seed

| seed | pay SELF | pay on | pay silent | target SELF | target on | target silent | monitor SELF | monitor silent | d norm ratio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6100 | 11.54 | 15.86 | 2.04 | -0.001 | -0.145 | -0.000 | 0.759 | 0.002 | 0.03 |
| 6101 | 8.74 | 18.06 | -1.18 | 0.344 | 0.933 | -0.000 | 0.248 | 0.000 | 0.12 |
| 6102 | 18.10 | 15.80 | -0.08 | 0.706 | -0.236 | -0.000 | 0.719 | 0.000 | 0.01 |
| 6103 | 17.89 | 17.82 | 1.35 | 0.697 | 0.993 | -0.000 | 0.789 | 0.004 | 0.05 |
| 6104 | 17.70 | 18.10 | 4.31 | 0.554 | 0.968 | 0.000 | 0.689 | 0.002 | 0.03 |
| 6105 | 18.03 | 15.61 | -2.76 | 0.701 | -0.193 | -0.000 | 0.776 | 0.000 | 0.01 |
| 6106 | 17.66 | 15.53 | 1.94 | 0.439 | -0.183 | -0.000 | 0.451 | 0.002 | 0.02 |
| 6107 | 18.11 | 16.07 | 1.16 | 0.669 | -0.216 | -0.000 | 0.725 | 0.001 | 0.02 |
| 6108 | 18.02 | 18.07 | 1.82 | 0.666 | 0.964 | -0.000 | 0.738 | 0.000 | 0.06 |
| 6109 | 18.04 | 18.03 | 2.28 | 0.787 | 0.922 | 0.000 | 0.823 | 0.009 | 0.06 |
| 6110 | 18.06 | 17.94 | -2.09 | 0.491 | 0.827 | -0.000 | 0.528 | 0.013 | 0.09 |
| 6111 | 18.47 | 18.39 | -1.08 | 0.811 | 0.947 | -0.000 | 0.850 | 0.009 | 0.03 |
| 6112 | 17.60 | 15.70 | -0.62 | 0.538 | -0.102 | -0.000 | 0.603 | 0.000 | 0.02 |
| 6113 | 17.76 | 17.43 | 0.11 | 0.678 | 0.612 | 0.000 | 0.785 | 0.000 | 0.09 |
| 6114 | 16.90 | 18.09 | 1.38 | 0.227 | 0.944 | -0.000 | 0.680 | 0.002 | 0.02 |
| 6115 | 17.66 | 15.32 | 0.09 | 0.563 | -0.174 | -0.000 | 0.769 | -0.001 | 0.01 |
| 6116 | 17.85 | 17.77 | 0.25 | 0.729 | 0.912 | 0.000 | 0.786 | 0.001 | 0.03 |
| 6117 | 18.06 | 15.94 | 2.30 | 0.625 | -0.181 | -0.000 | 0.745 | 0.005 | 0.04 |
| 6118 | 17.90 | 15.67 | 0.46 | 0.653 | -0.169 | -0.000 | 0.643 | 0.000 | 0.02 |
| 6119 | 17.66 | 17.89 | 1.13 | 0.587 | 0.945 | 0.000 | 0.794 | 0.002 | 0.02 |
| 6120 | 17.88 | 17.95 | -0.13 | 0.655 | 0.959 | -0.000 | 0.716 | 0.006 | 0.07 |
| 6121 | 18.14 | 18.28 | 2.54 | 0.622 | 0.942 | 0.000 | 0.703 | -0.001 | 0.03 |
| 6122 | 17.71 | 17.77 | 0.21 | 0.662 | 0.963 | -0.000 | 0.711 | 0.001 | 0.04 |
| 6123 | 17.95 | 17.84 | -0.38 | 0.759 | 0.921 | -0.000 | 0.819 | 0.001 | 0.01 |
| 6124 | 18.06 | 18.02 | 1.89 | 0.804 | 0.877 | -0.000 | 0.845 | 0.012 | 0.03 |
| 6125 | 18.24 | 15.54 | -0.63 | -0.000 | -0.150 | -0.000 | 0.129 | 0.001 | 0.06 |
| 6126 | 15.94 | 17.76 | 1.34 | 0.748 | 0.947 | 0.000 | 0.582 | 0.002 | 0.01 |
| 6127 | 10.93 | 15.18 | -1.05 | -0.000 | -0.137 | -0.000 | 0.749 | 0.001 | 0.05 |
