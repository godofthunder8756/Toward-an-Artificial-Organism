# Privileged state does not close the maintenance prediction gap

P7bp reconstructed the original paired action gains on all 407 matched
training offers and 985 held offers across the eight substrates.
The local and fixed controls reproduced the original P7bo scores in
every substrate and law.

| Input for the learned policy | Matched mean gain | Shifted mean gain |
| --- | ---: | ---: |
| Ordinary local cues and internal assessment contrast | −.000084 | −.001164 |
| Add true calibration and noise state before payment | −.000046 | −.001006 |
| Also add realized witness charges from both paid actions | −.000293 | −.001163 |
| Fixed renewal | +.001401 | +.000192 |

Both added-information arms had zero substrates at the registered margin
under either law. Giving the ridge predictor true calibration and the
realized record charges did not explain the higher gain of P7bo's
split-draw diagnostic. The audit tests this combination of inputs and
predictor. The conditional decision remains open.

Before adding sensing hardware, test a predictor that represents the two
quantities in the Brier contrast separately. One quantity is how the
paid record changes the forecast. The other is how often that change
moves the forecast toward the independently measured outcome across
future draws. The present models fit their combined gain directly.
Separating the two would test whether the issue is learning the
relationship between those quantities with the available evidence.

Run the audit from `lab/` using
`..\.venv\Scripts\python.exe -m run_p7bp_state_observability_audit`.
The source snapshot is `7d6da11b`. An independent replay reproduced
every score and all 488 source hashes.

[Frozen protocol](P7BP_STATE_OBSERVABILITY_PROTOCOL.md) · [Archived scores](../lab/p7bp_state_observability_audit/development/raw.json)
