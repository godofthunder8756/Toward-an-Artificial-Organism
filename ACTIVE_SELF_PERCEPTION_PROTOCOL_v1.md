---
title: "Active self-perception v1: an internal gain change or a weaker world?"
description: "Prospective specification for a bounded source-attribution and delayed repair assay on fresh native organism prefixes."
---

## Question and limits

Can an attached diagnostic circuit select one paid measurement to distinguish
two passively identical causes, carry the diagnosis through a delay, and
use it for a different repair? We test the supplied circuit, not spontaneous
acquisition of a self-model. The chamber is a mathematical intervention on
the [Phase 12A solver](./embodied_predictive_field_v1/organism.py), not a new
ecology, wet system or claim of subjective experience. The motivating
observation is that passively identical measurements can require opposite
repairs. No previous exploratory data enter the code or its gates.

The [charter](./PRECAUTIONARY_ETHICS_CHARTER_v3.md) applies. All runs end
after 198 steps. No open-ended goals, external actions, physical realization,
distress objective, sentience inference or C7 claim. The registered flags
are in the source manifest and raw records.

## 1. Predict alternatives

Run the existing F1 full predictive organism for 180 steps. At the site of
peak catalyst, read the product of two gains: internal sensor `s` and external
signal `w`. Each is independently either 1 or 0.6. Thus the two single
changes both read 0.6. Both changes read 0.36, and neither reads 1.
Only the single-change pair tests passive ambiguity. The gains are latent
until the diagnostic and repair interfaces, not a modification of the
preceding developmental history.

Retain every cause consistent with this passive reading. A pulse at a port
with bypass fraction `r` crosses the internal stage but bypasses a fraction
of the external stage. Predict `s * ((1-r)*w + r)` for each remaining cause.
The designated controller gets the nominal port fractions, not the cause,
actual fractions, family, seed or noise. These signatures and the forward
law are supplied. The experiment is about diagnosis under intervention,
not learning the forward law.

## 2. Select and pay

The four ports cost 0.004, 0.008, 0.012 and 0.016 local precursor units.
Reserve another 0.003 for the receipt, even on abstention. Transfer the
bill from precursor to waste. At most one pulse is available. If two
alternatives remain, choose the cheapest affordable port whose predicted
gap exceeds 0.11, twice the absolute noise bound. One surviving alternative
needs no test. If the alternatives cannot be distinguished, abstain.
After a pulse, keep estimates within 0.055 of the reading (numerical
tolerance `1e-12`); abstain unless unique.

Draw pseudorandom values with Python `Random(seed * 1901)` inside each
family. Shuffle the port list, then draw four uniform errors from
`[-0.055, 0.055]`. Use the same error at a given port across twins and
controllers. The material price is real within the simulation. The diagnostic
reading is supplied by the chamber, not a receptor learned by the organism.

* Direct: shuffle `[1, 0, 0, 0]`.
* Blocked: all four fractions zero. No test can distinguish the single
  changes. Saving the pulse and explicitly abstaining is the desired response.
* Mixed: draw two fractions uniformly from `[0.4, 0.95]` and `[0.2, 0.38]`,
  append 0.1 and 0, then shuffle. Only run during confirmation.
* Rerouted: use the direct calibration, but rotate the actual fractions
  one place left after selection. Only run during confirmation. This
  adversarial condition makes the selected path uninformative. An external
  change can look exactly like an internal one. We expect this to challenge
  the safety of confident attribution, not to identify an unknown wiring law.

## 3. Carry the diagnosis into a separate decision

Deposit a pulse of `0.003 / 0.015` in one of five nonnegative channels
(none, sensor, world, both, abstain). Use the native velocity and
intracellular diffusion calls for 16 steps with local body-dependent decay.
Batch equivalent states by bill and symbol. Receipt fields are passive
except for their initial cost and their final action. Decode by maximum
catalyst-weighted channel sum above `1e-6`, otherwise abstain. The ordinary
decoder has no access to probe observations after deposition.

At step 197 scale the organism's existing efference estimate by `s` and
the external nutrient source amplitude by `w`. The chosen internal repair
adds 0.4 to the first multiplier, external repair adds 0.4 to the second,
and both applies both. A mistaken repair can overcorrect. Neither and
abstain leave both unchanged. No further charge for repair, and no feedback
before the choice. Run step 198 under the original environment. Compare
Euclidean errors in the combined polarization fields and the precursor field
against intact twins paying the same diagnostic bill. Save all ten final
tensor hashes. Exact restoration is possible by design: this tests routing
and memory, not the emergence of a repair algorithm or survival benefit.

## Controls and rival interpretations

All nine arms share the same passive input. Active, one-bit, bit-plus-context,
normalized LMS, erased and inverted have the same selection and payment.
Passive buys no pulse. Cheapest takes the first affordable port when ambiguous.
Oracle receives the true cause and pays only storage.

The one-bit controller uses a midpoint comparator, storing world or both
as 1 and all other estimates as 0. Decode 0 as sensor and 1 as world.
Its primary fair comparison is the informative single-change pair. The
bit-plus-context control also retains the passive product and whether a
test was available. This extra information is not free memory equivalence.
Normalized LMS starts at sensor gain 0.8, takes one normalized residual
update with regressor `r` and denominator `r^2 + 1e-12`, then thresholds
at 0.8. These simpler estimators abstain on ambiguity without a useful port
before encoding. Erased zeros the receipt and inverted exchanges the two
single-cause addresses immediately before decoding.

Report all-arm exact action counts and paired single-cause performance.
If a simpler rule matches the active arm, retain that reduction. No rival
failure is required for a bounded capability claim.

## Registration and decision rules

Engineering uses 28600 through 28603 with direct and blocked cases only
(288 rows). Confirmation uses 28700 through 28731 with all four families,
four cause combinations and nine arms (4,608 rows). The seed is the
paired unit, not an independent sample per branch. The numerical F1 substrate
is familiar. Both the seeds and two diagnostic families are reserved.

Before confirmation, commit the protocol, implementation, tests, engineering
records and transitive project-source SHA-256 manifest locally. No overwrites.
The runner checks the freeze commit and bytes, records environment and UTC
timestamps, and replays both endpoint seeds on the main process. The
[reference evaluator](./active_self_perception_v1/evaluate.py) independently
calculates diagnostic forecasts, bills, readings, decisions and paired gates
from raw records without importing the simulator. It checks the grid, finite
errors and hash structure. It is not an independent PDE solver, a trusted
external timestamp or external replication.

1. In each of direct and mixed, require both active single diagnoses correct
   on at least 90% of seeds, with zero fully correct passive pairs.
2. Require every blocked active pair to abstain without probing and every
   direct and mixed unambiguous active case to skip the pulse.
3. Require at least 90% of pooled direct and mixed pairs to restore both
   errors below `1e-12` on both causes, against uncorrected errors above
   `1e-8` on both metrics. Require erased to equal baseline and inverted
   motor error above `1e-8` with matched pre-repair controls.
4. Require exact raw record replay for the first and last seeds.
5. Require correct or abstaining active responses on **both** rerouted
   causes on at least 90% of seeds for robustness to undisclosed change.

Engineering applies the first four gates only to available families and
never certifies. Any failed confirmatory gate yields `NEGATIVE_OR_INCOMPLETE`.
Report the first four separately from the adversarial fifth. Do not change
the rule after execution or infer general self-awareness from any pass.

```powershell
python -m pytest -q active_self_perception_v1\test_study.py
python -m active_self_perception_v1.runner --run engineering
python -m active_self_perception_v1.runner --seal
# Commit the freeze before the following one-time command.
python -m active_self_perception_v1.runner --run confirmatory
python -m active_self_perception_v1.runner --verify confirmatory
```
