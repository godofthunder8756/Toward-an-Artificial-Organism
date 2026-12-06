import unittest

import numpy as np

import run_p7ad_rebuild_to_earned_maintenance as study


class EarnedMaintenanceContrast(unittest.TestCase):
    def test_configuration_requires_real_work_and_changed_energy(self):
        traces = {'live_bank': np.array([0, 1, 1]), 'cut_bank': np.array([1, 0, 1])}
        for label, choice, voltage in (
                ('LIVE', [study.base.SAVE, study.base.MAP, study.base.DATA], [0., .64, .32]),
                ('BANK_CUT', [study.base.MAP, study.base.DATA, study.base.DATA], [.64, .64, .32])):
            traces |= {f'{label}_chosen': np.array(choice), f'{label}_map_voltage': np.array(voltage),
                       f'{label}_routed': np.zeros(3), f'{label}_actions': np.zeros((3, 2)),
                       f'{label}_protected': np.zeros((3, 2)), f'{label}_registered': np.zeros((3, 2)),
                       f'{label}_command': np.zeros(3)}
        counts = study.compare(traces, 'LIVE', 'BANK_CUT')
        self.assertEqual(counts['action'], 2)
        self.assertEqual(counts['configuration'], 1)
        traces['BANK_CUT_registered'][2, 1] = 1
        with self.assertRaisesRegex(ValueError, 'without a change in available energy'):
            study.compare(traces, 'LIVE', 'BANK_CUT')


if __name__ == '__main__':
    unittest.main()
