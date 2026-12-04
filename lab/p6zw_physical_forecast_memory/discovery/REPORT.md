# P6zw physical forecast memory

Audited 8 substrates.

## MATCHED

state_gate 7/8.
causal_gate 7/8.
task_gate 0/8.

| Lane | Physical MSE | Target MSE | Query utility | Fault Brier | Joint | Payload RMS | Ledger RMS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FULL | 0.008972 | 0.027267 | 0.990650 | 0.186585 | 0.945963 | 0.095443 | 0.789480 |
| RAW | 0.047588 | 0.063698 | 0.990758 | 0.189464 | 0.945298 | 0.095443 | 0.789480 |
| PLANNED | 0.009775 | 0.028256 | 0.990650 | 0.186269 | 0.946000 | 0.096664 | 0.789352 |
| REFERENCE | 0.009160 | 0.027660 | 0.990650 | 0.186453 | 0.945970 | 0.095196 | 0.789551 |
| FORECAST | 0.023690 | 0.040887 | 0.990534 | 0.187637 | 0.945505 | 0.095443 | 0.789480 |
| REPLACED | 0.009694 | 0.028142 | 0.990650 | 0.186346 | 0.945988 | 0.096664 | 0.789352 |

Causal displacement 0.430179.

Paired physical MSE reduction against RAW +0.039108.
Paired physical MSE reduction against PLANNED +0.000837.
Paired physical MSE reduction against REFERENCE +0.000087.
Paired physical MSE reduction against FORECAST +0.014456.
Paired physical MSE reduction against REPLACED +0.000733.

Paired joint change against RAW +0.000665.
Paired joint change against PLANNED -0.000142.
Paired joint change against REFERENCE -0.000007.

## SHIFTED

state_gate 7/8.
causal_gate 7/8.
task_gate 0/8.

| Lane | Physical MSE | Target MSE | Query utility | Fault Brier | Joint | Payload RMS | Ledger RMS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FULL | 0.012069 | 0.043821 | 0.987583 | 0.209013 | 0.935431 | 0.100004 | 0.771406 |
| RAW | 0.060868 | 0.099194 | 0.987466 | 0.215853 | 0.933602 | 0.100004 | 0.771406 |
| PLANNED | 0.013670 | 0.045743 | 0.987700 | 0.208351 | 0.935714 | 0.101616 | 0.771166 |
| REFERENCE | 0.011836 | 0.044670 | 0.987583 | 0.208979 | 0.935440 | 0.099933 | 0.771466 |
| FORECAST | 0.027539 | 0.057079 | 0.987231 | 0.212391 | 0.934821 | 0.100004 | 0.771406 |
| REPLACED | 0.013475 | 0.045521 | 0.987700 | 0.208324 | 0.935721 | 0.101616 | 0.771166 |

Causal displacement 0.497899.

Paired physical MSE reduction against RAW +0.050139.
Paired physical MSE reduction against PLANNED +0.001171.
Paired physical MSE reduction against REFERENCE +0.000017.
Paired physical MSE reduction against FORECAST +0.014450.
Paired physical MSE reduction against REPLACED +0.000966.

Paired joint change against RAW +0.001869.
Paired joint change against PLANNED +0.000092.
Paired joint change against REFERENCE +0.000037.
