---
title: "Phase 12A v3 (CG-10) engineering results: reafferent precision supplies the missing fault evidence"
description: Results card for the pre-registered reafferent-precision engineering discovery (160 new lifetimes plus reused v2 arms). Discovery rule not met (F3 6/8); no freeze, nothing confirmed.
---

## Declared result

**`DISCOVERY_NOT_MET`.** The selected lever (`RA`) scored `7, 8, 6, 7, 8` of 8 on `F1`–`F5` (`36/40`);
the rule needs `>= 7/8` on every family. No freeze was made, and no confirmatory seed or held-out
family was run. `CG-10` stays `PARTIAL / OPEN`. `c7_phenomenal_claim_made = False`.

What it shows, on engineering seeds only:

1. **Action outcomes supply the fault evidence that prediction errors lack.** With the same decoupled
   fields, `F1` goes from `0/8` (prediction-error precision) to `7/8` (reafferent precision). The rival
   with fixed equal fusion scores `0/8`, so it is the precision signal, not decoupling, that matters
   for `F1`.
2. **It is the first arm that passes `F1`, `F4` and `F5` together at `>= 7/8`**, and its precision ends on
   the clean channel in all three fault families (medians `0.84/0.16`, `0.83/0.14`, `0.74/0.23`). The
   best prediction-error arm (E1) ends `F5` trusting the wrong channel (`0.33/0.45`).
3. **The miss is in `F3`, where the new mechanism does nothing.** `F3` has no sensor fault, both
   channels are identical, the reafferent evidence is exactly zero and the precision traces are equal
   in every lifetime. Both `F3` failures, and the one `F4` failure, are membrane-enclosure dropouts at
   one or two late checkpoints (`encl_25 = 0.000` at `t = 1200`) in lifetimes that end healthy
   (`C = 33.8`, `34.0`, `39.0`). The likely cause is the added precursor cost of the three traces
   (`F3` median `cog_S_paid` `130` against `104` without them), which shifts the trajectory. That is a
   hypothesis, not tested here. The same single-checkpoint dropout fails lifetimes in `oracle`,
   `no_second_order_pi` and `decoupled_fixed_half` too (`1`, `3`, `1` engineering lifetimes).

## Values

Seeds `26000..26007`. Arms marked `*` reuse the archived v2 engineering lifetimes; the current code
reproduces them exactly.

| Arm | `F1` | `F2` | `F3` | `F4` | `F5` | Total |
| --- | :-: | :-: | :-: | :-: | :-: | :-: |
| `decoupled_reafferent` `RA` (selected) | 7/8 | 8/8 | 6/8 | 7/8 | 8/8 | 36/40 |
| `decoupled_reafferent` `RB` | 6/8 | 8/8 | 6/8 | 8/8 | 8/8 | 36/40 |
| `decoupled_reafferent` `RC` | 6/8 | 8/8 | 6/8 | 8/8 | 8/8 | 36/40 |
| `decoupled_fixed_half` | 0/8 | 8/8 | 8/8 | 5/8 | 7/8 | 28/40 |
| `decoupled_no_volatility` `*` | 0/8 | 8/8 | 8/8 | 8/8 | 8/8 | 32/40 |
| `decoupled_sticky` (v2 E1) `*` | 8/8 | 8/8 | 8/8 | 8/8 | 6/8 | 38/40 |
| `full_predictive` (v1) `*` | 8/8 | 8/8 | 8/8 | 2/8 | 0/8 | 26/40 |
| `no_second_order_pi` `*` | 0/8 | 8/8 | 8/8 | 8/8 | 4/8 | 28/40 |
| `oracle` `*` | 8/8 | 7/8 | 8/8 | 7/8 | 8/8 | 38/40 |

Final precision (clean / faulty channel, medians):

| Arm | `F1` | `F4` | `F5` |
| --- | :-: | :-: | :-: |
| `decoupled_reafferent` `RA` | 0.84 / 0.16 | 0.83 / 0.14 | 0.74 / 0.23 |
| `decoupled_sticky` | 0.35 / 0.12 | 0.47 / 0.07 | 0.33 / 0.45 |
| `decoupled_no_volatility` | 0.74 / 0.17 (oscillates mid-life) | 0.97 / 0.02 | 0.87 / 0.07 |
| `decoupled_fixed_half` | fixed | fixed | fixed |

`F1` final `C` (gate `>= 10`): reafferent `7.7..13.6` (one miss), prediction-error decoupled
`6.1..9.3` (all miss).

## Against expectations

| Expectation | Probability | Outcome |
| --- | :-: | --- |
| Discovery success | 0.40 | Not met (`F3` 6/8) |
| `decoupled_fixed_half >= 7/8` on `F1` | 0.25 | No: `0/8` |
| Selected reafferent arm `>= 7/8` on `F4` and `F5` | 0.65 | Yes: `7/8`, `8/8` |

## Reading

This supports the v2 identifiability analysis from the other side: the evidence a precision estimate
needs to tell a remapped sensor from a changed world is available in the consequences of action and
not in prediction errors. In layer terms, a Layer 4 reliability estimate that works across all three
fault ecologies needs reafference, which the organism already uses for `W_eff` at Layer 1–2.

## Limits

* 8 seeds per family; engineering only. `6/8` against `7/8` is within sampling noise, but the rule was
  fixed in advance and is applied as written.
* The `F3` explanation (trace cost shifting a fragile membrane checkpoint) is an inference from the
  medians and from the inert mechanism, not a tested claim.
* One smoke lifetime (`F1`, `26000`, `RA`) ran before the protocol commit, as disclosed there.
* NumPy port, as in v2.

## Files

* Protocol: [PHASE12A_V3_REAFFERENT_PRECISION_PROTOCOL_v1.md](PHASE12A_V3_REAFFERENT_PRECISION_PROTOCOL_v1.md)
  (committed before data, `5d3ba78`).
* Code: `decoupled_reafferent` and `decoupled_fixed_half` in
  [organism_v2.py](embodied_predictive_field_v2/organism_v2.py); runner
  [runner_v3.py](embodied_predictive_field_v2/runner_v3.py).
* Data: [embodied_predictive_field_results_v3/engineering/](embodied_predictive_field_results_v3/engineering/).
* Reproduce: `python -m embodied_predictive_field_v2.runner_v3 --phase engineering --score`.

## Next steps (for the PI, not authorized)

1. **Re-run discovery on more seeds (recommended).** Repeat the same frozen design on 16 fresh
   engineering seeds (for example `26200..26215`) with a pre-written rule of `>= 13/16` per family. This
   tells whether `F3 6/8` is noise or a real cost of the traces, without changing the architecture.
2. **Cheaper traces.** Fold the value trace into an existing field or drop its separate cost, then
   rerun discovery under a new protocol. This tests the cost explanation directly.
3. **Review the enclosure checkpoint.** A single late checkpoint at `0.000` fails lifetimes in several
   arms, `oracle` included. Any change to the viability gate needs its own protocol and cannot be
   applied to these data.
4. If discovery passes, freeze with `F6`/`F7` as written and confirm on `27100..27115` exactly as the
   protocol specifies.

## Safety

Simulated variables only. No operator, stop, shutdown or host variables in any world. No
self-preservation objective. Fixed-horizon lifetimes. `CG-9` remains locked.
