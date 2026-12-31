# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0 (GitHub #595): a send-back's key request keeps its place in GarlicSaves' queue while the PS5 is connected, as a
download's does. Before, the transfer code gave up after 30 s, and each new try of the PS5 was one more key job, at the
back of the queue. It must never cost more requests than before: the wait ends at once when the PS5 closes its
connection, and after 30 s, as before, when the PS5 has connected again without closing it.

A real listener and a fake key oracle on this computer; ORACLE_WAIT scaled from 30 s to 0.4 s."""
import os
import socket
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'vendor'), str(ROOT / 'tests')]
import app  # noqa: E402
import poc.dt_ppr_client as ppr  # noqa: E402
import poc.dt_source as dt  # noqa: E402

KEYS = bytes(range(40))
SHORT = 0.4


class Oracle:
    """The local key relay: takes 32 bytes, answers after `after` seconds unless its asker left; counts what it got."""

    def __init__(self, after):
        self.after, self.asked, self.left = after, 0, []
        self.sock = socket.create_server(('127.0.0.1', 0))
        self.port = self.sock.getsockname()[1]
        threading.Thread(target=self.loop, daemon=True).start()

    def loop(self):
        while True:
            try:
                c, _ = self.sock.accept()
            except OSError:
                return
            threading.Thread(target=self.one, args=(c,), daemon=True).start()

    def one(self, c):
        with c:
            c.recv(32)
            self.asked += 1
            t0 = time.monotonic()
            c.settimeout(self.after)
            try:
                if c.recv(1) == b'':
                    self.left.append(time.monotonic() - t0)
                    return
            except OSError:
                pass
            c.sendall(KEYS)


class Wait(unittest.TestCase):
    def setUp(self):
        for p in (patch.object(ppr, 'ORACLE_WAIT', SHORT), patch.dict(os.environ, {'DT_ORACLE_WAIT': '3'})):
            p.start()
            self.addCleanup(p.stop)
        self.listener = socket.create_server(('127.0.0.1', 0))
        self.addCleanup(self.listener.close)
        self.ps5 = self.connect()
        self.here, _ = self.listener.accept()
        self.addCleanup(self.here.close)

    def connect(self):
        s = socket.create_connection(self.listener.getsockname())
        self.addCleanup(s.close)
        return s

    def derive(self, after):
        self.oracle = Oracle(after)
        self.addCleanup(self.oracle.sock.close)
        dt.ACCEPTING.listener = self.listener       # as the send tool's accept loops set it
        self.addCleanup(lambda: setattr(dt.ACCEPTING, 'listener', None))
        t0 = time.monotonic()
        try:
            return dt.derive_session(self.here, '127.0.0.1', self.oracle.port, b'c' * 16, b's' * 16)
        finally:
            self.took = time.monotonic() - t0

    def test_one_request_gets_its_keys_late_while_the_ps5_waits(self):
        got = self.derive(after=SHORT * 3)
        self.assertEqual(b''.join(got), KEYS)
        self.assertEqual(self.oracle.asked, 1)

    def test_a_ps5_that_closes_ends_it_at_once(self):
        threading.Timer(0.1, self.ps5.close).start()
        with self.assertRaises(ppr.KeysAbandoned):
            self.derive(after=2.5)
        self.assertLess(self.took, 1.0)

    def test_a_ps5_that_starts_over_is_served_after_30_s_as_before(self):
        self.connect()                              # its next connection, with this one still open
        with self.assertRaises(ppr.KeysAbandoned):
            self.derive(after=2.5)
        self.assertGreaterEqual(self.took, SHORT)
        self.assertLess(self.took, SHORT + 1.3)

    def test_and_keeps_its_first_30_s(self):
        self.connect()
        self.assertEqual(b''.join(self.derive(after=SHORT / 2)), KEYS)

    def test_the_accept_loops_name_their_listener(self):
        src = Path(dt.__file__).read_text('utf-8')
        self.assertEqual(src.count('ACCEPTING.listener = listener'), 2)


class Setting(unittest.TestCase):
    def test_the_send_backs_wait(self):
        self.assertGreater(app.SEND_KEY_HOLD, app.KEY_HOLD)
        self.assertLess(app.SEND_KEY_HOLD, app.UPLOAD_STALL)
        with patch.object(app.G, 'queue_wait', 30 * 60), patch.object(app.G, 'key', 'k' * 32):
            with patch.dict(app.JOB, {'kind': 'upload', 'status': 'running'}):
                self.assertEqual(app.oracle_env(), {'DT_ORACLE_WAIT': str(app.SEND_KEY_HOLD)})
            with patch.dict(app.JOB, {'kind': 'download', 'status': 'running'}):
                self.assertEqual(app.oracle_env(), {'DT_ORACLE_WAIT': str(app.KEY_HOLD)})
        with patch.object(app.G, 'queue_wait', 0), patch.dict(app.JOB, {'kind': 'upload', 'status': 'running'}):
            self.assertEqual((app.oracle_env(), app.key_wait()), ({}, app.KEY_WAIT))     # the queue wait off: 30 s


if __name__ == '__main__':
    unittest.main()
