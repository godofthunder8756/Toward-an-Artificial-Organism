# P5p learned repeated repair of the acquired agent's memory

2026-12-02. **LEARNED_CHOICE_WITHOUT_CREDITED_VALUE** under the frozen
strongest-rival rule. The design was committed at `6b4dcf47` before
collection. All eight substrates passed the choice-use gate. Five passed
the required margin over their strongest rival, below the six required.
The full-history learner had a positive point estimate against every
tested rival in every substrate.

## Values

Paired payoff differences, then median across eight substrates.
The objective is total task payoff over 18 scheduled opportunities,
including all opportunities canceled by the three optional repairs.

| Comparator | Full-history payoff gain | Positive substrates |
| --- | ---: | ---: |
| Post-repair-only GRU learner | +.06836 | 8/8 |
| Full-history linear learner | +.09489 | 8/8 |
| Random at calibrated stage repair rates | +.82194 | 8/8 |
| Always repair at each opportunity | +.44450 | 8/8 |
| Never repair at an optional opportunity | +1.46875 | 8/8 |
| Strongest realized rival per substrate | +.05339 | 8/8 |

The median full-history payoff was 6.22575. The strongest rival was the
suffix learner in five substrates and the full-history linear learner in
three. The median paired-batch standard errors were .02785 against suffix,
.02356 against linear, and .03239 against random. The effect estimates
from this discovery sample have no confirmatory inference attached.

Replacing the learned action preference on the identical reaching history
changed a median 49.34% of decisions. Test repair rates for the full-history
learner had stage medians of 45.52%, 53.21% and 55.27%. The worst gap to
the independent random rule in any substrate and stage was 5.37 percentage
points, within the declared ten-point tolerance. Full-minus-suffix median
gains by six-slot block were +.03792, +.00846 and +.01595. These stage
contrasts are descriptive. A repair can alter the observations and wear
at later decisions, so they are whole-policy contrasts at different
times rather than isolated treatment effects.

## What the learner acquired

P5o supplied an error-risk threshold. P5p instead fits two payoff outputs
from randomized repair or deferral. Each training example supervises
only the action that occurred. At test the learner chooses the action
with the higher predicted six-opportunity payoff. It therefore has a
route to learning action benefit including the lost trial. The eight
actual base agents stay frozen, and the supplied interface carries the
learned preference to their existing repair action.

The useful behavior survives three optional decisions and new test
trajectories with the chosen action affecting subsequent evidence.
Recurrent full-history input produced higher point estimates than both
matched learners across all eight substrates. The gains over the strongest
rival exceeded .04 in only five. The exact architecture claim remains
open under the registered rule. In particular, point estimates do not
show that simpler statistical learners cannot perform the same role.

## Layer interpretation

P5p adds a learned connection from integrity evidence about Layer 0
memory, through the Layer 4 monitor, back to Layer 1 regulation. Using
evidence across repair and acting repeatedly is a functional precursor
to the Layer 5 hypothesis. The base monitor, probe readout, action
opportunities and learning environment remain supplied parts of the
assembly. This experiment neither requires a new model of content
modules or workspace nor addresses the Layer 6 phenomenal boundary.

Q-EXIST concerns the assembled repair path. Q-LEARN concerns an offline
action-value decision rule trained from actual outcomes. Q-CAUSE is
bounded to the supplied preference-to-action interface and its effect
on choices. Q-VALUE shows gains against the weaker controls and misses
the required margin prevalence against the strongest rival. The user-facing
scientific result is learned, useful repair targeting within these
conditions alongside unresolved architectural distinctiveness.

## Against expectations and limits

Validity (.90 prior) and choice use (.85) passed. Joint value (.35) missed
the threshold by one substrate. Retain the eight fixed substrates and
the original .04 margin. The training target estimates six-opportunity
payoff under randomized neighbors and prior actions. At evaluation a
learned policy acts for the whole donor batch. Donor exchanges can change
others' trajectories, and conditional payoff outputs are not oracle
counterfactuals. The held-out policy rollouts measure the resulting system.

The next discriminator is whether the history advantage holds on
independent substrates with repair rates controlled across the learned
rivals. The random control approximately matches the full learner's rates,
while the suffix and linear rules choose their own rates. A future
intervention that specifically cuts across-repair history at the same
interface can further separate history use from general preference
sensitivity. An additional consumer of the same acquired evidence would
address a separate shared-access question.

## Verification

Four CPU workers collected 204,800 simulated lifetimes, including training,
rate calibration, and six test policies. The run took 460.23 seconds.
Sixteen focused tests passed. Raw traces verify identical early histories
across arms and one zero-payoff canceled opportunity per optional repair.
Source and historical input hashes passed verification. All 64 saved traces
reproduced their decisions and summaries exactly, and the report reproduced
byte for byte. The artifact directory is
`lab/p5p_control/discovery/`. Replay using
`python run_p5p_control.py --verify` from `lab/`.

This study concerns simulated variables and fixed finite task episodes.
Operator control remains outside the world and objective.
