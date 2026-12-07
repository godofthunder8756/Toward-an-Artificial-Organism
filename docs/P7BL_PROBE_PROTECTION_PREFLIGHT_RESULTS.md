# P7bl's raw-cue model misses the probe versus protection gate

P7bl trained on 3,859 funded offers with paired measurements of renewal
and protection. The development screen used 3,350 further paired scheduled
offers across the eight frozen substrates. Each chosen action's gain is
the change in next-offer Brier score attributable to its renewed or
protected record. Both actions cost one unit. The deployment gate required
at least .001 improvement over the action-specific mean in six of eight
substrates under both laws on offers after paid switching.

| Evidence on post-switch offers | Matched law | Shifted law |
| --- | ---: | ---: |
| Paired offers | 312 | 283 |
| Renewal had higher gain | 177 | 155 |
| Protection had higher gain | 126 | 119 |
| Learned selection gain per offer | +.000484 | −.003547 |
| Mean-credit selection gain per offer | +.001292 | −.001536 |
| Learned selection regret per offer | .009924 | .010870 |
| Mean-credit selection regret per offer | .009116 | .008860 |
| Substrates meeting the registered gain and sample requirements | 4 / 8 | 0 / 8 |

The matched-law learned direction accuracy among nonzero differences was
58.7%, compared with 58.4% for the mean-credit policy. The shifted-law
values were 49.3% and 56.6%. In both law cohorts the learned selection
had greater regret and lower mean gain from its chosen actions. Across all
screen offers, including those without a preceding paid switch, mean
credit also yielded greater mean gain under each law.

There is room to choose between the experiments' two paid actions, and the
raw-cue fit does not use that room reliably across laws. The screen used
supplied actions on common offers. It leaves ordinary purchase choices
and closure in the same continuing life to a prospective experiment.

From `lab/`, run
`..\.venv\Scripts\python.exe -m run_p7bl_probe_protection_preflight`.
The source snapshot is `dd43de09`.
An independent replay reproduced every score and all 190 recorded source
hashes.

[Frozen preflight](P7BL_PROBE_PROTECTION_PREFLIGHT.md) · [Archived screen](../lab/p7bl_probe_protection_preflight/development/raw.json)
