# P7au tracks retained evidence while comparing two readings

The paid reference wrote a positive marker along with the repeat-disagreement measurement on the same analog contact. The evaluator used elapsed time and the observed marker to distinguish missing evidence from evidence of quiet noise. It estimated the errors of the current signed correction and of an earlier reading separately. DIRECT received the same physical measurement with a different representation. All repair policies shared the same paid operation.

| Registered criterion | Scheduled matched | Scheduled shifted | Acquired matched | Acquired shifted |
| --- | ---: | ---: | ---: | ---: |
| Signed-error forecast beats both controls without a witness | 3/8 | 0/8 | 2/8 | 1/8 |
| Supported representation beats direct witness features | 2/8 | 0/8 | 2/8 | 2/8 |
| Swapping the retained magnitude changes risk order, repair and final errors at the required rates | 1/8 | 2/8 | 0/8 | 0/8 |
| Using supported risks improves actual verification and final data | 0/8 | 0/8 | 0/8 | 0/8 |

In 5,202 supported cases, erasing the contact changed at least one predicted error probability by more than .025 in 5,102. Swapping the measurement magnitude while keeping support and primary evidence fixed changed the risk ranking in 611 cases, changed 109 repair commands and changed 13 final error patterns. All 13 final changes were after scheduled bookings. Restoring the true measurement recovered the original output. Increased sensitivity to record loss was easier to demonstrate than useful behavior.

Median Brier gains over DIRECT were −.00156 and −.00079 after scheduled bookings under the matched and shifted laws, and −.00070 and −.00133 after acquired bookings. In a retrospective pooling of the already-supported cases, DIRECT was modestly better than the signed-only model for predicting error of the current correction across all four conditions. Both witness heads had higher pooled Brier loss for predicting error of the earlier reading. The probabilities were combined by a supplied ratio. Always using the affine reading had lower verification loss than the supported blend on all eight matched scheduled substrates and on 27 of 32 substrate-condition comparisons overall. The design tested how to use the signal and held the physical tag common to the two witness models.

In an exploratory recombination, using the direct witness head for the current reading and the signed-only head for the earlier reading improved discrimination of which reading failed by .0020–.0129 AUROC relative to using the signed-only head for both. It improved over the best single forecast model in three of four conditions. This comparison selected the head combination after inspecting this dataset and did not enact the new combination. The architecture applies the simulated variable ADC noise to the current reading, which makes reading-specific evaluation a testable alternative. [Read-specific audit](../lab/audit_p7au_read_specific_error.py)

[Frozen protocol](P7AU_SUPPORTED_ERROR_FORECAST_PROTOCOL.md) · [Full report](../lab/p7au_supported_error_forecast/discovery/REPORT.md)
