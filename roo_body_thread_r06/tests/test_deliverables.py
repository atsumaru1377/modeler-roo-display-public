"""Public artifact contract for the Roo body revision."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
CHECKS = ROOT / 'checks_r06.json'


class Deliverables(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(CHECKS.read_text())

    def test_parts_and_stack(self):
        d = self.data
        self.assertEqual([d['parts'][k]['qty'] for k in ('tile','core','hub','fixed','foot','mast','lid')], [12,2,2,2,6,1,1])
        self.assertEqual([d['parts'][k]['add_one'] for k in ('tile','core','hub','fixed','foot','mast','lid')], [6,1,1,1,0,1,0])
        self.assertEqual(d['assembly']['seat_levels_mm'], [69.8, 289.8, 509.8])
        self.assertEqual(d['assembly']['pitch_mm'], 220)
        self.assertEqual(d['assembly']['retainer_clearance_mm'], 0.2)

    def test_thread_contract(self):
        d = self.data['thread']
        self.assertEqual((d['pitch_mm'], d['depth_mm'], d['crest_mm'], d['clearance_mm'], d['phase_deg']), (2.4, 0.8, 0.4, 0.3, 0))
        self.assertEqual((d['T36']['male_mm'], d['T36']['female_mm']), (7.2, 7.6))
        self.assertEqual((d['T80']['male_mm'], d['T80']['female_mm']), (4.8, 5.2))
        self.assertGreaterEqual(d['T36']['tip_relief_mm'], 0.4)
        self.assertGreaterEqual(d['T80']['tip_relief_mm'], 0.4)
        for pair in ('T36', 'T80'):
            self.assertTrue(d[pair]['seated_clear'])
            self.assertTrue(d[pair]['insertion_clear'])
            self.assertGreaterEqual(d[pair]['radial_gap_min_mm'], 0.269)

    def test_all_parts_are_printable(self):
        for name, p in self.data['parts'].items():
            if name not in ('tile','core','hub','fixed','foot','mast','lid'):
                continue
            self.assertEqual(p['components'], 1)
            self.assertEqual(p['bottom_z_mm'], 0)
            self.assertGreater(p['solid_volume_mm3'], 0)
            self.assertEqual(p['bounds_mm'], p['stl']['bounds_mm'])
            self.assertAlmostEqual(p['solid_volume_mm3'], p['stl']['signed_volume_mm3'], delta=0.1)
            self.assertTrue((ROOT / 'STL' / (p['name']+'.stl')).exists())

    def test_assembly_qa(self):
        d = self.data['assembly']
        self.assertEqual(d['standard_count'], 26)
        self.assertEqual(d['extension_count'], 10)
        self.assertTrue(d['independent_rotation'])
        self.assertLess(max(d['intersections_mm3'].values()), 0.001)
        self.assertIn('locked_axial_play', d)
        self.assertIn('locked_lateral_play', d)
        self.assertIn('free_unscrewing', d)

    def test_review_assets(self):
        for path in ('README_ja.md','source/build.py','source/verify.py','comparisons/standard_front.png','comparisons/standard_side.png','comparisons/standard_top.png','comparisons/extension_front.png','comparisons/extension_side.png','comparisons/extension_top.png'):
            self.assertTrue((ROOT/path).is_file(), path)


if __name__ == '__main__':
    unittest.main()
