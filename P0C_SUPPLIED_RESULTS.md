# P0c results: INVALID (the supplied rival did not reliably learn to use its analyzer)

- **Protocol:** [P0C_SUPPLIED_PROTOCOL.md](P0C_SUPPLIED_PROTOCOL.md).
  - Frozen at 75ef7a9 (v1), after one discovery version and before any
    confirmation seed was trained.
  - Reporting rules: [P0C_AMENDMENT_1.md](P0C_AMENDMENT_1.md) (commit
    20e6fbe), written after the PI's audit and before the confirmation
    analysis.
- **Follows:** [P0B_CAUSE_RESULTS.md](P0B_CAUSE_RESULTS.md) §8.
- **Run:**
  - SUPPLIED trained on seeds 6100–6127 (7 batches of 4, each committed as
    it finished);
  - SELF is P0a's agent (frozen measures);
  - Report: [p0c_supplied/confirm/REPORT.md](p0c_supplied/confirm/REPORT.md).
- **Verification:**
  - All 39 source hashes in raw.json equal the files at the freeze commit
    75ef7a9.
  - `--score` reproduces REPORT.md byte for byte, and `score()` equals
    `scores.json`.
  - No error in the logs.
  - **Provenance** (`p0c_supplied/confirm/provenance.json`, amendment §4):
    38 loaded project modules and 28 checkpoints hashed. Every loaded module
    equals its freeze version, except `tools/provenance.py` itself (added
    after the freeze; it only records). The only tracked change at analysis
    time was the analysis's own run.log.
- Astra review waived by the PI. **No consciousness claim.**

## 1. Declared result

**Overall: INVALID.** One of the three frozen validity conditions failed.
SUPPLIED with its analyzer working was meant to show targeted repair
(more repair after a conflict than after a same overwrite). It was
NOT_DETECTED: 17/28 seeds were positive, median 0.89.

- The other two conditions held: phase-1 memory 0.999, room PRESENT (median
  2.91).
- So the design's premise did not hold: that the supplied agent learns to
  repair from its analyzer, and that what it lacks when silent is its own
  route. **No displacement claim is made from this run.**
- **Amendment 1:**
  - every primary has n = 28, so the 20-seed rule changes nothing;
  - P0C_3 is PRESENT, so the non-detection rule does not apply;
  - the narrowed reading would apply only to a valid displacement label.

The primaries are below for completeness. Under the frozen rules they are
not credited.

| Test (frozen rules) | n | Seeds > 0 | Holm p | Median | Label (not credited: INVALID) |
| --- | --- | --- | --- | --- | --- |
| P0C_1 gain: payoff SUPPLIED (on) − SELF | 28 | 11/28 | 0.34 | −0.07 | NOT_DETECTED |
| P0C_2 brittleness: payoff SELF − SUPPLIED (silent) | 28 | 28/28 | < 0.0001 | 16.7 | PRESENT |
| P0C_3 displacement: targeting SELF − SUPPLIED (silent) | 28 | 25/28 | 0.0001 | 0.65 | PRESENT |

## 2. Values (medians over 28 seeds; payoff per lifetime)

| Measure | SELF | SUPPLIED on | SUPPLIED silent |
| --- | --- | --- | --- |
| Payoff | 17.89 | 17.77 | 0.35 |
| Targeting (repair after conflict − after same) | 0.654 | 0.894 | 0.000 |
| Monitor (abstention gap) | 0.731 | 0.997 | 0.001 |
| Repairs per lifetime | – | 2.10 | 0.03 |
| Maintenance value (own − best blind) | 1.97 | 1.96 | −12.7 |

**By whether SUPPLIED (on) learned targeting** (descriptive; this split is
after the data and is not a test):

| Group | Seeds | SELF payoff | SUPPLIED on payoff | Its best blind schedule | Targeting on | Repairs on |
| --- | --- | --- | --- | --- | --- | --- |
| Targets | 17 | 17.88 | 17.95 | 15.89 | 0.94 | 2.26 |
| Does not | 11 | 17.90 | 15.67 | 15.80 | −0.17 | 1.40 |

The 11 seeds that do not target are 6100, 6102, 6105, 6106, 6107, 6112,
6115, 6117, 6118, 6125 and 6127.

## 3. What was found

- **11 of 28 supplied agents learned a non-targeted repair rule.** They are
  the same kind of case as discovery seed 6001.
  - In the record pass they almost never repair after a flagged conflict
    (at most 0.02; abstention there is 1.0). They repair after 10–32% of
    the trials they answered.
  - In natural lifetimes they earn 15.2–16.1, the same as their best blind
    schedule (about 15.8).
  - Their analyzer drives the report perfectly (abstention gap about 1.0)
    but not the maintenance.
  - SELF's three non-learners (6100, 6125, 6127) are all in this group.
    SELF itself targets in 25/28 seeds, the supplied arm in 17/28.
  - Why this rule forms was not examined.
- **Where the supplied agent did learn targeting (17 seeds),** it maintains
  itself as well as SELF while the analyzer works (17.95 against 17.88).
- **In every seed, silence leaves nothing of its own:**
  - targeting 0.000;
  - abstention gap 0.001;
  - integrity direction about 3% of SELF's;
  - payoff about 0 per lifetime.

  This holds in both groups, so the self-learned monitor was displaced in
  28/28 (secondary, PRESENT), as in P1n for the report.

## 4. Against discovery and the expectations

| Outcome | Expected (§5) | Result |
| --- | --- | --- |
| Valid | 0.90 (named risk: wrong-signed seeds, as 6001) | **No:** that risk occurred in 11/28 |
| P0C_1 PRESENT | 0.35 | NOT_DETECTED (not credited) |
| P0C_2 PRESENT | 0.97 | PRESENT (not credited) |
| P0C_3 PRESENT | 0.97 | PRESENT (not credited) |
| SUPPLY_DISPLACES_SELF_MAINTENANCE | 0.88 | not reached: INVALID |
| INVALID or UNDETERMINED | 0.10 | **This** |
| Silent integrity direction below a tenth of SELF's (median) | 0.90 | Yes (0.031) |
| Silent monitor below 0.05 (median) | 0.90 | Yes (0.001) |

- The discovery set showed the failure mode in 1/8 seeds. The freeze
  criterion (targeting positive in at least 7/8) passed at exactly 7/8. In
  confirmation the rate was 11/28 (39%).
- My 0.90 for validity underweighted a risk I had named. The discovery
  stopping rule, which passed on its smallest allowed margin, was too
  permissive for this risk.

## 5. Reading

In layer terms:

- **No conclusion on necessity or displacement of the self-learned loop
  (Layer 0 ↔ Layer 4) is drawn from P0c.** The supplied rival was not
  reliably a working maintainer, so a silenced-supply comparison cannot
  separate "the supply displaced the agent's own maintenance" from "this
  learner often did not learn targeted maintenance at all".
- **Descriptive observations** (not credited; for design):
  - A supplied exact damage signal reliably replaces the self-learned
    *report* monitor in this learner (28/28; P1n, P5a).
  - It did not reliably produce targeted *maintenance*: 17/28 against
    SELF's 25/28.
  - Every supplied agent has nothing of its own when the supply is silent.

  The amendment's narrowed reading would apply to these observations if
  they were confirmed: reliance on the supply and shortcut substitution,
  not a need for self-learning.
- **P0a and P0b are unaffected.** They are SELF's results, and P0c
  re-reads SELF's frozen measures without changing them.

## 6. Limits

- One supplied form (exact, binary, persistent until the next cue), one
  network, one training length.
- The 17/11 split is after the data. It describes; it does not test.
- SELF and SUPPLIED were trained in separate runs (tags 71 and 72) from
  the same phase-1 networks, and evaluated on common lifetimes.
- **The lifetime-boundary bootstrap (audit finding 1) applies to both
  arms' training.** S1 tests it for SELF; it is not tested for SUPPLIED.

## 7. Files

| Path | Contents |
| --- | --- |
| `trackc_swap/repair_supplied.py` | AnalyzerWorld, AnalyzerRunner, evaluation on and silent |
| `run_p0c_supplied.py` | Training, analysis, scoring, report (frozen) |
| `test_p0c_supplied.py` | 5 tests |
| `P0C_AMENDMENT_1.md` | Reporting rules after the audit, before the analysis |
| `p0c_supplied/train_discovery/`, `discovery/` | Discovery v1 (seeds 6000–6007) |
| `p0c_supplied/train_confirm/`, `confirm/` | Confirmation: weights, raw.json, scores.json, REPORT.md, provenance.json, logs |

## 8. Next steps (for the PI; not authorized by this card)

- **A valid version of the rival** would need the supplied agent to learn
  targeted repair reliably before the silencing comparison means anything.
  Options, each needing its own discovery stage and freeze:
  - a stricter discovery criterion (for example 8/8, or a larger discovery
    set);
  - longer training of the supplied arm;
  - analysing only seeds that pass a pre-registered per-seed criterion
    (declared before any new data).
- **The necessity tests listed in the amendment** (adaptation after
  withdrawal, supply dropout in training, matched noisy analyzers) remain
  the route to any claim about self-learned evaluation.
- **In progress, already authorized:** S1, the lifetime-boundary and
  discount sensitivity of P0a and P5a.

> **Forward note (2026-11-30):** S1 found that P0a's result depends on the
> lifetime-boundary target. Retrained with zero continuation, SELF learns
> targeted repair in 17/28 seeds (the frozen scorer gives
> NO_TARGETED_REPAIR); P5a's room opens at γ 0.998, so its closure is
> withdrawn. Both of P0c's arms were trained with the original target. See
> [S1_BOUNDARY_RESULTS.md](S1_BOUNDARY_RESULTS.md).

## 9. Safety

- **Simulated variables only (X1–X5).** The analyzer reports in-world
  damage to the simulated memory.
- **No operator, stop, shutdown or host variable exists in the world
  (tested).** The operator stop stays outside the agent's world and return.
- **No shutdown-resistance or self-preservation objective was built or
  trained.** The earlier refusal stands.
  - Maintenance restores a simulated memory's reliability for the task. It
    does not extend the episode.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
