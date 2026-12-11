# Phase 8 Protocol v1.1: Grand Unified Layer 0–6 Artificial Cognitive Organism (`unified_aco_v1_1`)

Status: **PRE-REGISTERED PROTOCOL (FROZEN BEFORE ENGINEERING OR CONFIRMATORY DATA)**.
Supersedes preserved negative [UNIFIED_ACO_RESULTS_v1.md](./UNIFIED_ACO_RESULTS_v1.md) (`19 / 32`, `med_b_end = 0.0475`) on strictly fresh disjoint seeds (`14100..14107` engineering, `14200..14231` confirmatory).
Ethics authorization: [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (explicit human ethics approval `2026-12-10`, SHA-256 bound in `UNIFIED_ACO_FREEZE_v1_1.json`).

## 1. Surgical Changes from `v1` (Zero Relaxed Criteria — All 14 Criteria Identical)

1. **Exact worker-pool RNG isolation:** Calls `torch.manual_seed` strictly prior to instantiating every `nn.Module` (`W2RNN`, `FFHistNet8`, `SplitChannelW2RNN`, `SourceEvalNet`, `UnifiedValenceNet`), verified under scrambled global RNG in `pytest` (`0.0` exact float equality).
2. **Storm-1 onset calibration:** `BOOST_GAIN = 2.20`, storm profile `3.75x / 3.70x / 4.00x`, and `1.5s` calm pre-storm regime settling (`[8.5, 10.0)`) after Phase 0 `EXT` blackout (`[4.0, 8.5)`).
3. **3rd-cycle `P4A` re-earn calibration:** `6.5s` `P4A` window (`[35.0, 41.5)`), `1.05x / 1.35x` safe foraging gain, `-2.80` risky trap penalty (`E_INIT = 0.0` strictly preserved).
4. **Local-minimum immunity:** Best-of-3 internal training-loss starts for `SourceEvalNet` and `UnifiedValenceNet` (purely on internal training sets; zero test/probe leakage), with Band 2/3 threshold at `-0.60`.

## 2. Seeds, Validity Gates (`G1–G4`), and 14 Binding Criteria

* **Engineering seeds (`8`):** `14100..14107` (`DS_GAIN_GRID = (0.45, 0.55)`).
* **Confirmatory seeds (`32`, untouched):** `14200..14231`.
* **Independent `audit_replay`:** `14200, 14207, 14215, 14231` × `11` live arms = **`44 / 44`** exact replays within `<= 1e-12`.
* **Validity gates `G1–G4` and all 14 binding per-seed criteria (`>= 23 / 32`, $p < 0.01$):** Identical to [UNIFIED_ACO_PROTOCOL_v1.md](./UNIFIED_ACO_PROTOCOL_v1.md) Sections 4–6.
* **Mandatory ethics & epistemic safeguards:** `bounded_finite_horizon = True` (`T_LIFE = 48.0`), `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`.
