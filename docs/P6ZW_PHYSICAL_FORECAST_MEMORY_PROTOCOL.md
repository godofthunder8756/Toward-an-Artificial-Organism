# P6zw carry the self-state forecast in the original paid ledger

Engineering study. P6zu retained a write confirmation and the executed
correction in a study buffer until the terminal ADC read. Here the
carrier converts those quantities to a single forecast at midpoint,
then stores the forecast as an analog displacement on its maintained
ledger axis. The paid ledger already stores a three-way upkeep action.
Increase its symbol spacing from .55 to .90 in every lane and encode the
bounded forecast with gain .25. This supplies greater amplitude headroom
than P6zu. Comparisons hold that geometry and maximum displacement fixed.

At the existing terminal ledger ADC, decode the discrete upkeep action
and read the residual within that symbol's band. Use the residual to
recover the forecast and combine it with the unchanged calibration ADC.
The added variance is the existing nominal ledger ADC variance divided by
the square of the coding gain. The actual correction remains identical
across lanes. None of the online readers can see a study buffer of first
confirmations or forecasts at the terminal stage. The read uses only the
existing ledger ADC, the original calibration ADC, physical scale and
the same availability rule. Audit both actual state retention and
digital-code recovery. Record the analog drive as a separate resource.

`FULL` carries a forecast based on the physical write confirmation and
executed correction. `RAW` stores the same physical forecast and uses the
ordinary terminal calibration read. `PLANNED` stores a forecast of the
commanded state and executed correction. `REFERENCE` encodes the estimated
target instead. `FORECAST` carries the full forecast and ignores the
calibration ADC at the consumer. `REPLACED` substitutes the first command
for confirmation in the forecast only. The correction still uses actual
confirmation. Nominal noise constants are unchanged across evaluation laws.

Use fresh offsets 5010 through 5014 in each of the eight frozen carriers,
under both laws. The evaluation tracks physical state error and target
calibration error on eligible rows. Assess fault Brier, repair, query and
legacy payoff on all trials. Require every lane to meet the original paid
contact count, ADC and discrete ledger decoding audits.

1. Require `FULL` lower physical state MSE by at least .001 against both
   `RAW` and `FORECAST` and by .0002 against `PLANNED` in six of eight
   substrates under each law.
2. For causal use require `REPLACED` to change estimates by at least .01
   on 10% of eligible trials, with at least .0001 additional physical
   MSE, in six of eight under each law.
3. For task value require .001 higher joint utility than the matched
   `RAW`, `PLANNED` and `REFERENCE` controls, with no more than .002 lower
   query utility or higher fault Brier, in six of eight under each law.

| Admission | Answer |
| --- | --- |
| Q1 | Can the carrier keep its forward self-state estimate within its own maintained machinery? |
| Q2 | Can an analog displacement on the upkeep ledger support a useful later estimate? |
| Q3 | Physical and decoder audits fail, or the carried estimate offers no gain over matched simpler estimates. |
| Q4 | Raw ADC, commanded-state fusion, pure forecast and encoded target use the same physical coding and sensing opportunities. |
| Q5 | P6zu established the value of terminal fusion using study-buffer persistence. |
| Q6 | Connect the retained estimate to a second paid maintenance action. |
| Q7 | Measure ADC precision and coding-space limits before increasing storage capacity. |
| Q8 | Matched live runs with an analog code in the existing recurrent coordinate. |
| Q9 | A physically retained local self-state statistic with causal use at a later decision. |
| Q10 | The hand-designed code is tested in this carrier and its declared noise laws. |
| Q11 | An N4 estimate physically supported by N1, with a read-side contribution to N5. |
| Q12 | Ledger code, noise model, contact budget, sensor timing and source estimator remain supplied. |
| Q13 | Test whether the local estimator requires a host-side information path across its wear window. |

Q-EXIST verifies the analog and discrete ledger payloads. Q-LEARN is
outside the analytical design. Q-CAUSE substitutes the first confirmation
only in the encoded forecast. Q-NECESSITY/VALUE compares equal-shape codes
with the same sensor draws. The prior for the shifted state gate is .55.
