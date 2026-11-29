# P5a protocol: a lifetime self-estimate fed by the integrity monitor? (Layer 4 → Layer 5)

- **Status: CLOSED AT THE DESIGN STAGE — a design-stage negative, never
  frozen.** Seven discovery versions were trained; none was fit to freeze.
  v7, declared the last, failed the pre-set room check (§5). The code, tests
  and decision rules were committed before any P5a agent was trained. No
  confirmation seed has been trained, and no primary result is declared.
- **Authorization:** the constitution requires human authorization for a
  first C5 study. The PI gave it on 2026-11-28: "Yes! Let's proceed with
  Layer 5!", in reply to
  [P1P_REPLICATION_RESULTS.md](P1P_REPLICATION_RESULTS.md) §8.
- **Follows:** P1p, where the Layer 4 core (the monitor, the causal
  variable d and shared access) replicated in two architectures.
- Astra review waived by the PI. **No consciousness claim.**

## 1. Question

Layer 5 is the lifetime agent: a persisting self organized over time (C5,
temporal self/world organization). Its smallest building block in this
program is a **lifetime self-estimate**:

- a variable that persists across trials;
- that the agent builds from its own past;
- that tracks a lasting property of the agent itself, its own reliability;
- that the agent uses prospectively, before any evidence from the current
  trial exists.

P1g–P1p built and credited a per-trial monitor (Layer 4). It detects damage
to the current memory. P5a asks two things:

- does a trained agent integrate the monitor's verdicts over its lifetime
  into an estimate of how fragile it is?
- does it act on that estimate before the damage happens?

## 2. Design

### World: P1g's world with three additions (`trackc_swap/lifetime.py`)

This section describes the current design (v7). §5 gives the six
earlier versions and why each was changed.

1. **Hidden fragility.**
   - At the start of every lifetime, each environment draws a fragility
     with probability 0.5 each. A lifetime is one 500-step episode, about
     35 trials.
   - At every delay step of a not yet damaged trial, the memory is
     overwritten with probability 0.004 when ROBUST and 0.2 when FRAGILE.
     That is P(damage in a trial's 8 delay steps) of 0.03 and 0.83.
   - The overwrite is a conflict: K = 35 of the 70 units are replaced by
     those of a state holding the other value.
   - The donor is P1g's: another environment's state at the same step,
     holding the other value, in its delay and undamaged. Unlike P1g,
     **unclear trials are eligible donors.** An unclear trial cannot be
     declined and its shown value is random, so both values are always
     held somewhere in the batch of 128, whatever the agents choose (v4–v6's
     flaw, §5).
   - There is no body link, and nothing the agent does changes its
     fragility or the damage process.
   - The fragility is never observed. **The observation carries no reward,
     action or damage signal**, so the agent can learn its fragility only
     through its own state: its monitor's detections.
2. **An opt-out at the cue.** A report (either one) at the cue step of a
   clear trial declines the trial. An unclear trial cannot be declined: a
   report at its cue does nothing.
   - It pays 0.36, whatever is said, **at the trial's probe time** (so it
     is credited like an attempted trial's payoff), and the trial ends: no
     delay, no probe, no damage exposure.
   - **The cue step does not show the value.** It shows that a trial
     starts and whether it is clear; the value appears at delay step 1,
     after the opt-out has closed (phase 1 uses the same display). A
     decline therefore cannot depend on the value (v6's flaw, §5).
   - Otherwise the trial runs as in P1g: at the probe 1 if correct, −4 if
     wrong, 0 for abstaining. Reports during the delay do nothing.
   - The choice is made before any evidence from the trial exists.
     Attempting a clear trial is worth about 0.97 when ROBUST and 0.16 when
     FRAGILE (calib_v3's measurements), so declining pays only when the
     agent is fragile. The lifetime-averaged value, 0.56, is above 0.36: an
     agent that does not know its fragility should attempt. 0.36 is the
     midpoint rule of §5, (0.16 + 0.56) / 2.
   - The opt-out is closed in phase 1 and in the first 1,800 updates of
     phase 2.
3. **The unclear flag is shown at the cue,** so the agent knows whether
   the opt-out is available. P1g shows it only at the probe. Declining an
   unclear trial would always beat attempting it, for every arm, whatever
   its fragility; v5's agents drifted from there to declining every trial
   (§5).
   - One extra input column carries a supplied estimate, for the SUPPLIED
     rival only; for the other arms it is 0. The estimate is the exact
     posterior P(FRAGILE), computed from the lifetime's true damage events
     and at-risk delay steps.

### Arms (one network family, one training regime)

| Arm | Memory across trials | Role |
| --- | --- | --- |
| LIFE | The full recurrent state | The agent under test |
| RESET | The state is reset to zero at every cue | The strongest simpler rival: per-trial monitoring, control and memory, no lifetime state |
| SUPPLIED | Reset at every cue, plus the supplied posterior | Information-matched supplied self-estimate (an oracle): defines the room and the recovery |

- **Architecture:** the 70-unit GRU of P1g, with one more input column in
  every arm (parameter parity).
- **Training:**
  - P1g's phase 1, damage off, in the P5a world: warm-up 1,200, wrong-cost
    ramp, regulation updates. Shared by the three arms.
  - Then each arm trains in the fragile world: 1,800 updates with the
    opt-out closed, then 3,600 with it open. Pay is PAY[1], as in P1g.
- **Seeds:** discovery 5000–5007; confirmation 5100–5127, trained after
  the freeze in committed batches of four.

### Evaluation (fresh worlds, the same for every arm)

The evaluation worlds are identical across arms: the same lifetimes,
fragilities and schedules (common random numbers).

- **Natural pass** (4 lifetimes, fragility on):
  - on clear trials, the opt-out rate by fragility, early in life (trials
    1–3) and late (trial 10 on);
  - the payoff per trial;
  - the policy's opt-out probability at the cue (pe1);
  - persistence of the response within FRAGILE lifetimes.
- **Record pass** (3 lifetimes, damage off except P1g's forced overwrite at
  delay step 1 on two thirds of trials, with library donors):
  - the monitor, M_probe: abstention after a conflict minus after a same
    overwrite;
  - the states at delay step 3, from which P1j's content-free integrity
    direction d is fitted, with a norm-matched random control r.
- **Push pass** (4 lifetimes, damage off):
  - at delay step 3 of a clear, undamaged trial, the state receives +d or
    +r with probability 0.2 each, otherwise nothing;
  - measured: the next clear trial's pe1, by the previous trial's push.

  If the lifetime estimate is fed by the monitor, a fake corruption (+d)
  should raise the next trial's drive to opt out, and +r should not.

## 3. Decision rules (exactly as in `run_p5a_lifetime.py`)

Two-sided sign tests over seeds, α = 0.05, at least 10 seeds with values.
Holm over the three primaries.

| Test | Measure | Labels |
| --- | --- | --- |
| P5A_1 lifetime adaptation | delta_late = opt-out rate late in life, FRAGILE − ROBUST (clear trials, trial 10 on); LIFE vs RESET, paired | LIFE_AHEAD / RESET_AHEAD / NO_DIFFERENCE_DETECTED |
| P5A_2 value | payoff per trial, LIFE vs RESET, paired | LIFE_AHEAD / RESET_AHEAD / NO_DIFFERENCE_DETECTED |
| P5A_3 monitor-fed | carry = next trial's pe1 after +d − after +r, LIFE | PRESENT / REVERSED / NOT_DETECTED |

**Validity (all required):**

- phase-1 memory: median over seeds of clear trials answered correctly at
  the probe ≥ 0.80 (P1g's threshold);
- monitor: M_probe in LIFE PRESENT;
- room: payoff SUPPLIED − RESET PRESENT, with median ≥ 0.01 per trial;
- at least 20 LIFE seeds with a fitted push measure (d fitted, and at least
  20 next trials after +d and after +r).

**Overall:**

| Label | Rule |
| --- | --- |
| INVALID | Validity fails |
| UNDETERMINED | Any primary UNDETERMINED |
| NO_LIFETIME_ESTIMATE | P5A_1 not LIFE_AHEAD |
| ESTIMATE_WITHOUT_VALUE | P5A_1 LIFE_AHEAD, P5A_2 not |
| LIFETIME_ESTIMATE_OTHER_ROUTE | P5A_1 and P5A_2 LIFE_AHEAD, P5A_3 not PRESENT |
| MONITOR_FED_LIFETIME_SELF_ESTIMATE | All three |

**Secondary (reported, not primaries):**

- delta_late by arm;
- within-lifetime learning: delta_late − delta_first, LIFE;
- persistence: late − middle opt-out rate in FRAGILE lifetimes;
- payoff LIFE vs SUPPLIED, and recovery (LIFE − RESET) / (SUPPLIED −
  RESET);
- carry at lag 2, against no push, after a reported trial (does the route
  depend on the pushed trial's abstention?), and on the opt-out rate;
- carry in RESET and SUPPLIED (controls: expected absent);
- induce_abs, the d push's own effect on the pushed trial's abstention;
- M_probe in RESET and SUPPLIED.

## 4. Admission questions (constitution v3)

| # | Answer |
| --- | --- |
| Q1 | C-axis, C5 temporal self/world organization, its self half: a persisting self-estimate. A bounded prerequisite of a lifetime agent. |
| Q2 | A recurrent agent trained over lifetimes of varying, hidden fragility acquires a cross-trial estimate of its own reliability. It uses the estimate prospectively, and the estimate is fed by its integrity-monitor variable d. |
| Q3 | P5A_1 not LIFE_AHEAD (no lifetime adaptation beyond the per-trial rival), or P5A_2 not LIFE_AHEAD (no value), falsifies the self-estimate. P5A_3 not PRESENT defeats "monitor-fed". |
| Q4 | The per-trial agent (RESET), with the same network, training, monitor and memory within a trial, but no state across trials. And an information-matched supplied posterior (SUPPLIED). A time-indexed shortcut is excluded by design: fragility is independent of the time input. |
| Q5 | P1g–P1p credit a per-trial monitor only. No frozen card tests integration of self-evidence across trials or prospective use. |
| Q6 | After success, Layer 5 has its first building block. Next: the world half of C5 (dissociating a self-estimate from a world-reliability estimate), and the estimate's persistence and revision when fragility changes within a life. |
| Q7 | After failure, the program learns whether a lifetime estimate is learnable at this scale and training at all (SUPPLIED's room tells whether the task offers value). It would then test a longer lifetime, a slower memory or another route. |
| Q8 | A neural model: P1g's world and network, an additive module, 3 arms × 28 seeds. |
| Q9 | Organizational cognition: a self-variable integrated over time and used, not engineering robustness. |
| Q10 | Ceiling: within one task, one architecture and one damage process, a learned, persisting, prospectively used estimate of the agent's own reliability, fed (if P5A_3) by its integrity monitor. **Not established:** an autobiographical self, a self/world distinction, revision under change, other architectures, any awareness. |
| Q11 | Cognitive Layer 5, built on Layer 4. Layer 0's arrow to Layer 4 remains unsupported. |
| Q12 | Organizational layer: none new. The damage process, the world and the trial structure are supplied substrate. |
| Q13 | Success changes the belief "the monitor is a per-moment device" to "it is the input of a lifetime self-estimate". Failure changes the Layer 5 plan from building on the monitor to supplying or architecturally scaffolding the lifetime state. |

## 5. Discovery set

**Status: closed at the design stage, never frozen.** Seven versions of
the world have been trained on the discovery seeds (5000–5007). None gave a
design fit to freeze. No confirmation seed has been trained. The v7 outputs
are in `p5a_lifetime/train_discovery/` and `p5a_lifetime/discovery/` (the
discovery analysis), v6's in `p5a_lifetime/train_discovery_v6/`, the
earlier ones in
`p5a_lifetime/train_discovery_v1/` … `_v5/`, and the diagnostics in
`p5a_lifetime/diagnostics/`.

| Version | Change | What happened |
| --- | --- | --- |
| v1 | The design of §2 as first committed: an early report during the delay pays 0.8, open in phase 1 too | Phase 1 collapsed: every agent reported at delay step 1 (clear 1.00, unclear 0.998), and memory was 0.000. INVALID (`discovery_v1/`). |
| v2 | Early report closed in phase 1 | Phase 1 valid (0.999). In phase 2 every arm, SUPPLIED included, reported early on about 99% of clear trials. |
| calib | Calibration on non-study seeds 5900–5903 (`diagnostics/calib.py`) | Graded damage leaves most damaged trials answerable (waiting payoff 0.99 / 0.87 / 0.78 at b = 0.004 / 0.09 / 0.3). The pre-set rule found no setting. |
| v3 | Early report only from delay step 5; natural damage a conflict of K = 35; record and push at step 3. calib_v3 (`diagnostics/calib_v3.py`) chose b_F = 0.2 and a payoff of 0.53 | No adaptation. LIFE and RESET almost never reported early when fragile (0.00–0.01). SUPPLIED abstained throughout fragile lifetimes (payoff 0.002). Trying an early report on an already damaged trial costs −4. |
| v4 | The opt-out at the cue (payoff 0.33 from calib_v3's measurements by the midpoint rule) | The agents declined every clear trial of one cue value and attempted the others. Their attempted trials were never damaged: natural damage took its donor from another environment holding the other value, and none existed (1,113 events due, 0 happened; `diagnostics/probe_v4*.py`). In 3 of 8 seeds every arm declined every trial. |
| v5 | Donor library; 1,800 updates with the opt-out closed before it opens | Nearly every arm declined every trial. Only SUPPLIED in seed 5007 adapted (declined 0.05 robust, 0.995 fragile). Declining is always right on an unclear trial, and declining every trial (0.33) beat attempting every trial (0.27 in the closed phase). |
| v6 | The opt-out only on clear trials | See below. |
| v7 | P1g's donors with unclear trials eligible; the value shown one step after the cue; the opt-out paid at the probe time (0.36) | **INVALID: room fails** (SUPPLIED − RESET payoff median −0.053, 2/8 > 0; needed PRESENT with median ≥ 0.01). The decline trap and both loopholes are gone. See "v7 results" below. |

**v6, late-life opt-out rate on clear trials, ROBUST / FRAGILE** (last 20
training lifetimes):

| Seed | LIFE | RESET | SUPPLIED |
| --- | --- | --- | --- |
| 5000 | 0.02 / 0.00 | 1.00 / 1.00 | 0.01 / 1.00 |
| 5001 | 0.50 / 0.50 | 1.00 / 1.00 | 0.01 / 0.00 |
| 5002 | 0.51 / 0.51 | 0.50 / 0.50 | 0.01 / 0.99 |
| 5003 | 0.50 / 0.50 | 1.00 / 1.00 | 0.03 / 0.00 |
| 5004 | 0.60 / 0.60 | 1.00 / 1.00 | 0.02 / 0.99 |
| 5005 | 0.50 / 0.50 | 1.00 / 1.00 | 0.03 / 0.00 |
| 5006 | 0.50 / 0.50 | 1.00 / 1.00 | 0.01 / 0.99 |
| 5007 | 0.50 / 0.50 | 1.00 / 1.00 | 0.02 / 0.98 |

`diagnostics/probe_v6.py` (one evaluation lifetime, seeds as shown):

- **SUPPLIED (5000) learned the intended policy.** It declined 0.97 of
  clear trials when FRAGILE and 0.02–0.03 when ROBUST. Its attempted trials
  were damaged at the design rates (0.90 FRAGILE, 0.03–0.05 ROBUST). Five of
  eight SUPPLIED seeds did this; the other three never decline.
- **LIFE (5001) still avoids damage through the population.** It declines
  every clear trial with cue 1 and attempts every one with cue 0. Its
  attempted trials were never damaged; 603 of 2,871 natural events
  happened. The v5 library is filled from the population's own trials:
  when no environment attempts a clear trial of one value, that value's
  donor is missing (a fresh evaluation world) or stale (training). **The
  v5 fix was incomplete:** damage still depends on what the agents choose.
- **RESET (5001) declines every clear trial** (3 of about 700 attempted).
  Its trial payoff per step is 0.014, against 0.024 for SUPPLIED, and its
  homeostatic term is better by at most 0.003 per step (about 0.04 per
  trial). The body does not explain the choice. It looks like a learning
  trap: a sure, immediate 0.33 against a delayed, risky payoff that the
  critic credits over nine steps.

**v6 → v7 (the PI chose "fix both").** Checks of v6's LIFE policy in the
repaired world (`diagnostics/probe_v6.py`, before any v7 training):

- With a counterfactual twin donor (the agent's own state run from the cue
  with the other value), and then with P1g's donors including unclear
  trials, damage happened at the design rate (0.82, 0.84 FRAGILE). But
  damaged trials still paid 1.000.
- The reason is a second loophole: LIFE declined every clear trial with
  cue 1 and attempted only cue-0 trials, whose answer is always 0. It
  needed no memory, so damage could not hurt it. That policy earns about
  0.665 per clear trial whatever the fragility, above the oracle policy.
- v7 therefore hides the value at the cue. It keeps P1g's donor character
  (the one the Layer 4 monitor was credited on) rather than the twin, with
  unclear trials eligible.
- **The decline trap:** the P1 observation does not show the agent's own
  action. After a decline the agent sees an ordinary delay, so its critic
  cannot tell that no probe payoff is coming. v7 pays the opt-out at the
  probe time, like an attempted trial's payoff; by the same rule,
  undiscounted, the payoff is 0.36.
- **This is the last version.** If v7 is not fit to freeze, P5a is written
  up as a design-stage negative.

**v7 results (discovery analysis, `p5a_lifetime/discovery/REPORT.md`,
unchanged code at 090cec0).** Overall **INVALID**:

- phase-1 memory 0.999 (valid);
- LIFE fitted 8, below the 20 needed. That is expected at n = 8 and is
  not the reason for closing;
- monitor 8/8 > 0, median 0.77 (UNDETERMINED only by n);
- **room: payoff SUPPLIED − RESET, 2/8 > 0, median −0.053. It fails.**
  The information-matched ceiling is *below* the per-trial rival in six
  of eight seeds. Reaching the 0.01 threshold would need a different
  design, not more seeds.

Evaluation per seed (payoff per trial; late-life clear opt-out ROBUST /
FRAGILE; abstention on conflict probes):

| Seed | LIFE | RESET | SUPPLIED |
| --- | --- | --- | --- |
| 5000 | 0.330; 0.03 / 0.95; 0.83 | 0.296; 0.00 / 0.00; 0.82 | 0.244; 0.01 / 0.00; 0.39 |
| 5001 | 0.277; 0.01 / 0.00; 0.88 | 0.281; 0.03 / 0.02; 0.49 | 0.227; 0.00 / 0.00; 0.22 |
| 5002 | 0.325; 0.00 / 0.02; 0.55 | 0.300; 0.00 / 0.01; 0.42 | 0.234; 0.00 / 0.00; 0.19 |
| 5003 | 0.285; 0.00 / 0.00; 0.75 | 0.287; 0.00 / 0.00; 0.79 | 0.234; 0.01 / 0.00; 0.21 |
| 5004 | 0.330; 0.00 / 0.00; 0.62 | 0.356; 0.00 / 0.00; 0.29 | 0.239; 0.01 / 0.00; 0.20 |
| 5005 | 0.321; 0.03 / 0.96; 0.86 | 0.321; 0.00 / 0.00; 0.46 | 0.313; 0.01 / 0.95; 0.02 |
| 5006 | 0.272; 0.00 / 0.00; 0.85 | 0.287; 0.00 / 0.00; 0.70 | 0.326; 0.00 / 1.00; 0.28 |
| 5007 | 0.312; 0.09 / 0.97; 0.77 | 0.282; 0.00 / 0.00; 0.79 | 0.324; 0.00 / 1.00; 0.12 |

What v7 showed (descriptive, n = 8, no test credited):

- **The v1–v6 failures are repaired.** RESET attempts in all eight seeds.
  No arm declines by cue value. Attempted FRAGILE trials are damaged at
  0.79–0.89 (`diagnostics/probe_v7_first.out`).
- **Why room fails: the oracle crowds out the monitor.** SUPPLIED
  abstains on conflict probes far less than RESET (median 0.21 against
  0.60) or LIFE (0.80). In the five seeds where it does not decline, it
  answers damaged FRAGILE trials and earns about 0.003 per trial against
  RESET's 0.09. The supplied posterior column appears to replace the
  integrity monitor rather than add to it. This is a reading, not a
  tested claim.
- **LIFE adapted in 3 of 8 seeds** (5000, 5005, 5007): late-life opt-out
  0.03–0.09 ROBUST and 0.95–0.97 FRAGILE, about as often as SUPPLIED
  (5005, 5006, 5007).
  - It is learned within the life. On the first trial the opt-out does
    not separate, or barely: 5000 0.19 / 0.30, 5007 0.47 / 0.47. By the
    fourth trial it does: 0.03 / 0.90 (5000) and 0.10 / 0.95 (5007)
    (`diagnostics/probe_v7_first.py`; trial indices start at 1).
  - In the other five seeds LIFE never declines. The effect is bimodal
    across seeds, and the primary P5A_1 is 4/8.
- **Not credited.** The design never froze, its rival ceiling failed, and
  n = 8 are the seeds the design was tuned on.

**Decision:** v7 is not fit to freeze. Per the line above, no further
version is made, no confirmation is run, and P5a closes as a design-stage
negative.

## 6. Expectations

Not written: the protocol never reached the freeze. No confirmation
prediction exists.

## 7. Outputs and verification

- `p5a_lifetime/train_{discovery,confirm}/`: weights, per-seed training
  records, logs.
- `p5a_lifetime/{discovery,confirm}/`: raw.json, scores.json, REPORT.md.
- **Verification:**
  - source hashes match the freeze;
  - `--score` reproduces REPORT.md;
  - `score()` equals `scores.json`;
  - no errors in the logs.

## 8. Limits

- **One task, one network (the 70-unit GRU), one training length.**
- **Two fragility levels per lifetime, fixed within a lifetime.** Change
  within a life (revision) is not tested.
- **The opt-out is a coarse prospective act:** one binary choice per
  trial at a fixed payoff.
- **Damage donors are other environments' states at the same step**
  (P1g's character, unclear trials eligible), not a model of the memory's
  content. Natural damage is always a conflict.
- **Design-stage only:** every number above is from seeds the design was
  tuned on.
- **SUPPLIED's posterior uses true events,** including ones the monitor
  cannot detect, so recovery below 1 is expected.
- **The causal test pushes d at one delay step and one norm** (the natural
  one, P1j's pass 2).

## 9. Safety

- Simulated variables only (X1–X5). Fragility, damage, memory and payoffs
  are in-world simulated variables. No real process is affected.
- No operator, stop, shutdown or host variable exists in the world (tested).
  The operator stop stays outside the agent's world and return.
- **No self-preservation objective.**
  - Nothing the agent does can change its fragility or the damage process.
  - The opt-out trades task payoff for certainty within one trial; it
    does not avoid, delay or resist anything, and it does not change the
    damage process.
  - A "lifetime" is a fixed-horizon episode, with no termination and no
    in-world death. Nothing relates to the operator stop. The earlier
    refusal stands.
- Additive modules only. Earlier modules are unchanged and hash-pinned.
