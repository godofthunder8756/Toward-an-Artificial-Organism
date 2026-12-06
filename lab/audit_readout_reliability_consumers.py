"""Separate raw calibration and inferred-risk effects using already executed repair branches."""

import json

import numpy as np

import run_p7ah_disentangled_readout_reliability as study


def analyze(tape, law, mode):
    prefix = f'{law}_{mode}_input_'
    offer = {k.removeprefix(prefix): v for k, v in tape.items() if k.startswith(prefix)}
    active = offer['booked']
    fitted = {'PILOT': {key: tape[f'pay_PILOT_fit_{key}'] for key in ('center', 'scale', 'weights', 'mean')}}

    def recorded(arm, key):
        return tape[f'{law}_{mode}_{arm}_{key}'][active]

    def selected(pilot, estimate):
        return study.priced(offer, offer[pilot], offer[estimate], fitted)[active]

    original = selected('condition', 'risk')
    exchanged = selected('exchanged', 'cut_risk')
    risk = selected('condition', 'cut_risk')
    raw = selected('exchanged', 'risk')
    if not (np.array_equal(original, recorded('LIVE', 'bought'))
            and np.array_equal(exchanged, recorded('BUDGET_CUT', 'bought'))):
        raise ValueError('The selective input replay did not reproduce the physically observed decisions')

    def branch(action, key):
        yes, no = recorded('VERIFY', key), recorded('PROBE', key)
        control = action.reshape((-1,) + (1,) * (yes.ndim - 1))
        return np.where(control, yes, no)

    for output in ('command', 'routed', 'registered', 'actions', 'earned_token'):
        for action, arm in ((original, 'LIVE'), (exchanged, 'BUDGET_CUT')):
            if not np.allclose(branch(action, output), recorded(arm, output), rtol=0., atol=1e-8):
                raise ValueError(f'Forced branch replay failed for {arm} {output}')
    reliance = (recorded('LIVE', 'command')[:, 0] != recorded('TRUST_CUT', 'command')[:, 0])
    reliance |= recorded('LIVE', 'routed')[:, 0] != recorded('TRUST_CUT', 'routed')[:, 0]
    terminal = recorded('LIVE', 'registered')[:, -1]
    final_risk = (branch(risk, 'registered')[:, -1] != terminal).any(1)
    both_full = (original != exchanged) & reliance
    both_risk = (original != risk) & reliance
    return (len(original), int((original != exchanged).sum()), int((original != raw).sum()), int((original != risk).sum()),
            int(final_risk.sum()), int(both_full.sum()), int(both_risk.sum()))


def main():
    archive = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))
    rows = [study.FILES.read_file(row['archive']) for row in archive['runs']]
    print('# P7ah separate effects of raw calibration and learned disagreement risk\n')
    print('The purchase head has direct calibration inputs and learned fault probabilities.')
    print('Replay their separate exchanges using the physically executed forced alternatives with motor reliance held fixed.')
    print('The full exchange and original choices must reproduce the actual physical branches before reporting either new contrast.')
    print('The final two columns count the same booked lives where the independent motor-only intervention also changes a repair.')
    print('These selective replays are exploratory.\n')
    print('| Law | Booking | Lives | Full exchange changes purchase | Raw exchange changes purchase | Risk exchange changes purchase | Risk exchange changes final error | Full exchange and motor effect | Risk exchange and motor effect |')
    print('| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
    for law, _ in study.relay.LAWS:
        for mode in study.parent.CONTEXTS:
            values = zip(*(analyze(tape, law, mode) for tape in rows), strict=True)
            cells = [str(sum(column)) for column in values]
            print(f'| {law} | {mode} | ' + ' | '.join(cells) + ' |')


if __name__ == '__main__':
    main()
