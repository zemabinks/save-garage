"""Optional Car Editor assets: integrity, bounded imports and isolation from save data."""
import io
import json
from pathlib import Path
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


def pack(path, prefix='models/'):
    files = {
        'blista.glb': b'glTFsynthetic-model',
        'blista.opts.json': json.dumps({'categories': [{'id': 42, 'group': 'wheels.fitment.rim_offset', 'label': 'Rim offset', 'options': [123]}]}).encode(),
        'blista_parts.opts.json': json.dumps({'labels': {'123': 'Offset +0.01'}, 'categoryNames': {'42': 'Rim offset'}, 'partGeometry': {'42': {'123': {'effects': {'wheels': {'rimOffset': 0.01}}}}}}).encode(),
        'rim_example.glb': b'glTFsynthetic-rim',
        'tyre_example.glb': b'glTFsynthetic-tyre',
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
        self.root = Path(self.temp.name)
        self.zip = self.root / 'models.zip'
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
        raw = self.zip.read_bytes().replace(b'glTFsynthetic-model', b'badFsynthetic-model', 1)
        self.zip.write_bytes(raw)
        mmhq._run(str(self.zip), store)
        self.assertEqual(mmhq.status(store)['error'], 'bad_zip')
        self.assertEqual((store / 'mm-hq/blista.glb').read_bytes(), b'existing')
        self.assertEqual(list((store / 'mm-hq').glob('*.part')), [])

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

    def test_busy_download_does_not_start_a_second_import(self):
        car_models.DOWNLOAD['state'] = 'running'
        with mock.patch.object(mmhq, 'start') as start:
            with self.assertRaisesRegex(mmhq.ImportError_, 'busy'):
                car_models.start_import(str(self.zip), self.root)
            start.assert_not_called()


class Download(ModelSetup):
    def fetch(self, content):
        def send(url, *, sink, **kwargs):
            sink(content)
        return send

    def test_verified_download_starts_import_and_retains_reusable_archive(self):
        content = self.zip.read_bytes()
        metadata = {**car_models.PACK, 'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest()}
        with mock.patch.object(car_models, 'PACK', metadata), mock.patch.object(car_models.updater.Fetcher, 'get', side_effect=self.fetch(content)) as fetch, mock.patch.object(mmhq, 'start') as start:
            car_models._download(self.root)
        archive = car_models.store(self.root) / 'cache/mm-hq.zip'
        self.assertEqual(archive.read_bytes(), content)
        self.assertFalse(archive.with_suffix('.zip.part').exists())
        start.assert_called_once_with(str(archive), car_models.store(self.root))
        self.assertEqual(fetch.call_args.args[0], car_models.PACK['url'])
        self.assertEqual(fetch.call_args.kwargs['limit'], len(content))
        self.assertEqual(car_models.DOWNLOAD['state'], 'done')

    def test_checksum_failure_never_imports_or_replaces_valid_cached_file(self):
        cache = car_models.store(self.root) / 'cache'
        cache.mkdir(parents=True)
        archive = cache / 'mm-hq.zip'
        archive.write_bytes(b'previous cache')
        with mock.patch.object(car_models, 'PACK', {**car_models.PACK, 'bytes': 3}), mock.patch.object(car_models.updater.Fetcher, 'get', side_effect=self.fetch(b'bad')), mock.patch.object(mmhq, 'start') as start:
            car_models._download(self.root)
        self.assertEqual(car_models.DOWNLOAD['error'], 'checksum')
        start.assert_not_called()
        self.assertEqual(archive.read_bytes(), b'previous cache')
        self.assertFalse((cache / 'mm-hq.zip.part').exists())

    def test_verified_cache_is_reused_without_network(self):
        content = self.zip.read_bytes()
        cache = car_models.store(self.root) / 'cache'
        cache.mkdir(parents=True)
        (cache / 'mm-hq.zip').write_bytes(content)
        metadata = {**car_models.PACK, 'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest()}
        with mock.patch.object(car_models, 'PACK', metadata), mock.patch.object(car_models.updater.Fetcher, 'get') as fetch, mock.patch.object(mmhq, 'start') as start:
            car_models._download(self.root)
        fetch.assert_not_called()
        start.assert_called_once()

    def test_cancelled_download_never_starts_import(self):
        car_models.CANCEL.set()
        with mock.patch.object(car_models.updater.Fetcher, 'get') as fetch, mock.patch.object(mmhq, 'start') as start:
            car_models._download(self.root)
        self.assertEqual(car_models.DOWNLOAD['state'], 'cancelled')
        fetch.assert_not_called()
        start.assert_not_called()

    def test_certificate_failure_is_specific_and_never_exposes_proxy_credentials(self):
        error = car_models.updater.UpdateError('network', 'curl exit 60: certificate failed for https://name:secret@proxy.invalid/private')
        with mock.patch.object(car_models.updater.Fetcher, 'get', side_effect=error) as fetch, mock.patch.object(mmhq, 'start') as start:
            car_models._download(self.root)
        self.assertEqual(car_models.DOWNLOAD['error'], 'download_tls')
        self.assertNotIn('secret', json.dumps(car_models.status(self.root)))
        self.assertEqual(fetch.call_count, 1)
        start.assert_not_called()

    def test_transient_failure_retries_a_fresh_file_and_verifies_before_import(self):
        content = self.zip.read_bytes()
        metadata = {**car_models.PACK, 'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest()}
        calls = []
        def flaky(url, *, sink, **kwargs):
            calls.append(url)
            if len(calls) == 1:
                sink(content[:25])
                raise car_models.updater.UpdateError('network', 'curl exit 18: transfer closed')
            sink(content)
        with mock.patch.object(car_models, 'PACK', metadata), mock.patch.object(car_models.updater.Fetcher, 'get', side_effect=flaky), mock.patch.object(car_models.CANCEL, 'wait', return_value=False), mock.patch.object(mmhq, 'start') as start:
            car_models._download(self.root)
        self.assertEqual(len(calls), 2)
        self.assertEqual((car_models.store(self.root) / 'cache/mm-hq.zip').read_bytes(), content)
        start.assert_called_once()

    def test_network_failure_settles_after_bounded_retries(self):
        error = car_models.updater.UpdateError('network', 'curl exit 28: timeout')
        with mock.patch.object(car_models.updater.Fetcher, 'get', side_effect=error) as fetch, mock.patch.object(car_models.CANCEL, 'wait', return_value=False), mock.patch.object(mmhq, 'start') as start:
            car_models._download(self.root)
        self.assertEqual(car_models.DOWNLOAD['error'], 'download_timeout')
        self.assertEqual(fetch.call_count, 3)
        start.assert_not_called()

    def test_storage_errors_are_not_reported_as_connection_failures(self):
        for error, code in [(PermissionError(errno.EACCES, 'private path'), 'storage_permission'), (OSError(errno.ENOSPC, 'disk full'), 'disk_space')]:
            with self.subTest(code=code), mock.patch.object(car_models.updater.Fetcher, 'get', side_effect=error), mock.patch.object(mmhq, 'start') as start:
                car_models._download(self.root)
                self.assertEqual(car_models.DOWNLOAD['error'], code)
                start.assert_not_called()

    def test_unexpected_transport_failure_does_not_leave_setup_running(self):
        car_models.DOWNLOAD['state'] = 'running'
        with mock.patch.object(car_models.updater.Fetcher, 'get', side_effect=RuntimeError('unexpected')), mock.patch.object(mmhq, 'start') as start:
            car_models._download(self.root)
        self.assertEqual(car_models.DOWNLOAD['state'], 'error')
        start.assert_not_called()

    def test_real_system_transport_downloads_and_installs_without_python_https(self):
        """Exercise the full byte stream, checksum and importer, including the packaged-TLS regression."""
        import urllib.request
        content = self.zip.read_bytes()
        class Handler(BaseHTTPRequestHandler):
            def do_GET(handler):
                handler.send_response(200)
                handler.send_header('Content-Length', str(len(content)))
                handler.end_headers()
                handler.wfile.write(content)
            def log_message(handler, *args):
                pass
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        metadata = {**car_models.PACK, 'url': 'http://127.0.0.1:%s/models.zip' % server.server_port,
                    'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest()}
        try:
            with mock.patch.object(car_models, 'PACK', metadata), mock.patch.object(urllib.request, 'urlopen', side_effect=OSError('Python TLS is unavailable')) as python_http:
                car_models._download(self.root)
                deadline = time.monotonic() + 10
                while mmhq.status(car_models.store(self.root))['state'] == 'running' and time.monotonic() < deadline:
                    time.sleep(.02)
            self.assertEqual(car_models.DOWNLOAD['state'], 'done')
            self.assertEqual(mmhq.status(car_models.store(self.root))['state'], 'done')
            self.assertEqual((car_models.store(self.root) / 'mm-hq/blista.glb').read_bytes(), self.files['blista.glb'])
            python_http.assert_not_called()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)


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
        start.assert_called_once_with(self.root, proxy=app.G.proxy)
        self.assertEqual(handler._send.call_args.args[0], 200)
