# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0 (GitHub #705): an account with GarlicSaves Priority keeps to GarlicSaves (test_priobackup_162), except when its
jobs get no answer there at all for FailoverGarlic.PRIO_SILENT seconds: then the backup service takes the job too. A busy,
slow, limiting or closed GarlicSaves still never sends such an account to the backup."""
import math
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'engine')]
import test_freewait_1594 as fw  # noqa: E402  (imports app with the test data folder)
import garlic  # noqa: E402


def cut():
    return garlic.NetworkError('network: curl: (92) HTTP/2 stream 1 was not closed cleanly', exit=92)


class Silent(fw.FreeQueue):
    """GarlicSaves whose job requests get no answer until `opens`; `every`: each such request gets this answer instead when
    its number is a multiple of `every`."""

    def __init__(self, opens=math.inf, every=None, answer=503):
        super().__init__(opens, answer=answer)
        self.every = every

    def stats(self):
        return {'ok': True, 'closed': False, 'cooldown': False, 'reopenIn': None, 'freeQueued': 0, 'workers': 27, 'age': 0}

    def __call__(self, args, **kw):
        if args[:2] == ['-X', 'POST'] and self.closed() and not (self.every and (len(self.posts) + 1) % self.every == 0):
            self.posts.append(time.monotonic() - self.t0)
            raise cut()
        return super().__call__(args, **kw)


class IdleBackup(fw.BusyBackup):
    def status(self):
        return 'idle'


class PrioritySilence(fw.gd.Folder):
    router = fw.FreeWaitRace.router
    run_encrypt = fw.FreeWaitRace.run_encrypt
    phases = fw.FreeWaitRace.phases

    def setUp(self):
        fw.gd.Folder.setUp(self)
        self.events, self.seen = [], []

    def garlic(self, gs, wait=5.0):
        g = fw.FreeWaitRace.garlic(self, gs, wait)
        g.priority = lambda: True               # as app.py sets it: the job is sent again while nothing answers (1.69.0)
        g.DOWN_WAITS = (0.02,)
        return g

    def prio(self, gs, backup, silent, wait=5.0):
        r = self.router(self.garlic(gs, wait), backup, gs.stats, priority=lambda: True)
        r.PRIO_SILENT = silent
        return r

    def test_no_answer_at_all_brings_the_backup_in(self):
        gs, backup = Silent(), IdleBackup(frees=0)
        r = self.prio(gs, backup, 0.4)
        self.assertEqual(self.run_encrypt(r), fw.gd.B_IMAGE)
        self.assertEqual(len(backup.calls), 1)
        self.assertGreaterEqual(backup.calls[0], 0.4)           # not on the first dropped connections
        self.assertGreater(len(gs.posts), garlic.DOWN_TRIES)
        why = next(str(e) for p, e in self.events if p == 'start')
        self.assertIn('no answer at all from GarlicSaves', why)
        self.assertTrue(any('GarlicSaves Priority' in n and 'no answer at all' in n for n in self.notes), self.notes)

    def test_garlicsaves_back_before_that_does_the_job_alone(self):
        gs, backup = Silent(opens=0.2), IdleBackup(frees=0)
        self.assertEqual(self.run_encrypt(self.prio(gs, backup, 0.8)), fw.IMAGE)
        self.assertEqual((backup.calls, self.events), ([], []))

    def test_any_answer_starts_the_count_again(self):
        gs, backup = Silent(every=3), IdleBackup(frees=0)       # two cut connections, then a 503, and so on
        r = self.prio(gs, backup, 0.15, wait=1.0)
        r.primary.DOWN_WAITS = (0.05,)
        # Advance by the requested backoff only. A stalled worker can otherwise
        # turn two 50 ms retries into a real 150 ms silence before the 503.
        with patch.object(garlic, 'time', wraps=time) as clock:
            clock.monotonic.return_value = time.monotonic()

            def pause(seconds, stop=None):
                r.primary._stopped(stop)
                clock.monotonic.return_value += seconds

            with patch.object(r.primary, '_pause', pause):
                for _ in range(3):
                    before = len(gs.posts)
                    with self.assertRaises(garlic.GarlicError):
                        self.run_encrypt(r)
                    self.assertGreaterEqual(len(gs.posts) - before, 6)
                    self.assertIsNone(r._silent)
        self.assertEqual(backup.calls, [])

    def test_a_limit_never_brings_the_backup_in(self):
        with patch.object(garlic, 'RATE_WINDOW', 0.1):
            gs, backup = fw.FreeQueue(opens=math.inf, answer=429), IdleBackup(frees=0)
            r = self.prio(gs, backup, 0.05, wait=0.8)
            with self.assertRaises(garlic.RateLimited):
                self.run_encrypt(r)
        self.assertEqual(backup.calls, [])

    def test_the_count_goes_on_with_try_again(self):
        # the queue wait is off, so each job ends after DOWN_TRIES tries; the silence is counted over all of them
        gs, backup = Silent(), IdleBackup(frees=0)
        r = self.prio(gs, backup, 0.3, wait=0)
        with self.assertRaises(garlic.NetworkError):
            self.run_encrypt(r)
        self.assertEqual(backup.calls, [])
        time.sleep(0.3)
        self.assertEqual(self.run_encrypt(r), fw.gd.B_IMAGE)
        r.PRIO_GAP = 0.05                       # long ago: it counts from the start again
        backup.calls.clear()
        time.sleep(0.1)
        with self.assertRaises(garlic.NetworkError):
            self.run_encrypt(r)
        self.assertEqual(backup.calls, [])

    def test_only_a_missing_answer_counts(self):
        r = garlic.FailoverGarlic(None, None, priority=lambda: True)
        r.PRIO_SILENT = 0
        r._heard(cut())
        self.assertFalse(r._garlic_only(cut()))
        for e in (None, garlic.RateLimited(429), garlic.Unavailable(503), garlic.JobTimedOut('x')):
            self.assertTrue(r._garlic_only(e), e)
        r._heard(garlic.Unavailable(503))
        self.assertTrue(r._garlic_only(cut()))
        r._heard(garlic.Redirected(302, 'hotel.example'))       # a sign-in page of a network is no sign of GarlicSaves
        self.assertTrue(r._garlic_only(cut()))


if __name__ == '__main__':
    unittest.main()
