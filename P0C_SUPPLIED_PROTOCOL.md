# P0c protocol: does self-maintenance need a self-learned evaluator? (Layer 0 ↔ Layer 4, trained supplied rival)

- **Status: FROZEN** (v1, 2026-11-29) after one discovery version (§6),
  with expectations written (§5) before any confirmation seed was trained.
  The design (code, tests, decision rules) was committed at 6741066,
  before any SUPPLIED agent was trained.
- **Authorization:** the PI, 2026-11-29, "Proceed with the suggested next
  steps" ([P0A_REPAIR_RESULTS.md](P0A_REPAIR_RESULTS.md) §8, first step:
  "Q-NECESSITY for the self-learned monitor").
- **Follows:** P0a (MONITOR_DRIVEN_SELF_MAINTENANCE) and P0b (frozen at
  88edf0a: is the repair read off the integrity variable?).
  - P1n: a supplied damage analyzer displaces the self-learned monitor of
    the report (SUPPLY_DISPLACES_MONITOR).
  - P5a: a supplied posterior crowds the monitor out.
- Astra review waived by the PI. **No consciousness claim.**

## 1. Question

P0a's maintenance loop runs on an evaluator the agent learned itself.
Would the same network, trained with the damage information *supplied*,
build the same loop, and what does each route cost or gain?

> Trained with an exact damage analyzer as input, does the agent still
> develop its own damage-driven maintenance (so that it keeps maintaining
> itself when the analyzer falls silent)? Or does the supply displace it?

- If the supply displaces it, self-maintenance in this learner exists only
  where the evaluator is self-learned. A supplied evaluator gives a
  maintenance policy that fails with its supply.
- If the loop survives the supply, the self-learned evaluator is not what
  makes the loop.

## 2. Design (`trackc_swap/repair_supplied.py`)

- **SUPPLIED:** P0a's network, phase 1, closed and open phases and
  lengths, in AnalyzerWorld. That is RepairWorld plus one observed column,
  the analyzer.
  - The analyzer is 1 from the step after a conflicting overwrite of the
    trial's memory until the next cue, while the machine is not down.
  - It is exact: it reports the event the monitor has to infer. A
    same-value overwrite is not flagged.
  - The phase-1 network is P0a's (same seed, deterministic). Training
    worlds use tag 72 (P0a's SELF used 71).
- **SELF:** P0a's agents and their frozen measures (P0a raw.json; P0b
  raw.json for the integrity direction's norm).
- **Evaluation:** SUPPLIED with the analyzer on and silent (held at zero),
  on P0a's evaluation lifetimes, so random numbers are common with SELF.
  Passes per mode:
  - natural: payoff, repairs;
  - every scripted policy (never, every k, gauge);
  - record: monitor and targeting, and the integrity direction at the
    probe.
- **Seeds:**
  - discovery: 6000–6007 (SELF = P0a discovery v2);
  - confirmation: 6100–6127 (SELF = P0a confirmation), trained after the
    freeze in committed batches of four.

## 3. Decision rules (exactly as in `run_p0c_supplied.py`)

**Primaries, Holm over three** (two-sided sign tests over seeds):

- **P0C_1 gain:** payoff SUPPLIED (on) − SELF. PRESENT means the supply
  adds value while it works. REVERSED means the self-learned agent does
  better.
- **P0C_2 brittleness:** payoff SELF − SUPPLIED (silent). PRESENT means
  the supplied agent, deprived of its analyzer, does worse than the
  self-maintaining agent.
- **P0C_3 displacement:** targeting SELF − SUPPLIED (silent), record pass.
  PRESENT means the supply displaced the agent's own damage-driven
  maintenance.

**Validity (all required):**
- phase-1 memory median ≥ 0.8;
- room (P0a's: gauge − best blind schedule) PRESENT with median ≥ 0.5;
- SUPPLIED (on) targeting PRESENT: it learned to repair from its
  analyzer, so that what it lacks when silent is its own route.

**Overall label:**

| Label | When |
| --- | --- |
| INVALID | any validity condition fails |
| UNDETERMINED | a primary has fewer than 20 usable seeds |
| SELF_MAINTENANCE_SURVIVES_SUPPLY | P0C_3 not PRESENT |
| SUPPLY_DISPLACES_TARGETING | P0C_3 PRESENT, P0C_2 not |
| SUPPLY_DISPLACES_SELF_MAINTENANCE | P0C_3 and P0C_2 PRESENT |

P0C_1 is reported with the label. It says whether the self-learned route
costs anything while the supply works.

**Secondary** (not Holm-controlled):
- monitor displaced: SELF − SUPPLIED (silent) abstention gap;
- SUPPLIED's maintenance value (own − its best blind schedule), on and
  silent, against SELF's;
- SUPPLIED (silent) − SELF's never-repair payoff;
- SUPPLIED (on) − the gauge;
- the integrity direction's norm at the probe, SUPPLIED (silent) / SELF.

**Discovery and stopping rule:**
- "Fit to freeze" on seeds 6000–6007:
  - memory ≥ 0.8;
  - room positive in ≥ 7/8 with median ≥ 0.5;
  - SUPPLIED (on) targeting positive in ≥ 7/8.
- The primaries are not part of it.
- At most two versions. Any adjustment is disclosed and may not touch a
  primary's definition.

**Smoke run (disclosed):** the evaluation was run once on an untrained
16-environment SUPPLIED network, to check its mechanics. With the analyzer
column's weights at zero, on and silent are identical, as they must be.

## 4. Admission questions (constitution v3)

| # | Answer |
| --- | --- |
| Q1 | O-axis and C0: self-maintaining organization; whether its evaluator must be the system's own. |
| Q2 | Trained with an exact supplied damage analyzer, the agent does not build its own damage-driven maintenance, and fails when the supply stops. P0a's self-learned agent keeps its loop. |
| Q3 | P0C_3 not PRESENT defeats displacement. P0C_2 not PRESENT defeats "fails with its supply". |
| Q4 | The rival is the strongest supplied one: the same network, experience and training, with more exact information than the monitor. It is P1n's design. |
| Q5 | P1n tested the report, not maintenance. P0a's loop has not been compared with a supplied one. |
| Q6 | After displacement, self-maintenance in this learner requires a self-learned evaluator. The block is "a self-learned evaluator used to maintain its own substrate", not "maintenance on any damage signal". Next: Layer 5 built on the loop. |
| Q7 | If the loop survives the supply, the self-learned evaluator is not necessary for the loop's existence. The block reduces to "maintenance on damage information". |
| Q8 | Neural model: one new trained arm × (8 + 28) seeds; SELF from P0a. |
| Q9 | Organizational: whose evaluation drives the maintenance. |
| Q10 | Ceiling: in this task, network and training, a supplied evaluator displaces (or does not displace) self-maintenance. **Not established:** other supplies (a noisy or partial analyzer), other learners, any awareness. |
| Q11 | Cognitive Layer 4 (self-learned against supplied) for Layer 0 maintenance. |
| Q12 | The analyzer is supplied substrate, never a credited block. |
| Q13 | Displacement changes "maintenance needs damage information" to "maintenance needs the system's own evaluation". Survival changes it the other way. |

## 5. Expectations (written at the freeze, before any confirmation seed)

Confirmation: seeds 6100–6127, trained and analysed exactly as discovery.

| Outcome | Probability |
| --- | --- |
| Valid | 0.90 (risk: SUPPLIED seeds that learn repair with the wrong sign, as 6001) |
| P0C_1 gain PRESENT | 0.35 (NOT_DETECTED 0.60, REVERSED 0.05). SUPPLIED wins where SELF never learned (3 of P0a's 28) and loses where it learns the wrong sign. Elsewhere the two are within about 0.3 |
| P0C_2 brittleness PRESENT | 0.97 |
| P0C_3 displacement PRESENT | 0.97 |

| Overall label | Probability |
| --- | --- |
| SUPPLY_DISPLACES_SELF_MAINTENANCE | 0.88 |
| SUPPLY_DISPLACES_TARGETING | 0.01 |
| SELF_MAINTENANCE_SURVIVES_SUPPLY | 0.01 |
| INVALID or UNDETERMINED | 0.10 |

Secondary expectations:
- SUPPLIED (silent) keeps less than a tenth of SELF's integrity direction
  (median norm ratio): 0.90;
- its monitor (abstention gap) is below 0.05 (median): 0.90.

## 6. Discovery set (seeds 6000–6007)

| Version | Change | Fit to freeze | What happened |
| --- | --- | --- | --- |
| v1 | The design of §2–§3 (`train_discovery/`, `discovery/`) | **Yes**; frozen | Total displacement: silent, the supplied agent has no monitor, no targeting and no own maintenance |

**v1, per seed** (`discovery/REPORT.md`):

| Seed | Payoff: SELF / on / silent | Targeting: SELF / on / silent | Monitor: SELF / silent | Integrity direction norm, silent / SELF |
| --- | --- | --- | --- | --- |
| 6000 | 17.92 / 17.93 / −0.47 | 0.67 / 0.94 / −0.00 | 0.74 / 0.00 | 0.02 |
| 6001 | 17.97 / 15.92 / −0.78 | 0.71 / **−0.25** / 0.00 | 0.77 / 0.00 | 0.02 |
| 6002 | 18.14 / 17.81 / 2.39 | 0.72 / 0.72 / −0.00 | 0.77 / 0.00 | 0.02 |
| 6003 | 17.96 / 18.02 / 1.37 | 0.63 / 0.95 / 0.00 | 0.82 / −0.00 | 0.06 |
| 6004 | 17.95 / 17.98 / 2.85 | 0.78 / 0.99 / −0.00 | 0.81 / 0.00 | 0.11 |
| 6005 | 11.77 / 18.10 / −1.60 | 0.00 / 0.84 / −0.00 | 0.84 / −0.00 | 0.01 |
| 6006 | 17.89 / 17.61 / 0.16 | 0.24 / 0.78 / −0.00 | 0.17 / −0.00 | 0.02 |
| 6007 | 17.36 / 17.94 / −0.10 | 0.32 / 0.98 / −0.00 | 0.67 / −0.00 | 0.03 |

- **Fit to freeze:**
  - memory 1.000;
  - room 8/8, median 2.90;
  - SUPPLIED (on) targeting 7/8, median 0.89.
- **The primaries** (n = 8, so UNDETERMINED by construction):
  - gain 5/8 (median +0.02);
  - brittleness 8/8 (median 17.0 per lifetime);
  - displacement 8/8 (median 0.65).
- **With its analyzer, SUPPLIED maintains itself as well as SELF** (median
  payoff 17.94 against 17.93). It learns where SELF did not (6005).
  - 6001 learned a wrong-signed rule: in the record pass it repairs more
    after a same overwrite than after a conflict. It still earns 15.9.
- **Silent, it has nothing of its own:**
  - abstention gap 0.000;
  - targeting 0.000;
  - repairs 0.03 per lifetime;
  - integrity direction about 2% of SELF's.

  It reports into every damaged trial and earns about 0 per lifetime,
  11.4 below SELF's never-repair schedule. The supply displaced both the
  monitor (as in P1n) and the maintenance it would have driven.

## 7. Outputs and verification

- `p0c_supplied/train_{discovery,confirm}/`: weights, per-seed training
  records, logs.
- `p0c_supplied/{discovery,confirm}/`: raw.json, scores.json, REPORT.md,
  logs.
- **Verification:**
  - source hashes match the freeze;
  - `--score` reproduces REPORT.md;
  - `score()` equals `scores.json`;
  - no errors in the logs.

## 8. Limits

- **One supply** (exact, one column, conflict damage only). A noisy or
  partial analyzer could give a mixed result.
- **SELF and SUPPLIED train on different world draws** (tags 71 and 72),
  from the same distribution and the same phase-1 network.
- **Silent is a distribution shift** for SUPPLIED, as in P1n. That is the
  point of the test, not a flaw, but its loss is an upper bound on what the
  supply costs in ordinary use.
- **One network, one training length.**

## 9. Safety

- **Simulated variables only (X1–X5).** The analyzer reports in-world
  damage to a simulated memory.
- **No operator, stop, shutdown or host variable exists in the world
  (tested).** The operator stop stays outside the agent's world and
  return.
- **No self-preservation objective.** The reward is unchanged from P0a.
  The earlier refusal stands.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
