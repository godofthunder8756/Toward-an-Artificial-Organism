# P5o using a reliability forecast to choose repair

2026-12-02. **FORECAST_CHANGES_CHOICE_WITHOUT_CREDITED_VALUE**.
The design was committed at `9c98df33` before fresh trajectories.
The forecast changed repair choices under the supplied decision rule in
all eight substrates. Three passed the predefined payoff margin over the
strongest rival. The joint gate required six.

## Results

The full-history rule earned a median 2.6354 probe payoff over eight scheduled
opportunities and repaired at a median rate of 51.43%. Payoff includes the
lost probe when repair cancels a trial. The figures below are medians of
paired differences within substrate.

| Comparator | Full-history payoff gain | Positive substrates |
| --- | ---: | ---: |
| Best post-repair-only forecaster, selected in P5n | +.06360 | 8/8 |
| Same threshold on unrelated forecasts | +.16345 | 8/8 |
| Always repair | +.11719 | 8/8 |
| Never repair | +.21777 | 8/8 |
| Logistic estimator with the same full history | +.01184 | 6/8 |

Replacing the genuine forecast with a draw from its validation distribution
changed a median **50.45%** of same-history repair choices. Running the
sham intervention in the environment also reduced payoff. The largest
repair-rate gap among the four approximately rate-matched arms had a median
of 2.67 percentage points and a maximum of 3.03 points. All eight matched
the six-point tolerance. Median paired-batch standard error was .01685
against the selected suffix and .01433 against logistic.

Logistic was the strongest realized rival for every substrate. It also
earned more than the suffix-only or unrelated-forecast rules in all eight
substrates, with median gains of .04675 and .14417 respectively. These are
descriptive comparisons. They support the importance of what historical
information reaches the choice and leave the distinctive contribution of
the recurrent consumer unresolved at the predefined margin.

## Interpretation across the layer map

| Layer | What this run bears on |
| --- | --- |
| 0 | Donor overwrites affect the frozen agent's actual recurrent memory. Repair resets wear and cancels a real probe opportunity. |
| 1 | History-based targeting improves payoff relative to suffix-only, random and two static control rules in the eight tested agents. This is one optional decision. |
| 2 | The original cue content and reporting task supplies the consequences of memory failure. Mechanisms of modular representation were outside the intervention. |
| 3 | The interface passes a forecast to a repair decision. Evidence for an acquired workspace or broadcast still requires a separate test with multiple consumers. |
| 4 | The forecast draws on the acquired same-memory integrity monitor from P0d/P5m and report confidence observations. |
| 5 | A learned forecast using evidence spanning repair can causally guide a maintenance choice through a supplied connection. This is a precursor to the lifetime organization hypothesis. Acquisition of the connection and repeated self-directed use are open. |
| 6 | The phenomenal question remains outside the tested functional claims. |

The intervention changes the forecast supplied to a fixed decision rule on
the same history. This establishes a causal input-to-choice link in that
assembly. An override supplies the median threshold and the connection to
the base agent's existing action. The agent does not acquire that connection
in this experiment. Interactions between asynchronous environments can
change the donor states and subsequent histories after any optional
decision. Measured payoff is therefore an actual whole-policy outcome.

Q-EXIST is supported for the supplied composition. Q-LEARN of the base
monitor and temporal forecast is inherited from P0d and P5n. Q-CAUSE is
supported for the input at the tested interface. Q-VALUE passed the
predefined strongest-rival margin in 3/8 and fell short of the study gate.
An ordinary estimator with the same observations remains a viable account
of the useful control role. The results do not imply that the logistic
and recurrent estimators are precisely equivalent.

## Against expectations and next question

Validity (.95 prior) and choice use (.95) passed. Joint value (.30) missed
the gate. The weaker rival contrasts remain informative about access to
useful evidence. Keep the statistical history estimator as a serious
baseline in the next test. The next architectural question is whether a
decision mechanism can **learn** to use persistent evidence over repeated
repair opportunities. A target that estimates the difference in finite
return between repair and deferral can distinguish action benefit from
future error risk. A separate access experiment can then ask whether the
same acquired estimate informs another decision with its own behavioral
consequences.

## Verification

All 48 arms passed validity. The experiment ran 196,608 simulated
lifetimes in 1,536 donor batches. Collection and scoring took 271.63
seconds with four CPU workers. Thirteen focused unit tests passed. Source
hashes and normalized design blobs matched. All 48 saved arms reproduced
their forecasts, repair decisions, metrics and report exactly. An
independent audit confirmed that the first six probe histories matched
across all arms, and that each optional repair removed exactly the
designated scored opportunity and contributed zero in that slot.

Raw evidence, results, traces and verification are in
`lab/p5o_control/discovery/`. Replay from `lab/` using
`python run_p5o_control.py --verify`.

All effects concern simulated memory and the specified finite task
objective. Operator control remains outside the simulation.
