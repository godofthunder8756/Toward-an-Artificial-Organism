# P5j: accumulation competence confirmed on fresh seeds

2026-12-01. Classification: confirmatory. Frozen protocol, freeze file,
runner and tests at `19bac822` before training any confirmation seed.
Follows P5i discovery; P5h's invalid control is preserved. No restart,
excluded seed, budget extension or post-data recipe/scorer edit.

## Declared result

**SUPPORTED_BOUNDED_COMPETENCE.** All validity checks pass. Both frozen
primary tests pass Holm .05: 28/28 strictly positive margins over .10
for CARRY versus RESET and for CARRY versus history-erased CARRY.
One-sided exact sign p=3.72529029846e-9 each; Holm p=7.45058059692e-9 each.
Seeds, not episodes or observations, are the replication unit.

This confirms learned use of useful history under the selected immediate
A2C recipe. It credits a competence prerequisite, not a Layer 5 arrow.

## Values

Medians across confirmation seeds7000–7027, steps51–100:

| Metric | Value |
| --- | --- |
| CARRY late accuracy | .928149 |
| Separately trained RESET late accuracy | .599907 |
| CARRY minus RESET | +.328438 |
| CARRY minus history-erased CARRY | +.328438 |
| Exact full-history Bayes accuracy | .958591 |
| Exact ten-sample Bayes accuracy | .733125 |
| CARRY minus ten-sample Bayes | +.196262, positive 28/28 (descriptive) |
| Bayes regret | .028887 |
| Fraction of Bayes advantage over RESET recovered | .918925 |

Seedwise differences and medians need not equal differences of medians.
CARRY range .822607–.953623; RESET .596836–.602334. All 28 RESET seeds are
within .03 of the .6 one-sample ceiling; every full-history Bayes reference
exceeds .85; all metrics finite. Per-seed values and curves are retained.

## What was found

Useful history can be learned reliably by this existing GRU in a task
where actions do not affect future observations. Its advantage is lost
when prior state is erased, and it exceeds the supplied optimal ten-sample
reference in all seeds (a descriptive result). An ordinary scalar running
count remains the sufficient, simpler explanation. No architectural
necessity follows from beating RESET or from the lesion.

The confirmed competence narrows how to interpret prior lifetime training
failures: a broad inability to acquire any useful accumulation is untenable
in this configuration. It does not demonstrate learning at gamma .998,
nor identify which optimization mechanism caused P5h's failure. History
continues across 100-step episodes, but gradients stop at 25-step rollout
boundaries; success does not prove use of all 100 samples.

## Against expectations

Validity (.95 prior) passed. Both primary tests (.90) passed. Descriptive
positive window10 gap in >=24/28 (.80) occurred in 28/28. CARRY median
.928 is close to discovery .930; no seed was selected using its outcome.
The confirmation inference uses the prespecified margin-sign tests rather
than pooling discovery and confirmation.

## Reading and limits

Q-LEARN: confirmed bounded history competence. Q-CAUSE: history use via
state erasure. Q-VALUE: advantage over trained RESET under this information
restriction. Q-EXIST: realized by the trained network and explained by
ordinary sufficient statistics. No claim of a uniquely isolated accumulator.

No self-estimate, changing-machine model, autonomous maintenance, active
information gathering, Layer 4→5 relation or consciousness inference.
The latent regime describes an external source. Gamma0 is optimal-action
equivalent here because actions cannot affect future evidence; that
equivalence does not hold in general maintenance tasks. Supplied Bayesian
references know the generating model and are not endogenous learners.

## Files and verification

`lab/p5j_confirm/confirm/`: raw.json, scores.json, REPORT.md, run.log,
verification.json and 56 checkpoints. Full console log:
`lab/p5j_console.log`. Hashes, byte-identical report replay, score equality,
per-seed configuration equality, clean tracked freeze tree and all nine
loaded project module contents against the freeze commit verified.
Windows CRLF normalization is used only for git-blob comparisons; raw
source/checkpoint byte hashes match exactly. No training errors in logs.
Independent checkpoint evaluation replay is recorded separately alongside
the raw data. Thirteen accumulation/confirmation unit tests pass; the
267 pre-existing tests passed in the preceding unchanged-library cycle.

CPU only: four independent spawned seed workers, one torch thread each.
56 networks of 34,449 parameters; 400 updates ×25 steps ×64 environments
per arm =35,840,000 total training transitions. 2,048 held-out balanced
episodes/seed. Training/collection wall time184.30s. Physical energy,
memory traffic, measured inference latency and MACs unmeasured.

## Next steps

The next discriminator is persistent reliability evidence across repair,
not another external-source replication. P5k's separately registered exact
certificate compares full history to an optimal entire-post-repair-history
predictor with shared clocks. It asks whether the proposed next prediction
task has room after repair erases wear but preserves the machine's rate.
Only then design a learned reliability-prediction task, using proper scores
and matched rivals before a full maintenance controller.

## Safety

Simulated observations only, operator control outside world and return.
No operator/host/shutdown/stop variables or self-preservation objectives.
Earlier modules unchanged; new work is additive.
