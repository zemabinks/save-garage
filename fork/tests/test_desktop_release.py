"""Distribution boundaries: exact tracked-source staging, isolation, attribution and no official updates."""
from io import BytesIO
from unittest.mock import patch
import importlib.util
import json
import re
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
VERSION=re.search(r"^VERSION = '([^']+)'", (ROOT/'engine/app.py').read_text(encoding='utf-8'), re.M).group(1)+'-dev.1'
spec=importlib.util.spec_from_file_location('desktop_build',ROOT/'fork/desktop/build.py')
build=importlib.util.module_from_spec(spec); spec.loader.exec_module(build)


class DesktopDistribution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=(ROOT/'engine/app.py').read_bytes()
        cls.stage=build.stage(VERSION)

    def test_isolated_runtime_and_original_source_preserved(self):
        self.assertEqual((ROOT/'engine/app.py').read_bytes(),self.source)
        app=(self.stage/'engine/app.py').read_text(encoding='utf-8')
        self.assertIn("APP_SUPPORT / 'GarageDevBuild'",app)
        self.assertNotIn("DATA = APP_SUPPORT / 'SaveGarage'",app)
        self.assertIn('UPDATER = ManualUpdater(' + repr(VERSION) + ')',app)
        self.assertIn("RULE_TCP = 'Garage Development Build",(self.stage/'engine/winfirewall.py').read_text(encoding='utf-8'))
        self.assertNotIn('bootstrap.run(BASE)',(self.stage/'engine/main.py').read_text(encoding='utf-8'))

    def test_notices_credits_models_and_private_files(self):
        for p in ['LICENSE','NOTICE','CREDITS.md']:
            self.assertEqual((self.stage/p).read_bytes(),(ROOT/p).read_bytes())
        self.assertFalse((self.stage/'relay.token').exists())
        self.assertFalse((self.stage/'data').exists())
        self.assertFalse((self.stage/'ui/mm-hq').exists())
        self.assertFalse((self.stage/'.git').exists())
        self.assertTrue((self.stage/'engine/car_models.py').is_file())
        self.assertTrue((self.stage/'engine/editor_example.py').is_file())
        meta=json.loads((self.stage/'fork-build.json').read_text(encoding='utf-8'))
        self.assertFalse(meta['official']); self.assertEqual(meta['updates'],'manual')
        page=(self.stage/'ui/index.html').read_text(encoding='utf-8')
        self.assertNotIn(b'\r', (self.stage/'ui/index.html').read_bytes())
        self.assertIn('Garage Development Build',page)
        self.assertIn('art/development-mark.svg',page)
        self.assertIn('Based on Save Garage by NotHGM',page)
        self.assertIn('https://savegarage.dev/support',page)

    def test_upstream_change_cannot_silently_drop_packaging_overlay(self):
        with self.assertRaises(ValueError): build.change('changed upstream','missing expected declaration','replacement')
        with self.assertRaises(ValueError): build.js_function('changed upstream','renderUpdate','x')
        with self.assertRaises(ValueError): build.stage('1.56.0')

    def test_manual_runtime_never_enables_or_installs_updates(self):
        spec=importlib.util.spec_from_file_location('manual',ROOT/'fork/desktop/manual_updates.py')
        mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        manager=mod.ManualUpdater('1.56.0')
        manager.set_auto(True)
        with patch.object(mod.threading, 'Thread') as thread:
            manager.check_now(); manager.start()
            thread.assert_called_once()
        self.assertFalse(manager.public()['auto']); self.assertFalse(manager.ready())
        self.assertEqual(manager.install_now(),'no_update')
        self.assertEqual(manager.public()['notes'],'https://github.com/zemabinks/save-garage/releases')

    def test_notification_compares_fork_prereleases_numerically(self):
        spec = importlib.util.spec_from_file_location('manual', ROOT/'fork/desktop/manual_updates.py')
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        manager = mod.ManualUpdater('1.56.0-dev.9')
        tags = [{'prerelease': True, 'tag_name': 'v1.56.0-dev.10'},
                {'prerelease': True, 'tag_name': 'v1.56.0-dev.8'},
                {'prerelease': False, 'tag_name': 'v8.0.0'},
                {'prerelease': True, 'draft': True, 'tag_name': 'v2.0.0-dev.1'}]
        with patch.object(mod.urllib.request, 'urlopen', return_value=BytesIO(json.dumps(tags).encode())) as fetch:
            manager._check()
        self.assertIn('repos/zemabinks/save-garage/releases', fetch.call_args.args[0].full_url)
        self.assertEqual(manager.public()['latest'], '1.56.0-dev.10')
        self.assertFalse(manager.ready())
        self.assertEqual(manager.install_now(), 'no_update')

    def test_staged_editor_starts_and_reads_example_without_a_real_save(self):
        subprocess.run([sys.executable,str(ROOT/'fork/desktop/smoke.py'),'--source',str(self.stage/'engine/main.py'),
                        '--version',VERSION],check=True,timeout=100)
