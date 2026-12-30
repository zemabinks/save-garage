# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""My outfits (1.70.0; the owner: "a way where you can save a fit to save garage on the app so you don't always have to find the
share code or remember it"): engine/myoutfits.py keeps the player's outfits in the data folder, GET and POST /api/my-outfits,
and the page puts them into any save. The outfits here are made up."""
import json
import pathlib
import sys
import tempfile
import threading
import unittest
import http.client
from http.server import ThreadingHTTPServer
from unittest.mock import patch
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import app
import featurelib as fl
import myoutfits as M

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
BASE = '44e21c90'


def fit(n=1, who='lucia', **kw):
    return {'character': who, 'label': 'cbe62f7c', 'flag': 0, 'kits': [['%08x' % (0x1000 + n), BASE], ['%08x' % (0x2000 + n), BASE]],
            'name': 'Fit %d' % n, **kw}


class Library(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir = pathlib.Path(t.name)
        self.s = M.Store(self.dir / 'data')

    def code(self, fn, *a):
        with self.assertRaises(fl.FeatureError) as e:
            fn(*a)
        return str(e.exception)

    def test_kept_across_a_restart_newest_first(self):
        self.assertEqual(self.s.list(), [])
        self.s.add([fit(1)], now=5)
        self.s.add([fit(2, 'jason', pieces={'00002002': 'Shoes'})], now=6)
        got = M.Store(self.dir / 'data').list()
        self.assertEqual([(o['name'], o['character'], o['at']) for o in got], [('Fit 2', 'jason', 6), ('Fit 1', 'lucia', 5)])
        self.assertEqual(got[0]['pieces'], {'00002002': 'Shoes'})
        self.assertEqual(got[1]['kits'], fit(1)['kits'])
        self.assertNotEqual(got[0]['id'], got[1]['id'])

    def test_the_same_clothes_once(self):
        a, _ = self.s.add([fit(1)])
        x = fit(1, name='Other name')
        x['kits'].reverse()
        self.assertEqual(self.s.add([x]), (a, 1))
        self.assertEqual([o['name'] for o in self.s.list()], ['Fit 1'])
        self.assertEqual(self.s.add([fit(1, 'jason')])[1], 0)             # the other character's is another outfit

    def test_rename_and_delete(self):
        (a, b), _ = self.s.add([fit(1), fit(2)])
        self.s.rename(a, '  Date\n night  <b>')
        self.assertEqual([o['name'] for o in self.s.list()], ['Date night b', 'Fit 2'])
        self.assertEqual(self.code(self.s.rename, a, ' \t'), 'my_outfit_name')
        self.s.delete(a)
        self.assertEqual([o['id'] for o in self.s.list()], [b])
        self.assertEqual(self.code(self.s.delete, a), 'my_outfit_gone')
        self.assertEqual(self.code(self.s.rename, a, 'x'), 'my_outfit_gone')

    def test_only_outfits_go_in(self):
        for bad in (None, 'x', {}, fit(1, 'vicki'), fit(1, kits=[['zz', BASE]]), fit(1, flag=5000), fit(1, name='a\x00b')):
            self.assertEqual(self.code(self.s.add, [bad]), 'share_bad_file')
        self.assertEqual(self.code(self.s.add, [fit(1, kits=[], label='00000000')]), 'my_outfit_empty')
        self.assertEqual(self.code(self.s.add, []), 'bad_request')
        self.assertEqual(self.code(self.s.add, [fit(1), None]), 'share_bad_file')   # all or none
        self.assertEqual(self.s.list(), [])

    def test_full(self):
        with patch.object(M, 'MAX', 3):
            self.s.add([fit(1), fit(2)])
            self.assertEqual(self.code(self.s.add, [fit(3), fit(4)]), 'my_outfits_full')
            self.s.add([fit(3), fit(1)])
            self.assertEqual(len(self.s.list()), 3)

    def test_an_unreadable_file_is_kept_aside(self):
        self.s.add([fit(1)])
        self.s.path.write_text('{"outfits": [half a fi')
        self.assertEqual(self.s.list(), [])
        self.s.add([fit(2)])
        self.assertEqual((self.s.path.parent / 'my-outfits.unreadable-1.json').read_text(), '{"outfits": [half a fi')
        self.assertEqual([o['name'] for o in self.s.list()], ['Fit 2'])

    def test_a_newer_file_is_left_alone(self):
        self.s.add([fit(1)])
        d = json.loads(self.s.path.read_text('utf-8'))
        self.s.path.write_text(json.dumps({**d, 'version': 2}))
        was = self.s.path.read_bytes()
        self.assertEqual(self.code(self.s.list), 'my_outfits_newer')
        self.assertEqual(self.code(self.s.add, [fit(2)]), 'my_outfits_newer')
        self.assertEqual(self.s.path.read_bytes(), was)

    def test_one_damaged_outfit_stays_in_the_file(self):
        self.s.add([fit(1)])
        d = json.loads(self.s.path.read_text('utf-8'))
        d['outfits'].append({'id': 'x', 'kits': 'broken'})
        self.s.path.write_text(json.dumps(d))
        self.assertEqual(len(self.s.list()), 1)
        self.s.add([fit(2)])
        self.assertIn('broken', self.s.path.read_text('utf-8'))
        self.assertEqual(len(self.s.list()), 2)


class Api(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        p = patch.object(app, 'DATA', pathlib.Path(t.name))
        p.start()
        self.addCleanup(p.stop)
        srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.port = srv.server_address[1]

    def call(self, body=None):
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=60)
        c.request('GET' if body is None else 'POST', '/api/my-outfits', None if body is None else json.dumps(body), {'Content-Type': 'application/json'})
        r = c.getresponse()
        out = json.loads(r.read())
        c.close()
        return r.status, out

    def test_round(self):
        self.assertEqual(self.call(), (200, {'outfits': [], 'max': M.MAX}))
        st, r = self.call({'op': 'add', 'outfits': [fit(1)]})             # without a save open
        self.assertEqual((st, r['again'], r['ids']), (200, 0, [r['outfits'][0]['id']]))
        self.assertEqual(self.call({'op': 'rename', 'id': r['ids'][0], 'name': 'New'})[1]['outfits'][0]['name'], 'New')
        self.assertEqual(self.call()[1]['outfits'][0]['name'], 'New')
        self.assertEqual(self.call({'op': 'delete', 'id': r['ids'][0]})[1]['outfits'], [])
        self.assertEqual(self.call({'op': 'delete', 'id': 'gone'})[1]['refused'], 'my_outfit_gone')
        self.assertEqual(self.call({'op': 'other'})[1]['refused'], 'bad_request')

    def test_a_folder_that_cannot_be_written(self):
        with patch.object(M.Store, '_write', side_effect=OSError('full')):
            self.assertEqual(self.call({'op': 'add', 'outfits': [fit(1)]})[1], {'refused': 'my_outfits_not_kept'})

    def test_the_hosted_editor_has_none(self):
        """savegarage.dev's web editor is one server for everybody: the page keeps the list in the browser there."""
        self.assertTrue(app.webedit_refused('/api/my-outfits'))
        self.assertIn('const myoHere = () => !!(window.SG_DEMO || S.state?.webEdit);', APP)


class Page(unittest.TestCase):
    def test_wired_in(self):
        for s in ("if (a.startsWith('myo-')) { onMyOutfits(a, b); return; }", "if (a === 'myo-undo') { myoUndo(); return; }",
                  "if (MYO.open) return head +", 'data-act="myo-save" data-key="${esc(key)}"', 'data-act="myo-save-in"',
                  'data-act="ns-wear-slot"', 'data-act="ns-wear-keep"', "find: 'My outfits'}"):
            self.assertIn(s, APP)
        self.assertEqual(APP.count("kind === 'my'"), 1)

    def test_the_engines_refusals_have_words(self):
        src = (ROOT / 'engine' / 'myoutfits.py').read_text('utf-8') + (ROOT / 'engine' / 'app.py').read_text('utf-8')
        import re
        codes = set(re.findall(r"'(my_outfits?_[a-z_]+)'", src))
        self.assertLessEqual({'my_outfits_full', 'my_outfit_gone', 'my_outfits_newer', 'my_outfits_not_kept'}, codes)
        for c in codes:
            self.assertIn(c + ': ', APP)

    def test_not_named_like_the_fork(self):
        self.assertNotIn('My Mods', (ROOT / 'engine' / 'myoutfits.py').read_text('utf-8'))


if __name__ == '__main__':
    unittest.main()
