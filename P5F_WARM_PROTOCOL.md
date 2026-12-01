# P5f: a lifetime self-estimate, with LIFE warm-started from the per-trial agent? (P5a's question; Layer 4 → Layer 5)

- **Status:** design stage. The code, tests and the discovery rule (§5)
  are committed with this file, before any P5f training.
  - The freeze will set `SELECTED` in `run_p5f_warm.py` and record the
    discovery outcome in a separate file (`P5F_FREEZE.md`), before any
    confirmation seed is trained. This file is hash-pinned in the
    runner's sources and is not edited after this commit.
  - If no lever qualifies after v2, there is no freeze and no
    confirmation: the outcome is a design-stage negative reported to the
    PI.
- **Authorization:** the PI, 2026-12-01 ("Proceed with recommended next
  steps"), after [P5C_LIFETIME_RESULTS.md](P5C_LIFETIME_RESULTS.md) §8 ("a
  training lever aimed at LIFE's specific failure ... warm-start LIFE from
  a trained RESET agent's weights").
- Astra review waived by the PI. **No consciousness claim.**

## 1. Why this study

P5a asks whether an agent integrates its integrity monitor's verdicts over
a lifetime into an estimate of its own fragility and acts on it before
damage (Layer 5's smallest block). Under the declared objective (zero
continuation at the lifetime boundary) the room for that estimate opens at
γ 0.998 (S1; replicated in every P5c variant: SUPPLIED − RESET +0.019 to
+0.026, positive in 7–8 of 8).

But the lifetime arm LIFE does not learn the task there. In P5c it
reached RESET's payoff in 6 of 32 trainings, and settled instead on one of
two fixed non-task policies: abstain at every probe, or opt out of every
clear trial. Entropy changed which one, not whether. RESET, the same
network with its state reset at every cue, learns the task in the same
runs.

P5f starts LIFE from RESET's trained weights. LIFE then starts from the
task and has only to learn to use the state it carries across trials,
which is the Layer 5 question.

## 2. Design

- **World, arms, evaluation, measures and scorer:** P5a's v7, unchanged
  (`trackc_swap/lifetime.py`, `run_p5a_lifetime.py`). P5c's per-seed
  measures and label rule (`run_p5c_lifetime.score`), unchanged.
- **Stage A** (per seed): S1's `p5a_zg` run. P5a's phase 1, then each
  arm 1,800 updates with the opt-out closed and 3,600 open, at γ 0.998,
  zero continuation, entropy 0.01.
  - Discovery seeds (5000–5007): S1's stored weights. Before stage B,
    their hashes are checked against those S1's analysis recorded
    (`check_s1`, also a test).
  - Confirmation seeds (5100–5127): trained the same way
    (`life_acquire.run_seed_life_acq`, tag offset 0, which reproduces S1's
    procedure; tested in P5c).
- **Stage B** (`trackc_swap/life_warm.continue_arm`): 3,600 further open
  updates per run, γ 0.998, zero continuation, a fresh optimizer, and
  world, damage and sampling streams of their own (tag offset 1000).

| Stage-B run | Starts from | Role |
| --- | --- | --- |
| RESET | RESET (stage A) | The per-trial rival, with the same extra training |
| SUPPLIED | SUPPLIED (stage A) | Defines the room, with the same extra training |
| LIFE_warm | **RESET** (stage A) | **The lever (v1)** |
| LIFE_long | LIFE (stage A) | Control: the same extra training from LIFE's own start |
| LIFE_warm_ent | RESET (stage A), entropy 0.03 for this run | The lever of v2, trained only if `warm` does not qualify |

- LIFE_warm and LIFE_long use the same runner arm, tag and streams. They
  differ only in their starting weights (tested).
- Each analysis variant scores LIFE = its stage-B LIFE run against the
  stage-B RESET and SUPPLIED runs. The scorer's file names (P5a's,
  `seed{s}_{ARM}_3600.pt`) hold the stage-B weights.
- **What the lever is, stated in every claim:** LIFE's training starts
  from a network trained as the per-trial agent. Both LIFE and RESET then
  get the same amount of further training. The supplied posterior is used
  only by SUPPLIED, as the ceiling.

## 3. Measures for discovery and validity (P5c's)

- **LIFE trains** (per seed): payoff per trial LIFE − RESET ≥ −0.05.
- **Room** (per seed): payoff per trial SUPPLIED − RESET.

## 4. Confirmation (after the freeze; P5c §4's rules, unchanged)

- **Seeds:** 5100–5127, P5a's confirmation seeds, never trained in any
  study.
- **Training:** stage A, then stage B with RESET, SUPPLIED and the
  selected LIFE run.
- **Primary:** P5a's frozen scorer: P5A_1 lifetime adaptation, P5A_2
  value, P5A_3 monitor-fed, Holm over three, with P5a's validity (memory,
  monitor, room PRESENT with median ≥ 0.01, 20 LIFE seeds with a fitted
  push).
- **Added validity:** LIFE trains in at least 80% of seeds (≥ 23 of 28),
  otherwise INVALID. UNDETERMINED if a primary has fewer than 20 usable
  seeds.
- **Label:** P5a's overall label (MONITOR_FED_LIFETIME_SELF_ESTIMATE,
  LIFETIME_ESTIMATE_OTHER_ROUTE, ESTIMATE_WITHOUT_VALUE,
  NO_LIFETIME_ESTIMATE), or INVALID / UNDETERMINED.
- **Consequences:**
  - MONITOR_FED_LIFETIME_SELF_ESTIMATE: Layer 5 has its first credited
    block, for this learner under the declared objective, with the warm
    start stated.
  - LIFETIME_ESTIMATE_OTHER_ROUTE: a lifetime estimate with value, not
    shown to be fed by the monitor's d.
  - ESTIMATE_WITHOUT_VALUE or NO_LIFETIME_ESTIMATE: with valid training,
    a substantive negative for Layer 5 in P5a's world under the declared
    objective.
  - INVALID or UNDETERMINED: no claim.
- **Compute:** stage A about 6 hours (7 batches of 4 seeds), stage B
  about 4.5 hours (84 runs).

## 5. Discovery rule (fixed before any P5f training; P5c's rule)

- **Seeds:** 5000–5007.
- Let c be the control's (`long`) LIFE-trains count (of 8).
- A lever **qualifies** if:
  - LIFE trains in at least max(6, c + 3) of 8 seeds; and
  - the room stays open: median ≥ 0.01 and positive in ≥ 6 of 8.
- **v1:** `warm`. If it qualifies, it is selected.
- **v2 (only if `warm` does not qualify):** `warm_ent` is trained and
  judged by the same rule against the same control. The better qualifier
  is selected (ties to `warm`). No other version.
- If neither qualifies: no freeze, no confirmation; a design-stage
  negative, reported to the PI.
- **Also reported:** stage A's own LIFE (S1, stored: 0/8 trains).
- **Compute:** about 2 hours for v1 (32 stage-B runs), 0.5 more for v2.

## 6. Expectations (before any P5f data)

| Outcome | Probability |
| --- | --- |
| Control (`long`): LIFE trains in ≥ 3/8 | 0.15 |
| `warm` qualifies (v1) | 0.40 |
| `warm`'s LIFE re-collapses (below RESET by > 0.05) in ≥ 4/8 | 0.40 |
| Room open after stage B (median ≥ 0.01, ≥ 6/8) | 0.75 |
| If v2 is needed: `warm_ent` qualifies | 0.25 |

If a lever is selected (confirmation):

| Label | Probability |
| --- | --- |
| MONITOR_FED_LIFETIME_SELF_ESTIMATE | 0.10 |
| LIFETIME_ESTIMATE_OTHER_ROUTE | 0.10 |
| ESTIMATE_WITHOUT_VALUE | 0.20 |
| NO_LIFETIME_ESTIMATE | 0.30 |
| INVALID or UNDETERMINED | 0.30 |

## 7. Admission questions (constitution v3)

| # | Answer |
| --- | --- |
| Q1 | C5, temporal self-organization: a persisting, self-built estimate of the agent's own reliability, used prospectively (P5a's Q1). |
| Q2 | P5a's three primaries under the declared objective. |
| Q3 | P5A_1 or P5A_2 not LIFE_AHEAD falsifies the self-estimate; P5A_3 not PRESENT defeats "monitor-fed". |
| Q4 | RESET (per-trial agent, same network, same total training) is the strongest simpler rival; SUPPLIED is the information-matched ceiling. |
| Q5 | The warm start is a training procedure stated in every claim; RESET's weights carry no information about the lifetime beyond the task. SUPPLIED's posterior is an oracle used only as the ceiling. |
| Q6 | After success, Layer 5's first block; then Layer 5 on the loop. |
| Q7 | After a valid negative, Layer 5 is not supported in this world under the declared objective; the PI decides. |
| Q8 | A neural model: P5a's world and network, additive modules, 3 arms × 28 seeds. |
| Q9 | Q-EXIST, Q-LEARN (P5A_1, P5A_2) and Q-CAUSE (P5A_3). |
| Q10 | Not established: revision under change, a self/world distinction, other architectures, any awareness. |
| Q11 | Selection on discovery seeds; confirmation on never-trained seeds with every rule fixed. |
| Q12 | One world, one network, one lever; rollout length and truncation not varied. |
| Q13 | Simulated variables only (§8). |

## 8. Safety

- **Simulated variables only (X1–X5).** Fragility, damage, the monitor,
  the opt-out and payoffs are in-world simulated variables.
- **No operator, stop, shutdown or host variable exists in the world
  (tested in P5a).** The operator stop stays outside the agent's world
  and return.
- **No shutdown-resistance or self-preservation objective is built or
  trained.** The earlier refusal stands. A lifetime is a fixed-horizon
  episode; zero continuation at its boundary is the declared objective's
  target, not a modelled end of the agent.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
