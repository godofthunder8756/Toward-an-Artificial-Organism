"""Escrow two earned units for a measured probe and a live route write."""

import numpy as np
import torch

import live_shared_repair_budget as base


live, mapping = base.live, base.mapping
ORDINARY, QUICK, DELAY, PROTECT = range(4)
PLANS = ('ordinary', 'quick', 'delay', 'protect')
WINDOW = (4, 5)
AMPLITUDE = .24


def geometry(args):
    routes, history = base.evidence.geometry(args)
    seed, config, *_ = args
    hardware = live.relay.relay.power
    earlier = hardware.physical.parent.witness_axes(seed, config[1])
    world, check, dummy = live.geometry(args)
    used = torch.column_stack((earlier, *hardware.split_axes(earlier, seed), world, check, dummy, routes.T, history.T))
    basis, _ = torch.linalg.qr(used.double())
    generator = torch.Generator().manual_seed(seed + 86759)
    candidates = torch.randn((len(world), 2), generator=generator, dtype=torch.float64)
    reserve, _ = torch.linalg.qr(candidates - basis @ (basis.T @ candidates))
    return (routes, history), reserve.T


class TimedLife(base.BudgetLife):
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior):
        original, pending = axes
        super().__init__(initial, original, seed, offset, shifted, monitor, behavior)
        self.pending = pending.expand(initial.size, -1, -1)
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 86761]))
        self.lobe_noise = rng.normal(0., .030 if shifted else .018, (2, initial.size))
        self.probe_adc = rng.normal(0., .035 if shifted else .020, (3, initial.size))
        self.pending_adc = rng.normal(0., .040 if shifted else .025, (initial.size, 2))

    def diagnose(self, carrier, enabled, cut):
        phase = WINDOW[0]
        state, offer = self.quote(carrier, phase)
        code = live.projection(state, self.contacts).numpy()[:, 0]
        address = (code * .8 + self.map_noise[phase] > 0.).astype(np.int8)
        rows = np.arange(self.initial.size)
        receiver = self.initial.contacts[rows, address][:, None]
        scale = carrier['scale'][rows, address]
        swapped = self.reversed[phase - base.PHASES[0]]
        gains = np.where(swapped[:, None], self.actuator[:, ::-1], self.actuator)[rows, address]
        before = live.projection(state, receiver).numpy()[:, 0]
        up = np.where(enabled, (AMPLITUDE * gains + self.lobe_noise[0]) * scale, 0.)
        down = np.where(enabled, (-AMPLITUDE * gains + self.lobe_noise[1]) * scale, 0.)
        midpoint = live.write(state, receiver, (before + up)[:, None])
        end = live.write(midpoint, receiver, (before + up + down)[:, None])
        measured = np.column_stack((before, live.projection(midpoint, receiver).numpy()[:, 0],
                                    live.projection(end, receiver).numpy()[:, 0])) / scale[:, None]
        if not np.allclose(measured[:, 2], (before + up + down) / scale, rtol=0., atol=1e-9):
            raise ValueError('The same two physical diagnostic lobes did not reach the selected actuator')
        observed = measured + self.probe_adc.T
        response = ((observed[:, 1] - .5 * (observed[:, 0] + observed[:, 2])) / AMPLITUDE).clip(-.6, 1.6)
        expected = offer['history'].copy()
        updated = .20 * expected[rows, address] + .80 * response
        accepted = enabled & ~cut
        expected[rows, address] = np.where(accepted, updated, expected[rows, address])
        written = live.write(end, self.pending, np.where(enabled[:, None], expected, 0.))
        dummy = mapping.pulse(written, self.contacts, 2, np.where(enabled & cut, updated, 0.))
        same_data = np.allclose(live.projection(end, self.initial.contacts).numpy(),
                                live.projection(dummy, self.initial.contacts).numpy(), rtol=0., atol=1e-9)
        if not same_data or not np.allclose(live.projection(dummy, self.pending).numpy(),
                                          np.where(enabled[:, None], expected, 0.), rtol=0., atol=1e-9):
            raise ValueError('Recording the diagnostic altered the data or missed its intended contact')
        return carrier | {'state': dummy}, {'probe_address': address, 'probe_measured': measured,
                                            'probe_adc': observed, 'probe_pulse': enabled, 'probe_gain_read': response,
                                            'probe_fast': np.where(swapped, 1 - self.fast, self.fast)}

    def pending_read(self, carrier, phase):
        retained = live.projection(carrier['state'], self.pending).numpy()
        # Delayed users get the same route read electronics after a round of physical attenuation.
        if phase == WINDOW[1]:
            retained = .85 * retained
            aged = live.write(carrier['state'], self.pending, retained)
            carrier = carrier | {'state': aged}
        return carrier, retained + self.pending_adc

    def window(self, carrier, plan, repair, ordinary, *, cut=None, rescue=None):
        paid = plan != ORDINARY
        bank = carrier['balance']
        if np.any(paid & (bank != base.CAPACITY)) or not np.isin(plan, range(len(PLANS))).all():
            raise ValueError('The compound option requires two already earned units')
        quick, delay, protect = (plan == kind for kind in (QUICK, DELAY, PROTECT))
        probe = quick | delay
        cut = np.zeros_like(probe) if cut is None else cut
        start, trace = self.diagnose(carrier, probe, cut)
        start = start | {'balance': bank - 2 * paid.astype(np.int8)}
        incoming = start['balance']
        ticket = quick | protect
        first_action = np.select((quick, protect, delay), (base.MAP, base.DATA, base.SAVE), default=ordinary(carrier, WINDOW[0]))
        start, history = self.pending_read(start, WINDOW[0])
        read = history if rescue is None else np.where(cut[:, None], rescue, history)
        first_history = np.where(quick[:, None], read, self.quote(start, WINDOW[0])[1]['history'])
        early, first = self.step(start | {'balance': incoming + ticket}, WINDOW[0], first_action, repair,
                                 restored_history=first_history)

        ticket = delay | protect
        later_action = np.select((delay, protect, quick), (base.MAP, base.DATA, base.SAVE), default=ordinary(early, WINDOW[1]))
        aged, late_read = self.pending_read(early, WINDOW[1])
        # The late acquisition uses the same signal; a rescue only supplies an immediate writer.
        second_history = np.where(delay[:, None], late_read, self.quote(aged, WINDOW[1])[1]['history'])
        final, second = self.step(aged | {'balance': early['balance'] + ticket}, WINDOW[1], later_action, repair,
                                  restored_history=second_history)
        if (not np.array_equal(first['balance'][paid], (quick | protect)[paid])
                or not np.array_equal(second['balance'][paid], early['balance'][paid] + ticket[paid])):
            raise ValueError('Reserved work did not draw exactly its own ticket')
        work = probe.astype(np.int8) + (first_action != base.SAVE) + (later_action != base.SAVE)
        if not np.array_equal(work[paid], np.full(paid.sum(), 2)):
            raise ValueError('A compound option used a different count of physical work')
        reserved = int(base.CAPACITY) * paid.astype(np.int8)
        ordinary_work = np.where(paid, reserved, work)
        expected = bank + first['earned_token'] + second['earned_token'] - first['spilled'] - second['spilled'] - ordinary_work
        if not np.array_equal(expected, final['balance']):
            raise ValueError('The two-round escrow and actual world rewards did not balance')

        return final, (first, second), trace | {
            'bank_at_booking': bank, 'plan': plan, 'first_read': history, 'second_read': late_read,
            'first_delivered': read, 'units': work, 'bank_after_window': final['balance'],
        }
