---
title: "Phase 12A v4 (CG-10) protocol: dual-evidence precision"
description: Design-commit protocol for precision driven by both fast prediction-error asymmetry and reafferent evidence, written before any v4 data under the PI's autopilot instruction of 2026-12-21.
---

**Status at this commit: design only, no v4 data.**

## 1. Why

The [v3 line](PHASE12A_V3_LINE_SUMMARY_v1.md) and the [v2 card](PHASE12A_V2_ENGINEERING_RESULTS_v1.md)
show two complementary evidence sources. Prediction-error asymmetry between decoupled channel models
is fast at a fault's onset (v2 E1 passes `F1` `16/16`) but carries no lasting evidence and can be fooled
by a simultaneous world change and fault switch (E1 `F5` `4/16`). Reafference is correct in every fault
family but settles late (`F1` about `160` steps after the fork).

## 2. Hypothesis

**H (dual evidence).** Summing the two precision drives, E1's error-asymmetry update (threshold
`|e_adv| > 0.30`) and v3.2's gated reafferent update, gives fast settling where the fault is pure and
lets action outcomes correct it where the error evidence misleads, solving `F1`–`F5` together.

Mechanism: `decoupled_dual` in [organism_v2.py](embodied_predictive_field_v2/organism_v2.py):
decoupled fields; `dPi = dPi_err(E1) + dPi_rea(v3.2, lever RA)`; value baseline continuous;
eligibility and reafferent precision gated on channel disagreement. Both component arms
(`decoupled_sticky`, `decoupled_reafferent_gated`) still reproduce their archived lifetimes exactly.

## 3. Discovery

* **Fresh engineering seeds `26300..26315`** (never used), families `F1`–`F5`.
* Arms run on these seeds: `decoupled_dual`, its two components `decoupled_sticky` and
  `decoupled_reafferent_gated`, `full_predictive`, `oracle` (`400` lifetimes).
* **Rule:** `decoupled_dual` `>= 13/16` on every family. No lever search, no revision. If not met:
  stop and report.
* **Expectations:** P(rule met) `0.40`. P(`decoupled_dual` `F1 >= 14/16`) `0.60`.
  P(`decoupled_dual` `F5 >= 13/16`) `0.50`.

## 4. Freeze and confirmation (only if the rule is met)

* Freeze file [PHASE12A_V3_REAFFERENT_PRECISION_FREEZE_v1.json](PHASE12A_V3_REAFFERENT_PRECISION_FREEZE_v1.json)
  with `tested_mode = decoupled_dual`, lever `RA`, `conf_rivals` and `g3_rivals` below, and SHA-256 of
  every source file; committed and pushed before any confirmatory lifetime.
* Seeds `27100..27115`; families `F1`–`F7` (`F6`/`F7` as committed in `c9ac7ad`, never run).
* Arms: `decoupled_dual`, `decoupled_sticky`, `decoupled_reafferent_gated`, `decoupled_fixed_half`,
  `decoupled_no_volatility`, `full_predictive`, `oracle` (`784` lifetimes).
* Gates: `G1` `>= 13/16` on `F1`–`F5`; `G2` `>= 12/16` on `F6`, `F7` with `oracle >= 12/16` for
  validity; `G3` pooled `F4`–`F7`, more passes than each of `decoupled_sticky`,
  `decoupled_reafferent_gated` and `decoupled_fixed_half` (one-sided Fisher, Holm, `0.05`); `G4`
  `full_predictive <= 6/16` on `F4`, `F5`; `G5` 10 exact replays. `POSITIVE` only if all pass.

## 5. Claim ceiling and safety

Layer 4 reliability estimation in a 2D simulation with supplied ecologies and faults; no claim beyond
the tested ecologies; `c7_phenomenal_claim_made = False`. Simulated variables only; no operator or
shutdown variables; no self-preservation objective; fixed-horizon lifetimes; `CG-9` locked.

## Result (added after the run, 2026-12-21)

**Rule not met: `F1` `12/16`.** Fresh seeds `26300..26315`, `400` lifetimes.

| Arm | `F1` | `F2` | `F3` | `F4` | `F5` | `F1` median `C` | `F1` precursor | `F1` settle (steps after fork) |
| --- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| `decoupled_dual` | 12/16 | 16/16 | 13/16 | 13/16 | 16/16 | 11.4 | 90 | `-165` |
| `decoupled_reafferent_gated` | 8/16 | 16/16 | 13/16 | 13/16 | 16/16 | 10.8 | 90 | `+183` |
| `decoupled_sticky` (E1) | 15/16 | 16/16 | 14/16 | 16/16 | 8/16 | 11.3 | 34 | never above `0.8` |
| `full_predictive` (v1) | 16/16 | 16/16 | 16/16 | 4/16 | 0/16 | 19.2 | 38 | `-167` |
| `oracle` | 16/16 | 15/16 | 16/16 | 16/16 | 16/16 | – | – | – |

"Settle" is the median time at which the clean channel's precision first exceeds `0.8`, relative to the fork.

Against expectations: rule met `0.40` (no); `F1 >= 14/16` `0.60` (no, `12`); `F5 >= 13/16` `0.50` (yes, `16`).

Reading:
* The combination works as designed on timing: dual evidence settles precision as early as v1
  (`165` steps before the fork, against `183` steps after it for reafference alone) and keeps `F5` at
  `16/16`, where the error rule alone falls to `8/16`.
* With timing matched, the `F1` gap is no longer credit assignment. Every decoupled arm ends `F1`
  with about `60%` of v1's carrier (`C` about `11` against `19`), whatever its precision rule, so
  lifetimes sit just above the gate of `10`. The reafferent bookkeeping (`90` against `34`) then tips
  marginal lifetimes under it (dual misses end at `C` `8.9`–`12.0`). The open question moves from
  "which channel to trust" to "why decoupled organisms carry less in the bait-trap ecology".
* This closes the v4 discovery per its rule. Nothing was frozen or confirmed; `F6`/`F7` remain unrun.
