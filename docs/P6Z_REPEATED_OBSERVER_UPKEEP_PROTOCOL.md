# P6z learn upkeep across three windows with replenishment

**Engineering discovery in a branching physical replay.**
The live P6t system learns a one-token early-or-late choice.
Test whether the inherited two-channel observer can acquire
a policy over three wear and access events with uncertain
replenishment. Apply the final calibration to archived live
readings, with the actual carrier, query and downstream
inputs fixed in that diagnostic.

Start with two independent measured sensor offsets as in P6s
and one upkeep token. At each window an independently worn
calibration is observed, together with its own two temporary
pre-lesion witness readings. A local repair replaces one
observed calibration component from its own witness.
Remeasuring replaces both while the port is open. Either costs
one token. Waiting retains the observed calibration. None of
the choices has access to its underlying physical offset.
Reference measurements exist as an action outcome, with a
known current port state and a noisy signal about the persistent
port condition. Before the second window add one token with
probability .65. The next action sees its current balance.
Charge unused tokens to dummy work at the end. Upkeep and
sensor slots are fixed and shared by all policies.

Draw the three port events conditional on one balanced physical
condition, with the same .20/.80 access probabilities as P6p.
Use matched lesion rate .40, incremental drift standard
deviation .12 and replenishment .65. Evaluate a shift with
access probabilities .10/.70, lesion rate .55, drift .18
and replenishment .50. Use independent sensor noise as in the
live calibration setup. The goal is accurate calibration
throughout the episode, with squared-error weights .15, .25
and .60 across the three windows.

Expand the complete feasible action tree for each development
world. Regress each action's conditional cost from held values,
their witness discrepancies, the current port bit and hint,
and token balance. Form backward expected costs using the
learned next-window estimates. The actor never gets a future
outcome as an input. Compare a one-window regressor with a
token penalty chosen on separate development draws, and a
policy that reserves one token for the last window. The
reserve policy uses the same one-window estimates for allowed
actions. Include an external exact hindsight tree search.
Fit on four draws from P6j development groups, tune the
greedy penalty on two distinct draws, and evaluate new draws
exposed to P6x's independent worlds under both access laws.

Require both .004 lower weighted calibration error than the
two prospective controls and .003 lower final error, in six
of eight substrates. Report balanced resource-use and policy
changes when the current balance is hidden from the learned
policy's inputs, while the actual allowance still constrains
every action. Apply the terminal calibration to the two
channels of each archived live P6x world with the footprint
and raw components fixed and the new simulated offset
substituted. Report late detector Brier and AUROC using the
same sensor-specific development fit for all policies. This
diagnostic does not run new carrier or world decisions.
Priors are .9 for feasible replay, .5 for timing improvement,
and .35 for effectiveness under shifted opportunities.

| Admission | Answer |
| --- | --- |
| Q1 | Extend upkeep of the future observer beyond a single scheduled action. |
| Q2 | Can acquired maintenance allocate scarce replenishing work over three windows and preserve useful later sensing? |
| Q3 | Fail the strongest prospective timing comparison or fail to reduce final error. |
| Q4 | Same state, physical transitions, feasible actions, budgets and future simulator draws. |
| Q5 | P6t learns one early-or-late choice and P6x retains a previous action in paid neural state. |
| Q6 | Run the acquired replenishing policy in streaming carrier windows and intervene on earlier action. |
| Q7 | Verify headroom and distinguish planning limits from insufficient future cues. |
| Q8 | Exact small branching model of the established observer, plus an archived live sensing assay. |
| Q9 | Engineering test of acquired temporally extended upkeep. |
| Q10 | Three-window physical replay with an inherited detector and supplied transition law. |
| Q11 | Maintenance state and resource history affect its own future evaluation before task data are repaired. |
| Q12 | State physics, local access, replenishment and cost labels remain supplied. |
| Q13 | Separates one-shot compensation from learned repeated preservation under changing amounts of work. |

Q-EXIST audits a complete feasible tree. Q-LEARN fits the
expected future upkeep effect. Q-CAUSE hides balance while
retaining the actual constraint. Q-NECESSITY/VALUE compares
resource-matched timing policies and late observer effects.
