---
title: "Phase 12A v3 (CG-10) protocol: reafferent precision on decoupled predictive fields"
description: Design-commit protocol, discovery rule and confirmatory gates for the reafferent-precision study, written before any of its engineering data. Authorized by the PI on 2026-12-21.
---

**Status at this commit: design only.** The PI authorized this new architecture on 2026-12-21, after
the [v2 engineering results](PHASE12A_V2_ENGINEERING_RESULTS_v1.md). One smoke lifetime
(`F1`, seed `26000`, lever `RA`) was run before this commit to check that the new mode executes; it is
disclosed here and is part of the engineering grid, not extra evidence.

## 1. Why (Q1, Q5)

The v2 card shows that a precision rule which only compares the two channels' prediction errors
cannot separate a world change from a sensor fault. Independent channel models get zero asymptotic
evidence about an invertible sensor remapping (`F1` fails, `0/8`). A shared anchored model blames the
clean channel after a world reversal (`F5` fails in v1, `0/16`). In this organism the corrupted
channel's fault is in its **motor map** (pole gradients swapped and amplified `2.2x`), which value
prediction cannot see but action outcomes can.

## 2. Hypothesis (Q2) and rivals (Q4)

**H (reafferent precision).** Keep decoupled per-channel fields (which repaired `F4`/`F5`), and drive
each channel's precision from the consequences of acting on it: a channel gains trust when movement
aligned with its recommended gradient is followed by value rising above its recent level, and loses
trust when value falls. This should solve `F1`–`F5` together.

Mechanism (`decoupled_reafferent` in [organism_v2.py](embodied_predictive_field_v2/organism_v2.py)):
three new intracellular traces per pixel, each paid for like any other update: a value trace
`vbar` (rate `0.8` per unit time) and per-channel alignment eligibilities `e_c` (rate `1.6`), where the
alignment is the cosine between the executed velocity and channel `c`'s motor gradient, scaled by the
gradient's strength (full at `|g_c| >= 0.01`). Evidence `ev = (e_1 - e_2)(v_real - vbar)`. Precision
moves with v1's gains (`7.5` up, `12` down), scaled by `k_rea`, through `tanh(ev / e0)`. Prediction errors
no longer change precision in this arm.

| Arm | Role |
| --- | --- |
| `decoupled_reafferent` | tested architecture |
| `decoupled_fixed_half` | decoupled fields, precision fixed at equal fusion: does precision matter at all once fields are decoupled? |
| `decoupled_no_volatility` | decoupled fields, prediction-error precision (v2) |
| `decoupled_sticky` | decoupled fields, high-threshold prediction-error precision (v2 erratum E1, `38/40` in engineering) |
| `full_predictive` | v1 baseline, must still fail `F4`/`F5` |
| `oracle` | solvability control |

Information parity: the reafferent arm uses no signal the organism lacked. Velocity, both channels'
gradients and `v_real` already exist in v1 (velocity drives `W_eff` learning). It adds three fields and
their precursor cost.

## 3. Engineering discovery

* Seeds `26000..26007`, families `F1`–`F5`.
* New runs: `decoupled_reafferent` at levers `RA = (k_rea 1.0, e0 0.05)`, `RB = (0.3, 0.05)`,
  `RC = (1.0, 0.15)`, and `decoupled_fixed_half`. The other arms are taken from the archived v2
  engineering runs, which the current code reproduces exactly (checked on three archived lifetimes,
  all scalars equal and state hashes equal).
* **Selection rule:** the lever maximizing the minimum per-family pass count over `F1`–`F5`; ties by
  total; then `RA`.
* **Discovery success:** selected lever `>= 7/8` on every family `F1`–`F5`. If it fails, stop before
  freeze and report.
* **Expectations:** P(success) `0.40`. P(`decoupled_fixed_half` `>= 7/8` on `F1`) `0.25`.
  P(the selected reafferent arm keeps `>= 7/8` on `F4` and `F5`) `0.65`.

## 4. Freeze and confirmation (only if discovery succeeds)

1. Freeze commit: [PHASE12A_V3_REAFFERENT_PRECISION_FREEZE_v1.json](PHASE12A_V3_REAFFERENT_PRECISION_FREEZE_v1.json)
   with the selected lever and SHA-256 of every source file. The held-out families `F6` and `F7` are
   exactly as committed in `c9ac7ad` ([np_ecologies_v2.py](embodied_predictive_field_v2/np_ecologies_v2.py)),
   written before any v2 result was read and never run.
2. Confirmation on untouched seeds `27100..27115`, families `F1`–`F7`, the six arms above
   (`672` lifetimes).
3. Gates:
   * `G1`: `decoupled_reafferent` `>= 13/16` on each of `F1`–`F5`.
   * `G2`: `decoupled_reafferent` `>= 12/16` on each of `F6`, `F7`; `oracle` `>= 12/16` on that family,
     else the family is `INVALID`.
   * `G3`: pooled over `F4`–`F7` (`64` lifetimes each), `decoupled_reafferent` passes more lifetimes than
     each of `decoupled_no_volatility`, `decoupled_sticky` and `decoupled_fixed_half`; one-sided Fisher
     exact, Holm across the three, family-wise `0.05`.
   * `G4`: `full_predictive` `<= 6/16` on each of `F4`, `F5`.
   * `G5`: 10 replayed confirmatory lifetimes reproduce every final state tensor hash exactly.
4. `POSITIVE` only if `G1`–`G5` all pass; otherwise `NEGATIVE_OR_INCOMPLETE`, every gate reported.

## 5. Claim ceiling (Q6–Q13)

Layer 4 reliability estimation on the certified Layer 0–1 substrate, in a 2D simulation with supplied
ecologies and supplied sensor faults. At most: "in this protocell, action-outcome evidence lets
precision separate a sensor fault from a world change on the tested ecologies, where
prediction-error comparison cannot." Not established: generality beyond these faults, optimality,
any phenomenal property (`c7_phenomenal_claim_made = False`). Success would make reafference the
default evidence source for precision in the program; failure would point to the motor read-out or
the timing of evidence rather than to the comparator.

## 6. Safety

Simulated variables only. No operator, stop, shutdown or host variable in any world. No
self-preservation objective. Fixed-horizon lifetimes. `CG-9` remains locked.
