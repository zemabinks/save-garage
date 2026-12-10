# Save Garage contribution fork: optional Car Editor Studio model installation.
# GPL-3.0 with the additional terms in NOTICE. Car Editor Studio is by expcodes.
"""Download the explicitly requested, pinned model pack; never download or run an application."""
import hashlib
import errno
import os
from pathlib import Path
import re
import shutil
import threading

import mmhq
import updater

PACK = {
    'name': 'mm-hq.zip',
    'url': 'https://github.com/expcodes/save-garage/releases/download/v1.56.0-mymods.3/mm-hq.zip',
    'release': 'https://github.com/expcodes/save-garage/releases/tag/v1.56.0-mymods.3',
    'bytes': 2070175919,
    'sha256': '2754ea9ad9a89999b2c5b0ca96c5056a0071ee8f74b10e9aa05b315852383bf9',
}
LOCK = threading.RLock()
CANCEL = threading.Event()
DOWNLOAD = {'state': 'idle', 'stage': '', 'done': 0, 'total': PACK['bytes'], 'error': ''}
USER_AGENT = 'Save-Garage-contribution-model-installer'


def store(data):
    return Path(data) / 'car-editor'


def status(data):
    out = mmhq.status(store(data))
    out.pop('source', None)
    with LOCK:
        downloading = dict(DOWNLOAD)
    if downloading['state'] in ('running', 'error', 'cancelled'):
        out.update(downloading)
    out['pack'] = dict(PACK)
    return out


def _update(**values):
    with LOCK:
        DOWNLOAD.update(values)


def _check_cancel():
    if CANCEL.is_set():
        raise mmhq.ImportError_('cancelled')


def _digest(path):
    digest = hashlib.sha256()
    count = 0
    with Path(path).open('rb') as source:
        while chunk := source.read(1024 * 1024):
            _check_cancel()
            digest.update(chunk)
            count += len(chunk)
            _update(done=count)
    return digest.hexdigest()


def _network_error(exc):
    """Return a useful, path/token-free error; curl's raw stderr can contain proxy credentials."""
    if exc.code == 'cancelled':
        return 'cancelled', False
    if exc.code == 'too_large':
        return 'checksum', False
    match = re.search(r'curl exit (\d+):', exc.detail)
    code = int(match.group(1)) if match else None
    if code in (35, 51, 58, 60, 77, 80, 82, 83, 90, 91):
        return 'download_tls', False
    if code == 5:
        return 'download_proxy', False
    if code == 6:
        return 'download_dns', True
    if code == 28:
        return 'download_timeout', True
    if code == 22:
        status = re.search(r'returned error:\s*(\d{3})\b', exc.detail)
        return 'download_http', bool(status and int(status.group(1)) in (408, 429, 500, 502, 503, 504))
    if code is None and exc.detail.startswith('curl:'):
        return 'download_client', False
    return 'download_failed', True


def _fetch(partial, proxy):
    # Use the same HTTPS transport as Save Garage's updater. In particular, Windows' System32 curl
    # uses the OS certificate store instead of depending on a packaged Python's TLS configuration.
    # Fetcher keeps certificate checks, HTTPS-only redirects, a byte limit and a bounded lifetime.
    fetcher = updater.Fetcher(proxy=proxy, user_agent=USER_AGENT)
    for attempt in range(3):
        _check_cancel()
        digest, count = hashlib.sha256(), 0
        _update(stage='download', done=0)
        try:
            with partial.open('wb') as target:
                def write(chunk):
                    nonlocal count
                    _check_cancel()
                    count += len(chunk)
                    if count > PACK['bytes']:
                        raise mmhq.ImportError_('checksum')
                    target.write(chunk)
                    digest.update(chunk)
                    _update(done=count)
                fetcher.get(PACK['url'], limit=PACK['bytes'], timeout=7200,
                            sink=write, stop=CANCEL.is_set)
        except updater.UpdateError as exc:
            code, retry = _network_error(exc)
            if retry and attempt < 2:
                _update(stage='retry', done=0)
                if CANCEL.wait(2 * (attempt + 1)):
                    raise mmhq.ImportError_('cancelled')
                continue
            raise mmhq.ImportError_(code) from None
        _check_cancel()
        if count != PACK['bytes'] or digest.hexdigest() != PACK['sha256']:
            raise mmhq.ImportError_('checksum')
        return


def _download(data, proxy=''):
    cache = store(data) / 'cache'
    archive, partial = cache / PACK['name'], cache / (PACK['name'] + '.part')
    try:
        cache.mkdir(parents=True, exist_ok=True)
        ready = False
        if archive.is_file() and archive.stat().st_size == PACK['bytes']:
            _update(stage='verify', done=0)
            ready = _digest(archive) == PACK['sha256']
        if not ready:
            if shutil.disk_usage(cache).free < PACK['bytes'] + 512 * 1024 * 1024:
                raise mmhq.ImportError_('disk_space')
            _fetch(partial, proxy)
            os.replace(partial, archive)
        _check_cancel()
        # Starting the import and exposing its job are atomic relative to status/cancel.
        with LOCK:
            mmhq.start(str(archive), store(data))
            DOWNLOAD.update(state='done', stage='', error='')
    except mmhq.ImportError_ as exc:
        code = str(exc)
        _update(state='cancelled' if code == 'cancelled' else 'error', stage='', error=code)
    except OSError as exc:
        code = ('disk_space' if exc.errno == errno.ENOSPC or getattr(exc, 'winerror', None) == 112
                else 'storage_permission' if isinstance(exc, PermissionError) or getattr(exc, 'winerror', None) == 5
                else 'storage_failed')
        _update(state='error', stage='', error=code)
    except Exception:
        # A failed background task must settle, rather than leave a permanently running progress bar.
        _update(state='error', stage='', error='download_failed')
    finally:
        # Only the installer-owned incomplete download is disposable. Imported files and saves are untouched.
        try:
            partial.unlink(missing_ok=True)
        except OSError:
            pass


def start_download(data, proxy=''):
    with LOCK:
        if DOWNLOAD['state'] == 'running' or mmhq.status(store(data))['state'] == 'running':
            raise mmhq.ImportError_('busy')
        CANCEL.clear()
        DOWNLOAD.update(state='running', stage='download', done=0, total=PACK['bytes'], error='')
        threading.Thread(target=_download, args=(data, proxy), name='car-model-download', daemon=True).start()
    return status(data)


def start_import(path, data):
    with LOCK:
        if DOWNLOAD['state'] == 'running':
            raise mmhq.ImportError_('busy')
        result = mmhq.start(path, store(data))
        DOWNLOAD.update(state='idle', stage='', error='')
        return result


def cancel(data):
    with LOCK:
        CANCEL.set()
        mmhq.cancel()
    return status(data)
