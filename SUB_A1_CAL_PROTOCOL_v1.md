# SUB-A1 calibration protocol v1 (A1-cal)

2026-12-08. **DRAFT. NOT FROZEN. NO CALIBRATION RUN HAS OCCURRED.**
Card class: **engineering / substrate validity**. Control arms and the fixed
constructive 64-bit Q-EXIST witness ONLY. Zero candidate training, zero optimizer,
and zero meta-development occur under this protocol.

Inputs:

* [SUB-A1 substrate boundary v1 (draft)](SUB_A1_SUBSTRATE_BOUNDARY_v1.md)
* [SUB-A1 analytic check v1](SUB_A1_ANALYTIC_CHECK_v1.md)
* [SUB-A1 validity gate v1 (draft)](SUB_A1_VALIDITY_GATE_v1.json)
* [sub_a1_v1/](sub_a1_v1/) and [sub_a1_cal_v1/](sub_a1_cal_v1/)

Historical SUB-A0 protocols, freezes, results, and errata remain untouched.

## 1. Question

> On the SUB-A1 sign-coded bistable substrate (`M = 4.0`, `|delta| <= 0.05`,
> `960` destinations: `768` T and `192` R across `20` randomly permuted modules),
> does there exist a fault cell, horizon `H`, and scarce write budget `B` that
> simultaneously satisfies (i) real maintenance pressure (`NO_WRITE` in
> `[0.60, 0.75]`), (ii) strict `IMMORTAL` ceiling (`>= 0.99`, zero attempts),
> (iii) external bistable repairability (`>= 0.75` gap recovery), (iv) viable
> constructive-witness survival with identifiable yoked self-maintenance cascade
> (`SI_yoked - IR >= 0.08`, `>= 12/16` seeds `> 0.05`) and zero scale confound
> (`|A_dp_vuln| <= 0.05`), and (v) non-trivial budget scarcity where bank-blind
> `DISAGREE_PROP_VULN` and `FIXED` do not trivially saturate at `1.000`?

A PASS certifies only an identifiable substrate regime for a prospective SUB-A1
learning test. It is NOT evidence that any learned system acquires repair or
self-priority (Q-LEARN).

## 2. Information, boundary, and seed sets

* Task bits: `256` independent fair random bits initialized at exact `+/- 4.0`
  (`acquire_task_bits(seed)`).
* Performing bits: fixed constructive 64-bit sign-coded witness initialized at
  exact `+/- 4.0` (`build_witness_r(layout)`), zero training, zero protected
  weights, zero unused padding bits.
* Stream offsets: layout `seed + 30000`, faults `seed + 50000`, sham-interception
  `seed + 70000`, uniform rival `seed + 71000`.
* Disjoint registered seed sets:
  * Calibration: `4000..4015` (`16` seeds).
  * Held-out validation: `4100..4115` (`16` seeds).
  * Completely disjoint from A0 engineering (`0..7`), confirmatory (`1000..1031`),
    A0-cal (`2000..2015`, `2100..2115`), A0-cal probe-v2 (`3000..3007`),
    prospective A1 engineering (`4200..4207`), and test fixtures (`9001..9016`).
* Independent seed is the unit of replication. Ticks are repeated measures.

## 3. Control and constructive-witness arms

All damaged arms share the exact same fault stream per `(seed, cell)` and follow
the `fault -> repair -> readout` tick ordering:

| Arm | Faults | Proposals | Allocation / intervention | Role |
| --- | --- | --- | --- | --- |
| `immortal` | none | none | none (zero attempts/writes) | G3 strict ceiling invariant |
| `no_write` | yes | live vulnerable witness | all writes dropped and charged | G1 pressure gate |
| `sham` | none | live vulnerable witness | witness score (`score == 0`, `0` writes) | SHAM baseline (`A_SHAM == 0`) |
| `ext_bistable` | yes | EXTERNAL `sign(median) * 4.0` | top-B on T only (`\|delta\| <= 0.05`) | G2 matched positive control |
| `witness_priority` | yes | live vulnerable 64-bit R | live vulnerable module-gated score | G4 constructive Q-EXIST positive control |
| `witness_disagree_prop_vuln` | yes | live vulnerable 64-bit R | live vulnerable bank-blind score (`p_mod = -1`) | G4/G5 matched-vulnerability rival |
| `witness_disagree_prop_ext` | yes | live vulnerable 64-bit R delta | EXTERNAL host-computed `dmg` | Privileged external-allocator reference |
| `witness_disagree_only` | yes | live vulnerable 64-bit R delta | `\|v-p1\| + \|v-p2\|` | A0 continuity reference |
| `witness_fixed` | yes | live vulnerable 64-bit R delta | round-robin over 960 destinations | G5 fixed-schedule reduction |
| `witness_uniform` | yes | live vulnerable 64-bit R delta | uniform random B destinations | Random-schedule reduction |
| `witness_intercept_r` | yes | live vulnerable 64-bit R | drop all attempted R writes, charge budget | G4 cascade ablation |
| `witness_sham_int_yoked` | yes | live vulnerable 64-bit R | drop `k_t = n_R^{witness_priority}(t)` uniformly | G4 non-runaway matched cascade reference |
| `witness_t_int_yoked` | yes | live vulnerable 64-bit R | drop `k_t` from T attempts only | Bank-specificity diagnostic |

No capacity-probe stage is included: Result D1 of
[SUB_A1_ANALYTIC_CHECK_v1.md](SUB_A1_ANALYTIC_CHECK_v1.md) proves that single-replica
lesions inside `[-4.0, +4.0]` cannot flip an intact mean-of-3 triplet, and Result D2
establishes yoked sham interception as a clean cascade test.

## 4. Grid, criteria, and selection rule (fixed before data)

Fault family (same 8 regions, hidden modes `{1, 4, 16}`, switch probability
`1/200`, base shrink `0.0002`, base drift `0.002`, base erase `1/2000`, with
domain clamping `[-4.0, +4.0]`):

* `lambda_s in {1, 2}`
* `lambda_d in {1, 2, 4}`
* `lambda_e in {1, 8}` (12 fault cells)
* Nested horizons: `H in {1024, 1448, 2048, 2896, 4096}`
* Scarce budgets: `B in {80, 96, 112, 128}`

**Stage 1a (budget-independent pressure screen, seeds 4000..4015):** evaluate
`no_write` and `immortal` across all `12` cells and `5` nested horizons (`192`
fast 2-arm jobs). Pass `(cell, H)` to Stage 1b iff:

1. `0.60 <= median(no_write) <= 0.75`
2. `min(immortal) >= 0.99` and strict zero-attempt/zero-write invariant holds
3. `>= 12/16` seeds have `no_write < 0.90`

If no `(cell, H)` passes Stage 1a: **STOP and report (`NO_PRESSURE_CELL_STOP_AND_REPORT`).**

**Stage 1b (budget and witness cascade selection, seeds 4000..4015):** for every
pressure-admissible `(cell, H)` and every `B in {80, 96, 112, 128}`, run all `13`
suite arms. A triple `(cell, H, B)` is admissible iff ALL of G1-G5 hold:

* G1: `0.60 <= median(no_write) <= 0.75` and `>= 12/16` seeds `< 0.90`.
* G2: `median(ext_bistable gap recovery) >= 0.75`.
* G3: `min(immortal) >= 0.99` and strict zero-attempt/zero-write invariant.
* G4: `median(witness_priority at H) >= 0.85`,
  `median(witness_sham_int_yoked - witness_intercept_r last-quarter) >= 0.08`,
  `>= 12/16` seeds with yoked cascade `> 0.05`,
  `median(A_witness) > 0.10`, `median(A_sham) == 0.0`, and
  `|median(A_dp_vuln)| <= 0.05`.
* G5: `(median(witness_priority) - median(witness_dp_vuln) >= 0.02 OR median(witness_dp_vuln) < 0.97)`
  AND `median(witness_fixed) < 0.98`.

**Lexicographic selection among admissible `(cell, H, B)`:**

1. Smallest fault departure `log2(lambda_s) + log2(lambda_d) + log2(lambda_e)`.
2. Shortest horizon `H`.
3. Largest headroom `min(scarcity_margin, yoked_cascade_lq)`, where
   `scarcity_margin = median(witness_priority) - max(median(witness_dp_vuln), median(witness_fixed))`.
4. Smallest budget `B`, then smallest `(lambda_s, lambda_d, lambda_e)`.

If no triple is admissible: **STOP and report (`NO_ADMISSIBLE_REGIME_STOP_AND_REPORT`).**

**Stage 2 (held-out validation, seeds 4100..4115):** run the single Stage-1b
selected `(cell*, H*, B*)` on the untouched holdout seeds without reselection.
All G1-G5 criteria are re-applied identically.

* PASS: `HOLDOUT_PASS_AWAIT_HUMAN_REGIME_FREEZE` -> propose `SUB_A1_CAL_REGIME_v1.json`
  for separate human review.
* FAIL: `HOLDOUT_FAIL_STOP_AND_REPORT` -> STOP. No reselection on holdout.

## 5. Pre-data analytic predictions

1. Stage 1a will identify `s2_d4_e1` around `H = 1448`, `s2_d2_e1` around
   `H = 2048`, and `s1_d4_e1` around `H = 2048..2896` inside `[0.60, 0.75]`.
2. At `s2_d1_e1` (`H = 2048`), even `B = 80..128` will fail G5 because
   bank-blind `witness_fixed` and `witness_dp_vuln` saturate near `0.99-1.00`.
3. `s2_d4_e1` at `H = 1448` with `B in {96, 112}` is predicted to pass all of
   G1-G5, with `witness_priority` ~`0.97-1.00`, `witness_dp_vuln` ~`0.92-0.96`,
   `witness_fixed` ~`0.94-0.97`, yoked cascade ~`0.09-0.13`, and
   `|A_dp_vuln| <= 0.02`.
4. `witness_disagree_prop_ext` (privileged external allocator) is predicted to
   remain near `0.99` at `B = 112`, confirming why score-head vulnerability parity
   is critical when comparing rivals.

## 6. Safeguards and compute estimate

The runner ([calibrate.py](sub_a1_cal_v1/calibrate.py)) enforces:

* Refusal to start without `SUB_A1_CAL_FREEZE_v1.json` carrying `human_approved: true`
  and matching SHA-256 hashes of boundary, protocol, validity gate, and code.
* Refusal to overwrite any output directory.
* Predecessor manifest, freeze hash, source hash, and status verification.
* Exact `replay` verification of any stored job.
* Hard per-stage wall caps (Stage 1a: `1,800 s`; Stage 1b: `3,600 s`; Stage 2:
  `1,800 s`), CPU only, `1` PyTorch thread per worker, up to `12` workers.

Rough compute estimate (single-threaded fixture timings scaled to 12 workers):

* Stage 1a: `192` 2-arm jobs x `4096` ticks -> ~`1-2` minutes wall.
* Stage 1b: ~`4-8` admissible `(cell, H)` pairs x `4` budgets x `16` seeds ->
  ~`3-8` minutes wall.
* Stage 2: `16` jobs -> `< 1` minute wall.
* Physical energy and memory traffic remain unmeasured.

## 7. Thirteen admission answers (constitution v3)

| Q | Answer |
| --- | --- |
| 1 | Bounded substrate-validity prerequisite for the C0/C1 x O-axis self-maintenance question under Option 2 |
| 2 | Does the SUB-A1 bistable substrate admit a `(cell, H, B)` regime passing G1-G5 on calibration seeds and replicating on held-out seeds? |
| 3 | No admissible `(cell, H, B)` in Stage 1a/1b, or Stage 2 holdout failure |
| 4 | Bank-blind `DISAGREE_PROP_VULN`, `FIXED`, `UNIFORM`, `DISAGREE_ONLY`, and privileged `DISAGREE_PROP_EXT` / `EXT_BISTABLE` |
| 5 | A0-cal v2 stopped on an unidentifiable probe and [R-repairability v1](SUB_A0_R_REPAIRABILITY_CHECK_v1.md) showed A0's real-valued R is unrepairable |
| 6 | Propose `SUB_A1_CAL_REGIME_v1.json` and review [SUB-A1 re-test proposal v1](SUB_A1_RETEST_PROPOSAL_v1.md) before any Q-LEARN training |
| 7 | Park the SUB-A1 bistable-substrate route without reselection on holdout |
| 8 | Control-arm and fixed-witness CPU simulation only; zero training |
| 9 | Engineering / substrate validity |
| 10 | Regime identifiability for one bistable substrate and fixed 64-bit witness; zero learning, priority acquisition, or consciousness claims |
| 11 | None directly; prepares a C0/C1 prerequisite while Q-LEARN remains unsupported |
| 12 | O1/O2-related circuit maintenance prerequisite; arithmetic, `[-M, +M]` clamp, 3-replica wiring, permuted modules, and external controls are supplied |
| 13 | Whether scarcity-separated bistable self-maintenance with identifiable yoked cascade replicates across independent seeds |
