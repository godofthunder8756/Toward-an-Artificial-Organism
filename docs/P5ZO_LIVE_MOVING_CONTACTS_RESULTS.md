# P5zo live moving contact availability

**LIVE STATE-DEPENDENT GATE NOT MET.** At 12 usable addresses
one substrate meets the relative agreement criterion, and none
meets the relative payoff or full recurring criteria. Five
meet late active dependence. At nine usable, none meets the
relative agreement or live payoff criteria. The live protocol
was frozen at `b856463f`.

| Regime at 12 usable | Median joint agreement | Median live payoff, slots 10–17 |
| --- | ---: | ---: |
| STATE | 93.68% | 3.08398 |
| AVAILABLE | 94.06% | 3.08529 |
| PRIORITY | 93.68% | 3.08464 |
| Late halt | 79.14% | 3.07552 |

The median within-substrate STATE payoff differences were
+.00130 over AVAILABLE, zero over PRIORITY, and +.01497 over the
late halt. Clear slot-11 payoff was +.01432 over the halt at the
same median. The early input intervention changed the late map in
5.14% of lives, repair decisions in .13% and report decisions in
0.00% at the substrate median. These differences are paired and
distinct from subtracting column medians.

Changing usable contacts imposes real choices about where to
spend upkeep. All policies receive the same constraints. The
matched simpler learned policies are competitive and adaptive
access to the current carrier earns no registered live payoff
advantage here. Active power has a stronger causal effect than
which of the tested adaptive controllers selects the contacts.
This tests exogenous changes in availability; the contacts are
otherwise independent of earlier spending.

All nine audit families passed in all eight substrates. The maximum
state discrepancy against common replay was 2.97e-7. A total of
61,440 simulated lives executed in 96.85 seconds across four workers,
including the intact reference. Readouts, masks, budgets and reports
replayed exactly.
