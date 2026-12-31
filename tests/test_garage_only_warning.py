"""1.51.0 check of the 1.48.0 promise (Discord, suprstylin): removing the Vintage Vice City '55 Stanier or the Ultimate
Edition Dominator Buggy also drops its one-car edition garage, so the page asks first. The engine flags both
(garageOnly), the page asks on both remove paths (a parked car and a loose one), and the question is translated."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import featurelib as fl
import garage

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
TEXT = 'This garage only holds this car; removing the car removes the garage too.'
SAVE = Path('/home/helm/projects/gta-6-save/saves/SARC0005')     # a game-written save with both edition cars parked


class GarageOnly(unittest.TestCase):
    def test_engine_flags_both(self):
        self.assertEqual(garage.EDITION_GARAGE_ONLY, {fl.joaat('dominatorbuggy'), fl.joaat('stanier55')})

    def test_page_asks_on_both_remove_paths(self):
        self.assertIn("const GA_ONLY_CAR = '%s';" % TEXT, JS)
        for act, getter in (("a === 'ga-rmcar'", 'gaCarAt(s.file, spot).v'), ("a === 'ga-rmloose'", 'gaLooseCar(s.file, rid).v')):
            block = JS[JS.index(act):JS.index('return;', JS.index(act))]
            self.assertIn('gaOnlyCar(s.file, %s) && !confirm(T(GA_ONLY_CAR))' % getter, block)
        self.assertNotIn('remove', (ROOT / 'ui' / 'garage3d.js').read_text('utf-8'))   # the 3D editor removes nothing

    def test_translated(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            self.assertTrue(json.loads(f.read_text('utf-8')).get(TEXT), f.name)

    @unittest.skipUnless(SAVE.is_file(), 'the game-written save is not on this machine')
    def test_a_real_save_reads_them_as_garage_only(self):
        r = garage.read(SAVE.read_bytes())
        only = {e['model'] for e in r['editionCars'] if e['garageOnly']}
        parked = {v['model'] for v in r['vehicles'] if v.get('where') == 'exclusive' and v['model'] in only}
        self.assertEqual(parked, {'fe6d9e0b', '2bd3b846'})          # the page's gaOnlyCar matches on these fields

    @unittest.skipUnless(SAVE.is_file(), 'the game-written save is not on this machine')
    def test_an_edition_car_in_an_ordinary_garage_can_be_replaced(self):
        # 1.70.0 (Discord, .gov_): the '55 Stanier of this save stands in Bonita Court Garage, the Dominator Buggy in the
        # Paradise Garage. The first takes a normal spot, so another car can have it and its garage stays
        b = SAVE.read_bytes()
        r = garage.read(b)
        cars = {v['model']: v for v in r['vehicles'] if v.get('where') == 'exclusive'}
        stanier, buggy = cars['2bd3b846'], cars['fe6d9e0b']
        self.assertEqual((stanier['property'], stanier['guest']), ('1d2920c4', True))
        self.assertEqual((buggy['property'], buggy['guest']), ('3a65e599', False))
        sultan = fl.hexid(fl.joaat('sultan'))
        out = garage.apply(b, {'replace': [{'key': stanier['key'], 'model': sultan}]})
        q = garage.read(out[0] if isinstance(out, tuple) else out)
        self.assertEqual([v['model'] for v in q['vehicles'] if v['spotId'] == stanier['spotId']], [sultan])
        self.assertNotIn(stanier['guid'], {v['guid'] for v in q['vehicles']})
        self.assertIn(buggy['guid'], {v['guid'] for v in q['vehicles']})
        self.assertEqual(len(r['vehicles']), len(q['vehicles']))
        self.assertEqual([p.get('owned') for p in r['properties']], [p.get('owned') for p in q['properties']])
        with self.assertRaises(fl.FeatureError) as e:                 # the edition's own garage: still refused
            garage.apply(b, {'replace': [{'key': buggy['spotId'], 'model': sultan}]})
        self.assertEqual(str(e.exception), 'bad_spot')

    def test_page_says_the_garage_goes_only_for_the_editions_own(self):
        self.assertIn("v.where === 'exclusive' && !v.guest && (S.garage", JS)
        self.assertIn("const canReplace = v.where === 'garage' || !!v.guest;", JS)


if __name__ == '__main__':
    unittest.main()
