from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import torch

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

    def test_worn_checksum_gap_is_paired_only_for_a_witness_axis_change(self):
        life = SimpleNamespace(witness=torch.tensor([[[0., 1.]]], dtype=torch.float64))
        physical = {'state': torch.tensor([[.2, .3]], dtype=torch.float64), 'scale': np.full((1, 2), 1e-10)}
        witness_only = physical | {'state': torch.tensor([[.2, .4]], dtype=torch.float64)}
        changed_data = physical | {'state': torch.tensor([[.20001, .4]], dtype=torch.float64)}
        original = {'gap': np.array([[1., .5]]), 'witness': np.array([.3])}
        rounded = {'gap': np.array([[1., .500005]]), 'witness': np.array([.4])}
        with patch.object(study, 'inspect', side_effect=(original, rounded, rounded)):
            read = study.paired_gap_read()
            read(life, physical, 10, None)
            paired = read(life, witness_only, 10, None)
            np.testing.assert_array_equal(paired['gap'], original['gap'])
            np.testing.assert_array_equal(paired['witness'], rounded['witness'])
            with self.assertRaises(ValueError):
                read(life, changed_data, 10, None)
