# P5l learned prediction across repair — discovery

Status: **DISCOVERY_QUALIFIES**

Direct Brier learning, not A2C. Supplied reduced machine; no Layer 5 or consciousness claim.

Validity: {'finite_metrics': True, 'frozen_config': True, 'evaluation_table_checks': True, 'models_not_below_bayes': True, 'model_risk_decomposition': True, 'reset_near_optimal_suffix': True, 'baseline_consistency': True}

Full-history Bayes Brier: 0.111288555573; optimal suffix Brier: 0.11228892718; room: 0.00100037160688.

| Seed | Carry Brier | Reset Brier | Erased carry | Gain over optimal suffix | History lesion | Bayes regret | Reset regret | Room recovered | Prefix permutation loss (descriptive) | Pass |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 7100 | 0.111583177 | 0.112384460 | 0.122115387 | 0.000705751 | 0.010532210 | 0.000294621 | 0.000095533 | 0.705488 | 0.002405445 | True |
| 7101 | 0.111367898 | 0.112300569 | 0.118734867 | 0.000921029 | 0.007366968 | 0.000079343 | 0.000011641 | 0.920687 | 0.001813528 | True |
| 7102 | 0.111395346 | 0.112353952 | 0.118698275 | 0.000893581 | 0.007302930 | 0.000106790 | 0.000065025 | 0.893249 | 0.001881408 | True |
| 7103 | 0.111362764 | 0.112316081 | 0.118672920 | 0.000926163 | 0.007310156 | 0.000074209 | 0.000027154 | 0.925819 | 0.001859477 | True |
| 7104 | 0.111443379 | 0.112348687 | 0.120156007 | 0.000845548 | 0.008712628 | 0.000154824 | 0.000059760 | 0.845234 | 0.002220081 | True |
| 7105 | 0.111458752 | 0.112530358 | 0.120043150 | 0.000830175 | 0.008584398 | 0.000170197 | 0.000241431 | 0.829867 | 0.001707796 | True |
| 7106 | 0.111460122 | 0.112435992 | 0.119109948 | 0.000828805 | 0.007649826 | 0.000171567 | 0.000147064 | 0.828497 | 0.001655707 | True |
| 7107 | 0.111453163 | 0.112378591 | 0.122790716 | 0.000835764 | 0.011337553 | 0.000164608 | 0.000089664 | 0.835453 | 0.001893956 | True |

Joint qualifying seeds: 8/8.
Gate: gain over optimal suffix and history-erasure loss both >=0.0001 in >=6/8 seeds.
All 6,561 histories are scored with their generating probabilities; no sampled evaluation outcomes.
