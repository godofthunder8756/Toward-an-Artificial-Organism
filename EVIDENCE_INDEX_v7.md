# Evidence index v7: Gate H1 (W1 N2) and Gate H2 (SUB-A1 Phase A) confirmatory results

Additive successor to [evidence index v6](EVIDENCE_INDEX_v6.md). All historical
rows in v3, v4, v5, and v6 remain authoritative and unchanged. New rows below
record the frozen 32-seed confirmatory outcomes of Phase 2 Gates H1 and H2
without rewriting any earlier verdict or claiming phenomenal consciousness.

## New Phase 2 verified confirmatory rows

| Evidence class | Source | Scope / system | Frozen verdict / strongest rival / mechanistic finding |
| --- | --- | --- | --- |
| Gate H1: `W1` N2 multi-specialist learning | [W1_N2_LEARNING_RESULTS_v1.md](W1_N2_LEARNING_RESULTS_v1.md), [W1_N2_LEARNING_FREEZE_v1.json](W1_N2_LEARNING_FREEZE_v1.json), [w1_n2_results_v1/](w1_n2_results_v1/) | `W1-RNN` (`hidden_dim = 4`, `111` params), `8` eng (`5000..5007`) + `32` conf (`5100..5131`), exact population eval + exact replay | **Frozen: `NEGATIVE_N2_FAILED` (`0/32` combined; `28/32` competence/rival pass).** `W1-RNN` beat `factorized_query - 0.003`, `factorized_rnn`, `current_only`, and 256-entry empirical lookup on `32/32` seeds (`sum = 0.5862` vs Bayes `0.5824`), and passed `I2` target shifts on `32/32` (`cov_xor = 0.1836`, `marg_xy = 0.4824`). Sole miss (`1/32` on `cov_xy <= 0.05`, median `0.0654`) arose because the exact Bayes oracle's own floor on the 84 matched pairs is `0.0379` (only `0.0121` below `0.05`) |
| Gate H2: `SUB-A1` Phase A ordinary vulnerable self-maintenance | [SUB_A1_PHASE_A_RESULTS_v1.md](SUB_A1_PHASE_A_RESULTS_v1.md), [SUB_A1_PHASE_A_FREEZE_v1.json](SUB_A1_PHASE_A_FREEZE_v1.json), [sub_a1_phase_a_results_v1/](sub_a1_phase_a_results_v1/) | 64-bit vulnerable sign-coded circuit (`960` traces), `8` eng (`4200..4207`) + `32` conf (`1000..1031`), `48/48` JSONL trace audits + `48/48` exact replays | **Frozen: `NEGATIVE_ROW2_N1_MAINTENANCE_USE_FAILED` (first fully VALID confirmatory SUB-A run: G1-G4 passed, `0/32` `SEED_NO_PRESSURE`; Row 1 `32/32`, Row 2 `8/32`, Row 3 `7/32`, median `A = -0.0725`).** Sharp mechanistic split: the learned **21-bit vulnerable delta head** succeeded (`fixed` round-robin + learned vulnerable delta hit `0.9336` at H, `0.9706` whole, `+0.1149` above `no_write`, `r = 0.945`; `disagree_prop_ext` hit `0.9922` at H), while ONLY the 43-bit discrete top-B score head stalled (`0.7168` at H) |

## Exact next precision unblocks before Gate H3 (`ACO-Bridge`)

1. Gate H1 v1.1 (`W1` N2 Bayes-relative `I2`): re-test `W1-RNN` on fresh
   disjoint seeds with off-target leakage measured relative to the exact Bayes
   oracle floor (`<= bayes_floor + 0.04` or `N_train = 32,768`).
2. Gate H2 v2 (21-bit vulnerable delta + content-blind round-robin clock):
   drop the 43-bit broken top-B STE score head and test Q-LEARN + yoked R-cascade
   on the pure 21-bit vulnerable sign-coded delta circuit (`63` R traces) with
   a content-blind fixed round-robin clock (`B = 80`) on fresh disjoint seeds.
3. Passing H1 v1.1 and H2 v2 directly unlocks **Gate H3 (`ACO-Bridge`: `N1 + N2 + N3 + N5` / full O3 closure)**.
