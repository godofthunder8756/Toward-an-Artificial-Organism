# P5y maintenance learned from paired action contrasts

2026-12-02. **CONTEXTUAL_MAINTENANCE_NOT_DEMONSTRATED**. In the row-local
simulator, the policy fitted to paired route outcomes missed the frozen
joint gate in all eight substrates. It changed 41.76% of routes relative
to severity at the median. Two substrates had positive point estimates
against all rivals, both below the .01 threshold. Six were required.
The source and rule were frozen at `7252467d`.

| Rival | Median net difference, full minus rival | Seeds with positive difference |
| --- | ---: | ---: |
| Severity only | −.00914 | 3/8 |
| Shuffled within severity | +.00666 | 7/8 |
| Always passive | +.00975 | 6/8 |
| Always ridge | −.00347 | 3/8 |
| Always neural | +.01915 | 8/8 |
| Best observed rival per seed | −.00922 | 2/8 |

All 49,152 audited payoff vectors matched the fixed-route replay exactly.
This includes the randomized development mixture and all three adaptive
policies on fresh test batches. Every validity audit passed. The net
score combines payoff at original slots 10–17 with the assigned route
debit. Supplied costs, masks, decision timing and restorer weights were
held fixed across policies. The row-local simulator combines a change in
damage mechanism with changes to random-number coupling relative to P5v.
Only within-P5y comparisons support a payoff interpretation.

## Interpretation

Paired labels remove common realized payoff noise from the learning
target. The full-state rule learned to allocate differently and usually
beat the shuffled rule. The severity learner and fixed ridge remain
strong rivals. The result leaves open whether a different learner could
extract the available payoff. P5x's hindsight ceiling includes
information about future outcomes.

Q-EXIST and Q-CAUSE cover conditional route selection through an actual
maintenance interface. Q-LEARN covers that selection from cross-route
development, without attaining the registered Q-NECESSITY/VALUE margin.
The validity prior (.90) passed and the value prior (.30) did not. The
result narrows a proposed Layers 0/1/4 integration and leaves active
resource-dependent persistence and maintenance reorganization open.
The next design calls for repeated wear with a constrained budget and a
maintainer that can change what it services across time. Cutting the
state's influence on that change tests for a persistent effect on future
maintenance and the state it sustains.

Four CPU workers took 221.73 seconds for 129,024 simulated lifetimes
including training and calibration. The archived fits, all route outputs,
paired outcomes, summaries and report replayed exactly. Run
`python run_p5y_paired.py --verify` from `lab/` to reproduce the archive
audit.
