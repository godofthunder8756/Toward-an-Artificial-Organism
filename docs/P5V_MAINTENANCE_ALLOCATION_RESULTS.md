# P5v learned carrier maintenance allocation

2026-12-02. **CONTEXTUAL_MAINTENANCE_NOT_DEMONSTRATED**. The frozen design
(`7fd0ff65`) learned policies from randomized maintenance actions and actual
post-decision payoff. The scored return sums original slots 10–17 in
each lifetime and subtracts the route debit. The policy that could read
the surviving state and mask changed the selected route relative to the
severity rule in a median 57.16% of lives. It cleared the required net
payoff margin against all rivals in 0/8 substrates and fell short of the
best observed rival at every seed.

| Rival | Median net difference, full minus rival | Seeds with positive difference |
| --- | ---: | ---: |
| Severity only | −.00194 | 4/8 |
| Shuffled within severity | −.00812 | 2/8 |
| Always passive | +.03508 | 6/8 |
| Always ridge | −.01844 | 1/8 |
| Always neural | +.00082 | 5/8 |
| Best observed rival per seed | −.03545 | 0/8 |

The route effect is live and the development labels are randomized
outcomes. The learned state-based policy lacks a demonstrated benefit over a
count-only rule, frequency-matched random allocation or fixed ridge. The
restorers, tariffs and corruption mask were supplied. The comparison
addresses contextual selection (N3) for upkeep of a vulnerable carrier
(N1). It does not test a persistent resource budget or maintenance
reorganization (N5). Both restoration models retained their P5t weights.

## Individual outcome replay

An exploratory audit reconstructed each full-policy lifetime using the
fixed-policy run with that lifetime's selected route. The initial state
and mask match exactly, and the repair choice matches a median 99.90% of
the time. Total net payoff matches a median 74.61% of the time. The base
simulator samples donor states from contemporaneous lives, and donor
selection can advance the shared damage stream by different amounts when
policies diverge. These traces support comparisons between live batch
policies. They cannot identify individual counterfactuals by splicing
fixed-route payoffs. P5w isolates row-local damage and tests this directly.

The work is an engineering discovery. Q-EXIST was observed in decisions
that vary with surviving state or coordinate identity. Q-LEARN covered
acquisition from randomized actions, with no credited payoff improvement.
Q-CAUSE covered deployment to the live restorer. Q-NECESSITY remains open
against simpler routes and under other costs. A valid positive result would
motivate repeated upkeep decisions with a capacity constraint. The observed
miss shifts testing toward independent route contrasts and, separately,
repeated maintenance of the same live carrier.

The decision rule and controls were frozen prospectively. The results card
adds this interpretation and the exploratory audit after collection. The
P5v protocol did not enumerate all 13 admission questions or numeric prior
probabilities before collection. Collection took 155.02 seconds over four
CPU workers, with 104,448 simulated lifetimes including development and
calibration. All 64 traces replayed exact allocations, restoration, metrics
and report. Artifacts and audit are in `lab/p5v_allocation/discovery/`.
