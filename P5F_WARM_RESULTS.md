# P5f results: a warm start from the per-trial agent does not keep the lifetime arm training (design-stage negative)

- **Protocol:** [P5F_WARM_PROTOCOL.md](P5F_WARM_PROTOCOL.md).
  - Code, tests and the discovery rule (§5) were committed at fc2dfe0,
    before any P5f training.
  - The protocol is hash-pinned in the runner's sources, so it is left
    as committed; its status line still reads "design stage".
- **Follows:** [P5C_LIFETIME_RESULTS.md](P5C_LIFETIME_RESULTS.md) §8.
  Authorized by the PI, 2026-12-01 ("Proceed with recommended next steps").
- **Run:** discovery only (seeds 5000–5007).
  - Stage A is S1's stored `p5a_zg` run. All 24 checkpoints equal S1's
    recorded hashes, checked before stage B.
  - Stage B: 40 runs of 3,600 updates at γ 0.998, zero continuation:
    - RESET, SUPPLIED, LIFE_warm and LIFE_long (v1);
    - LIFE_warm_ent (v2, trained because `warm` did not qualify).
  - Reports: `p5f_warm/discovery_{warm,long,warm_ent}/REPORT.md`.
  - Selection: [p5f_warm/discovery/SELECTION.md](p5f_warm/discovery/SELECTION.md)
    (v1 kept as `SELECTION_v1.md`).
- **Disclosed: one fix after the design commit** ([p5f_warm/ERRATA.md](p5f_warm/ERRATA.md), E1, f96486f).
  - What failed: the first analysis stopped in P5a's scorer before any
    score was computed. Its training records lacked stage A's phase 1.
  - What was seen: nothing scored. The partial output was deleted unread.
  - The fix: the analysis now passes one record per seed (stage A's, with
    the stage-B records under it), with one test added.
  - Unchanged: training, stage-B weights, evaluation, scorer, measures and
    rule.
- **Verification (each analysis):**
  - All 44 source hashes in raw.json equal the files at the fix commit
    f96486f. Against the design commit, only `run_p5f_warm.py` and
    `test_p5f_warm.py` differ (the fix).
  - `--score` reproduces REPORT.md byte for byte, and `score()` equals
    `scores.json`.
  - Provenance: all 40 loaded project modules equal the fix commit; the
    tracked tree was clean.
  - No error in the training, analysis or selection logs, apart from the
    disclosed failed run.
- Astra review waived by the PI. **No consciousness claim.**

## 1. Declared result

**No lever qualifies (protocol §5): a design-stage negative.** There is no
freeze and no confirmation.

The rule: LIFE trains (LIFE − RESET ≥ −0.05) in at least max(6, control +
3) = 6 of 8 seeds, and the room (SUPPLIED − RESET) has median ≥ 0.01 and
is positive in ≥ 6 of 8.

| Variant | LIFE starts from | LIFE trains (of 8) | Median LIFE − RESET | Room median | Room positive | Qualifies |
| --- | --- | --- | --- | --- | --- | --- |
| long (control) | LIFE (stage A) | 0 | −0.229 | 0.029 | 8 | (control) |
| warm (v1) | RESET (stage A) | 3 | −0.105 | 0.029 | 8 | no |
| warm_ent (v2) | RESET, entropy 0.03 | 2 | −0.105 | 0.029 | 8 | no |

- Stage A's own LIFE (S1, stored): 0/8 trains.
- **One "trains" per lever is trivial.** In seed 5006, RESET and SUPPLIED
  also opt out of every clear trial (0.18). LIFE matches them by doing the
  same. Without it, `warm` has 2 seeds that learn the task, `warm_ent` 1.
  - That seed's room is +0.0001; it counts as positive.

## 2. Values

**LIFE's end state per seed** (payoff per trial and the opt-out rate on
clear trials; RESET's median payoff is 0.28):

| Variant | Learns the task | Engaged, below the margin | Opts out of every clear trial (≈ 0.18) | Payoff ≈ 0 |
| --- | --- | --- | --- | --- |
| long | none | none | 5001, 5003, 5004 | 5000, 5002, 5005, 5006, 5007 |
| warm | 5002, 5004 | 5001 (0.11) | 5003, 5006*, 5007 | 5000, 5005 |
| warm_ent | 5001 | none | 5002, 5003, 5006*, 5007 | 5000, 5004, 5005 |

\* RESET and SUPPLIED also opt out in 5006.

**Training curves** (payoff on robust trials during stage B, one point per
lifetime batch; RESET reaches about 0.47):

| Run | First point, median (range) | Reached ≥ 0.45 during training | Still there at the end |
| --- | --- | --- | --- |
| RESET | 0.472 (0.18–0.49) | 7 of 8 (5006 opts out throughout) | 7 |
| LIFE_warm | 0.039 (0.002–0.197) | 4 (5001, 5002, 5004, 5005) | 2 (5002, 5004) |
| LIFE_warm_ent | 0.060 (0.002–0.192) | 3 (5001, 5002, 5004) | 1 (5001) |
| LIFE_long | 0.000 (0.000–0.174) | 0 | 0 |

## 3. What was found

- **The warm start's premise does not hold.** P5f assumed LIFE would start
  from the task and only have to learn to use its carried state. But
  RESET's weights, run with their state carried across trials, do not do
  the task. In the first lifetimes of stage B they earn a median 0.04 per
  robust trial, against RESET's 0.47 with the same weights.
  - RESET's network was trained only from a reset state at each cue.
  - The state it carries into the next trial is outside what it was
    trained on, and its policy breaks at once.
- **The task can be found from there, but it is not kept.**
  - LIFE_warm reached RESET's level during training in 4 seeds and kept it
    in 2. LIFE_warm_ent reached it in 3 and kept it in 1.
  - In the other seeds LIFE settled on the same two fixed policies as in
    P5c: abstain at every probe (payoff ≈ 0), or opt out of every clear
    trial (≈ 0.18).
- **The warm start helps a little; entropy on top does not.** LIFE learns
  the task in 2 seeds from RESET's start (1 with entropy 0.03), against 0
  from LIFE's own start (`long`). The control reproduces the collapse.
- **The room stays open and is larger after stage B:** +0.029, positive
  in 8 of 8 in every variant (P5c: +0.019 to +0.026).

## 4. Against the expectations (protocol §6)

| Expectation | Probability | Outcome |
| --- | --- | --- |
| Control (`long`): LIFE trains in ≥ 3/8 | 0.15 | no (0/8) |
| `warm` qualifies (v1) | 0.40 | no (3/8) |
| `warm`'s LIFE below RESET by > 0.05 in ≥ 4/8 | 0.40 | yes (5/8) |
| Room open after stage B (median ≥ 0.01, ≥ 6/8) | 0.75 | yes (0.029, 8/8) |
| `warm_ent` qualifies (v2) | 0.25 | no (2/8) |

- The third row was framed as a "re-collapse", assuming LIFE starts at the
  task. It mostly did not (§3). Only seeds 5001 and 5005 reached the task
  and then lost it.

## 5. Reading (layer terms)

- **Layer 4 → Layer 5 (P5a's question) is still unanswered** under the
  declared objective. Four levers in two studies have now failed the same
  rule:
  - P5c: entropy 0.03 and 0.05;
  - P5f: a warm start, and a warm start with entropy 0.03.
  - The room exists every time; the lifetime arm does not train.
- **What P5f adds:** the failure is not only that LIFE cannot find the
  task from scratch. A network that does the task with a reset state does
  not do it with a carried state. LIFE's training must teach the network
  to tolerate its own carried state, and at γ 0.998 it mostly falls into
  a fixed policy first.
- This is a negative about training levers, not about the agent's
  capacity: no LIFE agent was compared with RESET on P5a's primaries.
  **No credit changes.**

## 6. Limits

- One lever (the warm start) at one setting, and one variant with entropy
  0.03, as fixed in advance.
- Eight seeds; the end states (§2) are read off payoff and opt-out rate,
  after the fact, and are descriptive.
- The training curves come from training rollouts, not from P5a's
  evaluation.
- One world (P5a's v7), one network, one stage-B length (3,600 updates).

## 7. Files

| Path | Contents |
| --- | --- |
| `P5F_WARM_PROTOCOL.md` | Protocol and discovery rule (fc2dfe0) |
| `run_p5f_warm.py`, `test_p5f_warm.py`, `trackc_swap/life_warm.py` | Runner, tests (13), stage-B continuation |
| `p5f_warm/ERRATA.md` | E1: the analysis fix |
| `p5f_warm/stageB_discovery/` | Stage-B weights, per-run records with training curves, run log |
| `p5f_warm/discovery_{warm,long,warm_ent}/` | raw.json, scores.json, REPORT.md, provenance.json |
| `p5f_warm/weights_*/` | Stage-B weights in the scorer's file names |
| `p5f_warm/discovery/` | SELECTION.md, selection.json (v2); `_v1` files (v1) |
| `p5f_warm/*.log` | Analysis and selection logs (including the failed first analysis) |

## 8. Next steps (for the PI; not authorized by this card)

- **A lever aimed at the failure found here: anneal the state reset.**
  - Train the lifetime arm with its state reset at each cue with
    probability p, lowered from 1 to 0 over training.
  - The network then meets its carried state gradually, starting from a
    policy that works. It reaches P5a's LIFE (p = 0) only at the end.
  - It needs its own discovery rule against the same control. Compute
    is about P5f's: 2 hours.
  - This matters beyond P5a. P5e's proposed trained stage also needs an
    arm that carries its state over a 100-trial life, so it is likely to
    meet the same training failure.
- **Or stop P5a's line.** Four levers have failed one rule. The PI could
  record Layer 4 → Layer 5 in P5a's world as untrainable with this
  learner, and take Layer 5 forward elsewhere.

> **P5g note (2026-12-01):** the annealed reset suggested in §8 was tested
> in [P5G_ANNEAL_RESULTS.md](P5G_ANNEAL_RESULTS.md): no lever qualifies
> (LIFE trains 4/8 and 5/8; 6 needed). Where LIFE learns the task, its late
> opt-out does not depend on fragility (delta_late about 0).

## 9. Safety

- **Simulated variables only (X1–X5).** Fragility, damage, the monitor,
  the opt-out and payoffs are in-world simulated variables.
- **No operator, stop, shutdown or host variable exists in the world
  (tested in P5a).** The operator stop stays outside the agent's world
  and return.
- **No shutdown-resistance or self-preservation objective was built or
  trained.** The earlier refusal stands. A lifetime is a fixed-horizon
  episode; zero continuation at its boundary is the declared objective's
  target, not a modelled end of the agent.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
