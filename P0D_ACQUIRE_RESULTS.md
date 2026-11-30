# P0d results: with more exploration, P0a's loop forms reliably under the declared objective

- **Protocol:** [P0D_ACQUIRE_PROTOCOL.md](P0D_ACQUIRE_PROTOCOL.md).
  - Design stage committed at 7a0c5b0 with the code, tests and the
    discovery rule, before any P0d training.
  - Frozen at d32287c (`SELECTED = "ent"`, §4a and §5a added), before any
    confirmation seed was trained. Nothing was changed after the freeze.
- **Follows:** [S1_BOUNDARY_RESULTS.md](S1_BOUNDARY_RESULTS.md) (P0a's
  credit depended on a learning target that did not implement its own
  objective). Authorized by the PI ("Proceed with your recommendation in
  alignment with our big picture").
- **Run:**
  - Discovery: four variants on eight of S1's flipped seeds (6104, 6106,
    6109, 6110, 6114, 6116, 6120, 6123), each committed in 2 batches.
  - Confirmation: the selected variant on 6300–6327, committed in 7 batches.
  - Reports: [p0d_acquire/confirm/REPORT.md](p0d_acquire/confirm/REPORT.md),
    [p0d_acquire/discovery/SELECTION.md](p0d_acquire/discovery/SELECTION.md),
    and `p0d_acquire/discovery_{ctrl,long,gamma,ent}/REPORT.md`.
- **Verification (every analysis):**
  - All 37 source hashes in raw.json equal the files at the design commit
    7a0c5b0 (discovery) or the freeze commit d32287c (confirmation).
  - `--score` reproduces REPORT.md byte for byte, and `score()` equals
    `scores.json`.
  - No error in the training or analysis logs.
  - **Provenance** (`provenance.json`): all 37 loaded project modules equal
    their design or freeze versions. The tracked tree was clean at each
    analysis. Confirmation checkpoints hashed (28).
  - Confirmation training records: γ 0.99, entropy coefficient 0.03, tag
    offset 0, 7,200 open-phase updates, zero continuation in all 28; the
    target was zeroed 900 times per seed (once per training lifetime).
  - `long` at 7,200 updates equals S1's `p0a_z` weights bit for bit in 8/8
    seeds.
- Astra review waived by the PI. **No consciousness claim.**

## 1. Declared result

**LOOP_ACQUIRED_UNDER_DECLARED_OBJECTIVE**, with the lever stated: *with
entropy coefficient 0.03 in phase 2*.

- P0a's frozen scorer (`run_p0a_repair.score`, unchanged) gives
  MONITOR_DRIVEN_SELF_MAINTENANCE on 28 fresh seeds, with all 28 usable for
  each primary (minimum 20). P0a validity holds.
- Per §4a, this does **not** show that the loop forms reliably at P0a's
  original entropy coefficient under the declared objective; S1 showed it
  does not (17/28).

| Primary (Holm over three) | Positive | Holm p | Median | Label |
| --- | --- | --- | --- | --- |
| P0A_1 targeting | 26/28 | 9.1e-6 | 0.528 | PRESENT |
| P0A_2 cause (push test) | 25/28 | 5.5e-5 | 0.0010 | PRESENT |
| P0A_3 value over best blind schedule | 25/28 | 5.5e-5 | 2.02 | PRESENT |
| monitor (M_probe, secondary) | 28/28 | — | 0.757 | PRESENT |

## 2. Values

**Discovery (8 seeds each; selection rule fixed in advance):**

| Variant | Learners of 8 | Median M_probe | Median payoff per lifetime (never-repair) | Outcome |
| --- | --- | --- | --- | --- |
| `ctrl` (world tag 571) | 3 (6104, 6106, 6110) | 0.751 | 14.06 (11.65) | bar: need max(6, 3 + 3) = 6 |
| `long` (14,400 updates) | 4 (6104, 6109, 6110, 6116) | 0.522 | 17.87 (11.97) | does not qualify |
| `gamma` (γ 0.998) | 2 (6104, 6109) | 0.000 | 0.00 (0.00) | does not qualify; collapse |
| `ent` (entropy 0.03) | 7 (all but 6120) | 0.714 | 17.86 (11.67) | **selected** |

**Confirmation against P0a's stored confirmation and S1** (medians over 28;
the seed sets differ: P0a and S1 used 6100–6127, P0d uses 6300–6327):

| Measure | P0a stored (original target) | S1 `p0a_z` (zero continuation) | P0d `ent` (zero continuation) |
| --- | --- | --- | --- |
| Learners (targeting ≥ 0.10, value > 0) | 25/28 | 17/28 | 25/28 |
| Targeting | 0.654 | 0.586 | 0.528 |
| Cause (push test) | 0.020 | 0.008 | 0.0010 |
| Value over best blind | 1.97 | 1.93 | 2.02 |
| Monitor M_probe | 0.731 | — | 0.757 |
| Payoff per lifetime | 17.89 | — | 17.79 |
| Best blind schedule | 15.89 | — | 15.73 |
| Never-repair | 11.52 | — | 11.33 |
| Gauge (oracle) | 18.81 | — | 18.76 |
| Repairs per lifetime | 2.22 | — | 2.17 |
| Repair rate when worn / when not | 0.526 / 0.023 | — | 0.465 / 0.022 |
| Push: preparation shift (damage / random) | 0.021 / 0.001 | — | 0.003 / 0.001 |

Non-learners in confirmation: 6302 (value −4.28), 6316 (−1.80), 6317
(−3.96). Their monitor is intact in 6302 and 6317 (M_probe 0.86, 0.80). No
seed's payoff falls below never-repair.

## 3. What was found

- **The loop forms reliably under the declared objective once exploration is
  raised.** 25/28 fresh seeds learn it, the same count as P0a's original
  confirmation, and P0a's frozen scorer gives its full label.
- **What the agents do matches P0a's original agents.** Payoff, value over
  the best blind schedule, repairs per lifetime, the share of the life spent
  worn, and the monitor all lie within a few percent of the stored values.
  Repair is targeted: 0.47 when worn against 0.02 when not.
- **The causal handle is weaker.** P0a's push test (does a pushed damage
  belief raise preparation?) is positive in 25/28 seeds, which is what the
  frozen primary asks, but it is much smaller than in P0a: the median is
  a twentieth (0.0010 against 0.020) and the preparation shift a seventh
  (0.003 against 0.021).
  Only 8/28 seeds exceed 0.01, against 15/28 in P0a. The decision to repair
  is driven by the monitor in sign, but a push of the probed direction moves
  it much less.
- **Of the levers, only exploration rescues the lost seeds.**
  - Twice the training (`long`) rescues one seed beyond the control and
    passes exactly through S1's run at 7,200 updates.
  - A longer discount (`gamma`) collapses: in 5 of 8 seeds the agent stops
    acting altogether (payoff 0, monitor 0), as P5a's LIFE arm did at
    γ 0.998.
- **6120 fails under every discovery variant**, the control included.

## 4. Against discovery and expectations (protocol §6)

| Expectation | Probability | Outcome |
| --- | --- | --- |
| `long` at 7,200 equals S1 bit for bit | 0.97 | yes, 8/8 |
| Control ≥ 4/8 learners | 0.35 | no (3/8) |
| `long` qualifies | 0.35 | no (4/8) |
| `gamma` qualifies | 0.25 | no (2/8) |
| `gamma` collapses | 0.25 | yes |
| `ent` qualifies | 0.35 | yes (7/8) |
| At least one lever qualifies | 0.60 | yes |
| Confirmation gives LOOP_ACQUIRED | 0.60 | yes |

- Discovery to confirmation: 7/8 rescued known failures, then 25/28 on fresh
  seeds. The discovery seeds were chosen as failures, so their rate is not
  an estimate of the fresh-seed rate.

## 5. Reading (layer terms)

- **Layer 0 ↔ Layer 4:** the credited loop between self-monitoring and
  self-maintenance is **re-established under the objective P0a declares**
  (payoff per lifetime, zero continuation at the lifetime boundary), for
  this learner *with entropy coefficient 0.03*. S1's qualification of P0a
  is answered for acquisition: with this lever, acquisition no longer
  depends on the learning target crediting post-reset value.
- **What the credit covers:** Q-EXIST and Q-LEARN (the loop is learned from
  the task's payoff alone, and beats the best blind schedule fitted on the
  same lifetimes). Q-CAUSE only at the level of P0a's push test, which here
  is positive but small. Q-NECESSITY is not addressed.
- **What it does not cover:** that the loop forms at the original
  hyperparameters (it does not, reliably); that the monitor causes repair as
  strongly as in P0a's agents (the push effect is much smaller). P0b's
  evaluation-only cause and necessity tests on these agents are the next
  check, as the protocol states.
- Layer 5 work on the loop should wait for that check.

## 6. Limits

- One lever was selected among three, on 8 discovery seeds; the
  confirmation tests only the selected lever. Other values of the entropy
  coefficient were not tried.
- The comparison with P0a and S1 is descriptive: different seed sets, no
  paired test.
- The push test's small size is reported, not tested: no rule for it was
  fixed in advance beyond P0a's sign test.
- Rollout length and recurrent-gradient truncation are not varied. One
  network, one wear process.
- P0b (cause and necessity) and P0c are not redone on these agents.

## 7. Files

| Path | Contents |
| --- | --- |
| `P0D_ACQUIRE_PROTOCOL.md` | Protocol (design 7a0c5b0, frozen d32287c) |
| `trackc_swap/acquire.py`, `run_p0d_acquire.py`, `test_p0d_acquire.py` | Code and tests (11) |
| `p0d_acquire/train_discovery_{ctrl,long,gamma,ent}/` | Discovery training records, weights, logs |
| `p0d_acquire/discovery_{ctrl,long,gamma,ent}/` | raw.json, scores.json, REPORT.md, provenance.json |
| `p0d_acquire/discovery/` | SELECTION.md, selection.json |
| `p0d_acquire/train_confirm/` | Confirmation training records, weights, log |
| `p0d_acquire/confirm/` | raw.json, scores.json, REPORT.md, provenance.json |

## 8. Next steps (for the PI; not authorized by this card)

- **P0b on the P0d agents** (recommended next): repeat P0b's
  evaluation-only cause and necessity tests on the 28 confirmation agents,
  under a separate freeze. It is cheap (no training), and it decides whether
  the weak push effect means a weak causal role or only a different
  readout direction.
- **Then Layer 5 on the loop**, built on agents trained with zero
  continuation and entropy 0.03.
- **P5a under the corrected objective** (S1's frozen consequence): the
  `gamma` collapse here repeats P5a's LIFE collapse at γ 0.998 in a second
  world, which suggests the collapse belongs to the learner at long
  discounts, not to P5a's design. A redesign should test entropy as a
  stabilizer, with its own discovery stage.
- **Default for new lifetime studies:** zero continuation at the lifetime
  boundary, and entropy coefficient 0.03, each stated.

> **P0e note (2026-11-30):** §8's recommended step was run as P0e
> ([P0E_CAUSE_RESULTS.md](P0E_CAUSE_RESULTS.md); P0b's frozen tests on these
> 28 agents): **INTEGRITY_VARIABLE_DRIVES_MAINTENANCE** (valid). Clamping d
> at the probe removes 99.7% of targeted repair; pushing d raises repair
> (25/28) but weakly (median 0.0045 against P0b's 0.042). The probe push is
> not stronger than the step-3 push, so the small push effect found here is
> a weaker gain of repair on d, not a different direction.

## 9. Safety

- **Simulated variables only (X1–X5).** The machine, its wear, the damage,
  the memory and the payoffs are in-world simulated variables. "Zero
  continuation" is a property of the learning target at the end of a
  simulated, fixed-horizon lifetime. No process is terminated, and nothing
  relates to the operator.
- **No operator, stop, shutdown or host variable exists in the world
  (tested).** The operator stop stays outside the agent's world and return.
- **No shutdown-resistance or self-preservation objective was built or
  trained.** The earlier refusal stands.
  - Repair restores a simulated memory's reliability for the task. It does
    not extend the episode.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
