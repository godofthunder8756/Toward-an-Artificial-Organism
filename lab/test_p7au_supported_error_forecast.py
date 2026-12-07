import unittest

import numpy as np

import run_p7au_supported_error_forecast as study


class SupportedErrorForecastTests(unittest.TestCase):
    def test_valid_quiet_measurement_remains_distinct_from_a_lost_one(self):
        elapsed = np.array([1, 3, 3])
        record = np.array([study.MARKER + .2, study.MARKER + .2, 0.]) * study.DECAY ** elapsed
        present, effect = study.support({'witness': record, 'elapsed': elapsed})
        np.testing.assert_allclose(present, [1., 1., 0.])
        np.testing.assert_allclose(effect, [-.55, -.55 * .80**2, 0.])

    def test_same_age_bank_and_route_exchange_preserves_others(self):
        offer = {'elapsed': np.array([1, 1, 1, 2, 1, 1]), 'balance': np.array([1, 1, 1, 1, 2, 1]),
                 'port': np.array([0, 0, 1, 0, 0, 0])}
        cohort = np.array([True, True, True, True, True, False])
        np.testing.assert_array_equal(study.exchange(offer, cohort, np.arange(6)), [1, 0, 2, 3, 4, 5])

    def test_reliance_discounts_the_signed_read_when_its_risk_increases(self):
        risk = np.array([[[.20, .20], [.70, .10]], [[.40, .20], [.20, .10]]])
        np.testing.assert_allclose(study.reliance(risk), [[.5, .875], [2/3, 2/3]])
