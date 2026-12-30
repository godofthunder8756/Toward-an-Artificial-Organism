---
title: "The port mirror: Can ACI tell that its own way of seeing changed?"
description: "Exploratory F5 intervention study of internal trust, sensor routing, and the limits of inferring a self from successful control."
---

## The missing distinction

An organism moves and predicts how the view will change. Now let it stay still
and change which evidence it trusts. Can it predict how **that** will change
the view? Can it tell the difference between revising its interpretation and
receiving different evidence?

Call the proposed capacity *cognitive reafference*: predicting the consequences
of one's own internal updates, as distinct from predicting the consequences
of movement. The new result here is a specific ambiguity in ACI and a way to
expose it. The observer that conducts the test is outside the organism.

This is exploratory work on the 16 already known F5 seeds at `ceca6959`.
It is neither a prospective study nor independent replication. The
[Phase 12A verdict](./PHASE12A_PREDICTIVE_FIELD_DOSSIER_v1.md) stays negative.
No new ecology, certification, affective mechanism or consciousness claim.

## A wrong weight can still point the right way

The [F5 generator](./embodied_predictive_field_v1/ecologies.py) changes
nutrient supply after step 400, suppresses the target cue for 401 through 426,
then switches the corrupted channel at **503**. The target polarity and supply
also change at 503. All spatial cue gradients are zero through 620. Precision
can affect learning and update costs in that prefix, but not cue steering
directly. After 620 it affects both.

Reconstruction matched all 16 archived fork precision pairs and signed target
weights exactly. At steps 400, 426, 450, 502, 503, 530, 560 and 620, the
initially corrupted port had greater catalyst-weighted precision in respectively
0, 7, 16, 16, 16, 4, 0 and 0 cases. So seven shifts in preference were already
visible **before the target cue returned**. At 503, all 16 favored what had
just become the clean port. By 560, all favored the newly corrupted port.
One persistent physical-channel preference cannot explain this sequence.

The [motor readout](./embodied_predictive_field_v1/organism.py) swaps the
positive and negative gradient poles on the corrupted channel and scales
them by 2.2. A reversed learned sign and reversed poles can compensate.
For each reconstructed state, we ran step 621 twice, exchanging only the two
target plume positions in the second copy. We measured original minus exchanged
vertical cortical polarization, weighted by the parent catalyst distribution
and oriented toward the safe branch.

* All 16 signed target weights were negative. Yet the target exchange contrast
  favored the original geometry in 16/16, median `+0.02891`.
* Swapping only the two precision fields in the parent reversed this result:
  0/16 positive, median `-0.01297`.
* With all cues present versus zero uniform cues, only 9/16 original contrasts
  were positive. The original full trials passed 0/16.

This measures one step of polarization, not displacement or survival. Exchanging
the target also changes nonlinear and mixed features. The result narrows the
earlier diagnosis: wrong sign and high trust in a corrupted channel do not
establish wrong-way steering. Feedback lock-in remains plausible. Distractor
responses, steering gain, subsequent learning and loss of enclosure remain
live explanations. Correcting trust alone can initially make this contrast worse.

## Constructing two indistinguishable histories

At the same fork, create two continuations:

1. Swap the two internal precision fields once, retaining the sensor routing.
2. Keep precision intact, but exchange which port carries the distorted signal
   on every subsequent step.

Let `P` exchange the precision fields, `Q` exchange both sensor streams, and
`F` denote one full predictive step. In exact arithmetic,
`F(Px, Qu) = P F(x, u)`. Both weighted sums are invariant under simultaneous
exchange. The two error updates exchange places, and the sum of their absolute
costs is invariant. Transport treats the two precision fields alike. Since
`P` and `Q` are involutions, `F(Px, u) = P F(x, Qu)`, and the relation repeats.

Across steps 621 through 653 the largest absolute difference over all state
entries after aligning the two precision fields was `3.11e-15`. The passive
motor history, chemistry and shared weights therefore provide no reliable
way to identify which change occurred. Adding more memory of the **same
invariant observations** cannot break this symmetry. Named precision fields
or raw named channels are not invariant. The claim is about restricted
observations, not everything the organism could access. It concerns a
sensor interface, not arbitrary environmental reversals.

## Ask how the answer would change

The port mirror briefly shifts trust in a known direction and measures the
resulting change in the `px, py` fields. At every site it moves a fraction
of `min(1 - destination, source - 0.02)` between the two precision fields.
This preserves their sum and bounds. It does **not** pay for experimental
writes, reference storage or decoding. The simulator still charges its usual
endogenous updates. This is an externally imposed measurement, not a new
metabolically self-supported faculty.

### What the idealized test missed

First measure `D = motor(+10%) - motor(-10%)` on copies of the unswapped
fork. Compare it by cosine with the corresponding two-copy measurement on
each twin. Positive means the interface stayed fixed. Swapping the port
addresses negates the perturbation, so the twin responses are opposite by
construction. What matters is whether comparison to an earlier reference
still works as the scene changes.

* With reference age 0, 1, 5, 16 and 32 steps, correct source calls were
  32, 32, 32, 18 and 6 out of 32. A stale reference became misleading.
* Using that cloned reference but four consecutive test pulses in each of
  two orders, sham and 10% each scored 32/64. At 60% the score was 64/64.
  We selected 60% for the next exploration after seeing this result.

### One live trajectory per condition

The observer no longer reads alternative copies. On steps 621 through 624
apply `+ - - +` or its inverse, recording the signed sum of the resulting
motor fields. The signs cancel constant and linear drift. Apply neither
swap, either swap, or both before step 625. Run a second, independently
ordered train on 625 through 628. A negative dot product between the two
records predicts an interface exchange. No signal means abstain.

For a prospective choice at 629, select the positive port if the dot product
is positive and the negative port otherwise. The scorer alone runs both 30%
alternatives. Success means picking the action with higher projection onto
the first record. This target tests response prediction, not a preference or
viability benefit. We repeated the panel with post-fork pole gain 1 instead
of 2.2, retaining the distorted cue values and pole exchange.

| Observer or outcome                 | Original gain | Equal gain |
|-------------------------------------|---------------|------------|
| Full field detects interface change | 256/256       | 248/256    |
| Pooled x and y detect it            | 248/256       | 240/256    |
| Pooled y alone detects it           | 224/256       | 218/256    |
| Full field chooses better pulse     | 256/256       | 246/256    |
| Pooled x and y choose better pulse  | 248/256       | 246/256    |
| Always choose positive              | 128/256       | 128/256    |

These are **16 seeds**, not 256 independent replications per gain. Each seed
contributes four order pairs times four swap conditions. All eight equal-gain
field detection errors came from seed 26125. Choice errors came from 26124
and 26125. The two-number reduction tied the field for equal-gain choice.

Crucially, the field sign detects the **interface**, not the internal swap
(128/256 for the latter at each gain). Under the artificial restriction that
exactly one swap occurred, detecting one implies the other. Removing that
restriction exposes the difference. A single bit recording which named
precision field had the larger sum before versus immediately after the event
detected the internal swap in 256/256 at each gain. An observer with access
to raw port gradients could also exploit their unequal norms at gain 2.2.
No elaborate self-model is necessary for those tasks.

## The experiment worth building next

Give the organism a short-lived, locally paid prediction of the sensory
consequences of **its own proposed learning update**. Keep the usual world
prediction separate. If `f` is a readout, `w` the old model, `d` its proposed
update and `x` the current evidence, the proposed internal receipt is
`f(w+d, x) - f(w, x)`. Compare the realized change against it. For a nonlinear
readout also measure the interaction by crossing old and new evidence with
old and new weights. Do not force that interaction into either source.

The harder test is to dissociate three things usually called "mine":

1. What I can control. A decoy follows the same actions as the body.
2. What changes how I perceive. Exchange sensor mappings, internal updates,
   both or neither, without revealing event times. Include partial changes
   and cases in which no observation can resolve the cause.
3. What sustains my ability to perceive. Independently route the cost of
   updating and the return from maintenance. A controllable decoy need not
   restore the observer's capacity for a subsequent update. First verify
   that the resource limit actually binds in this regime.

Require a choice **before feedback** between recalibrating a sensor,
revising a world association, or spending nothing. Forecast consequences
for another task as well as the immediate motor signal. If either repair
works equally well, the experiment has not made attribution matter.
Divert the internal receipt while preserving its cost, then restore the
correct receipt. Counterbalance addresses, include a probe that moves with
the swapped ports, and score abstention on symmetric trials.

Compare against named-port bits, pooled responses, ordinary adaptive filters,
separate predictors and a matched passive learner. Use fresh families and
seeds, a prospective two-commit freeze, and paired seed-level scoring. Reject
the need for a richer self-model if a simpler observer transfers equally well.
This extends [P7y active repair diagnosis](./docs/P7Y_ACTIVE_REPAIR_DIAGNOSIS_PROTOCOL.md)
from probing an actuator to probing the interpretation of evidence itself.

For sentience research, the distinction is between registering a deficit
and predicting how that deficit changes **one's own future abilities**.
Test this with benign resource redistribution, without increasing distress.
For consciousness research, ask whether the same inferred cause can guide
independent learning, maintenance and action decisions, and whether selective
interruption dissociates them. Even that would establish functional access,
not felt experience. Neither capacity was demonstrated here.

Related work: [Moore on agency and attribution](https://doi.org/10.3389/fpsyg.2016.01272),
[Seth, Suzuki and Critchley on interoceptive prediction](https://doi.org/10.3389/fpsyg.2011.00395),
and [Butlin et al. on theory-derived indicators](https://arxiv.org/abs/2308.08708).
The proposed test is specific to ACI, not a claim of priority for active
sensing, forward models or causal inference.

## Reproduction

Run from the repository root. The [probe](./lab/aci_port_mirror.py) checks
the original manifest and prints JSON to stdout without writing the archive.
The [records](./lab/aci_port_mirror_results.json) contain scalar contrasts,
not complete field dumps. The [tests](./lab/test_aci_port_mirror.py) check
the intervention, symmetry and recorded sign counts.

```powershell
python -m lab.aci_port_mirror
python -m pytest -q lab\test_aci_port_mirror.py
```

The [charter](./PRECAUTIONARY_ETHICS_CHARTER_v3.md) remains in force.
The runs are bounded software calculations with no physical deployment,
open-ended goals or claim of subjective experience.
