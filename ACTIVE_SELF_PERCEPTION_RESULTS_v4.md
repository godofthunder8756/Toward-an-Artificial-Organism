---
title: "Active self-perception v4: the information helped, but not enough to pay its full cost"
description: "Fresh paid second-reading tests, a no-memory reduction, a failed native benefit gate and an exact retrospective bound."
---

## Verdict

**NEGATIVE_OR_INCOMPLETE, 5/6 gates.** The second reading lowered pooled
error by 1.49% versus a control that spent the same precursor without
seeing the answer. Against never buying, the gain was only **0.536%**,
short of the registered 1%. The first reading's stored bit did not change
any decision. No new evidence for necessary self-model complexity follows.

The [protocol](./ACTIVE_SELF_PERCEPTION_PROTOCOL_v4.md) follows the
[same-diagnosis counterexample](./ACI_GAIN_ALIAS_DISCOVERY_v1.md).
The weaker stage was always the sensor. The challenge was to decide when
to spend precursor to distinguish two assignments with the same first
reading but different useful repairs.

## Chronology

Local Git commit `eb95dced05d19ee087d35d43c8efbbaffbefc275` at
2026-12-17 19:57:30 UTC sealed the [27-input freeze](./ACTIVE_SELF_PERCEPTION_FREEZE_v4.json),
including the [engineering data](./active_self_perception_results_v4/engineering/raw.json.gz)
and policy tables. The [engineering summary](./active_self_perception_results_v4/engineering/summary.json)
used only stable cases on seeds 29200 through 29207.

Confirmation ran from 19:57:54 to 19:59:02 UTC on 29300 through 29331.
There were 384 chamber cases and 13,824 policy decisions, not independent
replications. Each seed supplied two physical gain assignments, three
payments and three repair options. This produced 576 native outcome
branches shared across conditions. The paired unit is the seed.

## Native scores

Lower is better. Errors are ratios to no repair and no second purchase
for the same goal and assignment. The reference paid for the first reading
only. The pooled comparison equally weights stable and intermediate cases,
two goals and two prices. Each arm had 1,024 pooled decisions.

| Policy                              | Mean error | Purchases |
|-------------------------------------|------------|-----------|
| Selective                           | 0.612790   | 256       |
| Never                               | 0.616092   | 0         |
| Always                              | 0.641231   | 1,024     |
| Goal and price only for purchase    | 0.612790   | 256       |
| Always buy, no first memory         | 0.641231   | 1,024     |
| No first memory                     | 0.612790   | 256       |
| Inverted first bit                  | 0.612790   | 256       |
| Paid sham                           | 0.622058   | 256       |
| Simple fixed rule                   | 0.612790   | 256       |

The learned policy chose the sensor unless the goal was precursor
recovery, the second reading was cheap and that reading fell below 0.15.
It bought only for low-price precursor decisions. That bin sometimes
identified a near assignment where world repair helped. The simple rule,
inverted-bit, no-memory and goal-only purchase arms matched the selective
purchase and action on all 1,536 decisions each, including stress.
The other arms still paid the common first charge, so this does not
estimate the effect of removing the first process from the organism.

## Registered gates

| Gate                | Record                                                       | Status |
|---------------------|--------------------------------------------------------------|--------|
| Replay              | Both complete endpoint rows matched, 360 final tensor hashes | Pass   |
| Matched payments    | Same purchase choices as sham in every condition             | Pass   |
| Added native value  | 31/32 seed wins but 0.536% rather than at least 1%           | Fail   |
| Information         | 1.490% improvement over the paid sham                        | Pass   |
| Selective spending  | 25% of always-buy purchases, 4.435% lower error              | Pass   |
| Intermediate shifts | 0.612650 versus 0.616092 for never                           | Pass   |

The sole losing seed on the pooled comparison was 29329. Across the
256 low-price precursor cases, mean errors were 0.691451 with the
reading, 0.704658 without it and 0.728524 after paying without seeing
it. Only 65 purchases changed the chosen repair. Those 65 improved on
never buying. The other 191 kept the same action while paying for the
extra measurement. This is how information can help while most individual
purchases are not useful.

When the two assignments exchanged their bypass fractions between readings,
the same choices increased error by 4.38% versus never buying (0.643073
versus 0.616092). This registered stress condition was outside the pooled
gates. Under exchange the observation that was informative about a near
assignment can come from its wide twin. The controller did not recognize
the change.

## Post hoc decision bound

Could different training have met the 1% gate without changing the available
information? The [hindsight calculation](./lab/aci_second_read_bound.py)
uses the complete primary confirmation panel, including all counterfactual
repairs. It does not refit or replace the registered policies.

Group by price, goal and initial bit. For each group, first minimize
total loss over the three possible common actions without a purchase.
Then compute the best paid loss by minimizing separately in each of the
three blank-reading bins. Take the smaller total. Each decision cell is
independent, so this is the exact minimum for that lookup class, not an
estimate of how well a new learner will generalize. Randomizing actions
cannot improve the minimum expected loss in a fixed cell.

| Information available to hindsight rule | Minimum loss | Improvement over never |
|-----------------------------------------|--------------|------------------------|
| No first memory                         | 0.612709     | 0.549%                 |
| Registered first bit                    | 0.612709     | 0.549%                 |
| Best threshold on first relative signal | 0.611266     | 0.783%                 |
| Privileged true contrast category       | 0.605448     | 1.728%                 |

Even ignoring the purchase-count limit, the first three floors exceed
the required maximum error of 0.609931. The threshold search tried all
128 observed cut points for `(passive - first) / passive`, including a
constant partition. It did not search different blank bins, more memory,
new instruments or other policies. The true contrast is hidden information,
not a viable policy. The contrast result shows a gap between having access
to the cause and the particular evidence retained about it.

The unrestricted optima bought 768 times, including motor cases where
paying slightly changed movement without changing the action. Restricting
purchases to the same 256 low-price precursor opportunities gave floors
of 0.612790 for both no memory and the registered bit, 0.611347 for the
best threshold and 0.605529 with privileged contrast. Holding the purchased
sites fixed, the registered policy already attained the best aggregate
score for its available decision cells on these data.

## Audit and limits

The [independent evaluator](./active_self_perception_v4/evaluate.py)
checked twin identity, observed signals, decisions, payment and verdict
against the [raw archive](./active_self_perception_results_v4/confirmatory/raw.json.gz)
and [summary](./active_self_perception_results_v4/confirmatory/summary.json).
The compressed archive SHA-256 is
`9a3a32e4b683f29bd3e763508e1b3539707c09f7c453517db04c62059e11a545`.
The [bound test](./lab/test_aci_second_read_bound.py) enumerates all 27
reading-to-action assignments per purchase cell. This is not independent
PDE replication. The [charter](./PRECAUTIONARY_ETHICS_CHARTER_v3.md)
remains in force. The simulation establishes neither felt costs nor
subjective experience.

```powershell
python -m active_self_perception_v4.runner --verify engineering
python -m active_self_perception_v4.runner --verify confirmatory
python -m lab.aci_second_read_bound
python -m pytest -q active_self_perception_v4\test_study.py lab\test_aci_second_read_bound.py
```
