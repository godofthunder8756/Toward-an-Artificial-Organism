"""Measure the initial rebuilding tradeoff before policies earn different later charges."""

import json
from statistics import median

import numpy as np

import run_p7w_earned_configuration_reconstruction as test


def compare(item, law):
    tape = test.FILES.read_file(item['archive'])

    def first(arm, name):
        return tape[f'{law}_{arm}_{name}'][:, 0]

    use = first('MAP', 'charge')
    if not np.array_equal(use, first('DATA', 'charge')):
        raise ValueError('First-round budgets were not paired')
    if not np.allclose(first('MAP', 'initial_register'), first('DATA', 'initial_register'), rtol=0., atol=1e-9):
        raise ValueError('The same-state comparison began with a different carrier')
    map_error, data_error = (first(k, 'error')[use] for k in ('MAP', 'DATA'))
    differences = first('MAP', 'utility')[use] - first('DATA', 'utility')[use]
    gains = data_error.sum(1) > map_error.sum(1)
    high = tape[f'{law}_stronger'][use]
    return {'Funded initial lives': int(use.sum()),
            'Increase in stronger repair address': float((first('MAP', 'address')[use] == high).mean() -
                                                          (first('DATA', 'address')[use] == high).mean()),
            'Reduction in absolute register error rate': float(data_error.mean() - map_error.mean()),
            'Net reward, rebuilding minus data protection': float(differences.mean()),
            'Fraction with strictly fewer register errors': float(gains.mean()),
            'Fraction of integrity improvements with lower payoff': float(np.mean(differences[gains] < 0.))}


def main():
    data = json.loads((test.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    summary = [[compare(item, law) for item in data] for law, _ in test.relay.LAWS]
    print('# P7w first-round reconstruction and data protection\n')
    print('The initial state and its world-earned energy are paired before the two funding choices. Values are substrate medians except for counts.\n')
    print('| Measure | Matched | Shifted |')
    print('| --- | ---: | ---: |')
    for key in summary[0][0]:
        values = [[item[key] for item in law] for law in summary]
        cells = [str(sum(v)) if key == 'Funded initial lives' else f'{median(v):+.6f}' for v in values]
        print(f'| {key} | ' + ' | '.join(cells) + ' |')


if __name__ == '__main__':
    main()
