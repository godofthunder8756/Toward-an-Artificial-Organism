"""Locate errors in the factored scorer with held split-draw substitutions."""

import json

import numpy as np

from audit_p7aw_earnings_continuation import read_runs
import run_p7bq_factored_assessment_value as study


REPLACEMENTS = {'LEARNED': (), 'MOVEMENT': (0, 2), 'RESIDUAL': (1, 3), 'COVARIANCE': (4,),
                'ALL': (0, 1, 2, 3, 4)}


def audit(data, prefix):
    first, second = np.split(data[prefix + 'components'], 2, axis=1)
    known = study.statistics(first)
    predicted = data[prefix + 'predicted_moments']
    test = data[prefix + 'draws'][:, first.shape[1]:].mean(1)
    fixed = data[prefix + 'value_FIXED'].argmax(1)
    rows = np.arange(len(test))
    results = {'offers': len(test), 'fixed_gain': float(test[rows, fixed].mean()), 'scores': {}}
    for name, columns in REPLACEMENTS.items():
        features = predicted.copy()
        features[..., columns] = known[..., columns]
        scores = study.value(features, covariance=True)
        chosen = scores.argmax(1)
        gain = test[rows, chosen]
        results['scores'][name] = {'gain': float(gain.mean()), 'chosen_probe': int((chosen == 0).sum())}
    archived = data[prefix + 'value_COVARIANCE']
    np.testing.assert_array_equal(study.value(predicted, covariance=True), archived)
    np.testing.assert_allclose(study.value(known, covariance=True),
                               data[prefix + 'draws'][:, :first.shape[1]].mean(1), rtol=0., atol=2e-15)
    second_truth = study.statistics(second)
    groups = {k: v for k, v in REPLACEMENTS.items() if v and k != 'ALL'}
    results['rmse'] = {k: np.sqrt(np.square((predicted - second_truth)[..., idx]).mean()).item()
                       for k, idx in groups.items()}
    return results


def main():
    scored = []
    for row in read_runs(study.OUT):
        data = study.trial.study.FILES.read_file(row['archive'])
        scored.append({'seed': row['seed'], 'result': {law: audit(data, f'HELD_{law}_')
                                                     for law, _ in study.trial.study.relay.LAWS}})
    print(json.dumps(scored, indent=2))


if __name__ == '__main__':
    main()
