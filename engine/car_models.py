# Save Garage contribution fork: optional Car Editor Studio model installation.
# GPL-3.0 with the additional terms in NOTICE. Car Editor Studio is by expcodes.
"""Download the explicitly requested, pinned model pack; never download or run an application."""
import hashlib
import os
from pathlib import Path
import shutil
import threading
import urllib.request

import mmhq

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


def _download(data):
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
            _update(stage='download', done=0)
            request = urllib.request.Request(PACK['url'], headers={'User-Agent': 'Save-Garage-contribution-model-installer'})
            digest, count = hashlib.sha256(), 0
            with urllib.request.urlopen(request, timeout=30) as response, partial.open('wb') as target:
                if not response.geturl().startswith('https://'):
                    raise mmhq.ImportError_('download_failed')
                while chunk := response.read(1024 * 1024):
                    _check_cancel()
                    count += len(chunk)
                    if count > PACK['bytes']:
                        raise mmhq.ImportError_('checksum')
                    digest.update(chunk)
                    target.write(chunk)
                    _update(done=count)
            _check_cancel()
            if count != PACK['bytes'] or digest.hexdigest() != PACK['sha256']:
                raise mmhq.ImportError_('checksum')
            os.replace(partial, archive)
        _check_cancel()
        # Starting the import and exposing its job are atomic relative to status/cancel.
        with LOCK:
            mmhq.start(str(archive), store(data))
            DOWNLOAD.update(state='done', stage='', error='')
    except mmhq.ImportError_ as exc:
        code = str(exc)
        _update(state='cancelled' if code == 'cancelled' else 'error', stage='', error=code)
    except (OSError, ValueError):
        _update(state='error', stage='', error='download_failed')
    finally:
        # Only the installer-owned incomplete download is disposable. Imported files and saves are untouched.
        try:
            partial.unlink(missing_ok=True)
        except OSError:
            pass


def start_download(data):
    with LOCK:
        if DOWNLOAD['state'] == 'running' or mmhq.status(store(data))['state'] == 'running':
            raise mmhq.ImportError_('busy')
        CANCEL.clear()
        DOWNLOAD.update(state='running', stage='download', done=0, total=PACK['bytes'], error='')
        threading.Thread(target=_download, args=(data,), name='car-model-download', daemon=True).start()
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
