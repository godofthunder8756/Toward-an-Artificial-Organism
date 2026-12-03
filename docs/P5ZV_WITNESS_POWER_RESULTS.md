# P5zv maintenance dependence of internal evaluation

**ACTIVE-EVALUATOR GATE PASSED IN 8/8.** Keeping the two observer
values powered preserves the discrimination of faults in the
same data carrier. The comparison exceeds the registered margin
against every halted and compensated variant for both fault
types. The design was frozen at `c9150ea4`.

| Witness maintenance | Median overwrite AUROC | Median unseen erasure AUROC | Median weighted error after correction |
| --- | ---: | ---: | ---: |
| Powered | .8012 | .7336 | .39% |
| Eight ticks without power | .5666 | .5681 | 2.25% |
| Eight ticks, known scale compensation | .6747 | .6344 | .83% |
| Full halt | .5602 | .5652 | 2.47% |
| Full halt, known scale compensation | .5098 | .5052 | 4.86% |
| Full halt, training-fitted denoising | .5563 | .5648 | 2.05% |
| Restore the powered values | .8012 | .7336 | .39% |

The same data, current task evidence and observed faults are used
throughout. The physical ledger contains 96 writes in every
condition, with unused witness power sent to dummy loads. Each
fault classifier is independently calibrated. Restoring the
powered witness reproduces the feature and result exactly.
Inverse scaling amplifies the same post-wear noise and loses
discriminative value after a full halt.

Repairs use the resulting local witness and have the same token
count in every powered or faded comparison. Powered correction's
paired median gains are .76 points over no correction and
1.66 points over the fitted halted control. These head effects
are held-fixed and do not measure actual task payoff. The work
tests dependence on active power under the supplied wear and
measurement-noise law. The fitted classifiers, matched costs and
complete report replayed from 8,192 fresh intact observation
trajectories and their recorded procedural disturbances.
