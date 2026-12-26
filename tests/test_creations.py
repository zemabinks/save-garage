"""Private library persistence, data minimisation and concurrent edits."""
import tempfile
import unittest

import synth  # install the engine path used by the synthetic test suite
import creations
import outfitshare
import vehicleshare


class Creations(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = folder.name
        self.outfit = outfitshare.encode('lucia', [['12345678', '00000001']], '00000001')
        self.meta = dict(name='Weekend', author='', tags='blue', collection='Day', description='', favorite=True)
        self.char = dict(format='save-garage-character/1', who='lucia', parts={'outfit': self.outfit}, name='Weekend')

    def request(self, op, **kw):
        return creations.request(self.directory, dict(op=op, **kw))

    def test_roundtrip(self):
        self.assertEqual(self.request('list')['items'], [])
        car = dict(model='440851d8', preset='00000000', name=['00000000']*2, plate='ABC12345',
                   words=['12345678'], rows=[])
        preset = dict(model=car['model'], name='Sport', format='standard', items=[['', '11223344']])
        for kind, value, target in [('outfit', self.outfit, 'lucia'), ('character', self.char, 'lucia'),
                                    ('vehicle', vehicleshare.encode(car), car['model']), ('preset', preset, car['model'])]:
            preview = self.request('inspect', kind=kind, value=value)['item']
            self.assertEqual(preview['value'], value)
            result = self.request('add', kind=kind, value=value, meta=self.meta)['item']
            self.assertEqual(result['target'], target)
            self.assertEqual(self.request('get', id=result['id'])['item']['value'], value)
        items = self.request('list')['items']
        self.assertEqual(len(items), 4)
        self.assertTrue(all('value' not in x for x in items))

    def test_concurrent_edit_never_drops_another_tab(self):
        item = self.request('add', kind='character', value=self.char, meta=self.meta)['item']
        stale = dict(id=item['id'], revision=item['revision'])
        new = self.request('edit', **stale, meta=dict(self.meta, name='New'))['item']
        for op in ('delete', 'edit'):
            with self.assertRaisesRegex(ValueError, 'conflict'):
                self.request(op, **stale, **({'meta': self.meta} if op == 'edit' else {}))
        self.assertEqual(self.request('list')['items'][0]['name'], 'New')
        self.request('delete', id=item['id'], revision=new['revision'])
        self.assertEqual(self.request('list')['items'], [])

    def test_bad_input(self):
        invalid = [('character', dict(self.char, save='/tmp/test')), ('character', dict(self.char, who='jason')),
                   ('character', dict(self.char, parts={'eyes': 'not-an-id'})), ('outfit', self.outfit + ' secret'),
                   ('vehicle', 'SGV2-invalid'), ('outfit', 'SG3-UNKNOWN'), ('character', dict(self.char, parts={'restore': True})),
                   ('preset', dict(model='11223344', name='x', items=[[1, 2, '12345678']], path='private'))]
        for kind, value in invalid:
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                self.request('add', kind=kind, value=value, meta=self.meta)
        for kw in [dict(name=''), dict(name='a\nb'), dict(description='x'*601), dict(author='\u202eabc'),
                   dict(thumbnail='https://invalid'), dict(favorite=1)]:
            with self.assertRaises(ValueError):
                self.request('add', kind='outfit', value=self.outfit, meta=dict(self.meta, **kw))
        self.assertEqual(self.request('list')['items'], [])
