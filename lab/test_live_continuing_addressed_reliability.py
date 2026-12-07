import unittest
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients
from live_continuing_addressed_reliability import samples
from live_paid_assessment_loop import AssessmentLoop, learned as policy
import run_p7az_coordinated_probe_learning as plan


class ContinuingAddressedWitnessTests(unittest.TestCase):
    def test_original_trace_is_unchanged_and_new_rounds_only_spend_earned_power(self):
        study, addressed, shared = plan.study, plan.addressed, plan.shared
        spec = plan.inputs()[0]
        args, _, options, parts = study.signed.prepare(*spec[:-5])
        learned, timed, evaluation, reliance, _ = spec[-5:]
        original, booking, repair, ordinary, motor = parts
        prior = coefficients(study.FILES.read_file(reliance['archive']), 'fit', ('ASSESS',))['ASSESS']
        controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(learned),
                                      study.reliance.inherited_heads(evaluation), prior, repair, motor)
        for shifted in (False, True):
            with self.subTest(shifted=shifted):
                old = next(addressed.samples(args, shifted, [6080], *options))
                extended = next(samples(args, shifted, [6080], *options, last_phase=18))
                np.testing.assert_array_equal(extended.adc_jitter[:len(old.adc_jitter)], old.adc_jitter)
                np.testing.assert_array_equal(extended.pilot_noise[:len(old.pilot_noise)], old.pilot_noise)
                np.testing.assert_array_equal(extended.verifier_reference[:, :old.verifier_reference.shape[1]],
                                              old.verifier_reference)

                def rollout(life, phases):
                    state, quote, booked, _ = addressed.intake(life, original, booking, ordinary, controller, 'SCHEDULED')
                    beginning, history = state, []
                    for phase in phases:
                        operation = study.joint.absolute(study.joint.RENEW, quote, booked)
                        after, trace = controller.step(life, state, phase, operation)
                        history.append(trace)
                        if phase != phases[-1]:
                            state = life.age(after, phase + 1)
                            elapsed = np.where(trace['bought'], 1, quote['elapsed'] + 1)
                            quote = study.inspect(life, state, phase + 1, elapsed)
                    study.signed.continuation.balance_check(beginning, after, history)
                    return history

                baseline = rollout(old, range(10, 13))
                continued = rollout(extended, range(10, 19))
                for expected, actual in zip(baseline, continued[:3], strict=True):
                    self.assertEqual(expected.keys(), actual.keys())
                    for key in expected:
                        np.testing.assert_array_equal(actual[key], expected[key], err_msg=key)
                self.assertTrue(any(step['bought'].any() for step in continued[3:]))

                state, quote, booked, eligible = addressed.intake(extended, original, booking, ordinary, controller, 'SCHEDULED')
                self.assertTrue(eligible.any())
                heads = ({'TAGGED': None},) * 4
                loop = AssessmentLoop(controller, None, heads, 'TAGGED')

                def renew(_role, offer, active, *args, **kwargs):
                    return study.joint.absolute(study.joint.RENEW, offer, active)

                with (patch.object(loop, 'assess', return_value=None), patch.object(policy, 'decide', renew),
                      patch.object(policy, 'command', return_value=np.full(len(booked), .09))):
                    life = loop.rollout(extended, state, quote, booked, eligible, range(10, 19))
                    with self.assertRaisesRegex(ValueError, 'intervening round'):
                        loop.rollout(extended, state, quote, booked, eligible, (10, 12))
                self.assertEqual([r.phase for r in life], list(range(10, 19)))
                for phase in (10, 13, 16):
                    np.testing.assert_array_equal(life[phase - 10].payment['command'][eligible], .09)
                self.assertTrue(any(r.payment['bought'].any() for r in life[3:]))


if __name__ == '__main__':
    unittest.main()
