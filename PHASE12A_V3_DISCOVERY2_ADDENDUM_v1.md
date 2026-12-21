---
title: "Phase 12A v3 addendum: second engineering discovery on 16 fresh seeds"
description: Pre-registered rerun of the unchanged reafferent-precision design, authorized by the PI on 2026-12-21 after the first discovery missed on F3 (6/8). Written before any of its data.
---

**Status at this commit: design only, no data.** The PI authorized this rerun on 2026-12-21.

* **Why:** the first discovery ([results](PHASE12A_V3_REAFFERENT_ENGINEERING_RESULTS_v1.md)) missed only on
  `F3` (`6/8`), through single late enclosure-checkpoint dropouts in lifetimes where the new mechanism
  is exactly inert. A larger sample tells noise from a real cost.
* **Design:** unchanged code ([organism_v2.py](embodied_predictive_field_v2/organism_v2.py) at `9cb43b8`),
  lever `RA` (`k_rea 1.0`, `e0 0.05`) as selected by the first discovery. No new lever search.
* **Seeds:** `26200..26215`, never used by any phase of this program. Families `F1`–`F5`.
* **Arms:** `decoupled_reafferent@RA`, `decoupled_fixed_half`, `decoupled_no_volatility`,
  `decoupled_sticky`, `full_predictive`, `oracle` (`480` lifetimes).
* **Rule:** `decoupled_reafferent@RA` `>= 13/16` on every family `F1`–`F5`. The first discovery's
  result stands as recorded; this rule replaces it only as the gate to freeze.
* **If met:** freeze and confirm exactly as [protocol section 4](PHASE12A_V3_REAFFERENT_PRECISION_PROTOCOL_v1.md)
  specifies (`F1`–`F7`, seeds `27100..27115`, gates `G1`–`G5`). **If not met:** stop and report.
* **Expectations:** P(rule met) `0.45`. P(`F3 >= 13/16`) `0.70`. P(`decoupled_fixed_half >= 13/16` on `F1`) `0.10`.
* **Descriptive comparison, not a gate:** how often each arm fails only through a single low
  enclosure checkpoint.
