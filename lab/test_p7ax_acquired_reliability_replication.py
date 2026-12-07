from types import SimpleNamespace
import unittest

import numpy as np

import run_p7ax_acquired_reliability_replication as study


class AcquiredReliabilityReplicationTests(unittest.TestCase):
    def test_sampling_stops_on_offers_and_finishes_the_whole_offset(self):
        offsets = (1, 1, 2, 2, 3)
        lives = [SimpleNamespace(initial=SimpleNamespace(tape={'offset': [offset]}), funded=funded)
                 for offset, funded in zip(offsets, (True, False, True, False, True), strict=True)]
        executed = []

        def stage(life):
            executed.append(life)
            return {'return': np.array([True])}, np.array([life.funded])

        rows = list(study.sample_until(lives, stage, target=2))
        self.assertEqual(executed, lives[:4])
        self.assertEqual([int(d['offset'][0]) for d in rows], [1, 1, 2, 2])

    def test_sampling_emits_all_available_offsets_when_eligibility_remains_low(self):
        lives = [SimpleNamespace(initial=SimpleNamespace(tape={'offset': [index]})) for index in range(3)]
        rows = list(study.sample_until(lives, lambda _: ({}, np.array([False])), target=2))
        self.assertEqual([int(d['offset'][0]) for d in rows], [0, 1, 2])
