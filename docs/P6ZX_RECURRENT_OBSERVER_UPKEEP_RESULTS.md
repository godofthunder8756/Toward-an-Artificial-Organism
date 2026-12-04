# P6zx the retained estimate controls another write and uses the result

The observer used its retained estimate to drive a second signed update
to the calibration register. It stored its prediction on the paid
ledger, carried the actual amended register through a third wear window,
and combined the prediction with the real terminal read before the live
recommendation. The registered action and readback tests passed in all
eight substrates under both laws. The maintenance margin against both
funded controls and no action passed in 7/8 matched and 6/8 shifted.

| Paired measure | Matched | Shifted |
| --- | ---: | ---: |
| Actual write changed by at least .01 compared with raw-ADC control | 47.64% | 45.84% |
| Maintained target MSE reduction versus raw-ADC control | .003119 | .003318 |
| Maintained target MSE reduction versus ledger-only control | .003196 | .004066 |
| Maintained target MSE reduction versus no action | .004605 | .008953 |
| Revised state MSE reduction versus carried prediction alone | .014866 | .014364 |
| Revised state MSE reduction versus confirmation alone | .059462 | .087105 |
| Live recommendation changed versus carried prediction alone | 1.09% | 1.29% |

The change in the recommendation was measured at fixed actual actuation,
physical state, and sensor draws. The final readback also changed the
existing report acceptance decision in 1.29% of shifted eligible lives
at the paired median. The original task output and aggregate legacy
payoff showed little benefit from the extra loop.

The experiment establishes a local estimate-to-upkeep-to-estimate
recurrence in the current live carrier. The physical control uses a
supplied gain, an added noisy target reference, and two later reads per
eligible life. The extra write is charged separately. Tests of acquired
control and internally chosen opportunities remain distinct. The
protocol was frozen at `36a592f8`.

An exploratory replay asked whether the carrier could decide to obtain
that reference using only its prior ledger and ADC readings. In a nested
held-offset check, a second rule chose whether to write after receiving
the reference. Across five illustrative reference prices from .0005 to
.006, the median selective policy lost to the better constant
acquisition choice under both laws. At price .004 the shifted median
gap was .000276, with the reference requested on 53.5% of eligible
lives. The analysis uses archived physical branches. Live selective
acquisition remains untested.
[Reproducible replay](../lab/audit_recurrent_reference_acquisition.py)

[Frozen protocol](P6ZX_RECURRENT_OBSERVER_UPKEEP_PROTOCOL.md) ·
[Full report](../lab/p6zx_recurrent_observer_upkeep/discovery/REPORT.md)
