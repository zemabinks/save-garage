"""SAVEGARAGE_LIFELINE=stdin (docs/API.md, the desktop apps): the engine ends when the app that started it is gone, which
closes the other end of the engine's standard input. Runs the real lifeline_watch in a child process; no network."""
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
PATHS = [str(ROOT / 'engine'), str(ROOT / 'vendor')]


class LifelineTests(unittest.TestCase):
    def start(self, code):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
        env.pop('SAVEGARAGE_DESKTOP', None)
        return subprocess.Popen([sys.executable, '-c', 'import sys; sys.path[:0] = %r; ' % PATHS + code],
                                stdin=subprocess.PIPE, env=env)

    def test_ends_when_the_app_closes_the_pipe(self):
        p = self.start('import app; app.lifeline_watch()')
        try:
            with self.assertRaises(subprocess.TimeoutExpired):
                p.wait(timeout=2)               # running while the app holds the pipe
            p.stdin.close()                     # the app is gone
            self.assertEqual(p.wait(timeout=20), 0)
        finally:
            if p.poll() is None:
                p.kill()

    def test_what_the_app_writes_is_ignored(self):
        p = self.start('import app; app.lifeline_watch()')
        try:
            p.stdin.write(b'anything\n')
            p.stdin.flush()
            with self.assertRaises(subprocess.TimeoutExpired):
                p.wait(timeout=1)
            p.stdin.close()
            self.assertEqual(p.wait(timeout=20), 0)
        finally:
            if p.poll() is None:
                p.kill()

    @unittest.skipUnless(sys.platform == 'win32', 'Windows synchronous pipe inheritance')
    def test_helper_can_start_while_desktop_keeps_the_pipe_open(self):
        # The launcher must stay alive until the helper finishes. communicate()
        # would close stdin first and conceal the deadlock.
        p = self.start("""
import app, subprocess, threading, time
threading.Thread(target=app.lifeline_watch, daemon=True).start()
time.sleep(0.5)
r = subprocess.run([sys.executable, '-c', 'print(42)'], capture_output=True,
                   timeout=8, creationflags=app.NOWIN, check=True)
if r.stdout.strip() != b'42':
    sys.exit(1)
""")
        try:
            self.assertEqual(p.wait(timeout=20), 0)
        finally:
            p.stdin.close()
            if p.poll() is None:
                p.kill()
                p.wait()

    def test_main_picks_the_lifeline_over_the_idle_exit(self):
        import inspect
        sys.path[:0] = PATHS
        import app
        src = inspect.getsource(app.main)
        self.assertIn("SAVEGARAGE_LIFELINE", src)
        self.assertLess(src.index('lifeline_watch'), src.index('idle_watch'))


if __name__ == '__main__':
    unittest.main()
