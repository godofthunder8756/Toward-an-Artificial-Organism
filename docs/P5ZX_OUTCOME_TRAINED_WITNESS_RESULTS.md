# P5zx correction allocation learned from actual payoff

**JOINT PAYOFF GATE MISSED IN 8/8.** Training the allocator from
paired live outcomes ties the discrepancy rule at the median.
Even the hindsight allocation reaches the .01 margin over all
three matched-spend controls in only one of eight substrates.
The design was frozen at `591eda8f`.

| Control | Median paired live payoff gain of outcome-trained allocation |
| --- | ---: |
| Witness discrepancy | +.00000 |
| Outcome-trained state-only allocation | +.00130 |
| Yoked discrepancy allocation | −.00130 |
| Equal-spend hindsight allocation | −.00846 |
| No correction | +.00000 |

Payoff sums slots 10–17 for each life. In the always-correct versus
never-correct comparison, correction improves payoff in a median
.65% of lives and worsens it in .72%. Hindsight sees both outcomes
before spending and uses the same per-batch quota as the deployed
allocators. Its limited advantage bounds the payoff available from
changing assignments for this rank-two repair at the registered
budget and fault mix.

The actual learned and discrepancy deployments replay exactly from
the all-corrected and uncorrected outcomes. The state-only, yoked and
hindsight scores use that paired table. Development pairing also
reproduces the three archived P5zu paid arms exactly. The held-out
sample has 6,144 matched worlds across eight substrates. The stored
outcome tables, model fits, allocations and report replay exactly.
