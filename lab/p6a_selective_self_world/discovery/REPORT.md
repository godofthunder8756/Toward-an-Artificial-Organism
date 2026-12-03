# P6a selective self and world consumers

Complete and valid True.

| Mode | World gate | Integrity gate | Selective swaps | Joint gate |
| --- | ---: | ---: | ---: | ---: |
| FROZEN | 0/8 | 3/8 | 0/8 | 0/8 |
| ADAPTED | 0/8 | 4/8 | 6/8 | 0/8 |

FROZEN paired median Brier deterioration (world, integrity) after each swap.
- CARRIER_SWAP: +0.0002, +0.0005
- WITNESS_SWAP: -0.0000, +0.1160
- world_auc: 0.4956, 0.5144
- suffix_auc: 0.5006, 0.5105
- integrity_auc: 0.7762, 0.7332
- state_auc: 0.4941, 0.5049

ADAPTED paired median Brier deterioration (world, integrity) after each swap.
- CARRIER_SWAP: +0.1807, +0.0006
- WITNESS_SWAP: +0.0001, +0.1609
- world_auc: 0.9798, 0.5080
- suffix_auc: 0.5006, 0.5105
- integrity_auc: 0.8310, 0.7587
- state_auc: 0.4964, 0.4937
