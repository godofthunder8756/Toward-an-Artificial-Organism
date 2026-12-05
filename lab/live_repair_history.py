"""Record what a repair pulse did, then use the record after erasing its map."""

import numpy as np
import torch

import live_routed_state_repair as parent


mapping, live, cycle, study = parent.mapping, parent.live, parent.cycle, parent.study
BANK = live.BANK


def geometry(args):
    seed, cfg, *_ = args
    machine = live.relay.relay.power
    axes = machine.physical.parent.witness_axes(seed, cfg[1])
    world, check, dummy = live.geometry(args)
    routes = mapping.map_axes(args)
    occupied = torch.column_stack((axes, *machine.split_axes(axes, seed), world, check, dummy, routes.T)).double()
    basis, _ = torch.linalg.qr(occupied)
    rng = torch.Generator().manual_seed(seed + 86463)
    proposals = torch.randn((len(world), 2), generator=rng, dtype=torch.float64)
    receipts, _ = torch.linalg.qr(proposals - basis @ (basis.T @ proposals))
    return routes, receipts.T


class EvidenceLife(parent.RepairLife):
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior):
        routes, receipts = axes
        super().__init__(initial, routes, seed, offset, shifted, monitor, behavior)
        self.receipts = receipts.expand(initial.size, -1, -1)
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 86471]))
        size = initial.size
        self.diagnostic_order = rng.integers(0, 2, size, dtype=np.int8)
        self.fast = rng.integers(0, 2, size, dtype=np.int8)
        high, low = (.90, .40) if shifted else (1.10, .25)
        self.actuator = np.where(self.fast[:, None] == BANK, high, low)
        self.trace_adc = rng.normal(0., .09 if shifted else .06, (size, 2))
        self.diagnostic_sign = 2. * rng.integers(0, 2, (size, 2)) - 1.
        self.age_gain = np.where(self.diagnostic_order[:, None] == BANK, .8**2, .8)

        for phase in (3, 4):
            schedule = cycle.Schedule(initial, seed, offset, shifted, phase)
            high, low = (.70, .29) if shifted else (.78, .10)
            chance = np.where(self.prone[:, None] == BANK, high, low)
            extent = (.10, .53) if shifted else (.14, .38)
            impulse = rng.random((size, 2)) < chance
            sign = 2. * rng.integers(0, 2, (size, 2)) - 1.
            schedule.drift = impulse * sign * rng.uniform(*extent, (size, 2)) + rng.normal(0., .035 if shifted else .02, (size, 2))
            self.schedules.append(schedule)
        current = .035 if shifted else .02
        check_noise = .065 if shifted else .04
        read_noise = .030 if shifted else .018
        for name, sigma in (('pre_current', current), ('pre_check', check_noise), ('post_adc', current),
                            ('map_noise', .04), ('write_noise', read_noise), ('aux_noise', check_noise), ('actuation', read_noise)):
            original = getattr(self, name)
            setattr(self, name, np.concatenate((original, rng.normal(0., sigma, (2, *original.shape[1:])))))

    def act(self, carry, phase, fitted, diagnostic=None):
        trial, physical, contact, scale, incoming = self.expose(carry, phase, override=diagnostic)
        idx = np.arange(trial.size)
        route = incoming['routed']
        command = parent.commands(incoming, 'LEARNED', fitted)
        if diagnostic is not None:
            sign = np.where(command != 0., np.sign(command), self.diagnostic_sign[:, phase - 1])
            command = sign * np.maximum(np.abs(command), .14)
        sent = (command * self.actuator[idx, route] + self.actuation[phase]) * scale
        initial = live.projection(carry['state'], self.initial.contacts[:, :2]).numpy() / trial.scale
        levels = live.projection(physical, contact).numpy()[:, 0] + sent
        written = live.write(physical, contact, levels[:, None])
        reached = live.projection(written, contact).numpy()[:, 0]
        if not np.allclose(reached, levels, rtol=0., atol=1e-9):
            raise ValueError('The command and realized repair did not reach the same contact')

        trial.damaged = written
        trial.current_noise = self.post_adc[phase] * (self.initial.scale / trial.scale)
        held, discrepancy, _, _ = trial.monitor()
        visible = mapping.offer(trial, held, discrepancy, study.reliability(discrepancy, self.monitor))
        branch = mapping.execute(trial, held, visible, visible['risk'], self.behavior)
        revived = cycle.renew(trial, branch, 'LOOP', self.schedules[phase].receipt, self.initial.scale)
        actual = live.projection(written, self.initial.contacts[:, :2]).numpy() / trial.scale
        recovered = revived['renewed_projection'][:, :2] / revived['scale']
        response = visible['content'][idx, route] - incoming['observed']
        receipt = (response * command / (command**2 + .01)).clip(-.6, 1.6)
        return revived, {
            'routed': route, 'physical': incoming['physical'], 'actual': actual, 'recovered': recovered,
            'receipt': receipt, 'command': command, 'response': response, 'utility': branch['utility'],
            'loss': np.square(actual - initial).mean(1), 'registered': np.abs(recovered - trial.tape['targets']) > .18,
            'checked': branch['checked'], 'protected': branch['protected'], 'paid': trial.tape['charge'],
            'target': trial.tape['targets'], 'actions': branch['actions'], 'writes': np.ones(trial.size, dtype=np.int8),
        }

    def departure_records(self, start_map, fitted):
        carry = self.install(start_map)
        idx = np.arange(self.initial.size)
        init = live.write(carry['state'], self.receipts, np.zeros((self.initial.size, 2)))
        carry = carry | {'state': init}
        traces = np.zeros((self.initial.size, 2))
        for phase, route in ((1, self.diagnostic_order), (2, 1 - self.diagnostic_order)):
            carry, pulse = self.act(carry, phase, fitted, diagnostic=route)
            traces[idx, route] = pulse['receipt']
            before = live.projection(carry['state'], self.receipts).numpy()
            before[idx, route] = pulse['receipt']
            carry = carry | {'state': live.write(carry['state'], self.receipts, before * .8)}
        recorded = live.projection(carry['state'], self.receipts).numpy()
        sealed = live.write(carry['state'], self.contacts, np.zeros((self.initial.size, 3)))
        self.audit_erasure(carry['state'], sealed, self.contacts)
        if not np.allclose(recorded, traces * self.age_gain, rtol=0., atol=1e-9):
            raise ValueError('The retained response was not generated by the actual diagnostic movement')
        rebuilt = carry | {'state': sealed}
        return rebuilt, self.preview(rebuilt), traces

    def audit_erasure(self, prior, posterior, axis):
        residual = live.projection(posterior, axis).numpy()
        old = live.projection(prior, self.initial.contacts).numpy()
        new = live.projection(posterior, self.initial.contacts).numpy()
        if not np.allclose(residual, 0., rtol=0., atol=1e-9) or not np.allclose(old, new, rtol=0., atol=1e-9):
            raise ValueError('Erasure touched first-order or checksum evidence')

    def preview(self, carry):
        state = carry['state']
        held_receipts = live.projection(state, self.receipts).numpy()
        observed = (held_receipts + self.trace_adc) / self.age_gain
        return self.preflight(carry, 3) | {'history': observed}

    def erase_receipts(self, initial):
        cleared = live.write(initial['state'], self.receipts, np.zeros((self.initial.size, 2)))
        self.audit_erasure(initial['state'], cleared, self.receipts)
        if not np.allclose(live.projection(initial['state'], self.contacts), live.projection(cleared, self.contacts), rtol=0., atol=1e-9):
            raise ValueError('Receipt erasure changed the prior address')
        return initial | {'state': cleared}

    def traverse(self, carry, address, repair, blank=False):
        code = .8 * (2. * address - 1.)
        written = mapping.pulse(carry['state'], self.contacts, 2 if blank else 0, code)
        actual = live.projection(written, self.contacts).numpy()
        expected = 0. if blank else code
        if not np.allclose(actual[:, 0], expected, rtol=0., atol=1e-9):
            raise ValueError('The rebuild pulse went to the wrong physical direction')
        carry = carry | {'state': written}
        reports = []
        for phase in (3, 4):
            carry, trace = self.act(carry, phase, repair)
            if not blank and not np.array_equal(trace['physical'], address):
                raise ValueError('The rebuilt switch failed to route its actual later repairs')
            reports.append(trace)
        return {k: np.stack([period[k] for period in reports], axis=1) for k in reports[0]}
