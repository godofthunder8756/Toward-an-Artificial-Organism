# P7bm's counterfactual assessment misses the live-trial gate

Eight substrates trained on 3,954 paired offers and were screened on
4,418 fresh scheduled offers. Both actions cost one unit. Selected
gain is the change in next-offer Brier score attributable to the
selected action's renewed or protected record.

| Post-switch screen | Matched law | Shifted law |
| --- | ---: | ---: |
| Paired offers | 443 | 385 |
| CONTRAST mean selected gain | −.002950 | −.001391 |
| READ mean selected gain | −.003284 | −.001883 |
| RAW mean selected gain | −.002717 | −.002010 |
| MEAN selected gain | −.001847 | −.001565 |
| Substrates where CONTRAST beats every rival by at least .001 | 0 / 8 | 1 / 8 |

The sole qualifying substrate was shifted-law seed 6304, with 52
paired post-switch offers and a gain margin of .003001 over the strongest
control. The contrast had lower post-switch regret than all three
controls in the pooled shifted cohort, but fixed mean credit had lower
regret in the matched cohort and on all offers pooled within either law.
Direction accuracy for CONTRAST was 50.5% under matched noise and 51.1%
under shifted noise on post-switch offers with nonzero differences.
The preregistered live-trial gate did not pass.

The physical interventions still distinguish better and worse ways to
spend one earned unit. The present raw inputs, direct forecasts and
zero-witness contrast provide weak evidence about which action will
help. The next discriminator is whether an action's advantage is stable
across independent future noise draws from the same carrier state. This
would measure how much of the observed advantage a local decision could
predict before allocating the unit.

From `lab/`, run
`..\.venv\Scripts\python.exe -m run_p7bm_self_evaluation_preflight`.
The frozen design is `4259a434`.
An independent replay reproduced every score and all 191 recorded source
hashes.

[Frozen preflight](P7BM_SELF_EVALUATION_PREFLIGHT.md) · [Archived screen](../lab/p7bm_self_evaluation_preflight/development/raw.json)
