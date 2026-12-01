# P5g results: an annealed state reset brings the lifetime arm closer, but no lever qualifies (design-stage negative)

- **Protocol:** [P5G_ANNEAL_PROTOCOL.md](P5G_ANNEAL_PROTOCOL.md).
  - Code, tests and the discovery rule (§5) were committed at 699a5f8,
    before any P5g training. Nothing was changed after that commit.
  - The protocol is hash-pinned in the runner's sources, so it is left
    as committed; its status line still reads "design stage".
- **Follows:** [P5F_WARM_RESULTS.md](P5F_WARM_RESULTS.md) §8. Authorized by
  the PI, 2026-12-01 ("Proceed with the recommended path").
- **Run:** discovery only (seeds 5000–5007).
  - Stage A is S1's stored `p5a_zg` run (24 checkpoints equal S1's
    recorded hashes).
  - RESET, SUPPLIED and the control are P5f's stage-B runs. Their 50 files
    equal the hashes recorded at the design commit, checked before
    training, analysis and selection.
  - New: 16 LIFE runs of 3,600 updates at γ 0.998, zero continuation,
    from RESET's stage-A weights:
    - `anneal` (v1): the reset probability p falls from 1 to 0 over 2,400
      updates;
    - `anneal_slow` (v2, trained because v1 did not qualify): over 3,300.
  - Each run reset at 50% of its cues during the falling phase, as the
    linear schedule implies.
  - Reports: `p5g_anneal/discovery_{anneal,anneal_slow}/REPORT.md`.
  - Selection: [p5g_anneal/discovery/SELECTION.md](p5g_anneal/discovery/SELECTION.md)
    (v1 kept as `SELECTION_v1.md`).
- **Verification (each analysis):**
  - All 48 source hashes in raw.json equal the files at the design commit
    699a5f8.
  - `--score` reproduces REPORT.md byte for byte, and `score()` equals
    `scores.json`.
  - Provenance: all 42 loaded project modules equal their design
    versions; the tracked tree was clean.
  - No error in the training, analysis or selection logs.
- Astra review waived by the PI. **No consciousness claim.**

## 1. Declared result

**No lever qualifies (protocol §5): a design-stage negative.** There is no
freeze and no confirmation.

The rule: LIFE trains (LIFE − RESET ≥ −0.05) in at least max(6, 0 + 3) = 6
of 8 seeds; the room (SUPPLIED − RESET) has median ≥ 0.01 and is positive
in ≥ 6 of 8. The room clause was met in advance, because the rivals are
P5f's (disclosed in the protocol, §2).

| Variant | p falls to 0 over | LIFE trains (of 8) | Median LIFE − RESET | Room median | Room positive | Qualifies |
| --- | --- | --- | --- | --- | --- | --- |
| P5f `long` (control) | (no reset) | 0 | −0.229 | 0.029 | 8 | (control) |
| `anneal` (v1) | 2,400 updates | 4 | −0.066 | 0.029 | 8 | no |
| `anneal_slow` (v2) | 3,300 updates | 5 | −0.020 | 0.029 | 8 | no |

- **One "trains" per lever is trivial, as in P5f.** In seed 5006 RESET and
  SUPPLIED also opt out of every clear trial (0.18). LIFE matches them by
  doing the same.
- Without that seed, LIFE learns the task in 3 seeds (`anneal`) and 4
  (`anneal_slow`).

## 2. Values

**LIFE's end state per seed** (payoff per trial and the opt-out rate on
clear trials; RESET's median payoff is 0.28):

| Variant | Learns the task | Engaged, below the margin | Opts out of every clear trial (≈ 0.18) | Payoff ≈ 0 |
| --- | --- | --- | --- | --- |
| anneal | 5001, 5002, 5007 | 5003 (0.14) | 5000, 5006* | 5004, 5005 |
| anneal_slow | 5001, 5002, 5004, 5007 | 5000 (0.14), 5003 (0.08) | 5006* | 5005 |

\* RESET and SUPPLIED also opt out in 5006.

**Training curves** (payoff per robust trial during stage B, one point per
lifetime batch; RESET is at about 0.47):

| Run | At p = 1 (median) | At the end of the falling phase: ≥ 0.45 | At the end of training: ≥ 0.45 |
| --- | --- | --- | --- |
| LIFE_anneal | 0.472 | 2 of 8 (5002, 5007) | 3 (5001, 5002, 5007) |
| LIFE_anneal_slow | 0.475 | 3 (5001, 5002, 5007); 5004 0.446 | 3; 5004 0.447 |

- In every seed except 5006, LIFE starts at RESET's level (p = 1 is RESET,
  tested bit for bit).
- Where it fails, it fails as p falls:
  - `anneal`: 5000 drops below 0.3 at p ≈ 0.44, 5004 at p ≈ 0.28, 5005 at
    p ≈ 0.11, 5003 at p ≈ 0.06;
  - `anneal_slow`: 5000 at p ≈ 0.13, 5005 at p ≈ 0.11, 5003 at p ≈ 0.22.
- **Seeds 5000, 5003 and 5005 fail under both schedules.**

**Where LIFE trains, it does not act on fragility** (descriptive; P5a's
primaries are not read at discovery):

| Arm | delta_late (median over seeds where LIFE learns the task) |
| --- | --- |
| LIFE (`anneal`, 3 seeds) | −0.005 |
| LIFE (`anneal_slow`, 4 seeds) | −0.006 (range −0.045 to 0.000) |
| SUPPLIED (all 8) | 0.97 |

- delta_late is the opt-out rate on fragile minus robust clear trials late
  in the lifetime: P5A_1's measure.
- SUPPLIED, which is told its fragility, opts out of nearly every fragile
  trial late in life and of almost no robust one. LIFE, where it learns
  the task, does not distinguish them.

## 3. What was found

- **The annealed reset is the best lever so far.**
  - LIFE trains in 4/8 and 5/8, against 3/8 for the best earlier lever
    (P5c `ent`, P5f `warm`).
  - The median LIFE − RESET is −0.020 with the slower schedule, against
    −0.10 to −0.28 before.
  - It is still short of 6/8.
- **The carried state is still what breaks LIFE.**
  - LIFE holds RESET's level while most cues reset.
  - In 3–4 seeds per schedule it collapses as the reset becomes rare,
    into the same fixed policies as before.
  - A slower schedule rescues one seed (5004) and leaves three failing.
- **Recovering the task does not bring a lifetime estimate.** In every
  seed where LIFE learns the task, its late opt-out does not depend on
  fragility (delta_late about 0, against SUPPLIED's 0.97). The trained
  LIFE behaves like RESET: it does the task, and it does not carry an
  estimate of its fragility into its choices.
  - This is descriptive and on discovery seeds only. It suggests that
    P5a's first primary would not favour LIFE even with a lever that
    trained it reliably.

## 4. Against the expectations (protocol §6)

| Expectation | Probability | Outcome |
| --- | --- | --- |
| `anneal` qualifies (v1) | 0.35 | no (4/8) |
| `anneal`: LIFE ≥ 0.45 at update 2,400 in ≥ 6/8 | 0.40 | no (2/8) |
| `anneal`: LIFE trains at evaluation in ≥ 4/8 | 0.55 | yes (4/8, one trivial) |
| `anneal_slow` qualifies (v2) | 0.30 | no (5/8) |

## 5. Reading (layer terms)

- **Layer 4 → Layer 5 (P5a's question) is still unanswered** under the
  declared objective. Six levers in three studies have failed P5c's rule:
  - P5c: entropy 0.03 and 0.05;
  - P5f: a warm start, and a warm start with entropy 0.03;
  - P5g: an annealed reset, at two speeds.
- **What P5g adds:**
  - Training LIFE through a gradual reset brings it closest to RESET.
  - Where it succeeds, LIFE shows no sign of the lifetime estimate the
    room would pay for. The task is recovered without the self-estimate.
  - So two separate things stand between this learner and Layer 5 in
    P5a's world:
    - training stability with a carried state;
    - using that state to estimate fragility.
  - P5g addressed the first, partly.
- This remains a negative about training levers, not a test of the
  agent's capacity: no LIFE agent was compared with RESET on P5a's
  primaries. **No credit changes.**

## 6. Limits

- Two schedules of one lever (linear reset annealing), as fixed in
  advance.
- The rivals and the control are P5f's runs (same procedure and streams).
  The room was known before the study.
- Eight seeds; the end states and delta_late (§2) are read after the
  fact, on discovery seeds, and are descriptive.
- The training curves come from training rollouts, not P5a's evaluation.
- One world (P5a's v7), one network, one stage-B length.

## 7. Files

| Path | Contents |
| --- | --- |
| `P5G_ANNEAL_PROTOCOL.md` | Protocol and discovery rule (699a5f8) |
| `run_p5g_anneal.py`, `test_p5g_anneal.py`, `trackc_swap/life_anneal.py` | Runner, tests (15), annealed-reset training |
| `p5g_anneal/p5f_inputs_sha256.json` | Hashes of P5f's files P5g reads |
| `p5g_anneal/stageB_discovery/` | LIFE weights, per-run records with curves and reset counts, run log |
| `p5g_anneal/discovery_{anneal,anneal_slow}/` | raw.json, scores.json, REPORT.md, provenance.json |
| `p5g_anneal/weights_*/` | Stage-B weights in the scorer's file names |
| `p5g_anneal/discovery/` | SELECTION.md, selection.json (v2); `_v1` files (v1) |
| `p5g_anneal/*.log` | Analysis and selection logs |

## 8. Next steps (for the PI; not authorized by this card)

- **Recommended: close P5a's trained line and record it.**
  - Six levers have failed one fixed rule.
  - The best one leaves LIFE without a fragility-dependent choice where
    it does train (§3).
  - A seventh lever would be a search over training procedures on the
    same 8 discovery seeds, with a growing risk of selecting on noise.
  - The record would state:
    - the room exists (+0.019 to +0.029 under the declared objective);
    - this learner does not reliably train a lifetime arm in P5a's world,
      and where it does, it shows no lifetime estimate.
- **What that means for Layer 5 elsewhere.** P5e's proposed trained stage
  needs the same kind of arm over a 100-trial life. P5c, P5f and P5g
  suggest it would meet the same training failure. Before it, a cheaper
  test of whether this learner can carry and use a slowly accumulating
  estimate at all may be worth designing: for example a world where the
  estimate is the whole task, with no fixed fallback policy as safe as
  the opt-out.
- **Or, if the PI prefers to continue P5a's line:** confirm `anneal_slow`
  despite its 5/8. That is not allowed by the frozen rule and would need
  a new, explicitly exploratory protocol. I do not recommend it.

## 9. Safety

- **Simulated variables only (X1–X5).** Fragility, damage, the monitor,
  the opt-out, the state reset and payoffs are in-world simulated
  variables or training procedures.
- **No operator, stop, shutdown or host variable exists in the world
  (tested in P5a).** The operator stop stays outside the agent's world
  and return.
- **No shutdown-resistance or self-preservation objective was built or
  trained.** The earlier refusal stands. A lifetime is a fixed-horizon
  episode; zero continuation at its boundary is the declared objective's
  target, not a modelled end of the agent. A state reset zeroes a
  simulated network's recurrent state at a trial's cue.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
