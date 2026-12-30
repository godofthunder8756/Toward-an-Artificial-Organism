---
title: "Which change was mine? Rebuilding a minimal self-update circuit"
description: "Exploratory reconstruction of Phase 12A writes, their sensory consequences and the choice of where to send a limited future update."
---

## What we built

The [port mirror](./ACI_PORT_MIRROR_DISCOVERY_v1.md) found that an internal
change of trust can look like an exchange of sensor inputs. Here we added a
decision: **use the effect of a current learning update to choose which of
two accounts should fund the next update**. Both copies respond to commands.
Only one supplies the readout. We separately changed which sensor mapping
was active. The controller had to commit before seeing the next result.

This is a bounded engineering circuit built from measured F5 updates, not
a new organism, a trained faculty, or a confirmatory study. We deliberately
supplied the two routes, possible sensor mappings and payment rules. The
controller does not get the true route or mapping. We tested the causal
role of the proposed parts, not their spontaneous acquisition.

## Dependency order supported by the experiment

1. **Detect a constraint.** Establish whether repair changes the capacity to
   learn. In native F5 it did not encounter a shortfall in the measured window.
2. **Create distinguishable consequences.** An identical command and identical
   funding on both paths cannot reveal which one supplies the readout.
3. **Separate the effects of updating and sensing.** Predict the response to
   each possible payment under each possible mapping. The effect of an
   update depends on the evidence it is evaluated against.
4. **Retain enough information for the choice.** Four scalar coefficients
   reproduced every full calculation here. Retaining the original inputs
   and recomputing after observation also worked. Predicting before the
   observation was not necessary for routing in this task.
5. **Commit before the consequence.** Use the estimate for two decisions:
   whether to reverse the sensor exchange and where to send a scarce packet.
   The scorer checks the next write, not the write used for diagnosis.
6. **Assess diagnostic limits.** If distinct causes can still produce the
   observed reading, abstain on the unresolved component. An adaptive choice
   of probe strength was not generally better than a fixed strong probe.

These are dependencies for a particular function. They do not establish a
universal sequence of layers. In particular, forecasting can precede the probe
when choosing it, or follow it when interpreting it. The information required
at decision time matters more here than the order of the arithmetic.

## Native evidence and constructed constraint

We reconstructed `full_predictive` on all 16 known F5 seeds, 26116 through
26131, steps 1 through 651. A process-local return observer reads the frozen
[solver](./embodied_predictive_field_v1/organism.py) without editing its
state. All 16 fork summaries matched the original records. Across 10,416
steps the summed native cognitive demand and payment were both `489.689302`;
no site had `paid < demand`. This is not evidence about the rest of the run.

At steps 400, 426, 450, 502, 503, 530, 560, 620, 621 and 650 we took the
highest-catalyst site and the same grid location one step later. These
overlapping samples are not independent, nor is the location a tracked
material particle. We reconstructed the signed readout from the transported
opponent fields, decay, proposed increments and native payment fraction.
The worst absolute error relative to the returned fields was `3.33e-16`.

The separate [engineering circuit](./lab/aci_update_receipt.py) uses a copy of
the sampled local precursor as its spending ceiling. It does not withdraw
material from a continuing organism. A full predictive write costs
`0.015 * sum(abs(dp) + abs(dn))`. All arms also reserve `0.015` times the
absolute sum of four readout coefficients, a matched storage allowance,
not a complete computation or physical energy model. Even the largest
bill used only 14.26% of the sampled supply. The local account caps, not
native scarcity, make routing matter.

For the probe, accounts A and B receive 25% and 75% of a write or the
reverse. The passive comparison uses 50% each at the same combined price.
We cross the two orders, two connected accounts, two sensor mappings and
two future funding conditions. The motion comparator follows the larger
of two supplied responses to the same sampled velocity, at gains 1 and
0.5. These are controlled readouts, not two independently viable bodies.
The more responsive address is independent of the connected account by
factorial construction. Its 50% score is a design check, not a discovery.

Let `x0` be the native precision-weighted feature and `x1` the same two
channel features with the precision assignments reversed. The current
observation is the connected account's signed readout rounded to four
decimal places. For each mapping `j` the compact predictor uses:

```text
b[j] = dot(decayed_signed_weights, x[j])
s[j] = dot(proposed_signed_update, x[j])
prediction(g, j) = clip(b[j] + g * s[j], -1.2, 1.2)
```

The full version clips each opponent concentration before subtracting.
The compact version need not agree when those bounds bind. The interaction
cut instead adds the effect measured under `x0` to either baseline. The
controller chooses the closest predicted observation and withholds any
component on which the best explanations disagree.

Under limited funding each next account has half a write. An indivisible
half-write packet can complete one. Under ample funding both are already
full. The circuit can undo the imposed sensor exchange or leave it intact.
The reference is the next native proposed write at full funding and its
original mapping. This is fidelity to a reference, not ecological truth.
The next native snapshot is supplied independently of the probe outcome.
The action changes this next readout, not the ensuing PDE trajectory.

## Knockouts, simpler alternatives and reconstruction

Each arm has 2,560 branches over 160 sampled moments. Of 1,280 limited
branches, 128 at step 426 had zero next-write price. We retain them in the
[compressed records](./lab/aci_update_receipt_results.json.gz) but separate
them from the **1,152 positive-cost limited branches** below. Exact means
absolute readout error below `1e-12`. Abstention is not a correct route.

| Intervention                      | Correct route | Abstain | Exact next readout |
|-----------------------------------|---------------|---------|--------------------|
| Full receipt                      | 1,132         | 20      | 1,136              |
| Four scalar coefficients          | 1,132         | 20      | 1,136              |
| Two midpoints and slope signs     | 1,124         | 24      | 1,128              |
| Ignore update by cue interaction  | 842           | 28      | 856                |
| Remove update forecast            | 0             | 1,152   | 32                 |
| Exchange the two forecast rows    | 0             | 20      | 32                 |
| Restore via compact calculation   | 1,132         | 20      | 1,136              |
| Equal probe funding               | 0             | 1,152   | 32                 |
| Follow the stronger motion signal | 576           | 0       | 592                |
| Recompute from retained inputs    | 1,132         | 20      | 1,136              |

The full controller selected 64 to 72 correct routes per seed out of 72.
It abstained 12 times at step 503 and eight at 650. It identified the
mapping on 1,152/1,152 positive-cost branches. Even the no-forecast version
identified it on 1,146, so that part was easy. Removing the interaction
retained 560/576 routes without a mapping exchange but only 282/576 with
one. Diverting the receipt preserved the bill and increased next-readout
error on 1,104 branches. The compact replacement restored the original
records exactly. On all 1,280 ample branches the full controller bought
no packet and reproduced the reference.

No-forecast and equal-funding zeroes reflect the conservative tie rule,
not performance below chance under forced choice. The diverted arm is a
deliberate address reversal. The generator and full observer use the same
known forward law. These results establish a sufficient computation and
its failure modes, not discovery of the hidden law or a unique architecture.

## Predicting when evidence will be adequate

After seeing the routing results we added a [probe selector](./lab/aci_diagnostic_choice.py).
It chooses the least imbalanced split that maximizes the number of hypotheses
separated from every opposite-route prediction by more than twice the
assumed absolute error bound. It compares ten shares from 0.50 to 0.05,
without seeing the hidden cause. The decoder abstains if plausible readings
span both routes. We removed duplicate probe orders here, leaving 576
positive-cost cases per bound. The bound replaces the earlier rounding.

| Error bound | Fixed 25:75 guaranteed | Fixed 5:95 guaranteed | Adaptive guaranteed |
|-------------|------------------------|-----------------------|---------------------|
| 0.00005     | 564                    | 564                   | 564                 |
| 0.0005      | 478                    | 530                   | 530                 |
| 0.001       | 376                    | 462                   | 462                 |
| 0.005       | 136                    | 230                   | 232                 |
| 0.01        | 43                     | 122                   | 122                 |

At `0.001` the adaptive probe matched the strongest guarantee with mean
absolute share difference `0.3653` versus `0.9`. That is less imbalance,
not less total expenditure. At the three sampled errors (negative bound,
zero, positive bound), adaptive made 1,454 correct calls versus 1,562 for
the strongest fixed probe out of 1,728. All other calls abstained. The only
guarantee advantage across the sweep came from two cases on seed 26128.
Zero wrong calls is expected under the supplied correct model and error
bound. See the [sensitivity records](./lab/aci_diagnostic_choice_results.json).

## Next discriminator

The result narrows the next architectural question. Can a **learned, paid
estimate of the effect of updating** remain useful when the original inputs
are no longer accessible? First establish a native regime where future
learning is actually resource limited. Then compare a retained receipt,
equally priced retained inputs, a midpoint rule and a fixed strong probe.
Exchange which path supports subsequent learning independently of which
path obeys motor commands. Require transfer to a different task and measure
the cost of mistaken corrections. If a tiny filter suffices, keep it.

This revises the working dependency map in the sense of the
[research orientation](./docs/RESEARCH_ORIENTATION.md). It leaves CG-10
open and CG-11 unestablished in the organism. No affective architecture
or subjective experience was tested. The [charter](./PRECAUTIONARY_ETHICS_CHARTER_v3.md)
remains in force. Any confirmation requires a separate prospective freeze
and untouched cases.

## Reproduction

Run from the repository root. Both programs print JSON without replacing
the archives. The diagnostic program uses the archived native samples.
The [tests](./lab/test_aci_update_receipt.py) independently calculate
next-readout errors with NumPy from recorded choices and check the grid,
payments, controls and probe results. This is not independent replication.

```powershell
python -m lab.aci_update_receipt
python -m lab.aci_diagnostic_choice
python -m pytest -q lab\test_aci_update_receipt.py lab\test_aci_port_mirror.py
```
