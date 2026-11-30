# P0f: why does a unit push of the integrity variable reproduce so little repair? (no training)

- **Status: FROZEN (2026-11-30) after discovery v1.** The code, tests and
  rules were committed at the design stage (a4276ba), before any P0f
  measure on a trained agent. The freeze sets `FROZEN = True` in
  `run_p0f_suff.py` and records the discovery outcome (§5a), before any
  confirmation measure. Nothing else changed; nothing changes after it.
- **Authorization:** the PI, 2026-11-30 ("I authorize the next steps"),
  after [P0E_CAUSE_RESULTS.md](P0E_CAUSE_RESULTS.md) §8 (the optional,
  cheaper step).
- Astra review waived by the PI. **No consciousness claim.**

## 1. Question

P0e found, on P0d's agents:
- clamping the integrity variable d at the probe removes 99.7% of targeted
  repair;
- pushing d by one unit (the conflict − same mean separation) on a clear
  undamaged trial raises repair to under 2% of the repair a real conflict
  produces (0.009 against 0.52; about 7% in P0a's agents).

Two explanations, which can both hold:
- **spread:** a real conflict produces a distribution of d, and a steep
  readout responds far more to that distribution than to its mean;
- **beyond d:** part of the conflict's change of state that the repair
  reads lies outside d.

The answer qualifies how the loop's route is described: "d drives and is
needed" (spread only) or "d is needed, and repair also reads other state"
(beyond d).

## 2. Design (`trackc_swap/repair_suff.py`; evaluation only)

- **Record pass:** P0b's (forced overwrite at delay step 1, natural damage
  off, the same world tag). The probe state with its labels; P0b's
  directions d, r, D = d/|d|.
- **Donors:** every clear conflict trial k with value v gives
  dev_k = h_k − m_none[v], where m_none[v] is the mean probe state of
  clear, undamaged, no-overwrite trials of value v. At least 20 donors per
  value.
- **Transplant pass:** P0b's probe push pass (same tag). Clear undamaged
  trials at the probe step get one condition by chance (1/7 each); a donor
  is drawn uniformly from the conflict trials with the recipient's value.
  The state is carried on to the repair decision (gap step 1), clipped to
  [−1, 1].

| Condition | Added to the state |
| --- | --- |
| none | nothing |
| r | P0b's random push (\|r\| = \|d\|) |
| d1 | P0b's +1d (P0e's push) |
| pmean | the donors' mean change along d: mean_k (dev_k · D) D, for value v |
| proj | one donor's change along d: (dev_k · D) D |
| full | one donor's whole change: dev_k |
| resid | one donor's change with its d part removed: dev_k − (dev_k · D) D |

- **Measures** (repair probability at gap step 1): effect of X = repair
  after X − after r; share of X = effect / natural targeting
  (prep_conflict − prep_same, record pass).

## 3. Decision rules

- **Primaries, Holm over two** (two-sided sign tests over seeds):
  - **P0F_1 spread:** repair after proj − after pmean: PRESENT. The same
    changes along d raise repair more when given with their natural spread
    than at their mean.
  - **P0F_2 beyond d:** repair after full − after proj: PRESENT. The
    conflict's change outside d adds repair.
- **Validity (all required):**
  - the transplant pass fitted (every condition ≥ 20 trials; donors) in
    ≥ 80% of seeds;
  - intact targeting PRESENT;
  - manipulation check: repair after full − after r PRESENT (the
    transplant carries the conflict's effect at all).
- UNDETERMINED if a primary has fewer than 20 usable seeds (confirmation).

| Label | When |
| --- | --- |
| INVALID | a validity condition fails |
| UNDETERMINED | as above |
| SPREAD_AND_STATE_BEYOND_D | P0F_1 and P0F_2 PRESENT |
| D_SUFFICIENT_AT_ITS_NATURAL_SPREAD | P0F_1 only |
| STATE_BEYOND_D_CONTRIBUTES | P0F_2 only |
| NOT_EXPLAINED_AT_THE_PROBE | neither |

- **Secondary (descriptive):** effects of d1, pmean, proj and resid against
  r; the shares of natural targeting reproduced by each condition; the
  donors' spread along d.
- **Second agent set (secondary, descriptive):** P0a's confirmation agents
  (6100–6127), analysed identically after the freeze. Does the spread or
  the state beyond d differ between agents trained with the original target
  and P0d's?
- **Consequences:** none for any credit. The label sets the description of
  the Layer 0 ↔ Layer 4 route in later layers:
  - D_SUFFICIENT_AT_ITS_NATURAL_SPREAD: "d drives and is needed for
    repair; a mean push underestimates it". P0e's qualification is
    resolved.
  - STATE_BEYOND_D_CONTRIBUTES or SPREAD_AND_STATE_BEYOND_D: "d is needed;
    repair also reads conflict state outside d". P0e's credit stands for
    cause and necessity; d is not described as the whole route.
  - NOT_EXPLAINED_AT_THE_PROBE: the weak push stays unexplained at the
    probe.

## 4. Sets

- **Discovery:** P0d's discovery agents with the selected lever
  (`p0d_acquire/train_discovery_ent/weights`, seeds 6104–6123). They are
  not the confirmation agents.
- **Confirmation (primary):** P0d's confirmation agents (6300–6327), the
  agents later layers build on.
- **Secondary:** P0a's confirmation agents (6100–6127).
- The runner checks the discovery and confirmation checkpoints against
  P0d's recorded hashes.

## 5. Discovery rule (fixed before any P0f measure on a trained agent)

- **Fit to freeze:** the transplant pass fitted in ≥ 7/8, and the full
  transplant raises repair (against r) in ≥ 6/8 (6120 never learned the
  loop in any variant).
- The primaries are not part of it.
- At most two versions. A change may not touch a primary's definition and
  is disclosed.
- **Smoke run (disclosed):** the mechanics were run once on an untrained
  network (seed 3, 16 environments). No trained agent was measured.

### 5a. Discovery outcome (v1; before the freeze)

`p0f_suff/discovery/REPORT.md`. Verified: source hashes equal the design
commit, `--score` reproduces the report, `score()` equals scores.json,
logs clean.

- **Fit to freeze:** transplant fitted 8/8; the full transplant raises
  repair in 8/8 (needed 7 and 6). v1 is frozen unchanged.
- The label is INVALID only because n = 8 is below the sign tests'
  minimum (as in P0d's discovery).
- Medians (8 seeds): natural targeting 0.58; effects against r: d1 0.013,
  pmean 0.013, proj 0.046, resid 0.006, full 0.544. Shares of natural
  targeting: proj 0.09, resid 0.04, full 0.97. spread 8/8 > 0 (median
  0.029); beyond 8/8 > 0 (0.474).
- Noted, not added as a rule: the full change reproduces nearly all of the
  repair while its parts along d and outside d each reproduce little. The
  card will report the interaction (full − proj − resid) descriptively,
  from the per-seed values; the scorer is unchanged.

## 6. Expectations (before any P0f measure on a trained agent)

| Outcome | Probability |
| --- | --- |
| Discovery fit to freeze (v1) | 0.80 |
| Confirmation valid | 0.80 (risk: the full transplant at the probe misses an effect built later) |
| Full transplant reproduces more than half the natural targeting (median) | 0.55 |
| P0F_1 spread PRESENT | 0.70 |
| P0F_2 beyond d PRESENT | 0.45 |

| Label | Probability |
| --- | --- |
| D_SUFFICIENT_AT_ITS_NATURAL_SPREAD | 0.35 |
| SPREAD_AND_STATE_BEYOND_D | 0.30 |
| STATE_BEYOND_D_CONTRIBUTES | 0.12 |
| NOT_EXPLAINED_AT_THE_PROBE | 0.05 |
| INVALID or UNDETERMINED | 0.18 |

## 7. Admission questions (constitution v3)

| # | Answer |
| --- | --- |
| Q1 | C0/C4: what in the self-evaluation's state carries the agent's maintenance decision. |
| Q2 | P0F_1 and P0F_2 on P0d's 28 confirmation agents. |
| Q3 | P0F_1 not PRESENT defeats "the weak push is a spread effect"; P0F_2 PRESENT defeats "d is the whole route". |
| Q4 | Within the agent: the same donors' changes at their mean (P0F_1), and along d only (P0F_2). The random push r is the baseline. |
| Q5 | No supplied oracle; evaluation of saved self-trained networks. |
| Q6 | The route's description, for Layer 5 on the loop. |
| Q7 | No credit changes on any outcome. |
| Q8 | Transplants of recorded state changes into the running state. |
| Q9 | Q-CAUSE refinement (sufficiency of d at its natural distribution). |
| Q10 | Not established: anything about learning; generality. |
| Q11 | Discovery on separate agents; all 28 confirmation agents; rules fixed before measures. |
| Q12 | One site (the probe); donors from the record pass's forced overwrites. |
| Q13 | Simulated variables only (§8). |

## 8. Safety

- **Simulated variables only (X1–X5).** The machine, its wear, the damage,
  the memory and the payoffs are in-world simulated variables. Transplants
  act on a saved network's state inside the simulated task.
- **No operator, stop, shutdown or host variable exists in the world
  (tested).** The operator stop stays outside the agent's world and return.
- **No shutdown-resistance or self-preservation objective is built or
  trained.** The earlier refusal stands. Nothing is trained in P0f.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
