---
title: "Phase 12A v3.1 (CG-10) protocol: lean reafferent precision"
description: Design-commit protocol for a reafferent-precision arm that pays for its traces only while the two channels disagree, with discovery, freeze and confirmation rules fixed before data.
---

**Status at this commit: design only, no v3.1 data.** Run under the PI's instruction of 2026-12-21 to
continue on autopilot. No v3.1 lifetime has been run.

## 1. Why

The [second v3 discovery](PHASE12A_V3_DISCOVERY2_ADDENDUM_v1.md) shows reafferent precision is the only
arm that solves `F1`, `F4` and `F5` together (`12`, `14`, `16` of 16), but it misses by one lifetime on
`F1` and loses lifetimes to metabolic load: misses end just below the carrier gate, or with one late
membrane-checkpoint dropout. In `F3`, where the reafferent evidence is exactly zero, it still spends
about `25%` more precursor than the same organism without traces (`130` against `104`). That spend is
pure bookkeeping.

## 2. Hypothesis

**H (lean reafference).** Reafferent evidence exists only where the channels recommend different
movements. Paying for the value trace, the eligibility traces and the precision update only there
removes the bookkeeping cost without removing the evidence, so the arm keeps its `F1`/`F4`/`F5`
advantage and recovers the lifetimes lost to load.

Mechanism (`decoupled_reafferent_lean`, [organism_v2.py](embodied_predictive_field_v2/organism_v2.py)):
identical to `decoupled_reafferent` (lever `RA`: `k_rea 1.0`, `e0 0.05`), except every trace and
precision update is multiplied, per pixel, by `clip(|al_1 - al_2| / 0.10, 0, 1)`, where `al_c` is the
instantaneous alignment of the executed velocity with channel `c`'s gradient. Where the channels agree,
nothing updates and nothing is paid. No other change; the unlean arm still reproduces its archived
lifetimes exactly.

## 3. Discovery

* Seeds `26200..26215` (the second v3 discovery's seeds; engineering use, so the comparison is paired
  with every archived arm there). Families `F1`–`F5`. New runs: `decoupled_reafferent_lean` only
  (`80` lifetimes). Other arms are read from the archive.
* **Rule:** `decoupled_reafferent_lean` `>= 13/16` on every family `F1`–`F5`. No lever search, no
  revision. If not met: stop and report.
* **Expectations:** P(rule met) `0.45`. P(`F3` median precursor spend below `115`) `0.80`.
  P(`F1 >= 13/16`) `0.50`.

## 4. Freeze and confirmation (only if the rule is met)

* Freeze file [PHASE12A_V3_REAFFERENT_PRECISION_FREEZE_v1.json](PHASE12A_V3_REAFFERENT_PRECISION_FREEZE_v1.json)
  with `tested_mode = decoupled_reafferent_lean`, the lever, and SHA-256 of every source file,
  committed and pushed before any confirmatory lifetime.
* Confirmation: untouched seeds `27100..27115`, families `F1`–`F7` (`F6`/`F7` exactly as committed in
  `c9ac7ad`, never run), arms `decoupled_reafferent_lean`, `decoupled_reafferent`,
  `decoupled_fixed_half`, `decoupled_no_volatility`, `decoupled_sticky`, `full_predictive`, `oracle`
  (`784` lifetimes).
* Gates exactly as [v3 protocol section 4](PHASE12A_V3_REAFFERENT_PRECISION_PROTOCOL_v1.md), with the
  tested arm being `decoupled_reafferent_lean`: `G1` (`>= 13/16` on `F1`–`F5`), `G2` (`>= 12/16` on
  `F6`, `F7`, `oracle >= 12/16` for validity), `G3` (pooled `F4`–`F7`, more passes than each of
  `decoupled_no_volatility`, `decoupled_sticky`, `decoupled_fixed_half`, one-sided Fisher, Holm, `0.05`),
  `G4` (`full_predictive <= 6/16` on `F4`, `F5`), `G5` (10 replays, exact state hashes).
  `POSITIVE` only if all five pass.
* The unlean `decoupled_reafferent` is reported descriptively, not gated.

## 5. Claim ceiling and safety

As in the v3 protocol: Layer 4 reliability estimation in a 2D simulation with supplied ecologies and
faults; no claim beyond the tested ecologies; `c7_phenomenal_claim_made = False`. Simulated variables
only, no operator or shutdown variables, no self-preservation objective, fixed-horizon lifetimes,
`CG-9` locked.

## Result (added after the run, 2026-12-21)

**Rule not met: `F1` `9/16`.** Seeds `26200..26215`, `80` new lifetimes; other arms from the archive.

| Arm | `F1` | `F2` | `F3` | `F4` | `F5` | `F3` / `F1` median precursor |
| --- | :-: | :-: | :-: | :-: | :-: | :-: |
| `decoupled_reafferent_lean` | 9/16 | 16/16 | 15/16 | 14/16 | 16/16 | 104 / 85 |
| `decoupled_reafferent` | 12/16 | 16/16 | 13/16 | 14/16 | 16/16 | 130 / 98 |
| `decoupled_no_volatility` | 0/16 | 16/16 | 15/16 | 16/16 | 16/16 | 104 / 49 |

Against expectations: rule met `0.45` (no); `F3` spend below `115` `0.80` (yes, `104`, identical to the
arms without traces); `F1 >= 13/16` `0.50` (no).

Reading: the cost explanation for `F3` holds. Removing the bookkeeping restores `F3` to `15/16`, exactly
the arms without traces. But `F1` gets worse. In `F1` the saving is small (`98` to `85`), and precision
settles later and less firmly (seed `26200`: the lean arm is still swinging between `0.37` and `0.84`
from `t = 600` to `900`, the unlean arm holds `0.67`–`0.71`). Freezing the value baseline whenever the
channels agree leaves it stale at the moment evidence arrives. The value trace has to run
continuously; only the eligibility and precision updates can be gated. That variant is
[v3.2](PHASE12A_V3_2_GATED_ELIGIBILITY_PROTOCOL_v1.md).
