"""Optional Car Editor assets: integrity, bounded imports and isolation from save data."""
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest import mock
import zipfile
import hashlib
import errno
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import car_models
import mmhq


def glb(label):
    asset = json.dumps({'asset': {'version': '2.0', 'generator': label}, 'scenes': [{'nodes': []}], 'scene': 0}).encode()
    asset += b' ' * (-len(asset) % 4)
    return struct.pack('<4sIII4s', b'glTF', 2, 20 + len(asset), len(asset), b'JSON') + asset


def pack(path, prefix='models/'):
    files = {
        'blista.glb': glb('synthetic-model'),
        'blista.opts.json': json.dumps({'categories': [{'id': 42, 'group': 'wheels.fitment.rim_offset', 'label': 'Rim offset', 'options': [123]}]}).encode(),
        'blista_parts.opts.json': json.dumps({'labels': {'123': 'Offset +0.01'}, 'categoryNames': {'42': 'Rim offset'}, 'partGeometry': {'42': {'123': {'effects': {'wheels': {'rimOffset': 0.01}}}}}}).encode(),
        'rim_example.glb': glb('synthetic-rim'),
        'tyre_example.glb': glb('synthetic-tyre'),
        'paint.webp': b'synthetic-texture',
    }
    with zipfile.ZipFile(path, 'w') as archive:
        for name, value in files.items():
            archive.writestr(prefix + name, value)
        archive.writestr('../../outside.txt', 'never extract arbitrary members')
    return files


class ModelSetup(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'data'
        self.root.mkdir()
        self.zip = self.root.parent / 'models.zip'
        self.files = pack(self.zip)
        mmhq.CANCEL.clear()
        with mmhq.LOCK:
            mmhq.JOB.update(state='idle', stage='', done=0, total=0, error='', result=None)
        with car_models.LOCK:
            car_models.DOWNLOAD.update(state='idle', stage='', done=0, error='')
        car_models.CANCEL.clear()


class ModelImport(ModelSetup):
    def test_import_builds_real_fitment_index_in_runtime_storage_only(self):
        saved = self.root / 'save.jsav'
        saved.write_bytes(b'private save sentinel')
        store = car_models.store(self.root)
        mmhq._run(str(self.zip), store)
        self.assertEqual(mmhq.status(store)['state'], 'done')
        index = json.loads((store / 'mm-hq/index.json').read_text())
        self.assertEqual(index['cars'], {'%08x' % mmhq.joaat('blista'): 'blista'})
        self.assertEqual(index['fitment']['rim_offset']['cat'], 42)
        self.assertEqual(index['fitWords']['123'][2], 'rim_offset')
        self.assertEqual(index['files'], sorted(self.files))
        self.assertEqual(saved.read_bytes(), b'private save sentinel')
        self.assertFalse((self.root / 'outside.txt').exists())
        self.assertEqual((store / 'mm-hq/blista.glb').read_bytes(), self.files['blista.glb'])

    def test_legacy_library_gains_matching_indexes_without_replacing_installed_files(self):
        store = car_models.store(self.root)
        mmhq._run(str(self.zip), store)
        folder = store / 'mm-hq'
        legacy = json.loads((folder / 'index.json').read_bytes())
        legacy.pop('studioIndex')
        legacy.pop('kitRide')
        legacy['paint'] = {'custom': {'p': '112233'}}
        legacy_bytes = json.dumps(legacy).encode()
        (folder / 'index.json').write_bytes(legacy_bytes)
        (folder / 'search.json').unlink()
        manifest = (folder / '.installation.json').read_bytes()
        new = mmhq.studio_index(self.root, folder, 'index.json')
        with mock.patch.object(mmhq, 'build_index', side_effect=AssertionError('rebuilt unchanged library')):
            search = mmhq.studio_index(self.root, folder, 'search.json')
        self.assertNotEqual(new.parent, folder)
        self.assertEqual(new.parent, search.parent)
        index, catalog = json.loads(new.read_bytes()), json.loads(search.read_bytes())
        self.assertEqual(index['cars'], legacy['cars'])
        self.assertEqual(index['files'], legacy['files'])
        self.assertEqual(index['paint'], legacy['paint'])
        self.assertEqual(catalog['cars'], list(legacy['cars']))
        self.assertEqual(catalog['words'], [[123, 0, 'Offset +0.01', 1]])
        self.assertEqual(catalog['has'], [[0]])
        self.assertEqual((folder / 'index.json').read_bytes(), legacy_bytes)
        self.assertEqual((folder / '.installation.json').read_bytes(), manifest)
        self.assertFalse((folder / 'search.json').exists())

    def test_optional_print_pack_extends_committed_library_and_regenerates_search(self):
        store = car_models.store(self.root)
        mmhq._run(str(self.zip), store)
        delta = self.root / 'print-files.zip'
        with zipfile.ZipFile(delta, 'w') as archive:
            archive.writestr('tyremask_example.png', b'print image fixture')
            archive.writestr('tyredecals.json', '{"options":{}}')
            archive.writestr('search.json', '{"stale":true}')
        mmhq._run(str(delta), store)
        self.assertEqual(mmhq.status(store)['state'], 'done')
        self.assertTrue(mmhq.installed(store, deep=True))
        folder = store / 'mm-hq'
        index = json.loads((folder / 'index.json').read_bytes())
        self.assertEqual(set(index['files']), set(self.files) | {'tyremask_example.png', 'tyredecals.json'})
        self.assertEqual((folder / 'blista.glb').read_bytes(), self.files['blista.glb'])
        search = json.loads((folder / 'search.json').read_bytes())
        self.assertEqual(search['words'], [[123, 0, 'Offset +0.01', 1]])
        # A truncated index is detected at the same deep verification gate as modified payload files.
        (folder / 'search.json').write_bytes(b'{}')
        self.assertIsNone(mmhq.installed(store, deep=True))

    def test_archive_paths_are_flattened_without_traversal(self):
        pack(self.zip, '../../../escape/')
        mmhq._run(str(self.zip), self.root / 'store')
        self.assertEqual(mmhq.status(self.root / 'store')['state'], 'done')
        self.assertTrue((self.root / 'store/mm-hq/blista.glb').is_file())
        self.assertFalse((self.root / 'escape').exists())

    def test_archive_budget_is_checked_before_extracting(self):
        with mock.patch.object(mmhq, 'MAX_TOTAL', 10):
            with self.assertRaisesRegex(mmhq.ImportError_, 'too_large'):
                mmhq.find(str(self.zip))
        self.assertFalse((self.root / 'store/mm-hq').exists())

    def test_bad_zip_does_not_change_existing_models(self):
        store = self.root / 'store'
        (store / 'mm-hq').mkdir(parents=True)
        (store / 'mm-hq/blista.glb').write_bytes(b'existing')
        self.zip.write_bytes(b'not a zip')
        mmhq._run(str(self.zip), store)
        self.assertEqual(mmhq.status(store)['error'], 'bad_zip')
        self.assertEqual((store / 'mm-hq/blista.glb').read_bytes(), b'existing')

    def test_corrupt_member_preserves_existing_file_and_cleans_partial(self):
        store = self.root / 'store'
        (store / 'mm-hq').mkdir(parents=True)
        (store / 'mm-hq/blista.glb').write_bytes(b'existing')
        raw = self.zip.read_bytes().replace(b'glTF', b'badF', 1)
        self.assertNotEqual(raw, self.zip.read_bytes())
        self.zip.write_bytes(raw)
        mmhq._run(str(self.zip), store)
        self.assertEqual(mmhq.status(store)['error'], 'bad_zip')
        self.assertEqual((store / 'mm-hq/blista.glb').read_bytes(), b'existing')
        self.assertEqual(list((store / 'mm-hq').glob('*.part')), [])

    def test_invalid_glb_in_valid_archive_keeps_working_library(self):
        store = car_models.store(self.root)
        mmhq._run(str(self.zip), store)
        active = store / 'mm-hq'
        before = {p.name: p.read_bytes() for p in active.iterdir()}
        body = self.files['blista.glb']
        for name, payload in [('blista.glb', b'bad!'), ('blista.glb', b'nope' + body[4:]),
                              ('blista.glb', body[:-4]), ('rim_example.glb', b''),
                              ('tyre_example.glb', body[:12] + struct.pack('<I', len(body)) + body[16:]),
                              ('blista.glb', body[:16] + b'BIN ' + body[20:])]:
            with self.subTest(name=name, length=len(payload)):
                with zipfile.ZipFile(self.zip, 'w') as archive:
                    for part, value in self.files.items():
                        archive.writestr('models/' + part, payload if name == part else value)
                with zipfile.ZipFile(self.zip) as archive:
                    self.assertIsNone(archive.testzip())
                mmhq._run(str(self.zip), store)
                self.assertEqual(mmhq.status(store)['error'], 'incomplete')
                self.assertTrue(mmhq.installed(store, deep=True))
                self.assertEqual(before, {p.name: p.read_bytes() for p in active.iterdir()})
                self.assertFalse((store / '.models-next').exists())
                self.assertFalse((store / '.model-install.json').exists())

    def test_import_cancellation_preserves_existing_models(self):
        store = self.root / 'store'
        (store / 'mm-hq').mkdir(parents=True)
        (store / 'mm-hq/blista.glb').write_bytes(b'existing')
        mmhq.cancel()
        mmhq._run(str(self.zip), store)
        self.assertEqual(mmhq.status(store)['error'], 'cancelled')
        self.assertEqual((store / 'mm-hq/blista.glb').read_bytes(), b'existing')

    def test_insufficient_space_refuses_import_before_writes(self):
        with mock.patch.object(mmhq.shutil, 'disk_usage', return_value=mock.Mock(free=0)):
            mmhq._run(str(self.zip), self.root / 'store')
        self.assertEqual(mmhq.status(self.root / 'store')['error'], 'disk_space')
        self.assertFalse((self.root / 'store/mm-hq/blista.glb').exists())

    def test_public_status_does_not_disclose_picked_path(self):
        mmhq.JOB['source'] = '/private/player/model-folder'
        self.assertNotIn('source', car_models.status(self.root))

    def test_default_archive_requires_the_verified_download(self):
        content = self.zip.read_bytes()
        meta = {**car_models.PACK, 'cars': 1, 'files': len(self.files), 'bytes': len(content),
                'sha256': hashlib.sha256(content).hexdigest(), 'fitment': {'rim_offset': 1}, 'indexCounts': {}}
        target = car_models.store(self.root)
        archive = target / 'cache' / meta['name']
        archive.parent.mkdir(parents=True)
        with mock.patch.object(car_models, 'PACK', meta):
            archive.write_bytes(content + b'changed')
            car_models._install(archive, self.root)
            self.assertEqual(mmhq.job_status()['error'], 'cant_read')
            self.assertFalse((target / 'mm-hq').exists())
            archive.write_bytes(content)
            car_models._install(archive, self.root)
            self.assertEqual(mmhq.installed(target, deep=True)['packSha256'], meta['sha256'])
            with self.assertRaisesRegex(mmhq.ImportError_, 'cant_read'):
                car_models.start_import(str(self.root), self.root)

    def test_busy_download_does_not_start_a_second_import(self):
        car_models.DOWNLOAD['state'] = 'running'
        with mock.patch.object(mmhq, 'start') as start:
            with self.assertRaisesRegex(mmhq.ImportError_, 'busy'):
                car_models.start_import(str(self.zip), self.root)
            start.assert_not_called()


    def test_interrupted_extraction_and_indexing_keep_committed_models(self):
        import subprocess
        store = car_models.store(self.root)
        mmhq._run(str(self.zip), store)
        original = (store / 'mm-hq/.installation.json').read_bytes()
        for phase in ('_unzip', 'build_index'):
            with self.subTest(phase=phase):
                code = """import os, sys
sys.path.insert(0,sys.argv[1])
import car_models, mmhq
setattr(mmhq,sys.argv[2],lambda *args,**kwargs: os._exit(37))
car_models._install(sys.argv[3],sys.argv[4])
"""
                result = subprocess.run([sys.executable, '-c', code, str(Path(mmhq.__file__).parent),
                                         phase, str(self.zip), str(self.root)])
                self.assertEqual(result.returncode, 37)
                self.assertTrue((store / '.model-install.json').is_file())
                car_models.recover_on_start(self.root)
                self.assertFalse((store / '.models-next').exists())
                self.assertEqual((store / 'mm-hq/.installation.json').read_bytes(), original)
                self.assertTrue(mmhq.installed(store, deep=True))

    def test_restart_between_publication_renames_restores_previous_installation(self):
        store = car_models.store(self.root)
        mmhq._run(str(self.zip), store)
        (store / 'mm-hq').rename(store / '.models-previous')
        (store / '.models-next').mkdir()
        (store / '.model-install.json').write_text('{"phase":"prepared"}')
        car_models.recover_on_start(self.root)
        self.assertTrue(mmhq.installed(store, deep=True))
        self.assertFalse((store / '.models-previous').exists())

    def test_index_failure_is_reported_at_the_right_stage(self):
        store = car_models.store(self.root)
        mmhq._run(str(self.zip), store)
        with mock.patch.object(mmhq, 'build_index', side_effect=RuntimeError('private path')):
            car_models._install(self.zip, self.root)
        self.assertEqual(car_models.diagnostics(self.root)['installationStage'], 'index')
        self.assertEqual(car_models.diagnostics(self.root)['error'], 'index_failed')
        self.assertTrue(mmhq.installed(store, deep=True))

    def test_modified_index_or_missing_payload_is_never_ready(self):
        store = car_models.store(self.root)
        mmhq._run(str(self.zip), store)
        (store / 'mm-hq/blista.glb').unlink()
        self.assertFalse(car_models.status(self.root)['ready'])
        with self.assertRaisesRegex(mmhq.ImportError_, 'incomplete'):
            mmhq._inventory(store / 'mm-hq')

    def test_status_checks_each_installed_file_once_and_rechecks_after_changes(self):
        store = car_models.store(self.root)
        mmhq._run(str(self.zip), store)
        model = store / 'mm-hq/blista.glb'
        stat = mmhq.os.stat
        seen = []

        def count(path, *args, **kwargs):
            if path == model or path == str(model):
                seen.append(path)
            return stat(path, *args, **kwargs)

        with mock.patch.object(mmhq.os, 'stat', count):
            result = car_models.status(self.root)
        self.assertTrue(result['ready'])
        self.assertEqual(result['have'], {'cars': 1, 'files': len(self.files)})
        self.assertEqual(len(seen), 1)
        model.write_bytes(b'short')
        self.assertFalse(car_models.status(self.root)['ready'])
        model.write_bytes(b'x' * len(self.files['blista.glb']))
        self.assertIsNone(mmhq.installed(store, deep=True))

    def test_progress_does_not_scan_the_previous_library(self):
        store = car_models.store(self.root)
        mmhq._run(str(self.zip), store)
        with mock.patch.dict(car_models.DOWNLOAD, state='running', stage='download'), \
                mock.patch.object(mmhq, '_load', side_effect=AssertionError('unexpected library scan')):
            result = car_models.status(self.root)
            self.assertEqual(result['state'], 'running')
            self.assertFalse(result['ready'])

    def test_symlink_cannot_replace_a_model_in_a_current_or_legacy_library(self):
        store = car_models.store(self.root)
        mmhq._run(str(self.zip), store)
        model = store / 'mm-hq/blista.glb'
        other = self.root / 'same-size.glb'
        model.rename(other)
        try:
            model.symlink_to(other)
        except OSError:
            self.skipTest('Creating symlinks requires permission on this system')
        self.assertFalse(car_models.status(self.root)['ready'])
        (model.parent / '.installation.json').unlink()
        self.assertEqual(car_models.status(self.root)['have']['cars'], 0)


class Download(ModelSetup):
    def test_rainbox_is_the_automatic_source_for_the_updated_archive(self):
        pack = car_models.PACK
        self.assertEqual([pack['url'], *pack['mirrors']],
                         [f"https://nanopineo2.tail7976e9.ts.net:8443/mm-hq-ad5e2df63033/mm-hq.zip?sha256={pack['sha256']}"])
        self.assertRegex(pack['manualUrl'], r'^https://mega\.nz/file/jGZFVCTD#[A-Za-z0-9_-]{43}$')
        self.assertEqual((pack['bytes'], pack['expanded'], pack['cars'], pack['files']),
                         (3600454858, 6399659933, 184, 13553))

    def test_previous_verified_library_remains_ready_with_an_update_available(self):
        previous = {'packSha256': 'f892a1634a506e3b2e257eae5819a790651b080f59f1f53773795ae45f2a1ee3',
                    'cars': 184, 'files': 13521}
        with mock.patch.object(mmhq, 'installed', return_value=previous):
            status = car_models.status(self.root)
        self.assertTrue(status['ready'])
        self.assertEqual(status['packState'], 'update')
        self.assertEqual(status['have'], {'cars': 184, 'files': 13521})

    def test_manual_zip_is_a_full_replacement_only_when_its_bytes_match_the_pin(self):
        store = car_models.store(self.root)
        old_zip = self.root / 'old.zip'
        pack(old_zip)
        with zipfile.ZipFile(old_zip, 'a') as archive:
            archive.writestr('models/retired.webp', b'previous model asset')
        mmhq._run(str(old_zip), store)
        content = self.zip.read_bytes()
        metadata = {**car_models.PACK, 'cars': 1, 'files': len(self.files), 'bytes': len(content),
                    'sha256': hashlib.sha256(content).hexdigest(), 'fitment': {'rim_offset': 1}, 'indexCounts': {}}
        impostor = self.zip.parent / metadata['name']
        with zipfile.ZipFile(self.zip) as source, zipfile.ZipFile(impostor, 'w') as dest:
            for entry in source.infolist():
                data = source.read(entry)
                dest.writestr(entry, data.upper() if entry.filename.endswith('paint.webp') else data)
        self.assertEqual(impostor.stat().st_size, len(content))
        self.assertNotEqual(hashlib.sha256(impostor.read_bytes()).hexdigest(), metadata['sha256'])
        stages = []
        verify = car_models.model_download.matches_archive
        def observe(stream, pack, stop, tick):
            def progress(stage, done, total):
                tick(stage, done, total)
                stages.append((mmhq.JOB['stage'], done, total))
            return verify(stream, pack, stop, progress)
        with mock.patch.object(car_models, 'PACK', metadata), \
                mock.patch.object(car_models.model_download, 'matches_archive', side_effect=observe):
            car_models._install(impostor, self.root)
            self.assertTrue((store / 'mm-hq/retired.webp').is_file())
            self.assertIsNone(mmhq.installed(store, deep=True)['packSha256'])
            self.assertEqual(car_models.status(self.root)['packState'], 'local')
            self.assertEqual((store / 'mm-hq/paint.webp').read_bytes(), self.files['paint.webp'].upper())
            stages.clear()
            car_models._install(self.zip, self.root)  # genuine bytes, unrelated filename
            self.assertIn(('verify', len(content), len(content)), stages)
            self.assertFalse((store / 'mm-hq/retired.webp').exists())
            self.assertEqual((store / 'mm-hq/paint.webp').read_bytes(), self.files['paint.webp'])
            self.assertEqual(mmhq.installed(store, deep=True)['packSha256'], metadata['sha256'])
            self.assertEqual(car_models.status(self.root)['packState'], 'current')
            self.assertTrue(car_models.diagnostics(self.root)['checksumPassed'])

    def test_pinned_replacement_removes_retired_assets_only_after_a_complete_import(self):
        store = car_models.store(self.root)
        old_zip = self.root / 'old.zip'
        pack(old_zip)
        with zipfile.ZipFile(old_zip, 'a') as archive:
            archive.writestr('models/retired.webp', b'old asset')
            archive.writestr('models/index.json', json.dumps({'paint': {'retired': {}}, 'colours': ['old']}))
        mmhq._run(str(old_zip), store)
        folder = store / 'mm-hq'
        manifest = (folder / '.installation.json').read_bytes()
        with zipfile.ZipFile(self.zip, 'a') as archive:
            archive.writestr('models/current.png', b'new asset')
            archive.writestr('models/index.json', json.dumps({'paint': {'blista': {'p': 'aabbcc'}}, 'colours': [{'name': 'current', 'srgb': 'aabbcc'}]}))
        metadata = {'cars': 1, 'files': len(self.files) + 1, 'sha256': hashlib.sha256(self.zip.read_bytes()).hexdigest()}
        mmhq._run(str(self.zip), store, {**metadata, 'fitment': {'missing_category': 1}})
        self.assertEqual(mmhq.status(store)['error'], 'incomplete')
        self.assertEqual((folder / '.installation.json').read_bytes(), manifest)
        self.assertEqual((folder / 'retired.webp').read_bytes(), b'old asset')
        mmhq._run(str(self.zip), store, metadata)
        index = json.loads((folder / 'index.json').read_bytes())
        self.assertEqual(set(index['files']), set(self.files) | {'current.png'})
        self.assertFalse((folder / 'retired.webp').exists())
        self.assertEqual(index['paint'], {'blista': {'p': 'aabbcc'}})
        self.assertEqual(index['colours'], [{'name': 'current', 'srgb': 'aabbcc'}])
        self.assertEqual(mmhq.installed(store, deep=True)['packSha256'], metadata['sha256'])

    def test_existing_current_library_can_be_checked_and_activated_on_a_nearly_full_drive(self):
        volume = self.root / 'drive'
        target = volume / car_models.LIBRARY
        target.mkdir(parents=True)
        (target / car_models.MARKER).touch()
        content = self.zip.read_bytes()
        metadata = {**car_models.PACK, 'cars': 1, 'files': len(self.files), 'bytes': len(content),
                    'expanded': 4096, 'sha256': hashlib.sha256(content).hexdigest(),
                    'fitment': {'rim_offset': 1}, 'indexCounts': {}}
        old = car_models.store(self.root)
        mmhq._run(str(self.zip), old)
        mmhq._run(str(self.zip), target, known_pack=metadata)
        with mock.patch.object(car_models, 'PACK', metadata), \
                mock.patch.object(car_models.shutil, 'disk_usage', return_value=mock.Mock(free=1024)), \
                mock.patch.object(car_models.model_download.CurlTransport, 'request') as fetch:
            choice = car_models.locations(self.root, str(volume))
            self.assertTrue(Path(choice['target']).samefile(target))
            self.assertEqual(choice['freeBytes'], 1024)
            self.assertEqual(choice['requiredBytes'], 0)
            with car_models._acquire(self.root, str(volume)) as held:
                self.assertTrue(car_models.store(self.root, active=True).samefile(old))
                car_models._download(self.root, setup_lock=held.pop_all())
            self.assertTrue(car_models.store(self.root, active=True).samefile(target))
            self.assertTrue(car_models.diagnostics(self.root)['reusedModels'])
            self.assertTrue(mmhq.installed(target, deep=True))
            self.assertFalse((target / 'cache' / metadata['name']).exists())

            # A matching size passes the initial estimate. The full check catches damaged contents.
            model = target / 'mm-hq' / 'blista.glb'
            model.write_bytes(b'!' * model.stat().st_size)
            car_models._download(self.root)
            report = car_models.diagnostics(self.root)
            self.assertEqual(report['error'], 'disk_space')
            self.assertGreater(report['storage']['requiredBytes'], metadata['expanded'])
            self.assertFalse(report['storage']['enough'])
            self.assertEqual(model.read_bytes(), b'!' * len(self.files['blista.glb']))
            fetch.assert_not_called()

    def test_upgrading_a_legacy_library_preserves_the_active_folder_until_verification(self):
        old = car_models.store(self.root)
        old_sha = hashlib.sha256(self.zip.read_bytes()).hexdigest()
        mmhq._run(str(self.zip), old, {'sha256': old_sha, 'cars': 1, 'files': len(self.files)})
        manifest = old / 'mm-hq' / '.installation.json'
        original = manifest.read_bytes()
        presets = self.root / 'studio-presets.json'
        presets.write_bytes(b'presets sentinel')
        with zipfile.ZipFile(self.zip, 'a') as archive:
            archive.writestr('models/print_example.png', b'new print')
        content = self.zip.read_bytes()
        metadata = {**car_models.PACK, 'cars': 1, 'files': len(self.files) + 1,
                    'bytes': len(content), 'expanded': 4096, 'sha256': hashlib.sha256(content).hexdigest(),
                    'fitment': {'rim_offset': 1}, 'indexCounts': {}}
        volume = self.root / 'selected drive'
        volume.mkdir()
        with mock.patch.object(car_models, 'PACK', metadata):
            self.assertEqual(car_models.status(self.root)['packState'], 'update')
            manifest.unlink()  # early installations had only an index and model files
            self.assertEqual(car_models.status(self.root)['packState'], 'update')
            manifest.write_bytes(original)
            choice = car_models.locations(self.root, str(volume))
            self.assertEqual(choice['requiredBytes'], 4096 + len(content) + (256 << 20))
            chosen = Path(choice['target'])
            with car_models._acquire(self.root, str(volume)) as lock:
                self.assertEqual(car_models.store(self.root, active=True), old)
                with mock.patch.object(car_models.model_download, 'download',
                                       side_effect=car_models.model_download.DownloadError('download_timeout')):
                    car_models._download(self.root, setup_lock=lock.pop_all())
            failed = car_models.status(self.root)
            self.assertEqual(failed['error'], 'download_timeout')
            self.assertEqual(failed['packState'], 'update')
            self.assertEqual(car_models.store(self.root, active=True), old)
            self.assertEqual(car_models.locations(self.root)['path'], str(chosen))
            cache = chosen / 'cache'
            cache.mkdir(exist_ok=True)
            (cache / metadata['name']).write_bytes(content)
            self.assertEqual(car_models.locations(self.root)['requiredBytes'], 4096 + (256 << 20))
            activate = car_models._activate
            def finish(data):
                self.assertEqual(car_models.status(data)['state'], 'running')
                self.assertEqual(car_models.store(data, active=True), old)
                activate(data)
            with mock.patch.object(car_models, '_activate', side_effect=finish), \
                    mock.patch.object(car_models.model_download.CurlTransport, 'request', side_effect=AssertionError('unexpected network')):
                car_models._download(self.root)
            status = car_models.status(self.root)
            self.assertEqual(status['packState'], 'current')
            self.assertEqual(status['have'], {'cars': 1, 'files': len(self.files) + 1})
            self.assertEqual(car_models.store(self.root, active=True), chosen)
            self.assertEqual(mmhq.installed(chosen, deep=True)['packSha256'], metadata['sha256'])
            self.assertEqual((chosen / 'mm-hq' / 'print_example.png').read_bytes(), b'new print')
            self.assertEqual(manifest.read_bytes(), original)
            self.assertEqual(mmhq.installed(old, deep=True)['packSha256'], old_sha)
            self.assertEqual(presets.read_bytes(), b'presets sentinel')

    def test_transport_failure_settles_and_diagnostics_do_not_include_raw_errors(self):
        import model_download
        with mock.patch.object(model_download, 'download', side_effect=model_download.DownloadError('download_tls', transport='curl_60')):
            car_models._download(self.root)
        self.assertEqual(car_models.DOWNLOAD['error'], 'download_tls')
        report = car_models.diagnostics(self.root)
        self.assertEqual(report['network'], 'curl_60')
        self.assertNotIn(str(self.root), json.dumps(report))

    def test_storage_errors_are_distinct(self):
        with mock.patch.object(car_models, '_space', side_effect=PermissionError(errno.EACCES, 'private path')):
            car_models._download(self.root)
        self.assertEqual(car_models.DOWNLOAD['error'], 'storage_permission')

    def test_second_process_lock_refuses_a_second_setup(self):
        held = car_models._acquire(self.root)
        try:
            with self.assertRaisesRegex(mmhq.ImportError_, 'busy'):
                car_models._acquire(self.root)
        finally:
            held.close()


    def test_complete_real_system_curl_transfer_and_verified_cache_repair(self):
        import urllib.request
        content = self.zip.read_bytes()
        class Handler(BaseHTTPRequestHandler):
            def do_GET(handler):
                if handler.path.startswith('/unavailable?'):
                    handler.send_response(410)
                    handler.send_header('Content-Length', '0')
                    handler.end_headers()
                    return
                handler.send_response(200)
                handler.send_header('Content-Length', str(len(content)))
                handler.end_headers()
                handler.wfile.write(content)
            def log_message(handler, *args):
                pass
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        metadata = {**car_models.PACK, 'url': 'http://127.0.0.1:%s/models.zip' % server.server_port, 'mirrors': [],
                    'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest(),
                    'expanded': 1024, 'cars': 1, 'files': len(self.files), 'indexCounts': {},
                    'fitment': {'rim_offset': 1}}
        with mock.patch.object(car_models, 'PACK', metadata), mock.patch.object(urllib.request, 'urlopen', side_effect=OSError('Python TLS unavailable')):
            car_models._download(self.root)
            self.assertTrue(car_models.status(self.root)['ready'])
            self.assertTrue(car_models.diagnostics(self.root)['checksumPassed'])
            (car_models.store(self.root) / 'mm-hq/blista.glb').write_bytes(b'corrupt')
            with mock.patch.object(car_models.model_download.CurlTransport, 'request', side_effect=AssertionError('unexpected network')):
                car_models._download(self.root)
                self.assertTrue(car_models.status(self.root)['ready'])
                self.assertEqual((car_models.store(self.root) / 'mm-hq/blista.glb').read_bytes(), self.files['blista.glb'])

        alternate_root = self.root / 'alternate'
        mirror = {**metadata, 'url': 'http://127.0.0.1:%s/unavailable?key=private-fixture' % server.server_port,
                  'mirrors': [metadata['url']]}
        with mock.patch.object(car_models, 'PACK', mirror):
            car_models._download(alternate_root)
            self.assertTrue(car_models.status(alternate_root)['ready'])
            self.assertEqual((car_models.store(alternate_root) / 'mm-hq/blista.glb').read_bytes(), self.files['blista.glb'])
            report = car_models.diagnostics(alternate_root)
            self.assertTrue(report['checksumPassed'])
            self.assertEqual(report['modelSource'], 'mirror')
            self.assertNotIn('private-fixture', json.dumps(report))

    def test_permission_failure_before_worker_is_sanitized(self):
        with mock.patch.object(car_models.updater.FileLock, 'acquire', side_effect=PermissionError(errno.EACCES, 'private path')):
            with self.assertRaisesRegex(mmhq.ImportError_, 'storage_permission'):
                car_models.start_download(self.root)
        report = car_models.diagnostics(self.root)
        self.assertFalse(report['storage']['writable'])
        self.assertNotIn('private path', json.dumps(report))

    def test_all_required_disk_space_is_checked_before_network(self):
        import model_download
        with mock.patch.object(car_models.shutil, 'disk_usage', return_value=mock.Mock(free=100)), mock.patch.object(model_download.CurlTransport, 'request') as fetch:
            car_models._download(self.root)
        fetch.assert_not_called()
        report = car_models.diagnostics(self.root)
        self.assertEqual(report['error'], 'disk_space')
        self.assertFalse(report['storage']['enough'])
        self.assertGreater(report['storage']['requiredBytes'], car_models.PACK['expanded'] + car_models.PACK['bytes'])


class Routes(ModelSetup):
    def handler(self, path, body=None, client='127.0.0.1'):
        import email.message
        import app
        handler = object.__new__(app.H)
        handler.path, handler.client_address = path, (client, 12345)
        handler.headers = email.message.Message()
        handler.headers['Host'] = '127.0.0.1'
        data = json.dumps(body if body is not None else {}).encode()
        handler.headers['Content-Length'] = str(len(data))
        handler.rfile = io.BytesIO(data)
        handler._send = mock.Mock()
        handler._local_only = mock.Mock(return_value=True)
        return handler

    def test_asset_route_uses_runtime_data_without_a_save_session(self):
        import app
        folder = car_models.store(self.root) / 'mm-hq'
        folder.mkdir(parents=True)
        (folder / 'blista.glb').write_bytes(b'local model')
        handler = self.handler('/mm-hq/blista.glb')
        with mock.patch.object(app, 'DATA', self.root), mock.patch.object(app, 'STATE', {'session': None}):
            app.H.do_GET(handler)
        self.assertEqual(handler._send.call_args.args[0], 200)
        self.assertEqual(handler._send.call_args.kwargs['raw'], b'local model')

    def test_large_models_are_streamed_with_the_same_length_and_headers(self):
        import app
        folder = car_models.store(self.root) / 'mm-hq'
        folder.mkdir(parents=True)
        payload = bytes(range(256)) * 4096 + b'last chunk'
        (folder / 'blista.glb').write_bytes(payload)
        handler = self.handler('/mm-hq/blista.glb')
        handler.send_response = mock.Mock()
        handler.send_header = mock.Mock()
        handler.end_headers = mock.Mock()
        handler.wfile = mock.Mock()
        with mock.patch.object(app, 'DATA', self.root):
            app.H.do_GET(handler)
        handler.send_response.assert_called_once_with(200)
        headers = dict(c.args for c in handler.send_header.call_args_list)
        self.assertEqual(headers['Content-Length'], str(len(payload)))
        self.assertEqual(headers['Cache-Control'], 'no-cache')
        self.assertEqual(headers['X-Content-Type-Options'], 'nosniff')
        self.assertEqual(headers['Cross-Origin-Resource-Policy'], 'same-origin')
        chunks = [c.args[0] for c in handler.wfile.write.call_args_list]
        self.assertLessEqual(max(map(len, chunks)), 256 * 1024)
        self.assertEqual(b''.join(chunks), payload)

    def test_selected_drive_carries_download_import_and_viewer_with_full_default(self):
        import app
        payload = self.zip.read_bytes()
        meta = {**car_models.PACK, 'cars': 1, 'files': len(self.files), 'bytes': len(payload),
                'expanded': 4096, 'sha256': hashlib.sha256(payload).hexdigest(),
                'fitment': {'rim_offset': 1}, 'indexCounts': {}}
        def post(action, body):
            handler = self.handler('/api/mymods/hq/' + action, body)
            app.H.do_POST(handler)
            response = handler._send.call_args.args[1]
            self.assertEqual(handler._send.call_args.args[0], 200, response)
            if action == 'locations':
                return response
            for worker in threading.enumerate():
                if worker.name in ('car-model-download', 'car-model-import'):
                    worker.join(timeout=5)
                    self.assertFalse(worker.is_alive())
            return car_models.status(self.root)

        for n, (action, opts) in enumerate([
                ('import', {'path': str(self.zip)}),
                ('download', {'source': 'mega', 'archiveOnly': True}),
                ('download', {'source': 'rainbox', 'archiveOnly': True}),
                ('download', {'source': 'mega'}), ('download', {'source': 'rainbox'})]):
            with self.subTest(opts=opts):
                volume = (self.root.parent / ('drive %d' % n)).resolve()
                volume.mkdir()
                target = volume / car_models.LIBRARY
                probes = []
                def space(path):
                    probes.append(Path(path).resolve())
                    return mock.Mock(free=(1 << 30) if probes[-1].is_relative_to(volume) else 0)
                def fetch(pack, cache, cancel, tick, proxy):
                    tick('preflight', 0, len(payload))
                    archive = cache / pack['name']
                    archive.write_bytes(payload)
                    return archive
                with mock.patch.object(app, 'DATA', self.root), mock.patch.object(car_models, 'PACK', meta), \
                        mock.patch.object(car_models.shutil, 'disk_usage', side_effect=space), \
                        mock.patch.object(car_models.model_download, 'download', side_effect=fetch) as download:
                    old = car_models.store(self.root, active=True)
                    mode = 'archive' if opts.get('archiveOnly') else 'install' if action == 'download' else 'import'
                    choice = post('locations', {'path': str(volume), 'mode': mode})
                    self.assertEqual(choice['mode'], mode)
                    self.assertEqual(choice['freeBytes'], 1 << 30)
                    if mode == 'archive':
                        self.assertEqual(choice['requiredBytes'], len(payload) + (256 << 20))
                        self.assertEqual(Path(choice['archivePath']), target / 'cache' / meta['name'])
                    if mode == 'import':
                        self.assertIsNone(choice['requiredBytes'])
                    result = post(action, {**opts, 'destination': str(volume)})
                    self.assertEqual(result['state'], 'done')
                    if action == 'download':
                        self.assertEqual(download.call_args.args[1], target / 'cache')
                        self.assertEqual(download.call_args.args[0].get('provider', 'rainbox'), opts['source'])
                    if opts.get('archiveOnly'):
                        self.assertEqual(Path(result['archivePath']), target / 'cache' / meta['name'])
                        self.assertEqual(car_models.store(self.root, active=True), old)
                        self.assertFalse((target / 'mm-hq').exists())
                        post('import', {'path': result['archivePath'], 'destination': str(target)})
                    self.assertTrue(probes and all(p.is_relative_to(volume) for p in probes))
                    car_models.recover_on_start(self.root)
                    self.assertEqual(car_models.store(self.root, active=True), target)
                    self.assertTrue(mmhq.installed(target, deep=True))
                    handler = self.handler('/mm-hq/blista.glb')
                    app.H.do_GET(handler)
                    self.assertEqual(handler._send.call_args.kwargs['raw'], self.files['blista.glb'])
                    self.assertFalse((self.root / 'car-editor' / 'mm-hq').exists())

    def test_library_selection_survives_restart_and_serves_models(self):
        import app
        volume = self.root / 'Other volume'
        volume.mkdir()
        choice = car_models.locations(self.root, str(volume))
        self.assertFalse(Path(choice['target']).exists())
        self.assertGreaterEqual(choice['requiredBytes'], car_models.PACK['bytes'] + car_models.PACK['expanded'])
        self.assertEqual(car_models.locations(self.root)['path'], str(self.root / 'car-editor'))
        with car_models._acquire(self.root, str(volume)):
            chosen = car_models.store(self.root)
            self.assertEqual(chosen, Path(choice['target']))
            mmhq._run(str(self.zip), chosen)
            with self.assertRaisesRegex(mmhq.ImportError_, 'busy'):
                car_models._acquire(self.root, str(self.root / 'car-editor'))
        self.assertEqual(car_models.locations(self.root)['path'], str(chosen))
        with mock.patch.object(app, 'DATA', self.root):
            handler = self.handler('/mm-hq/blista.glb')
            app.H.do_GET(handler)
        self.assertEqual(handler._send.call_args.kwargs['raw'], self.files['blista.glb'])
        (chosen / 'cache').mkdir()
        (chosen / 'cache' / 'mm-hq.zip').write_bytes(b'cached')
        car_models.clear_archive(self.root)
        self.assertFalse((chosen / 'cache' / 'mm-hq.zip').exists())
        self.assertTrue((chosen / 'mm-hq' / 'blista.glb').is_file())
        chosen.rename(volume / 'unplugged')
        with self.assertRaisesRegex(mmhq.ImportError_, 'location_missing'):
            car_models._acquire(self.root)
        self.assertFalse(chosen.exists())

    def test_refuses_unmanaged_destination_without_modifying_it(self):
        target = self.root / car_models.LIBRARY
        target.mkdir()
        (target / 'my-files').touch()
        with self.assertRaisesRegex(mmhq.ImportError_, 'folder_in_use'):
            car_models._acquire(self.root, str(self.root))
        self.assertTrue((target / 'my-files').exists())
        self.assertFalse((target / car_models.MARKER).exists())

    def test_asset_route_refuses_traversal_and_symlinks_outside_model_folder(self):
        import app
        folder = car_models.store(self.root) / 'mm-hq'
        folder.mkdir(parents=True)
        secret = self.root / 'private.glb'
        secret.write_bytes(b'private sentinel')
        (folder / 'escape.glb').symlink_to(secret)
        for path in ['/mm-hq/%2e%2e/private.glb', '/mm-hq/escape.glb']:
            with self.subTest(path=path):
                handler = self.handler(path)
                with mock.patch.object(app, 'DATA', self.root):
                    app.H.do_GET(handler)
                self.assertEqual(handler._send.call_args.args[0], 404)

    def test_non_loopback_cannot_start_model_download_even_with_network_access(self):
        import app
        handler = self.handler('/api/mymods/hq/download', client='192.168.1.12')
        with mock.patch.object(car_models, 'start_download') as start:
            app.H.do_POST(handler)
        start.assert_not_called()
        self.assertEqual(handler._send.call_args.args[1]['error'], 'forbidden')

    def test_model_download_starts_without_a_save_and_uses_runtime_data(self):
        import app
        handler = self.handler('/api/mymods/hq/download')
        with mock.patch.object(app, 'DATA', self.root), mock.patch.object(car_models, 'start_download', return_value={'state': 'running'}) as start:
            app.H.do_POST(handler)
        start.assert_called_once_with(self.root, proxy=app.G.proxy, destination=None,
                                      source='rainbox', archive_only=False)
        self.assertEqual(handler._send.call_args.args[0], 200)

    def test_import_picker_is_local_and_never_starts_an_import(self):
        import app
        endpoint = '/api/mymods/hq/pick-folder'
        with mock.patch.object(app, 'DATA', self.root), mock.patch('folder_picker.choose', return_value=None) as pick, \
                mock.patch.object(car_models, 'start_import') as start:
            for body, client, error in [({'kind': 'zip'}, '192.168.1.12', 'forbidden'),
                                        ({'kind': 'unknown'}, '127.0.0.1', 'bad_request'),
                                        ({'path': 'bad\0path'}, '127.0.0.1', 'bad_request')]:
                handler = self.handler(endpoint, body, client=client)
                app.H.do_POST(handler)
                self.assertEqual(handler._send.call_args.args[1]['error'], error)
                pick.assert_not_called()
            for kind in ('zip', 'folder'):
                handler = self.handler(endpoint, {'kind': kind})
                app.H.do_POST(handler)
                pick.assert_called_with(str(Path.home() / 'Downloads'), kind)
                handler._send.assert_called_once_with(200, {'path': None})
            handler = self.handler(endpoint, {'path': str(self.root)})
            app.H.do_POST(handler)
            pick.assert_called_with(str(self.root), 'destination')
            start.assert_not_called()
