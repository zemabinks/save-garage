"""Real HTTP byte streams and controlled faults; all routine fixtures are small and disposable."""
import datetime
import hashlib
import ssl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import model_download as md


class ResumableDownload(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='model Å 测试 ')
        self.addCleanup(self.temp.cleanup)
        self.cache = Path(self.temp.name)
        self.content = bytes(range(256)) * 1024
        self.requests = []
        self.mode = 'normal'
        self.failures = 0
        self.stop = threading.Event()
        self.wait = mock.patch.object(self.stop, 'wait', side_effect=lambda n: self.stop.is_set())
        self.wait.start(); self.addCleanup(self.wait.stop)
        self.retry_after = None
        owner = self
        class Handler(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'
            def do_GET(handler):
                start, end = map(int, re.fullmatch(r'bytes=(\d+)-(\d+)', handler.headers['Range']).groups())
                owner.requests.append((start, end, handler.path, handler.headers.get('If-Range')))
                attempt = len(owner.requests)
                if owner.mode == 'redirects' and handler.path.split('?')[0] in ('/pack', '/hop'):
                    handler.send_response(302)
                    handler.send_header('Location', '/hop' if handler.path.startswith('/pack') else '/file')
                    handler.send_header('Content-Length', '8')
                    handler.end_headers()
                    handler.wfile.write(b'redirect')
                    return
                if owner.mode == 'html':
                    handler.send_response(200)
                    handler.send_header('Content-Type', owner.html_type)
                    handler.send_header('Connection', 'close')
                    handler.end_headers()
                    handler.wfile.write(b'<!doctype html><title>Link temporarily disabled</title>')
                    handler.close_connection = True
                    return
                if owner.mode.startswith('http') and attempt <= owner.failures:
                    status = int(owner.mode[4:])
                    handler.send_response(status)
                    if owner.retry_after: handler.send_header('Retry-After', owner.retry_after)
                    handler.send_header('Content-Length', '0'); handler.end_headers(); return
                if owner.mode == 'expired' and attempt == 1:
                    handler.send_response(403); handler.send_header('Content-Length', '0'); handler.end_headers(); return
                whole = owner.mode == 'ignore' and start > 0
                changed = owner.mode == 'changed' and start > 0
                if whole or changed:
                    handler.send_response(200)
                    body = owner.content
                    etag = '"changed"' if changed else '"fixture"'
                else:
                    handler.send_response(206)
                    if owner.mode == 'capped': end = min(end, start + 65535)
                    body = owner.content[start:end + 1]
                    offset = start + 1 if owner.mode == 'range' else start
                    handler.send_header('Content-Range', 'bytes %s-%s/%s' % (offset, end, len(owner.content)))
                    etag = '"fixture"'
                handler.send_header('ETag', etag)
                handler.send_header('Content-Length', str(len(body)))
                handler.end_headers()
                try:
                    if owner.mode == 'drop' and attempt == 1:
                        handler.wfile.write(body[:34000]); handler.wfile.flush(); handler.close_connection = True
                    elif owner.mode == 'slow':
                        for n in range(0, len(body), 8192):
                            handler.wfile.write(body[n:n + 8192]); handler.wfile.flush(); time.sleep(.005)
                    else:
                        handler.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    pass
            def log_message(handler, *args):
                pass
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.server.daemon_threads = True
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True); self.thread.start()
        self.addCleanup(self.close_server)
        self.pack = {'name': 'models.zip', 'url': 'http://127.0.0.1:%s/pack' % self.server.server_port,
                     'bytes': len(self.content), 'sha256': hashlib.sha256(self.content).hexdigest()}
        self.progress = []
    def close_server(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(timeout=3)
    def tick(self, stage, done, total, **extra):
        self.progress.append((stage, done, total, extra))
    def download(self, tick=None):
        return md.download(self.pack, self.cache, self.stop, tick or self.tick)
    def seed(self, count):
        part, meta = md.paths(self.cache, self.pack)
        part.write_bytes(self.content[:count])
        md.atomic_json(meta, {'pack': md.identity(self.pack), 'done': count, 'digest': hashlib.sha256(self.content[:count]).hexdigest(), 'validator': '"fixture"'})
        return part
    def assert_complete(self):
        path = self.download()
        self.assertEqual(path.read_bytes(), self.content)
        self.assertFalse(md.paths(self.cache, self.pack)[0].exists())
        self.assertIn('verify', [p[0] for p in self.progress])

    def test_healthy_download_uses_a_single_release_redirect(self):
        self.assert_complete()
        self.assertEqual([(r[0], r[1]) for r in self.requests], [(0, len(self.content) - 1)])
    def test_multiple_redirects_do_not_contribute_their_bodies(self):
        self.mode = 'redirects'
        self.assert_complete()
        self.assertEqual([r[2].split('?')[0] for r in self.requests], ['/pack', '/hop', '/file'])

    def test_first_body_waits_for_the_final_header_snapshot(self):
        parse = md._headers
        calls = []
        def delayed(raw):
            calls.append(raw)
            return (302, {}) if len(calls) == 1 else parse(raw)
        with mock.patch.object(md, '_headers', side_effect=delayed):
            self.assert_complete()
        self.assertGreaterEqual(len(calls), 2)
        self.assertEqual(len(self.requests), 1)

    def test_partial_headers_and_proxy_connect_are_not_final_responses(self):
        redirect = b'HTTP/2 302\r\nContent-Length: 8\r\n\r\n'
        final = b'HTTP/2 206\r\nContent-Range: bytes 0-9/10\r\nContent-Length: 10\r\n\r\n'
        self.assertIsNone(md._headers(redirect + final[:-2]))
        self.assertEqual(md._headers(redirect + final)[0], 206)
        self.assertIsNone(md._headers(b'HTTP/1.1 200 Connection established\r\n\r\n'))

    def test_redirect_trailers_do_not_hide_the_final_response(self):
        raw = (b'HTTP/2 302 \r\nContent-Length: 258\r\n\r\n'
               b'x-dropbox-response-origin: far_remote\r\nx-request-id: fixture\r\n'
               b'HTTP/2 206 \r\nContent-Range: bytes 0-4095/2070175919\r\n'
               b'Content-Length: 4096\r\n\r\n'
               b'Content-Length: 999\r\n')
        response = md._headers(raw)
        self.assertEqual(response, (206, {'content-range': 'bytes 0-4095/2070175919', 'content-length': '4096'}))
        self.assertEqual(md._validate(response, 0, 4095, 2070175919, ''), (4096, ''))
    def test_cdn_can_cap_the_length_of_a_validated_range(self):
        self.mode = 'capped'
        self.assert_complete()
        self.assertEqual([r[0] for r in self.requests], [0, 65536, 131072, 196608])
    def test_short_provider_cooldown_is_honored_and_long_one_preserves_the_checkpoint(self):
        self.mode = 'http429'; self.failures = 1; self.retry_after = '17'
        self.assert_complete()
        self.stop.wait.assert_called_with(17)
        (self.cache / self.pack['name']).unlink()
        self.seed(50000); self.requests.clear(); self.retry_after = '300'
        with self.assertRaisesRegex(md.DownloadError, 'download_http'):
            self.download()
        self.assertEqual(len(self.requests), 1)
        self.assertEqual(md.partial_info(self.cache, self.pack)['done'], 50000)
    def test_resume_after_application_restart(self):
        self.seed(50000); self.assert_complete(); self.assertEqual(self.requests[0][0], 50000)
    def test_uncommitted_tail_is_truncated_before_resume(self):
        part = self.seed(50000)
        with part.open('ab') as f: f.write(b'crash left uncommitted bytes')
        self.assert_complete(); self.assertEqual(self.requests[0][0], 50000)
    def test_tampered_prefix_restarts_from_zero(self):
        part = self.seed(50000)
        with part.open('r+b') as f: f.write(b'bad')
        self.assert_complete(); self.assertEqual(self.requests[0][0], 0)
    def test_checkpoint_for_a_different_pinned_asset_is_rejected(self):
        self.seed(50000)
        _, meta = md.paths(self.cache, self.pack)
        state = json.loads(meta.read_text()); state['pack']['sha256'] = '0' * 64; md.atomic_json(meta, state)
        self.assert_complete(); self.assertEqual(self.requests[0][0], 0)
    def test_ignored_range_does_not_append_an_http_200(self):
        self.seed(50000); self.mode = 'ignore'; self.assert_complete()
        self.assertEqual([x[0] for x in self.requests[:2]], [50000, 0])
    def test_host_webpage_never_becomes_a_checkpoint_or_discards_a_valid_partial(self):
        for count in (0, 50000):
            for media_type in ('text/html; charset=utf-8', 'Application/XHTML+XML; charset=UTF-8'):
                with self.subTest(count=count, media_type=media_type):
                    md.discard(self.cache, self.pack)
                    part = self.seed(count)
                    self.requests.clear()
                    self.mode, self.html_type = 'html', media_type
                    with self.assertRaisesRegex(md.DownloadError, 'model_source_unavailable') as raised:
                        self.download()
                    self.assertEqual(raised.exception.http, 200)
                    self.assertFalse(raised.exception.retry)
                    self.assertEqual(len(self.requests), 1)
                    self.assertEqual(self.requests[0][0], count)
                    self.assertEqual(part.read_bytes(), self.content[:count])
                    self.assertEqual(md.partial_info(self.cache, self.pack)['done'], count)
                    self.assertFalse((self.cache / self.pack['name']).exists())
                    # Once the host recovers, the same checkpoint can finish.
                    self.mode = 'normal'
                    self.assert_complete()
                    (self.cache / self.pack['name']).unlink()

    def test_old_html_checkpoint_restarts_from_zero_when_host_recovers(self):
        for prefix in (b'<!DOCTYPE html>', b'\xef\xbb\xbf \n<HTML lang="en">'):
            with self.subTest(prefix=prefix):
                body = prefix + b'<title>Link temporarily disabled</title>'
                part, meta = md.paths(self.cache, self.pack)
                part.write_bytes(body)
                md.atomic_json(meta, {'pack': md.identity(self.pack), 'done': len(body),
                                     'digest': hashlib.sha256(body).hexdigest(), 'validator': ''})
                unrelated = self.cache / 'my-save'
                unrelated.write_bytes(b'untouched')
                self.requests.clear()
                self.assert_complete()
                self.assertEqual(self.requests[0][0], 0)
                self.assertEqual(len(self.requests), 1)
                self.assertEqual(unrelated.read_bytes(), b'untouched')
                (self.cache / self.pack['name']).unlink()

    def test_wrong_content_range_never_contributes_bytes(self):
        self.seed(50000); self.mode = 'range'
        with self.assertRaises(md.DownloadError): self.download()
        self.assertFalse((self.cache / self.pack['name']).exists())
    def test_changed_validator_restarts_safely(self):
        self.seed(50000); self.mode = 'changed'; self.assert_complete()
        self.assertEqual([x[0] for x in self.requests[:2]], [50000, 0])
    def test_disconnect_resumes_verified_received_prefix(self):
        self.mode = 'drop'; self.assert_complete()
        self.assertEqual(self.requests[1][0], 34000)
    def test_expired_cdn_retry_uses_the_stable_url_with_a_new_query(self):
        self.mode = 'expired'; self.assert_complete()
        self.assertNotEqual(self.requests[0][2], self.requests[1][2])
        self.assertTrue(all(x[2].startswith('/pack?') for x in self.requests))
    def test_slow_stream_reports_incremental_progress(self):
        self.mode = 'slow'; self.assert_complete()
        self.assertGreater(len([x for x in self.progress if x[0] == 'download']), 3)
    def test_pause_keeps_a_checkpoint_and_resume_uses_it(self):
        self.mode = 'slow'
        def stop_after_data(stage, done, total, **kw):
            self.tick(stage, done, total, **kw)
            if stage == 'download' and done >= 65536: self.stop.set()
        with self.assertRaisesRegex(md.DownloadError, 'cancelled'): self.download(stop_after_data)
        state = md.partial_info(self.cache, self.pack)
        self.assertGreater(state['done'], 0)
        count = state['done']; self.stop.clear(); self.requests.clear(); self.assert_complete()
        self.assertEqual(self.requests[0][0], count)
    def test_http_errors_are_bounded_and_keep_the_existing_checkpoint(self):
        for status in (403, 404, 429, 500):
            with self.subTest(status=status):
                md.discard(self.cache, self.pack); self.seed(50000)
                self.requests.clear(); self.mode = 'http%s' % status; self.failures = 100
                with self.assertRaises(md.DownloadError) as raised: self.download()
                self.assertEqual(raised.exception.http, status)
                self.assertLessEqual(len(self.requests), 4)
                self.assertEqual(md.partial_info(self.cache, self.pack)['done'], 50000)
    def test_temporary_server_failure_recovers(self):
        self.mode = 'http503'; self.failures = 1; self.assert_complete()

    def test_address_family_probes_do_not_strand_ipv6_only_connections(self):
        for error, expected in [(md.DownloadError('download_http', http=503, retry=True), [False, False, False]),
                                (md._curl_error(7), [False, True, False])]:
            with self.subTest(error=error.code):
                attempts = []
                original = md.CurlTransport.request
                def request(transport, *args, **kw):
                    attempts.append(kw['ipv4'])
                    if len(attempts) <= 2:
                        raise error
                    return original(transport, *args, **kw)
                (self.cache / self.pack['name']).unlink(missing_ok=True)
                with mock.patch.object(md.CurlTransport, 'request', request):
                    self.assert_complete()
                self.assertEqual(attempts[:3], expected)
    def test_missing_system_client_is_reported_without_downloading_a_replacement(self):
        with mock.patch.object(md.updater, 'curl_path', return_value=str(self.cache / 'does not exist')):
            with self.assertRaisesRegex(md.DownloadError, 'download_client'): self.download()
    def test_checksum_failure_never_publishes_an_archive(self):
        self.pack['sha256'] = '0' * 64
        with self.assertRaisesRegex(md.DownloadError, 'checksum'): self.download()
        self.assertFalse((self.cache / self.pack['name']).exists())
        self.assertIsNone(md.partial_info(self.cache, self.pack))
    def test_verified_cache_avoids_all_network_requests(self):
        (self.cache / self.pack['name']).write_bytes(self.content)
        self.assert_complete(); self.assertEqual(self.requests, [])
    def test_explicit_discard_removes_only_owned_partial_files(self):
        self.seed(50000); unrelated = self.cache / 'my-save'; unrelated.write_bytes(b'untouched')
        md.discard(self.cache, self.pack)
        self.assertEqual(unrelated.read_bytes(), b'untouched')
        self.assertIsNone(md.partial_info(self.cache, self.pack))

    def test_untrusted_certificate_is_rejected_by_real_system_curl(self):
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, 'localhost')])
        now = datetime.datetime.now(datetime.timezone.utc)
        cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
                .serial_number(1).not_valid_before(now - datetime.timedelta(days=1))
                .not_valid_after(now + datetime.timedelta(days=1)).sign(key, hashes.SHA256()))
        cert_file, key_file = self.cache / 'tls.pem', self.cache / 'key.pem'
        cert_file.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        key_file.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(cert_file, key_file)
        server = ThreadingHTTPServer(('127.0.0.1', 0), BaseHTTPRequestHandler)
        server.socket = ctx.wrap_socket(server.socket, server_side=True)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.pack['url'] = 'https://127.0.0.1:%d/pack' % server.server_port
        with self.assertRaisesRegex(md.DownloadError, 'download_tls'):
            self.download()
        self.assertFalse((self.cache / self.pack['name']).exists())

    def test_proxy_authentication_and_network_error_classification(self):
        self.mode = 'http407'; self.failures = 5
        with self.assertRaisesRegex(md.DownloadError, 'download_proxy') as raised:
            self.download()
        self.assertEqual(raised.exception.http, 407)
        for code, expected in [(5, 'download_proxy'), (6, 'download_dns'), (28, 'download_timeout'), (60, 'download_tls')]:
            self.assertEqual(md._curl_error(code).code, expected)

    def test_invalid_range_total_encoding_length_and_validator(self):
        for headers in [
            {'content-range': 'bytes 10-19/99'},
            {'content-range': 'bytes 10-21/100'},
            {'content-range': 'bytes 10-19/100', 'content-length': '20'},
            {'content-range': 'bytes 10-19/100', 'content-encoding': 'gzip'},
            {'content-range': 'bytes 10-19/100', 'etag': '"new"'},
        ]:
            with self.subTest(headers=headers), self.assertRaises(md.DownloadError):
                md._validate((206, headers), 10, 19, 100, '"old"')

    def test_checkpoint_retries_a_transient_windows_sharing_violation(self):
        state = self.cache / 'state.json'
        md.atomic_json(state, {'done': 1})
        denied = PermissionError('synthetic file sharing error')
        denied.winerror = 32
        real_replace = os.replace
        with mock.patch.object(md.os, 'replace', side_effect=[denied, None]) as change, mock.patch.object(md.time, 'sleep'):
            md.atomic_json(state, {'done': 2})
            self.assertEqual(change.call_count, 2)
        real_replace(state.with_name('state.json.tmp'), state)
        self.assertEqual(json.loads(state.read_text()), {'done': 2})

    @unittest.skipUnless(os.name == 'nt', 'requires Windows file sharing semantics')
    def test_native_open_checkpoint_reader_allows_delayed_publication(self):
        state = self.cache / 'state.json'
        md.atomic_json(state, {'done': 1})
        candidate = self.cache / 'state.next'
        candidate.write_text('{"done":2}')
        with state.open('rb') as reader:
            with self.assertRaises(PermissionError):
                os.replace(candidate, state)
            release = threading.Timer(.15, reader.close)
            release.start()
            try:
                md.replace_file(candidate, state, 'publish_metadata')
            finally:
                release.join()
        self.assertEqual(json.loads(state.read_text()), {'done': 2})
