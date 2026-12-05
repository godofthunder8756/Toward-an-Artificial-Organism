"""Compare the paired development targets from the P7z archive."""

from itertools import combinations
import json
from statistics import median

import numpy as np

import run_p7z_developmental_repair_priority as priority


def compare(differences, first, second):
    a, b = differences[:, [first, second]].T
    changed = (np.abs(a) > 1e-10) & (np.abs(b) > 1e-10)
    agrees = np.sign(a[changed]) == np.sign(b[changed])
    return int(changed.sum()), float(agrees.mean()), float(np.corrcoef(a, b)[0, 1])


def main():
    archive = json.loads((priority.OUT / 'raw.json').read_text(encoding='utf-8'))
    funded = []
    for row in archive['runs']:
        tape = priority.FILES.read_file(row['archive'])
        funded.append(tape['train_difference'][tape['train_paid'] > 0])
    total = sum(len(values) for values in funded)
    print('# P7z agreement between development targets\n')
    print('The contrasts compare map rebuilding against data protection on funded development opportunities.')
    print('Sign agreement uses cases where both targets changed. Pearson correlation uses all funded pairs.')
    print('Both statistics are medians across substrates. This analysis is exploratory.\n')
    print('| Targets | Jointly changed pairs | Total funded pairs | Sign agreement | Pearson correlation |')
    print('| --- | ---: | ---: | ---: | ---: |')
    for first, second in combinations(range(len(priority.MODELS)), 2):
        counts, agreements, correlations = zip(*(compare(values, first, second) for values in funded), strict=True)
        names = f'{priority.MODELS[first]} and {priority.MODELS[second]}'
        print(f'| {names} | {sum(counts)} | {total} | {median(agreements):.2%} | {median(correlations):.3f} |')


if __name__ == '__main__':
    main()
