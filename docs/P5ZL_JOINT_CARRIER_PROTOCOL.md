# P5zl jointly acquired carrier and upkeep routing

Test whether a carrier trained under active wear can organize its own
maintenance more effectively than a frozen carrier or learned static
wiring. Keep the original inputs, original readouts, two upkeep
intervals and the six contacts per interval. The first interval
spreads 16 ticks over four locations across the existing updates.
The second applies 16 ticks in the learned functional basis from
P5zj for all regimes. Reuse the acquired P5s recurrent cell at
initialization. The readout weights remain frozen.

Use the P5r development tapes. Jointly learn contact routing on the
two decision-labelled suffixes while preserving the intact teacher's
outputs. The six-contact mask is a hard top-six forward decision.
Backpropagate via the gradient of a sigmoid centered at the detached
sixth logit, with temperature .5. In all regimes both routers are
24-by-24 linear layers with shared initialization for a substrate.
The selectors are evaluated from the carrier before each interval.
Epochs 24, batch size 192, AdamW learning rate .0015, weight decay .01,
gradient norm at most 1. No held-out fitting or selection.

For each readout, subtract the actual decision threshold and divide
by the intact development standard deviation with a .1 floor.
Use binary cross entropy with the soft target given by the
intact sigmoid at that scale. Add .25 smooth L1 between scaled logits.
Weight repair .5 and each conditional report output .25. Add .01
times MSE of the intermediate carrier relative to the intact teacher
at the same step. The intermediate teacher is computed offline and
has no path to the running carrier or its routers. Wear uses the
closed form of repeated .75 decay. An energized coordinate retains
its current value over a tranche. Each paid interval has 96 writes.

| Regime | Trainable recurrent carrier | Router input |
| --- | --- | --- |
| COUPLED | Yes | Current carrier |
| FROZEN | No | Current carrier |
| STATIC | Yes | Same zero vector for every life |

All regimes receive the same observations, number of training passes,
head targets and physical budget. Evaluate fresh intact trajectories
at tags 82500–82507. Repeat the exact matched-context rollout and
record COUPLED through a late power halt, early routing-input yoke,
and second-map rescue. Use nothing besides the current carrier on
unintervened trials. Fix repair context for the reported choice audit
as in P5za. For the halt spend no late writes, with the same late wear.
Require sufficient gain in joint agreement of COUPLED over both FROZEN
and STATIC, at least .01 in six substrates. Require .01 joint and
.005 gains in each individual decision over late halt in at least six
for separate active-dependence credit. Also apply P5za's full
recurring-cycle gate. Priors .9 for validity, .5 for relative joint
gain, .65 for active dependence and .35 for recurrence. No actual
task payoff is inferred in this phase.

| Admission | Answer |
| --- | --- |
| Q1 | Test whether endogenous organization adds value when the representation must be learned under wear. |
| Q2 | Can the carrier and routing acquire a mutually useful arrangement at the existing resource limit? |
| Q3 | The separate acquisition, active dependence and recurrence gates may each fail. |
| Q4 | A frozen representation and a trainable carrier with the same static work and supervision. |
| Q5 | Frozen-carrier coordinate and basis learning improved some retention while missing the complete recurrence criterion. |
| Q6 | Deploy the learned pair, verifying both actual decisions and causal map interventions. |
| Q7 | Revise the objective or state organization with the static-work alternative retained. |
| Q8 | Original carrier parameters, two new scored selectors, frozen readouts and deterministic wear. |
| Q9 | Engineering discovery. |
| Q10 | Distillation of two prior decisions, with supplied maintenance capacity and timing. |
| Q11 | Co-acquire a Layers 3/4 carrier under Layer 0 maintenance. |
| Q12 | Six contacts, upkeep timing, observation and task teachers remain supplied. |
| Q13 | Distinguishes learning to use state for contact choice from generic adaptation under wear. |

Q-EXIST and Q-CAUSE use the paid hard mask and the interventions.
Q-LEARN uses common supervision. Q-NECESSITY/VALUE compares the static
and frozen alternatives. All variables are simulated.
