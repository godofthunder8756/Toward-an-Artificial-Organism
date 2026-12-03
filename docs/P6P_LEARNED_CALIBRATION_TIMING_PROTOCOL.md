# P6p learn when to spend on observer calibration

**Engineering discovery in paired recurrent replay.** P6o
shows a live dependence of the later observer on a repaired
calibration. Fresh measurement is competitive when available.
Test whether an acquired scheduler can use both evidence of
own damage and uncertain future access to choose when to spend.

Use the P6n/P6o carrier, calibration axis, pulse fit, later
witness, and detector. Each life has one timing token. It
can repair the calibration at the first window or save the
token for remeasurement. The original three reference pulses
still occur at the beginning. The later three are delivered
only if a token is saved and the port is available. In every
other case charge those pulses to a dummy load. Charge the
saved token to a dummy if the later port fails. All arms have
the same contact writes, pulse charges and one timing token.
Useful remeasurements and actual early repairs are reported.
This choice is separate from the later correction of task data.

Balance the binary port condition within each batch. Before
the first repair, give a noisy local port signal of condition
plus independent Gaussian noise with standard deviation .7.
The port opens during the later window with probability .20
or .80 depending on that condition. The signal does not reveal
the actual later port state. Between windows add an unknown
zero-mean sensor offset step with standard deviation .15
and clip the resulting offset to [−.85,.85]. Maintain the
already measured calibration in the same recurrent carrier.
The early calibration lesion affects half the cases; local
evidence at decision time consists of the expected and measured
calibration, their discrepancy, and the noisy port signal.

Train on eight randomized resamplings of the P6j development
worlds. Both early and saved correction outcomes are supplied
for supervised paired calibration-error learning. Learn the
probability of later access from the port signal and learn the
early-minus-wait squared calibration loss separately for each
possible later access outcome using calibration evidence.
Select EARLY if the posterior average difference is negative.
Label this learned policy FACTORED. Also fit a direct joint
ridge model of the same loss difference with both inputs,
their interactions, and the same training scenarios. Compare
always early, always wait, the inherited discrepancy cutoff,
and single-input fits from calibration evidence or port signal.
Fit a two-threshold rule using both signals as a simpler
comparison, selecting thresholds on the same training data.
No actor reads the future access bit or true sensor offset.

Use the archived P6l held-out world histories with independent
physical draws. Test the development law and a shifted law
with access probabilities .10 and .70, lesion rate .65,
and drift standard deviation .23. Require FACTORED to reduce
calibration mean-square error by at least .004 versus both
learned single-input rivals, inherited cutoff and best fixed
timing in six of eight substrates under the development law.
Report direct ridge and the simpler combined rule separately.
Repeat after shuffling only calibration evidence and only
port signal within batch, and report the change in decision
and loss. Read the second witness under the chosen calibration
and report actual fault AUROC and its transfer under shift.
Priors are .85 for parity, .55 for combined information
value and .35 for benefit under shift. The choices and
late outcomes use held-fixed recurrent replay.

| Admission | Answer |
| --- | --- |
| Q1 | Acquire regulation of the observer's own upkeep from paired experience with uncertain opportunities. |
| Q2 | Does combining internal damage evidence and a noisy port signal improve the decision to repair now or remeasure later? |
| Q3 | Miss the paired MSE margin, show no selective causal effect, or lose the result under changed access. |
| Q4 | Same timing token, measurements, inputs and scenario draws, with one-input and simple combined controls. |
| Q5 | P6o establishes observer recovery but supplies when repair and fresh measurement are available. |
| Q6 | Deploy the learned choice live, then test repeated calibration decisions under replenishment. |
| Q7 | Localize the limit to evidence, value learning, or the supplied resource choices. |
| Q8 | Same observer and recurrent carrier, paired timing outcomes, two fixed opportunities. |
| Q9 | Acquisition of a bounded regulation mechanism. |
| Q10 | Evidence for a supplied one-token decision about maintenance of a supplied observer. |
| Q11 | Joint internal reliability evidence and uncertain future opportunity inform own maintenance. |
| Q12 | Calibration channel, analog drift law, repair actions and measurement infrastructure are supplied. |
| Q13 | Tests whether the P6o observer pathway survives acquisition of the decision using only available cues. |

Q-EXIST uses actual paired timing outcomes. Q-LEARN fits expected
timing effects and access probabilities. Q-CAUSE swaps one cue at a
time. Q-NECESSITY/VALUE uses matched spending and same-date controls.
