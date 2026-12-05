"""Count actual maintenance changes mediated by world-earned map power."""

import json

import numpy as np

import run_p7s_earned_routed_repair as study


def counts(item, law, intervention):
    bundle = study.FILES.read_file(item['archive'])
    base, cut = ('MAP', 'FORCED_CUT') if intervention == 'Forced' else ('LEARNED', 'CUT')

    def field(arm, name):
        return bundle[f'{law}_{arm}_{name}']

    bought = field(base, 'map_work')[:, -1]
    if not np.array_equal(field(base, 'outgoing')[:, 0].astype(bool), field(base, 'charge')[:, 1]):
        raise ValueError('At least one relevant charge did not arrive from its own world response')
    changed = field(base, 'address')[:, -1] != field(cut, 'address')[:, -1]
    own = field(base, 'address')[:, -1]
    interrupted = field(cut, 'address')[:, -1]
    initial = field(base, 'pre_voltage')[:, 0] > 0.

    def difference(name):
        return (field(base, name)[:, 1] != field(cut, name)[:, 1]).any(1)

    repair = (np.abs(field(base, 'renewed')[:, 1] - field(cut, 'renewed')[:, 1]) > 1e-7).any(1)
    decision = difference('checked') | difference('protected')
    final = difference('actions')
    if np.any(changed & ~bought) or np.any((repair | decision | final) & ~changed):
        raise ValueError('A recorded effect bypassed the paid physical address')
    return {'Charged lives that powered the map': int(bought.sum()), 'Address changed': int(changed.sum()),
            'Earlier sign preserved by support': int((changed & (own == initial)).sum()),
            'Earlier sign recovered by interruption': int((changed & (interrupted == initial)).sum()),
            'Continued data changed': int(repair.sum()), 'Error class changed': int(difference('error').sum()),
            'Final acquisition or protection changed': int(decision.sum()), 'Final answer changed': int(final.sum())}


def main():
    records = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    print('# P7s within-life paths from power to a changed repair\n')
    print('Each comparison keeps the actual earlier response and earned charge fixed.\n')
    print('| Event | Forced matched | Forced shifted | Learned matched | Learned shifted |')
    print('| --- | ---: | ---: | ---: | ---: |')
    reports = [[counts(row, law, intervention) for row in records] for intervention in ('Forced', 'Learned')
               for law, _ in study.relay.LAWS]
    for key in reports[0][0]:
        totals = [str(sum(item[key] for item in rows)) for rows in reports]
        print(f'| {key} | ' + ' | '.join(totals) + ' |')


if __name__ == '__main__':
    main()
