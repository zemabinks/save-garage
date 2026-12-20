# Save Garage contribution: optional model assets only. GPL-3.0 + NOTICE.
"""Bounded, resumable downloads. Neither signed redirect URLs nor raw network errors are persisted."""
import email.utils
import hashlib
import json
import os
from pathlib import Path
import queue
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import uuid

import updater

CHECKPOINT = 8 << 20
HEADER_LIMIT = 128 << 10
USER_AGENT = 'Save-Garage-contribution-model-installer'
METADATA_LOCK = threading.Lock()


class DownloadError(Exception):
    def __init__(self, code, *, http=None, transport=None, retry=False, retry_after=0):
        super().__init__(code)
        self.code, self.http, self.transport, self.retry = code, http, transport, retry
        self.retry_after = retry_after


class Restart(DownloadError):
    pass


def replace_file(source, destination, operation):
    """Windows readers and scanners can briefly deny delete sharing on an atomic rename."""
    for delay in (.025, .05, .1, .2, .4, .8, None):
        try:
            os.replace(source, destination)
            return
        except OSError as exc:
            if delay is None or getattr(exc, 'winerror', None) not in (5, 32, 33):
                exc.model_operation = operation
                raise
            time.sleep(delay)


def atomic_json(path, value):
    path = Path(path)
    tmp = path.with_name(path.name + '.tmp')
    with tmp.open('w', encoding='utf-8', newline='\n') as f:
        json.dump(value, f, separators=(',', ':'))
        f.flush()
        os.fsync(f.fileno())
    with METADATA_LOCK:
        replace_file(tmp, path, 'publish_metadata')


def _source_id(url):
    return hashlib.sha256(url.encode('utf-8')).hexdigest()


def identity(pack):
    return {'urlHash': _source_id(pack['url']), 'bytes': pack['bytes'], 'sha256': pack['sha256']}


def paths(cache, pack):
    return Path(cache) / (pack['name'] + '.part'), Path(cache) / (pack['name'] + '.part.json')


def partial_info(cache, pack):
    part, meta = paths(cache, pack)
    try:
        with METADATA_LOCK:
            state = json.loads(meta.read_text(encoding='utf-8'))
        count = state['done']
        # Existing checkpoints stored the primary URL, potentially including its query string.
        if state['pack'] == {k: pack[k] for k in ('url', 'bytes', 'sha256')}:
            state['pack'] = identity(pack)
        if (state['pack'] == identity(pack) and isinstance(count, int) and 0 <= count <= pack['bytes']
                and part.is_file() and part.stat().st_size >= count
                and re.fullmatch('[0-9a-f]{64}', state['digest'])):
            validator = state.get('validator', '')
            if isinstance(validator, str) and (not validator or _validator(validator)):
                source = state.get('validatorSource', state['pack']['urlHash'])
                if not isinstance(source, str) or not re.fullmatch('[0-9a-f]{64}', source):
                    # An unknown source cannot vouch for a validator. Keep the pinned prefix.
                    state.update(validatorSource='', validator='')
                return state
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def discard(cache, pack):
    for path in paths(cache, pack):
        path.unlink(missing_ok=True)


def _headers(raw):
    if len(raw) > HEADER_LIMIT:
        raise DownloadError('download_protocol')
    final, pending = None, None
    # HTTP/2 redirect trailers can precede the next status line without an empty
    # line. Only fields between a status line and its header terminator belong
    # to that response; trailers must not hide or alter the following response.
    for line in raw.splitlines():
        match = re.fullmatch(br'HTTP/[0-9.]+ ([0-9]{3})(?: .*)?', line)
        if match:
            status = int(match[1])
            ignored = status < 200 or (status == 200 and b'connection established' in line.lower())
            pending = status, {}, ignored
            final = None
        elif not line and pending:
            status, values, ignored = pending
            final = None if ignored else (status, values)
            pending = None
        elif pending and b':' in line:
            key, value = line.split(b':', 1)
            key, value = key.decode('ascii', 'ignore').lower(), value.strip().decode('latin-1')
            if key not in {'content-type', 'content-encoding', 'content-range', 'content-length', 'etag', 'last-modified', 'retry-after'}:
                continue
            values = pending[1]
            if key in values and values[key] != value:
                raise DownloadError('download_protocol')
            values[key] = value
    # A concurrent snapshot can stop part-way through the final headers.
    return None if pending else final


def _validator(value):
    return re.fullmatch(r'"[\x21\x23-\x7e]{1,250}"|[A-Za-z]{3}, \d{2} [A-Za-z]{3} \d{4} \d{2}:\d{2}:\d{2} GMT', value)


def _validate(response, start, end, size, validator):
    if not response:
        raise DownloadError('download_protocol', retry=True)
    status, headers = response
    if status in (200, 206):
        # Hosts can return an HTTP-200 suspension/login page, even to a Range
        # request. Reject it before restarting or changing a valid checkpoint.
        media_type = headers.get('content-type', '').partition(';')[0].strip().lower()
        if (media_type.startswith('text/') or media_type in ('application/json', 'application/xml')
                or media_type.endswith(('+json', '+xml'))):
            raise DownloadError('model_source_unavailable', http=status)
        if headers.get('content-encoding', 'identity').lower() not in ('identity', ''):
            raise DownloadError('download_protocol', http=status)
        if status == 206:
            match = re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)', headers.get('content-range', ''))
            if not match or (int(match[1]), int(match[3])) != (start, size) or not start <= int(match[2]) <= end:
                raise Restart('download_range', http=status)
            expected = int(match[2]) - start + 1
        else:
            expected = size
        length = headers.get('content-length')
        if length is not None and (not length.isdecimal() or int(length) != expected):
            raise Restart('download_range', http=status)
        if status == 200:
            if 'content-range' in headers:
                raise DownloadError('download_protocol', http=status)
            if start:
                raise Restart('resume_refused', http=status)
        etag = headers.get('etag', '')
        etag = etag if re.fullmatch(r'"[\x21\x23-\x7e]{1,250}"', etag) else ''
        modified = headers.get('last-modified', '')
        modified = modified if _validator(modified) else ''
        current = etag or modified
        if start and validator and current and current != validator:
            raise Restart('download_changed', http=status)
        return expected, current
    if status == 416 and start:
        raise Restart('resume_refused', http=status)
    if status == 407:
        raise DownloadError('download_proxy', http=status)
    delay = 0
    retry_after = headers.get('retry-after', '')[:128]
    if retry_after.isascii() and retry_after.isdecimal():
        delay = int(retry_after)
    elif retry_after:
        try:
            delay = max(0, email.utils.parsedate_to_datetime(retry_after).timestamp() - time.time())
        except (ValueError, TypeError, OverflowError, OSError):
            pass
    # Keep the checkpoint and let the user resume later if the provider asks for a long cooldown.
    raise DownloadError('download_http', http=status,
                        retry=status in (403, 408, 429, 500, 502, 503, 504) and delay <= 120,
                        retry_after=delay)


def _curl_error(code):
    if code in (35, 51, 58, 60, 77, 80, 82, 83, 90, 91):
        return DownloadError('download_tls', transport='curl_%s' % code)
    return DownloadError({5: 'download_proxy', 6: 'download_dns', 28: 'download_timeout', 63: 'too_large'}.get(code, 'download_failed'),
                         transport='curl_%s' % code, retry=code in (5, 6, 7, 18, 28, 52, 55, 56, 92))


def system_proxy(url, configured):
    if configured:
        return configured, 'configured'
    proxies = urllib.request.getproxies()
    host = urllib.parse.urlsplit(url).hostname or ''
    if urllib.request.proxy_bypass(host):
        return '', 'none'
    proxy = proxies.get('https')
    return (proxy or '', 'system' if proxy else 'environment' if proxies.get('all') else 'none')


def curl_env():
    env = os.environ.copy()
    if sys.platform.startswith('linux') and getattr(sys, 'frozen', False):
        # A system binary must load its own OpenSSL/curl dependencies.
        env.pop('LD_LIBRARY_PATH', None)
        if env.get('LD_LIBRARY_PATH_ORIG'):
            env['LD_LIBRARY_PATH'] = env['LD_LIBRARY_PATH_ORIG']
    return env


class CurlTransport:
    name = 'system curl'

    def __init__(self, proxy=''):
        self.proxy = proxy

    def request(self, url, start, end, size, validator, cache, stop, write, tick, *, ipv4=False, ticket=False):
        updater.check_url(url)
        headers_file = cache / '.response-headers'
        headers_file.unlink(missing_ok=True)
        protocol = '=https' if url.startswith('https:') else '=http'
        cmd = [updater.curl_path(), '-q', '-sS', '-L', '--max-redirs', '5', '--proto', protocol,
               '--proto-redir', protocol, '--connect-timeout', '20',
               '--speed-limit', '1', '--speed-time', '90', '--max-filesize', str(size),
               '-A', USER_AGENT, '-H', 'Accept-Encoding: identity', '-H', 'Cache-Control: no-cache',
               '--range', '%s-%s' % (start, end), '--dump-header', str(headers_file)]
        if validator:
            cmd += ['-H', 'If-Range: ' + validator]
        if self.proxy:
            cmd += ['--proxy', self.proxy]
        if ipv4:
            cmd.append('--ipv4')
        # Always ask the stable release URL again. A new query also avoids an intermediary reusing an expired 302.
        if ticket:
            # The signed CDN path must remain exact and must not redirect to another host.
            cmd[cmd.index('-L')] = '--globoff'
            cmd.append(url)
        else:
            cmd.append(url + ('&' if '?' in url else '?') + 'sg_model_request=' + uuid.uuid4().hex)
        env = curl_env()
        try:
            process = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                       stderr=subprocess.DEVNULL, creationflags=updater.NOWIN, env=env)
        except OSError:
            raise DownloadError('download_client', transport='curl_unavailable') from None
        chunks = queue.Queue(maxsize=4)
        finished = threading.Event()
        def reader():
            try:
                while not finished.is_set():
                    chunk = process.stdout.read1(128 << 10)
                    while not finished.is_set():
                        try:
                            chunks.put(chunk, timeout=.2)
                            break
                        except queue.Full:
                            pass
                    if not chunk:
                        break
            except (OSError, ValueError):
                pass
        thread = threading.Thread(target=reader, daemon=True)
        thread.start()
        received, expected, remote = 0, None, ''
        last_data = time.monotonic()
        response = None
        def read_headers():
            try:
                with headers_file.open('rb') as header_stream:
                    return _headers(header_stream.read(HEADER_LIMIT + 1))
            except FileNotFoundError:
                return None
        try:
            while True:
                if stop.is_set():
                    raise DownloadError('cancelled')
                try:
                    chunk = chunks.get(timeout=.2)
                except queue.Empty:
                    tick(received, None)
                    if time.monotonic() - last_data > 95:
                        raise DownloadError('download_timeout', retry=True)
                    continue
                if expected is None:
                    response = read_headers()
                    # Keep the first body bytes while the header file catches up.
                    # A redirect is not the final response while curl is following it.
                    while chunk and (response is None or 300 <= response[0] < 400):
                        if stop.is_set():
                            raise DownloadError('cancelled')
                        if process.poll() is not None:
                            response = read_headers()
                            break
                        if time.monotonic() - last_data > 95:
                            raise DownloadError('download_timeout', retry=True)
                        finished.wait(.02)
                        response = read_headers()
                    if response and (chunk or response[0] >= 400):
                        expected, remote = _validate(response, start, end, size, validator)
                if not chunk:
                    break
                if expected is None:
                    raise DownloadError('download_protocol', retry=True)
                if received + len(chunk) > expected:
                    raise DownloadError('too_large')
                write(chunk, remote)
                received += len(chunk)
                last_data = time.monotonic()
                tick(received, response[0])
            code = process.wait(timeout=10)
            if code:
                if self.proxy and code == 7:
                    raise DownloadError('download_proxy', transport='curl_7', retry=True)
                raise _curl_error(code)
            if expected is None or received != expected:
                raise DownloadError('download_failed', retry=True)
        finally:
            finished.set()
            if process.poll() is None:
                process.kill()
            process.wait(timeout=10)
            process.stdout.close()
            thread.join(timeout=2)
            headers_file.unlink(missing_ok=True)


def _source_unavailable(exc):
    if exc.code == 'download_http':
        return exc.http in (403, 404, 408, 410, 429, 500, 502, 503, 504)
    return (exc.code in ('model_source_unavailable', 'download_dns', 'download_timeout')
            or exc.code == 'download_failed' and exc.retry)


def matches_archive(stream, pack, stop, tick):
    """Verify an open ZIP against the pinned byte count and SHA-256."""
    total = pack['bytes']
    if os.fstat(stream.fileno()).st_size != total:
        return False
    stream.seek(0)
    digest, count = hashlib.sha256(), 0
    tick('verify', 0, total)
    while chunk := stream.read(1 << 20):
        if stop.is_set():
            raise DownloadError('cancelled')
        count += len(chunk)
        digest.update(chunk)
        tick('verify', count, total)
    return count == total and digest.hexdigest() == pack['sha256']


def download(pack, cache, stop, tick, proxy='', transport=None):
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / pack['name']
    part, meta = paths(cache, pack)
    digest, done, validator = hashlib.sha256(), 0, ''
    if archive.is_file() and archive.stat().st_size == pack['bytes']:
        with archive.open('rb') as existing:
            if matches_archive(existing, pack, stop, tick):
                return archive
    state = partial_info(cache, pack)
    if state:
        done, validator = state['done'], state.get('validator', '')
        with part.open('r+b') as f:
            # Older builds could checkpoint a host's HTTP-200 HTML error page.
            # Its local digest is consistent but it can never be this ZIP.
            prefix = f.read(min(done, 512)).removeprefix(b'\xef\xbb\xbf').lstrip().lower()
            legacy_html = prefix.startswith((b'<!doctype html', b'<html'))
            f.seek(0)
            left = done
            while left:
                if stop.is_set():
                    raise DownloadError('cancelled')
                chunk = f.read(min(left, 1 << 20))
                if not chunk:
                    raise DownloadError('download_partial')
                digest.update(chunk)
                left -= len(chunk)
                tick('resume-check', done - left, done)
            f.truncate(done)  # A crash during append may have left uncommitted bytes after the checkpoint.
        if legacy_html or digest.hexdigest() != state['digest']:
            state = None
    if not state:
        discard(cache, pack)
        done, validator, digest = 0, '', hashlib.sha256()
        part.touch()
    # The package supplies these origins. Neither the UI nor a server response may add one.
    sources = iter(dict.fromkeys((pack['url'], *pack.get('mirrors', ()))))

    def connection(url):
        if pack.get('provider') == 'mega':
            import mega_models
            link = pack['manualUrl']
            return _source_id(link.split('#')[0]), system_proxy(link, proxy)[1], mega_models.MegaTransport(link, proxy)
        selected_proxy, mode = system_proxy(url, proxy)
        return _source_id(url), mode, transport or CurlTransport(selected_proxy)

    url = next(sources)
    source_id, proxy_mode, client = connection(url)
    validator_source = state.get('validatorSource', source_id) if state else source_id

    def checkpoint():
        atomic_json(meta, {'pack': identity(pack), 'done': done, 'digest': digest.hexdigest(),
                           'validator': validator, 'validatorSource': validator_source})
    checkpoint()
    attempts, restarts, ipv4_probe = 0, 0, False
    replay = False
    while done < pack['bytes']:
        if stop.is_set():
            raise DownloadError('cancelled')
        source_role = 'mega' if pack.get('provider') == 'mega' else 'primary' if url == pack['url'] else 'mirror'
        tick('preflight', done, pack['bytes'], modelSource=source_role)
        start = 0 if replay else done
        prefix_left = done if replay else 0
        prefix_digest = hashlib.sha256() if replay else None
        # Keep a healthy CDN connection open. A capped 206 or interruption resumes at its exact last byte.
        end = pack['bytes'] - 1
        persisted = done
        try:
            with part.open('r+b') as target:
                target.seek(done)

                def sync():
                    nonlocal persisted
                    target.flush()
                    os.fsync(target.fileno())
                    checkpoint()
                    persisted = done

                request_validator = validator if start and source_id == validator_source else ''

                def write(chunk, remote):
                    nonlocal done, validator, validator_source, prefix_left
                    if prefix_left:
                        # The fresh response starts at zero. Verify its entire overlap before writing its suffix.
                        overlap = min(prefix_left, len(chunk))
                        prefix_digest.update(chunk[:overlap])
                        prefix_left -= overlap
                        if not prefix_left and prefix_digest.digest() != digest.digest():
                            raise DownloadError('download_changed')
                        chunk = chunk[overlap:]
                        if not chunk:
                            return
                    target.write(chunk)
                    digest.update(chunk)
                    done += len(chunk)
                    validator = remote or request_validator
                    validator_source = source_id
                    if done - persisted >= CHECKPOINT:
                        sync()

                def progress(count, http):
                    tick('download', start + count, pack['bytes'], http=http,
                         resumed=bool(start), resumeOffset=start if start and http == 206 else None,
                         transport=client.name, proxy=proxy_mode, modelSource=source_role)

                try:
                    client.request(url, start, end, pack['bytes'], request_validator,
                                   cache, stop, write, progress, ipv4=ipv4_probe)
                finally:
                    if done > persisted:
                        sync()
        except Restart as exc:
            # A nonzero Range receiving 200 must start again. Ask for the entire object
            # from zero on that retry, including when a CDN stops honoring subranges.
            restarts += 1
            if restarts > 2:
                raise DownloadError(exc.code, http=exc.http) from None
            if replay or (done and (source_role in ('mirror', 'mega') or source_id != validator_source)):
                # Even a mirror's own checkpoint may need a full response on the next launch.
                if start and exc.code == 'resume_refused' and exc.http == 200:
                    replay = True
                    continue
                raise DownloadError(exc.code, http=exc.http) from None
            discard(cache, pack)
            done, validator, digest = 0, '', hashlib.sha256()
            validator_source = source_id
            part.touch()
            checkpoint()
            continue
        except DownloadError as exc:
            attempts += 1
            if not exc.retry or attempts > 3:
                alternate = next(sources, None) if _source_unavailable(exc) else None
                if alternate is None:
                    raise
                tick('retry', done, pack['bytes'], http=exc.http, network=exc.transport)
                url = alternate
                replay = False
                source_id, proxy_mode, client = connection(url)
                attempts, restarts, ipv4_probe = 0, 0, False
                continue
            ipv4_probe = not ipv4_probe and exc.transport in ('curl_6', 'curl_7', 'curl_28')
            tick('retry', done, pack['bytes'], http=exc.http, network=exc.transport)
            if stop.wait(max(2 ** attempts, exc.retry_after)):
                raise DownloadError('cancelled')
        else:
            attempts = 0
            ipv4_probe = False
            replay = False
    with part.open('rb') as completed:
        matches = matches_archive(completed, pack, stop, tick)
    if not matches:
        discard(cache, pack)
        raise DownloadError('checksum')
    replace_file(part, archive, 'publish_archive')
    meta.unlink(missing_ok=True)
    return archive
