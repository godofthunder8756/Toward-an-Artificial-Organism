# Phase 8 `v1` Results (Preserved Negative & Replay Audit Catch): Grand Unified Layer 0–6 ACO (`unified_aco_v1`)

## Executive Summary

`unified_aco_v1` executed the first pre-registered Grand Unified Layer 0–6 Artificial Cognitive Organism combining all 12 Layer 0–6 preconditions inside one `1,536`-float non-TMR continuous analog field (`D_BANK = 768`, zero bit-planes, zero TMR, zero protected weights, zero global clock, `E_INIT = 0.0` endowed boost energy, zero external optimizer at assay) across 32 fresh untouched confirmatory seeds (`14000..14031`, `ds_gain = 0.45`).

* Frozen confirmatory verdict: **`NEGATIVE_GRAND_UNIFIED_ACO_FAILED`** (**`19 / 32 = 59.4%`** passed all 14 binding criteria simultaneously vs `23 / 32` required under [UNIFIED_ACO_PROTOCOL_v1.md](./UNIFIED_ACO_PROTOCOL_v1.md); all 4 validity gates `G1–G4` passed `valid = True`).
* **Strong underlying unified physics confirmed:** `unified_aco` finished at median final Brier **`0.0475`** (vs **`0.9995..0.9999`** across ALL TEN matched rivals, `E = 23.0 / 29.5 / 44.4 / 32.4`, `safe_p2 = 1.00` vs `episodic_reset = 0.00`), passing **`32 / 32`** on `L0-1` async Poisson, `L2` `D-RPT`, `L3` `D-GWT`, `N4/I4`, and `L6-2/I9`, and **`24 / 32`** on every live rival margin (`N1/O2`, `N3/N5`, `L0-2`, `L1-1`, `L6-1`, `L6-2`).
* **Independent `audit_replay` caught a real worker-pool RNG bug (`0 / 44` exact replays):** `W2RNN()` was instantiated *before* `torch.manual_seed(s)` inside `_fit()`, causing multiprocessing workers to inherit residual global RNG state from the prior seed (`init_w2_all` shifted by `-0.0017` on fresh replay while `FFHistNet8`, `SplitChannelW2RNN`, and `UnifiedValenceNet` matched at `0.0`).
* **Root-cause diagnosis for `v1.1` on fresh seeds (`14100..14107` / `14200..14231`):**
  1. Fix pre-instantiation seeding (`torch.manual_seed` strictly before constructing every module, verified under scrambled global RNG in `pytest`).
  2. Resolve the 5 Storm-1 onset crashes (`14005, 14011, 14013, 14014, 14029`) via `BOOST_GAIN = 2.20`, `3.75x / 3.70x / 4.00x` storm profile, and `1.5s` calm pre-storm regime settling after Phase 0 `EXT` blackout.
  3. Resolve the 3 `P4A` 3rd-cycle energy squeezes (`14000, 14006, 14012`) via `6.5s` `P4A` window and `1.05x / 1.35x` safe foraging gain (`E_INIT = 0.0` preserved).
  4. Resolve the 2 `SourceEvalNet` (`14019, 14028`) and 2 `ValenceNet` (`14022, 14025`) single-init local minima via internal training-loss best-of-3 initialization.

Preserved unmodified per [docs/ACI_RESEARCH_CONSTITUTION_v3.md](./docs/ACI_RESEARCH_CONSTITUTION_v3.md). Freeze manifest: [UNIFIED_ACO_FREEZE_v1.json](./UNIFIED_ACO_FREEZE_v1.json); engineering: [unified_aco_results_v1/engineering/summary.json](./unified_aco_results_v1/engineering/summary.json); confirmatory: [unified_aco_results_v1/confirmatory/summary.json](./unified_aco_results_v1/confirmatory/summary.json).
