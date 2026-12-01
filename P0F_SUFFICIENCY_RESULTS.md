# P0f results: repair reads d jointly with the conflict's other state change

- **Protocol:** [P0F_SUFFICIENCY_PROTOCOL.md](P0F_SUFFICIENCY_PROTOCOL.md).
  - Design committed at a4276ba, before any P0f measure on a trained
    agent.
  - Frozen at 51cbf5e after discovery v1, before any confirmation measure.
    Nothing was changed after the freeze.
- **Follows:** [P0E_CAUSE_RESULTS.md](P0E_CAUSE_RESULTS.md) §8 (the
  optional, cheaper step). Authorized by the PI ("I authorize the next
  steps").
- **Run:** evaluation only.
  - Discovery: P0d's `ent` discovery agents (6104–6123).
  - Confirmation (primary): P0d's 28 confirmation agents (6300–6327).
  - Secondary: P0a's 28 confirmation agents (6100–6127).
  - Reports: [p0f_suff/confirm/REPORT.md](p0f_suff/confirm/REPORT.md),
    [p0f_suff/p0a/REPORT.md](p0f_suff/p0a/REPORT.md),
    [p0f_suff/discovery/REPORT.md](p0f_suff/discovery/REPORT.md).
- **Verification (each analysis):**
  - All 36 source hashes in raw.json equal the files at the design commit
    (discovery) or the freeze commit (confirmation, P0a set).
  - `--score` reproduces REPORT.md byte for byte, and `score()` equals
    `scores.json`.
  - No error in the logs. Provenance: modules equal their design or
    freeze versions; the tracked tree was clean. The discovery and
    confirmation checkpoints equal P0d's recorded hashes.
- Astra review waived by the PI. **No consciousness claim.**

## 1. Declared result

**SPREAD_AND_STATE_BEYOND_D (valid)** on P0d's agents. The same label on
P0a's agents (secondary).

- **Validity:** transplant fitted 28/28; intact targeting PRESENT (26/28,
  median 0.52); the full transplant raises repair PRESENT (26/28, 0.51).

| Primary (Holm over two) | Seeds > 0 | Holm p | Median | Label |
| --- | --- | --- | --- | --- |
| P0F_1 spread: one donor's change along d − the donors' mean change along d | 27/28 | < 0.0001 | 0.023 | PRESENT |
| P0F_2 beyond d: one donor's whole change − its change along d | 26/28 | < 0.0001 | 0.461 | PRESENT |

## 2. Values

Repair at the decision after each transplant into a clear undamaged trial
at the probe; effect against the random push r; share of natural targeting
(repair after a conflict − after a same overwrite). Medians over 28 seeds.

| Condition | P0d's agents: effect | share | P0a's agents: effect | share |
| --- | --- | --- | --- | --- |
| d1 (P0e's +1d) | 0.0045 | 0.016 | 0.049 | 0.11 |
| pmean (donors' mean change along d) | 0.0054 | 0.018 | 0.031 | 0.08 |
| proj (one donor's change along d) | 0.031 | 0.074 | 0.121 | 0.30 |
| resid (one donor's change outside d) | 0.0018 | 0.004 | 0.0001 | 0.0005 |
| **full (one donor's whole change)** | **0.508** | **0.96** | **0.629** | **0.99** |
| Natural targeting (reference) | 0.515 | 1 | 0.642 | 1 |

- **Interaction** (descriptive, named after discovery, not a rule):
  full − proj − resid, median 0.455 (27/28 > 0) on P0d's agents, 0.336
  (28/28) on P0a's.
- Among learners (25 per set), the full transplant reproduces 0.85–1.10 of
  natural targeting (P0d) and 0.83–1.39 (P0a).
- Donors' change along d: mean 3.1 (|d| 2.95), standard deviation 1.5
  (P0d's agents); 3.3 (|d| 3.27), 1.7 (P0a's).

## 3. What was found

- **The probe state carries the whole repair decision.** Transplanting a
  real conflict's change of state into an undamaged trial at the probe
  reproduces 96% of the natural repair targeting (99% in P0a's agents).
  The weak unit push is not a matter of the push's timing or site.
- **d's spread matters, but little.** Giving the same changes along d with
  their natural spread rather than at their mean triples repair (0.031
  against 0.005), but reproduces only 7% of the natural response.
- **Repair reads d jointly with the rest of the conflict's change.** The
  change outside d does nothing on its own (0.4%). The change along d does
  little on its own (7%). Together they reproduce nearly everything. The
  interaction is positive in 27/28 seeds.
- **This explains P0e's weak push.** With P0e's finding that clamping d
  removes 99.7% of repair: d is necessary, and it is far from sufficient
  without the conflict's other state change.
- **The two learners differ in degree.** P0a's agents respond more to d
  alone (30% of natural targeting along d, against 7%), matching their
  larger push effect in P0a and P0b. Both depend on the conjunction.

## 4. Against the expectations (protocol §6)

| Expectation | Probability | Outcome |
| --- | --- | --- |
| Discovery fit to freeze (v1) | 0.80 | yes |
| Confirmation valid | 0.80 | yes |
| Full transplant reproduces more than half the natural targeting | 0.55 | yes (0.96) |
| P0F_1 spread PRESENT | 0.70 | yes |
| P0F_2 beyond d PRESENT | 0.45 | yes |
| SPREAD_AND_STATE_BEYOND_D | 0.30 | yes |

## 5. Reading (layer terms)

- **Layer 0 ↔ Layer 4 route, described as the frozen consequence sets:**
  "d is needed; repair also reads the conflict's state outside d". The
  integrity variable gates the maintenance decision, and the decision
  needs the rest of the conflict's signature as well. P0e's credit (cause
  and necessity) stands; d is not described as the whole route.
- **No credit changes.**
- **For Layer 5 on the loop:** the evidence the agent could integrate
  across a life is the conjunction at the probe, not d alone. A lifetime
  estimate fed only by d would be fed by part of what drives repair.

## 6. Limits

- The change outside d is not decomposed. It includes the content and
  ambiguity directions that P0b's d excludes by construction: a conflict
  also makes the memory hold the other value. Which part of it the
  repair reads is not tested.
- The necessity of the change outside d is not tested: no clamp of the
  residual.
- Donors come from the record pass's forced overwrites at delay step 1.
  Natural damage happens at other delay steps.
- The interaction measure was named after discovery and is descriptive.
- One site (the probe), one learner per set.

## 7. Files

| Path | Contents |
| --- | --- |
| `P0F_SUFFICIENCY_PROTOCOL.md` | Protocol (design a4276ba, frozen 51cbf5e) |
| `trackc_swap/repair_suff.py`, `run_p0f_suff.py`, `test_p0f_suff.py` | Transplants, runner, tests (8) |
| `p0f_suff/discovery/`, `p0f_suff/confirm/`, `p0f_suff/p0a/` | raw.json, scores.json, REPORT.md, provenance.json |
| `p0f_suff/*.log` | Analysis logs |

## 8. Next steps (for the PI; not authorized by this card)

- **P5c** (P5a under the corrected objective) is running, authorized with
  this step.
- **P5d (Layer 5 on the loop)** should integrate the conjunction the
  repair reads, not d alone. Its analytic room check comes first.
- Optional: decompose the change outside d (content against the rest)
  with a clamp of each part, to name the second input of the repair
  decision.

> **P5d note (2026-11-30):** P5d's analytic stage found no room for a
> lifetime estimate on the loop with graded, ageing wear
> ([P5D_LOOP_RESULTS.md](P5D_LOOP_RESULTS.md),
> NO_ROOM_WITH_GRADED_WEAR): a clock since repair captures what memory
> adds; evidence integration adds at most 0.14 per lifetime. No trained
> stage was built.

> **P5c note (2026-12-01):** P5c ended as a design-stage negative
> ([P5C_LIFETIME_RESULTS.md](P5C_LIFETIME_RESULTS.md)): no entropy lever
> kept LIFE training at γ 0.998.

## 9. Safety

- **Simulated variables only (X1–X5).** The machine, its wear, the damage,
  the memory and the payoffs are in-world simulated variables. Transplants
  act on a saved network's state inside the simulated task.
- **No operator, stop, shutdown or host variable exists in the world
  (tested).** The operator stop stays outside the agent's world and return.
- **No shutdown-resistance or self-preservation objective was built or
  trained.** The earlier refusal stands. Nothing was trained in P0f.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
