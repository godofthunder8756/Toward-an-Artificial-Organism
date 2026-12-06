"""Prototype of a paid reconfiguration that changes the next physical probe target."""

import numpy as np

import run_p7am_signed_calibration as signed


REWIRE = 3
project, write = signed.world.live.projection, signed.world.live.write


class RoutedCalibration(signed.SignedCalibration):
    def reconfigure(self, aged, destination, enabled):
        if not np.isin(destination, (0, 1)).all():
            raise ValueError('The maintenance port has exactly two destinations')
        active = enabled & (aged['balance'] > 0)
        route_contact = self.pilot[:, :1]
        state = aged['state']
        previous = project(state, route_contact).numpy()
        choice = np.where(active[:, None], .8 * (2 * destination[:, None] - 1), previous)
        rewired = write(state, route_contact, choice)
        self.check_write(state, rewired, route_contact, choice)
        funded = aged | {'state': rewired, 'balance': aged['balance'] - active.astype(np.int8)}
        readback = self.read_store(funded)
        account = {'in_bank': aged['balance'], 'spent': active, 'bought': np.zeros_like(active),
                   'purchase': np.where(active, REWIRE, signed.cell.SAVE), 'delivered': readback[:, :2],
                   'full_write': readback, 'adc': np.zeros_like(self.pilot_noise[0])}
        return funded, account

    def probe_lane(self, aged, phase, enabled):
        active = enabled & (aged['balance'] > 0)
        state, scale = aged['state'], aged['scale']
        idle = project(state, self.pilot).numpy()
        address = (idle[:, 0] > 0.).astype(np.int8)
        path = active[:, None] & (address[:, None] == np.arange(2))
        index = phase - signed.PHASES[0]
        readings = []
        for j, level in enumerate(signed.LEVELS):
            voltage = np.where(path, level * scale, idle)
            sampled = write(state, self.pilot, voltage)
            self.check_write(state, sampled, self.pilot, voltage)
            actual = project(sampled, self.pilot).numpy() / scale
            output = self.transfer(actual, index) + self.pilot_noise[index, :, j]
            readings.append(np.where(path, output, 0.))
        adc = np.stack(readings, axis=1)
        held = np.where(np.tile(path, (1, 2)), signed.gain_and_offset(adc), self.read_store(aged))
        stored = write(state, self.storage, held)
        self.check_write(state, stored, self.storage, held)
        funded = aged | {'state': stored, 'balance': aged['balance'] - active.astype(np.int8)}
        account = {'in_bank': aged['balance'], 'spent': active, 'bought': active,
                   'purchase': np.where(active, signed.cell.REFRESH, signed.cell.SAVE), 'delivered': held[:, :2],
                   'full_write': held, 'adc': adc, 'address': address, 'path': path}
        return funded, account

    def check_write(self, old, new, contacts, assigned):
        fixed = {'data': project(old, self.initial.contacts).numpy(), 'write': assigned}
        actual = {'data': project(new, self.initial.contacts).numpy(), 'write': project(new, contacts).numpy()}
        signed.check_same(actual, fixed, tuple(fixed), 'Reconfiguring or reading the pilot altered the primary register')


def branch(life, start, booked, destination, repair, motor):
    aged = life.age(start, 5)
    configured, outgoing = life.reconfigure(aged, np.full(len(booked), destination, dtype=np.int8), booked)
    observed, reference = life.sense(configured, 5)
    next_state, first = signed.motor_step(life, configured, 5, outgoing, observed, observed['content'], reference, repair, motor)
    aged = life.age(next_state, 6)
    funded, pulse = life.probe_lane(aged, 6, outgoing['spent'])
    observed, reference = life.sense(funded, 6)
    corrected = signed.affine(observed['content'], observed['condition'])
    final, second = signed.motor_step(life, funded, 6, pulse, observed, corrected, reference, repair, motor)
    signed.continuation.balance_check(start, final, [first, second])
    use = second['bought']
    if not np.all(second['address'][use] == destination):
        raise ValueError('The paid reconfiguration missed the next reference work')
    inactive = ~np.tile(pulse['path'], (1, 2))
    np.testing.assert_allclose(second['full_write'][inactive], life.read_store(aged)[inactive], rtol=0., atol=1e-8)
    return first, second


def verify_example():
    specs = signed.continuation.counterfactual.inputs()
    for spec, shifted in ((specs[0], False), (specs[-1], True)):
        args, _, options, shared = signed.prepare(*spec)
        original, booking, repair, ordinary, motor = shared
        variance, threshold, prior, monitor, behavior = options
        axes = signed.parent.parent.parent.geometry(args)
        trial = next(signed.chain.study.sample(args, shifted, [4939], variance, threshold, prior))
        life = RoutedCalibration(trial, axes, args[0], 4939, shifted, monitor, behavior)
        start, booked = life.launch(original, booking, repair, ordinary, 'SCHEDULED')
        left, left_pulse = branch(life, start, booked, 0, repair, motor)
        right, right_pulse = branch(life, start, booked, 1, repair, motor)
        signed.check_same(left, right, ('command', 'registered', 'earned_token', 'next_balance'),
                          'A port reconfiguration leaked into the current repair')
        signed.check_same(left_pulse, right_pulse, ('bought', 'raw', 'routed', 'in_bank'),
                          'The later probe comparison differed in power or primary content')
        paid = left_pulse['bought']
        if not paid.any():
            raise ValueError('The preflight had no genuinely paid routed probes')
        change = paid & (left_pulse['command'] != right_pulse['command'])
        error = paid & (left_pulse['registered'] != right_pulse['registered']).any(1)
        print(f'{args[0]}, shifted={shifted}: {paid.sum()} paired paid probes, {change.sum()} changed commands, {error.sum()} changed errors')


if __name__ == '__main__':
    verify_example()
