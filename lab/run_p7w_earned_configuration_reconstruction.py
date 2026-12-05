"""Spend actual output income on an active reconstruction of the maintenance map."""

from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

import live_earned_configuration as machinery
import run_p7q_earned_map_support as funding
import run_p7u_repair_history_regeneration as precedent
from tools.engineering_run import run


relay, chain, FILES = precedent.relay, precedent.chain, precedent.FILES
OUT = Path('p7w_earned_configuration_reconstruction/discovery')
SOURCES = ('../docs/P7W_EARNED_CONFIGURATION_RECONSTRUCTION_PROTOCOL.md', 'run_p7w_earned_configuration_reconstruction.py',
           'live_earned_configuration.py', str(precedent.OUT / 'raw.json'), *precedent.SOURCES, *funding.SOURCES)
ARMS = funding.ARMS


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior, repair):
    axes = machinery.evidence.geometry(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        yield machinery.EarnedRebuild(trial, axes, args[0], int(trial.tape['offset'][0]), shifted, monitor, behavior, repair)


def assessment_inputs(info):
    return np.column_stack((precedent.inputs_for(info, True), info['strength'], info['last'], info['strength'] * info['last']))


def learn(episodes, repair, original):
    with patch.object(funding, 'design', assessment_inputs):
        return funding.fit(episodes, repair, original)


def execute(episode, repair, original, allocation):
    with patch.object(funding, 'design', assessment_inputs):
        return funding.execute(episode, repair, original, allocation)


def contrast(lanes, intact, cut):
    own, other = lanes[intact], lanes[cut]
    paid = own['map_work'][:, 1]
    address = own['address'][:, 1] != other['address'][:, 1]
    error = (own['error'][:, 1] != other['error'][:, 1]).any(1)
    actions = (own['actions'][:, 1] != other['actions'][:, 1]).any(1)
    if not np.array_equal(own['charge'][:, 1], own['outgoing'][:, 0].astype(bool)):
        raise ValueError('The renewal token arrived from outside the earlier actual world response')
    if np.any(address & ~paid) or np.any((error | actions) & ~address):
        raise ValueError('A change attributed to a purchased rebuild bypassed its actual address')
    use = int(paid.sum())
    return {'paid': use, 'moved': int(address.sum()), 'errors': int(error.sum()), 'answers': int(actions.sum()),
            'address': float(address[paid].mean()) if use else 0., 'terminal': float(error[paid].mean()) if use else 0.,
            'final_answer': float(actions[paid].mean()) if use else 0.}


def assess(lanes, high, failure):
    summary = funding.assess(lanes)
    for k, v in lanes.items():
        matched = summary['arms'][k]
        matched['body_correct'] = float(v['earned'][:, :, 0].mean())
        matched['world_correct'] = float(v['earned'][:, :, 1].mean())
        matched['stronger'] = float((v['address'][:, 1] == high).mean())
        matched['recovery_if_erased'] = float(v['map_work'][failure, 1].mean())
    forced = contrast(lanes, 'MAP', 'FORCED_CUT')
    learned = contrast(lanes, 'LEARNED', 'CUT')
    summary.update({'forced_rebuild': forced, 'learned_rebuild': learned,
                    'support_gate': forced['address'] >= .10 and forced['terminal'] >= .02,
                    'learned_gate': summary['arms']['LEARNED']['map_use'] >= .10 and learned['address'] >= .10 and learned['terminal'] >= .02})
    return summary


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(item['seed'] != seed or item['lineage'] != lineage for item in (witness, behavior_spec, repair_spec)):
        raise ValueError('The inherited response predictor belonged to another carrier')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, start = precedent.parent.models(repair_spec)
    original = start['LEARNED']
    parameters = (variance, threshold, prior, monitor, behavior, repair)
    allocation, development = learn(samples(args, False, range(5430, 5436), *parameters), repair, original)
    arrays = {f'dev_{k}': value for k, value in development.items()} | {f'fit_{k}': v for k, v in allocation.items()}
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        traces, authority, failures = [], [], []
        for episode in samples(args, shifted, range(5440, 5446), *parameters):
            traces.append(execute(episode, repair, original, allocation))
            authority.append(episode.life.fast)
            failures.append(episode.final_failure)
        lanes = {k: relay.live.early.concatenate([trial[k] for trial in traces]) for k in ARMS}
        high = np.concatenate(authority)
        fault = np.concatenate(failures)
        row['result'][law] = assess(lanes, high, fault)
        arrays.update({f'{law}_stronger': high, f'{law}_erasure': fault})
        arrays.update({f'{law}_{arm}_{f}': v for arm, trace in lanes.items() for f, v in trace.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'construction', arrays)
        print(f'{seed}: earned reconstruction, matched physical transfer and rescue complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7w earned configuration reconstruction', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        values = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(v[k] for v in values)}/{len(rows)}.' for k in
                                     ('support_gate', 'learned_gate', 'value_gate')), '',
                  '| Arm | Net tokens | Funded, map use | Erased, map use | Stronger route | Final integrity error | Body correct | World correct |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k in ARMS:
            fields = ('utility', 'map_use', 'recovery_if_erased', 'stronger', 'last_error', 'body_correct', 'world_correct')
            cells = [f'{median(v["arms"][k][f] for v in values):.6f}' for f in fields]
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', '| Transfer | Paid lives | Changed repair | Changed error | Changed answer |',
                  '| --- | ---: | ---: | ---: | ---: |']
        for k in ('forced_rebuild', 'learned_rebuild'):
            cells = [str(sum(v[k][f] for v in values)) for f in ('paid', 'moved', 'errors', 'answers')]
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', f'Comparative gain {median(v["comparative"] for v in values):+.6f}.', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7w_earned_configuration_reconstruction', OUT, SOURCES, precedent.parent.inputs, job, report, FILES.read_file, __doc__)
