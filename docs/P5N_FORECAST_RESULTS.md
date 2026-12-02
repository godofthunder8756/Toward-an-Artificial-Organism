# P5n forecasting with the acquired memory monitor

2026-12-02. **FORECAST_HISTORY_DISCOVERY**, six of eight frozen substrates
passed both prospective thresholds. The design at `8d91e2c9` was committed
before fresh trajectory collection. All eight substrates from P5m were
retained, including the historical maintenance-loop nonlearner.

## Values

Medians of eight substrate-level differences in Brier error. Positive
values favor the full-history consumer, or indicate a loss after swapping
its earlier input signals. Each condition has 14,315 clear test targets.

| Measurement | Mixed susceptibility | Equal susceptibility |
| --- | ---: | ---: |
| Full-history gain over selected whole-suffix rival | +.001007 | −.000684 |
| Loss after swapping earlier signals | +.002668 | +.000054 |
| Gain over confidence and abstention history | +.000390 | −.000216 |
| Gain over full-history regularized logistic regression | +.002163 | +.000629 |
| Joint passes | 6/8 | 1/8 |

The relative median mixed-condition gain versus the selected suffix rival
is **0.99%**. Brier reduction measures probability-forecast quality.
The target was candidate error on a clear ninth probe, including cases
where the policy abstained. There were 1,803 mixed-condition errors and
1,884 equal-condition errors. Donor application exceeded .9995 in every
substrate and condition.

## Interpretation

The monitor of an acquired recurrent memory supplied evidence for a
learned forecast of that same memory's future reliability. A separate
24-unit GRU consumer used the history spanning repair. Its main rival
received every post-repair observation and was selected on distinct
validation batches from a recurrent model, an MLP, logistic regression
and training prevalence. The base agent kept its running state in every
condition. The result concerns the added value of earlier signals beyond
post-repair observations that can themselves carry history.

Swapping earlier signals at the forecast input held the receiving agent,
its post-repair observations, and the target fixed. Seven mixed substrates
had positive swap loss. In seed 6307 the swap degraded the forecaster
even though it was worse than the suffix rival before the swap. History
use and incremental forecast value are distinct. The same distinction
matters for later behavioral interventions.

FULL beat the confidence-history variant by at least .00025 in six
substrates, a descriptive comparison. That variant received confidence
and abstention throughout, and the integrity coordinate after repair. The
full-history logistic comparator received the same measured history
and simple summaries. FULL beat this fitted comparator in eight of eight
mixed substrates. The broader ordinary statistical explanation remains
open. A latent-state predictor could exploit repair dynamics more directly
than this regression.

The equal-hazard diagnostic removes the persistent class effect and changes
the wear mixture. Its weaker history result is consistent with the role of
persistent susceptibility. The result leaves the internal representation
unidentified. Donor swaps match observed suffix features across batches.
The combined inputs can still depart from the joint history distribution
because the base agent carries state. Median matching distance was .178
in standardized suffix coordinates in the mixed condition.

## Against expectations

Validity (.95), the joint gate (.60) and FULL gaining at least .00025 over
CONFIDENCE in at least six substrates (.35, descriptive) all passed.
Each mixed substrate's forecast margin is reported with a batch-level
standard error. The median such error is .000837. These are discovery
results from eight previously used substrates on fresh trajectories.
Confirmation requires independent replication.

## Scope and next causal test

Q-EXIST and Q-LEARN have positive discovery evidence for temporal forecasting
from acquired own-memory evidence. Q-CAUSE concerns the forecast output under
the input swap. Q-VALUE is the held-out gain against the tested suffix
family. The consumer, objective and initial repair schedule were supplied.
Repair decisions and their value were outside this study. The result adds
a measured link from acquired monitoring to prediction while leaving its
place in the provisional layer map open.

The next control experiment should measure how much repair can help when
it costs a trial. Use a finite continuation after the decision so the
outcome includes both downtime and restored memory. Compare decision rules
that get the full-history or suffix forecast, together with a matched
ordinary estimator. Intervene at the forecast-to-decision interface while
keeping the evidence and model weights fixed. Measure both the action
change and the payoff change. An effect on repair choice alone would
demonstrate use. An advantage over the matched rules would address control
value. Shared donor states require evaluation at the donor-batch level.

## Verification

Four CPU workers collected 163,840 lifetimes across both conditions, with
40 fit, 12 validation and 28 test batches per substrate and condition.
Collection, fitting and scoring took 188.45 seconds. Ten focused unit
tests passed. All 16 substrate-condition groups reproduced their predictions
exactly from saved forecaster weights. The report reproduced byte for byte.
Source and artifact hashes passed verification, and independent Brier
calculations matched both primary comparisons in every group. Every swap
donor came from a different batch. The run finished without logged errors.
The resource measurement describes this run only.

Artifacts and `verification.json` are in `lab/p5n_forecast/discovery/`.
Replay from `lab/` with `python run_p5n_forecast.py --verify`.

All measurements concern simulated memory and finite episodes. Operator
control remains outside the simulation.
