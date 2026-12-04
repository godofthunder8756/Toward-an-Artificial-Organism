# P6zo midpoint-coupled upkeep

Audited 8 substrates.

## MATCHED

order_gate 8/8.
value_gate 0/8.
causal_gate 3/8.

| Lane | Joint | Query utility | Fault Brier | Calibration MSE | Midpoint write |
| --- | ---: | ---: | ---: | ---: | ---: |
| ACTIVE | 0.93623 | 0.98300 | 0.19159 | 0.10048 | 0.26074 |
| BLIND | 0.93616 | 0.98303 | 0.19169 | 0.10089 | 0.27637 |
| INNOVATION | 0.93615 | 0.98295 | 0.19259 | 0.09800 | 0.43359 |
| APPLY | 0.93698 | 0.98320 | 0.18978 | 0.09501 | 0.50000 |
| SKIP | 0.93616 | 0.98417 | 0.19962 | 0.11996 | 0.00000 |
| REFLECTED | 0.93691 | 0.98313 | 0.19008 | 0.10213 | 0.29980 |
| ORDER_APPLY | 0.93888 | 0.98403 | 0.18704 | 0.09220 | 0.50000 |
| ORDER_SKIP | 0.93616 | 0.98417 | 0.19962 | 0.11996 | 0.00000 |

orders_moved +0.89722.
order_median_gap +0.06914.
order_choice_change +0.00558.
gain -0.00026.
oracle_room +0.00346.
cue_changes +0.39844.
cue_value +0.00009.

## SHIFTED

order_gate 8/8.
value_gate 0/8.
causal_gate 3/8.

| Lane | Joint | Query utility | Fault Brier | Calibration MSE | Midpoint write |
| --- | ---: | ---: | ---: | ---: | ---: |
| ACTIVE | 0.93331 | 0.98629 | 0.22160 | 0.15168 | 0.28027 |
| BLIND | 0.93330 | 0.98630 | 0.22081 | 0.15164 | 0.28906 |
| INNOVATION | 0.93280 | 0.98609 | 0.21998 | 0.14462 | 0.45215 |
| APPLY | 0.93323 | 0.98566 | 0.21829 | 0.13636 | 0.50000 |
| SKIP | 0.92994 | 0.98594 | 0.23154 | 0.18466 | 0.00000 |
| REFLECTED | 0.93348 | 0.98575 | 0.21937 | 0.15075 | 0.32910 |
| ORDER_APPLY | 0.93270 | 0.98566 | 0.22214 | 0.14029 | 0.50000 |
| ORDER_SKIP | 0.92994 | 0.98594 | 0.23154 | 0.18466 | 0.00000 |

orders_moved +0.90572.
order_median_gap +0.08416.
order_choice_change +0.00741.
gain -0.00028.
oracle_room +0.00386.
cue_changes +0.40430.
cue_value -0.00007.
