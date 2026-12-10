"""Exercise fork synchronization against disposable local repositories, never the real remotes."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

SPEC = importlib.util.spec_from_file_location('fork_sync', Path(__file__).resolve().parents[2] / 'tools/fork_sync.py')
sync = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sync)


def git(root, *args):
    result = subprocess.run(['git', '-C', str(root), *args], text=True, capture_output=True, check=True)
    return result.stdout.strip()


class ForkSync(unittest.TestCase):
    def setUp(self):
        summary = mock.patch.dict(os.environ, {'GITHUB_STEP_SUMMARY': ''})
        summary.start()
        self.addCleanup(summary.stop)
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.up = self.root / 'upstream.git'
        self.origin = self.root / 'origin.git'
        self.seed = self.root / 'seed'
        self.work = self.root / 'work'
        for path in (self.up, self.origin):
            subprocess.run(['git', 'init', '--bare', str(path)], capture_output=True, check=True)
        subprocess.run(['git', 'init', '-b', 'main', str(self.seed)], capture_output=True, check=True)
        git(self.seed, 'config', 'user.name', 'Fixture author')
        git(self.seed, 'config', 'user.email', 'fixture@example.invalid')
        (self.seed / 'CONTRIBUTING.md').write_text('PR-PAUSE-START\nPull requests are paused.\n')
        (self.seed / 'app.txt').write_text('base\n')
        self.commit('base')
        git(self.seed, 'remote', 'add', 'upstream', str(self.up))
        git(self.seed, 'remote', 'add', 'origin', str(self.origin))
        git(self.seed, 'push', 'upstream', 'main')
        git(self.seed, 'push', 'origin', 'main')
        git(self.seed, 'switch', '-c', 'develop')
        (self.seed / 'personal.txt').write_text('keep our feature\n')
        self.commit('personal feature')
        git(self.seed, 'push', 'origin', 'develop', 'HEAD:enhanced/last-known-working')
        subprocess.run(['git', 'clone', '-b', 'develop', str(self.origin), str(self.work)], capture_output=True, check=True)
        git(self.work, 'config', 'user.name', 'Fixture integration')
        git(self.work, 'config', 'user.email', 'fixture@example.invalid')
        self.old = git(self.origin, 'rev-parse', 'develop')
        self.cwd = Path.cwd()
        os.chdir(self.work)

    def tearDown(self):
        os.chdir(self.cwd)
        self.tmp.cleanup()

    def commit(self, msg):
        git(self.seed, 'add', '.')
        git(self.seed, 'commit', '-m', msg)

    def update(self, conflict=False):
        if conflict:
            (self.seed / 'app.txt').write_text('our change\n')
            self.commit('our app edit')
            git(self.seed, 'push', 'origin', 'develop', 'HEAD:enhanced/last-known-working')
            git(self.work, 'fetch', 'origin')
            git(self.work, 'merge', '--ff-only', 'origin/develop')
            self.old = git(self.origin, 'rev-parse', 'develop')
        git(self.seed, 'switch', '--detach', 'upstream/main')
        (self.seed / ('app.txt' if conflict else 'official.txt')).write_text('official improvement\n')
        self.commit('upstream update')
        git(self.seed, 'push', 'upstream', 'HEAD:main')

    def run_sync(self, verify=lambda: None):
        result = sync.synchronize(str(self.up), verify=verify, output=self.root / 'evidence')
        return result, json.loads((self.root / 'evidence/report.json').read_text())

    def assert_enhanced_preserved(self):
        for branch in ('develop', 'enhanced/last-known-working'):
            self.assertEqual(git(self.origin, 'rev-parse', branch), self.old)

    def test_verified_upstream_integrates_without_losing_personal_feature(self):
        self.update()
        calls = []
        def verify():
            calls.append(True)
            self.assertEqual((self.work / 'personal.txt').read_text(), 'keep our feature\n')
            self.assertTrue((self.work / 'official.txt').is_file())
        result, report = self.run_sync(verify)
        self.assertEqual(result, 0)
        self.assertEqual(calls, [True])
        self.assertEqual(report['status'], 'passed')
        self.assertTrue(report['pull_requests_paused'])
        self.assertEqual(git(self.origin, 'rev-parse', 'main'), git(self.up, 'rev-parse', 'main'))
        self.assertEqual(git(self.origin, 'rev-parse', 'develop'), git(self.origin, 'rev-parse', 'enhanced/last-known-working'))

    def test_failed_checks_preserve_develop_and_last_known_working(self):
        self.update()
        def fail():
            raise AssertionError('compatibility regression')
        result, report = self.run_sync(fail)
        self.assertEqual(result, 1)
        self.assertEqual(report['status'], 'tests_failed')
        self.assert_enhanced_preserved()

    def test_conflict_preserves_develop_and_never_runs_checks(self):
        self.update(conflict=True)
        calls = []
        result, report = self.run_sync(lambda: calls.append(True))
        self.assertEqual((result, report['status']), (1, 'merge_conflict'))
        self.assertEqual(calls, [])
        self.assert_enhanced_preserved()

    def test_diverged_mirror_is_not_overwritten(self):
        git(self.seed, 'switch', 'main')
        (self.seed / 'fork-main.txt').write_text('unexpected main edit\n')
        self.commit('fork main divergence')
        git(self.seed, 'push', 'origin', 'main')
        mirror = git(self.origin, 'rev-parse', 'main')
        self.update()
        result, report = self.run_sync()
        self.assertEqual((result, report['status']), (1, 'mirror_diverged'))
        self.assertEqual(git(self.origin, 'rev-parse', 'main'), mirror)
        self.assert_enhanced_preserved()

    def test_dirty_checkout_is_preserved(self):
        (self.work / 'app.txt').write_text('uncommitted work\n')
        result, _ = self.run_sync()
        self.assertEqual(result, 1)
        self.assertEqual((self.work / 'app.txt').read_text(), 'uncommitted work\n')
        self.assert_enhanced_preserved()

    def test_guidelines_reopening_and_outdated_contribution_are_reported(self):
        git(self.seed, 'push', 'origin', 'main:feature/independent')
        git(self.seed, 'switch', '--detach', 'upstream/main')
        (self.seed / 'CONTRIBUTING.md').write_text('Contributions welcome.\n')
        self.commit('reopen contributions')
        git(self.seed, 'push', 'upstream', 'HEAD:main')
        result, report = self.run_sync()
        self.assertEqual(result, 0)
        self.assertTrue(report['contributing_changed'])
        self.assertFalse(report['pull_requests_paused'])
        self.assertEqual(report['branches_needing_update'], ['feature/independent'])

    def test_concurrent_develop_push_is_not_overwritten(self):
        self.update()
        def concurrent_update():
            git(self.seed, 'switch', 'develop')
            (self.seed / 'concurrent.txt').write_text('another session\n')
            self.commit('concurrent work')
            git(self.seed, 'push', 'origin', 'develop')
        result, report = self.run_sync(concurrent_update)
        self.assertEqual((result, report['status']), (1, 'publish_failed'))
        self.assertEqual(git(self.origin, 'rev-parse', 'enhanced/last-known-working'), self.old)
        self.assertEqual(git(self.origin, 'show', 'develop:concurrent.txt'), 'another session')


if __name__ == '__main__':
    unittest.main()
