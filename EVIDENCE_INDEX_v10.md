# Evidence Index v10: Gate H3 v1.1 Certified (`POSITIVE_O3_CLOSURE_ACQUIRED`, `23 / 32` Full O3 Closure)

Additive successor to [evidence index v9](./EVIDENCE_INDEX_v9.md). All historical rows in v3 through v9 remain authoritative and unchanged.

## New Verified Confirmatory Row (Phase 3B)

| Evidence Class | Source | Scope / System | Frozen Verdict / Strongest Rival / Claim Ceiling |
| --- | --- | --- | --- |
| Gate H3 v1.1: `ACO-Bridge` continuous covariance-hazard closure (`aco_bridge_v1_1`) | [ACO_BRIDGE_RESULTS_v1_1.md](./ACO_BRIDGE_RESULTS_v1_1.md), [ACO_BRIDGE_FREEZE_v1_1.json](./ACO_BRIDGE_FREEZE_v1_1.json), [aco_bridge_results_v1_1/](./aco_bridge_results_v1_1/) | Pure `W1RNN(4)` (`123` weights x `K = 8` bipolar bit-planes = `984` cog bits) + `21`-bit vulnerable `R_maint` (`3,015` traces, zero protected weights, zero hazard labels in training), `B = 230` (`8/8` eng `7200..7207`), `32` untouched conf seeds `7300..7331`, `40/40` JSONL audits + `40/40` exact replays | Frozen verdict: `POSITIVE_O3_CLOSURE_ACQUIRED` (`23 / 32` passed all 9 criteria simultaneously, $p = 0.0100$; `25 / 32` core pass, $p = 1.05 \times 10^{-3}$; `G1-G3` PASS). Medians: `immortal = 0.5852`, `pressure = 0.5864`, `t_int_yoked = 0.5884`, `sham_int_yoked = 0.5894`, `factorized_reg = 0.6750` (`27/32`), `fixed_50_50 = 0.6769` (`26/32`), `obs_only_reflex = 0.9393` (`28/32`), `i5_wrong_content = 1.1877` (`31/32 >= 0.05`, `32/32 > 0`), `r_intercept = 1.2437` (`29/32` dual yoked cascade), `no_write = 1.2706` (`32/32 > 0`, `27/32` `N1`). Deployed `N2 I2-cov = 32/32` (`3.02x`), `N2 I2-marg = 32/32` (`11.25x`), `N3 I3 = 32/32` (`u_shift = 0.4117`, `dir_agree = 1.000`). Certifies operational `O3` closure (`N1 + N2 + N3 + N5`); no `N4`, `C5`, `C6`, or `C7` claim |
| Gate H4 draft (`C4 / N4` dissociable internal evaluation + mandatory precautionary review, NOT RUN) | [C4_N4_EVALUATION_PROTOCOL_v1.md](./C4_N4_EVALUATION_PROTOCOL_v1.md) | Vulnerable second-order evaluator `E` reading internal substrate/maintenance telemetry only, two-way `I4` dissociation (`meta-d' != d'`), seeds `8000..8007` / `8100..8131` | Prerequisite Gate H3 v1.1 PASS now met; strictly draft (not frozen, not run), awaiting mandatory Constitution v3 first-C4 human gate and precautionary moral-relevance sign-off |

## Current ACO (`N1-N5`) Certification Ledger

| ACO Property | Status | Certifying Frozen Artifact |
| --- | --- | --- |
| `N1` (vulnerable active self-maintenance + yoked R-cascade) | Certified (`32 / 32`, $p = 4.66 \times 10^{-10}$; replicated in coupled O3 substrate `27/32` N1, `29/32` dual R-cascade) | [SUB_A1_PHASE_A_RESULTS_v2_1.md](./SUB_A1_PHASE_A_RESULTS_v2_1.md), [ACO_BRIDGE_RESULTS_v1_1.md](./ACO_BRIDGE_RESULTS_v1_1.md) |
| `N2` (acquired selective joint-state representation `I2`) | Certified (`30 / 32`, $p = 2.4 \times 10^{-7}$; `32 / 32` both `I2-cov` and `I2-marg` inside vulnerable `3,015`-trace substrate) | [W1_N2_LEARNING_RESULTS_v2.md](./W1_N2_LEARNING_RESULTS_v2.md), [ACO_BRIDGE_RESULTS_v1_1.md](./ACO_BRIDGE_RESULTS_v1_1.md) |
| `N3` (endogenous state-driven regulation `I3`) | Certified (`32 / 32`, $p = 2.33 \times 10^{-10}$, `u_shift = 0.4117`, `dir_agree = 1.000`, zero hazard labels in training) | [ACO_BRIDGE_RESULTS_v1_1.md](./ACO_BRIDGE_RESULTS_v1_1.md) |
| `N5` (coupled content -> maintenance -> future content persistence `I5` beating all rivals) | Certified (`POSITIVE_O3_CLOSURE_ACQUIRED`, `23 / 32` all-9 simultaneous, $p = 0.0100$; `31/32` `I5` harm, `29/32` dual R-cascade, `28/32` reflex, `27/32` factorized, `26/32` fixed) | [ACO_BRIDGE_RESULTS_v1_1.md](./ACO_BRIDGE_RESULTS_v1_1.md) |
| `N4` (dissociable internal evaluation `C4 / I4`) | Unlocked by Gate H3 v1.1 PASS; strictly draft pending mandatory Constitution v3 first-C4 human gate and precautionary moral-relevance review | [C4_N4_EVALUATION_PROTOCOL_v1.md](./C4_N4_EVALUATION_PROTOCOL_v1.md) |
| `C7` (phenomenal consciousness / subjective experience) | Explicitly outside empirical proof; philosophical bridge dossier only (Gate H5) | [ACI_TARGET_CONSTRUCT_v1.md](./ACI_TARGET_CONSTRUCT_v1.md) |
