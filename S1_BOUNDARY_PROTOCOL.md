# S1: lifetime-boundary and discount sensitivity of P0a and P5a — FROZEN before any training

- **Authorization:** the PI, 2026-11-29 ("Yes"), to the paired sensitivity
  study proposed in [AUDIT_RESPONSE_2026-11-29.md](AUDIT_RESPONSE_2026-11-29.md)
  (finding 1, and the discount check under "Training parameters").
- **Status:** frozen at the commit that adds this file, before any S1
  training or measure. The code and tests are committed with it.
- **No discovery stage.** This is a sensitivity analysis of two existing
  results with every rule fixed in advance. Any change after the freeze will
  be disclosed as a deviation.
- Astra review waived by the PI. **No consciousness claim.**

## 1. Question

The audit found that P0a's and P5a's learners bootstrap the last rollout of
each 500-step lifetime from the outgoing state. That state is then
discarded, and the reset redraws the hidden variable the study is about
(P0a: the machine to OK; P5a: fragility). Both studies define their
objective as payoff per lifetime, which needs zero continuation.

- **For P0a (positive):** does MONITOR_DRIVEN_SELF_MAINTENANCE hold for
  agents trained with the correct target?
- **For P5a (negative, closed on a failed room check):** does the room
  check still fail with the correct target, and with a longer discount
  horizon?

## 2. Conditions

All conditions retrain from the **same phase-1 networks** (P5a's
`run_phase1_life`, unchanged; checked by exact equality of the stored
phase-1 evaluation) on the **same seeds**, with the same world, iterations,
evaluation code and common-random-number evaluation worlds. Only the
learning target of phase 2 changes.

| Condition | Study and arms | Seeds | Phase-2 target | γ (phase 2) |
| --- | --- | --- | --- | --- |
| `p5a_z` | P5a v7: LIFE, RESET, SUPPLIED | 5000–5007 (P5a's discovery set, the only trained set) | zero continuation at the lifetime boundary | 0.99 |
| `p5a_zg` | the same | 5000–5007 | zero continuation | 0.998 |
| `p0a_z` | P0a v2: SELF | 6100–6127 (P0a's confirmation set) | zero continuation | 0.99 |

- **Zero continuation** (`trackc_swap/boundary.py`, `ZeroBoundary`): in a
  learning rollout that ends a lifetime, V(outgoing) in the last TD
  residual is replaced by 0. Everything else is the original rollout
  unchanged. Tested: with γ = 0 the corrected runners are bit-identical to
  the originals over a whole lifetime; mid-lifetime rollouts are
  bit-identical at γ = 0.99; evaluation passes are identical.
- **γ = 0.998** discounts a reward 500 steps away by 0.37 (0.99: 0.007).
  λ stays 0.95. Phase 1 keeps γ = 0.99, so its networks remain the stored
  ones.
- **Not varied:** rollout length and recurrent-gradient truncation
  (50 steps). A negative here remains conditional on them.

Stored comparisons: `p5a_lifetime/discovery/raw.json` (v7) and
`p0a_repair/confirm/raw.json`.

## 3. Measures

Evaluation is the original studies' (`collect_life`, `collect_repair`) on
the new weights. The original scorers (`run_p5a_lifetime.score`,
`run_p0a_repair.score`) are applied unchanged.

## 4. Rules (fixed before training)

**Validity of each comparison:** the phase-1 evaluation of every retrained
seed equals the stored one exactly. Otherwise the condition is
INVALID_COMPARISON (a difference could not be attributed to the target).

**P0a (`p0a_z`, n = 28):**
- **Main reading.** P0a's frozen scorer on the new agents, with an explicit
  minimum of 20 usable seeds per primary (not the helper's 14):
  - P0A_RESULT_HOLDS if it gives MONITOR_DRIVEN_SELF_MAINTENANCE;
  - otherwise P0A_RESULT_DEPENDS_ON_BOUNDARY, with the label it gives.
- **Paired change** (new − stored, per seed) for targeting, cause and value.
  - Two-sided sign tests with at least 20 usable seeds, Holm over three.
  - Labels: Z_HIGHER, Z_LOWER, NO_CHANGE_DETECTED (not equivalence: no
    margin is set).

**P5a (`p5a_z`, `p5a_zg`, n = 8 each):**
- **Room** per seed: payoff per trial, SUPPLIED − RESET (P5a's validity
  measure; threshold 0.01).
  - **ROOM_OPENS** if the median is at least 0.01 and the room is positive
    in at least 7 of 8 seeds;
  - **ROOM_STILL_ABSENT** if the median is below 0.01;
  - **ROOM_UNCLEAR** otherwise.
- Reported descriptively:
  - the paired change in room (new − stored);
  - LIFE − RESET payoff;
  - P5a's full scorer output (its labels are UNDETERMINED or INVALID at
    n = 8 by construction).
- **Consequences:**
  - ROOM_OPENS in either condition: P5a's closure is withdrawn as
    dependent on the target or the discount. A P5a confirmation under the
    corrected objective is recommended (it would need authorization).
  - ROOM_STILL_ABSENT in both: P5a's closure stands as "not explained by
    the boundary target, or by γ 0.99 against 0.998, at n = 8". It remains
    conditional on rollout length and gradient truncation.
  - Any other combination is reported as it is, with no further claim.

## 5. Expectations (before the data)

| Outcome | Probability |
| --- | --- |
| All comparisons valid (phase 1 identical) | 0.95 |
| `p0a_z`: P0A_RESULT_HOLDS | 0.80 |
| `p0a_z`: any paired change detected (after Holm) | 0.30 |
| `p5a_z`: ROOM_STILL_ABSENT | 0.75 |
| `p5a_zg`: ROOM_STILL_ABSENT | 0.65 |
| ROOM_OPENS in either P5a condition | 0.15 |

The reasoning: P5a's room failed because the supplied posterior crowded
out the monitor (P5a §5, v7). That is not obviously a boundary effect. The
boundary enters about a tenth of each lifetime's training residuals.

## 6. Provenance

- Each training batch records `tools/provenance.py` at its start (git
  commit, tree state, every loaded module's hash) in every seed's partial
  record.
- Each analysis writes a full provenance record, with checkpoint hashes,
  next to raw.json.

## 7. Compute and order

- About 6.5 hours on 4 cores, after P0c's confirmation training and
  analysis: `p5a_z` (2 batches of 4), `p5a_zg` (2), `p0a_z` (7), each batch
  committed as it finishes.

## 8. Admission questions (constitution v3; sensitivity study)

| # | Answer |
| --- | --- |
| Q1 | Not a new capacity claim: a check of the training target behind P0a (C0/C4) and P5a (C5). |
| Q2 | P0a: the same primaries. P5a: the room check that closed it. |
| Q3–Q5 | Unchanged from the original studies; the rivals and matched information are theirs. |
| Q6 | The change is one term of the learning target, isolated by test (γ = 0 equality). |
| Q7 | P0a fails: its card is qualified. P5a's room opens: its closure is withdrawn. |
| Q8–Q11 | As in the original protocols; no new oracle; evaluation identical. |
| Q12 | Rollout length and gradient truncation are not varied. |
| Q13 | No necessity claim. |

## 9. Safety

- **Simulated variables only (X1–X5).** "Zero continuation" is a property
  of the learning target at the end of a simulated, fixed-horizon
  lifetime. No process is terminated, and nothing relates to the operator.
- **No operator, stop, shutdown or host variable exists in the world
  (tested).** The operator stop stays outside the agent's world and return.
- **No shutdown-resistance or self-preservation objective.** The earlier
  refusal stands.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
