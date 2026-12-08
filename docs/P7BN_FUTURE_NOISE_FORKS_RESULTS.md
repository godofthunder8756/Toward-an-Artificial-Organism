# Averaging future outcomes reveals a partly stable maintenance preference

P7bn compared the value of renewing and protecting a record on 772
funded offers after paid rewiring. Both actions spent one earned unit.
Each initial offer and completed purchase was evaluated under 24 future
draws. The first 12 draws selected a candidate action for each offer.
The remaining 12 independently measured the value of that choice.

| Law | Offers | Split-half direction agreement | Single-future choice gain | Averaged choice gain | Fixed action gain | Averaged margin | Substrates passing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Matched | 407 | 75.7% | −.000329 | +.002056 | −.000164 | +.002220 | 6 / 8 |
| Shifted | 365 | 70.6% | +.000520 | +.002466 | +.001675 | +.000791 | 1 / 8 |

The margin is the average improvement in next-offer Brier score above
the fixed-action control, using the specified physical cuts within each
paid action. Six matched substrates met the rule. Only seed 6305 met it
under both laws. Shifted seeds 6301 and 6307 cleared the numerical
margin with fewer than the 30 required offers. More directional
agreement than chance coexisted with a smaller advantage over the
fixed action under shifted noise.

The averaged choice had higher gain than selecting from the observed
single future. The assay conditions on the already completed branch
work and latent state, so the value gain measures the scope for
selection with access to simulated outcomes. It supplies labels for
the next test of a policy using only current local information.

Run the replay from `lab/` using
`..\.venv\Scripts\python.exe -m run_p7bn_future_noise_forks --verify`.
The source snapshot is `d22a16c6`. An independent run reproduced
all eight archives, every score and the report against 480 source hashes.

[Frozen protocol](P7BN_FUTURE_NOISE_FORKS_PROTOCOL.md) · [Archived report](../lab/p7bn_future_noise_forks/development/REPORT.md)
