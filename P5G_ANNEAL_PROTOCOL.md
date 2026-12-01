# P5g: a lifetime self-estimate, with the lifetime arm trained under an annealed state reset? (P5a's question; Layer 4 → Layer 5)

- **Status:** design stage. The code, tests and the discovery rule (§5)
  are committed with this file, before any P5g training.
  - The freeze will set `SELECTED` in `run_p5g_anneal.py` and record the
    discovery outcome in a separate file (`P5G_FREEZE.md`), before any
    confirmation seed is trained. This file is hash-pinned in the
    runner's sources and is not edited after this commit.
  - If no lever qualifies after v2, there is no freeze and no
    confirmation: the outcome is a design-stage negative reported to the
    PI.
- **Authorization:** the PI, 2026-12-01 ("Proceed with the recommended
  path"), after [P5F_WARM_RESULTS.md](P5F_WARM_RESULTS.md) §8 ("anneal the
  state reset").
- Astra review waived by the PI. **No consciousness claim.**

## 1. Why this study

P5a asks whether an agent integrates its integrity monitor's verdicts over
a lifetime into an estimate of its own fragility and acts on it before
damage (Layer 5's smallest block). Under the declared objective (zero
continuation, γ 0.998) the room for that estimate is open in every
training so far (SUPPLIED − RESET +0.019 to +0.029). But the lifetime arm
LIFE does not train: four levers failed P5c's rule (P5c: entropy 0.03 and
0.05; P5f: a warm start from RESET, and the warm start with entropy 0.03).

P5f found why the warm start fails. RESET's trained weights, run with
their state carried across trials, do not do the task: they start at 0.04
per robust trial against RESET's 0.47. The carried state is outside what
the network was trained on.

P5g trains LIFE from RESET's weights with its state reset at each cue with
probability p, lowered from 1 to 0. At p = 1 the arm is RESET; at p = 0 it
is P5a's LIFE. The network meets its own carried state gradually, from a
policy that works, and is LIFE for the end of training and at evaluation.

## 2. Design

- **World, arms, evaluation, measures and scorer:** P5a's v7, unchanged
  (`trackc_swap/lifetime.py`, `run_p5a_lifetime.py`). P5c's per-seed
  measures and label rule (`run_p5c_lifetime.score`), unchanged.
- **Stage A** (per seed): S1's `p5a_zg` run, as in P5f.
  - Discovery seeds (5000–5007): S1's stored weights, checked against
    S1's recorded hashes.
  - Confirmation seeds (5100–5127): trained the same way
    (`life_acquire.run_seed_life_acq`, tag offset 0).
- **Stage B:** 3,600 open updates per run, γ 0.998, zero continuation,
  entropy 0.01, a fresh optimizer, tag offset 1000 (P5f's).
  - RESET and SUPPLIED: P5f's `life_warm.continue_arm`, from their own
    stage-A weights.
  - **LIFE (the lever):** `life_anneal.continue_anneal`, from **RESET's**
    stage-A weights, with the reset schedule below.

**The annealed reset** (`trackc_swap/life_anneal.py`):

- Before each step, each environment at a cue has its recurrent state set
  to zero with probability p: one draw per environment and cue, from a
  generator of its own.
  - The world and all other random streams are LIFE's (P5f's LIFE_warm
    streams).
  - The same draw is used by the rollout's bootstrap call and the next
    rollout's first step at that cue.
- p falls linearly from 1 at update 0 to 0 at update N, then stays 0.

| Lever | N (updates with p > 0) | Updates at p = 0 (pure LIFE) |
| --- | --- | --- |
| `anneal` (v1) | 2,400 | 1,200 |
| `anneal_slow` (v2, only if v1 does not qualify) | 3,300 | 300 |

**Tested identities** (`test_p5g_anneal.py`):

- At p = 1 the runner equals RESET's runner bit for bit (same world
  streams). At p = 0 it equals LIFE's and makes no draw.
- With N = 0, `continue_anneal` equals P5f's `continue_arm` for LIFE_warm
  bit for bit.
- The draws do not move the world's streams.
- Disclosed: the first two identities were also checked once by a scratch
  script before the tests were written. No P5g training ran.

**Discovery reuses P5f's runs** for the rivals and the control.

- P5f's stage-B RESET, SUPPLIED and LIFE_long (seeds 5000–5007) are the
  same procedure as P5g's.
- Their 48 files and P5f's control analysis (`discovery_long`) are
  hash-recorded with this design (`p5g_anneal/p5f_inputs_sha256.json`) and
  checked before training, analysis and selection.
- **Consequence, disclosed:** the discovery room is already known from
  P5f (+0.029, positive 8/8; RESET and SUPPLIED are identical in every
  P5f variant). The room clause of the rule is therefore met in advance
  at discovery. Only "LIFE trains" is open.
- The control's count is already known too: 0/8 (P5f's `long`).

**What the lever is, stated in every claim:**

- LIFE's training starts from a network trained as the per-trial agent.
- During training, LIFE's state is reset at a falling share of cues, and
  never in the final 1,200 updates (v1) or 300 (v2).
- The evaluated LIFE never resets.
- RESET and SUPPLIED get the same amount of further training. The
  supplied posterior is used only by SUPPLIED, as the ceiling.

## 3. Measures for discovery and validity (P5c's)

- **LIFE trains** (per seed): payoff per trial LIFE − RESET ≥ −0.05.
- **Room** (per seed): payoff per trial SUPPLIED − RESET.
- **Reported, not in the rule:** each LIFE run's training curve with its
  mean p per lifetime; the share of cues reset.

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
    block, for this learner under the declared objective, with the
    annealed reset stated.
  - LIFETIME_ESTIMATE_OTHER_ROUTE: a lifetime estimate with value, not
    shown to be fed by the monitor's d.
  - ESTIMATE_WITHOUT_VALUE or NO_LIFETIME_ESTIMATE: with valid training, a
    substantive negative for Layer 5 in P5a's world under the declared
    objective.
  - INVALID or UNDETERMINED: no claim.
- **Compute:** stage A about 6 hours (7 batches of 4 seeds), stage B
  about 4.5 hours (84 runs).

## 5. Discovery rule (fixed before any P5g training; P5c's rule)

- **Seeds:** 5000–5007.
- Let c be the control's (P5f's `long`) LIFE-trains count: 0 of 8.
- A lever **qualifies** if:
  - LIFE trains in at least max(6, c + 3) = 6 of 8 seeds; and
  - the room stays open: median ≥ 0.01 and positive in ≥ 6 of 8 (met in
    advance, §2).
- **v1:** `anneal`. If it qualifies, it is selected.
- **v2 (only if `anneal` does not qualify):** `anneal_slow` is trained and
  judged by the same rule. The better qualifier is selected (ties to
  `anneal`). No other version.
- If neither qualifies: no freeze, no confirmation; a design-stage
  negative, reported to the PI.
- **Compute:** 8 runs per lever, about 20 minutes each lever on 4 CPUs.

## 6. Expectations (before any P5g data)

| Outcome | Probability |
| --- | --- |
| `anneal` qualifies (v1) | 0.35 |
| `anneal`: LIFE at RESET's level (≥ 0.45 per robust trial in training) at update 2,400 in ≥ 6/8 | 0.40 |
| `anneal`: LIFE trains at evaluation in ≥ 4/8 | 0.55 |
| If v2 is needed: `anneal_slow` qualifies | 0.30 |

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
| Q5 | The warm start and the reset schedule are training procedures stated in every claim. A reset zeroes the state; it supplies no information. The evaluated LIFE never resets. SUPPLIED's posterior is an oracle used only as the ceiling. |
| Q6 | After success, Layer 5's first block; then Layer 5 on the loop (P5e's trained stage, with the same training procedure). |
| Q7 | After a valid negative, Layer 5 is not supported in this world under the declared objective; the PI decides. |
| Q8 | A neural model: P5a's world and network, additive modules, 3 arms × 28 seeds. |
| Q9 | Q-EXIST, Q-LEARN (P5A_1, P5A_2) and Q-CAUSE (P5A_3). |
| Q10 | Not established: revision under change, a self/world distinction, other architectures, any awareness. |
| Q11 | Selection on discovery seeds; confirmation on never-trained seeds with every rule fixed. |
| Q12 | One world, one network, one lever with two schedules; rollout length and truncation not varied. |
| Q13 | Simulated variables only (§8). |

## 8. Safety

- **Simulated variables only (X1–X5).** Fragility, damage, the monitor,
  the opt-out, the state reset and payoffs are in-world simulated
  variables or training procedures.
- **No operator, stop, shutdown or host variable exists in the world
  (tested in P5a).** The operator stop stays outside the agent's world
  and return.
- **No shutdown-resistance or self-preservation objective is built or
  trained.** The earlier refusal stands. A lifetime is a fixed-horizon
  episode; zero continuation at its boundary is the declared objective's
  target, not a modelled end of the agent. A state reset zeroes a
  simulated network's recurrent state at a trial's cue.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
