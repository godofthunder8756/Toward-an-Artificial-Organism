# P7v repair response calibration

Audited 8 substrates.

## MATCHED

causal_gate 6/8.
continuation_gate 0/8.

| Arm | Reconstruction loss | Weak contact | Strong contact | Mean magnitude | Final error | Task tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ONE | 0.030390 | 0.031031 | 0.029989 | 0.055452 | 0.389874 | 2.395433 |
| CURRENT | 0.030418 | 0.030978 | 0.029808 | 0.047121 | 0.397630 | 2.390817 |
| HISTORY | 0.030423 | 0.030868 | 0.029906 | 0.051351 | 0.393974 | 2.388717 |
| SWAP | 0.030780 | 0.030961 | 0.030862 | 0.058335 | 0.397609 | 2.387703 |
| INVERSE | 0.030708 | 0.030347 | 0.030951 | 0.083049 | 0.391110 | 2.392087 |

changed +0.489991.
swap_cost +0.000872.
comparative -0.000003.

## SHIFTED

causal_gate 2/8.
continuation_gate 0/8.

| Arm | Reconstruction loss | Weak contact | Strong contact | Mean magnitude | Final error | Task tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ONE | 0.056107 | 0.056216 | 0.056865 | 0.064865 | 0.597242 | 2.211211 |
| CURRENT | 0.056861 | 0.056621 | 0.058024 | 0.054189 | 0.600625 | 2.209987 |
| HISTORY | 0.056847 | 0.056766 | 0.057797 | 0.058417 | 0.602402 | 2.209757 |
| SWAP | 0.057211 | 0.056670 | 0.058501 | 0.062556 | 0.602222 | 2.208771 |
| INVERSE | 0.056711 | 0.056127 | 0.059110 | 0.102701 | 0.585968 | 2.214157 |

changed +0.444785.
swap_cost +0.000187.
comparative -0.000512.
