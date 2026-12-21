---
title: "Phase 12A v2 (CG-10) engineering results: decoupling repairs world-change credit assignment and breaks fault detection"
description: Results card for the pre-registered v2 engineering discovery (400 lifetimes), the single permitted revision (erratum E1, 40 lifetimes) and an analytic identifiability result that explains both. No freeze; no confirmation run.
---

## Declared result

**`DISCOVERY_NOT_MET` under the pre-registered rule.** No freeze was made and no confirmatory seed or
held-out family (`F6`, `F7`) was run. This is an engineering finding on 8 seeds per family, not a
confirmed claim. `CG-10` stays `PARTIAL / OPEN`. `c7_phenomenal_claim_made = False`.

The main finding is a trade-off with a closed-form explanation:

1. Giving each sensory channel its own predictive field (decoupling) removes v1's lock-in. `F4` goes
   from `2/8` to `8/8` and `F5` from `0/8` to `8/8`, with the correct sign learned in every `F5`
   lifetime (median target weight `+0.879` against v1's `-0.633`).
2. The same change breaks `F1` (`8/8` to `0/8`). Precision stops discriminating the faulty channel
   after the fork and oscillates between channels.
3. The volatility gate proposed in the v1 dossier is inert: adding it changes no pass count in either
   the decoupled or the shared field, at any of three settings.
4. A short proposition explains points 1 and 2. A precision rule that compares prediction errors
   cannot identify both kinds of event. Independent channel models get **zero** asymptotic evidence
   about a fault that is an invertible remapping. A shared model anchored on past learning detects
   such a fault (advantage `+3.485`) but blames the clean channel after a world reversal (advantage
   `-3.515`), for every modality and polarity in this organism.
5. The single permitted revision (E1: precision moves only on large error asymmetries) keeps the
   onset evidence longer and reaches `38/40` (`F1`–`F4` `8/8`, `F5` `6/8`), the best of any arm. It
   still misses the rule (`F5` below `7/8`), and its precision decays toward parity late in life, as
   the proposition predicts.

## Values

Engineering seeds `26000..26007`, families `F1`–`F5`, pass/fail under v1's frozen viability gate.

| Arm | `F1` | `F2` | `F3` | `F4` | `F5` | Total |
| --- | :-: | :-: | :-: | :-: | :-: | :-: |
| `full_predictive` (v1) | 8/8 | 8/8 | 8/8 | 2/8 | 0/8 | 26/40 |
| `no_second_order_pi` (v1) | 0/8 | 8/8 | 8/8 | 8/8 | 4/8 | 28/40 |
| `coupled_volatility` A / B / C | 8/8 | 8/8 | 8/8 | 2 / 4 / 2 of 8 | 0/8 | 26–28/40 |
| `decoupled_no_volatility` | 0/8 | 8/8 | 8/8 | 8/8 | 8/8 | 32/40 |
| `decoupled_volatility` A / B / C | 0/8 | 8/8 | 8/8 | 8/8 | 8/8 | 32/40 |
| `decoupled_sticky` (erratum E1) | 8/8 | 8/8 | 8/8 | 8/8 | 6/8 | **38/40** |
| `oracle` | 8/8 | 7/8 | 8/8 | 7/8 | 8/8 | 38/40 |

Medians (from `summary.json`): `F5` final target weight `full_predictive -0.633`, decoupled `+0.879`,
E1 `+0.89`. `F5` final precision (good, bad): v1 `(0.062, 0.910)`, decoupled `(0.873, 0.070)`.
`F1` decoupled: target weight `+0.814` (correct) but median final `C = 7.1` (gate `>= 10`).
E1 passes `F1` with thin margins (final `C = 10.1..12.6`).

Analytic check ([analytic_identifiability.py](embodied_predictive_field_v2/analytic_identifiability.py)),
with the organism's corruption map `A` (`(Ax)_k = -0.75 x_k - 0.65 x_{k+1}`, singular values
`1.40, 0.705, 0.705`):

| Comparator | Pure fault (`F1`-like) | World reversal with fault (`F5`-like) |
| --- | :-: | :-: |
| Shared anchored model, advantage of faulty over clean | `+3.485` (blames faulty: correct) | `-3.515` (blames clean: wrong) |
| Independent per-channel models, late mean advantage | `2.8e-32` (no evidence) | symmetric surprise (no misattribution) |

## What was found

**Proposition 1 (independent models).** Let true features be `x`, value `v = w.x`, and let a faulty
channel see `Ax` with `A` invertible. Per-channel linear fits converge to `w` and `A^{-T} w`; both reach
zero error, so the error advantage that drives precision tends to `0`. Only the transient after
fault onset carries evidence. Simulation: late advantage `2.8e-32`, faulty fit equals `A^{-T} w` to
`1e-16`.

**Proposition 2 (shared anchored model).** With a shared model fitted while both channels were clean
(`W = w`) and a world change to `w'`, the faulty channel's error advantage is

`adv = ||A^T w - w'||_S^2 - ||w - w'||_S^2`.

A pure fault gives `adv = ||(A^T - I) w||_S^2 > 0`. After the change, the rule blames the clean channel
whenever `||A^T w - w'||_S < ||w - w'||_S`, that is, whenever the corruption happens to imitate the
change. For `w' = -w` and this `A`, `adv = ||(A^T + I) w||^2 - 4||w||^2 = 0.485 - 4 = -3.515` for every
unit `w` along a modality. This is why v1 failed `F5` in `16/16` confirmatory lifetimes rather than
in some of them.

**Consequence.** No rule that only compares the two channels' prediction errors can separate both
event types, whichever of the two models it uses. The traces agree. In decoupled `F1` lifetimes,
precision moves correctly at fault onset (for example seed `26000`, `t = 300`: `0.22 / 0.68` toward the
clean channel), then flips back and forth after the fork. Under E1 it moves correctly at onset and
then decays toward parity, because no further evidence arrives.

What does distinguish the faulty channel in this organism is its **motor map**: the corrupted channel's
pole gradients are swapped and amplified by `2.2`. Value prediction cannot see that; action outcomes
can.

## Against expectations

| Pre-registered expectation | Probability | Outcome |
| --- | :-: | --- |
| Discovery success | 0.35 | Not met (`F1 0/8`; E1 `F5 6/8`) |
| `coupled_volatility >= 7/8` on `F5` | 0.30 | `0/8` at all levers |
| `decoupled_no_volatility <= 4/8` on `F5` | 0.55 | Wrong: `8/8`. The gate was not needed |
| `full_predictive` reproduces v1 failure (`<= 3/8` each) | 0.85 | Yes: `2/8`, `0/8` |

## Reading (layer terms)

Layer 4 (metacognitive reliability) on the certified Layer 0–1 substrate. A reliability estimate built
only from first-order prediction errors is structurally ambiguous between "the world changed" and
"my sensor changed". Separating them needs a second, independent source of evidence about the
channel. The natural candidate already exists in the organism: reafference, which v1 uses for
`W_eff` but not for precision.

## Limits

* 8 seeds per family; engineering only. Nothing here is confirmed.
* E1 was chosen after seeing the discovery data (disclosed as the protocol's single revision) and did
  not meet the rule.
* The analytic propositions use a linear-Gaussian reduction with the organism's monomer corruption
  map; clipping, the product terms and spatial plumes are not modelled.
* The decoupled arms carry 12 more fields and pay more precursor (`F5` median `cog_S_paid 126`
  against v1 `55`).
* Runs use the NumPy port, not the torch organism. The port matches v1's NumPy reference bit-for-bit
  and archived torch lifetimes to `<= 3.4e-14`.

## Errata

* **E1.** After the discovery rule failed, one revision was made, as the protocol allows:
  `decoupled_sticky` (decoupled fields, no gate, precision threshold `|e_adv| > 0.30` instead of
  `0.03`). It was committed before its data
  ([run_erratum_e1.py](embodied_predictive_field_v2/run_erratum_e1.py)) and run once on the same
  engineering seeds. It cannot be confirmed without a new protocol and freeze.
* The torch organism could not be run because torch is not installed in this environment; all runs
  use the pure-NumPy port described in the protocol.

## Files

* Protocol: [PHASE12A_V2_DECOUPLED_PRECISION_PROTOCOL_v1.md](PHASE12A_V2_DECOUPLED_PRECISION_PROTOCOL_v1.md)
  (committed before data).
* Code: [embodied_predictive_field_v2/](embodied_predictive_field_v2/) (`organism_v2.py`,
  `np_ecologies_v1port.py`, `np_ecologies_v2.py` with unrun `F6`/`F7`, `runner.py`,
  `run_erratum_e1.py`, `analytic_identifiability.py`, `test_phase12a_v2.py`).
* Data: [embodied_predictive_field_results_v2/engineering/](embodied_predictive_field_results_v2/engineering/)
  and [engineering_erratum_E1/](embodied_predictive_field_results_v2/engineering_erratum_E1/).
* Reproduce from the repository root:
  `python -m unittest embodied_predictive_field_v2.test_phase12a_v2`,
  `python -m embodied_predictive_field_v2.runner --phase engineering --score`,
  `python -m embodied_predictive_field_v2.analytic_identifiability`.

## Next steps (for the PI, not authorized)

1. **Reafferent precision (recommended).** Drive each channel's precision from whether following that
   channel's motor gradient changes `v_real` as its model predicted, combined with decoupled fields.
   Proposition 1 implies prediction-error comparison cannot do this alone; the motor-map fault is
   visible to reafference. This is a new architecture family and needs the PI's authorization.
2. **Onset-latched precision (cheaper engineering option).** Keep E1 but store fault evidence in a
   slow accumulator so it does not decay. Tests whether memory, rather than new evidence, is enough.
3. If either clears discovery, freeze it with `F6` and `F7` exactly as written in
   `np_ecologies_v2.py` and confirm on `27100..27115` under the existing protocol's gates.
4. Write Propositions 1 and 2 into the manuscript as a general identifiability limit on
   precision-weighted predictive coding with multiple sensory channels.

## Safety

Simulated variables only. No operator, stop, shutdown or host variables in any world. No
self-preservation objective. Fixed-horizon lifetimes. `CG-9` remains locked.
