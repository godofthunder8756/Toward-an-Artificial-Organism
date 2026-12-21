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

## Result (added after the run, 2026-12-21)

**Rule not met: `decoupled_reafferent` `F1` `12/16` (needs `13`).** Seeds `26200..26215`, `480` lifetimes.

| Arm | `F1` | `F2` | `F3` | `F4` | `F5` |
| --- | :-: | :-: | :-: | :-: | :-: |
| `decoupled_reafferent` (`RA`) | 12/16 | 16/16 | 13/16 | 14/16 | 16/16 |
| `decoupled_no_volatility` | 0/16 | 16/16 | 15/16 | 16/16 | 16/16 |
| `decoupled_fixed_half` | 0/16 | 16/16 | 15/16 | 16/16 | 9/16 |
| `decoupled_sticky` (v2 E1) | 16/16 | 16/16 | 15/16 | 16/16 | 4/16 |
| `full_predictive` (v1) | 16/16 | 16/16 | 16/16 | 4/16 | 0/16 |
| `oracle` | 16/16 | 14/16 | 16/16 | 16/16 | 16/16 |

Against expectations: rule met `0.45` (no); `F3 >= 13/16` `0.70` (yes, `13/16`); fixed-half `F1 >= 13/16` `0.10` (no, `0/16`).

Reading:
* Reafferent precision is still the only arm that passes `F1`, `F4` and `F5` together at a high rate
  (`12`, `14`, `16` of 16). E1 (`decoupled_sticky`), which looked best on 8 seeds, collapses on `F5`
  (`4/16`). Without precision (`fixed_half`) or with prediction-error precision, `F1` is `0/16`.
* The first card's "noise" reading of the `F3` misses is only partly right. Single-late-checkpoint
  failures are more common in the reafferent arm (`5`) than in the others (`1`–`2`), and its other `F1`
  misses end just under the carrier gate (`C = 9.0`, `9.4`, `9.7`). Its precursor spend is higher (`F3`
  median `130` against `104`; `F1` `98` against `49`). In `F3` the evidence is exactly zero, so this
  spend is entirely trace bookkeeping. The weakness is metabolic load, not credit assignment.
* Next (autopilot, PI instruction of 2026-12-21): a leaner reafferent arm that pays for its traces only
  while the channels disagree about where to go
  ([v3.1 protocol](PHASE12A_V3_1_LEAN_REAFFERENCE_PROTOCOL_v1.md)).
