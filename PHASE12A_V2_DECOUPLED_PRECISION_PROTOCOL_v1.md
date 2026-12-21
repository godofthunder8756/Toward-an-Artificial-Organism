---
title: "Phase 12A v2 (CG-10) protocol: decoupled per-channel predictive fields with volatility-gated precision"
description: Design-commit protocol, discovery rule and confirmatory gates for the additive embodied_predictive_field_v2 study, written before any v2 data.
---

**Status at this commit: design only. No v2 trial has been run.** Written 2026-12-21 at the PI's
request to continue the research. Every number below is fixed before data. Deviations will be
reported as errata in the results card.

## 1. Why this study (Q1, Q5)

Phase 12A v1 ([dossier](PHASE12A_PREDICTIVE_FIELD_DOSSIER_v1.md)) passed `F1`–`F3` (`48/48`) and failed the
unseen compound ecologies `F4` (`4/16`) and `F5` (`0/16`) while `oracle` solved them (`15/16`, `16/16`). The
dossier traces both failures to one structural defect: a single weight field `W` learns from the
precision-fused input `phi_f` *and* supplies both channels' prediction errors, so a change in the world
can be misread as a fault in the clean sensor (and the misreading then confirms itself). `CG-10`
remains open. This study tests the repair the dossier proposes, under the program's rival discipline.

## 2. Hypothesis (Q2) and its rivals (Q4)

**H (decoupling).** If each sensory channel owns an independent predictive field `W^(c)`, learned only
from its own basis `phi_c` and its own error `v_real - W^(c).phi_c`, then a change in the world surprises
*both* channel models while a sensor fault surprises *one*. Precision learning driven by the
difference between these independent errors, suspended while both are surprised (volatility gate),
should then solve `F4` and `F5` without losing `F1`–`F3`.

Arms (all in [embodied_predictive_field_v2/organism_v2.py](embodied_predictive_field_v2/organism_v2.py)):

| Arm | Fields | Precision rule | Role |
| --- | --- | --- | --- |
| `decoupled_volatility` | per channel, `W^(1)`, `W^(2)` | error advantage, volatility gate | tested architecture |
| `decoupled_no_volatility` | per channel | v1 rule (no gate) | ablation: is the gate needed? |
| `coupled_volatility` | v1 shared fused field | v1 rule + gate | **strongest simpler rival**: does the gate alone repair v1? |
| `full_predictive` | v1 | v1 | historical baseline (must still fail `F4`/`F5`) |
| `no_second_order_pi` | v1, fixed 0.5 fusion | none | v1's best performer on `F4` |
| `oracle` | supplied | supplied | solvability control |

Resource note (Q4): the decoupled arms carry 12 extra intracellular fields and pay metabolic precursor
for every update to them (same `COG_UPDATE_COST_K`). They do not receive more information than v1:
both channels were already sensed by v1. The rival `coupled_volatility` has the same information and
the same gate, with half the weight fields.

## 3. Apparatus (Q8)

Pure NumPy, zero `torch`. The physics and every v1 mode are a port of v1's frozen clean-room NumPy
solver and are verified against it **bit-for-bit** (worst difference `0` over 300 steps in three
family/mode pairs). Full lifetimes reproduce archived v1 confirmatory torch records to `<= 3.4e-14` on
every scalar (`F5` `full_predictive` seed `26116`, `F4` `full_predictive` `26117`, `F1`
`full_predictive` `26100`, `F4` `no_second_order_pi` `26118`). The v1 seed jitter (torch MT19937) is
reproduced exactly in NumPy (`624/624` archived `t_fork` values match). v1 files are not edited.

## 4. Engineering discovery (before any freeze)

* Seeds `26000..26007` (v1's engineering seeds). Families `F1`–`F5` (all now known).
* Modes: the six arms above.
* Volatility levers for `decoupled_volatility` (and the same lever for `coupled_volatility`):
  `A = (vol_th 0.50, vol_w 0.50, vol_relax 2.0)`, `B = (0.30, 0.30, 2.0)`, `C = (0.80, 0.50, 1.0)`.
* **Selection rule:** pick the lever maximizing the minimum per-family pass count of
  `decoupled_volatility` over `F1`–`F5`; ties by total passes; then `A`.
* **Discovery success:** selected `decoupled_volatility` `>= 7/8` on every family `F1`–`F5`.
  If it fails, the study stops before freeze and the result is reported as a negative engineering
  finding. One architectural revision is permitted only as a disclosed erratum, re-run on the same
  engineering seeds, and it cannot be confirmed without a new freeze.
* **Expectations (pre-registered):** P(discovery success) `0.35`. P(`coupled_volatility` `>= 7/8`
  on `F5`) `0.30`. P(`decoupled_no_volatility` `<= 4/8` on `F5`) `0.55`. P(`full_predictive`
  reproduces v1's `F4`/`F5` failure, `<= 3/8` each) `0.85`.

## 5. Freeze and confirmation (only if discovery succeeds)

1. Two new compound ecologies `F6`, `F7` are written, unit-tested for construction only (environment
   fields, never a lifetime), and committed together with the frozen lever and a SHA-256 manifest.
   No lifetime of `F6`/`F7` is run before that commit.
2. Confirmation on untouched seeds `27100..27115` for all seven families, all six arms.
3. Gates:
   * `G1` known families: `decoupled_volatility` `>= 13/16` on each of `F1`–`F5`.
   * `G2` unseen families: `decoupled_volatility` `>= 12/16` on each of `F6`, `F7`. Validity:
     `oracle` `>= 12/16` on that family, else the family is `INVALID`.
   * `G3` rival: pooled over `F4`–`F7`, `decoupled_volatility` passes more lifetimes than each of
     `coupled_volatility` and `decoupled_no_volatility`, one-sided Fisher exact `p < 0.05`, Holm over
     the two comparisons. If a rival also clears `G1` and `G2`, necessity is reported as not shown.
   * `G4` validity: `full_predictive` `<= 6/16` on each of `F4`, `F5` (the families still discriminate).
   * `G5` determinism: 10 replayed lifetimes give identical SHA-256 of every final state tensor.
4. Verdict `POSITIVE` only if `G1`–`G5` all pass; otherwise `NEGATIVE_OR_INCOMPLETE`, with every gate
   value reported.

## 6. Claim ceiling (Q9–Q13)

* Q9: organizational cognition (second-order credit assignment), bounded to this 2D simulation.
* Q10: at most, "in this protocell, per-channel predictive fields with a joint-surprise gate separate
  world change from sensor fault on the tested ecologies." Not established: optimality, scaling,
  any phenomenal property (`c7_phenomenal_claim_made = False`).
* Q11/Q12: cognitive Layer 4 (metacognitive reliability estimate) on the Layer 0–1 substrate
  certified in Phase 10/11; the ecologies, sensors and corruption are supplied.
* Q6/Q7/Q13: success would make "separate generative models per source" the default for the
  program's precision machinery and reopen `CG-10`'s generalization claim. Failure would locate the
  defect beyond shared-field coupling (for example in the cubed precision fusion or the motor map).

## 7. Safety

Simulated variables only. No operator, stop, shutdown or host variable exists in any world. No
self-preservation objective. Fixed-horizon lifetimes. `CG-9` remains locked.
