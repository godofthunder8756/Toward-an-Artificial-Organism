"""Replay P7at's rescued cases with each input path restored separately."""

from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np

import run_p7at_reliability_guided_upkeep as study


RESTORES = ('posterior', 'direct', 'both')


def saved_fit(tape):
    names = ('center', 'scale', 'weights', 'mean')
    return {phase: {arm: {name: tape[f'fit_{phase}_{arm}_{name}'] for name in names} for arm in study.MODELS}
            for phase in study.PHASES}


def isolate(life, parts, context, controller, fits, forecast, tape, prefix, start, cases):
    original, booking, repair, ordinary, motor = parts
    initial, booked, elapsed = study.evaluator.start_life(life, original, booking, repair, ordinary, motor, context)
    factual, _ = study.rollout(life, initial, study.PHASES, booked, elapsed, controller, repair, motor)
    chosen, expected = factual[1]['choice'], factual[-1]['registered']
    archives = start + np.flatnonzero(cases)
    np.testing.assert_array_equal(chosen[cases], tape[f'{prefix}_ASSESS_choice'][archives, 1])
    np.testing.assert_array_equal(expected[cases], tape[f'{prefix}_ASSESS_registered'][archives, -1])

    paid, first, age = study.advance(life, initial, 6, elapsed, factual[0]['choice'], repair, motor)
    if np.any(cases & ~(booked & first['bought'])):
        raise ValueError('A selected recurrence did not buy the altered witness')
    witness = life.read_witness(paid)
    interrupted = life.write_witness(paid, np.where(cases, life.read_witness(initial), witness))
    intact, cut = life.age(paid, 7), life.age(interrupted, 7)
    actual = study.offer_state(life, intact, 7, age)
    missing = study.offer_state(life, cut, 7, age)
    paired = tuple(key for key in actual if key != 'witness')
    study.signed.check_same(actual, missing, paired, 'Witness write changed first-order evidence')
    actual_risk = study.evaluator.risk(actual, 'WITNESS', forecast)
    cut_risk = study.evaluator.risk(missing, 'WITNESS', forecast)
    altered = controller(missing, 7, booked)
    np.testing.assert_array_equal(altered[cases], tape[f'{prefix}_feedback_renewal_alt'][archives])

    restored_direct = missing | {'witness': actual['witness']}
    counterfactuals = ((missing, actual_risk), (restored_direct, cut_risk), (restored_direct, actual_risk))
    scores = [study.predict(study.features(offer, 'ASSESS', forecast, exchanged=risk), fits[7]['ASSESS'])
              for offer, risk in counterfactuals]
    results = {}
    for name, values in zip(RESTORES, scores, strict=True):
        action = study.joint.best(values, missing, booked)
        later, _, next_age = study.advance(life, cut, 7, age, action, repair, motor)
        tail, _ = study.rollout(life, life.age(later, 8), (8, 9), booked, next_age, controller, repair, motor)
        restored_error = ~study.shared.differs(tail[-1], factual[-1], 'registered')
        successful = (action == chosen) & restored_error
        if name == 'both' and not successful[cases].all():
            raise ValueError('Restoring both inputs failed to recover a registered rescue')
        results[name] = successful[cases]
    offset = int(life.initial.tape['offset'][0])
    return [{'offset': offset, 'row': int(row), 'posterior': bool(p), 'direct': bool(d)}
            for row, p, d in zip(archives, results['posterior'], results['direct'], strict=True)]


def job(spec, row):
    tape = study.FILES.read_file(row['archive'])
    fits = saved_fit(tape)
    args, _, options, parts = study.signed.prepare(*spec[:-3])
    learned, timed, evaluation = spec[-3:]
    prior = study.evaluator.prior_heads(timed)
    clock = study.recurring.fitted(learned)
    forecast = study.forecast_heads(evaluation)

    def controller(offer, phase, booked):
        return study.choose(offer, phase, booked, 'ASSESS', fits, prior, clock, forecast)

    results = []
    for law, shifted in study.relay.LAWS:
        groups = {context: tape[f'{law}_{context}_feedback_allocation_rescue'] for context in study.signed.parent.MODES}
        last = max((int(np.flatnonzero(group)[-1]) for group in groups.values() if group.any()), default=-1)
        if last < 0:
            continue
        start = 0
        for life in study.evaluator.samples(args, shifted, study.HELD, *options):
            end = start + life.initial.size
            for context, group in groups.items():
                cases = group[start:end]
                if cases.any():
                    prefix = f'{law}_{context}'
                    for result in isolate(life, parts, context, controller, fits, forecast, tape, prefix, start, cases):
                        results.append({'seed': row['seed'], 'law': law, 'booking': context, **result})
            start = end
            if start > last:
                break
    expected = sum(m['allocation_rescue'] for law in row['result'].values() for m in law.values())
    if len(results) != expected:
        raise ValueError(f'Expected {expected} archive rescues for {row["seed"]}, found {len(results)}')
    return results


def main():
    raw = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    specs = study.inputs()
    with ProcessPoolExecutor(max_workers=4) as pool:
        checks = [pool.submit(job, spec, row) for spec, row in zip(specs, raw, strict=True)
                  if any(m['allocation_rescue'] for law in row['result'].values() for m in law.values())]
        results = [case for check in checks for case in check.result()]
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
