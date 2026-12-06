"""Compare immediate and final repair preferences on the same physical route pairs."""

import json
from statistics import median

import numpy as np

import run_p7ae_need_conditioned_repair_route as study


def compare(row, law, context):
    tape = study.FILES.read_file(row['archive'])

    def data(arm, key):
        return tape[f'{law}_{context}_{arm}_{key}']

    selected = data('WORLD', 'booked')
    earlier = data('input', 'earlier')[selected]
    local = np.stack([np.square(data(arm, 'actual')[selected, 0] - earlier).mean(1) for arm in ('BODY', 'WORLD')], axis=1)
    final = np.stack([data(arm, 'registered')[selected, -1].mean(1) for arm in ('BODY', 'WORLD')], axis=1)
    delta_local, delta_final = local[:, 0] - local[:, 1], final[:, 0] - final[:, 1]
    changed = (np.abs(delta_local) > 1e-10) & (np.abs(delta_final) > 1e-10)
    same = np.sign(delta_local[changed]) == np.sign(delta_final[changed])
    fixed = final.mean(0).min()
    immediate = final[np.arange(len(local)), local.argmin(1)].mean()
    hindsight = final.min(1).mean()
    return len(local), int(changed.sum()), int(same.sum()), float(fixed - immediate), float(fixed - hindsight)


def main():
    rows = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    print('# P7ae immediate versus later repair value\n')
    print('Compare actual just-repaired voltage to the earlier noisy reading and final register error to simulator truth.')
    print('The physically forced outcomes share the same booked probe and price.')
    print('Both hindsight selectors have access to outcomes the live route chooser cannot observe.')
    print('The last two columns give paired median reductions in final error relative to the better fixed route.')
    print('This analysis is exploratory.\n')
    print('| Law | Booking | Cases | Both endpoints differ | Same preferred route | Agreement | Choose by immediate restoration | Choose by final outcome |')
    print('| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |')
    for law, _ in study.relay.LAWS:
        for context in study.CONTEXTS:
            n, changed, same, immediate, later = zip(*(compare(row, law, context) for row in rows), strict=True)
            rate = sum(same) / sum(changed)
            print(f'| {law} | {context} | {sum(n)} | {sum(changed)} | {sum(same)} | {rate:.2%} | {median(immediate):+.6f} | {median(later):+.6f} |')


if __name__ == '__main__':
    main()
