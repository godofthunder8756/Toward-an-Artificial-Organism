"""Use a single earned protection purchase to guard the record serving the world reader."""

from unittest.mock import patch

import numpy as np

from live_dual_record_readers import AgedDualRecordWitness, DualRecordReaders, world_view
from live_dual_record_witness import HISTORY_GUARD
from live_shared_world_reliance import world_read


class SelectableRecordProtection(AgedDualRecordWitness):
    divert_displaced_guard = False

    def act_prepared(self, funded, phase, purchase, offer, reliance, estimate, repair, motor):
        state, trace = super().act_prepared(funded, phase, purchase, offer, reliance, estimate, repair, motor)
        routed = trace['displaced_protected']
        diverted = routed & self.divert_displaced_guard
        if diverted.any():
            state = state | {HISTORY_GUARD: state[HISTORY_GUARD] & ~diverted}
            trace = trace | {'displaced_protected': routed & ~diverted}
        return state, trace | {'displaced_diverted': diverted}


class RecordProtectionReaders(DualRecordReaders):
    def __init__(self, foundation, model, rule, *, guard_world_record):
        super().__init__(foundation, model, rule)
        self.guard_world_record = guard_world_record

    def step(self, life, state, offer, phase, booked, eligible, **intervention):
        _, older = world_view(offer, eligible, self.rule)
        with patch.object(life, 'protect_displaced', older & self.guard_world_record):
            return super().step(life, state, offer, phase, booked, eligible, **intervention)


def replay_protection(replay, life, controller, frame, state, eligible, *, divert=False):
    paid = frame.payment
    older = paid['displaced_protected'] | paid['displaced_diverted']
    with (patch.object(life, 'protect_displaced', older),
          patch.object(life, 'divert_displaced_guard', paid['displaced_diverted'] | (older & divert)),
          world_read(frame.offer['earlier'], paid['world_weight'], eligible)):
        return replay(life, controller, frame, state, eligible)


def unprotected_displaced(replay, life, controller, frame, previous_charge, eligible):
    held = life.write_displaced(frame.state, previous_charge)
    state, trace = replay_protection(replay, life, controller, frame, held, eligible, divert=True)
    keys = ('choice', 'spent', 'command', 'world_choice', 'earned_token', 'next_balance', 'witness_protected')
    for key in keys:
        np.testing.assert_array_equal(trace[key], frame.payment[key], err_msg=key)
    np.testing.assert_array_equal(trace['displaced_diverted'],
                                  frame.payment['displaced_protected'] | frame.payment['displaced_diverted'])
    return life.read_displaced(life.age(state, frame.phase + 1))
