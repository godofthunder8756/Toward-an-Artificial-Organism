"""Carry a physical calibration and compete for the earned unit that can refresh it."""

from unittest.mock import patch

import numpy as np

import run_p7ah_disentangled_readout_reliability as predecessor


parent, base, timing, world = predecessor.parent, predecessor.base, predecessor.timing, predecessor.world
bookings = parent.booking
motor_model = parent.parent
PAID_ROUNDS = (5, 6)
SAVE, PROTECT, REFRESH = range(3)
PRIMARY, WEIGHTED = range(2)
DECAY = .70
COMMANDS = np.array([-.18, -.09, 0., .09, .18])


def correction_options(needed, endpoints):
    center = endpoints.mean(2)
    gain = (endpoints[:, :, 1] - endpoints[:, :, 0]) / .36
    predicted = center[:, :, None] + gain[:, :, None] * COMMANDS
    return COMMANDS[np.square(needed[:, :, None] - predicted).argmin(2)]


class PersistentCalibration(predecessor.CalibratingLife):
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior):
        super().__init__(initial, axes, seed, offset, shifted, monitor, behavior)
        size = initial.size
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 86877]))
        self.calibration_failure = rng.random((2, size, 2)) < (.30 if shifted else .20)
        self.calibration_read = rng.normal(0., .025 if shifted else .015, (2, size, 2))
        self.pilot_noise = rng.normal(0., .035 if shifted else .020, (2, size, 4, 2))

    def launch(self, original, inherited, repair, ordinary, context):
        initial, ordinary_for_life = timing.first_states(self, original, repair, ordinary)
        start, plan = bookings.select(self, initial, ordinary_for_life, repair, inherited,
                                      'QUICK' if context == 'SCHEDULED' else 'CHECK')
        booked = plan == timing.QUICK
        calibrated, _ = self.record_condition(start, booked)
        evidence = self.condition_read(calibrated)
        diagnostic, paid_probe = self.diagnose(calibrated, booked, np.zeros_like(booked))
        first_action = np.where(booked, base.MAP, ordinary_for_life(start, 4))
        _, receipt = self.pending_read(diagnostic, 4)
        existing = self.quote(diagnostic, 4)[1]['history']
        requested = np.where(booked[:, None], receipt, existing)
        state, result = self.step(diagnostic | {'balance': diagnostic['balance'] - booked.astype(np.int8)},
                                  4, first_action, repair, restored_history=requested)
        if not np.array_equal(paid_probe['probe_pulse'], booked) or not np.array_equal(state['balance'][booked], result['earned_token'][booked]):
            raise ValueError('The early quick purchase failed to settle its two real earned units')
        stored = world.live.write(state['state'], self.pending, np.where(booked[:, None], evidence, 0.))
        if not np.allclose(world.live.projection(stored, self.initial.contacts).numpy(),
                           world.live.projection(state['state'], self.initial.contacts).numpy(), rtol=0., atol=1e-9):
            raise ValueError('Retaining the actual calibration affected the data')
        return state | {'state': stored}, booked, evidence

    def age(self, carrier, phase):
        index = phase - PAID_ROUNDS[0]
        old = world.live.projection(carrier['state'], self.pending).numpy()
        surviving = DECAY * old * ~self.calibration_failure[index]
        return carrier | {'state': world.live.write(carrier['state'], self.pending, surviving)}

    def observe(self, aged, phase, remembered=None):
        index = phase - PAID_ROUNDS[0]
        state, preview = self.quote(aged, phase)
        trial = world.base.cycle.Round(self.initial, aged | {'state': state}, self.schedules[phase])
        damaged, gap, _, _ = trial.monitor()
        current = world.live.projection(damaged, self.initial.contacts[:, :2]).numpy() / aged['scale'] + trial.current_noise
        retained = world.live.projection(state, self.pending).numpy() + self.calibration_read[index]
        if remembered is not None:
            retained = remembered
        offer = {'earlier': preview['content'], 'content': current, 'gap': gap, 'history': preview['history'],
                 'thresholds': trial.tape['thresholds'], 'priority': trial.tape['priority'], 'threat': trial.tape['threat'],
                 'ports': trial.port, 'fee': trial.fee, 'condition': retained, 'balance': aged['balance']}
        return offer

    def fund(self, aged, phase, decision, cut=None):
        index = phase - PAID_ROUNDS[0]
        spent = decision != SAVE
        if np.any(spent & (aged['balance'] < 1)) or not np.isin(decision, (SAVE, PROTECT, REFRESH)).all():
            raise ValueError('An attempted calibration operation lacked real earned power')
        bought = decision == REFRESH
        diverted = bought & cut if cut is not None else np.zeros_like(bought)
        state = aged['state']
        level = .25
        pilot = world.live.write(state, self.pilot, level * aged['scale'])
        measured = world.live.projection(pilot, self.pilot).numpy() / aged['scale']
        adc = measured[:, None, :] + self.pilot_noise[index] * (self.initial.scale / aged['scale'])[:, None, :]
        receipt = np.log1p(np.sqrt(np.square(adc - level).mean(1)))
        prior = world.live.projection(state, self.pending).numpy()
        written = np.where((bought & ~diverted)[:, None], receipt, prior)
        active = world.live.write(state, self.pending, written)
        routed = world.live.write(active, self.condition, np.where(diverted[:, None], receipt, 0.))
        if not (np.allclose(world.live.projection(routed, self.initial.contacts).numpy(),
                            world.live.projection(state, self.initial.contacts).numpy(), rtol=0., atol=1e-9)
                and np.allclose(world.live.projection(routed, self.pending).numpy(), written, rtol=0., atol=1e-9)
                and np.allclose(world.live.projection(routed, self.condition).numpy()[diverted], receipt[diverted], rtol=0., atol=1e-9)):
            raise ValueError('Refresh did not deliver the measured calibration at fixed primary data')
        prepared = aged | {'state': routed, 'balance': aged['balance'] - bought.astype(np.int8)}
        return prepared, {'purchase': decision, 'in_bank': aged['balance'], 'spent': spent, 'bought': bought,
                          'pilots': np.where(bought[:, None, None], adc, 0.), 'delivered': written}

    def act_prepared(self, funded, phase, purchase, offer, reliance, estimate, repair, motor):
        weight = np.where(reliance[:, None] == WEIGHTED, 1. - .90 * estimate, 1.)
        reading = weight * offer['content'] + (1. - weight) * offer['earlier']
        available = offer | {'content': reading}
        movement = motor_model.forecast(available, 'MOTOR', motor)
        commands = correction_options(available['earlier'] - reading, movement.reshape(-1, 2, 2))
        charges = np.where(purchase['purchase'] == PROTECT, base.DATA, base.SAVE)

        def physical_command(data, mode, fitted):
            route = data['routed']
            return commands[np.arange(len(route)), route]

        with patch.object(world.base.evidence.parent, 'commands', physical_command):
            successor, trace = self.step(funded, phase, charges, repair)
        expected = purchase['in_bank'] - purchase['spent'] + trace['earned_token']
        if not np.array_equal(expected, successor['balance'] + trace['spilled']):
            raise ValueError('Refreshing calibration altered the source or conservation of earned power')
        if not np.allclose(world.live.projection(successor['state'], self.pending).numpy(), purchase['delivered'], rtol=0., atol=1e-9):
            raise ValueError('Doing the repair overwrote the calibration needed for later decisions')
        measured = trace['recovered'] + self.verifier_adc[:, phase - 4]
        independent = self.verifier_reference[:, phase - 4]
        loss = np.square(measured - independent).clip(0., 4.).mean(1)
        return successor, trace | purchase | {'reliance': reliance, 'verification': loss, 'risk': estimate,
                                              'evidence': offer['condition']}
