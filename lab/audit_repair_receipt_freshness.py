"""Measure how informative a paid receipt remains at the next funded rebuild."""

import json
from statistics import median

import run_p7aa_shared_repair_budget as study


def compare(row, law, arm, reversal):
    tape = study.FILES.read_file(row['archive'])

    def data(key):
        return tape[f'{law}_arm_{arm}_{key}']

    action, faster, predicted = data('chosen'), data('fast'), data('history').argmax(2)
    linked = (action[:, 1:] == study.MAP) & (action[:, :-1] == study.PROBE)
    selected = linked & ((faster[:, 1:] != faster[:, :-1]) == reversal)
    earlier = (predicted[:, :-1] == faster[:, 1:])[selected]
    later = (predicted[:, 1:] == faster[:, 1:])[selected]
    return len(later), float(earlier.mean()), float(later.mean())


def main():
    saved = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))
    print('# P7aa paid receipt freshness at the next rebuild\n')
    print('Include only a paid rebuild immediately after a paid probe in the same policy trajectory.')
    print('Both noisy receipt readouts are scored against the actual stronger actuator at the rebuild.')
    print('This exploratory comparison conditions on an actuator reversal between rounds. Rates and paired gains are substrate medians.\n')
    print('| Law | Policy | Gain reversed | Linked cases | Receipt accuracy at probe | Receipt accuracy at rebuild | Paired gain |')
    print('| --- | --- | --- | ---: | ---: | ---: | ---: |')
    for law, _ in study.relay.LAWS:
        for arm in ('CHECK', 'CYCLE'):
            for reversal in (False, True):
                rows = [compare(row, law, arm, reversal) for row in saved['runs']]
                cases, before, after = zip(*rows, strict=True)
                gain = median(b - a for a, b in zip(before, after, strict=True))
                changed = 'Yes' if reversal else 'No'
                print(f'| {law} | {arm} | {changed} | {sum(cases)} | {median(before):.2%} | {median(after):.2%} | {gain:+.2%} |')


if __name__ == '__main__':
    main()
