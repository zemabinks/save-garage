"""1.70.0, the evening of 24 Dec 2026: GarlicSaves turned down free sign-ins for hours. The page then showed "0 waiting" and
"free queue open" beside a job that wasn't in any queue, blamed the PS5 for a download that got no keys, and asked people
to delete their PS5 save for a send that failed again."""
import json
import re
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import app                                                                             # noqa: E402
import garlic                                                                          # noqa: E402

JS = (ROOT / 'ui/app.js').read_text(encoding='utf-8')
EOF_ERR = 'EOFError: connection closed after 0/24 bytes'


class DownloadCause(unittest.TestCase):
    def test_a_closed_connection_without_keys_is_the_key_service(self):
        for stage in ('connecting', 'downloading'):
            self.assertEqual(app.download_error(EOF_ERR, stage, ['late'], None, True), 'key_timeout')
            self.assertEqual(app.download_error(EOF_ERR, stage, ['late'], None, False), 'download_failed')
        self.assertEqual(app.download_error(EOF_ERR, 'need_power', ['late'], None, True), 'power_closed')
        self.assertEqual(app.download_error('RuntimeError: client rejected Data Transfer (0x12)', 'connecting', ['late'], None, True),
                         'console_rejected')

    def test_starved(self):
        d = garlic.Derivation()
        self.assertFalse(d.starved(), 'just asked')
        d.started -= garlic.Derivation.STARVED
        self.assertTrue(d.starved(), 'still waiting after a while')
        d.end(True)
        self.assertFalse(d.starved(), 'the keys came')
        gave_up = garlic.Derivation()
        gave_up.end(False)
        self.assertTrue(gave_up.starved())


class RefusedLately(unittest.TestCase):
    READY = {'ready': True, 'why': None, 'seconds': None}

    def page(self, seen, state=None, elsewhere=False):
        with mock.patch.object(app.G, 'limit_seen', seen), mock.patch.object(app, '_keys_elsewhere', return_value=elsewhere), \
                mock.patch.object(app, 'key_service_state', return_value=dict(state or self.READY)):
            return app.key_service_page()['refusedAgo']

    def test_a_refusal_is_remembered_after_its_limit_is_over(self):
        now = time.monotonic()
        self.assertIsNone(self.page(None))
        self.assertIn(self.page(now - 600), (600, 601))
        self.assertIsNone(self.page(now - app.KEY_REFUSED_RECENT - 5))
        self.assertIsNone(self.page(now - 600, {'ready': False, 'why': 'limited', 'seconds': 9}), 'the limit card says it')
        self.assertIsNone(self.page(now - 600, elsewhere=True), 'the keys come from elsewhere')

    def test_a_429_sets_it_and_keys_in_time_clear_it(self):
        g = garlic.Garlic()
        g._note_limit(30)
        self.assertIsNotNone(g.limit_seen)
        relay = object.__new__(garlic.OracleRelay)
        relay.g, relay._lock, relay._busy = g, __import__('threading').Lock(), 0
        d = garlic.Derivation()
        d.end(True)
        with mock.patch.object(garlic.OracleRelay, '_asker_wait', return_value=30):
            relay._after(d, True)
        self.assertIsNone(g.limit_seen)


class Page(unittest.TestCase):
    def test_no_queue_count_at_the_limit(self):
        body = re.search(r'  function gsLine\(.*?\n  }\n', JS, re.S).group(0)
        self.assertLess(body.index('if (limited) return'), body.index('gsParts('))
        self.assertIn("gsLine('gs-live', k.why === 'limited')", JS)

    def test_no_queue_count_on_a_limit_card(self):
        import test_problem_cards as pc
        out = pc.node("""const O = {ok: true, closed: false, cooldown: false, freeQueued: 0, workers: 37, age: 0};
          const at = (code, detail, gs) => { const p = problemOf({code, detail}, {kind: 'upload', garlicStats: gs, priority: false});
            return [p.why, p.live || [], p.steps]; };
          const L = 'Key service: rate limited by GarlicSaves (no retry time given)';
          console.log(JSON.stringify([at('send_keys_late', L, O), at('garlic_rate_limited', '', O), at('send_keys_late', 'Key service: no answer', O),
            at('send_keys_late', L, {...O, closed: true})]));""")
        self.assertIn('yours reached that limit', out[0][0])
        self.assertEqual((out[0][1], out[1][1]), ([], []))
        self.assertIn('while your PS5 waited', out[2][0])          # not the limit: its own words, and the queue
        for o in (out[0], out[1]):                                 # counted over 12 hours: a minute's wait doesn't help
            self.assertIn('leave it for a few hours', str(o[2][-2]))
            self.assertIn('turn off this computer and the PS5 while you wait', str(o[2][-1]))    # players stayed up for it
            self.assertNotIn('Wait a minute.', o[2])
        self.assertNotIn('few hours', str(out[2][2]))
        self.assertNotIn('turn off this computer', str(out[2][2]))
        self.assertIn('0 waiting', out[2][1])
        self.assertIn('free queue closed', out[3][1])              # a closed queue is still worth saying

    def test_the_delete_step_warns(self):
        import test_problem_cards as pc
        body = re.search(r'  function gsDeleteWarn\(.*?\n  }\n', JS, re.S).group(0)
        out = pc.node("""{ const T = t => t, esc = t => t, gsNow = () => null, gsBusyNow = d => !!d, gsLine = () => '';
          let S = {}; %s
          const at = (k, o) => { S = {overwrite: !!o, state: {keyService: k}}; return gsDeleteWarn(); };
          console.log(JSON.stringify([at({refusedAgo: 610}), at({refusedAgo: null}), at({refusedAgo: 610}, true), at({refusedAgo: 5})])); }""" % body)
        self.assertIn('About 10 minutes ago GarlicSaves turned down a request', out[0])
        self.assertIn('Keep the save on your PS5 for now', out[0])
        self.assertEqual(out[1:3], ['', ''])
        self.assertIn('About 2 minutes ago', out[3])


class StallBehindKeys(unittest.TestCase):
    """lemjed271_94999, 27 Dec 2026: "nothing is wrong with your PS5", and under it a checklist about VPN and IPv6."""

    def test_the_network_checklist_waits_for_the_keys(self):
        import shutil
        import subprocess
        node = shutil.which('node')
        if not node:
            self.skipTest('no node')
        cut = lambda a, b: JS[JS.index(a):JS.index(b, JS.index(a))]
        code = ('const S = {noFiles: null, stall: null};\n' + cut('  const KEY_FROM = [', '  const KEY_WAIT_STAGES')
                + cut('  function trackStall(job) {', '\n  }\n') + """\n  }
const job = (busy, ...log) => ({id: 1, kind: 'upload', status: 'running', stage: 'console_connected', keyBusy: busy, log: log.map(m => ({m}))});
const out = [], see = j => { trackStall(j); out.push(!!S.stall); };
see(job(false));
see(job(true, 'Key service: rate limited by GarlicSaves (no retry time given)', "Key service: GarlicSaves' request failed, so the Save Garage relay is asked too"));
see(job(true, "Key service: Save Garage's backup key service answered in 1.2 s"));
see(job(false, 'Key service: answered in 0.8 s'));
console.log(JSON.stringify(out));""")
        r = subprocess.run([node, '-e', code], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), [True, False, True, True])


if __name__ == '__main__':
    unittest.main()
