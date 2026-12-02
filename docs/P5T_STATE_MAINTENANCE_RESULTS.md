# P5t active restoration of partially erased live evidence

2026-12-02. **DAMAGE_WITHOUT_CREDITED_RESTORATION**. The design at
`40cdd7d9` was committed before collection. Partial erasure reduced
payoff in all eight agents, with seven clearing the damage margin.
The neural restorer cleared the joint damage and net-recovery gate in
four of eight. Six were required.

| Measure | Median |
| --- | ---: |
| Intact payoff minus erased payoff | +.04834 |
| Neural restoration gain over erasure after debit | +.02150 |
| Linear ridge restoration gain over erasure after debit | +.03566 |
| Neural restoration gain over linear after debit | +.00195 |
| Erased coordinate MSE without restoration | .40897 |
| Erased coordinate MSE after neural restoration | .01584 |
| Erased coordinate MSE after linear restoration | .02202 |

The neural restorer's point estimates improved on passive erasure in all
eight agents, with four meeting the minimum improvement margin. It beat
ridge on task payoff in four. Coordinate error improved strongly, and
the nonlinear model reconstructed coordinates more accurately. The
behavioral result gives a reason to train the next restorer against
the two decision-relevant readouts instead of treating all coordinates
as equally important. This is a new registered training recipe, with
the P5t results and margins retained.

Both arms saw the same partly erased live state and the supplied mask.
At runtime they received no clean copy. Reconstruction was triggered
once by the experiment and charged .02 task-payoff units. The debit is
an experimental cost, with no learned allocation of the restorer. P5t
supplies evidence that the shared live state is vulnerable under a
declared fault model. Reliable behavioral upkeep under the frozen
criterion, endogenous timing, and maintainer reconfiguration remain open.

All 32 arms passed validity and the exact output replay, including mask
parity and unchanged surviving coordinates. Four workers took 97.71s on
65,536 fresh simulated lifetimes. Use
`python run_p5t_restore.py --verify` from `lab/` to replay. The
experiment uses simulated variables only.
