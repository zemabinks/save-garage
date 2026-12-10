"""Distribution boundaries: exact tracked-source staging, isolation, attribution and no official updates."""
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
        manager.set_auto(True); manager.check_now(); manager.start()
        self.assertFalse(manager.public()['auto']); self.assertFalse(manager.ready())
        self.assertEqual(manager.install_now(),'no_update')
        self.assertEqual(manager.public()['notes'],'https://github.com/zemabinks/save-garage/releases')

    def test_staged_editor_starts_and_reads_example_without_a_real_save(self):
        subprocess.run([sys.executable,str(ROOT/'fork/desktop/smoke.py'),'--source',str(self.stage/'engine/main.py'),
                        '--version',VERSION],check=True,timeout=100)
