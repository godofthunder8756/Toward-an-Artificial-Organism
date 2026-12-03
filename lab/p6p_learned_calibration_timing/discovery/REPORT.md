# P6p learned calibration timing

Complete and valid True.

## MATCHED

Comparative gate 0/8. Median gain over strongest restricted rival +0.00036.

| Policy | Calibration MSE | Overwrite / erasure AUROC | Early tokens |
| --- | ---: | ---: | ---: |
| FACTORED | 0.01616 | 0.8060 / 0.8371 | 38.41% |
| JOINT_RIDGE | 0.01623 | 0.8052 / 0.8367 | 37.63% |
| THRESHOLD_PAIR | 0.01569 | 0.8092 / 0.8420 | 37.37% |
| DAMAGE | 0.01643 | 0.8034 / 0.8352 | 39.84% |
| PORT | 0.02310 | 0.7791 / 0.8003 | 85.68% |
| INHERITED | 0.01825 | 0.7913 / 0.8176 | 58.07% |
| ALL_EARLY | 0.02282 | 0.7633 / 0.7831 | 100.00% |
| ALL_WAIT | 0.04615 | 0.7775 / 0.7951 | 0.00% |
| SWAP_DAMAGE | 0.03386 | 0.7826 / 0.8023 | 38.48% |
| SWAP_PORT | 0.01684 | 0.8081 / 0.8377 | 38.48% |
| HINDSIGHT | 0.00993 | 0.8379 / 0.8829 | 37.37% |

SWAP_DAMAGE median allocation change 47.40%.
SWAP_PORT median allocation change 9.11%.

## SHIFTED

Comparative gate 0/8. Median gain over strongest restricted rival +0.00111.

| Policy | Calibration MSE | Overwrite / erasure AUROC | Early tokens |
| --- | ---: | ---: | ---: |
| FACTORED | 0.04286 | 0.7310 / 0.7311 | 49.74% |
| JOINT_RIDGE | 0.04292 | 0.7299 / 0.7284 | 49.54% |
| THRESHOLD_PAIR | 0.04258 | 0.7325 / 0.7333 | 48.37% |
| DAMAGE | 0.04379 | 0.7288 / 0.7209 | 52.54% |
| PORT | 0.05096 | 0.6994 / 0.6924 | 85.61% |
| INHERITED | 0.04741 | 0.7164 / 0.6980 | 70.38% |
| ALL_EARLY | 0.05290 | 0.6931 / 0.6824 | 100.00% |
| ALL_WAIT | 0.08627 | 0.7033 / 0.6998 | 0.00% |
| SWAP_DAMAGE | 0.06552 | 0.7021 / 0.6966 | 50.46% |
| SWAP_PORT | 0.04446 | 0.7322 / 0.7242 | 50.33% |
| HINDSIGHT | 0.02473 | 0.7922 / 0.8128 | 41.54% |

SWAP_DAMAGE median allocation change 47.46%.
SWAP_PORT median allocation change 11.52%.
