---
title: "Active self-perception v6: which reading predicts this body's resource supply?"
description: "Within-run calibration from realized precursor feedback, matched sensor histories, delayed transfer and an uncharged fixed-path control."
---

## Question

The [v5 instrument](./ACTIVE_SELF_PERCEPTION_RESULTS_v5.md) was selected
offline using all counterfactual repair outcomes. Can a bounded controller
acquire **which port to use** from its own history, without seeing an
unselected reading, a correct-port label, an intact reference or repair
scores? We keep the v5 instrument, action rule and direction of association
supplied. This tests acquisition of a coupling, not discovery of the
measurement law or the causal effect of the act of reading.

The [charter](./PRECAUTIONARY_ETHICS_CHARTER_v3.md) remains binding. No
new drives, lasting runtime, external action, increased toxin inputs,
physical realization or inference of subjective experience. Use the
existing finite F1 substrate through step 198 only.

## Common prefix and calibration

Run the [native solver](./embodied_predictive_field_v1/organism.py) through
step 132. Create two twins from the same state. A hidden link selects
which of two channels scales the existing environmental supply. Twin zero
uses channel zero; twin one uses channel one. No exchange between them
except the explicit readout control.

Generate a common schedule with `Random(4493 * seed)`. Draw `q` uniformly
on `[0.71, 0.73]`. In each of four blocks independently shuffle the eight
combinations of measured port `j` in `(0,1)` and two channel ratios
`k0, k1` in `(0.75, 0.90)`. For each scheduled reading draw a bypass
fraction uniformly on `[0.5, 1]` and an error uniformly on `[-0.055, 0.055]`.
Each twin follows the same externally supplied measurement schedule.

At each of steps 133 through 164:

1. Transfer 0.019 local precursor to waste at peak catalyst. Observe
   only the selected port. Use the v5 setting `h = q / 0.75`. For ratio
   `k`, return the 12-decimal rounded mixed reading minus `q^2`, with
   expected residual `q^2 * bypass * (k/0.75 - 1)` before rounding.
2. Advance the actual native state once, multiplying nutrient amplitude
   by `q / k_link`. Both ratios vary on a balanced grid but only the
   hidden linked one affects the body. Sampling does not set the ratio.
3. Read the change in precursor from just after payment to the end of
   the step, weighted by normalized pre-step catalyst. This accessible
   scalar summarizes realized physiology. It is not a branch comparison.
4. Update each observed port's running reading mean, change mean and
   centered cross-product. Choose the lower population covariance,
   favoring port zero on ties. Stronger readings normally predict lower
   supply, a prior built into the sign of the rule.

The two histories must have identical commands and sensor readings. They
may differ in precursor change and later native states. The online
accumulator is attached software, not a self-produced intracellular
learning mechanism. Each twin starts it empty. The accumulated values
are not inputs to the final repair.

## Two delayed transfers

Charge 0.003 to store the chosen address at the new peak, using
[v1 transport](./active_self_perception_v1/study.py) through steps 165
through 180. Then transfer 0.019 for one actual test measurement and
its own bit. Transport that bit through steps 181 through 196. In both
delays the two possible deposits share a batched trajectory. Require
catalyst-weighted readout strength above `1e-6`. Only addresses and bits
enter the corresponding downstream action, not the history log.

Test cases use `Random(6163 * seed)` with a new uniform `q` on
`[0.71, 0.73]` and two uniform errors on `[-0.055, 0.055]`. Share one
error per path index across both twins and all arms. At each path index
cross the two possible channel ratios independently (four cases). The
linked channel now controls **both** repair multipliers `s = q*k` and
`w = q/k`, not just nutrient exposure. The channel that predicted the
calibration supply is therefore expected to support a different decision.

* Stable: familiar ratio pair, bypass fractions 0.35 and 0.85.
* Variable: draw ratios uniformly on `[0.74, 0.79]` and `[0.86, 0.94]`,
  then bypass fractions on `[0.15, 0.50]` and `[0.50, 1]`. Keep the link.
* Switched: stable ratios and bypass fractions, but reverse the hidden
  connection after learning. Treat as a separate failure stress panel.

Use the [v3 repair](./active_self_perception_v3/study.py). At step 197
restore half the missing portion of the selected gain. For precursor
repair choose world when the v5 residual exceeds 0.055, else sensor.
Full-pulse arms use `h = 1` and threshold 0.075. Goal-only always chooses
sensor. Evaluate precursor field error after step 198. Record motor
errors but do not claim its improvement: v5's motor rule ignores the bit.

## Comparisons and costs

Share the paid trajectory across eleven comparisons: acquired covariance,
first eight readings only, mean reading only (larger wins), covariance
with only the sign of precursor increase, fixed port zero, fixed zero with
full pulse, acquired with full pulse, other twin's decision address,
inverted acquired address, goal only, and a privileged oracle that knows
the current link. First-block and sign controls still pay for the whole
history. Exchange uses only the other decision symbol, not its state.
No policy receives a counterfactual outcome before acting.

Matched error divides each arm's precursor error by the no-repair error
on the same charged trajectory, relative to its intact endpoint. Errors
are Euclidean field norms. Matched comparisons test information use,
not net benefit.

For a second comparison, also run a fixed full-pulse controller from
the same prefix under the same environmental supply history, without
calibration or address fees. It pays only 0.019 at test versus the
acquired controller's total 0.630. Compare both to this cheaper path's
intact endpoint, dividing by its no-repair error. This includes the
trajectory effect of the extra 0.611 debit, not a separate utility
penalty or complete thermodynamic accounting. It may penalize any
physiological departure from the no-calibration reference.

## Registration and gates

Engineering uses 29600 through 29603 and stable tests only. A pilot
revealed measurable trajectory differences from repeated charges, so the
no-calibration comparison is a required gate. Confirmation uses 29700
through 29731, with variable and switched panels reserved. The 32 paired
seeds produce 64 calibration histories, 2,048 calibration observations,
1,536 transfer cases and 16,896 matched arm decisions. Average stable
and variable equally with equal numbers of cases within twins and seeds.
The independent paired unit is the seed.

The [scalar evaluator](./active_self_perception_v6/evaluate.py) must
reconstruct commands, signals, choices, outcome grid and batch covariance
from recorded physiological changes. Reject incomplete or inconsistent
records. It does not independently generate the native trajectories.
The [runner](./active_self_perception_v6/runner.py) seals the code and
project dependencies before the local freeze commit. No overwrites.

1. Replay both complete endpoint seeds exactly, including histories and
   tensor digests. Only this gate applies during engineering.
2. Identify the correct link in both twins on at least 75% of seeds.
3. Beat sensor-only, exchanged-address and inverted-address controls on
   pooled matched precursor error.
4. Beat the matched fixed full-pulse rule by at least 1% on pooled error,
   with strict improvement on more than half the seeds.
5. Beat the matched fixed v5 port on the variable panel alone.
6. Beat the no-calibration fixed full pulse on the common-reference
   precursor error.

All six gates are required for `PASS`; otherwise record
`NEGATIVE_OR_INCOMPLETE`. Report simpler alternatives and the switched
link even when they weaken the interpretation. This is not a test of
consciousness, biological identity or survival.

```powershell
python -m pytest -q active_self_perception_v6\test_study.py
python -m active_self_perception_v6.runner --run engineering
python -m active_self_perception_v6.runner --seal
# Commit the sealed inputs before running confirmation.
python -m active_self_perception_v6.runner --run confirmatory
python -m active_self_perception_v6.runner --verify confirmatory
```
