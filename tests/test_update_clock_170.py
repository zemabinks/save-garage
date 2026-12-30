"""The automatic update check goes by the real time too (vonnysinatra, 25 Dec 2026): time.monotonic() stands still while a
Mac or a Linux computer sleeps, and Save Garage 1.68.0 said "up to date, checked 18 hours ago" with 1.69.0 out."""
import re
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'engine'))
import updater                                                                         # noqa: E402


class Layout:
    mode, why, flavour, install, build, desktop = 'notify', 'checkout', None, None, None, False

    def __init__(self, d):
        self.data = Path(d)


class Clock(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.u = updater.Updater('1.68.0', Layout(self.td.name), fetch=object())
        self.mono, self.wall = 1000.0, 1.8e9
        for name, get in (('monotonic', lambda: self.mono), ('time', lambda: self.wall)):
            p = mock.patch.object(updater.time, name, get)
            p.start()
            self.addCleanup(p.stop)

    def test_the_first_check_is_due_at_once(self):
        self.assertTrue(self.u._due(None))

    def test_awake_it_is_due_after_six_hours(self):
        last = (self.mono, self.wall)
        self.mono += updater.CHECK_EVERY - 1
        self.wall += updater.CHECK_EVERY - 1
        self.assertFalse(self.u._due(last))
        self.mono += 1
        self.assertTrue(self.u._due(last))

    def test_a_laptop_that_slept_checks_when_it_wakes(self):
        last = (self.mono, self.wall)
        self.mono += 600                        # ten minutes awake
        self.wall += 18 * 3600                  # eighteen hours on the wall
        self.assertTrue(self.u._due(last))

    def test_a_clock_set_back_is_no_reason_to_check(self):
        last = (self.mono, self.wall)
        self.wall -= 86400
        self.assertFalse(self.u._due(last))


class Loop(unittest.TestCase):
    def test_the_thread_looks_at_the_clocks_while_it_waits(self):
        """The thread wakes by itself every WAKE_EVERY and checks once six hours have gone by on the wall clock."""
        with tempfile.TemporaryDirectory() as td:
            u = updater.Updater('1.68.0', Layout(td), fetch=object())
            wall, checks, enough = [1.8e9], [], threading.Event()

            def check(manual=False):
                checks.append(manual)
                if len(checks) == 2:
                    u.auto = False
                    enough.set()
                wall[0] += 3600                 # an hour passes with every look below
            u.check = check
            with mock.patch.object(updater, 'FIRST_CHECK', 0), mock.patch.object(updater, 'WAKE_EVERY', 0.02), \
                    mock.patch.object(updater.time, 'time', lambda: wall[0]):
                u.start()
                threading.Event().wait(0.2)
                self.assertEqual(len(checks), 1, 'one check, the next is hours away')
                wall[0] += 18 * 3600
                self.assertTrue(enough.wait(5), 'it slept: the next look checks again')
            self.assertEqual(checks, [False, False])


class Page(unittest.TestCase):
    def test_opening_the_prompt_asks_again_after_a_while(self):
        js = (ROOT / 'ui/app.js').read_text(encoding='utf-8')
        self.assertRegex(js, r"if \(a === 'update-open'\) \{[^\n]*\n\s*if \(updStale\(S\.state\?\.update\)\) \{ updCheck\(b\); return; \}")
        self.assertRegex(js, r"const updStale = u => !!u && \['current', 'check_failed'\]\.includes\(updMode\(u\)\)")
        self.assertEqual(js.count("'/api/update/check'"), 1)
        self.assertIn("requestApi('/api/update/check', {})", js)


if __name__ == '__main__':
    unittest.main()
