---
title: "What the three readings cannot tell ACI"
description: "A finite-archive bound separating missing information from errors in learning or control."
---

## A counterexample before another architecture

In seed 26125, starting geometry `halves`, the partial change and disk change
gave the same three readings at the same addresses. They produced the same
seven prediction maps, eligible locations, tie count, conflict flag and
charges. Yet **26 of 57 unmeasured addresses required opposite choices**.
The observation does not specify a unique correct action map. Neither
longer consideration of these same inputs nor a larger estimator can make
both answers right.

The [calculation](./lab/aci_observation_bound.py) groups the
[local revision records](./lab/aci_local_revision_results.json.gz) by these
observable quantities, seed and starting geometry, excluding hidden frame
names, correct answers and downstream outcomes. It counts the minority sign
at each location in each group. This gives even a decoder with hindsight
the best hard prediction it can make for every input. It weights each
observed case once and each scored address once. It excludes the 16
previously skipped cases.

| Archive                       | Cases | Cases in conflicting groups | Minimum forced errors |
|-------------------------------|-------|-----------------------------|-----------------------|
| All 16 known seeds            | 176   | 87                          | 919 / 10,346          |
| Eight stakes evaluation seeds | 89    | 48                          | 484 / 5,236           |

This is not a population estimate or a lower bound on motor error. An
agent may abstain, split a write, use additional evidence or change the
task. The result concerns forced signed predictions given these records.

## Value of one additional observation

Partition each group by one additional ideal route reading. Recompute the
same minimum errors, including the newly read location. Average uniformly
over equally ranked sites. The entries below are expected remaining errors
under hindsight decoding, **not performance achieved by a controller**.

| Location selector                              | All seeds | Evaluation seeds |
|------------------------------------------------|-----------|------------------|
| Uniform random                                 | 565.3     | 295.4            |
| Smallest absolute graded prediction             | 542.9     | 304.7            |
| Farthest from the closest previous reading      | 463.3     | 255.0            |
| Largest graded versus interpolation difference | 494.2     | 243.3            |
| Privileged best partition using hidden answers  | 91.0      | 38.0             |

The observable rankings change across subsets. A location informative under
one distribution of changes need not work under another. This analysis
does not simulate a paid fourth reading or use new seeds. We verified
the counting rule against exhaustive hard decisions on 340 small archives.
Run `python -m lab.aci_observation_bound` to regenerate the
[record](./lab/aci_observation_bound_results.json).

## Architecture decision

Treat the ability to acquire distinguishing evidence as separate from
estimating reliability and deciding how costly a mistake would be. The
[stakes study](./ACI_STAKES_DISCOVERY_v1.md) showed that simple rules can
approximate the latter. For a stronger functional self-model claim, require
a bounded organism to select and pay for a diagnostic action, predict what
internal versus external change would do, and use the result for a different
decision. Preserve an indistinguishable control where abstention is appropriate.
Use a fresh prospective study rather than tuning this archive further.
Nothing here establishes subjective experience.
