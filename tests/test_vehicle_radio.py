"""Experimental vehicle stations on synthetic inventory rows only."""
import unittest

from test_garage_vehstats_157 import garage as ga, fl, save_with, street_record


class VehicleRadio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = save_with([(0x3001, street_record(spec='dominator')),
                                (0x3002, street_record(spec='dominator'))],
                               [{'model': 'dominator', 'spot': 0, 'key': 0x3001},
                                {'model': 'dominator', 'spot': 1, 'key': 0x3002}])
        cls.data = ga.read(cls.source)

    def edit(self, n, station='c93a6878'):
        v = self.data['vehicles'][n]
        return dict(guid=v['guid'], key=v['key'], model=v['model'], station=station, before='00000000')

    def test_round_trip(self):
        for v in self.data['vehicles']:
            self.assertTrue(v['radioEdit'])
            self.assertEqual(v['radio'], '00000000')
        self.assertIn({'id':'c93a6878','label':'V-Rock'}, self.data['radioStations'])
        req = {'experimental': True, 'radios': [self.edit(0), self.edit(1,'6c585bec')]}
        changed, log = ga.apply(self.source, req)
        self.assertEqual([x['step'] for x in log], ['vehicle_radio'] * 2)
        self.assertEqual(fl.Save(changed).text(ga.SEC_VEH), fl.Save(self.source).text(ga.SEC_VEH))
        self.assertEqual([v['radio'] for v in ga.read(changed)['vehicles']], ['c93a6878', '6c585bec'])
        self.assertEqual(ga.apply(changed, req)[0], changed)
        req['radios'] = [dict(self.edit(0,'00000000'), before='c93a6878')]
        one, _ = ga.apply(changed, req)
        self.assertEqual([v['radio'] for v in ga.read(one)['vehicles']], ['00000000', '6c585bec'])
        req['radios'] = [dict(self.edit(1,'00000000'), before='6c585bec')]
        restored, _ = ga.apply(one, req)
        # JSAV retains its high-water length when longer signed numbers shrink.
        self.assertEqual(restored[:len(self.source)], self.source)
        self.assertFalse(any(restored[len(self.source):]))
        self.assertEqual(fl.Save(restored).secs, fl.Save(self.source).secs)

    def test_refusals(self):
        row = self.edit(0)
        for args in [{'radios':[row]}, {'experimental': True,'radios':[row,row]},
                     {'experimental': True,'radios':None}]:
            with self.assertRaises(fl.FeatureError):
                ga.apply(self.source, args)
        for field, value in [('guid','ffffffffffffffff'), ('key','00003002'), ('model','ffffffff'),
                             ('before','6c585bec'), ('station','870c7a8f'), ('station',False), ('station','deadbeef'),
                             ('station','914c61b6'), ('station',[]), ('extra',True)]:
            with self.subTest(field=field,value=value), self.assertRaises(fl.FeatureError):
                ga.apply(self.source, {'experimental': True,'radios':[dict(row, **{field:value})]})

    def test_removed_and_reused_keys(self):
        changed, log = ga.apply(self.source, {'experimental': True, 'remove': ['00003001'],
                                               'radios': [self.edit(0), self.edit(1)]})
        self.assertIn(('vehicle_radio', 'removed'), [(r['step'], r.get('skipped')) for r in log])
        self.assertEqual([(v['key'], v['radio']) for v in ga.read(changed)['vehicles']], [('00003002','c93a6878')])
        stale = dict(self.edit(0), guid=self.edit(1)['guid'])
        with self.assertRaises(fl.FeatureError):
            ga.apply(self.source, {'experimental': True, 'radios': [stale]})

    def test_mismatched_record_never_offered(self):
        data = save_with([(0x3001, street_record(spec='dominator'))],
                         [{'model':'tulip','spot':0,'key':0x3001}])
        vehicle, = ga.read(data)['vehicles']
        self.assertFalse(vehicle['radioEdit'])
        with self.assertRaises(fl.FeatureError):
            ga.apply(data, {'experimental': True, 'radios': [self.edit(0)]})
