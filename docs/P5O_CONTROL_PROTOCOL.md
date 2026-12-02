# P5o forecast-dependent repair of the acquired agent's memory

2026-12-02. Engineering discovery under the PI's Layers 0–6 continuation
request. Freeze the study before running fresh trajectories.

| Admission question | Answer |
| --- | --- |
| Q1 | Can an estimate built from acquired own-memory evidence guide useful maintenance? |
| Q2 | Does the frozen P5n full-history forecast improve one repair decision under a finite task objective? |
| Q3 | Failing either the choice-use or payoff gate defeats the corresponding positive conclusion for this rule and setting. |
| Q4 | Compare the P5n validation-selected full-suffix estimator, full-history logistic estimator, random repair near the same rate, always repair and never repair. Use a uniform decision rule across forecast arms. |
| Q5 | P0d/P0e support own-memory regulation and integrity use. P5m admits the acquired source, and P5n measures forecast value. The missing test is the effect at a repair decision with real downtime. |
| Q6 | Success justifies a controlled replication and testing acquisition of the forecast-to-repair connection under repeat decisions. |
| Q7 | A negative payoff result leaves the forecasting result intact. Inspect whether fixed cost, calibration or instantaneous risk versus repair benefit explains the limit. |
| Q8 | Reuse the same acquired networks, wear world and forecast weights. Add one supplied rule where the existing repair action occurs. |
| Q9 | Causal functional composition in a supplied control harness. |
| Q10 | One decision and bounded utility. The acquired base, learned forecast, supplied composition and policy acquisition are distinguishable. |
| Q11 | Tests whether persistent evidence can close a loop through regulation of the monitored substrate. This links Layers 0, 1, 4 and the Layer 5 hypothesis without presuming layer order. Layers 2 and 3 receive no new test here. Layer 6 remains the phenomenal boundary. |
| Q12 | Repair changes wear of the frozen agent's actual recurrent memory. The hazard law, first repair, interface and comparison schedules are supplied. |
| Q13 | Success supports a particular connection from evaluation through temporal prediction to maintenance. Simpler rivals may realize the same role. |

## Mechanism and arms

Use all eight P5n substrates (6300–6307). Verify P0d base hashes, P5m
directions and P5n data/forecaster hashes. Preserve base recurrent state.
Use the P5m mixed-susceptibility world and common initialization per fresh
batch tag 78000–78031. There are 32 donor batches of 128 environments per
substrate and arm. Six arms use the same starting tapes. Actions and donor
participation can cause subsequent trajectory divergence. Inference units
are the substrate and whole paired donor batch.

Impose the same first repair after the sixth active probe. The native
seventh scheduled trial is canceled. Intervene once at the existing repair
decision just after the eighth **active** probe, which is the ninth
original scheduled slot. The only optional repair is at that point.
Its ordinary cost is cancellation of the tenth original slot. Defer
allows the next probe as usual. Further repairs are closed until the
end of measurement. Record the original cue/probe schedule before the
cancellations. Count rewards in the next eight original scheduled slots,
10–17, with canceled slots paying zero. Original sampled report correct
earns +1, wrong report earns the base world's existing penalty, and
abstention earns zero. Include all probes regardless of ambiguity.
The forecast target in P5n was an error on a clear probe. P5o uses actual
task utility, which can differ substantially because of abstention.

- FULL uses the frozen full-history P5n forecast. SUFFIX uses the
  P5n validation-selected whole-post-repair-history forecast. LOGISTIC
  uses the frozen full-history logistic model. Each recommends repair
  when its score exceeds its own median on the original P5n validation
  data. No outcome from P5o chooses thresholds or models. Normalization
  comes from the original P5n fit batches.
- SHAM replaces the FULL forecast at the threshold interface with an
  independent draw from its P5n validation forecasts. Its rule and
  threshold are the same as FULL. This approximately matches repair rate
  and breaks the relation to current evidence. Choose each draw on a
  separate fixed RNG stream.
- ALWAYS and NEVER repair or defer at the optional decision unconditionally.

Run the six arms in the actual environment. In FULL additionally evaluate
the corresponding SHAM choice on exactly the same reaching history without
applying it. The difference tests the causal effect of that input at the
supplied interface. The independently run SHAM arm measures outcome change
in the environment. History is available up to the eighth probe. Wear,
class, damage and next-probe information remain outside the rule. Log
per-environment score, choice and original-slot payoff. Reuse the P5m
actual overwrite and task machinery.

## Forecast use and payoff

Require the complete fixed sample, finite scores and payoffs, at least .99
successful donor application per arm, exactly one initial repair, the
specified optional repair or deferral, and exactly eight scored slot
opportunities per environment with seven active probes if repaired and
eight if deferred.

- **Use:** a same-history shadow action disagreement rate >= .10 in >=6/8
  FULL substrates. The semantic ceiling is sensitivity of a supplied
  forecast-to-action connection.
- **Value:** compare FULL mean payoff over the measured window to each
  alternative. Use the best realized rival per substrate, including the
  two extreme clock rules. Require FULL minus that best rival >= .02
  payoff per lifetime in >=6/8. This post-test maximum gives an optimistic
  comparison to the alternatives rather than selecting the weakest.
  Report full pairwise differences and paired batch standard errors.
- **Rate parity:** among FULL, SUFFIX, LOGISTIC and SHAM, the largest
  repair-rate difference must be <= .06 per substrate to count that
  substrate as a payoff pass. Always and never intentionally bracket
  the rate. Report all rates. Any payoff difference when rate parity
  fails is descriptive.

Return `CONTROL_VALUE_DISCOVERY` when valid and both use and rate-qualified
value pass in the same >=6/8 substrates. Otherwise use
`FORECAST_CHANGES_CHOICE_WITHOUT_CREDITED_VALUE` when the use gate passes,
`NOT_DEMONSTRATED_AT_FIXED_RULE` when it fails, or `UNDETERMINED` when
validity fails. Report separate gate counts. Pre-data expectations are
.95 validity, .95 use and .30 joint value. The margin is in task payoff
units. It makes no efficiency or universal architecture requirement.

## Verification and scope

Q-EXIST tests the assembled mechanism. Q-LEARN of the base and forecast are
inherited from earlier studies, while the connection is supplied. Q-CAUSE
operates through the forecast input and actual repair action. Q-VALUE
compares realized utility under matched tested rivals. Testing a single
threshold on next-error risk may underperform a predictor of repair's
incremental benefit. A negative result at this threshold leaves that
hypothesis open. Keep frozen weights through the entire run, and verify
decision replay, hashes, scoring and original-slot coverage. The study
uses simulated memory and fixed finite measurement windows. Operator
control is outside the world and its objective.
