# P5x row-local environmental replay

2026-12-02. **INDEPENDENT_OUTCOME_REPLAY** on fresh world tags 80920–80923
under design `9fbc951f`. Every random-route life matched its fixed-route
reference in all eight substrates (4,096/4,096 payoff vectors and repair
choices). The test preserved the same pre-maintenance state, erasure mask
and opportunity grouping across policies. Maximum matched-route restoration
discrepancy was below 3e-7.

The median empirical hindsight gain over the best fixed route within each
severity was .03411 net payoff per lifetime. All eight substrates had a
ceiling of at least .01. The range was .01162–.08525. The ceiling reads
realized later payoffs. It motivates contrast learning without establishing
what can be learned from the surviving carrier. The replay (.85 prior)
and empirical room (.65) expectations both passed.

The replay requires the modified simulator. It isolates environmental
random streams, uses row-local zero replacement in the base recurrent
state, and changes action sampling to use one explicit uniform per life
and step. P5v's original donor-based simulator remains suitable for
batch-policy comparisons, with the individual pairing limit recorded in
its results. This diagnostic qualifies a world for paired development
and grants no organizational credit. Archived audits and the report
recomputed exactly.
