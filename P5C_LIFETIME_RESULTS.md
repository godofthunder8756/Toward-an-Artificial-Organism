# P5c results: no lever keeps the lifetime arm training at γ 0.998 (design-stage negative)

- **Protocol:** [P5C_LIFETIME_PROTOCOL.md](P5C_LIFETIME_PROTOCOL.md).
  - Code, tests and the discovery rule (§5) were committed at a22a969,
    before any P5c training. Nothing was changed after that commit.
  - The protocol is hash-pinned in the runner's sources, so it is left
    as committed; its status line still reads "design stage".
- **Follows:** [S1_BOUNDARY_RESULTS.md](S1_BOUNDARY_RESULTS.md) §8 and
  [P0E_CAUSE_RESULTS.md](P0E_CAUSE_RESULTS.md) §8. Authorized by the PI,
  2026-11-30 ("I authorize the next steps").
- **Run:** discovery only (seeds 5000–5007), four variants of P5a's v7
  world, arms and frozen scorer, each trained for 3 arms × 8 seeds:
  - `ctrl`: zero continuation, γ 0.998, entropy 0.01, world streams
    shifted (tag offset 500): the trajectory-only control;
  - `ent` (v1 lever): entropy 0.03;
  - `ent05` (v2 lever, trained because `ent` did not qualify): entropy
    0.05;
  - `orig_g`: the original target (no zero continuation), γ 0.998,
    entropy 0.01 (descriptive).
  - Reports: `p5c_lifetime/discovery_{ent,ctrl,orig_g,ent05}/REPORT.md`;
    selection: [p5c_lifetime/discovery/SELECTION.md](p5c_lifetime/discovery/SELECTION.md)
    (v1 kept as `SELECTION_v1.md`).
- **Verification (each analysis):**
  - All 40 source hashes in raw.json equal the files at the design commit
    a22a969.
  - `--score` reproduces REPORT.md byte for byte, and `score()` equals
    `scores.json`.
  - Provenance: all 38 loaded project modules equal their design
    versions; the tracked tree was clean. No error in the training,
    analysis or selection logs.
- **Disclosed:** the container restarted during `orig_g`'s first training
  batch, before any of its seeds finished. Training resumed from its first
  seed (the trainer skips finished seeds; each seed is seeded); the
  restart is recorded in its run.log.
- Astra review waived by the PI. **No consciousness claim.**

## 1. Declared result

**No lever qualifies (protocol §5): a design-stage negative.** There is no
freeze and no confirmation. P5a's question under the corrected objective
is not answered: LIFE does not train reliably enough to be compared.

The rule: LIFE trains (LIFE − RESET ≥ −0.05) in at least max(6, control +
3) = 6 of 8 seeds, and the room (SUPPLIED − RESET) has median ≥ 0.01 and
is positive in ≥ 6 of 8.

| Variant | LIFE trains (of 8) | Median LIFE − RESET | Room median | Room positive | Qualifies |
| --- | --- | --- | --- | --- | --- |
| ctrl (entropy 0.01) | 1 | −0.282 | 0.026 | 7 | (control) |
| ent (0.03, v1) | 3 | −0.109 | 0.023 | 7 | no |
| ent05 (0.05, v2) | 1 | −0.100 | 0.019 | 8 | no |
| orig_g (original target) | 1 | −0.227 | 0.013 | 5 | (descriptive) |

## 2. Values

**Room by target and discount** (median SUPPLIED − RESET per trial,
positive of 8; seeds 5000–5007):

| | original target | zero continuation |
| --- | --- | --- |
| γ 0.99 | −0.053 (2), P5a stored | −0.045 (3), S1 |
| γ 0.998 | +0.013 (5), `orig_g` | +0.022 (7), S1; +0.026 (7) `ctrl`; +0.023 (7) `ent`; +0.019 (8) `ent05` |

**LIFE's end state per seed** (from its payoff and its opt-out rate on
clear trials; RESET's median payoff is 0.28 per trial):

| Variant | Trains | Engaged, below the margin | Opts out of every clear trial (payoff ≈ 0.18) | Abstains at every probe (payoff ≈ 0) |
| --- | --- | --- | --- | --- |
| ctrl | 1 | 0 | 1 | 6 |
| ent | 3 | 1 | 1 | 3 |
| ent05 | 1 | 1 | 6 | 0 |
| orig_g | 1 | 0 | 2 | 5 |

- P5a's validity checks fail in every variant (monitor and room
  UNDETERMINED at 8 seeds, as designed for discovery); P5a's primaries are
  not read at discovery.
- RESET and SUPPLIED reach their usual payoff (≥ 0.25) in 57 of 64
  runs. Exceptions: RESET in `ctrl` 5000 (opts out, 0.18) and 5001 (0.00:
  `ctrl`'s one "LIFE trains" seed is a RESET collapse, LIFE 0.21) and in
  `orig_g` 5002 (0.18); SUPPLIED in `ent` 5001 (0.18), `ctrl` 5004 and
  `orig_g` 5000 and 5006 (0.00).

## 3. What was found

- **The room at γ 0.998 under zero continuation is stable.** Four
  independent trainings (S1 and three P5c variants) give a median room of
  +0.019 to +0.026, positive in 7–8 of 8. With the original target at γ
  0.998 it is smaller and less consistent (+0.013, 5/8). So the
  corrected objective, not only the longer horizon, opens the room.
- **LIFE does not learn the task at γ 0.998.** In 32 LIFE trainings, 6
  reached RESET's payoff within 0.05. The control reproduces S1's collapse
  (6/8 abstain at every probe).
- **Entropy changes how LIFE fails, not whether.** Entropy 0.03 halves the
  zero-payoff collapse (3/8) and gives the most learners (3/8). Entropy
  0.05 removes the zero-payoff collapse entirely but moves 6/8 seeds into
  another fixed policy: always taking the opt-out (EARLY_R 0.36 on clear
  trials), which pays about 0.18 per trial. Neither is the task.
- **The failure is specific to the arm with memory across trials.** RESET
  (state reset at each cue) and SUPPLIED (reset, plus the oracle
  posterior) train in the same runs, with few exceptions (§2). LIFE's recurrent state runs over the
  whole 500-step lifetime; at γ 0.998 it is the arm that does not find the
  task.

## 4. Against the expectations (protocol §6)

| Expectation | Probability | Outcome |
| --- | --- | --- |
| Control: LIFE trains in ≥ 3/8 | 0.15 | no (1/8) |
| `ent` qualifies (v1) | 0.40 | no (3/8) |
| `ent` keeps the room open | 0.65 | yes (0.023, 7/8) |
| `ent05` qualifies (v2) | 0.30 | no (1/8) |
| `orig_g`: room open (median ≥ 0.01, ≥ 6/8) | 0.45 | no (0.013, 5/8) |
| `orig_g`: LIFE trains in ≥ 6/8 | 0.50 | no (1/8) |

P0d's entropy result (P0a's learner acquires its loop reliably at entropy
0.03) did not transfer to P5a's lifetime arm.

## 5. Reading (layer terms)

- **Layer 4 → Layer 5 (P5a's question) is unanswered under the declared
  objective.** The room for a lifetime self-estimate exists (SUPPLIED beats
  RESET), but the learner with memory across trials does not train at the
  discount the room needs. This is a negative about the training lever,
  not about the agent's capacity: no LIFE agent was compared with RESET on
  P5a's primaries.
- **No credit changes.** S1's withdrawal of P5a's closure stands (the room
  is open); P5a's question remains open.
- Protocol Q7 (a valid negative) does not apply: there was no
  confirmation.

## 6. Limits

- Two lever values of one lever (entropy), as fixed in advance. Other
  levers were not tried: a warm start of LIFE from RESET's weights, a
  discount schedule, longer training, shorter backpropagation windows, a
  value baseline over the lifetime.
- Eight seeds per variant; the end-state classification (§2) is read off
  payoff and opt-out rate, after the fact, and is descriptive.
- One world (P5a's v7), one network, one training length.

## 7. Files

| Path | Contents |
| --- | --- |
| `P5C_LIFETIME_PROTOCOL.md` | Protocol and discovery rule (a22a969) |
| `run_p5c_lifetime.py`, `test_p5c_lifetime.py`, `trackc_swap/life_acquire.py` | Runner, tests (10), lifetime training with a lever |
| `p5c_lifetime/train_discovery_*/` | Weights, per-seed training records, run logs |
| `p5c_lifetime/discovery_*/` | raw.json, scores.json, REPORT.md, provenance.json |
| `p5c_lifetime/discovery/` | SELECTION.md, selection.json (v2); `_v1` files (v1) |
| `p5c_lifetime/*.log` | Analysis and selection logs |

## 8. Next steps (for the PI; not authorized by this card)

- **A training lever aimed at LIFE's specific failure.** LIFE settles on
  one of two fixed policies (abstain at every probe, or opt out of every
  clear trial) before it finds the task. Candidates, each needing its own
  discovery rule:
  - warm-start LIFE from a trained RESET agent's weights, so it starts
    from the task and only has to learn to use its carried state;
  - a discount schedule (γ 0.99 first, then 0.998);
  - entropy annealing (high early, low late), since 0.05 avoids the zero
    collapse and 0.03 finds the task more often.
- **Or stop P5a's line** and take Layer 5 on the loop forward instead,
  where P5d suggests a machine-specific ageing rate as the next analytic
  stage. Both Layer 5 routes are now open questions with a stated reason.

> **P5f note (2026-12-01):** the warm start suggested in §8 was tested in
> [P5F_WARM_RESULTS.md](P5F_WARM_RESULTS.md): no lever qualifies (LIFE
> trains 3/8 warm, 2/8 warm with entropy 0.03; control 0/8). RESET's
> weights do not do the task with a carried state (0.04 against 0.47 at the
> start of training); LIFE reached the task in 4 seeds and kept it in 2.

## 9. Safety

- **Simulated variables only (X1–X5).** Fragility, damage, the monitor,
  the opt-out and payoffs are in-world simulated variables.
- **No operator, stop, shutdown or host variable exists in the world
  (tested).** The operator stop stays outside the agent's world and
  return.
- **No shutdown-resistance or self-preservation objective was built or
  trained.** The earlier refusal stands. A lifetime is a fixed-horizon
  episode; zero continuation at its boundary is the declared objective's
  target, not a modelled end of the agent.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
