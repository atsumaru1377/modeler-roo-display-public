"""Independent review gaps: require measured geometry, not claimed booleans."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReviewGaps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / 'review_checks_r06.json').read_text())

    def test_local_wall_measurements(self):
        for name in ('02', '03', '04', '06', '07', 'foot_cutout', 'seat_cutout'):
            sample = self.data['walls'][name]
            self.assertGreater(sample['minimum_mm'], 0)
            self.assertEqual(len(sample['location_mm']), 3)
            self.assertEqual(len(sample['direction']), 3)
            self.assertGreater(sample['sample_count'], 0)
            self.assertIn(sample['method'], ('opposing_triangle_distance', 'bounded_cross_section'))
            self.assertIn('domain', sample)
            self.assertIn('precision_mm', sample)

    def test_locked_motion_all_pairs(self):
        for name in ('04_to_06', '06_to_04', '04_to_07', '03_to_02'):
            pair = self.data['locked_motion'][name]
            for key in ('axial', 'lateral_all_azimuths', 'tilt_coupled', 'far_end'):
                self.assertIn(key, pair)
                self.assertIn('numeric_upper_bound_mm', pair[key])
                self.assertIn('bound_basis', pair[key])
            self.assertIn('free_unscrewing', pair)
            self.assertIn('full_shoulder_contact', pair)
            self.assertIn('one_sided_shoulder_contact', pair)

    def test_non_thread_paths_and_rotation(self):
        for name in ('foot', 'seat', 'rotor_guide', 'retainer'):
            self.assertIn(name, self.data['non_thread_paths'])
            self.assertIn('continuous_basis', self.data['non_thread_paths'][name])
            self.assertIn('sampled_max_overlap_mm3', self.data['non_thread_paths'][name])
        for levels in ('standard_2', 'extended_3'):
            self.assertIn('each_level_full_turn', self.data['rotation'][levels])
            self.assertIn('surroundings_checked', self.data['rotation'][levels])

    def test_compatibility_both_directions(self):
        for name in ('T36_r01_female_with_r06_male', 'T36_r06_female_with_r01_male',
                     'T80_r01_female_with_r06_male', 'T80_r06_female_with_r01_male', 'r05'):
            self.assertIn(name, self.data['compatibility'])
            self.assertIn('evidence', self.data['compatibility'][name])
