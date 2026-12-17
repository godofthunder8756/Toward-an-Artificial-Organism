---
title: "A null measurement for distinguishing two coupled losses"
description: "Post hoc scalar analysis of a diagnostic that converts uncertain routing into a change of amplitude rather than sign."
---

## What the timing failure suggests

In [active self-perception v2](./ACTIVE_SELF_PERCEPTION_RESULTS_v2.md),
two observations could disagree about which diagnostic route they used.
An alternative is to choose a signal whose **direction** identifies the
weaker stage even when the fraction reaching it is unknown. An unreliable
path can then make the measurement too small to use without reversing it.

This is an analytical result under a specified signal model, with an
exploratory scalar check. It changes the instrument. It is not another
confirmatory run, a new native repair result or a demonstration of awareness.

## One diagnostic reading

Let `s` be the sensor gain, `w` the world gain and `p = s*w` the passive
reading. Let the available pulse amplitude be `a`, and let an unknown
fraction `r` go through the bypass. Rather than using only the v2 settings
`+1` and `-1`, give the bypass an adjustable gain `h`. Relative to the
passive reference, the measurement is

```text
y = a * ((1-r)*p + r*h*s) + error
y - a*p = a*r*(h*s - p) + error
```

For the original two alternatives, either `s = p` or `s = 1`. The setting
`h = 2*p/(1+p)` balances the two deviations. At `p = 0.6`, use `h = 0.75`.
The noiseless residual is exactly `-0.15*a*r` for an internal change and
`+0.15*a*r` for an external one. Commit only when the residual exceeds
the error bound in magnitude. For absolute error at most 0.055, the
decision is guaranteed to be conclusive when `a*r > 11/15`. Otherwise
abstention can be necessary. The rule never needs to know `r`.

We reused the 448 recorded paired-arm scans, their address order and
noise draws. After a successful scan, spend the remaining amplitude on
one new measurement in place of the two verification readings. The
reconstructed balanced rule gave 64 correct calls each on direct and
rotated, 50 on distant and 36 on leak. It abstained on all blocked,
switch and interleaved cases. Total: **214 correct, 234 abstentions,
zero wrong**. Avoiding a misdiagnosis by abstaining is not recovery.
No native fields were rerun or credited with those counterfactual decisions.

## When both stages change

The balanced rule is not generally a test of which stage is weaker. If
both can vary, set `h = sqrt(p)` instead. Then

```text
y - a*p - error = a*r*sqrt(p)*(s - sqrt(s*w))
```

For positive gains the sign of `s - sqrt(s*w)` is the sign of `s - w`.
Positive means the world gain is smaller, negative means the sensor gain
is smaller. Restoring the smaller multiplier to unity would yield the
larger product if either restoration were equally available. This does
not identify both values, determine ownership or say which repair would
best preserve a dynamical organism.

The grid uses both gains from 0.50 to 1.00 in steps of 0.05, bypass
fractions 0 to 1 in steps of 0.05, unit amplitude and errors of -0.055,
0 and +0.055. Equal gains warrant abstention. These are 7,623 mathematical
cases per rule, not random independent observations.

| Rule                       | Correct | Wrong | Abstain |
|----------------------------|---------|-------|---------|
| Two-alternative balance    | 2,674   | 380   | 4,569   |
| Square-root comparison     | 2,860   | 0     | 4,763   |

## Try to break the reference

With passive reading `q` instead of `p`, use `h = sqrt(q)` and subtract
`a*q`. Let `delta = q-p`. The extra residual is exactly

```text
a * delta * (r*s/(sqrt(q) + sqrt(p)) - 1)
```

On this grid `sqrt(p) >= 0.5`, `0 <= r*s <= 1` and `q > 0`. The factor
in parentheses has absolute value at most one. If `abs(delta) <= B`,
abstain within `0.055 + a*B`. We applied a fixed bias before clipping
the reference at 1.

| Passive bias | Assumed bound B | Correct | Wrong | Abstain |
|--------------|-----------------|---------|-------|---------|
| -0.02        | 0               | 2,591   | 647   | 4,385   |
| -0.02        | 0.02            | 1,933   | 0     | 5,690   |
| +0.02        | 0               | 2,660   | 588   | 4,375   |
| +0.02        | 0.02            | 2,007   | 0     | 5,616   |

The guarantee depends on a valid passive reference, bounded error, a
nonnegative common mixing fraction for one reading and control of bypass
gain. If the gains themselves change between baseline and test outside
the assumed bound, the conclusion need not hold. A simple comparator
suffices under these assumptions. The [governance limits](./PRECAUTIONARY_ETHICS_CHARTER_v3.md)
remain unchanged.

## Reproduction

The [probe](./lab/aci_null_bridge.py) checks the v2 archive digest and
prints the [scalar results](./lab/aci_null_bridge_results.json). The
[tests](./lab/test_aci_null_bridge.py) independently compare all unbiased
square-root classifications with exact rational inequalities.

```powershell
python -m lab.aci_null_bridge
python -m pytest -q lab\test_aci_null_bridge.py
```
