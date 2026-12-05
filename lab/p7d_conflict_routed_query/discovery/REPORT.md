# P7d conflict-routed world specialist

Audited 8 substrates.

## MATCHED

utility_gate 2/8.
conditional_causal_gate 0/8.

| Arm | Query utility | Conflict utility | Report | Upkeep | State MSE | Legacy net |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ROUTED | 0.985245 | 0.883832 | 0.404562 | 0.194154 | 0.009954 | 2.941370 |
| ALWAYS | 0.984776 | 0.883832 | 0.404562 | 0.194154 | 0.009954 | 2.941370 |
| ORIGINAL_QUERY | 0.984826 | 0.879183 | 0.404562 | 0.194154 | 0.009954 | 2.941370 |
| RAW_ROUTED | 0.985565 | 0.908707 | 0.400049 | 0.249368 | 0.042279 | 2.939008 |
| CUT | 0.985555 | 0.883832 | 0.406718 | 0.228521 | 0.029432 | 2.942141 |
| RESCUE | 0.985245 | 0.883832 | 0.404562 | 0.194154 | 0.009954 | 2.941370 |

conflict_count +23.000000.
conditional_gain +0.000000.
whole_trial_gain +0.000542.
query_flip +0.000000.
report_flip +0.004407.
upkeep_flip +0.074679.

## SHIFTED

utility_gate 0/8.
conditional_causal_gate 0/8.

| Arm | Query utility | Conflict utility | Report | Upkeep | State MSE | Legacy net |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ROUTED | 0.980669 | 0.908330 | 0.390513 | 0.307851 | 0.011195 | 2.929617 |
| ALWAYS | 0.982013 | 0.908330 | 0.390513 | 0.307851 | 0.011195 | 2.929617 |
| ORIGINAL_QUERY | 0.980522 | 0.897725 | 0.390513 | 0.307851 | 0.011195 | 2.928055 |
| RAW_ROUTED | 0.980181 | 0.883539 | 0.380258 | 0.368866 | 0.059285 | 2.929598 |
| CUT | 0.980659 | 0.908330 | 0.390513 | 0.353306 | 0.036327 | 2.929605 |
| RESCUE | 0.980669 | 0.908330 | 0.390513 | 0.307851 | 0.011195 | 2.929617 |

conflict_count +32.000000.
conditional_gain -0.009168.
whole_trial_gain +0.000147.
query_flip +0.000000.
report_flip +0.006098.
upkeep_flip +0.089521.
