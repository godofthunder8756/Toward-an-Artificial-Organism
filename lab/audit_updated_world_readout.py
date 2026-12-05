"""Estimate the usable external signal after the archived P7g world update."""

import json
from statistics import median

import numpy as np

import run_p7g_outcome_trained_source_upkeep as study


THRESHOLDS = np.array([-.35, 0., .35])


def audit(archive, law, seed):
    def read(key, arm='OUTCOME'):
        # Cause zero is the external disturbance.
        return archive[f'{law}_{arm}_0_{key}']

    eligible = np.isfinite(read('world_prediction'))
    world = read('world_target')[eligible, None]
    shifted = law == 'SHIFTED'
    rng = np.random.default_rng(np.random.SeedSequence([seed, int(shifted), 85951]))
    adc = rng.normal(0., .08 if shifted else .05, int(eligible.sum()))
    labels = world > THRESHOLDS
    ambiguous = np.abs(world - THRESHOLDS) < .20

    def score(field, arm='OUTCOME'):
        answers = read(field, arm)[eligible, None] + adc[:, None] > THRESHOLDS
        correct = answers == labels
        return np.array([correct.mean(), correct[ambiguous].mean()])

    prior = score('before_external')
    updated = score('after_external')
    analytic = score('after_external', 'ANALYTIC')
    return {'before_after': updated - prior, 'over_analytic': updated - analytic, 'updated': updated}


def main():
    rows = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    read = study.ledger.online.scheduled.live.live.continued.read_file
    archives = [read(row['archive']) for row in rows]
    for law in ('MATCHED', 'SHIFTED'):
        print(law)
        results = [audit(item, law, row['seed']) for item, row in zip(archives, rows, strict=True)]
        for key in results[0]:
            overall, near = (median(100. * row[key][i] for row in results) for i in range(2))
            print(f'{key} overall={overall:+.6f} points near_threshold={near:+.6f} points')


if __name__ == '__main__':
    main()
