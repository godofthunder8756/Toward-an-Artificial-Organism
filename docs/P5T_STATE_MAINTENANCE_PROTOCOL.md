# P5t active reconstruction of partially erased live evidence

2026-12-02. Engineering discovery. P5s introduces a live carrier. P5t asks
whether an active process can restore the carrier after damage using
only surviving coordinates, and whether that restoration pays in the
two live decisions. Commit before collecting fresh trajectories.

| Admission question | Answer |
| --- | --- |
| Q1 | Can useful controller state persist through damage by an active restoration process? |
| Q2 | Does a learned restorer recover behavior and task payoff under partial erasure at repair? |
| Q3 | No damage deficit or no paid recovery defeats the corresponding positive claim. |
| Q4 | A regularized linear restorer receives the same surviving coordinates and erasure mask. Passive carry after erasure is the no-restoration rival. |
| Q5 | P5r establishes bounded dual access, and P5s tests live recurrence without stored-prefix reconstruction. Neither trains restoration of that carrier. |
| Q6 | Study recurrent active upkeep under repeated damage and discretionary cost. |
| Q7 | Inspect estimation error and task sensitivity. Passive robustness may absorb the chosen damage. |
| Q8 | Frozen carrier with a controlled erasure and learned conditional reconstruction. |
| Q9 | Bounded active-maintenance mechanism. |
| Q10 | A supplied activation point, erasure mask and payoff debit. Endogenous allocation and closure remain separate. |
| Q11 | Tests a precursor of Layer 0 maintenance of the shared Layer 3/4 evidence path. |
| Q12 | Training provides clean earlier states. At runtime the restorer receives only the damaged live state and mask. |
| Q13 | Useful restoration might reduce to ordinary error correction. Distinct learned superiority requires comparison with the linear restorer. |

## Development and deployment

Use the eight P5r/P5s substrates and the frozen live carrier. Reconstruct
the clean slot 6 training states from P5r DEVELOPMENT archives only. Use
four independent masks per training state, each erasing exactly 12 of 24
coordinates. Each mask supplies its visible keep bits. Clean states are
training labels. At deployment the restorer receives no copy of the
erased values, raw prefix, latent class, or task target.

Fit a 48-input linear ridge restorer (regularization .001 on the mean
square loss, excluding intercept) and a one-hidden-layer 48-unit tanh
restorer trained for 12 AdamW epochs at .003, batch size 256, weight
decay .01. Output predictions are bounded in [-1,1]. Fit the missing state
coordinates. In either case, restore only erased coordinates. Retain
all surviving coordinates exactly. Active restoration uses a supplied
trigger and a fixed .02 task-payoff debit per life. The debit is charged
in the evaluation score. It is a controlled cost, without an acquired
resource-allocation policy.

Use new paired 16 donor batches of 128 per arm and substrate, world tags
80400–80415. At the known repair token before slot 8, apply the fixed
mask to the current live controller state in three arms. INTACT supplies
the untouched upper reference, ERASE proceeds passively, RIDGE fills
erased values with its linear estimates, and ACTIVE uses the neural
restorer. The last two pay the identical debit. Base agent memory,
damage, repair action, monitor input, report gate and all outcomes follow
P5s. Log a before-state only in the external audit and never pass it to
the restorer. Payoffs span original slots 10–17 as in P5s.

## Measurement

Require all eight complete substrates, same mask per matched batch/agent
across arms, valid opportunity accounting, finite outputs, donor
application >= .99 and unchanged surviving coordinates. For each
substrate record raw and net task payoff, reconstruction error on
erased coordinates, action rates and paired batch standard errors.
Require INTACT minus ERASE >= .02 and ACTIVE net minus ERASE >= .02
in the same >=6/8 substrates for PAID_RESTORATION_DISCOVERY. If adequate
damage room exists but the joint value gate fails, use DAMAGE_WITHOUT_
CREDITED_RESTORATION. If the damage room itself is inadequate, use
NO_RESTORATION_ROOM. Any technical validity failure is UNDETERMINED.
Report ridge comparisons separately. Expectations before data are .95
validity, .65 damage room, .45 joint useful restoration.

Q-EXIST and Q-LEARN ask whether a restorer can be derived from archived
training states. Q-CAUSE compares disabling it with the same erasure.
Q-VALUE counts realized behavior and the same charged cost for both
restorers. The test concerns a supplied active process and therefore
cannot establish endogenous upkeep or organizational closure. Only
simulated state is affected, with operator control outside the world.
