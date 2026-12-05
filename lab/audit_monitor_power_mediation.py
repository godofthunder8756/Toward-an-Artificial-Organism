"""Count complete within-life paths through the rerouted earned charge."""

import json

import numpy as np

import run_p7o_monitor_to_earned_power as study


def collect(record, law):
    load = study.relay.ledger.online.scheduled.live.live.continued.read_file
    raw = load(record['archive'])

    def read(arm, field, round_index):
        return raw[f'{law}_{arm}_{field}'][:, round_index]

    world = read('INTACT', 'actions', 1)[:, 1] != read('CUT', 'actions', 1)[:, 1]
    charge = read('CUT', 'arrived_power', 2) != read('CHARGE_RESCUE', 'arrived_power', 2)
    protection = read('CUT', 'protected', 2) != read('CHARGE_RESCUE', 'protected', 2)
    last = read('CUT', 'actions', 2) != read('CHARGE_RESCUE', 'actions', 2)
    fresh = (read('CUT', 'checked', 2) != read('CHARGE_RESCUE', 'checked', 2)).any(1)
    first_protection = (read('INTACT', 'protected', 1) != read('CUT', 'protected', 1)).any(1)
    first_fresh = (read('INTACT', 'checked', 1) != read('CUT', 'checked', 1)).any(1)
    if not np.array_equal(world, charge) or not np.array_equal(charge, protection.any(1)) or np.any(last[~charge]):
        raise ValueError('A later action path bypassed its earned power')
    if not np.array_equal(read('CUT', 'input_state', 2), read('CHARGE_RESCUE', 'input_state', 2)):
        raise ValueError('The charge-only contrast changed the incoming state')

    affected = last.any(1)
    gained = read('CHARGE_RESCUE', 'arrived_power', 2) > read('CUT', 'arrived_power', 2)
    score = read('CHARGE_RESCUE', 'utility', 2) - read('CUT', 'utility', 2)
    return {'lives': len(world), 'world to charge to protection': int(charge.sum()),
            'then a later answer changes': int(affected.sum()), 'then body changes': int(last[:, 0].sum()),
            'then world changes': int(last[:, 1].sum()), 'then later answer changes without switching fresh source': int((affected & ~fresh).sum()),
            'both middle choices and the later answer change': int((first_protection & first_fresh & affected).sum()),
            'paired charge increases payoff': int((score[charge] > 0.).sum()),
            'paired charge reduces payoff': int((score[charge] < 0.).sum()),
            'paired reroute adds one charge': int(gained.sum()),
            'paired reroute removes one charge': int((charge & ~gained).sum())}


def main():
    records = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    print('# P7o within-life causal paths\n')
    print('Counts follow the actual charge-only intervention in the last round. All earlier actions and the incoming tensor are paired.\n')
    assessments = [[collect(row, law) for row in records] for law, _ in study.relay.LAWS]
    print('| Event | Matched lives | Shifted lives |')
    print('| --- | ---: | ---: |')
    for name in assessments[0][0]:
        results = [str(sum(row[name] for row in law)) for law in assessments]
        print(f'| {name.capitalize()} | ' + ' | '.join(results) + ' |')


if __name__ == '__main__':
    main()
