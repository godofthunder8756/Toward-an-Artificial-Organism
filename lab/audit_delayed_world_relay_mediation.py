"""Locate where the shared forecast's effect thins before the new world action."""

import json
from statistics import median

import numpy as np

import run_p7h_live_delayed_world_relay as assay


def summarize(record, law):
    arms = {}
    load = assay.ledger.online.scheduled.live.live.continued.read_file
    arrays = load(record['archive'])
    for name in ('RETAINED', 'CUT'):
        fields = (*assay.RELAY, 'after_body', 'after_shock', 'repaired_body')
        rows = []
        for cause in range(2):
            prefix = f'{law}_{name}_{cause}_'
            use = arrays[prefix + 'relay_reads'] == 1
            rows.append({k: arrays[prefix + k][use] for k in fields})
        arms[name] = assay.live.early.concatenate(rows)
    own, cut = (arms[k] for k in ('RETAINED', 'CUT'))
    threshold = own['relay_level']
    noise = own['relay_adc'] - own['relay_held']
    if (not np.array_equal(threshold, cut['relay_level']) or not np.array_equal(own['relay_target'], cut['relay_target'])
            or not np.allclose(noise, cut['relay_adc'] - cut['relay_held'], rtol=0., atol=1e-6)):
        raise ValueError('The contact intervention changed the later observation opportunities')

    def values(tape):
        body = tape['repaired_body']
        delta = np.where(body, tape['after_body'] - tape['after_shock'], tape['relay_after'] - tape['relay_before'])
        return tape['relay_before'], ~body, delta

    def action(coordinate, world, amount):
        return (coordinate + world * amount + noise > threshold).astype(np.int8)

    a, b = values(own), values(cut)
    initial, intervened = own['relay_action'], cut['relay_action']
    if not np.array_equal(initial, action(*a)) or not np.array_equal(intervened, action(*b)):
        raise ValueError('The archived route and signed physical write cannot recover endpoints')
    changed = intervened != initial
    changed_target = a[1] != b[1]
    near = np.abs(own['relay_adc'] - threshold) < .10
    return {'target_choices_changed': float(changed_target.mean()), 'dispatch_flip': float(changed.mean()),
            'flip_on_target_switch': float(changed[changed_target].mean()),
            'changed_dispatch_with_target_switch': int(np.sum(changed & changed_target)),
            'changed_dispatches': int(changed.sum()), 'near_fraction': float(near.mean()),
            'flip_near': float(changed[near].mean()), 'flip_far': float(changed[~near].mean()),
            'prewrite_only': float((action(b[0], a[1], a[2]) != initial).mean()),
            'target_only': float((action(a[0], b[1], a[2]) != initial).mean()),
            'amplitude_only': float((action(a[0], a[1], b[2]) != initial).mean())}


def main():
    saved = json.loads((assay.OUT / 'raw.json').read_text(encoding='utf-8'))
    print('# P7h exploratory mediation of delayed dispatch\n')
    print('The rows use paired live outcomes. Factor replacements are calculations on the ', end='')
    print('archived trajectories and did not execute in the simulator.\n')
    for law, _ in assay.LAWS:
        rows = [summarize(row, law) for row in saved['runs']]
        print(f'## {law}\n')
        for k in ('target_choices_changed', 'dispatch_flip', 'flip_on_target_switch', 'near_fraction', 'flip_near',
                  'flip_far', 'prewrite_only', 'target_only', 'amplitude_only'):
            print(f'- {k.replace("_", " ").capitalize()} {100. * median(row[k] for row in rows):.2f}%.')
        with_change = sum(row['changed_dispatch_with_target_switch'] for row in rows)
        total = sum(row['changed_dispatches'] for row in rows)
        print(f'- {with_change} of {total} changed dispatches followed a changed corrective target.')
        if law != assay.LAWS[-1][0]:
            print()


if __name__ == '__main__':
    main()
