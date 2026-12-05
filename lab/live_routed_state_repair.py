"""Use the stored address to bind a continuity sensor to a real repair contact."""

import numpy as np

import live_maintenance_map as mapping
from run_p6w_contextual_witness_correction import predict


live, cycle, study = mapping.live, mapping.cycle, mapping.study
RULES = ('LEARNED', 'CONTENT', 'ANALYTIC')
ARMS = ('BODY', 'WORLD', *RULES, 'FRESH_ROUTE', 'CLAMP', 'RESCUE', 'DUMMY')


def features(data, key):
    signed, slope, value, gap = (data[k] for k in ('signed', 'slope', 'observed', 'gap'))
    base = np.column_stack((value.clip(-1.5, 1.5), data['routed']))
    if key == 'CONTENT':
        return base
    return np.column_stack((base, signed, gap, slope, signed * slope, np.abs(signed) * signed * slope))


def commands(data, mode, fit):
    if mode == 'ANALYTIC':
        planned = data['signed'] * data['slope'] / (np.square(data['slope']) + 8.)
    else:
        planned = predict(features(data, mode), fit).ravel()
    return planned.clip(-.32, .32)


class RepairLife(mapping.Life):
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior):
        super().__init__(initial, axes, seed, offset, shifted, monitor, behavior)
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 86387]))
        self.actuation = rng.normal(0., .030 if shifted else .018, (3, initial.size))
        self.post_adc = rng.normal(0., .035 if shifted else .020, (3, initial.size, 2))

    def expose(self, carry, phase, fresh_address=None, override=None):
        probes = self.preflight(carry, phase)
        state = carry['state']
        if fresh_address is None:
            code = live.projection(state, self.contacts).numpy()[:, 0] * .8
            state = mapping.pulse(state, self.contacts, 2, np.zeros(self.initial.size))
        else:
            proposed = fresh_address(probes)
            code = .8 * (2 * proposed.astype(float) - 1.)
        state = mapping.pulse(state, self.contacts, 0, code)
        held = live.projection(state, self.contacts).numpy()[:, 0]
        actual = (held + self.map_noise[phase] > 0.).astype(np.int8)
        route = actual if override is None else override
        rows = np.arange(len(route))
        contact = self.initial.contacts[rows, route][:, None]
        scale = carry['scale'][rows, route]
        before = live.projection(state, contact).numpy()[:, 0] / scale
        truth = mapping.auxiliary(before + self.write_noise[phase])
        stored = mapping.pulse(state, self.contacts, 1, truth)
        schedule = self.schedules[phase]
        trial = cycle.Round(self.initial, carry | {'state': stored, 'paid': self.departure['paid']}, schedule)
        first, unsigned, _, _ = trial.monitor()
        listened = live.projection(first, self.contacts).numpy()[:, 1]
        if not np.allclose(truth, listened, rtol=0., atol=1e-9):
            raise ValueError('The routed auxiliary signal missed the assigned physical contact')
        damaged = live.projection(first, contact).numpy()[:, 0] / scale
        observed = damaged + trial.current_noise[rows, route]
        signed = listened + self.aux_noise[phase] - mapping.auxiliary(observed)
        slope = 2. * np.pi / .67 * np.cos(2. * np.pi * observed / .67 + .35)
        data = {'routed': route, 'physical': actual, 'prior': before, 'damaged_local': damaged, 'observed': observed,
                'signed': signed, 'slope': slope, 'gap': unsigned[rows, route], 'correction': before - damaged}
        return trial, first, contact, scale, data

    def repair(self, carry, phase, key, fitted, diverted=False, reactive=None, override=None):
        trial, intact, contact, scale, data = self.expose(carry, phase, reactive, override)
        command = np.zeros(trial.size) if key == 'NOOP' else commands(data, key, fitted)
        impulse = (command + self.actuation[phase]) * scale
        receiver = self.contacts[:, 2:3] if diverted else contact
        voltage = live.projection(intact, receiver).numpy()[:, 0] + impulse
        state = live.write(intact, receiver, voltage[:, None])
        measurement = live.projection(state, contact).numpy()[:, 0] / scale
        expected = data['damaged_local'] if diverted else data['damaged_local'] + impulse / scale
        if not np.allclose(expected, measurement, rtol=0., atol=1e-9):
            raise ValueError('The paid corrective pulse failed to reach its actual destination')

        trial.damaged = state
        trial.current_noise = self.post_adc[phase] * (self.initial.scale / trial.scale)
        held, gap, _, _ = trial.monitor()
        risk = study.reliability(gap, self.monitor)
        offer = mapping.offer(trial, held, gap, risk)
        result = mapping.execute(trial, held, offer, risk, self.behavior)
        next_state = cycle.renew(trial, result, 'LOOP', self.schedules[phase].receipt, self.initial.scale)
        repaired = live.projection(state, self.initial.contacts[:, :2]).numpy() / trial.scale
        renewed = next_state['renewed_projection'][:, :2] / next_state['scale']
        target = trial.tape['targets']
        return next_state, data | result | {'command': command, 'after_local': measurement, 'repaired': repaired,
                                             'postwrite_adc': offer['content'], 'renewed': renewed, 'targets': target,
                                             'terminal_error': np.abs(renewed - target) > .18, 'paid': trial.tape['charge'],
                                             'checksum': gap, 'pulse': np.ones(trial.size, dtype=np.int8)}

    def traverse(self, selected, key, fit, mode, reactive=None):
        route = 1 - selected if mode in ('CLAMP', 'RESCUE') else selected
        carry = self.install(route)
        rows = []
        for phase in (1, 2):
            override = selected if mode == 'RESCUE' else None
            carry, evidence = self.repair(carry, phase, key, fit, mode == 'DUMMY', reactive, override)
            if mode != 'FRESH_ROUTE' and not np.array_equal(evidence['physical'], route):
                raise ValueError('The acquired configuration was lost outside a routing decision')
            rows.append(evidence)
        return {k: np.stack([item[k] for item in rows], axis=1) for k in rows[0]}
