"""Test the physical effect of restoring the earned bank in the four P7av rescues."""

import json

import numpy as np

import run_p7av_learned_read_reliance as study


def reuse_bank(life, state, booked, prior, clock, repair, motor, *, offered=None):
    active = state if offered is None else state | {'balance': offered}
    phase = study.PHASE + 1
    offer, _ = study.previous.acquired.observations(life, active, phase)
    work = study.joint.choose(offer, phase, booked, 'SIGNED', prior, clock)
    successor, output = study.shared.step(life, active, phase, work, repair, motor)
    return output | {'witness': life.read_witness(successor)}


def compare(life, parts, prior, clock, context, tape, prefix, start, use):
    original, booking, repair, ordinary, motor = parts
    state, booked, _, job = study.trials(life, original, booking, repair, ordinary, motor, prior, clock, context)
    extent = slice(start, start + life.initial.size)
    factual_mix = tape[f'{prefix}_selected'][extent]
    changed_mix = tape[f'{prefix}_swapped'][extent]
    intact, result = study.motor_step(life, state, job, study.WEIGHTS[factual_mix], repair, motor)
    altered, changed = study.motor_step(life, state, job, study.WEIGHTS[changed_mix], repair, motor)
    keys = ('purchase', 'choice', 'in_bank', 'raw', 'full_write', 'reference')
    study.signed.check_same(changed, result, keys, 'Reliance intervention changed the paid operation')
    a = life.age(intact, study.PHASE + 1)
    b = life.age(altered, study.PHASE + 1)
    factual = reuse_bank(life, a, booked, prior, clock, repair, motor)
    alternative = reuse_bank(life, b, booked, prior, clock, repair, motor)
    restored = reuse_bank(life, b, booked, prior, clock, repair, motor,
                          offered=np.where(use, a['balance'], b['balance']))
    forward = reuse_bank(life, a, booked, prior, clock, repair, motor,
                         offered=np.where(use, b['balance'], a['balance']))
    np.testing.assert_array_equal(factual['registered'][use], tape[f'{prefix}_error_ASSESS'][extent][use])
    np.testing.assert_array_equal(restored['choice'][use], factual['choice'][use])
    if np.any(alternative['bought'][use] == factual['bought'][use]):
        raise ValueError('A reported earned-power rescue had no reproduced purchase difference')

    offset = int(life.initial.tape['offset'][0])
    rows = []
    for row in np.flatnonzero(use):
        rows.append({'offset': offset, 'row': start + int(row),
                     'blend': [int(factual_mix[row]), int(changed_mix[row])],
                     'motor_command': [int(result['command'][row]), int(changed['command'][row])],
                     'world_policy': [int(result['world_choice'][row]), int(changed['world_choice'][row])],
                     'earned': [int(result['earned_token'][row]), int(changed['earned_token'][row])],
                     'bank': [int(a['balance'][row]), int(b['balance'][row])],
                     'later_choice': [int(t['choice'][row]) for t in (factual, alternative, restored, forward)],
                     'changed_signed_write': bool(np.linalg.norm(alternative['full_write'][row] - restored['full_write'][row]) > .001),
                     'changed_witness_write': bool(abs(alternative['witness'][row] - restored['witness'][row]) > .001),
                     'terminal_error': [t['registered'][row].astype(int).tolist() for t in (factual, alternative, restored, forward)]})
    return rows


def audit(spec, record):
    args, _, options, parts = study.signed.prepare(*spec[:-3])
    learned, timed, _ = spec[-3:]
    prior, clock = study.previous.prior_heads(timed), study.previous.recurring.fitted(learned)
    tape = study.FILES.read_file(record['archive'])
    cases = []
    for law, shifted in study.relay.LAWS:
        masks = {mode: tape[f'{law}_{mode}_bank_rescue'] for mode in study.signed.parent.MODES}
        last = max((int(np.flatnonzero(mask)[-1]) for mask in masks.values() if mask.any()), default=-1)
        if last < 0:
            continue
        start = 0
        for life in study.evaluator.samples(args, shifted, study.HELD, *options):
            end = start + life.initial.size
            for mode, mask in masks.items():
                selected = mask[start:end]
                if selected.any():
                    found = compare(life, parts, prior, clock, mode, tape, f'{law}_{mode}', start, selected)
                    cases.extend({'seed': args[0], 'law': law, 'booking': mode, **item} for item in found)
            start = end
            if start > last:
                break
    expected = sum(m['bank_rescue'] for contexts in record['result'].values() for m in contexts.values())
    if len(cases) != expected:
        raise ValueError(f'Expected {expected} rescued offers and found {len(cases)} for {record["seed"]}')
    return cases


def main():
    records = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    found = []
    for spec, record in zip(study.inputs(), records, strict=True):
        if any(cell['bank_rescue'] for family in record['result'].values() for cell in family.values()):
            found.extend(audit(spec, record))
    print(json.dumps(found, indent=2))


if __name__ == '__main__':
    main()
