"""Protocol fixtures for the public model mirror. No account or real assets."""
import base64
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch, Mock

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import car_models as cm
import mega_models as mega
import model_download as md


class Mirror(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.plain = b'PK' + bytes(range(251)) * 30
        key, nonce, tag = bytes(range(16)), b'12345678', b'ABCDEFGH'
        share = bytes(a ^ b for a, b in zip(key, nonce + tag)) + nonce + tag
        self.link = 'https://mega.nz/file/abcdefgh#' + base64.urlsafe_b64encode(share).decode().rstrip('=')
        self.cipher = Cipher(algorithms.AES(key), modes.CTR(nonce + bytes(8))).encryptor().update(self.plain)
        self.ticket = 'https://example.userstorage.mega.co.nz/opaque'
        self.pack = dict(name='mm-hq.zip', url='https://example.invalid/mm-hq.zip', manualUrl=self.link,
                         bytes=len(self.plain), sha256=hashlib.sha256(self.plain).hexdigest())
        self.stop = threading.Event()

    def test_api_receives_only_handle_and_checks_size_and_host(self):
        def resolve(obj):
            completed = Mock(returncode=0, stdout=json.dumps([obj]).encode())
            with patch.object(md.subprocess, 'run', return_value=completed) as call:
                result = mega._ticket('abcdefgh', 52, '')
                args = call.call_args.args[0]
                self.assertEqual(json.loads(args[args.index('--data-binary') + 1])[0]['p'], 'abcdefgh')
                self.assertNotIn(self.link.split('#')[1], str(args))
                return result
        self.assertEqual(resolve(dict(s=52, g=self.ticket)), self.ticket)
        for obj in [dict(s=51, g=self.ticket), -17, -9, dict(s=52, g=['a']),
                    dict(s=52, g='https://example.userstorage.mega.co.nz.evil.invalid/x'),
                    dict(s=52, g='http://127.0.0.1/x')]:
            with self.assertRaises(md.DownloadError):
                resolve(obj)

    def test_cross_provider_resume_both_directions(self):
        for first in ('rainbox', 'mega'):
            cache = self.root / first
            second = 'mega' if first == 'rainbox' else 'rainbox'
            calls = []
            def transfer(url, start, end, size, validator, folder, stop, write, tick, *, ticket=False, **kw):
                self.assertEqual(validator, '')
                raw = self.cipher if ticket else self.plain
                calls.append((ticket, start))
                if not start:
                    write(raw[:31], '"remote"')
                    raise md.DownloadError('cancelled')
                write(raw[start:131], '')
                write(raw[131:], '')
            with patch.object(mega, '_ticket', return_value=self.ticket), patch.object(md.CurlTransport, 'request', side_effect=transfer):
                with self.assertRaisesRegex(md.DownloadError, 'cancelled'):
                    md.download(dict(self.pack, provider=first), cache, self.stop, Mock())
                meta = (cache / 'mm-hq.zip.part.json').read_text()
                self.assertNotIn(self.link, meta)
                self.assertNotIn(self.ticket, meta)
                self.assertEqual(md.partial_info(cache, self.pack)['done'], 31)
                result = md.download(dict(self.pack, provider=second), cache, self.stop, Mock())
                self.assertEqual(result.read_bytes(), self.plain)
                self.assertEqual(calls, [(first == 'mega', 0), (second == 'mega', 31)])

    def test_bad_bytes_never_replace_cached_zip(self):
        old = self.root / self.pack['name']
        old.write_bytes(b'old')
        def corrupt(*args, **kw):
            args[7](bytes(len(self.plain)), '')
        with patch.object(mega, '_ticket', return_value=self.ticket), patch.object(md.CurlTransport, 'request', side_effect=corrupt):
            with self.assertRaisesRegex(md.DownloadError, 'checksum'):
                md.download(dict(self.pack, provider='mega'), self.root, self.stop, Mock())
        self.assertEqual(old.read_bytes(), b'old')

    def test_only_named_sources(self):
        for opts in [dict(source='https://example.org/'), dict(source=None), dict(archive_only=1),
                     dict(archive_only=True, destination='/tmp')]:
            with self.assertRaisesRegex(cm.mmhq.ImportError_, 'bad_request'):
                cm.start_download(self.root, **opts)

    def test_cache_only_never_installs(self):
        with patch.object(cm, 'DOWNLOAD', dict(cm.DOWNLOAD)), patch.object(cm, 'DIAGNOSTIC', {}), \
                patch.object(cm, '_install') as install, patch.object(md, 'download') as fetch:
            cm._download(self.root, source='mega', archive_only=True)
            self.assertEqual(fetch.call_args.args[0]['provider'], 'mega')
            self.assertEqual(cm.DOWNLOAD['stage'], 'cached')
            install.assert_not_called()
