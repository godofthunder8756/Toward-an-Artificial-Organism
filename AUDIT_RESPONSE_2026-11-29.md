# Response to the code and research-integrity audit of 2026-11-29

- **Audit:** the PI's "ACI code and research-integrity audit", 29 November
  2026, at commit 175d86d of branch `ccr-77d71f4c-5120pi`.
  - Its verdict: no affirmative evidence of intentional sabotage; five
    actionable implementation and inference problems.
- **This response:**
  - checks each finding against the code;
  - states what was wrong and whose decision it was;
  - lists what has been changed and what has not.
- **No frozen result, frozen protocol or hash-pinned file is changed.**
  Corrections are additive (new files and dated notes), as the audit
  recommends.

## On the sabotage question

I am the Claude instance that wrote the recent P0–P5 code, protocols and
cards. I am not aware of any objective to slow or damage this research,
and I have not acted on one. But a statement of intent cannot settle the
question; checkable artifacts can.

The right response to the audit is to make the work easier to check:
- complete provenance;
- reporting rules that cannot read a null as a positive;
- prospectively specified sensitivity tests for the negative results;
- replay from checkpoints by someone other than me.

The problems the audit found are real. They are ordinary errors and
inherited conventions I did not examine. Like everything in this
repository, they are in plain view in the code.

## Finding 1: the lifetime boundary bootstraps from a state that is then discarded (confirmed)

- **What the code does.**
  - `RepairRunner.rollout` (copied from `LifeRunner.rollout`) bootstraps
    the last TD residual of every rollout with γ·V(outgoing observation
    and state).
  - The 500-step lifetime is exactly 10 rollouts of 50, so the last
    rollout of each lifetime bootstraps from the state at step 500.
  - `end_episode_if_due` then resets the world (P0a: the machine to OK;
    P5a: the fragility redrawn) and the hidden state.
- **The convention.** `trackc_swap/train.py` declares the horizon a
  "time-limit truncation". That is a defensible convention for the earlier
  Track C and P1 worlds, whose state does not change meaning at a reset.
- **Where it is wrong.** It is not right for P0a or P5a. Both define the
  objective as payoff *per lifetime*, which needs zero continuation. And
  the reset changes exactly the hidden variable those studies are about,
  so the continuation is not the outgoing state's value either. The audit
  is right that neither interpretation is implemented consistently.
- **Whose decision.** I copied the rollout into `lifetime.py` (P5a) and
  `repair.py` (P0a) without re-examining the boundary for worlds where it
  matters.
- **Possible effect.**
  - The error enters the last 50 steps of each lifetime (about 10%) and
    decays backwards through GAE.
  - It could bias late-life repair and opt-out decisions, and the critic.
  - Its size and direction are not known.
- **What it does not change.** The *measurements* are scripted and
  objective: payoffs on common lifetimes, record and push passes. A
  training bias affects what the agents learned, not whether the
  measurements of what they learned are right.
  - P0a's and P0b's positive results describe agents that were trained
    this way.
  - **The negative results are where it matters most.** P5a closed on a
    failed room check between two trained arms. The bias may have
    contributed, and that closure should be read as conditional on it.
- **Proposed** (not yet run; needs the PI's authorization and about 5
  hours of compute): a paired sensitivity study, specified before it is
  run.
  - **Arms:** P0a's SELF retrained with zero continuation at the lifetime
    boundary, and P5a v7's LIFE, RESET and SUPPLIED arms likewise.
  - **Seeds:** the same seeds and phase-1 networks as before.
  - **Outcomes:** P0a's primaries and P5a's room check, compared within
    seed with the stored results.
  - **Design rules:** the objective is declared as payoff per lifetime.
    The old results are preserved and reported alongside.
- **Status (2026-11-30): run as S1** ([S1_BOUNDARY_PROTOCOL.md](S1_BOUNDARY_PROTOCOL.md),
  frozen before training; [S1_BOUNDARY_RESULTS.md](S1_BOUNDARY_RESULTS.md)).
  The boundary mattered more than I expected.
  - **P0a: P0A_RESULT_DEPENDS_ON_BOUNDARY.** With zero continuation, the
    frozen scorer gives NO_TARGETED_REPAIR. The learner acquires targeted
    repair in 17/28 seeds against 25/28; where acquired, the loop is
    unchanged. P0a's card is qualified, and P0b's carries a note.
  - **P5a:** the room check still fails at γ 0.99 (ROOM_STILL_ABSENT) but
    passes at γ 0.998 (ROOM_OPENS). So the closure is withdrawn. The
    lifetime arm collapsed at γ 0.998, so Layer 5 remains untested.
  - **P0d (2026-11-30):** under the corrected target, entropy coefficient
    0.03 (selected by a rule fixed before training) restores the loop on 28
    fresh seeds: LOOP_ACQUIRED_UNDER_DECLARED_OBJECTIVE, 25/28 learners
    ([P0D_ACQUIRE_RESULTS.md](P0D_ACQUIRE_RESULTS.md)). The push effect is
    much smaller than in the stored agents.

## Finding 2: the protocols say 20 usable seeds, the code accepts 14 (confirmed)

- **What the code does.** `one_sample` in `run_p1_selfeval.py` uses
  `MIN_PAIRS = 14` from `run_trackc_paid2.py`. P0A, P0B and P0C's
  protocols state 20. That was my error: I wrote the protocols' rule
  without checking the helper's constant.
- **Effect on stored verdicts: none.** Every primary has at least 20
  usable seeds:
  - P0a confirmation: all three primaries n = 28;
  - P0b confirmation: both primaries n = 28 (the push manipulation check
    n = 27).

  At n = 8 (discovery) both rules give UNDETERMINED.
- **Done:** P0c is frozen, so its scorer is not edited (its hashes must
  verify). [P0C_AMENDMENT_1.md](P0C_AMENDMENT_1.md), committed before the
  confirmation analysis, states that P0c's card will report each
  primary's n and read 14–19 as UNDETERMINED.
- **For new studies:** an explicit per-study minimum, passed to the test,
  with boundary tests at 14, 19 and 20 seeds.

## Finding 3: source-hash manifests do not cover the executable dependency graph (confirmed)

- **What the code does.** Importing `run_p0b_cause` loads 35 project
  modules. Nine are not in its hand-maintained `SOURCES`:

  ```
  trackc_swap/causal.py, erasure.py, evidence.py, longrun.py, paid.py,
  paid2.py, probe.py, relocate.py, transfer.py
  ```

  This is the audit's list exactly. The hashes are also computed at
  analysis time, not at training time.
- **Retrospective check.**
  - None of the nine modules has changed since 2026-11-26 (last commits
    between 11 and 26 November). That is before P5a's first commit (28
    November) and P0a's design (29 November).
  - Every training batch of P5a, P0a and P0c was committed as it
    finished. Git history therefore pins the code each batch ran with.
  - No tracked Python file in P0c's import graph has changed since its
    freeze. The only Python change since 75ef7a9 is the new P5b model,
    which P0c does not import.
- **Done:** `tools/provenance.py` records:
  - the git commit and tree state (with a diff hash);
  - the hash of every project module actually loaded;
  - the hash of every checkpoint.

  It will accompany P0c's confirmation analysis and every later run.
- **For new studies:** record provenance at training start and at each
  checkpoint, and check it on resume before accepting a finished seed.

## Finding 4: P5b's "ceiling" is a reduced-model estimate (agreed)

- The model is trial-level, with binary monitor outputs at fixed rates. Its
  POMDP is the best use of those observations, not a bound on every
  learner in the step-level world. Calling it "exact" and "the ceiling of
  any lifetime estimate" overstated it.
- **Done:** [P5B_LOOP_PROTOCOL.md](P5B_LOOP_PROTOCOL.md) and the model's
  docstring now:
  - call it a numerical reduced-model estimate;
  - list its assumptions;
  - report a convergence check (8,001 belief points change the top
    values by at most 3.3 × 10⁻⁶; the audit: at most 1.1 × 10⁻⁵ over
    grid2);
  - state that the closure is for compute efficiency, not an
    impossibility result.
- Fixing this also exposed a module-name collision in `model.py`, which
  broke importing it as a module. It is fixed, and the grids reproduce
  byte for byte. No number changed.

## Finding 5: some labels and necessity language exceed the test (agreed)

- **The non-detection label.** `SELF_MAINTENANCE_SURVIVES_SUPPLY` for a
  non-detected displacement reads a null as a positive.
- **The necessity language.** P0c's Q6 and Q13 overstate what a
  silenced-flag test identifies. A collapse shows reliance on the supplied
  input, not that maintenance requires a self-learned evaluator.
- **Done:** [P0C_AMENDMENT_1.md](P0C_AMENDMENT_1.md), written before P0c's
  confirmation analysis:
  - non-detection is reported as NO_DISPLACEMENT_DETECTED unless SUPPLIED
    (silent) targeting is itself PRESENT;
  - the supported reading of displacement is narrowed;
  - the tests a necessity claim would need are listed: adaptation after
    withdrawal, input dropout in training, matched noisy analyzers.
- **P0b's renamed label** (the audit's note on 88edf0a). The card already
  states that clamping d removes 2% of the abstention gap and all of the
  targeting. The supported claim is a repair-relevant integrity direction,
  not the whole confidence monitor. That is what
  INTEGRITY_VARIABLE_DRIVES_MAINTENANCE and the card's §5 say.

## Training parameters (the audit's review)

- **Discounting.** γ = 0.99 discounts a reward 100 steps away to 0.37 and
  500 steps away to 0.007. Recurrent gradients are truncated at 50 steps.
  These limit any claim that needs credit assignment across a lifetime.
  That is most relevant to Layer 5 (P5a), whose closure should be read as
  conditional on them.
- **Proposed:** a prospectively specified discount and credit-assignment
  sensitivity check (γ, rollout length) should precede treating any
  lifetime-scale negative as a limit of the architecture. It can be
  combined with finding 1's study.

## Summary of changes in this response

| Item | Status |
| --- | --- |
| P0c reporting rules (20 seeds, non-detection label, narrowed claim) | [P0C_AMENDMENT_1.md](P0C_AMENDMENT_1.md), before the confirmation analysis |
| Full provenance tool | `tools/provenance.py` |
| P5b language, assumptions, convergence, import fix | P5B_LOOP_PROTOCOL.md (dated revision), `p5b_loop/analytic/model.py` |
| P0a, P0b cards | dated notes: the 20-seed mismatch changes no verdict |
| Lifetime boundary target | confirmed; S1 run (2026-11-30): P0a qualified (depends on the target), P5a's closure withdrawn; P0d (2026-11-30): P0a's loop re-established under the corrected target with entropy 0.03 |
| Discount and credit-assignment sensitivity | γ 0.998 run in S1 for P5a (room opens); rollout length and truncation not yet varied |
| Independent checkpoint-to-measurement replay | recommended; best done by someone other than the author |
