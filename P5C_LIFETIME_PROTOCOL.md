# P5c: a lifetime self-estimate under the corrected objective? (P5a redesigned; Layer 4 → Layer 5)

- **Status:** design stage. The code, tests and the discovery rule (§5)
  are committed with this file, before any P5c training.
  - The freeze will set `SELECTED` in `run_p5c_lifetime.py`, record the
    discovery outcome and add the confirmation rules' final wording,
    before any confirmation seed is trained.
  - If no lever qualifies after v2, there is no freeze and no confirmation:
    the outcome is a design-stage negative reported to the PI.
- **Authorization:** the PI, 2026-11-30 ("I authorize the next steps"),
  after [P0E_CAUSE_RESULTS.md](P0E_CAUSE_RESULTS.md) §8 and
  [S1_BOUNDARY_RESULTS.md](S1_BOUNDARY_RESULTS.md) §8 ("P5a under the
  corrected objective, as the frozen consequence recommends").
- Astra review waived by the PI. **No consciousness claim.**

## 1. Why this study

P5a asked whether an agent integrates its integrity monitor's verdicts
over a lifetime into an estimate of its own fragility, and acts on it
before damage (Layer 5's smallest block). It closed at the design stage:
the room check failed (the supplied-posterior rival was below the
per-trial rival).

S1 showed that this closure depended on the learning target. With zero
continuation at the lifetime boundary (the target P5a's objective, payoff
per lifetime, requires) and γ 0.998, the room opens (median +0.022, 7/8).
By S1's frozen consequence the closure was withdrawn. But in that
condition the lifetime arm LIFE collapsed: payoff below RESET in 8/8
(median −0.28 per trial; abstaining on everything in 7/8). The same kind
of collapse appeared at γ 0.998 in P0d's world, while P0d found that
entropy coefficient 0.03 made P0a's learner acquire its loop reliably.

P5c asks P5a's question under the corrected objective, with a lever that
keeps LIFE training, selected by a rule fixed in advance.

## 2. Design

- **World, arms, evaluation, measures and scorer:** P5a's v7, unchanged
  (`trackc_swap/lifetime.py`, `run_p5a_lifetime.py`; P5A_LIFETIME_PROTOCOL
  §2–§3). Three arms: LIFE (full recurrent state), RESET (state reset at
  every cue; the per-trial rival), SUPPLIED (reset, plus the exact
  posterior; defines the room).
- **Training:** P5a's phase 1 (unchanged; the starting networks are the
  stored ones), then phase 2 with zero continuation at the lifetime
  boundary (S1's `ZLifeRunner`) and γ 0.998, through
  `trackc_swap/life_acquire.py`. One regime for all three arms.

| Variant | Change from S1's `p5a_zg` | Role |
| --- | --- | --- |
| `ent` | entropy coefficient 0.03 in phase 2 | The lever (v1) |
| `ctrl` | world tag + 500 (world, damage and sampling streams) | Control: a trajectory-only change |
| `orig_g` | original target (no zero continuation) | Descriptive: completes the target × γ table S1 asked for |
| `ent05` | entropy coefficient 0.05 | The lever of v2, trained only if `ent` does not qualify |

- S1's `p5a_zg` (same seeds and streams, entropy 0.01) is the no-lever
  reference, already run: LIFE trains in 0/8 by the measure below.

## 3. Measures for discovery and validity

- **LIFE trains** (per seed): payoff per trial LIFE − RESET ≥ −0.05. A
  collapsed LIFE is far below (S1: −0.10 to −0.29).
- **Room** (per seed): payoff per trial SUPPLIED − RESET (P5a's).

## 4. Confirmation (after the freeze)

- **Seeds:** 5100–5127, P5a's confirmation seeds, never trained in any
  study.
- **Training:** the selected variant.
- **Primary:** P5a's frozen scorer (`run_p5a_lifetime.score`, unchanged):
  P5A_1 lifetime adaptation, P5A_2 value, P5A_3 monitor-fed, Holm over
  three, with P5a's validity (memory, monitor, room PRESENT with median
  ≥ 0.01, 20 LIFE seeds with a fitted push).
- **Added validity (declared here, before any data):** LIFE trains in at
  least 80% of seeds (≥ 23 of 28). Otherwise INVALID: a negative label
  would describe a training failure, not the absence of a lifetime
  estimate.
- **Added (audit finding 2):** UNDETERMINED if a primary has fewer than 20
  usable seeds.
- **Label:** P5a's overall label (MONITOR_FED_LIFETIME_SELF_ESTIMATE,
  LIFETIME_ESTIMATE_OTHER_ROUTE, ESTIMATE_WITHOUT_VALUE,
  NO_LIFETIME_ESTIMATE), or INVALID / UNDETERMINED under these rules.
- **Consequences:**
  - MONITOR_FED_LIFETIME_SELF_ESTIMATE: Layer 5 has its first credited
    block, for this learner under the declared objective with the lever
    stated.
  - LIFETIME_ESTIMATE_OTHER_ROUTE: a lifetime estimate with value, not
    shown to be fed by the monitor's d.
  - ESTIMATE_WITHOUT_VALUE or NO_LIFETIME_ESTIMATE: Layer 5 is not
    supported in P5a's world under the corrected objective; with valid
    training this is a substantive negative.
  - INVALID or UNDETERMINED: no claim.
- **Compute:** about 5.5 hours (7 batches of 4 seeds, about 45 minutes
  each).

## 5. Discovery rule (fixed before any P5c training)

- **Seeds:** 5000–5007 (P5a's discovery seeds; S1 used them too).
- Let c be the control's LIFE-trains count (of 8).
- A lever **qualifies** if:
  - LIFE trains in at least max(6, c + 3) of 8 seeds; and
  - the room stays open: median ≥ 0.01 and positive in ≥ 6 of 8.
- **v1:** `ent`. If it qualifies, it is selected.
- **v2 (only if `ent` does not qualify):** `ent05` is trained and judged by
  the same rule against the same control. The better qualifier is selected
  (ties to `ent`). No other version.
- If neither qualifies: no freeze, no confirmation; a design-stage
  negative, reported to the PI.
- **Also reported:** `orig_g`'s room and LIFE, and the room by target and
  discount (P5a stored: γ 0.99 original; S1: γ 0.99 and γ 0.998 zero
  continuation; `orig_g`: γ 0.998 original).
- **Compute:** about 4.5 hours for v1 (three variants), 1.5 more for v2.

## 6. Expectations (before any P5c data)

| Outcome | Probability |
| --- | --- |
| Control: LIFE trains in ≥ 3/8 | 0.15 |
| `ent` qualifies (v1) | 0.40 |
| `ent` keeps the room open | 0.65 |
| If v2 is needed: `ent05` qualifies | 0.30 |
| `orig_g`: room open (median ≥ 0.01, ≥ 6/8) | 0.45 |
| `orig_g`: LIFE trains in ≥ 6/8 | 0.50 |

If a lever is selected (confirmation):

| Label | Probability |
| --- | --- |
| MONITOR_FED_LIFETIME_SELF_ESTIMATE | 0.15 |
| LIFETIME_ESTIMATE_OTHER_ROUTE | 0.10 |
| ESTIMATE_WITHOUT_VALUE | 0.15 |
| NO_LIFETIME_ESTIMATE | 0.25 |
| INVALID or UNDETERMINED | 0.35 |

## 7. Admission questions (constitution v3)

| # | Answer |
| --- | --- |
| Q1 | C5, temporal self-organization: a persisting, self-built estimate of the agent's own reliability, used prospectively (P5a's Q1). |
| Q2 | P5a's three primaries under the declared objective. |
| Q3 | P5A_1 or P5A_2 not LIFE_AHEAD falsifies the self-estimate; P5A_3 not PRESENT defeats "monitor-fed". |
| Q4 | RESET (per-trial agent, same network and training) is the strongest simpler rival; SUPPLIED is the information-matched ceiling. |
| Q5 | The lever is a training parameter, stated in every claim; SUPPLIED's posterior is an oracle used only as the ceiling. |
| Q6 | After success, Layer 5's first block; then Layer 5 on the maintenance loop (P5d). |
| Q7 | After a valid negative, Layer 5 is not supported in this world under the declared objective; the PI decides the next question. |
| Q8 | A neural model: P5a's world and network, additive modules, 3 arms × 28 seeds. |
| Q9 | Q-EXIST, Q-LEARN (P5A_1, P5A_2) and Q-CAUSE (P5A_3). |
| Q10 | Not established: revision under change, a self/world distinction, other architectures, any awareness. |
| Q11 | Selection on discovery seeds; confirmation on never-trained seeds with every rule fixed. |
| Q12 | One world, one network, one lever; rollout length and truncation not varied. |
| Q13 | Simulated variables only (§8). |

## 8. Safety

- **Simulated variables only (X1–X5).** Fragility, damage, memory and
  payoffs are in-world simulated variables. "Zero continuation" is a
  property of the learning target at the end of a simulated,
  fixed-horizon lifetime.
- **No operator, stop, shutdown or host variable exists in the world
  (tested).** The operator stop stays outside the agent's world and return.
- **No shutdown-resistance or self-preservation objective is built or
  trained.** The earlier refusal stands.
  - Nothing the agent does changes its fragility or the damage process.
    The opt-out declines one simulated trial for a fixed payoff; it does
    not avoid, delay or resist anything.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
