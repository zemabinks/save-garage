"""Loopback-only sharing with synthetic data. No production service or game save."""
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import sys

import synth
import vehicleshare
import outfitshare
import community_client as client

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'fork'))
from community import server


class Community(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.service = server.make_server(self.root / 'isolated.sqlite3', 0)
        self.thread = threading.Thread(target=self.service.serve_forever, kwargs={'poll_interval': .02})
        self.thread.start()
        self.addCleanup(self.service.server_close)
        self.addCleanup(self.thread.join)
        self.addCleanup(self.service.shutdown)
        env = patch.dict(os.environ, SAVEGARAGE_COMMUNITY_PORT=str(self.service.server_port),
                         SAVEGARAGE_COMMUNITY_OWNER='x'*48)
        env.start()
        self.addCleanup(env.stop)
        self.code = outfitshare.encode('lucia', [['12345678', '00000001']], '00000001')
        self.entry = dict(kind='outfit', name='Beach', tags='blue', description='', author='Team', value=self.code)

    def call(self, op, **kw):
        return client.request(dict(op=op, **kw))

    def test_guest_and_owner(self):
        item = self.call('publish', entry=self.entry)['item']
        key = item['id']
        self.assertNotIn('x'*48, json.dumps(item))
        with patch.dict(os.environ, SAVEGARAGE_COMMUNITY_OWNER=''):
            self.assertFalse(self.call('get', id=key)['item']['mine'])
            self.assertEqual(self.call('browse', query='blue', kind='outfit')['items'][0]['id'], key)
            self.assertEqual(self.call('browse', kind='vehicle')['items'], [])
            with self.assertRaises(ValueError):
                self.call('publish', entry=self.entry)
        with patch.dict(os.environ, SAVEGARAGE_COMMUNITY_OWNER='y'*48):
            with self.assertRaises(ValueError):
                self.call('delete', id=key)
            self.call('report', id=key, reason='spam')
            self.call('report', id=key, reason='spam')
        self.assertEqual(len(server.reports(self.service.database)), 1)
        self.call('edit', id=key, entry=dict(self.entry, name='Coast'))
        self.assertEqual(self.call('get', id=key)['item']['name'], 'Coast')
        server.hide(self.service.database, key)
        self.assertEqual(self.call('browse')['items'], [])
        with self.assertRaises(ValueError):
            self.call('get', id=key)
        self.call('delete', id=key)

    def test_private_data(self):
        car = dict(model='440851d8', preset='00000000', name=['00000000']*2, plate='ABC12345',
                   words=['12345678'], rows=[])
        original = dict(self.entry, kind='vehicle', value=vehicleshare.encode(car))
        item = self.call('publish', entry=original)['item']
        self.assertIn(vehicleshare.decode(item['value'])['plate'], vehicleshare.PLACEHOLDERS)
        self.assertEqual(vehicleshare.decode(original['value'])['plate'], car['plate'])
        for bad in [dict(user='PSN'), dict(description='/Users/owner/Secret'), dict(author='a@b.com'),
                    dict(tags='https://invalid'), dict(name='<svg onload=alert(1)>'), dict(value='saves'),
                    dict(value='a'*200000), dict(name='a\nb'), dict(description='192.168.10.1')]:
            with self.subTest(bad=list(bad)), self.assertRaises(ValueError):
                self.call('publish', entry=dict(self.entry, **bad))
        with self.assertRaises(ValueError):
            self.call('browse', folder='private')

    def test_pagination_rate_and_offline(self):
        for i in range(13):
            self.call('publish', entry=dict(self.entry, name='Collection '+str(i)))
        first = self.call('browse')
        self.assertEqual(len(first['items']), 12)
        self.assertNotIn('value', first['items'][0])
        last = self.call('browse', page=1)
        self.assertEqual(len(last['items']), 1)
        self.assertNotIn(last['items'][0]['id'], [x['id'] for x in first['items']])
        with patch.object(server,'RATE',1), self.assertRaises(ValueError):
            self.call('browse')
        with patch.dict(os.environ, SAVEGARAGE_COMMUNITY_PORT=''):
            self.assertFalse(client.enabled())
            with self.assertRaises(ValueError):
                self.call('browse')

    def test_editor_bridge(self):
        from test_recovery import app, post
        local = '/api/creations'
        service = '/api/local-community'
        with patch.object(app, 'DATA', self.root):
            meta = dict(name='Local', description='', author='', tags='', collection='Private', favorite=False)
            status, created = post(local, dict(op='add', kind='outfit', value=self.code, meta=meta))
            self.assertEqual(status, 200)
            self.assertTrue(created['publisher'])
            self.assertNotIn('x'*48, json.dumps(created))
            status, published = post(service, dict(op='publish', entry=self.entry))
            self.assertEqual(status, 200)
            self.assertNotIn('Private', json.dumps(published))
            with patch.dict(os.environ, SAVEGARAGE_COMMUNITY_OWNER=''):
                self.assertFalse(post(local, dict(op='list'))[1]['publisher'])
                reply = post(service, dict(op='browse'))[1]
                self.assertFalse(reply['items'][0]['mine'])
                self.assertNotIn('value', reply['items'][0])
                self.assertIn('error', post(service, dict(op='publish', entry=self.entry))[1])
            with patch.dict(os.environ, SAVEGARAGE_COMMUNITY_PORT=''):
                self.assertIn('error', post(service, dict(op='browse'))[1])
                self.assertEqual(post(local, dict(op='list'))[1], {'items': [created['item']]})
            for endpoint in (local, service):
                self.assertEqual(post(endpoint, dict(op='browse', query='a' * 170000))[1]['error'], 'bad_request')

    def test_untrusted_reply(self):
        item = self.call('publish', entry=self.entry)['item']
        with patch.object(client.http.client, 'HTTPConnection') as transport:
            response = transport.return_value.getresponse.return_value
            response.status = 200
            def answer(**fields):
                response.read.return_value = json.dumps(dict(dict(version=1, items=[item], more=False),
                                                            **fields)).encode()
            answer(private='not a public field')
            result = self.call('browse')
            self.assertEqual(set(result), {'items', 'version', 'more'})
            self.assertNotIn('value', result['items'][0])
            for bad in [dict(version=True), dict(version=2), dict(more='yes'),
                        dict(items=[dict(item, author='/Users/test/private')]),
                        dict(items=[dict(item, count=-1)]), dict(items=[dict(item, target='12345678')])]:
                with self.subTest(bad=list(bad)), self.assertRaises(ValueError):
                    answer(**bad)
                    self.call('browse')
            answer(item=dict(item, id='d'*32))
            with self.assertRaises(ValueError):
                self.call('get', id=item['id'])
            answer(item=dict(item, target='jason'))
            with self.assertRaises(ValueError):
                self.call('get', id=item['id'])

    def test_vehicle_review(self):
        import garageplates
        word = '%08x' % min(garageplates.PLATE_TEXT_WORDS)
        car = dict(model='440851d8', preset='00000000', name=['00000000']*2, plate='ABC12345',
                   words=[word, '12345678'], rows=[])
        source = dict(self.entry, kind='vehicle', value=vehicleshare.encode(car))
        prepared = self.call('prepare', entry=source)
        clean = vehicleshare.decode(prepared['entry']['value'])
        self.assertIn(clean['plate'], vehicleshare.PLACEHOLDERS)
        self.assertEqual(clean['words'], ['12345678'])
        self.assertEqual(vehicleshare.decode(source['value'])['words'], car['words'])
        item = self.call('publish', entry=prepared['entry'])['item']
        self.assertEqual(item['value'], prepared['entry']['value'])
        self.assertEqual(item['count'], 1)
        self.assertEqual(item['vehicle']['label'], 'Comet S2')
        self.assertNotIn('vehicle', self.call('browse')['items'][0])
        for bad in [dict(model='%08x' % min(vehicleshare.g.HELD_BACK)), dict(words=[word]), dict(words=['%08x' % vehicleshare.MARKER])]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.call('prepare', entry=dict(source, value=vehicleshare.encode(dict(car, **bad))))
