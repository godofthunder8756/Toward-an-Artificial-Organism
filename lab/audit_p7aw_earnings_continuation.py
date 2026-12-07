"""Continue the P7av earned-balance rescues through P7aw's held evaluator and router."""

import json

import numpy as np

import run_p7aw_recursive_reliability_routing as study


def read_runs(path):
    return json.loads((path / 'raw.json').read_text(encoding='utf-8'))['runs']


def coefficients(memory, stage, arms):
    return {arm: {key: memory[f'{stage}_{arm}_{key}'] for key in ('center', 'scale', 'weights', 'mean')} for arm in arms}


def compare(life, parts, controller, monitor, fits, tape, prefix, start, target, context):
    original, booking, repair, ordinary, motor = parts
    state, booked, offer8, action8 = study.reliance.trials(life, *parts, controller.prior, controller.clock, context)
    row = slice(start, start + life.initial.size)
    blends = [tape[f'{prefix}_{key}'][row] for key in ('selected', 'swapped')]
    rounds = []
    for blend in blends:
        after8, trace8 = study.reliance.motor_step(life, state, action8, study.reliance.WEIGHTS[blend], repair, motor)
        age = np.where(trace8['bought'], 1, offer8['elapsed'] + 1)
        before9 = life.age(after8, 9)
        offer9 = study.inspect(life, before9, 9, age)
        action9 = controller.inherited(offer9, booked, 9)
        after9, trace9 = controller.step(life, before9, 9, action9)
        next_age = np.where(trace9['bought'], 1, age + 1)
        rounds.append((trace8, before9, trace9, life.age(after9, study.DECIDE), next_age))

    actual, exchanged = rounds
    np.testing.assert_array_equal(actual[2]['registered'][target], tape[f'{prefix}_error_ASSESS'][row][target])
    if np.any((actual[2]['bought'] == exchanged[2]['bought'])[target]):
        raise ValueError('The longer carrier did not reproduce a P7av renewal difference')
    if np.any((actual[0]['earned_token'] == exchanged[0]['earned_token'])[target]):
        raise ValueError('The longer carrier did not reproduce the difference in earnings')
    edited_bank = np.where(target, actual[1]['balance'], exchanged[1]['balance'])
    offer9, _ = study.acquired.observations(life, exchanged[1] | {'balance': edited_bank}, 9)
    np.testing.assert_array_equal(controller.inherited(offer9, booked, 9)[target], actual[2]['choice'][target])

    reports = []
    for bought, older in (rounds, rounds[::-1]):
        use = target & bought[2]['bought']
        if not use.any():
            continue
        state10, age = bought[3:]
        donor = np.where(use, life.read_witness(older[3]), life.read_witness(state10))
        alternate = life.write_witness(state10, donor)
        offer = study.inspect(life, state10, study.DECIDE, age)
        cut = study.inspect(life, alternate, study.DECIDE, age)
        study.signed.check_same(offer, cut, tuple(k for k in offer if k != 'witness'), 'The paired witness changed the primary offer')
        factual, other = (study.compare_risks(x, monitor) for x in (offer, cut))
        intact_choice = study.select(offer, booked, 'ASSESS', fits, factual)
        alternate_choice = study.select(offer, booked, 'ASSESS', fits, other)
        a, _, _, later_a = controller.follow(life, state10, booked, intact_choice)
        b, _, _, later_b = controller.follow(life, state10, booked, alternate_choice)
        switch = (intact_choice >= study.shared.LEFT) != (alternate_choice >= study.shared.LEFT)
        redirect, returns = study.pair_later_probe(life, controller, a, b, use & switch, monitor)
        enacted = later_a['bought'] & later_b['bought'] & (later_a['address'] != later_b['address'])
        for i in np.flatnonzero(use):
            reports.append({'offset': int(life.initial.tape['offset'][0]), 'row': start + int(i),
                            'fresh_witness': float(offer['witness'][i]), 'older_witness': float(cut['witness'][i]),
                            'risk_change': float(np.abs(factual[i] - other[i]).max()), 'offered_bank': int(offer['balance'][i]),
                            'route_choices': [int(intact_choice[i]), int(alternate_choice[i])],
                            'matched_paid_redirect': bool(redirect[i]), 'learned_paid_redirect': bool(enacted[i]),
                            'returns': bool(returns[i])})
    return reports


def audit(spec, old, continued):
    args, _, options, parts = study.signed.prepare(*spec[:-4])
    learned, timed, evaluation, _ = spec[-4:]
    tape = study.FILES.read_file(old['archive'])
    extended = study.FILES.read_file(continued['archive'])
    repair, motor = parts[-2:]
    old_fit = {key: tape[f'fit_ASSESS_{key}'] for key in ('center', 'scale', 'weights', 'mean')}
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(learned),
                                  study.reliance.inherited_heads(evaluation), old_fit, repair, motor)
    monitor = coefficients(extended, 'monitor', study.evaluator.HEADS)
    fits = coefficients(extended, 'value', study.MODELS)
    found = []
    for law, shifted in study.relay.LAWS:
        modes = study.signed.parent.MODES
        masks = {mode: tape[f'{law}_{mode}_bank_rescue'] for mode in modes}
        last = max((int(np.flatnonzero(mask)[-1]) for mask in masks.values() if mask.any()), default=-1)
        if last < 0:
            continue
        start = 0
        for life in study.samples(args, shifted, study.reliance.HELD, *options):
            end = start + life.initial.size
            for mode, mask in masks.items():
                use = mask[start:end]
                if use.any():
                    prefix = f'{law}_{mode}'
                    rows = compare(life, parts, controller, monitor, fits, tape, prefix, start, use, mode)
                    found.extend({'seed': args[0], 'law': law, 'booking': mode, **entry} for entry in rows)
            start = end
            if start > last:
                break
    expected = sum(m['bank_rescue'] for contexts in old['result'].values() for m in contexts.values())
    if len(found) != expected:
        raise ValueError(f'Expected {expected} continued paths on seed {old["seed"]}, found {len(found)}')
    return found


def main():
    results = []
    for spec, a, b in zip(study.inputs(), read_runs(study.reliance.OUT), read_runs(study.OUT), strict=True):
        if any(cell['bank_rescue'] for law in a['result'].values() for cell in law.values()):
            results.extend(audit(spec, a, b))
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
