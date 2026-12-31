# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The pool's switch where a pairing or a download waits for its transfer keys (1.70.0; k47. on Discord, 28 Dec 2026: "enable
this three options. It worked for me on the first try"). It was only on the Sign in step, under Advanced options, and on the
Send step (ui/app.js poolSkip, queueBox)."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

JS = (Path(__file__).resolve().parent.parent / 'ui' / 'app.js').read_text('utf-8')
NODE = shutil.which('node')


def cut(a, b):
    i = JS.index(a)
    return JS[i:JS.index(b, i) + len(b)]


@unittest.skipUnless(NODE, 'Node.js is not installed')
class Wait(unittest.TestCase):
    def box(self, kind, pool, prio=False, status='limited'):
        js = ("const esc = s => String(s), ago = s => s + ' s', gsLine = () => '', vipLinkHint = () => '', awakeNote = () => '', PS5_KEY_MINUTES = 8;"
              "const gsPrio = () => %s, S = {state: {pool: %s}};\n" % (json.dumps(prio), json.dumps(pool))
              + cut('  const poolSkip = p =>', "</div>` : '';\n") + cut('  const queueWho = {', '};\n') + cut('  const queueBox = job => {', '\n  };\n')
              + 'console.log(queueBox(%s));' % json.dumps({'kind': kind, 'stage': 'key_wait', 'queue': {'status': status, 'waited': 90, 'limit': None}}))
        r = subprocess.run([NODE, '-e', js], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        return r.stdout

    def test_a_pairing_and_a_download_offer_it(self):
        off = {'available': True, 'keys': False, 'crypt': False}
        for kind in ('pair', 'download'):
            for status in ('limited', 'queued'):
                self.assertEqual(self.box(kind, off, status=status).count('data-act="pool-keys"'), 1, (kind, status))

    def test_not_where_it_would_not_help(self):
        off = {'available': True, 'keys': False, 'crypt': False}
        self.assertNotIn('pool-keys', self.box('upload', off), 'a send-back: its PS5 is waiting already')
        self.assertNotIn('pool-keys', self.box('download', {**off, 'keys': True}), 'on already')
        self.assertNotIn('pool-keys', self.box('download', {**off, 'available': False}), 'a build without the pool')
        self.assertNotIn('pool-keys', self.box('download', None))
        self.assertNotIn('pool-keys', self.box('download', off, prio=True), 'Priority: no free queue to skip')

    def offer(self, code, pool, prio=False, block=False):
        js = ("const gsPrio = () => %s, S = {state: {pool: %s}}, keyBlock = () => %s;\n" % (json.dumps(prio), json.dumps(pool), json.dumps(block))
              + cut('  const poolSkip = p =>', "</div>` : '';\n") + cut('  const poolOffer = code =>', '\n') + 'console.log(poolOffer(%s));' % json.dumps(code))
        r = subprocess.run([NODE, '-e', js], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        return 'pool-keys' in r.stdout

    def test_the_card_of_a_job_without_keys(self):
        # klutchszn and x503u, 28 Dec: send after send without keys, and nothing on the card said there is another way
        off = {'available': True, 'keys': False, 'crypt': False}
        i = JS.index("? poolOffer(p.code) : ''")
        line = JS[JS.rindex('\n', 0, i):i]
        for code in ('key_rate_limited', 'key_timeout', 'key_queue_cap', 'send_keys_late', 'key_gate_cap'):
            self.assertIn("'%s'" % code, line)
            self.assertTrue(self.offer(code, off), code)
        self.assertFalse(self.offer('send_keys_late', off, block=True), "the Send step's own box has the switch already")
        self.assertTrue(self.offer('key_timeout', off, block=True))
        self.assertFalse(self.offer('key_timeout', off, prio=True))
        self.assertFalse(self.offer('key_timeout', {**off, 'keys': True}))


if __name__ == '__main__':
    unittest.main()
