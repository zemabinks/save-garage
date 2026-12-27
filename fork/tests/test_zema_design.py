"""Fork-only design. Keep the existing colour-vision choices and the real editor."""
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[2]
UI = ROOT / 'ui'


def clean_revision():
    if subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=no'], cwd=ROOT).strip():
        raise AssertionError('Use a clean committed candidate for compatibility evidence')
    if subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard', '--',
                                'ui', 'engine', 'vendor', 'fork/desktop/gui'], cwd=ROOT).strip():
        raise AssertionError('Untracked sources are not included in the release build')
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()


class ZemaDesign(unittest.TestCase):
    def test_opt_in_and_preview(self):
        index = (UI / 'index.html').read_text(encoding='utf-8')
        cv = (UI / 'colour-vision.js').read_text(encoding='utf-8')
        preview = (UI / 'editor-example-runtime.js').read_text(encoding='utf-8')
        self.assertIn('Zema Design', cv)
        self.assertIn('save-garage-design', cv)
        self.assertIn('save-garage-design', preview)
        self.assertLess(index.index('src="zema-design.js"'), index.index('src="app.js"'))
        self.assertNotIn('data-design=', index)
        for file in ('zema-design.js', 'zema-panels.js', 'zema-vehicle.js', 'zema-settings.js', 'zema-studio.js'):
            self.assertIn(f'src="{file}"', index)
            code = (UI / file).read_text(encoding='utf-8')
            self.assertNotRegex(code, r'\b(?:fetch|XMLHttpRequest|sendBeacon|eval|new Function)\s*\(')
            self.assertNotRegex(code, r'\b(?:location|history)\s*\.')
            self.assertNotRegex(code, r'\b(?:main|panel)\.innerHTML\s*=')
        sheets = ('zema-design.css', 'zema-panels.css', 'zema-sections.css',
                  'zema-outfit.css', 'zema-menu.css', 'zema-settings.css', 'zema-studio.css')
        for sheet in sheets:
            self.assertIn(f'href="{sheet}"', index)
        css = '\n'.join((UI / name).read_text(encoding='utf-8') for name in sheets)
        self.assertIn('prefers-reduced-motion', css)
        self.assertNotRegex(css, r'url\([\'"]?(https?:|data:)')
        for path in re.findall(r'url\(["\']?([^)"\']+)', css):
            self.assertTrue((UI / path).is_file(), path)

    def test_browser(self):
        destination = os.environ.get('FORK_SYNC_OUTPUT')
        evidence = Path(destination) / 'paired-ui.json' if destination else None
        if evidence:
            evidence.unlink(missing_ok=True)
            candidate = clean_revision()
        node = shutil.which('node')
        test = ROOT / 'fork' / 'desktop' / 'gui' / 'zema-design.cjs'
        if not node or subprocess.run([node, '-e', "require('playwright-core')"], cwd=test.parent,
                                      capture_output=True, timeout=30).returncode:
            if evidence:
                self.fail('Compatibility requires Node and the locked Playwright Core')
            self.skipTest('Playwright Core not installed')
        report = self.exercise(node, test, ROOT)
        if evidence:
            # Packaging rewrites the update handlers and replaces the engine's
            # updater. Test the actual overlay in a separate disposable profile.
            with tempfile.TemporaryDirectory() as work:
                spec = importlib.util.spec_from_file_location('paired_build', ROOT / 'fork/desktop/build.py')
                build = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(build)
                build.BUILD = Path(work)
                engine = (ROOT / 'engine/app.py').read_text(encoding='utf-8')
                version = re.search(r"^VERSION = '([^']+)'", engine, re.M).group(1) + '-dev.1'
                staged = build.stage(version)
                metadata = json.loads((staged / 'fork-build.json').read_text(encoding='utf-8'))
                self.assertEqual(metadata['sourceCommit'], candidate)
                self.assertEqual(metadata['version'], version)
                self.assertEqual(self.exercise(node, test, staged), report)
            self.assertEqual(clean_revision(), candidate)
            report.update(candidate=candidate, stagedCandidate=metadata['sourceCommit'])
            evidence.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')

    def exercise(self, node, test, source):
        with tempfile.TemporaryDirectory() as tmp:
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0))
                port = sock.getsockname()[1]
            env = dict(os.environ, SAVEGARAGE_DATA=tmp, GARAGEDEV_DATA_DIR=tmp,
                       SAVEGARAGE_NO_BROWSER='1', SAVEGARAGE_ASSET_GRANT_URL='off',
                       SAVEGARAGE_HOST='127.0.0.1', SAVEGARAGE_ALLOW='127.0.0.1/32')
            (Path(tmp) / 'config.json').write_text('{"autoUpdate": false}', encoding='utf-8')
            for key in ('SAVEGARAGE_TOKEN', 'SAVEGARAGE_DESKTOP', 'SAVEGARAGE_SHELL', 'SAVEGARAGE_DEV_PREVIEW',
                        'SAVEGARAGE_DEV_WORKER_KEY', 'SAVEGARAGE_UPDATE_TRIAL', 'SAVEGARAGE_UPDATE_CHOSEN',
                        'GITHUB_TOKEN', 'GH_TOKEN'):
                env.pop(key, None)
            app = subprocess.Popen([sys.executable, str(source / 'engine' / 'main.py'), '--port', str(port)],
                                   cwd=source, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                for _ in range(250):
                    if app.poll() is not None:
                        self.fail('Disposable engine exited')
                    try:
                        socket.create_connection(('127.0.0.1', port), timeout=.2).close()
                        break
                    except OSError:
                        time.sleep(.1)
                result = subprocess.run([node, str(test), 'http://127.0.0.1:%d/' % port], cwd=ROOT, env=env,
                                        capture_output=True, text=True, timeout=360)
                self.assertEqual(result.returncode, 0, (result.stdout + result.stderr)[-3000:])
                report = json.loads(result.stdout)
                self.assertEqual(report['status'], 'passed')
                self.assertTrue(report['sections'])
                return report
            finally:
                app.terminate()
                try:
                    app.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    app.kill()
                    app.wait()
