---
title: "What should change when a mistake becomes expensive?"
description: "Fixed forecasts, feedback-based decisions, native movement transfer and the limits of checking confident predictions in the known F5 archive."
---

## Finding

The same map supported different actions when the price of an error changed.
An ordinary linear rule nearly matched the controller that estimated reliability
and cost separately. Testing a confident prediction helped mainly when the
map could be badly wrong. **Removing random wiring reversed the average
benefit of that check.** The experiments separate functional roles, not
necessary architectural modules.

This is exploratory follow-through on [local revision](./ACI_LOCAL_REVISION_DISCOVERY_v1.md).
All F5 data were already known. We inspected distributions before constructing
the tasks. Native transfer, verification and tie analysis followed inspection
of the preceding results. There are no prospective claims or new ecological
families. The [charter](./PRECAUTIONARY_ETHICS_CHARTER_v3.md) remains in force.

## 1. Fixed evidence, changing stakes

We used the signed graded map without changing its predictions. The controller
can commit to the predicted route or reserve the correction. A correct choice
earns one point, an error loses 1, 2, 4 or 8 points depending on context,
and reserve earns zero. A zero forecast always reserves. These are supplied
score units, not pleasure, distress or an endogenous preference.

The [feedback study](./lab/aci_stakes.py) uses known seeds 26116 through
26123 for calibration and 26124 through 26131 for evaluation. We retained
the earlier eligibility exclusions. There were 87 calibration and 89
evaluation cases, each a combination of seed, starting geometry and wiring.
Sites and counterfactual cases are not independent replications.

* Calibration forced one commitment at each of 5,049 nonzero sites. For
  confidence band `b = floor(4 * abs(forecast))`, cycle through three
  context IDs, omitting `b mod 4`. No action received its forgone outcome.
* The estimator received only band, context ID and realized score. It
  estimated reliability from positive-score frequency, and cost from
  negative-score magnitude. One loss already reveals the exact cost in
  this deterministic design. Feedback therefore conveys correctness; this
  is not unsupervised learning or autonomous discovery of the objective.
* Evaluation crossed the same 5,236 sites with all contexts, including
  43 zero forecasts. Calibration and evaluation sites came from different
  seeds. Changing context never changed the map. The wiring type, seed,
  site and outcome were not inputs to the decision. We also reversed the
  meaning of the four IDs, recalibrating from scratch.

Estimated success by increasing band was 48.7%, 56.5%, 62.5%, 71.2% and
86.8%. Even the largest magnitude was not certainty. Commit when estimated
success exceeds `cost / (1 + cost)`. The learned rule committed at 5,019,
4,489, 4,003 and zero sites as the penalty increased. It reproduced the
explicit-cost decisions at both ID assignments.

| Rule                                        | Original IDs | Reversed IDs |
|---------------------------------------------|--------------|--------------|
| Reserve                                     | 0            | 0            |
| Commit whenever nonzero                      | 1,886        | 1,886        |
| Raw magnitude as probability `(1 + abs)/2`  | 4,883        | 4,883        |
| Calibrated bands and explicit cost          | 6,735        | 6,735        |
| Calibrated bands and learned cost           | 6,735        | 6,735        |
| One bit: saturated versus other             | 6,571        | 6,571        |
| One pooled reliability                      | 5,416        | 5,416        |
| Direct table, context mean for missing cell | 6,388        | 6,430        |
| Linear return vs. band for each context     | 6,727        | 6,699        |
| Replace cost memory with the mean           | 4,992        | 4,992        |
| Exchange the learned cost addresses         | 194          | 194          |

These are summed points, not pass counts. On the omitted band-context
pairings alone the learned rule scored 2,843 and 266 in the respective
panels. The one-bit comparator scored 2,835 and 266. The two subsets put
different prices on different bands. The original pairing alone would
be a weak test: mean-cost replacement also scored 2,843 there. The tiny
overall margin over a linear rule is evidence against requiring an
elaborate metacognitive explanation for this task.

## 2. Transfer to the native motor calculation

The [transfer study](./lab/aci_stakes_transfer.py) rebuilt the original
F5 prefixes, charged the original three probes again in the reconstructed
branches, and applied only the original-ID decisions at the unmeasured
locations. The runner checked the fork, readings, charges, earlier source
hashes and historical decisions. This is a constructed intervention in the
step-781 calculation, not the native cause of the Phase 12A failure.

At each eligible site let `a` be the smaller of one tenth of the existing
efference gain and the locally affordable bound `S / (18 * 0.015)`.
All arms debit `9 * 0.015 * a` from precursor into waste, even on reserve.
Relative to the intact reference with the same debit, reserve leaves a
gain deficit `a`, a correct intervention of strength `d` leaves `a*(1-d)`,
and an error leaves `a*(1+cost*d)`. This holds work allocation fixed while
changing the effect of misrouting. It does not measure the value of saving
unspent precursor. The native solver then computes movement and transport.

We compared the linear-payoff decision with a second objective, expected
squared local gain error. For success probability `p` and penalty `k`,
minimizing `p*(1-d)^2 + (1-p)*(1+k*d)^2` gives a continuous strength
`max(0, (p-k*(1-p))/(p+k*k*(1-p)))`. If only zero and one are allowed, the
squared-error rule commits above `1-1/(1+k)^2`. Neither sees native outcomes
before acting. The learned probabilities and costs remain the same.

| Policy                | Gain error | Motor error | Catalyst error |
|-----------------------|------------|-------------|----------------|
| Reserve               | 1.000      | 1.000       | 1.000          |
| Always commit         | 1.714      | 0.811       | 0.734          |
| Raw confidence        | 1.487      | 0.701       | 0.640          |
| Learned binary        | 1.009      | 0.637       | 0.605          |
| Linear return         | 1.013      | 0.638       | 0.606          |
| Binary squared-error  | 0.923      | 0.858       | 0.852          |
| Graded squared-error  | 0.886      | 0.820       | 0.808          |
| One-bit graded        | 0.888      | 0.824       | 0.812          |
| Pooled graded         | 0.916      | 0.870       | 0.859          |

Entries are means over 356 case-context combinations of field error norms
relative to reserve. Lower is better. Gain error is measured before the
step. Motor and catalyst errors are coupled next-step consequences, not
independent capabilities. Grading reduced gain error but **worsened motor
error against learned binary in all eight seed averages**. A better local
estimate need not give better control. On mosaic wiring, learned binary
and graded both lost to reserve (1.445 and 1.091).

## 3. Four extra readings to decide whether to trust the map

The [challenge study](./lab/aci_stakes_check.py) selected four nonzero
forecasts by highest magnitude, lowest magnitude, or spatial spread starting
at a highest-magnitude site. Each rule sees only its own four paid readings.
Two or more mismatches, or an absent reading, veto all remaining commitments.
All sampled signs were present. We measured the union of requested sites
once and masked unused readings. All arms, including unchecked, pay identical
sitewise charges within each case. Each gets at most four readings, but the
union costs more than four readings alone. This is a matched-information
comparison, not a positive net return after paying only for selected probes.

All union sites were excluded from action and scoring for every rule,
leaving 4,539 sites. The high and low rules selected identical sites in
68/89 cases due to ties. Each case has two possible outcomes per stake:
execute the previously chosen actions or reserve. The archive stores both,
plus the evidence and veto decision for each rule.

| Check     | Vetoes | Mosaic vetoes | Mean motor error | Mosaic error |
|-----------|--------|---------------|------------------|--------------|
| None      | 0/89   | 0/12          | 0.647            | 1.446        |
| High      | 12/89  | 9/12          | 0.616            | 1.150        |
| Low       | 26/89  | 10/12         | 0.632            | 1.134        |
| Spread    | 21/89  | 9/12          | 0.623            | 1.127        |

High-confidence checks improved seven case averages and worsened five,
leaving 77 unchanged. Across the 77 non-mosaic cases the high rule
increased mean motor error at each active penalty: 0.242 to 0.266, 0.350
to 0.366 and 0.496 to 0.498. At penalty eight all learned decisions
already reserved. The apparent overall benefit depends on the mix of
wiring failures. No check reliably detected arbitrary changes.

## 4. Exact tie and mixture analysis

The [retrospective calculation](./lab/aci_stakes_ties.py) excludes each
scored site before selecting four other nonzero sites. It calculates the
probability of at least two wrong predictions over all equally ranked
subsets, using the hypergeometric distribution at the cutoff. Random
selection treats every candidate as tied. This uses archived route truth
as ideal probe responses for analysis. It is a leave-one-site-out score
expectation, not a single realizable shared four-probe action, a paid
simulation, or an independent test set.

| Strategy     | All expected points | Excluding mosaics |
|--------------|---------------------|-------------------|
| Unchecked    | 6,735.0             | 7,951.0           |
| High         | 7,514.6             | 7,853.3           |
| Low          | 7,116.1             | 7,450.8           |
| Random       | 7,369.4             | 7,704.5           |

High beat random in each of eight seed aggregates, but it did not beat
unchecked without mosaics. Relative to unchecked, mean high-rule benefit
per case was -1.268 points without mosaics and +73.101 with them. Holding
those two observed mixtures fixed and ignoring probe costs, the linear
mixture crosses zero near 1.7% mosaic cases. That is a sensitivity
calculation on these records, not a prevalence estimate or a deployment
threshold. At the lowest penalty, high checks lost 116.9 points overall.

## Architectural interpretation and stopping boundary

The demonstrated decomposition is a retained forecast, a learned mapping
from context to error cost, a decision rule and an optional validity check.
The controller could change its action without rewriting its forecast
because we enforced that separation. A cheap linear rival nearly recovered
the same behavior. The payoff law, feedback format, possible actions and
four-probe veto rule were supplied. The learner and challenge policy were
external to the frozen organism. The simulation did not acquire its own
goals or experience the numerical penalty.

The known archive has now informed all four analyses. More tuning on
these same cases cannot turn them into an independent demonstration of
self-perception. No CG-10 or CG-11 certification, sentience inference
or phenomenal claim follows.

## Reproduction

The programs print JSON. The [cost records](./lab/aci_stakes_results.json.gz),
[transfer records](./lab/aci_stakes_transfer_results.json.gz),
[challenge records](./lab/aci_stakes_check_results.json.gz) and
[tie expectations](./lab/aci_stakes_ties_results.json) are separate from
historical results. The [checks](./lab/test_aci_stakes.py) recompute point
totals, verify exclusions, check the bounded quadratic solution and compare
tie arithmetic with exhaustive enumeration on a small example. All native
and challenge branches of seed 26124 replayed exactly in one worker.

```powershell
python -m lab.aci_stakes
python -m lab.aci_stakes_transfer
python -m lab.aci_stakes_check
python -m lab.aci_stakes_ties
python -m pytest -q lab\test_aci_stakes.py lab\test_aci_local_revision.py lab\test_aci_carried_map.py lab\test_aci_update_receipt.py lab\test_aci_port_mirror.py
```
