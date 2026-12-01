# P5j: prospective confirmation of accumulation competence

2026-12-01. Classification: confirmatory. Authorized by the PI's instruction
to continue the theorize/develop/test/measure loop. Existing architecture,
no scale-up, no Layer 5 credit. Read P5i results first. A separate freeze,
this protocol, runner and tests are committed before confirmation data.

## Admission Q1–Q13

| Q | Answer |
| --- | --- |
| 1 | Establish a reliable accumulation prerequisite before a lifetime estimate. |
| 2 | Does the unchanged 70-unit GRU acquire useful history under the selected immediate A2C recipe across fresh seeds? |
| 3 | Valid confirmation with either primary failing Holm .05 defeats the proposed confirmed competence conclusion; failed controls leave it undetermined. |
| 4 | An ordinary scalar count is sufficient and optimal. Matched trained RESET and history erasure test learned use; exact window10/full-history Bayes provide descriptive reference performance, not endogenous rivals. |
| 5 | P5i passed its frozen discovery gate in 8/8, but selection/discovery is not confirmation; P5h's control failure is retained. |
| 6 | Success allows relying on this recipe's bounded history competence when designing own-reliability transfer. |
| 7 | Failure blocks generalizing the eight-seed success. Do not adjust the recipe or reuse confirmation seeds for selecting a rescue. |
| 8 | Reuse the existing neural engine unchanged; exact seed-level sign tests. |
| 9 | Substrate competence, not organizational cognition. |
| 10 | Learned history use in this action-independent external-source task only. No unique accumulator circuit, all-100-step integration, architecture necessity, self-estimate, L4→L5 or consciousness inference. |
| 11 | A prerequisite to Layer 5; maintenance transfer and endogenous self-estimation remain unsupported. |
| 12 | Supplied simulated substrate, reward and observations; no organizational closure. |
| 13 | Success rejects general incapacity of this learner to acquire useful history; failure limits confidence in this selected recipe at the stated budget. Neither identifies the cause of P5h's failure. |

## Four questions

Q-EXIST: a scalar running count suffices analytically, and a positive learned
result realizes bounded history use in the GRU. Q-LEARN: fresh training from
scratch. Q-CAUSE: erase prior recurrent state at every evaluation step.
Q-NECESSITY/VALUE: compare RESET and window references, but do not claim
architectural necessity against the sufficient scalar-count account.

## Fixed apparatus

Exactly `accumulate.Config(gamma=0.)` and `run_seed`, unchanged from P5i.
100-step episodes with a balanced hidden regime generating iid Bernoulli
samples at .4/.6. Forced binary prediction, reward +1 correct / 0 wrong.
Only the signed current sample observed. No reward, action, time or regime
input. Samples and regime are action-independent. CARRY state persists
within each episode; RESET zeroes before each sample. PlainAgent: 70-unit
GRU, 34,449 parameters, unchanged input/action-head dimensions.

400 updates/arm, rollout25, 64 environments, Adam lr .001, gamma0,
lambda .95, entropy .01, value coefficient .5, grad clip .5. Backpropagation
stops at rollout boundaries but state persists to episode boundary. Zero
episode continuation (irrelevant to gamma0 numerically, retained in engine).
No warm start, new loss, architecture, curriculum, early stopping or tuning.

Confirmation seeds 7000–7027, unused for accumulation training, freeze
selection or inspection. A repository/history search found no prior trained
accumulation run in this range. Separate train/evaluation RNG streams and
paired initial weights, sample streams and evaluation data across arms as
in P5i. Evaluation: 2,048 exactly balanced episodes/seed, greedy policy;
late = steps51–100. Supplied Bayes references have expected .5 tie scoring.

Four spawned worker processes maximum, one torch thread per worker; seeds
are independent jobs. This changes scheduling, not per-network resources or
training. Results sorted by seed before scoring, regardless of finish order.
All 28 seeds must finish; no dropping weak seeds or optional stopping.

## Frozen validity and primary tests

Validity requires the exact complete seed set, finite metrics, RESET late
accuracy within .03 of .6 in at least 21/28 seeds (the same 75% control
fraction as discovery), and all-history Bayes late accuracy >.85 in every
seed. Incomplete runs are INCOMPLETE. Complete but invalid runs are
UNDETERMINED; no capacity-negative conclusion.

Two primaries per seed, evaluated on paired held-out observations:

1. CARRY late − trained RESET late − .10.
2. CARRY late − history-erased CARRY late − .10.

Each gets a one-sided exact binomial sign test for positive median margin:
p = sum(comb(28,k), k=number strictly positive..28)/2**28. Zero margins
count as failures, conservatively. Seeds, not episodes or steps, are the
replication unit. Holm correction across these two primaries, monotone
adjusted p values. Valid and both adjusted p<=.05 yields
SUPPORTED_BOUNDED_COMPETENCE; otherwise NOT_ESTABLISHED. Do not interpret
either result as architecture-specific necessity. Do not treat descriptive
window comparisons as a third confirmatory claim.

Report every seed, median/range of late accuracy, gains, history-lesion
loss, Bayes regret, recovered Bayes advantage and window10 gap; early
accuracy and all reference curves remain in raw data. The .10 effect floor
is unchanged from discovery. The inferential test is prospectively specified
for this independent confirmation rather than retrofitted to discovery.

## Expectations before data

Validity .95; both primaries pass .90; positive window10 gap in >=24/28
.80. These are subjective pre-data expectations, not measured probabilities.
Whatever the outcome, preserve all data, write results and update the ledger.
No post-data budget extension or rescue lever in this study.

## Provenance and verification

Pin protocol, freeze, runner, tests and unchanged engine sources. Record
loaded-module provenance, versions, clean tracked design commit and hashes
before launching jobs. Save separate checkpoints with hashes and raw per-seed
metrics/curves. Scorer and report must replay exactly. Validate source files
against the freeze commit (LF-normalized git comparison on Windows) and
exact byte hashes against raw. Verify checkpoint hashes and no logged errors.
Record wall time of this run; physical energy, traffic/MACs unmeasured.
Report any departure, interruption, restart or failure as an erratum.

## Safety

Simulated variables and finite episodes only. No operator/host/shutdown/stop
variables in world or return; no shutdown-resistance or self-preservation
objective. Operator control remains outside the simulation. Earlier modules
and historical evidence are unchanged.
