# P5e results: a machine-specific ageing rate gives room for a lifetime estimate, in longer lives only

- **Protocol:** [P5E_RATE_PROTOCOL.md](P5E_RATE_PROTOCOL.md).
  - The model, grid and decision rule (§4) were committed at 360d123,
    before the grid was run. Nothing was changed after that commit.
  - The only edit to the protocol afterwards is a one-line result pointer
    under its title.
- **Follows:** [P5D_LOOP_RESULTS.md](P5D_LOOP_RESULTS.md) §8. Authorized by
  the PI, 2026-12-01 ("Proceed with recommended next steps").
- **Run:** analytic only. `python3 p5e_loop/analytic/model.py grid` over
  96 points. Output in [p5e_loop/analytic/grid.out](p5e_loop/analytic/grid.out)
  and [grid.json](p5e_loop/analytic/grid.json); grid.err is empty. The
  grid was run once (fixed random streams: set A seed 20261201, set B
  20261202).
- No learner was built or trained. Astra review waived by the PI. **No
  consciousness claim.**

## 1. Declared result

**ROOM_FOR_A_RATE_ESTIMATE.** 9 of 96 points qualify (§4: room ≥ 1.0 per
lifetime, maintenance pays ≥ 1.0, room standard error ≤ 0.1). **All 9
have 100 trials per lifetime; none has P0a's 40.**

**Selected point (§4: 40 trials first, then mu 0.8, then the largest
room, then the smaller D):** H_lo 0.02 / H_hi 0.3, bmax 0.2, p 1 (damage
linear in wear), mu 0.8, fa 0.02, D 1, **100 trials per lifetime**. The
belief filter beats the best simpler rival (hybrid) by **+1.41 per
lifetime (standard error 0.01)**, 4.1% of the rival's payoff.

| Measure over 96 points | All | 40 trials (48) | 100 trials (48) |
| --- | --- | --- | --- |
| Integration room, median | +0.18 | +0.08 | +0.34 |
| Room, maximum | +1.92 | +0.47 | +1.92 |
| Rate value (rate oracle − best rival), median | +0.81 | +0.61 | +1.54 |
| Points qualifying | 9 | 0 | 9 |

- Room positive at 91/96 points; minimum −0.16. Largest paired standard
  error 0.021. Maintenance pays at all 96 points.
- Best integrator: the belief filter at 96/96 points. Best simpler rival:
  hybrid at 86, blind at 10.

## 2. Values

**The selected point** (payoff per lifetime on set B, 100,000 lifetimes;
by rate class):

| Policy | All | Slow machine (H 0.02) | Fast machine (H 0.3) |
| --- | --- | --- | --- |
| never | 14.64 | 30.16 | −0.76 |
| single (per trial) | 34.72 | 43.13 | 26.38 |
| blind clock (k 5) | 34.42 | 38.78 | 30.10 |
| hybrid (fired and ≥ 2 since repair, or ≥ 6) | 34.84 | 39.56 | 30.15 |
| **belief over (H, w)** | **36.25** | **42.15** | **30.40** |
| rate oracle (hybrid per class: slow 3/99, fast 2/4) | 37.17 | 43.20 | 31.18 |
| gauge (sees the wear) | 41.14 | 46.05 | 36.26 |

- **Where the room comes from:** the population-tuned clock repairs a
  slow machine far too often (every 6 trials). The belief filter learns
  that its machine is slow and stops, gaining 2.6 on slow machines; on
  fast machines it gains 0.25. It captures 61% of the rate value (1.41 of
  2.33).

**The 9 qualifying points:** rates (0.02, 0.3) or (0.05, 0.5), bmax 0.2 at
7 of 9; mu 0.5 with D 3 (6 points; rooms +1.12 to +1.92) or mu 0.8 with
D 1 (3 points; +1.12 to +1.41). As a share of the best rival's payoff the
room is 3.2–7.9%.

**By factor** (median room): 40 / 100 trials +0.08 / +0.34 (at 46 of 48
matched points the room is larger with 100 trials; median difference
+0.27); rates (0.05, 0.2) / (0.02, 0.3) / (0.05, 0.5) +0.07 / +0.31 /
+0.30; bmax 0.1 / 0.2 +0.14 / +0.30; mu 0.5 / 0.8 +0.20 / +0.17.

## 3. What was found

- **A machine-specific rate makes the evidence worth integrating.** With
  one rate for every machine (P5d) the room never exceeded 0.14. With two
  rates it is positive at 91 of 96 points and reaches 1.92. What the
  agent integrates is evidence about a lasting property of its own
  machine, which a repair does not reset.
- **It takes time to pay.** The estimate needs several repair cycles of
  evidence before it changes the decision. In a 40-trial life the room
  stays below 0.5; in a 100-trial life it reaches 1–2 where rates differ
  strongly (15-fold or 10-fold).
- **The room is modest relative to payoff.** At the selected point, 1.41
  per lifetime is 4.1% of payoff. P5d's bar was set as "about 5–6% of
  payoff" at 40-trial payoffs; with 100 trials the same absolute bar is a
  smaller share. The rule is applied as fixed, and the share is reported.

## 4. Against the expectations (protocol §5)

| Expectation | Probability | Outcome |
| --- | --- | --- |
| At least one point qualifies | 0.30 | yes (9/96) |
| A qualifying point with 40 trials | 0.15 | no |
| Median rate value ≥ +0.5 | 0.40 | yes (+0.81) |
| Median room ≥ +0.3 | 0.25 | no (+0.18) |
| The room is larger at 100 trials than at 40 | 0.75 | yes (46/48; +0.27) |

## 5. Reading (layer terms)

- **Layer 5 on the loop has room in this model family**, for the first
  time in three analytic stages (P5b, P5d, P5e): when machines differ in a
  lasting property and lives are long enough, an agent that builds an
  estimate of its own machine from its monitor's evidence beats every
  rule that does not, by an estimated 1–2 per lifetime.
- **This is a design-stage result in a reduced model**, not a credited
  capacity: no learner exists yet. It licenses a trained stage under the
  protocol's frozen consequence.
- **The trained stage needs a longer lifetime than P0a's world** (100
  trials rather than 40), a world in which each lifetime draws its
  machine's ageing rate, and graded wear.

## 6. Limits

- A reduced trial-level model with P5b's and P5d's assumptions (binary
  monitor with fixed rates; trial-level transitions).
- Two rate classes with equal probability; a continuous spread of rates is
  not tested.
- The integrators are not the optimal POMDP policy (the room is a lower
  estimate); the rivals are the strongest of four non-integrating
  families, tuned to the population.
- The absolute bar of 1.0 is a smaller share of payoff at 100 trials
  (§3).
- The grid was not re-run.

## 7. Files

| Path | Contents |
| --- | --- |
| `P5E_RATE_PROTOCOL.md` | Protocol, model, grid and rule (360d123) |
| `p5e_loop/analytic/model.py` | Model (imports P5d's, unchanged), `check` and `grid` |
| `p5e_loop/analytic/grid.out`, `grid.json`, `grid.err` | Grid output (grid.err empty) |

## 8. Next steps (for the PI; not authorized by this card)

- **A trained stage at the selected point** (the protocol's frozen
  consequence), with its own design, discovery and freeze:
  - a graded-wear RepairWorld in which each lifetime draws its machine's
    ageing rate (0.02 or 0.3 per trial), 100 trials per lifetime, P0a's
    monitor;
  - a lifetime agent against a per-trial rival (state reset at each trial)
    and a clock rival, with a rate-supplied agent as the ceiling;
  - built on P0d's learner (zero continuation, entropy 0.03), since the
    loop must form first.
  - **Caution:** the estimated room is 4% of payoff. P5c showed that the
    lifetime arm can fail to train at long horizons; a 100-trial life is
    2.5 times P0a's.
- P5f (P5a with a warm start) is running, authorized with this step.

> **P5f note (2026-12-01):** P5f closed as a design-stage negative
> ([P5F_WARM_RESULTS.md](P5F_WARM_RESULTS.md)). A network trained with its
> state reset at each trial does not do the task when its state is carried
> across trials. The trained stage above would need such an arm over a
> 100-trial life.

## 9. Safety

- **Simulated variables only (X1–X5).** Wear, the ageing rate, damage,
  the monitor and payoffs are variables of a reduced model; nothing was
  trained.
- **No operator, stop, shutdown or host variable exists.** The operator
  stop stays outside any agent's world and return.
- **No shutdown-resistance or self-preservation objective was built or
  trained.** The earlier refusal stands. Repair restores a simulated
  memory's reliability for the task; a lifetime is a fixed-horizon
  episode.
- **Additive files only.** P5d's model is imported, not modified.
