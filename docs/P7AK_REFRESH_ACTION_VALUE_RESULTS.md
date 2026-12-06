# P7ak a predicted refresh benefit changed purchases more often than repairs

P7ak trained a controller to predict the verification benefit of spending an earned unit on a fresh calibration. At the final held-out decision, the simulator tried saving, protecting the data, and refreshing from exactly the same state. The live controller chose using its own measured information. Exchanging its predicted refresh benefit across funded cases left the other predictions, observed data and starting balance fixed.

| Registered criterion | Scheduled matched | Scheduled shifted | Acquired matched | Acquired shifted |
| --- | ---: | ---: | ---: | ---: |
| Better refresh benefit prediction than both simpler models | 0/8 | 1/8 | 0/8 | 0/8 |
| Causal change to both acquisition and final errors at the registered rates | 1/8 | 0/8 | 1/8 | 1/8 |
| Sustained benefit over all equal-price controls | 0/8 | 0/8 | 0/8 | 0/8 |

All eight substrates in both laws supplied at least 25 funded held-out cases in both booking modes. The exchange switched whether to refresh in 308 of 861 acquired opportunities. It changed 10 actual repair commands or routes and six final error patterns. Among those six lives, the original policy had fewer final errors than the exchanged policy in one and more in five. There were 2,029 refresh switches, 71 changed commands or routes and 26 changed final error patterns in 5,465 scheduled opportunities. Restoring the same predicted value recovered the original actions, payments and final data.

At those same 861 acquired states, directly forcing refresh versus save changed 36 commands and eight final error patterns under learned reliance. Fixing reliance to the weighted rule raised those counts to 72 and 14. The learned reliance gate therefore explains some of the weak effect, while few refreshes changed the first-order repair even under forced reliance. Final data effects were sparse under both reliance rules.

An exploratory decomposition used the same recorded verification losses. Of the 861 funded acquired states, 24 had a forced refresh-versus-save loss difference larger than the prespecified .000001 tolerance. The median across substrates of the verification advantage of picking the better of those two actions in hindsight over the best fixed action was below .000001 in each law. Including protection increased that median advantage to .00591 matched and .00817 shifted. The full controller's learned allocation still lost .00044 and .00240 to the best fixed action at the same states. This points to weak immediate leverage from buying this calibration. A retrospective chooser had more room to improve when it could also choose protection.

During development, where the first-round target included one further round, a refresh changed that loss beyond tolerance in 223 of 2,586 funded cases. Refresh was better than saving in 117 of those cases and worse in 106. At the last round the rates were 58 of 2,829, with 22 improvements and 36 deteriorations. This exploratory comparison uses different development states at each decision. It gives a reason to test consequences further into the same life without attributing the difference in rates to the horizon alone.

The experiment provides causal evidence that a learned estimate of a candidate maintenance action can steer purchases at fixed evidence and power, with limited downstream consequences. The richest predictor failed to clear its held-out learning criterion. The two-decision assay only tests immediate consequences at the last decision and one additional round for the first fitted target. The decision menu, external verification signal during fitting, disturbance laws, and finite carrier remain supplied. This is evidence about the functional N4-to-N5 connection on these simulated carriers. Subjective awareness remains unestablished.

[Frozen protocol](P7AK_REFRESH_ACTION_VALUE_PROTOCOL.md) · [Full report](../lab/p7ak_refresh_action_value/discovery/REPORT.md)
