# P7c acquired specialists on the paid forecast

Audited 8 substrates.

## MATCHED

query_gate 1/8.
integrity_gate 0/8.
joint_gate 0/8.

| Arm | Query utility | Conflicting-answer utility | Integrity loss | Brier | Report | Upkeep | Legacy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| TRAINED | 0.987552 | 0.846236 | 0.107347 | 0.127304 | 0.407377 | 0.171896 | 2.918750 |
| FROZEN | 0.985939 | 0.797381 | 0.165408 | — | 0.637163 | 0.171896 | 2.950000 |
| RAW | 0.987552 | 0.809090 | 0.081005 | 0.146547 | 0.381032 | 0.262253 | 2.914062 |
| ADC_INTEGRITY | 0.987552 | 0.846236 | 0.109375 | 0.125049 | 0.384012 | 0.171896 | 2.917187 |
| CUT | 0.987552 | 0.846236 | 0.087728 | 0.174739 | 0.416722 | 0.217582 | 2.917969 |
| RESCUE | 0.987552 | 0.846236 | 0.107347 | 0.127304 | 0.407377 | 0.171896 | 2.918750 |

query_gain -0.000234.
integrity_gain +0.000553.
brier_gain -0.001101.
query_flip +0.000000.
report_flip +0.002212.
upkeep_flip +0.079598.

## SHIFTED

query_gate 0/8.
integrity_gate 0/8.
joint_gate 0/8.

| Arm | Query utility | Conflicting-answer utility | Integrity loss | Brier | Report | Upkeep | Legacy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| TRAINED | 0.984962 | 0.897022 | 0.136521 | 0.169656 | 0.440755 | 0.266855 | 2.883594 |
| FROZEN | 0.984755 | 0.852546 | 0.218574 | — | 0.609976 | 0.266855 | 2.932812 |
| RAW | 0.985548 | 0.916206 | 0.116795 | 0.179882 | 0.377072 | 0.325897 | 2.881250 |
| ADC_INTEGRITY | 0.984962 | 0.897022 | 0.131008 | 0.172963 | 0.387001 | 0.266855 | 2.883594 |
| CUT | 0.985077 | 0.899868 | 0.124604 | 0.208744 | 0.436802 | 0.312180 | 2.882812 |
| RESCUE | 0.984962 | 0.897022 | 0.136521 | 0.169656 | 0.440755 | 0.266855 | 2.883594 |

query_gain -0.000355.
integrity_gain -0.001645.
brier_gain +0.000095.
query_flip +0.004332.
report_flip +0.006347.
upkeep_flip +0.081405.
