"""Measure residual prediction error where it changes the paid action comparison."""

import json

import numpy as np

from audit_p7aw_earnings_continuation import read_runs
import run_p7br_error_frequency_value as study


def tape(data, prefix):
    return {k[len(prefix):]: v for k, v in data.items() if k.startswith(prefix)}


def evaluate(training, held):
    legacy, moments = study.factored.predict(training, held)
    np.testing.assert_array_equal(legacy['COVARIANCE'], held['value_COVARIANCE'])
    actual_moments = study.factored.statistics(held['components'])
    truth = actual_moments[..., 1]
    weight = actual_moments[..., 0]
    residuals = {'DIRECT_RESIDUAL': held['original_residual'].clip(-1., 1.),
                 'EVENT_RISK': held['event'] - held['withheld'],
                 'FIXED_EVENT': held['event_constant'] - held['withheld']}
    actual = held['draws'].mean(1)
    rows = np.arange(len(actual))
    output = {'offers': len(actual), 'fixed_gain': float(actual[rows, held['value_FIXED'].argmax(1)].mean()), 'models': {}}
    for name, r in residuals.items():
        changed = moments.copy()
        changed[..., 1] = r
        selected = study.factored.value(changed, covariance=True).argmax(1)
        errors = r - truth
        potential_bias = (2. * weight * errors).mean(axis=(-2, -1))
        action_bias = potential_bias[:, 0] - potential_bias[:, 1]
        output['models'][name] = {'residual_mse': float(np.square(errors).mean()),
                                  'implied_margin_mse': float(np.square(action_bias).mean()),
                                  'gain': float(actual[rows, selected].mean()), 'probe': int((selected == 0).sum())}
    return output


def main():
    training = {r['seed']: r for r in read_runs(study.factored.OUT)}
    results = []
    for row in read_runs(study.OUT):
        read = study.trial.study.FILES.read_file
        dev = tape(read(training[row['seed']]['archive']), 'DEV_MATCHED_')
        paired = read(row['archive'])
        results.append({'seed': row['seed'], 'result': {law: evaluate(dev, tape(paired, law + '_'))
                                                       for law, _ in study.trial.study.relay.LAWS}})
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
