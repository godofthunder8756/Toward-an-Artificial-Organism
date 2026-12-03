# P6h exact room for joint correction benefit

**JOINT HINDSIGHT ROOM IN 3/8. LEARNED GAIN IN 0/8.** A
single same-budget allocation can meet both margins in three
substrates. Optimizing the two outcomes independently obscures
this constraint. The design was frozen at `bfba14d3`.

| Learned ranking | Paired median query error reduction over distance | Paired median original payoff gain over distance |
| --- | ---: | ---: |
| Balanced | .00 percentage points | −.00130 |
| Payoff | .00 percentage points | +.00065 |
| Query | .00 percentage points | +.00130 |
| State-only balanced | .00 percentage points | +.00391 |

The query margin is feasible in six substrates. Conditional
on meeting it, the paired median best payoff gain over the
strongest control is .00977 among those six. The frontier
is exact for these two outcomes and the archived per-batch
quotas. It evaluates all feasible counts of helpful, neutral
and harmful query effects, and uses the actual paired payoff
to choose within each count. It uses future data.

The two jointly fitted ridge outputs use shared development
data from all eight substrates. Their anticipated correction
is computed with the current witness and carrier without making
a simulated write. The learned assignments use the externally
fixed quota and are scored from exact live pairing. Only the
inherited LOCAL rule is deployed individually in this test.
All 6,144 evaluation worlds pair exactly. The pooled fits,
allocations, and complete frontiers replay.
