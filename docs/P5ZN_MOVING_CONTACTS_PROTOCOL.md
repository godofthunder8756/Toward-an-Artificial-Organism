# P5zn maintenance with changing usable contacts

Test whether state-dependent routing adds value when contact
availability changes between two maintenance intervals. Retain the
P5zl carrier initialization, frozen readouts, late functional basis,
distributed first interval and 96 writes per powered interval.
Before each interval a new uniform subset of 12 of 24 contacts is
usable. Selection must energize exactly six usable contacts. The
second selector can read the preceding as well as the current
availability mask. The first selector sees only current availability,
with an empty previous mask. The masks convey address feasibility
and no ground truth about either decision.

| Regime | Inputs to its selector before the hard feasibility mask |
| --- | --- |
| STATE | Current carrier, current usability, previous usability |
| AVAILABLE | Zero carrier, current usability, previous usability |
| PRIORITY | Three zero blocks |

Train all three recurrent carriers and two linear selector heads
from the same P5r development tapes. All selectors have identical
72-to-24 dimensions and initialization per substrate. Availability
affects the hard top-six selection in every arm, including PRIORITY.
Use stable address order to resolve tied scores. Use the straight-through
gradient, 24 epochs, batch size 192 and P5zl's readout distillation,
anchor loss and optimizer. Draw fresh input masks each
minibatch using fixed paired random streams shared across regimes.
The design uses uniform random subsets at the two intervals, with
independent draws, no dependence on observation or desired action.

Evaluate with the same sensors, budget and availability tape on fresh
matched observation trajectories from world tags 82600–82607.
The primary test uses 12 contacts available per interval. A separately
reported capacity shift offers nine contacts at each interval. It
uses independently seeded tape families and no retraining.
For STATE intervene on the first selector's carrier input by replacing
it with an intact within-batch donor. Keep the recipient's actual state
and mask. On those same changed histories restore the second map
from the matched ordinary life in the RESCUE condition. Both use the
recipient's same late mask. HALT keeps the ordinary first interval
and late wear with zero late work.

Require an absolute .01 gain in joint intact decision agreement over
both AVAILABLE and PRIORITY in six of eight substrates at 12 usable.
Score the same gate descriptively under nine usable. Require .01 joint
and .005 per-consumer improvement over the late power halt in six.
Apply P5za's recurrent gate using the YOKE and RESCUE pair.
All outputs require legal mask choices, matched work, identical
recipient state before the second override, and exact intervention
replay. Report performance together with installed topology changes.
Expected probabilities are .90 for validity, .45 for primary relative
agreement, .65 for late active dependence and .30 for recurrence.
This test holds observations fixed. Live task payoff requires
separate deployment on fresh trajectories.

| Admission | Answer |
| --- | --- |
| Q1 | Test an endogenous contribution to repeated maintenance under changing feasibility. |
| Q2 | Does carrier-dependent reconfiguration add agreement above constrained static or availability-based choices? |
| Q3 | The fit, feasibility, relative retention and causal recurrence gates can each fail. |
| Q4 | Acquired static priorities and an acquired availability-only controller, both using the exact same constraints, data and budget. |
| Q5 | P5zl's static competitor kept pace with state-based routing in an always-available bank. |
| Q6 | Test the new organization in the live closed loop and against matched late power halt. |
| Q7 | Locate whether adaptation lies in the masks, current state, or recurrent content processing. |
| Q8 | Original recurrent carrier, two selectors and paired finite contact constraints. |
| Q9 | Engineering discovery. |
| Q10 | Decision distillation in eight inherited substrates with supplied mask signals. |
| Q11 | Layers 0/3/4 repeated within-lifetime regulation. |
| Q12 | Contact failure process, resources, roles and readouts remain supplied. |
| Q13 | Separates selecting substitutes for unavailable contacts from using current represented content. |

Q-EXIST uses the legal moving contact assignments; Q-LEARN uses
matched development; Q-CAUSE alters only the input or installed map;
Q-NECESSITY/VALUE compares retention against both controls.
All parameters, faults and behaviors are simulated.
