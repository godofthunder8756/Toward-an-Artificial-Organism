---
title: "Remembering what a change can reach"
description: "A paid local access map, delayed transfer to self-motion repair, and a counterexample separating model criticism from good control."
---

## The new distinction

Finding out that a model is wrong and deciding which part to stop using
are different operations. After a partial change of connections, a third
probe away from earlier measurements contradicted the selected model in
23/32 cases, compared with 3/32 for another central probe. **Discarding the
whole map on disagreement made the motor result worse.** A model can be
wrong about its extent and still be useful where the next action matters.

This is an exploratory follow-up to the
[port mirror](./ACI_PORT_MIRROR_DISCOVERY_v1.md) and the
[update receipt](./ACI_UPDATE_RECEIPT_DISCOVERY_v1.md). We used the 16
already observed F5 seeds 26116 through 26131, not fresh confirmatory cases.
The 32 cases per condition are two geometries on each of those same seeds.
The sparse checks and third-site challenge followed inspection of earlier
results. We did not change the historical negative Phase 12A verdict.

## What changed in the simulation

The previous receipt used a supplied model of a proposed update. Here a
controller starts without the hidden address map. It estimates a local
response from four commands and four readings. The estimate travels in two
additional nonnegative fields while the underlying organism continues.
Later it guides a write to a **different** variable. The probes and repair
debit actual local precursor into waste. The access map, action menu and
repair task are still experimental constructions.

1. Reconstruct step 620 of the frozen
   [predictive organism](./embodied_predictive_field_v1/organism.py).
   Match the archived precision pair and signed target weight. Define
   complementary access paths separated by a line through the catalyst
   centroid or by two perpendicular lines. Rotate the axes across seeds.
2. At sites with catalyst above 0.1, issue four reversible, bounded shifts
   of positive and negative predictive weights. The two paths receive 75:25
   or 25:75 shares. The hidden connection selects which response reaches
   the readout. Measure the average signed projection along the local
   opponent direction in thousandths, adding a linear drift in measurement
   units. Reserve equal work for both paths, including restoration.
3. For command order `+ - - +`, store `(a - b - c + d) / 4000` as two
   opponent fields, suppressing magnitudes at or below `0.0005`. Reverse
   the estimator sign for the opposite order. This is a supplied covariance
   estimator, not a learned probing strategy. We store no raw sequence for
   the delayed controller. Complementary connections produced exactly
   identical native post-probe tensors with the memory channels exchanged.
4. Move the memory through the same advection velocities and membrane-limited
   diffusion as the native intracellular fields, with post-step body-dependent
   decay. Read it at delays 0, 40 and 160. Test three alternatives: the
   connection follows the catalyst centroid, stays at its original world
   coordinates, or reverses relative to the moving body. Centroid tracking
   is not tracking individual material parcels.
5. Route a one-shot restoration of up to half of the efference gain. Both
   paths cost the same, but only the connected share reaches this gain.
   An unresolved site splits the work. The scorer compares the next native
   cortical polarization fields with the unperturbed reference at the same
   debit. On the longest delay this is step 781. Each readout is a separate
   branch, not a repair that carries over to later tests.

The hidden address enters the simulator, not the learner or decision rule.
The learner knows its probe direction and assumes the same connection
governs a second type of write. Thus this tests acquisition of a local
address estimate and transfer under a supplied shared-path assumption.
It does not establish spontaneous self-recognition, native resource
scarcity or an independently acquired model of physiology.

## What memory contributed

After 160 steps, the median centroid displacement was 2.82 grid units.
Approximately 95% of the initial memory magnitude remained. The median
initial probe and memory charges were 1.8432 and 0.0096 precursor units.
The median late repair charge was 1.5233. All controllers in a comparison
use the same paid organism. Auxiliary calculations and storage for the
external comparison rules are not individually costed.

With connections moving with the body, median delivered fraction of the
paid repair at delay 160 was:

| Controller                         | Halves | Quadrants |
|------------------------------------|--------|-----------|
| Split evenly without history       | 50.0%  | 50.0%     |
| One global bit                     | 49.5%  | 51.5%     |
| Original local signs, fixed grid   | 62.0%  | 52.3%     |
| Translate local signs by centroid  | 86.3%  | 82.3%     |
| Two linear moments                 | 95.7%  | 49.1%     |
| Two quadratic moments              | 49.3%  | 97.5%     |
| Transported opponent fields        | 96.9%  | 84.3%     |
| Exchange the transported addresses | 3.1%   | 15.7%     |

The transported estimate reduced next-step motor error relative to an
even split in all 16 seeds for each moving geometry. Reversing the hidden
connection made the same estimate worse in all 16 for each geometry.
On world-fixed connections, fixed signs delivered 79.7% for each pattern
versus 76.3% and 66.9% for transport. Neither transport nor the full
distributed representation is generally necessary. In particular a
quadratic fit outperformed it on quadrants. The moment rivals have global
access to the centroid and initial map, unlike the local carried readout.

## Choosing what to test again

For a separate reconstruction, choose the linear or quadratic pair that
best fits the initial response by weighted sign agreement. This selected
the generating family in 32/32 cases. Retain two coefficients, the basis
choice and original centroid. Render three hypotheses at the late time:
body-relative, world-fixed and reversed body-relative. Select two active
sites, one where the first two agree and one where they differ when possible.
Use the highest catalyst within each group. The control takes the two
highest-catalyst sites regardless of disagreement. Both paid 0.0579 units.

Average templates tied for the fewest contradictions. The fresh-only
control spends the same amount but uses the two readings only where measured.
The partial condition reverses the moving map on one side of the current
centroid. No hypothesis represents that transformation by design.

| Actual frame | Old body fit | Fresh only | Central revision | Targeted revision | Unique best fit |
|--------------|--------------|------------|------------------|-------------------|-----------------|
| Moving       | 96.86%       | 51.28%     | 83.03%           | 96.86%            | 31/32           |
| World-fixed  | 66.37%       | 51.28%     | 84.22%           | 97.36%            | 31/32           |
| Reversed     | 3.14%        | 51.28%     | 96.50%           | 96.86%            | 30/32           |
| Partial      | 51.69%       | 51.28%     | 54.24%           | 52.89%            | 31/32           |

These are medians across the 32 cases, not percentages of successful
organisms. Unique selection measures agreement within a supplied menu,
not correctness. Any two-site policy admits a simple counterexample:
match the selected template at both observed sites and invert it everywhere
else. The controller gets exactly the same readings. The
[tests](./lab/test_aci_carried_map.py) construct that example directly.

## Detection is not the same as correction

Reserve a third site not used in fitting. Compare another high-catalyst site
with one maximizing catalyst times squared distance to the nearer previous
probe. The challenge costs 0.02895 in both arms. Neither refits. A contradiction
or absent response replaces the entire selected map with an even split.
Two reversed cases (26124 and 26128, halves) had no nonzero prediction at an
eligible unmeasured site. We record them as skipped, not agreements.

| Frame       | Eligible | Central veto | Spread veto | Unchecked error | Spread-veto error |
|-------------|----------|--------------|-------------|-----------------|-------------------|
| Moving      | 32       | 3            | 3           | 0.105           | 0.181             |
| World-fixed | 32       | 0            | 2           | 0.073           | 0.121             |
| Reversed    | 30       | 3            | 2           | 0.092           | 0.151             |
| Partial     | 32       | 3            | 23          | 0.505           | 0.828             |

Errors are means of per-case Euclidean motor errors divided by equal-split
error at the same third-site debit. Lower is better. A spatially separated
check exposed more partial changes, but the global veto lost useful local
information. Even near-chance delivery can improve the motor metric because
locations contribute unequally to the downstream field. Neither metric
measures survival.

## Revised build order

The supported engineering sequence is a measured action effect, a retained
estimate, a prediction in a coordinate frame, and a paid action. The next
candidate is **local revision**: use contradiction to decide *where* an old
estimate stops applying, not whether to discard the whole estimate.
Compare a local correction, a region-specific confidence rule, a fixed
interpolation filter and the global veto at equal cost. Vary the geometry
without supplying its family. Require predictions on unprobed locations
before repair and measure more than one downstream consequence.

This is a functional hypothesis, not a sequence of prerequisites for
consciousness. The [charter](./PRECAUTIONARY_ETHICS_CHARTER_v3.md) applies.
CG-10 remains open. No sentience, subjective experience or autonomous
body ownership is inferred. A confirmation would need a separate
prospective freeze, independent checks and untouched cases.

## Reproduction

The [runner](./lab/aci_carried_map.py) checks the Phase 12A source manifest
and prints JSON without replacing the [engineering records](./lab/aci_carried_map_results.json).
The archive contains branch measurements, not complete tensor trajectories.
Repeated runs matched the earlier panels exactly. A single-worker replay
of seed 26124 matched the final record. This is deterministic replay, not
independent replication.

```powershell
python -m lab.aci_carried_map
python -m pytest -q lab\test_aci_carried_map.py lab\test_aci_update_receipt.py lab\test_aci_port_mirror.py
```
