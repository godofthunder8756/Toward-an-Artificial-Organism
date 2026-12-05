# P7g outcome-trained source upkeep

Audited 8 substrates.

## MATCHED

value_gate 4/8.
causal_gate 8/8.

| Arm | Joint MSE | Body MSE | World MSE | Attribution accuracy | Body write rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| OUTCOME | 0.030766 | 0.013987 | 0.017172 | 0.694780 | 0.433006 |
| WORLD_ONLY | 0.033319 | 0.014649 | 0.018650 | 0.673416 | 0.443467 |
| LABEL | 0.036072 | 0.015929 | 0.020415 | 0.693023 | 0.493010 |
| ANALYTIC | 0.031861 | 0.014156 | 0.018211 | 0.699180 | 0.482428 |
| REPLACED | 0.036279 | 0.016662 | 0.019828 | 0.703293 | 0.471355 |
| FORCE_BODY | 0.065991 | 0.025851 | 0.040478 | 0.500000 | 1.000000 |
| FORCE_WORLD | 0.044224 | 0.020000 | 0.024224 | 0.500000 | 0.000000 |

gain +0.001005.
harm -0.000023.
flip +0.184602.
replacement_loss +0.005070.
oracle_room +0.010686.

## SHIFTED

value_gate 4/8.
causal_gate 8/8.

| Arm | Joint MSE | Body MSE | World MSE | Attribution accuracy | Body write rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| OUTCOME | 0.061429 | 0.026082 | 0.035652 | 0.647528 | 0.391016 |
| WORLD_ONLY | 0.064681 | 0.028528 | 0.036763 | 0.634269 | 0.349252 |
| LABEL | 0.068062 | 0.027336 | 0.040574 | 0.660254 | 0.497367 |
| ANALYTIC | 0.062928 | 0.025657 | 0.037333 | 0.657723 | 0.463376 |
| REPLACED | 0.067696 | 0.030548 | 0.037713 | 0.685249 | 0.442998 |
| FORCE_BODY | 0.110414 | 0.039854 | 0.069664 | 0.500000 | 1.000000 |
| FORCE_WORLD | 0.079208 | 0.036450 | 0.042758 | 0.500000 | 0.000000 |

gain +0.001029.
harm +0.000557.
flip +0.195928.
replacement_loss +0.006403.
oracle_room +0.021853.
