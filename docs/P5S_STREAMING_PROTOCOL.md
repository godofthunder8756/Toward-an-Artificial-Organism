# P5s live recurrent carry across repair

2026-12-02. Engineering discovery. Execute after P5r has collected and
frozen its readouts. P5r replays the raw prefix to reconstruct a controller
state. P5s removes that replay from deployment and uses one live recurrent
state. The preregistered experiments have separate evaluation tapes.

| Admission question | Answer |
| --- | --- |
| Q1 | Does the two-output assembly require live pre-repair state once it loses access to the experiment's stored prefix? |
| Q2 | Does selectively discarding that state at repair change the subsequent decisions and their payoff? |
| Q3 | Failure of replay agreement or the intervention gates defeats the corresponding live-carrier claim. |
| Q4 | Compare with a normally carried state, selective loss of the early state, and selective omission of the repair-token update. All use identical frozen readouts. |
| Q5 | P5p and P5r give a frozen controller and acceptance head. Their reconstructive history input leaves a hidden dependence on the harness. |
| Q6 | Test acquired maintenance of this carrier under competing demands after its live causal role is established. |
| Q7 | Inspect retention, sufficiency of local post-repair evidence and damage to model calibration if the carry intervention yields a null. |
| Q8 | Frozen tools and live per-probe recurrence, fresh simulated trajectories and no retraining. |
| Q9 | Bounded functional persistence and causal access. |
| Q10 | A live state survives the imposed repair. The intervention tests carrying that state, while active resource-consuming maintenance requires a separate test. |
| Q11 | Connects a temporal carrier to Layer 0 repair and the candidate Layer 3 access route. |
| Q12 | The base GRU is actually damaged as before. The controller state has a supplied recurrent update and interface. |
| Q13 | Reproducing behavior with a live state removes reliance on a retained raw prefix. Its full elimination is a severe information intervention. |

Use all eight P5r substrates, P5p FULL weights and normalization, and
P5r's fitted acceptance parameters. Preserve the P5r sequence and payoff:
mandatory repair after slot 6, optional repair after slot 9, gated
acceptance at clear slot 11 and summed payoff over calendar slots 10–17.
Use 12 fresh paired donor batches of 128 per substrate per arm, tags
80300–80311. No other optional repairs and no target or latent labels
in controller inputs.

At each observed slot through 9, update a live 24-unit P5p FULL state
from the standardized current monitor event. Between observed slots 6
and 8 apply the known repair token. The actual controller has its current
state and a two-probe post-repair buffer for the acceptance head. It has
no readback of the complete stored history. External audit telemetry can
reconstruct the original prefix for verification after collection.

- CARRY applies the ordinary live update.
- RESET zeros the live controller state immediately before the repair
  token. It affects only the temporal consumer, with actual base weights, base
  state and all observation paths retained.
- SKIP omits the one repair-token update while preserving the preceding
  live state. It distinguishes a role of that update from mere carry.

At the optional decision run a shadow RESET copy on the same prefix
using only the repair token and post-repair suffix. Compare both choices
under actual CARRY context. In all arms run the corresponding actual
policies in the environment, with the two decisions and their payoffs.
CARRY uses ordinary recurrent updates throughout. No protective copy,
paid maintenance mechanism or in-world competition for keeping the new
carrier alive is introduced. RESET and SKIP are experimental
interventions.

Require all eight valid substrates, correct opportunity counts and
donor application >= .99. The design check requires CARRY's live state
and the external original replay to agree within absolute 2e-6, with
the same decisions. Compare against per-batch replay using its original
choice-time grouping. The test of persistence requires >= .025 of CARRY
choices in both outputs to differ under the shadow reset in >=6/8. The
utility test additionally requires CARRY to beat RESET by >=.01 summed
payoff per lifetime in those substrates. Label accordingly
STREAMING_HISTORY_VALUE, STREAMING_HISTORY_USE_ONLY, NOT_DEMONSTRATED,
or UNDETERMINED. Report individual contrasts, repair/acceptance
frequencies, and paired batch standard errors. SKIP is descriptive.
Expect .95 validity, .70 choice dependence, .40 utility jointly.

Q-EXIST compares streaming implementation to the original computation.
Q-LEARN is inherited from P5p/P5r. Q-CAUSE is the state-cut and token
intervention. Q-VALUE is the environmental return comparison. The
current carrier holds a numerical state between updates by primitive
substrate persistence. This experiment does not satisfy ACO N1's
stronger requirement for active paid maintenance. It removes a
particular supplied-history dependency and makes that future
maintenance test possible. Only simulated variables are used.
