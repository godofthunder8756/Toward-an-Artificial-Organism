# P6b temporal supervision of the missing world cue

**Engineering discovery.** P6a learns the first retrospective
world query and separates the two readouts in crossed interventions.
The fourth-probe query remains near chance. The acquired carrier
also changes both original task decisions frequently. Test whether
an auxiliary training signal at the fourth cue and after two more
updates improves retention of that cue at the unchanged final
readout. Train all rivals to preserve the original task outputs.

Warm start each arm from its P6a adapted checkpoint before testing.
Use the same P5r development histories, original maintenance
process, per-life resource ledger and P6a readout interfaces.
Continue for 28 epochs at .002 with batch size 192, AdamW and
the original .05 clean carrier anchor. Use P6a's training
faults. For all fits add .6 smooth L1 distillation of the three
original decision logits, standardized by original development
deviations floored at .1. The intact pretrained controller and the
later task observations are available to this loss during
development. They supply no extra inputs to the final world query.

Compare CONTINUE, which weights both final cue losses equally,
REWEIGHT, which adds .35 final fourth-query loss, and TEMPORAL,
which adds .35 times the mean of two fourth-query losses.
TEMPORAL passes the live latent after updates four and six
through the same final world reader in the maintained basis, with
zero discrepancy. No temporal taps execute during evaluation.
REWEIGHT supplies the same labels and auxiliary weight at the
final opportunity. Record the inherited P6a checkpoint as a
non-adapted reference on the same held-out worlds.

Use offsets 3500–3507 as fresh P5r test histories. Freeze the
P6a evaluation criteria. The primary training comparison requires
TEMPORAL to improve fourth-query AUROC by .05 over both CONTINUE
and REWEIGHT, with first-query AUROC declining by at most .02
relative to either, in at least six substrates. Separately report
the original P6a conjunction, and original decision disagreement
versus the fully frozen architecture. Treat a joint disagreement
reduction of .05 from the inherited P6a adapted checkpoint as
material, and allow at most .02 excess versus REWEIGHT for the
temporal arm to clear the preservation check. Average the two
disagreement rates equally per life with unavailable reports masked,
as in P6a. Priors are .9 for replay, .35 for the training comparison,
and .25 for simultaneous improvement and preservation.

| Admission | Answer |
| --- | --- |
| Q1 | Test learning of more than one persistent world item alongside separate integrity access. |
| Q2 | Does a training signal tied to cue arrival improve delayed access beyond higher final weighting? |
| Q3 | Miss the .05 AUROC effect or compromise first-cue access. |
| Q4 | Equal labels, checkpoints, inference, and preservation objective, including final-only reweighting. |
| Q5 | P6a learned only the first of two world queries and frequently changed prior decisions. |
| Q6 | Use the richer acquired carrier in live self-maintenance and world reporting. |
| Q7 | Try physically allocating maintained memory across cue arrivals and independently vary capacity. |
| Q8 | Additional supervised training on the same recurrent carrier, with training-only taps. |
| Q9 | Engineering study of acquiring temporally retained content under a maintenance budget. |
| Q10 | A positive result supports retained-cue learning under these interventions and labels. |
| Q11 | World representation and dissociable integrity readout, relevant to Layers 3–4. |
| Q12 | Maintenance and repair law, context, and supervision remain supplied. |
| Q13 | Tests whether loss timing or physical persistence is the nearer bottleneck. |

Q-EXIST reuses the same deployed architecture. Q-LEARN compares
when supervision is given. Q-CAUSE retains the P6a matched readout
swaps. Q-NECESSITY/VALUE compares trained alternatives with identical
inference and protection.
