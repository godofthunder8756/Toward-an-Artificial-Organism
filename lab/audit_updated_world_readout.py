"""Estimate the usable external signal after the archived P7g world update."""

import json
from statistics import median

import numpy as np

import run_p7g_outcome_trained_source_upkeep as study


THRESHOLDS = np.array([-.35, 0., .35])
DIRECT_NOISE = (.08, .16, .24)


def audit(archive, law, seed, cause):
    def read(key, arm='OUTCOME'):
        return archive[f'{law}_{arm}_{cause}_{key}']

    eligible = np.isfinite(read('world_prediction'))
    world = read('world_target')[eligible, None]
    shifted = law == 'SHIFTED'
    rng = np.random.default_rng(np.random.SeedSequence([seed, int(shifted), 85951]))
    noise = rng.standard_normal(int(eligible.sum()))
    adc = noise * (.08 if shifted else .05)
    labels = world > THRESHOLDS
    ambiguous = np.abs(world - THRESHOLDS) < .20

    def score(observation):
        answers = observation[:, None] > THRESHOLDS
        correct = answers == labels
        return np.array([correct.mean(), correct[ambiguous].mean()])

    prior = score(read('before_external')[eligible] + adc)
    updated = score(read('after_external')[eligible] + adc)
    analytic = score(read('after_external', 'ANALYTIC')[eligible] + adc)
    forced = score(read('after_external', 'FORCE_WORLD')[eligible] + adc)
    estimates = {'before_after': updated - prior, 'over_analytic': updated - analytic,
                 'over_forced_world': updated - forced, 'updated': updated}
    for sd in DIRECT_NOISE:
        fresh = score(world[:, 0] + noise * sd)
        estimates[f'over_fresh_sd_{sd:.2f}'] = updated - fresh
    return estimates


def main():
    rows = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    read = study.ledger.online.scheduled.live.live.continued.read_file
    archives = [read(row['archive']) for row in rows]
    for law in ('MATCHED', 'SHIFTED'):
        for cause, label in enumerate(('EXTERNAL', 'INTERNAL')):
            print(law, label)
            results = [audit(item, law, row['seed'], cause) for item, row in zip(archives, rows, strict=True)]
            for key in results[0]:
                overall, near = (median(100. * row[key][i] for row in results) for i in range(2))
                print(f'{key} overall={overall:+.6f} points near_threshold={near:+.6f} points')


if __name__ == '__main__':
    main()
