# Frontier Goal 1 (`L4-3`) v1.4 Results: Non-TMR Continuous Analog ACO (`non_tmr_analog_aco_v1_4`)

## Executive Summary

`non_tmr_analog_aco_v1_4` evaluated the dual-bank continuous analog holographic superposition Stuart-Landau/Allee neural field (`1,024` continuous floats, zero bit-planes, zero TMR, zero majority voting, zero protected weights, `STORM_MULT = 4.2`, `BOOST_GAIN = 1.65`, `e_thresh = 0.55`) on `32` fresh untouched confirmatory seeds (`13400..13431`).

* Frozen confirmatory verdict: **`NEGATIVE_NON_TMR_ANALOG_ACO_V1_4_FAILED`** (`21 / 32` passed all 9 criteria simultaneously vs `23 / 32` required under [NON_TMR_ANALOG_ACO_PROTOCOL_v1_4.md](./NON_TMR_ANALOG_ACO_PROTOCOL_v1_4.md)).
* Validity gates and independent replay: **`VALID`** across all 4 validity gates (`G1_no_write_collapse = true`, `G2_eval_lesion_pressure = true`, `G3_init_ceiling = true`, `G4_deletion_control = true`), with **`28 / 28` exact independent audit/replays** (`all_passed: true`, [non_tmr_analog_aco_results_v1_4/confirmatory/audit_replay.json](./non_tmr_analog_aco_results_v1_4/confirmatory/audit_replay.json)).
* Individual criterion pass rates (every single criterion passed `>= 23 / 32`):
  * `N1_beats_no_write`: **`31 / 32`** (`0.5886` vs `0.7500`).
  * `O2_beats_r_intercept_cascade`: **`31 / 32`** (`0.5886` vs `0.7500`).
  * `N2_N3_routing_dir_agree`: **`30 / 32`** (`0.9734`).
  * `N3_beats_fixed_50_50`: **`23 / 32`** (`0.5886` vs `0.5886`).
  * `N4_I4_orth_subspace_dissociation`: **`32 / 32`** (`+0.9984`, `max dBrier = 7.23e-7`).
  * `N4_beats_eval_lesion`: **`31 / 32`** (`0.5886` vs `0.7500`).
  * `C4_beats_foc_rival`: **`28 / 32`** (`0.5886` vs `0.7500`).
  * `N5_beats_i5_wrong_content`: **`29 / 32`** (`0.5886` vs `0.6629`).
  * `ACO_intact_post_storm`: **`31 / 32`** (`cog_cosine = 0.9995`, `cog_rel_norm = 0.9975`, `r_rel_norm = 0.9989`).
* Remediation in [NON_TMR_ANALOG_ACO_PROTOCOL_v1_5.md](./NON_TMR_ANALOG_ACO_PROTOCOL_v1_5.md): Tightening `STORM_MULT = 4.6, BOOST_GAIN = 1.50` (`gt = 2.50`) pushes `fixed_50_50` (`2.76..3.13 > 2.53`) across the continuous Allee saddle-node tipping point while keeping `analog_aco` (`1.84 << 2.53`) safely locked inside the attractor basin.
