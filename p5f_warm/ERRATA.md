# P5f errata

## E1 (2026-12-01): analysis fix after the design commit

- **What failed:** the first `--analyse warm` (after all 32 v1 stage-B runs
  had finished) stopped inside P5a's scorer with `KeyError: 'phase1'`
  ([analyse_warm_failed.log](analyse_warm_failed.log)). The design version
  of `run_p5f_warm.analyse` passed the stage-B training records alone; P5a's
  scorer reads phase 1's memory check from one record per seed, and phase 1
  is in stage A.
- **What was seen:** nothing scored. The run wrote `discovery_warm/raw.json`
  (the evaluation) and stopped before `scores.json` or `REPORT.md`. That
  partial raw.json and the assembled `weights_warm/` (copies of stage-B
  weights) were deleted unread, and the analysis re-run from the stage-B
  weights.
- **The fix:** `run_p5f_warm.load_train` gives one record per seed: the
  seed's stage-A record (S1's `train_p5a_zg/partial` for discovery,
  `stageA_confirm/partial` for confirmation), with its three stage-B
  records under `stageB`. One test added (`test_train_records_are_per_seed_with_stage_a`).
- **What did not change:** the world, training, stage-B weights, evaluation,
  scorer, measures and the discovery rule. P5c's scorer and P5a's are
  unchanged. `run_p5f_warm.py` and `test_p5f_warm.py` now differ from the
  design commit fc2dfe0; every other pinned source equals it. Verification
  compares those two files against this fix's commit.
