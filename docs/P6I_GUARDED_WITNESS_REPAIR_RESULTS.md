# P6i witness correction with a learned legacy guard

**JOINT GUARD GATE MISSED IN 8/8.** A guarded correction
reinstates the same witness values as ordinary correction
at equal spend. Reducing motion along learned legacy-sensitive
directions does not preserve the old decisions more effectively
in this assay. The design was frozen at `c690e531`.

| Update | Query error | Legacy repair mismatch | Legacy report mismatch |
| --- | ---: | ---: | ---: |
| No correction | 2.41% | 3.65% | .13% |
| Standard witness correction | 2.02% | 2.60% | .07% |
| Random-direction guard | 2.15% | 2.21% | .07% |
| Learned legacy guard | 2.34% | 3.71% | .13% |

The stronger paid rival has .391 percentage points lower
weighted legacy mismatch than the learned guard at the paired
median. The learned guard adds .065 percentage points of query
error against its stronger rival. Restricting a repair to avoid
a local sensitivity direction may also restrict movement back
toward the healthy computation.

The standard correction reproduces archived binary query and
original repair choices, and all paid arms reinstate the same
two witness values within tolerance. The comparison uses the
original local spend mask and exact same observation contexts.
Fitted axes, projection constraints, and held-fixed outputs
replay. The experiment does not measure live payoff for the
new guard.
