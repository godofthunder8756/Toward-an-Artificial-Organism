"""Learn the next paid probe and account for that learned continuation when buying a route."""

from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
import run_p7ax_acquired_reliability_replication as sampling
import run_p7ay_addressed_reliability as addressed
from tools.engineering_run import run


study, joint, shared = addressed.study, addressed.study.joint, addressed.study.shared
OUT = Path('p7az_coordinated_probe_learning/discovery')
SOURCES = ('../docs/P7AZ_COORDINATED_PROBE_LEARNING_PROTOCOL.md', 'run_p7az_coordinated_probe_learning.py',
           'test_p7az_coordinated_probe_learning.py', str(addressed.OUT / 'raw.json'),
           'run_p7ax_acquired_reliability_replication.py', *addressed.SOURCES)
LATE_DEV, EARLY_DEV = range(6080, 6086), range(6090, 6096)
SCHEDULED, ACQUIRED = range(6100, 6108), range(6110, 6150)
TARGET = 36
OPERATIONS = (joint.KEEP, joint.PROTECT, joint.RENEW, joint.SWITCH)
ARMS = ('COUPLED', 'LATE_ONLY', 'SPLIT', 'UNTAGGED', 'INHERITED')
MODELS = {'COUPLED': ('COUPLED', 'TAGGED', 'TAGGED'), 'LATE_ONLY': ('SPLIT', 'TAGGED', 'TAGGED'),
          'SPLIT': ('SPLIT', 'TAGGED', None), 'UNTAGGED': ('UNTAGGED', 'SHARED', 'SHARED')}


def inputs():
    records = {r['seed']: r for r in read_runs(addressed.OUT)}
    return [(*spec, records[spec[1]['seed']]) for spec in study.inputs()]


def later_features(offer, risk):
    return np.column_stack((study.features(offer, 'ASSESS', risk), offer['last_switch'], offer['last_probe']))


def score_costs(values):
    return values[:, :1] - values[:, 1:]


def first_step(life, controller, state, offer, action):
    after, trace = controller.step(life, state, study.DECIDE, action)
    prepared = life.age(after, study.MEASURE)
    elapsed = np.where(trace['bought'], 1, offer['elapsed'] + 1)
    quote = study.inspect(life, prepared, study.MEASURE, elapsed)
    quote.update(last_switch=trace['spent'] & (trace['choice'] >= shared.LEFT), last_probe=trace['bought'])
    return after, prepared, quote, trace


def last_steps(life, controller, prepared, booked, action):
    after, trace = controller.step(life, prepared, study.MEASURE, action)
    final = life.age(after, study.REEVALUATE)
    visible, _ = study.acquired.observations(life, final, study.REEVALUATE)
    inherited = controller.inherited(visible, booked, study.REEVALUATE)
    _, last = controller.step(life, final, study.REEVALUATE, inherited)
    return trace, last


def late_action(controller, quote, booked, eligible, monitor, late, arm):
    inherited = controller.inherited(quote, booked, study.MEASURE)
    if arm is None:
        return inherited
    risk = addressed.estimate(quote, monitor, arm)
    scores = study.predict(later_features(quote, risk), late[arm])
    return np.where(eligible, joint.best(scores, quote, booked), inherited)


def run_plan(life, controller, state, offer, booked, eligible, monitor, late, action, arm):
    after, upcoming, quote, trace = first_step(life, controller, state, offer, action)
    selected = late_action(controller, quote, booked, eligible, monitor, late, arm)
    probe, last = last_steps(life, controller, upcoming, booked, selected)
    return after, trace, probe, last


def restricted(quote, use, **extra):
    return {key: value[use] for key, value in (quote | extra).items()}


def train_late(lives, original, booking, ordinary, controller, monitor):
    batches = []
    for life in lives:
        state, offer, booked, eligible = addressed.intake(life, original, booking, ordinary, controller, 'SCHEDULED')
        for relative in OPERATIONS:
            action = joint.absolute(relative, offer, booked)
            _, prepared, quote, _ = first_step(life, controller, state, offer, action)
            use = eligible & (quote['balance'] > 0)
            if not use.any():
                continue
            loss = np.column_stack([study.acquired.value(last_steps(life, controller, prepared, booked,
                                       joint.absolute(option, quote, booked))) for option in OPERATIONS])
            batches.append(restricted(quote, use, loss=loss))
    data = study.relay.live.early.concatenate(batches)
    gains = score_costs(data['loss'])
    models = {arm: study.chain.study.ridge(later_features(data, addressed.estimate(data, monitor, arm)), gains)
              for arm in ('TAGGED', 'SHARED')}
    return models, {f'late_dev_{key}': value for key, value in data.items()}


def train_early(lives, original, booking, ordinary, controller, monitor, late):
    batches = []
    policies = {'COUPLED': 'TAGGED', 'SPLIT': None, 'UNTAGGED': 'SHARED'}
    for life in lives:
        state, offer, booked, eligible = addressed.intake(life, original, booking, ordinary, controller, 'SCHEDULED')
        if not eligible.any():
            continue
        scenarios = [first_step(life, controller, state, offer, joint.absolute(relative, offer, booked))
                     for relative in OPERATIONS]
        loss = {}
        for arm, later in policies.items():
            results = []
            for _, prepared, quote, trace in scenarios:
                decision = late_action(controller, quote, booked, eligible, monitor, late, later)
                results.append(study.acquired.value((trace, *last_steps(life, controller, prepared, booked, decision))))
            loss[f'loss_{arm}'] = np.column_stack(results)
        batches.append(restricted(offer, eligible, **loss))
    data = study.relay.live.early.concatenate(batches)
    models = {}
    for arm in policies:
        evidence = 'SHARED' if arm == 'UNTAGGED' else 'TAGGED'
        features = study.features(data, 'ASSESS', addressed.estimate(data, monitor, evidence))
        models[arm] = study.chain.study.ridge(features, score_costs(data[f'loss_{arm}']))
    return models, {f'early_dev_{key}': value for key, value in data.items()}


def source_exchange(life, state, offer, eligible, monitor):
    record = life.read_witness(state)
    other = life.write_witness(state, np.where(eligible, -record, record))
    restored = life.write_witness(other, record)
    paired = sampling.paired_gap_read()
    paired(life, state, study.DECIDE, offer['elapsed'])
    alternate, recovered = [paired(life, s, study.DECIDE, offer['elapsed']) for s in (other, restored)]
    fixed = tuple(k for k in offer if k != 'witness')
    for candidate in (alternate, recovered):
        study.signed.check_same(offer, candidate, fixed, 'The source intervention changed the current primary offer')
        np.testing.assert_allclose(np.abs(offer['witness']), np.abs(candidate['witness']), rtol=0., atol=4e-6)
    a, b = [addressed.estimate(q, monitor, 'TAGGED') for q in (alternate, recovered)]
    return a, b


def independent_motor(life, controller, state, offer, eligible, work, first, second):
    acts = [study.predict(study.reliance.features(addressed.magnitude(offer), 'ASSESS', risk), controller.earlier_motor)
            for risk in (first, second)]
    selected = [study.reliance.choose(score, eligible) for score in acts]
    with patch.object(study.reliance, 'PHASE', study.DECIDE):
        outcome = [study.reliance.motor_step(life, state, work, study.reliance.WEIGHTS[blend],
                                            controller.repair, controller.motor)[1] for blend in selected]
    fixed = ('purchase', 'choice', 'routed', 'in_bank', 'raw', 'full_write', 'reference')
    study.signed.check_same(*outcome, fixed, 'Changing only motor reliance altered the paid operation')
    return study.shared.differs(*outcome, 'command')


def execute(life, original, booking, ordinary, controller, monitor, early, late, context):
    state, offer, booked, eligible = addressed.intake(life, original, booking, ordinary, controller, context)
    inherited = controller.inherited(offer, booked, study.DECIDE)
    assessed = {name: addressed.estimate(offer, monitor, name) for name in ('TAGGED', 'SHARED')}
    choices = {'INHERITED': inherited} | {arm: addressed.select(offer, eligible, inherited, early[fitted], assessed[evidence])
                                         for arm, (fitted, evidence, _) in MODELS.items()}
    outcomes = {}
    for arm, action in choices.items():
        later_evidence = None if arm == 'INHERITED' else MODELS[arm][2]
        outcomes[arm] = run_plan(life, controller, state, offer, booked, eligible, monitor, late, action, later_evidence)
    factual_11, _, factual_probe, factual_end = outcomes['COUPLED']
    altered, restored = source_exchange(life, state, offer, eligible, monitor)
    np.testing.assert_allclose(restored, assessed['TAGGED'], rtol=0., atol=4e-6)
    np.testing.assert_array_equal(addressed.select(offer, eligible, inherited, early['COUPLED'], restored), choices['COUPLED'])
    other = addressed.select(offer, eligible, inherited, early['COUPLED'], altered)
    alternate_11, _, probe, terminal = run_plan(life, controller, state, offer, booked, eligible, monitor, late, other, 'TAGGED')
    moved = eligible & study.changed_risk(assessed['TAGGED'], altered)
    switch = (choices['COUPLED'] >= shared.LEFT) != (other >= shared.LEFT)
    actual = moved & switch & factual_probe['bought'] & probe['bought'] & (factual_probe['address'] != probe['address'])
    with (patch.object(study, 'compare_risks', lambda q, head: addressed.estimate(q, head, 'TAGGED')),
          patch.object(study, 'inspect', sampling.paired_gap_read())):
        possible, returned = study.pair_later_probe(life, controller, factual_11, alternate_11, moved & switch, monitor)
    motor = independent_motor(life, controller, state, offer, eligible, choices['COUPLED'], assessed['TAGGED'], altered) & moved
    return {'eligible': eligible, 'booked': booked, 'risk': moved, 'switch': switch, 'probe': possible, 'actual_probe': actual,
            'return': returned, 'endogenous': returned & actual, 'motor': motor, 'joint': motor & switch,
            'changed_end': study.shared.differs(factual_end, terminal, 'registered'),
            'early': choices['COUPLED'], 'alternative_early': other,
            'late': factual_probe['choice'], 'alternative_late': probe['choice'],
            'lane': factual_probe['address'], 'alternate_lane': probe['address'],
            **{f'loss_{arm}': study.acquired.value(t[1:]) for arm, t in outcomes.items()},
            **{f'error_{arm}': t[-1]['registered'] for arm, t in outcomes.items()},
            **{f'follow_{arm}': (t[1]['choice'] >= shared.LEFT) & t[2]['bought'] for arm, t in outcomes.items()}}


def assess(data):
    use = data['eligible']
    n = int(use.sum())
    keys = ('risk', 'switch', 'probe', 'actual_probe', 'return', 'endogenous', 'motor', 'joint', 'changed_end')
    counts = {key: int((data[key] & use).sum()) for key in keys}
    loss = {arm: float(data[f'loss_{arm}'][use].mean()) if n else 0. for arm in ARMS}
    error = {arm: float(data[f'error_{arm}'][use].mean()) if n else 0. for arm in ARMS}
    follows = {arm: int((data[f'follow_{arm}'] & use).sum()) for arm in ARMS}
    gain = min(loss[arm] for arm in ARMS if arm != 'COUPLED') - loss['COUPLED']
    added = follows['COUPLED'] - max(follows['SPLIT'], follows['LATE_ONLY'])
    return {'booked': int(data['booked'].sum()), 'eligible': n, **counts, 'loss': loss, 'final': error, 'follows': follows, 'gain': gain,
            'coordination': n >= 25 and added >= max(2, .05 * n),
            'routing': n >= 25 and counts['switch'] >= .05 * n and counts['probe'] >= 2,
            'closes': n >= 25 and counts['return'] >= 2 and counts['endogenous'] >= 1,
            'specialists': n >= 25 and counts['joint'] >= 2,
            'useful': n >= 35 and gain >= .001 and error['COUPLED'] <= min(error.values())}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, prior_study,
        calibration_spec, policy, aged, learned, timed, evaluation, reliance_record, measured, directory=None):
    args, lineage, options, parts = study.signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec,
                                                         earlier, booking_spec, prior_study, calibration_spec, policy, aged)
    seed = args[0]
    if any(record['seed'] != seed or record['lineage'] != lineage for record in (learned, timed, evaluation, reliance_record, measured)):
        raise ValueError('The earlier decisions use a different physical carrier')
    original, booking, repair, ordinary, motor = parts
    old = study.FILES.read_file(reliance_record['archive'])
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(learned),
                                  study.reliance.inherited_heads(evaluation), coefficients(old, 'fit', ('ASSESS',))['ASSESS'], repair, motor)
    memory = study.FILES.read_file(measured['archive'])
    monitor = (coefficients(memory, 'risk', study.evaluator.HEADS), coefficients(memory, 'risk', ('TAGGED',))['TAGGED'])
    late, archive = train_late(addressed.samples(args, False, LATE_DEV, *options), original, booking, ordinary, controller, monitor)
    early, prior = train_early(addressed.samples(args, False, EARLY_DEV, *options), original, booking, ordinary, controller, monitor, late)
    archive.update(prior)
    for phase, models in (('early', early), ('late', late)):
        archive.update({f'{phase}_{arm}_{key}': arr for arm, fit in models.items() for key, arr in fit.items()})
    out = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in study.relay.LAWS:
        out['result'][law] = {}
        for context in study.signed.parent.MODES:
            natural = context == 'ACQUIRED'
            cohort = addressed.samples(args, shifted, ACQUIRED if natural else SCHEDULED, *options)

            def stage(life):
                trace = execute(life, original, booking, ordinary, controller, monitor, early, late, context)
                return trace, trace['eligible']

            tape = study.relay.live.early.concatenate(list(sampling.sample_until(cohort, stage, TARGET if natural else np.inf)))
            out['result'][law][context] = assess(tape) | {'offsets': len(np.unique(tape['offset']))}
            archive.update({f'{law}_{context}_{key}': values for key, values in tape.items()})
            print(f'{seed} {law} {context}: {out["result"][law][context]["eligible"]} eligible coordinated decisions', flush=True)
    if directory is not None:
        out['archive'] = study.FILES.save_file(directory, seed, 'coordinated_probe_learning', archive)
    return out, archive


def report(rows):
    lines = ['# P7az coordinated learning of routing and later sensing', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in study.relay.LAWS:
        for mode in study.signed.parent.MODES:
            cells = [row['result'][law][mode] for row in rows]
            lines += [f'## {law} {mode}', '', *(f'{key} {sum(c[key] for c in cells)}/{len(cells)}.'
                       for key in ('coordination', 'routing', 'closes', 'specialists', 'useful')), '']
            counts = ('offsets', 'booked', 'eligible', 'risk', 'switch', 'probe', 'actual_probe', 'return', 'endogenous', 'motor', 'joint', 'changed_end')
            lines += [*(f'{key} {sum(c[key] for c in cells)}.' for key in counts), '',
                      f'Median verification gain {median(c["gain"] for c in cells):+.6f}.', '']
            for metric in ('loss', 'final'):
                lines += [*(f'{metric} {arm} {median(c[metric][arm] for c in cells):.6f}.' for arm in ARMS), '']
            lines += [*(f'Follows {arm} {sum(c["follows"][arm] for c in cells)}.' for arm in ARMS), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7az_coordinated_probe_learning', OUT, SOURCES, inputs, job, report, study.FILES.read_file, __doc__)
