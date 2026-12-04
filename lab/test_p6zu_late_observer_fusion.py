import unittest

import numpy as np

from live_late_observer_fusion import estimate


class TerminalObserverTest(unittest.TestCase):
    def setUp(self):
        self.inputs = {'command': np.array([.1, .1]), 'confirmation': np.array([.24, .24]),
                       'precision': np.array([True, True])}
        self.increment = np.array([.05, .05])
        self.read = np.array([.55, .55])
        self.scale = np.array([1., .4])

    def evaluate(self, mode, data=None):
        return estimate(data or self.inputs, self.increment, self.read, self.scale, None, mode)

    def test_fusion_weights_the_attenuated_read_less(self):
        fused = self.evaluate('FULL')
        forecast = self.evaluate('FORECAST')
        np.testing.assert_array_equal(self.evaluate('RAW'), self.read)
        self.assertTrue(np.all(fused > forecast))
        self.assertTrue(np.all(fused < self.read))
        self.assertLess(fused[1] - forecast[1], fused[0] - forecast[0])

    def test_confirmation_replacement_reproduces_the_fusion_intervention(self):
        substitute = self.inputs | {'confirmation': self.inputs['command']}
        np.testing.assert_array_equal(self.evaluate('FULL', substitute), self.evaluate('REPLACED'))
        self.assertTrue(np.all(self.evaluate('REPLACED') < self.evaluate('FULL')))
        self.assertTrue(np.all(self.evaluate('PLANNED') > self.evaluate('REPLACED')))
