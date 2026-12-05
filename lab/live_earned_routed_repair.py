"""Fund the physical selector that routes the shared repair process."""

from copy import copy

import numpy as np
import torch

import live_routed_state_repair as repair


mapping, live = repair.mapping, repair.live


def geometry(args):
    seed, cfg, *_ = args
    hardware = live.relay.relay.power
    axes = hardware.physical.parent.witness_axes(seed, cfg[1])
    world, witness, dummy = live.geometry(args)
    maps = mapping.map_axes(args)
    occupied = torch.column_stack((axes, *hardware.split_axes(axes, seed), world, witness, dummy, maps.T)).double()
    basis, _ = torch.linalg.qr(occupied)
    rng = torch.Generator().manual_seed(seed + 86417)
    raw = torch.randn(len(world), dtype=torch.float64, generator=rng)
    sink = torch.nn.functional.normalize(raw - basis @ (basis.T @ raw), dim=0)
    return maps, sink


class ResourceRepair(repair.RepairLife):
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior):
        maps, alternate = axes
        super().__init__(initial, maps, seed, offset, shifted, monitor, behavior)
        self.sink = alternate.expand(initial.size, 1, -1)
        simulation = np.random.default_rng(np.random.SeedSequence([seed, offset, 86431]))
        shape = (3, initial.size)
        self.supply_noise = simulation.normal(0., .035 if shifted else .020, shape)
        self.map_noise = simulation.normal(0., .100 if shifted else .075, shape)
        self.input_adc = simulation.normal(0., .100 if shifted else .075, shape)

    def quote(self, prior, phase):
        data = self.preflight(prior, phase)
        signal = live.projection(prior['state'], self.contacts).numpy()[:, 0]
        return data | {'strength': np.abs(signal + self.input_adc[phase]), 'paid': prior['paid'],
                       'last': np.full(len(signal), phase == 2)}

    def expose(self, *args, **kwargs):
        instance, first, contact, scale, observed = super().expose(*args, **kwargs)
        actual = live.projection(first, self.initial.contacts[:, :2]).numpy() / instance.scale
        self.before_write = actual + instance.current_noise
        return instance, first, contact, scale, observed

    def step(self, prior, phase, choose_map, fitted, diverted=False, rescue=None):
        charge = prior['paid'] > 0
        map_work = charge & choose_map
        data_work = charge & ~choose_map
        dummy = map_work if diverted else np.zeros_like(map_work)
        active = map_work & ~dummy
        old = live.projection(prior['state'], self.contacts).numpy()[:, 0]
        voltage = old * np.where(active, .8, live.STEP) + self.supply_noise[phase]
        # The configured reader applies its ordinary .8 hold after this pre-exposure.
        hung = mapping.pulse(prior['state'], self.contacts, 0, voltage / .8)
        alternate = live.projection(hung, self.sink).numpy()
        hung = live.write(hung, self.sink, alternate * np.where(dummy[:, None], .8, live.STEP))

        local = copy(self)
        local.departure = self.departure | {'paid': data_work.astype(np.int8)}
        readback = voltage + self.map_noise[phase]
        switch = None if rescue is None else (np.where(dummy, rescue, readback) > 0.).astype(np.int8)
        successor, result = local.repair(prior | {'state': hung}, phase, 'LEARNED', fitted, override=switch)
        retained = live.projection(successor['state'], self.contacts).numpy()[:, 0]
        if (not np.allclose(retained, voltage, rtol=0., atol=1e-9)
                or not np.array_equal(active.astype(int) + dummy.astype(int) + result['protected'].sum(1), charge)):
            raise ValueError('The map retention or actual single-unit budget failed')
        return successor, result | {'charge': charge, 'map_work': map_work, 'dummy': dummy, 'active': active,
                                     'data_work': data_work, 'address': result['routed'], 'voltage': voltage,
                                     'readback': readback,
                                     'used_address_adc': readback if rescue is None else np.where(dummy, rescue, readback),
                                     'pre_voltage': old, 'outgoing': successor['paid'], 'first_adc': local.before_write,
                                     'initial_register': live.projection(prior['state'], self.initial.contacts).numpy(),
                                     'error': result['terminal_error']}
