---
title: "Where should an old belief stop applying?"
description: "A local revision assay separating spatial prediction error from the effects of a paid correction on movement and catalyst transport."
---

## Result

On the original partial rewiring, reversing the old rule near a contradiction
reduced mean relative motor error from 0.834 for the global veto to 0.434.
Keeping the old rule scored 0.522. The comparison with keeping it was
favorable in 12 of 16 seeds, unfavorable in two and tied in two, averaging
the two starting geometries within seed. This was not a general advantage.
On the unchanged moving geometry, every seed affected by the flip did worse.

The most useful separation was between **which path to trust** and **how
much of the repair to send there**. The graded and decisive rules picked
the same direction or tie on every scored location of all 32 partial cases.
Grading the response improved the spatial prediction score, while acting
decisively improved movement. Both differences held in all 14 seeds with
a contradiction, with two unaffected ties. A good action is not evidence
that the controller has an accurate estimate of its own uncertainty.

## Experiment

This extends the [carried-map discovery](./ACI_CARRIED_MAP_DISCOVERY_v1.md)
without changing its records. We used the same 16 known F5 seeds, the
same two starting geometries per seed and the same late state after 160
transport steps. The [runner](./lab/aci_local_revision.py) reconstructed
the native fork and verified the old unchecked repair results exactly on
126 eligible historical branches before changing how measured sites were
handled. This is exploratory engineering, not a prospective confirmation.

Two readings select a prior map. A third, spatially separated reading can
contradict it. Every arm shares those three readings, their precursor bill
(0.05790 plus 0.02895), the local repair budget and the native state. Only
the access simulator and scorer know the current wiring. The revision rules
receive the selected prior and the readings, not the change family. We do
not charge the external arithmetic of the rules themselves.

All policies route the three measured sites according to the readings.
We score predictions only at the other active sites (catalyst above 0.1).
There were 54 to 61 such sites per eligible case. They were unobserved in
the late test, not necessarily absent from earlier learning. All policies
allocate the remaining repair over the full grid. The equal-split baseline
therefore differs from the previous experiment, which did not standardize
the three measured actions.

For each unmeasured location let `a` be the squared distance to the nearer
of the first two sites and `b` the squared distance to the challenge.
When the challenge contradicts the prior:

* Global veto splits the repair everywhere outside the readings.
* Local veto splits only where `b < a`.
* Local flip reverses the prior where `b < a`, splits ties and retains
  the prior where `b > a`. It reverses a rule rather than copying a sign.
* Graded revision multiplies the signed prior by `(b - a) / (b + a)`.
  It reduces commitment even on the retained side of the boundary.

Without a contradiction these four policies use the prior. We also test
the unchanged prior, an even split and inverse-squared-distance interpolation
of the three observed signs without the prior.

## Partial rewiring

In this condition the access paths exchange on one side of the current
centroid. There were 23 contradictions in 32 cases. Results below include
the nine agreements. Lower is better in all three columns.

| Policy           | Spatial loss | Motor error | Catalyst error |
|------------------|--------------|-------------|----------------|
| Split            | 0.2500       | 1.0000      | 1.0000         |
| Unchanged        | 0.4469       | 0.5222      | 0.3282         |
| Global veto      | 0.2793       | 0.8339      | 0.7928         |
| Local veto       | 0.3190       | 0.4707      | 0.3101         |
| Local flip       | 0.3137       | 0.4341      | 0.3003         |
| Graded           | 0.2476       | 0.4996      | 0.3762         |
| Interpolate      | 0.2822       | 0.7274      | 0.6443         |

Spatial loss is the within-case mean of `((prediction - truth) / 2)^2`,
then averaged across cases. The signed predictions specify allocation
fractions, not validated probabilities. Graded revision barely beat a
constant split on this metric (0.2476 versus 0.2500), with 10 seed-level
wins and six losses. The local flip was worse than a split on spatial loss.

The other columns are mean within-case ratios of Euclidean error against
the equal-split error. The reference is an undisturbed self-motion gain
with the same precursor debit. We measure cortical polarization and total
catalyst concentration **fields** after one native step, not long-term
viability. Catalyst transport depends on movement, so these outcomes are
not independent demonstrations. Equal spatial errors can have different
effects on movement because location and the amount being restored matter.

## Where locality failed

We retained moving, world-fixed and fully reversed controls. We added two
post hoc wiring changes: a radius-two disk offset two grid units from the
centroid with seed-dependent direction, and a seeded mosaic of independent
sign assignments. These are not new ecological families. The table reports
mean relative motor error, not the proportion of successful trials.

| Change    | Eligible | Contradictions | Unchanged | Global veto | Local flip | Graded |
|-----------|----------|----------------|-----------|-------------|------------|--------|
| Moving    | 32/32    | 3              | 0.108     | 0.185       | 0.141      | 0.146  |
| World     | 32/32    | 2              | 0.076     | 0.124       | 0.079      | 0.088  |
| Reversed  | 30/32    | 2              | 0.096     | 0.155       | 0.124      | 0.128  |
| Partial   | 32/32    | 23             | 0.522     | 0.834       | 0.434      | 0.500  |
| Disk      | 28/32    | 11             | 0.684     | 0.633       | 0.599      | 0.589  |
| Mosaic    | 22/32    | 8              | 1.068     | 1.032       | 1.070      | 1.064  |

Sixteen branches lacked a nonzero prior at a third eligible site. We
recorded them as skipped, not correct. Means are conditional on eligibility,
especially important for the mosaic where only 12 seeds contributed.
On the disk, local flip beat global veto on the aggregate mean but won in
only three seeds, lost in five and tied in eight. The mosaic did not
support localized generalization. No tested rule beats all alternatives.

## Implication and next discriminator

The controller still uses one signed quantity for a prediction and an
action. A better test would hold the inferred map fixed, change the
downstream cost of an error independently of the wiring, and ask whether
the controller can adjust its action without changing what it predicts.
Compare with a fixed threshold and a learned scalar gain. A reduction to
either would argue against needing a separate higher-order mechanism.

The current rules are supplied. The evidence supports a bounded distinction
between spatial estimation and action, not a learned awareness of error,
sentience or consciousness. The [charter](./PRECAUTIONARY_ETHICS_CHARTER_v3.md)
remains in force. CG-10 and embodied CG-11 remain open.

## Reproduction

The [compressed records](./lab/aci_local_revision_results.json.gz) contain
the three readings, unmeasured coordinates, predicted values, true routes,
charges and branch outcomes. The runner prints JSON without replacing them.
The [tests](./lab/test_aci_local_revision.py) independently reconstruct the
distance rules, check exclusion of observed sites, and show that changing
every unobserved route leaves the decisions unchanged for identical readings.
A single-worker replay of seed 26124 matched exactly. This is not external
replication.

```powershell
python -m lab.aci_local_revision
python -m pytest -q lab\test_aci_local_revision.py lab\test_aci_carried_map.py lab\test_aci_update_receipt.py lab\test_aci_port_mirror.py
```
