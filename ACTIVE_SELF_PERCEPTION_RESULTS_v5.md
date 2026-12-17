---
title: "Active self-perception v5: what the first bit measures matters"
description: "One selected measurement improved delayed simulated precursor repair. A fixed pulse almost matched it and was less sensitive to wider noise."
---

## Verdict

**PASS, 6/6 registered gates.** One paid early pulse and one bit carried
for 16 steps lowered mean joint repair error by 3.44% versus the task alone.
All 32 seed averages improved. The entire change was in precursor recovery,
not movement. A fixed full-strength pulse came within 0.334% of the
selected rule's joint performance, measured relative to the fixed rule.

The [v4 shortfall](./ACTIVE_SELF_PERCEPTION_RESULTS_v4.md) remains intact.
Its bound held the measurement fixed. Here the engineering search changed
the instrument itself. This was not a paired comparison between v4 and v5:
they used different seeds, conditions and budgets.

## What the engineering search found

The [fitted instrument](./ACTIVE_SELF_PERCEPTION_FREEZE_v5.json) chose
`wide_null`: set the bypass gain to `q / 0.75`, where `q` is the square
root of the passive product `p`. Deposit 1 only if the return exceeds
`p + 0.055`. Otherwise deposit 0. The delayed rule is:

* For movement, repair the internal sensor regardless of the bit.
* For precursor recovery, repair the external input on 1 and the sensor on 0.

For sensor gain `q*k` and bypass fraction `r`, the expected difference
from the passive reading is `p*r*(k/0.75 - 1)`. At the familiar wide
ratio `k = 0.75`, it is zero for every route. With bounded noise the
threshold therefore rejects that pattern. A larger ratio can produce a
positive signal, but a zero bit need not mean the wide pattern: the path
may be blocked or the signal weak.

This is a one-sided test of whether to depart from a default action, not
a complete diagnosis of either gain. Both gain assignments have a weaker
internal stage. All six candidate instruments, their thresholds and the
late repair options were supplied. Supervised selection used full native
counterfactual outcomes outside the organism. The simulator did not invent
the instrument or learn an objective during a confirmation run.

## Prospective record

The [protocol](./ACTIVE_SELF_PERCEPTION_PROTOCOL_v5.md) and 27 registered
inputs were committed locally at `99884d8b1eda450cc56b15bff504829301a04aa5`
on December 17, 2026 at 21:14:16 UTC. The
[engineering data](./active_self_perception_results_v5/engineering/raw.json.gz)
and [fitted scores](./active_self_perception_results_v5/engineering/summary.json)
cover only 29400 through 29415, aliased and matched conditions.

Confirmation ran from 21:14:40 to 21:15:54 UTC on 29500 through 29531.
The 640 chamber cases and 12,800 choices are repeated comparisons on
32 paired seeds. There were 384 distinct sets of final state hashes.
The selected arm and the named wide-null arm are the same rule.
The common 0.019 local precursor debit covers measurement and storage,
not physical energy, engineering search or the cost of the repair itself.

| Gate                        | Observation                                               |
|-----------------------------|-----------------------------------------------------------|
| Replay                      | 2/2 endpoint records matched, including 600 tensor digests |
| Native value                | 3.44% lower error than task only, 32/32 seed wins         |
| Measurement                 | 3.44% lower than the recalibrated root instrument          |
| Independent routing         | 3.34% lower on matched, 2.91% lower on continuous         |
| Memory                      | 0.59724 vs 0.61851 constant and 0.67787 inverted          |
| Reversal                    | 1.23% lower than task only under exchanged routing         |

## Native errors and simpler controls

Lower is better. Errors are Euclidean field errors relative to the
no-repair branch with the same diagnostic debit. The primary score
averages aliased, matched and continuous conditions and both late goals.
Movement error was 0.52284 for every arm.

| Arm                             | Precursor error | Joint error |
|---------------------------------|-----------------|-------------|
| Selected wide null              | 0.67164         | 0.59724     |
| Fixed full-strength pulse       | 0.67565         | 0.59924     |
| Boundary                        | 0.69859         | 0.61071     |
| Near null                       | 0.70188         | 0.61236     |
| Task only, root, blank or bit 0 | 0.71419         | 0.61851     |
| Inverted bit                    | 0.83291         | 0.67787     |

The selected arm beat the full-strength comparison in 10 seeds and tied
in 22. The simpler controller used a constant gain of 1 and a fitted
threshold of 0.075. These data do not establish a requirement for
externally fitted gain selection or a sophisticated self-model.

| Condition               | Selected | Task only | Full pulse | Changed / 128 |
|-------------------------|----------|-----------|------------|---------------|
| Aliased                 | 0.58972  | 0.61482   | 0.59200    | 43            |
| Matched path            | 0.59430  | 0.61482   | 0.59548    | 35            |
| Continuous ratios       | 0.60770  | 0.62590   | 0.61025    | 29            |
| Reversed, separate      | 0.60727  | 0.61482   | 0.61076    | 13            |
| Blocked, separate       | 0.61482  | 0.61482   | 0.61482    | 0             |

Changes count precursor actions relative to the task-only policy. The
107 primary switches all helped on the sampled noise. This was 107 of
192 near cases where switching would have helped, not perfect coverage.
All 192 wide cases retained the preferred sensor correction. Equalizing
the path ruled out simply reading the bypass as a label in that condition.
Blocked paths gave no advantage. The transmitted bit was useful for one
goal only, not proof of general-purpose access or subjective experience.

## Post hoc noise audit

The [risk calculation](./lab/aci_measurement_risk.py) holds the physical
branches, gain assignments and paths fixed and integrates over a fresh
uniform error. For ideal residual `m`, threshold `t` and radius `b`,
the probability of switching is `(b + m - t) / (2*b)` clipped to `[0,1]`.
For this continuous calculation we ignore the last 12-decimal rounding
of the logged instrument. For the probability of no harmful switches we
retain the shared noise within each seed and index: the harmful events
are nested upper tails of one draw. These are conditional expectations,
not additional simulation runs or significance tests.

| Noise radius | Rule         | Expected helpful | Expected harmful | Joint gain vs task only |
|--------------|--------------|------------------|------------------|-------------------------|
| 0.055        | Selected     | 106.24           | 3.11             | 3.31%                   |
| 0.055        | Full pulse   | 97.91            | 1.47             | 3.11%                   |
| 0.055        | Conservative | 74.37            | 0.00             | 2.41%                   |
| 0.066        | Selected     | 104.61           | 18.45            | 2.26%                   |
| 0.066        | Full pulse   | 98.00            | 6.44             | 2.83%                   |
| 0.066        | Conservative | 77.97            | 5.26             | 2.22%                   |

The conditional probability of zero harmful switches on another draw was
about 3.8% for the selected rule at the registered radius. Wide ratios on
the continuous panel can exceed 0.75. The exploratory conservative rule
uses divisor 0.79 instead, the upper endpoint of the wide ratio range,
with the original threshold. It sacrifices useful switches to prevent
false switches in this bounded range. Widening noise by 20% reverses
the selected versus full-pulse ranking. No safety guarantee extends to
unknown gain ranges or changing baseline accuracy.

## Verification

The [confirmation archive](./active_self_perception_results_v5/confirmatory/raw.json.gz)
has SHA-256 `f7133d048596213ee4a2fd585864d908edfe7a97cf329cb3b81011b39ecf5211`.
The [independent evaluator](./active_self_perception_v5/evaluate.py)
reproduced the [summary](./active_self_perception_results_v5/confirmatory/summary.json).
Seed 29517 also replayed exactly outside the two registered endpoint
checks. These checks are not independent PDE replication. All
[governance limits](./PRECAUTIONARY_ETHICS_CHARTER_v3.md) remain in force.

```powershell
python -m active_self_perception_v5.runner --verify engineering
python -m active_self_perception_v5.runner --verify confirmatory
python -m lab.aci_measurement_risk
python -m pytest -q active_self_perception_v5\test_study.py lab\test_aci_measurement_risk.py
```
