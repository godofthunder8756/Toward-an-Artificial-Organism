---
title: "Same diagnosis, opposite useful repairs"
description: "An exact observation alias with a task-specific reversal of the better repair in eight known engineering prefixes."
---

## Counterexample

The [v3 confirmation](./ACTIVE_SELF_PERCEPTION_RESULTS_v3.md) found that
the retained diagnosis improved a task-specific policy on average, but
its changed decisions hurt in 27 near-gain cases. To test whether a more
elaborate decoder could always fix this, we constructed two different
causes with the same passive and active observations.

| Condition | Sensor gain | World gain | Bypass | Passive | Mixed |
|-----------|-------------|------------|--------|---------|-------|
| Wide      | 54/100      | 96/100     | 7/18   | 0.5184  | 0.438 |
| Near      | 65/100      | 5184/6500  | 1      | 0.5184  | 0.438 |

Both have exact passive reference `324/625`, attenuator setting `0.72`,
and active reading `219/500` with noise `-0.03`. Their residual `-0.0804`
crosses the registered `-0.075` threshold. Both diagnoses correctly say
sensor. The [fixture](./lab/aci_gain_alias.py) checks equality with fractions.
Native floating-point readings differ by about `1.1e-16`, not a physically
meaningful cue. The decoded receipt vectors match exactly within each pair.

## Different consequences

We reused engineering seeds 29000 through 29007. A process-local fixture
replaced the chamber generator only. Original source, transport, charge,
repair and scoring calculations were unchanged. The native outcomes were
computed separately for both assignments. Mean precursor errors below
are relative to the no-repair error, so smaller is better.

| Condition | Repair sensor | Repair world | Best precursor choice | Best motor choice |
|-----------|---------------|--------------|-----------------------|-------------------|
| Wide      | 0.5824        | 0.9164       | Sensor, 8/8           | Sensor, 8/8       |
| Near      | 0.8313        | 0.6776       | World, 8/8            | Sensor, 8/8       |

Even a decoder that knows the seed, task and exact passive and mixed
readings cannot select both best precursor actions from these observations.
At equal frequency any forced choice can optimize at most half the
precursor cases. This bound does not apply to movement, a different
instrument or a controller with additional observations.

## A limited discriminator

For a second hypothetical unit reading with the bypass gain set to zero,
the expected signal is `(1-r)*p`. With the same routing fraction and
absolute error at most 0.055, the intervals are `[0.2618, 0.3718]` and
`[-0.055, 0.055]`. They do not overlap. This calculation distinguishes
these two constructed cases, not every possible pair of gains. If routing
can change between measurements it need not work. The second reading
was not bought or used for the native results and would change the v3
budget. Distinguishing these cases is also not the same as learning
which action will help.

This is a post hoc construction, not additional confirmation or evidence
of subjective experience. The [engineering results](./lab/aci_gain_alias_results.json)
include the three repair branches and final state hashes. The
[charter](./PRECAUTIONARY_ETHICS_CHARTER_v3.md) remains binding.

```powershell
python -m lab.aci_gain_alias
```
