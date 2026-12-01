# P5i results: learned accumulation under immediate credit

Engineering/discovery, 2026-12-01. **DISCOVERY_QUALIFIES**, eight of eight
fresh seeds. Protocol, code and tests committed at `f1867663` before data.
No restarts, changed budgets, excluded seeds or confirmation runs.

## Declared result

All validity checks pass. The existing 70-unit GRU learns to use history
in this weak-evidence task with immediate A2C targets (gamma=0). Every seed
beats the separately trained RESET network by >=.10 late accuracy and loses
>=.10 when its own history is erased. The joint discovery gate required 6/8;
observed 8/8. This is engineering evidence, not a confirmatory layer credit.

## Values

Medians across seeds 6900–6907, held-out steps 51–100:

| Metric | Value |
| --- | --- |
| CARRY accuracy | .930088 |
| RESET accuracy | .599624 |
| CARRY minus RESET | +.331143 |
| Loss when CARRY's history is erased | .331143 |
| Exact all-history Bayes accuracy | .959971 |
| Exact window10 Bayes accuracy | .731721 |
| CARRY minus window10 | +.201006 (positive 8/8) |
| Bayes regret | .022698 |
| Fraction of Bayes advantage over RESET recovered | .935878 |

Medians of differences are computed seedwise and need not equal differences
of medians. CARRY range .844043–.952490; RESET .598008–.601152.
The per-seed table, early accuracy and reference curves are in REPORT/raw.

## What was found

The GRU/A2C learner can acquire useful history in an isolated accumulation
task. Exact Bayesian window10 is beaten in every seed, making a last-sample
or optimal ten-sample-only policy insufficient to explain these measured
accuracies. History erasure reduces CARRY to RESET's accuracy in every seed.
The strongest surviving account is ordinary learned evidence accumulation;
an external scalar running count remains sufficient and near-optimal.

P5h's long-discount recipe failed even the one-sample control; P5i succeeds
with gamma=0 on fresh seeds. This rejects a broad inference from earlier
lifetime failures that the learner cannot learn history use at all. It does
not isolate critic misspecification versus return noise or another learning
difference, and does not demonstrate success at gamma .998.

Because reports cannot affect future samples or the regime, the optimal
history-conditional prediction is unchanged by immediate rewards. Memory
updates receive gradients from the current prediction through recurrent
computation within 25-step rollouts. No latent label is supplied as input,
and no new supervised learning loss or architectural family was introduced.

## Against expectations

Validity (.95 prior) passed; joint gate (.75) passed; exceeding window10 in
>=6/8 (.50) passed in 8/8. P5h's failure was preserved, not overwritten.
P5i used a separately committed protocol and eight previously unused seeds.

## Reading and limits

Q-LEARN: positive discovery evidence. Q-CAUSE: history use, via state erasure.
Q-VALUE: advantage over RESET and a supplied finite-window reference; no
architectural necessity since the scalar count is sufficient. Q-EXIST:
the learned system realizes bounded history use in this world.

No self-estimate, self-maintenance, Layer 4→5 arrow or consciousness claim.
The regime describes an external source, not the agent's integrity. Success
does not prove use of all 100 observations, a unique accumulator circuit,
or transfer to maintenance where actions change future states. Bayesian
references know the generating probabilities; they are supplied ceilings
and explanations, not matched endogenous learners. Eight discovery seeds,
one observation distribution, one architecture and one fixed budget. No
confirmatory significance tests or architectural principle is credited.

## Files, compute and verification

`lab/p5i_immediate/discovery/` contains raw, scores, report and 16 checkpoints.
`lab/p5i_discovery.log` has the full training log; no errors. The unchanged
PlainAgent has 34,449 parameters. Per study: 16 networks, 400 updates each,
25 steps × 64 environments/update = 10,240,000 training transitions total.
Evaluation: 2,048 independent episodes/seed, paired across arms/intervention.
Physical energy, memory traffic, latency and MACs were not measured.

Verified: report byte replay; score equality; all source/checkpoint hashes;
clean tracked design tree at training; all nine loaded project modules match
the design commit, normalizing Windows CRLF only for git-blob comparison.
267 pre-existing tests pass and eight new P5h/P5i tests pass. P5h sources and
historical modules remain unchanged. Local dependencies are pinned in
requirements-local-cpu.txt; Python/torch/numpy versions also recorded in raw.

## Next steps (proposals, not run in this cycle)

1. Design a separate confirmation with unused seeds before elevating this
   discovery to a confirmed competence statement.
2. Distinguish long-horizon optimization mechanisms with a prospective
   comparison (e.g. an adequate critic versus immediate credit), rather than
   interpreting this fresh-seed contrast as a causal decomposition.
3. Test transfer to a slowly varying hidden machine parameter before P5e's
   full maintenance task. There actions affect future outcomes, so gamma=0
   is not generally objective-equivalent. An endogenous self-estimate still
   needs matched clock/per-trial rivals and a separate causal test.

This cycle ends here; no automatic training-lever search or confirmation.

## Safety

Simulated variables only. No operator/host/shutdown variables, stop modelling,
self-preservation or shutdown-resistance objective. Operator control remains
outside world and return. Fixed episodes and recurrence are simulated only.
