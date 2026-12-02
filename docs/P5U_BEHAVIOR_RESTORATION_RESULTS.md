# P5u maintenance trained to preserve two decisions

2026-12-02. **FUNCTIONAL_RESTORATION_NOT_ESTABLISHED**. All eight substrates
had measurable damage room, and zero met the joint recovery and
superiority margin. The design at `669156c4` was committed before
functional training and before fresh test trajectories.

| Measure | Substrate median |
| --- | ---: |
| Intact payoff advantage over partial erasure | +.06380 |
| Functional restorer gain over passive erasure after debit | +.02622 |
| Functional restorer gain over reconstruction after debit | −.00260 |
| Functional restorer erased-coordinate MSE | .03196 |
| Reconstruction-only erased-coordinate MSE | .01556 |

The behavior-trained restorer learned from frozen downstream readouts and
recorded suffix inputs during development. At runtime it received only
the surviving live coordinates and erasure mask. Both restorer families
used the same topology and paid .02 per lifetime. The joint result
retains the original .02 damage and recovery margins and .01 margin
against reconstruction. It does not equate a positive point estimate
with useful distinctive recovery.

A post hoc matched-input replay supplies the same intact observed suffix
to states restored by each arm. The functional restorer slightly improves
report-logit MSE (.01775 versus .01893), but worsens repair-advantage MSE
(.00200 versus .00162) and repair-choice agreement (97.33% versus 97.53%).
That replay isolates the teacher measurement. The live payoff result
includes environment and policy consequences. The replay does not show
that both teacher targets improved, and the live experiment gives no
evidence the new objective is a better upkeep rule. The full audit is in
`lab/p5u_functional/discovery/readout_audit.json`.

The next maintenance experiment should distinguish restoration's value
from its imitation accuracy. Randomize actual restoration availability
across damage doses and costs during development, and train a controller
to select passive carry, simple correction or neural restoration based on
the expected task benefit of each. A repair-rate-matched rival and a simple
damage-based rule separate useful allocation from automatic restoration.
This would test control of the maintainer itself, rather than repeat a
fixed restoration trigger. Even then, active constitution of the
maintenance machinery and the ACO conjunction need separate evidence.

Validity (.95 prior) and damage room (.70) passed. Joint value (.35) did
not pass. Four CPU workers took 94.58s. All 40 arms replayed their
restoration outputs and report exactly. Nine related tests passed.
Artifacts are at `lab/p5u_functional/discovery/`. Replay from `lab/`
using `python run_p5u_functional.py --verify`. Simulated variables only.
