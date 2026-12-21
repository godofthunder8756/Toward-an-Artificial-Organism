---
title: "Phase 12A v3.2 (CG-10) protocol: reafferent precision with gated eligibility and a continuous value baseline"
description: Design-commit protocol, written before any v3.2 data, under the PI's autopilot instruction of 2026-12-21.
---

**Status at this commit: design only, no v3.2 data.**

## Why

v3 (full traces) loses lifetimes to bookkeeping cost; v3.1 (everything gated on channel disagreement)
removes the cost but leaves the value baseline stale, and `F1` drops to `9/16`
([v3.1 result](PHASE12A_V3_1_LEAN_REAFFERENCE_PROTOCOL_v1.md#result-added-after-the-run-2026-12-21)).

## Hypothesis

Track the value baseline continuously (as in v3) and gate only the eligibility traces and the
precision update on disagreement (as in v3.1). This keeps the evidence calibrated in `F1` and removes
most of the `F3` bookkeeping.

Mechanism: `decoupled_reafferent_gated` in [organism_v2.py](embodied_predictive_field_v2/organism_v2.py):
lever `RA`; `dVbar` ungated; `dEl1`, `dEl2`, `dPi_1`, `dPi_2` multiplied by
`clip(|al_1 - al_2| / 0.10, 0, 1)`. Nothing else changes.

## Discovery

* Seeds `26200..26215`, `F1`–`F5`, `80` new lifetimes; other arms from the archive (paired seeds).
* **Rule:** `>= 13/16` on every family. No lever search, no revision. If not met: stop and report the
  whole v3 line.
* **Expectations:** P(rule met) `0.40`. P(`F3` median spend strictly between `104` and `130`) `0.75`.
  P(`F1 >= 12/16`) `0.55`.
* This is the third variant tested on these engineering seeds. Any pass is a candidate only: validity
  rests on the untouched confirmation seeds and the never-run families `F6`/`F7`.

## Freeze and confirmation (only if the rule is met)

Exactly as [v3.1 section 4](PHASE12A_V3_1_LEAN_REAFFERENCE_PROTOCOL_v1.md), with
`tested_mode = decoupled_reafferent_gated` (arms: the tested arm plus `decoupled_reafferent`,
`decoupled_fixed_half`, `decoupled_no_volatility`, `decoupled_sticky`, `full_predictive`, `oracle`;
seeds `27100..27115`; families `F1`–`F7`; gates `G1`–`G5`).

## Claim ceiling and safety

Unchanged from v3. `c7_phenomenal_claim_made = False`. Simulated variables only; no operator or shutdown
variables; no self-preservation objective; fixed-horizon lifetimes; `CG-9` locked.

## Result (added after the run, 2026-12-21)

**Rule not met: `F1` `11/16`** (`F2` `16`, `F3` `15`, `F4` `15`, `F5` `15`; total `72/80`, the best reafferent
variant). `F3` median precursor `114`, between `104` and `130` as expected. The v3 line is closed per this
protocol; see the [line summary](PHASE12A_V3_LINE_SUMMARY_v1.md).
