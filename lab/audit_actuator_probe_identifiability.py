"""Measure the actuator information in P7x's actual short corrective pulses."""

import json

import numpy as np

import run_p7x_recurring_receipt_revision as revision


def counts(row, law, lower, upper):
    tape = revision.FILES.read_file(row['archive'])

    def data(key):
        return tape[f'{law}_INPUT_{key}']

    command = data('magnitude')
    changed = data('changed')
    eligible = (command >= lower) & (command < upper) & changed & (command > 0.)
    magnitude = command[eligible]
    weight = magnitude**2 / (magnitude**2 + .01)
    measured = data('receipt_new')[eligible] / weight
    # Here the assay's actuator constants may be used to diagnose its readout.
    midpoint = .675 if law == 'MATCHED' else .65
    address = data('last')[eligible]
    actual = data('gain_label')[eligible] == address
    return int(eligible.sum()), int(((measured > midpoint) == actual).sum())


def main():
    saved = json.loads((revision.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    print('# P7x empirical actuator information by command magnitude\n')
    print('Counts cover hidden gain swaps only. Accuracy classifies whether the actual operated contact is the stronger one.')
    print('The calculation uses the known midpoint of the two actuator gains. It is a diagnostic of available evidence.\n')
    print('| Absolute command | Matched cases | Matched accuracy | Shifted cases | Shifted accuracy |')
    print('| --- | ---: | ---: | ---: | ---: |')
    for lower, upper in ((0., .05), (.05, .10), (.10, .14), (.14, .20), (.20, .33)):
        cells = []
        for law, _ in revision.relay.LAWS:
            trials = [counts(row, law, lower, upper) for row in saved]
            n, good = (sum(c) for c in zip(*trials, strict=True))
            cells += [str(n), f'{good / n:.2%}' if n else '—']
        print(f'| [{lower:.2f}, {upper:.2f}) | ' + ' | '.join(cells) + ' |')


if __name__ == '__main__':
    main()
