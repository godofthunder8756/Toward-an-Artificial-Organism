# Learning from averaged outcomes does not beat a fixed action

The P7bo regressors trained on matched-law offers from seven substrates
and selected work on fresh scheduled offers from the eighth. All models
chose between renewal and protection before their choices were scored
over the 24 held future draws.

| Mean selected gain | Matched, 567 offers | Shifted, 418 offers |
| --- | ---: | ---: |
| Averaged targets and the internal assessment contrast | −.000084 | −.001164 |
| Native targets and the internal assessment contrast | −.000306 | −.001055 |
| Averaged targets and raw cues | +.000127 | −.000821 |
| Native targets and raw cues | −.000259 | −.001236 |
| Fixed renewal | +.001401 | +.000192 |

The primary comparison missed on all eight substrates under both laws.
Across all offers, fixed renewal also had the lowest regret and the
highest agreement with the held action ranking. Averaging targets
improved the pooled raw-cue result in both cohorts, while the extra
self-evaluation features failed to improve the corresponding averaged
raw-cue model.

## Reused split-draw test on the new offers

An exploratory application of P7bn's scoring rule to these fresh
offers found 76.7% split-half agreement under matched noise and 74.9%
under shifted noise. A choice using the first 12 measured outcomes
improved the independent second-half mean by .002527 and .002276,
respectively, above that diagnostic's fixed-action control. Five
substrates cleared its margin and sample gate under each law. Three
cleared it under both. These results identify room for a better choice
and leave open how to get the required information into the carrier's
ordinary decision.

Run the replay from `lab/` using
`..\.venv\Scripts\python.exe -m run_p7bo_expected_record_value --verify`.
The source snapshot is `00a33208`. Independent replay reproduced all
eight archives, their scores and the report against 484 source hashes.

[Frozen protocol](P7BO_EXPECTED_RECORD_VALUE_PROTOCOL.md) · [Archived report](../lab/p7bo_expected_record_value/development/REPORT.md)
