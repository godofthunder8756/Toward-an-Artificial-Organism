from copy import copy
import unittest

import numpy as np

from audit_p7aw_earnings_continuation import coefficients
from audit_p7bg_earned_trace import foundation_for
from live_dual_record_witness import DECAY, DualRecordWitness
from live_paid_witness_protection import PaidWitnessProtection
from live_route_conditioned_probe import RouteConditionedProbe
from live_shared_world_reliance import SharedWorldReliance
from live_stationary_paid_assessment import StationaryAssessment
import run_p7bt_record_port_maintenance as study


trial = study.reference


class DualRecordWitnessTests(unittest.TestCase):
    def test_paid_switch_of_probe_source_retains_and_protects_the_displaced_record(self):
        spec, world_fit, body_fit, outcome = study.trained.inputs()[6]
        args, options, parts, base = foundation_for(spec, world_fit)
        seed, offset, phase = args[0], 7000, 10
        initial = next(trial.study.chain.study.sample(args, False, [offset], *options[:3]))
        axes = trial.study.signed.parent.parent.parent.geometry(args)
        life = DualRecordWitness(initial, axes, seed, offset, False, *options[3:], 17)
        read = trial.study.FILES.read_file
        work = coefficients(read(body_fit['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
        reader = coefficients(read(world_fit['archive']), 'fit', ('LONG',))['LONG']
        fit = coefficients(read(outcome['archive']), 'fit', ('POOLED',))['POOLED']
        base = StationaryAssessment(base.controller, base.monitor, work, base.repair_model, 'DIRECT')
        loop = SharedWorldReliance(RouteConditionedProbe(base, fit, 0., outcome['scale']), reader, 'ASSESS')
        state, quote, booked, eligible = trial.upkeep.intake(life, parts, loop.controller, 'SCHEDULED')
        self.assertTrue(eligible.any())
        life.eligible, life.protection = eligible, 'WITNESS'
        ordinary = life.read_witness(state)
        opposite = np.where(quote['port'] == 0, np.abs(ordinary), -np.abs(ordinary))
        inserted = life.write_witness(state, np.where(eligible, opposite, ordinary))
        measured = trial.study.inspect(life, inserted, phase, quote['elapsed'])
        offer = quote | measured
        frame = loop.step(life, inserted, offer, phase, booked, eligible)
        fallback = copy(life)
        fallback.retain_displaced = False
        renewal = trial.previous.work_branch(life, loop, frame, trial.study.joint.RENEW, booked, eligible)
        control = trial.previous.work_branch(fallback, loop, frame, trial.study.joint.RENEW, booked, eligible)
        np.testing.assert_array_equal(renewal.payment['bought'][eligible], True)
        np.testing.assert_array_equal(renewal.payment['spent'][eligible], 1)
        np.testing.assert_allclose(life.read_displaced(renewal.after)[eligible], opposite[eligible], rtol=0., atol=4e-6)
        np.testing.assert_allclose(fallback.read_displaced(control.after)[eligible], 0., rtol=0., atol=4e-6)
        np.testing.assert_allclose(life.read_witness(renewal.after), fallback.read_witness(control.after), rtol=0., atol=4e-6)
        keys = ('in_bank', 'spent', 'command', 'world_choice', 'earned_token', 'next_balance')
        trial.study.signed.check_same(renewal.payment, control.payment, keys, 'The extra contact changed paid work')

        aligned = -opposite
        aligned_state = life.write_witness(state, np.where(eligible, aligned, ordinary))
        aligned_offer = quote | trial.study.inspect(life, aligned_state, phase, quote['elapsed'])
        aligned_frame = loop.step(life, aligned_state, aligned_offer, phase, booked, eligible)
        same_port = trial.previous.work_branch(life, loop, aligned_frame, trial.study.joint.RENEW, booked, eligible)
        np.testing.assert_array_equal(same_port.payment['spent'][eligible], 1)
        np.testing.assert_allclose(life.read_displaced(same_port.after)[eligible], aligned[eligible], rtol=0., atol=4e-6)

        continuing = life.write_displaced(inserted, life.read_displaced(renewal.after))
        after_probe = life.read_displaced(continuing)
        idle = trial.previous.work_branch(life, loop, frame, trial.study.joint.KEEP, booked, eligible)
        np.testing.assert_allclose(life.read_displaced(idle.after)[eligible], life.read_displaced(inserted)[eligible],
                                   rtol=0., atol=4e-6)
        base_frame = loop.step(life, continuing, offer, phase, booked, eligible)
        life.protect_displaced = eligible
        older = trial.previous.work_branch(life, loop, base_frame, trial.study.joint.PROTECT, booked, eligible)
        fallback.retain_displaced = True
        primary = trial.previous.work_branch(fallback, loop, base_frame, trial.study.joint.PROTECT, booked, eligible)
        trial.study.signed.check_same(older.payment, primary.payment, keys, 'The protection selector changed paid work')
        np.testing.assert_array_equal(older.payment['displaced_protected'][eligible], True)
        np.testing.assert_array_equal(primary.payment['witness_protected'][eligible], True)
        age = phase + 1
        np.testing.assert_allclose(life.read_displaced(life.age(older.after, age))[eligible],
                                   after_probe[eligible], rtol=0., atol=4e-6)
        unprotected = DECAY * after_probe * ~life.displaced_loss[age]
        np.testing.assert_allclose(fallback.read_displaced(fallback.age(primary.after, age))[eligible],
                                   unprotected[eligible], rtol=0., atol=4e-6)

        life.protect_displaced = False
        legacy = PaidWitnessProtection(initial, axes, seed, offset, False, *options[3:], 17)
        histories = []
        for witness in (legacy, life):
            held, reading, booked, eligible = trial.upkeep.intake(witness, parts, loop.controller, 'SCHEDULED')
            witness.eligible, witness.protection = eligible, 'WITNESS'
            histories.append(loop.rollout(witness, held, reading, booked, eligible, range(10, 17)))
        for original, extended in zip(*histories, strict=True):
            trial.study.signed.check_same(original.payment, extended.payment, keys + ('choice', 'bought', 'address'),
                                          'The dormant second record changed ordinary work')
            np.testing.assert_allclose(original.assessment, extended.assessment, rtol=0., atol=4e-6)


if __name__ == '__main__':
    unittest.main()
