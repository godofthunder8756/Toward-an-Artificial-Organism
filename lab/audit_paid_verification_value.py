"""Compare competing paid diagnostics when the primary reading actually disagrees."""

import json
from statistics import median

import numpy as np

import run_p7ag_paid_readout_verification as study
from run_p6w_contextual_witness_correction import predict


def compare(tape, law, context, severe):
    def data(arm, key):
        return tape[f'{law}_{context}_{arm}_{key}']

    selected = data('input', 'booked') & (data('input', 'severe') == severe)
    bought = data('LEARNED', 'verify')[selected]
    probe, verify = ('PROBE', 'VERIFY')
    gain = data(probe, 'verification')[selected].mean(1) - data(verify, 'verification')[selected].mean(1)
    final = data(probe, 'registered')[selected, -1].mean(1) - data(verify, 'registered')[selected, -1].mean(1)
    return len(bought), float(bought.mean()), float(gain.mean()), float(final.mean()), float((gain > 1e-10).mean())


def calibrate(tape):
    model = {key: tape[f'fit_RISK_{key}'] for key in ('center', 'scale', 'weights', 'mean')}
    dev = {key.removeprefix('dev_'): values for key, values in tape.items() if key.startswith('dev_')}
    use = dev['booked']
    predicted = predict(study.features(dev, True)[use], model).ravel().clip(0., 1.)
    candidates = np.linspace(0., 1., 21)
    outcomes = np.mean(dev['target'][use, None] * (predicted[:, None] >= candidates), axis=0)
    return candidates[outcomes.argmax()]


def replay(tape, law, mode, threshold):
    def data(arm, key):
        return tape[f'{law}_{mode}_{arm}_{key}']

    active = data('input', 'booked')
    risk = data('input', 'risk')[active]
    original = data('LEARNED', 'verify')[active]
    ranked = np.zeros_like(original)
    ranked[np.argsort(-risk, kind='stable')[:int(original.sum())]] = True
    chosen = (ranked, risk >= threshold)
    metrics = []
    for key, time in (('verification', slice(None)), ('registered', -1), ('earned_token', slice(None))):
        a, b, observed = (data(arm, key)[active, time] for arm in ('VERIFY', 'PROBE', 'LEARNED'))
        if not np.allclose(np.where(original[:, None], a, b), observed, rtol=0., atol=1e-8):
            raise ValueError('The original acquisition failed replay from the physically paired branches')
        metrics.append((a.mean(1), b.mean(1), observed.mean(1)))
    return [(float(take.mean()), *(float((sign * (observed - np.where(take, a, b))).mean())
                                   for sign, (a, b, observed) in zip((1, 1, -1), metrics, strict=True))) for take in chosen]


def main():
    rows = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    archives = [study.FILES.read_file(row['archive']) for row in rows]
    print('# P7ag value of an independent read by actual primary disagreement\n')
    print('Each booked pair buys either the actuator probe or an independent reading at the same price.')
    print('Group pairs by observed disagreement in the forced independent-read branch.')
    print('Disagreement is unavailable before purchase. The four rate and gain columns are substrate medians.')
    print('Positive differences favor purchasing the independent reading. This analysis is exploratory.\n')
    print('| Law | Booking | Disagreement at least .30 | Lives | Learned second-read buys | Verification loss gain | Terminal error gain | Lives with lower verification loss |')
    print('| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |')
    for law, _ in study.relay.LAWS:
        for mode in study.CONTEXTS:
            for severe in (False, True):
                rows = zip(*(compare(tape, law, mode, severe) for tape in archives), strict=True)
                count, purchased, gain, final, improved = rows
                flag = 'Yes' if severe else 'No'
                print(f'| {law} | {mode} | {flag} | {sum(count)} | {median(purchased):.2%} | '
                      f'{median(gain):+.6f} | {median(final):+.6f} | {median(improved):.2%} |')
    thresholds = [calibrate(tape) for tape in archives]
    print('\n## Replaying purchases using forecast risk alone\n')
    print('The ranking assigns the original number of reads to the highest held risks using all risks in that assay.')
    print('The threshold uses only matched development pairs to choose a cutoff for later individual decisions.')
    print('Both use already executed forced branches and recover the original policy exactly when given its choices.')
    print('Gains are relative to the original learned purchase and use paired substrate medians.\n')
    print('| Law | Booking | Replay rule | Second reads | Verification loss gain | Final error gain | Earned unit gain |')
    print('| --- | --- | --- | ---: | ---: | ---: | ---: |')
    for law, _ in study.relay.LAWS:
        for mode in study.CONTEXTS:
            rows = [replay(tape, law, mode, threshold) for tape, threshold in zip(archives, thresholds, strict=True)]
            for i, label in enumerate(('Equal-count ranking', 'Development threshold')):
                buys, verify, terminal, power = [median(col) for col in zip(*(r[i] for r in rows), strict=True)]
                print(f'| {law} | {mode} | {label} | {buys:.2%} | {verify:+.6f} | {terminal:+.6f} | {power:+.6f} |')


if __name__ == '__main__':
    main()
