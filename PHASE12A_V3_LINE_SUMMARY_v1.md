---
title: "Phase 12A v3 line summary (CG-10): reafferent precision is correct but late"
description: Closing card for the reafferent-precision line (v3, its 16-seed rerun, v3.1 lean, v3.2 gated eligibility). No variant met its pre-registered discovery rule; nothing was frozen or confirmed.
---

## Declared result

**Line closed at engineering; `CG-10` stays `PARTIAL / OPEN`.** Four pre-registered discoveries, each
committed before its data, none met its rule. No freeze, no confirmatory seed, and `F6`/`F7` were never
run. `c7_phenomenal_claim_made = False`.

## Values (seeds `26200..26215`, paired)

| Arm | `F1` | `F2` | `F3` | `F4` | `F5` | Total | `F1` median `C` | `F1` / `F3` median precursor |
| --- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| `full_predictive` (v1) | 16 | 16 | 16 | 4 | 0 | 52 | 21.1 | 40 / – |
| `decoupled_no_volatility` (v2) | 0 | 16 | 15 | 16 | 16 | 63 | 7.4 | 49 / 104 |
| `decoupled_sticky` (v2 E1) | 16 | 16 | 15 | 16 | 4 | 67 | – | – |
| `decoupled_fixed_half` | 0 | 16 | 15 | 16 | 9 | 56 | 5.1 | 28 / 104 |
| `decoupled_reafferent` (v3) | 12 | 16 | 13 | 14 | 16 | 71 | 12.1 | 98 / 130 |
| `decoupled_reafferent_lean` (v3.1) | 9 | 16 | 15 | 14 | 16 | 70 | 10.4 | 85 / 104 |
| `decoupled_reafferent_gated` (v3.2) | 11 | 16 | 15 | 15 | 15 | **72** | 11.9 | 94 / 114 |
| `oracle` | 16 | 14 | 16 | 16 | 16 | 78 | – | – |

Each rule required `>= 13/16` on every family. All four reafferent variants fail on `F1`.

## What the line established

1. **Action outcomes carry the evidence that prediction-error comparison lacks.** On identical
   decoupled fields, `F1` is `0/16` with error-based precision and `0/16` with fixed fusion, against
   `9`–`12/16` with any reafferent variant. Reafferent arms are the only ones above `12/16` on `F4` and `F5`
   at the same time as being well above zero on `F1`.
2. **But reafferent evidence is late.** It arrives only by acting on the channels' gradients. In `F1`,
   v1 has clean-channel precision above `0.8` a median `167` steps **before** the fork (prediction errors
   expose the pure fault at once). The reafferent arms reach it a median `157`–`160` steps **after** the
   fork, during the bait-trap danger window. Their `F1` carrier margin is about half of v1's (`C` `12`
   against `21`), and the misses end just under the gate.
3. **Its bookkeeping cost is real and separable.** In `F3`, where the evidence is exactly zero,
   continuous traces cost `130` against `104` and lose lifetimes to late membrane dropouts. Gating
   all updates on channel disagreement removes the cost (`104`, `F3` `15/16`) but stales the value
   baseline (`F1` `9/16`). Running the baseline continuously and gating the rest sits between (`114`,
   `F1` `11/16`).
4. **Larger samples matter.** v2's erratum arm looked best on 8 seeds (`38/40`) and collapses on `F5` with
   16 (`4/16`).

## Reading

Combined with the v2 identifiability result, the program now has a clear two-sided picture of
reliability estimation across sensory channels:

* prediction-error comparison is **fast** but cannot separate world change from sensor remapping
  (it either misses remappings or blames the clean channel after a world change);
* reafference is **correct** in both cases but only as fast as the organism acts.

A precision estimate that is both fast and correct likely needs both sources: fast prediction-error
evidence while the world is stable, with reafferent evidence allowed to overrule it, and
prediction-error evidence suspended while both channel models are surprised together.

## Next step (taken under the PI's autopilot instruction)

**v4 dual-evidence precision**, on fresh engineering seeds, protocol committed before data:
[PHASE12A_V4_DUAL_EVIDENCE_PROTOCOL_v1.md](PHASE12A_V4_DUAL_EVIDENCE_PROTOCOL_v1.md).
Result: `12, 16, 13, 13, 16` of 16; rule not met on `F1`. Precision now settles as early as v1, and the
remaining `F1` gap is carrier margin (`C` about `11` in every decoupled arm against `19` in v1), not credit
assignment. Recommended next study (needs the PI): find why decoupled organisms carry less in `F1`,
for example by giving the corrupted channel's own field no motor say (fusion read-out only) or by
testing whether the second field's learning dynamics drain the carrier during the bait phase.

## Files

* Protocols and results: [v3 protocol](PHASE12A_V3_REAFFERENT_PRECISION_PROTOCOL_v1.md),
  [v3 results (8 seeds)](PHASE12A_V3_REAFFERENT_ENGINEERING_RESULTS_v1.md),
  [16-seed rerun](PHASE12A_V3_DISCOVERY2_ADDENDUM_v1.md), [v3.1](PHASE12A_V3_1_LEAN_REAFFERENCE_PROTOCOL_v1.md),
  [v3.2](PHASE12A_V3_2_GATED_ELIGIBILITY_PROTOCOL_v1.md).
* Data: [embodied_predictive_field_results_v3/](embodied_predictive_field_results_v3/).
* Score any phase: `python -m embodied_predictive_field_v2.runner_v3 --phase <phase> --score`.

## Safety

Simulated variables only; no operator, stop, shutdown or host variables; no self-preservation
objective; fixed-horizon lifetimes; `CG-9` locked.
