import unittest
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients
from audit_p7bg_earned_trace import foundation_for, next_offer
from live_dual_record_protection import RecordProtectionReaders, SelectableRecordProtection, replay_protection, unprotected_displaced
from live_dual_record_readers import world_view
from live_dual_record_witness import DECAY
from live_record_port_maintenance import RecordPortMaintenance
from live_stationary_paid_assessment import StationaryAssessment
import run_p7bu_dual_record_readers as trial


class DualRecordProtectionTests(unittest.TestCase):
    def test_old_world_record_selects_existing_pulse_and_replays_with_guard_diverted(self):
        spec, world_fit, body_fit, outcome = trial.previous.trained.inputs()[6]
        args, options, parts, base = foundation_for(spec, world_fit)
        seed, offset = args[0], 7000
        initial = next(trial.study.chain.study.sample(args, False, [offset], *options[:3]))
        axes = trial.study.signed.parent.parent.parent.geometry(args)
        life = SelectableRecordProtection(initial, axes, seed, offset, False, *options[3:], 17)
        read = trial.study.FILES.read_file
        work = coefficients(read(body_fit['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
        reader = coefficients(read(world_fit['archive']), 'fit', ('LONG',))['LONG']
        fit = coefficients(read(outcome['archive']), 'fit', ('POOLED',))['POOLED']
        base = StationaryAssessment(base.controller, base.monitor, work, base.repair_model, 'DIRECT')
        body = RecordPortMaintenance(base, fit, outcome['scale'], 'HISTORY')
        loop = RecordProtectionReaders(body, reader, 'SPLIT', guard_world_record=True)
        ref = trial.reference
        state, quote, booked, eligible = ref.upkeep.intake(life, parts, loop.controller, 'SCHEDULED')
        life.eligible, life.protection = eligible, 'WITNESS'
        first = loop.step(life, state, quote, 10, booked, eligible)
        probe = ref.previous.work_branch(life, loop, first, trial.study.joint.RENEW, booked, eligible)
        np.testing.assert_array_equal(probe.payment['bought'][eligible], True)
        next_state, next_quote = next_offer(life, probe)
        _, ready = world_view(next_quote, eligible, 'SPLIT')
        enabled = ready & booked & (next_quote['balance'] > 0)
        self.assertTrue(enabled.any())
        paid = np.where(enabled, trial.study.joint.PROTECT, trial.study.joint.KEEP)
        with patch.object(body, 'choose', return_value=paid):
            frame = loop.step(life, next_state, next_quote, 11, booked, eligible)
        trace = frame.payment
        np.testing.assert_array_equal(trace['spent'][enabled], 1)
        np.testing.assert_array_equal(trace['displaced_protected'], enabled)
        self.assertFalse(trace['witness_protected'].any())
        replay = ref.upkeep.replay_work
        after, repeated = replay_protection(replay, life, loop.controller, frame, frame.state, eligible)
        np.testing.assert_array_equal(repeated['displaced_protected'], enabled)
        np.testing.assert_array_equal(life.read_displaced(after), life.read_displaced(frame.after))
        charge = life.read_displaced(frame.state)
        np.testing.assert_array_equal(life.read_displaced(life.age(frame.after, 12))[enabled], charge[enabled])
        diverted = unprotected_displaced(replay, life, loop.controller, frame, charge, eligible)
        expected = DECAY * charge * ~life.displaced_loss[12]
        np.testing.assert_array_equal(diverted[enabled], expected[enabled])
        self.assertTrue((np.abs(diverted[enabled]) < np.abs(charge[enabled])).all())


if __name__ == '__main__':
    unittest.main()
