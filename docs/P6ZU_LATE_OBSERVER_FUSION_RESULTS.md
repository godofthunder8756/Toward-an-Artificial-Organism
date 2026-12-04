# P6zu the late reader uses its actual write history to recover its state

The observer combined its midpoint write confirmation, executed signed
correction and existing terminal observation. The physical estimation
and causal gates passed in all eight substrates under both laws. Median
shifted register MSE fell from .061881 to .002216. The registered
calibration and utility gate against raw ADC passed in 8/8 matched
and 7/8 shifted substrates, with the original sensing budget.

| Paired median improvement | Matched | Shifted |
| --- | ---: | ---: |
| Estimate the register better than raw ADC | .044403 | .059628 |
| Estimate the register better than command-based fusion | .001718 | .002671 |
| Estimate the register better than forecasting without the ADC | .000254 | .000726 |
| Estimate the target better than raw ADC | .043868 | .055291 |
| Joint utility gain over raw ADC | .002151 | .001974 |

Replacing the write confirmation only inside the terminal estimator
changed the delivered reading by .01 or more on a median 84.03% of
eligible shifted trials. Physical register MSE increased by .003523
at the paired median. The actual correction, retained state, and raw
ADC samples remained paired across arms. Task choices rarely changed
under this intervention. The shifted median fault Brier
fell from .220187 to .211350 relative to raw ADC, while median query
utility moved from .988120 to .987456. The direct reference baseline
matched the overall utility in both laws.

The experiment supports local functional self-estimation and shows a
benefit from combining knowledge of the executed write with the current
read. A simple reference or command-based reader can still match the
task-level outcome. The design was frozen at `73da7c91`.

[Frozen protocol](P6ZU_LATE_OBSERVER_FUSION_PROTOCOL.md) ·
[Full report](../lab/p6zu_late_observer_fusion/discovery/REPORT.md)
