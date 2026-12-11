# Save Garage contribution fork: optional Car Editor Studio model installation.
# GPL-3.0 with the additional terms in NOTICE. Car Editor Studio is by expcodes.
"""One model-only setup job, with resumable network data and a transactional installation."""
from contextlib import ExitStack
import errno
import json
import os
from pathlib import Path
import platform
import re
import shutil
import sys
import tempfile
import threading
import time

import mmhq
import folder_picker
import model_download
import updater

PACK = {
    'name': 'mm-hq.zip',
    'url': 'https://www.dropbox.com/scl/fi/dttqyuv75h3tspj9wbfa1/mm-hq.zip?rlkey=3fp8c2h8be2xjxwa4yzfqw9tz&dl=1',
    'mirrors': ['https://nanopineo2.tail7976e9.ts.net:8443/mm-hq.zip'],
    'release': 'https://github.com/expcodes/save-garage/releases/tag/v1.56.0-mymods.3',
    'bytes': 2070175919,
    'expanded': 3902073068,
    'sha256': '2754ea9ad9a89999b2c5b0ca96c5056a0071ee8f74b10e9aa05b315852383bf9',
    'cars': 184,
    'files': 3954,
    'fitment': {'rim_offset': 6, 'rim_offset_f': 6, 'rim_offset_r': 6},
    'indexCounts': {'paint': 181, 'colours': 213, 'fitment': 18, 'handling': 12},
}
LOCK = threading.RLock()
CANCEL = threading.Event()
DOWNLOAD = {'state': 'idle', 'stage': '', 'done': 0, 'total': PACK['bytes'], 'error': ''}
DIAGNOSTIC = {}
RATE = {'at': 0.0, 'done': 0, 'speed': 0.0}


def store(data):
    record = updater.read_json(Path(data) / 'model-location.json') or {}
    path = Path(record.get('folder') or '')
    return path if path.is_absolute() and path.name == LIBRARY else Path(data) / 'car-editor'


LIBRARY = 'Garage Studio Models'
MARKER = '.garage-model-library'


def _destination(data, chosen):
    default = Path(data) / 'car-editor'
    if chosen is None:
        return store(data)
    if not isinstance(chosen, str) or not chosen or not Path(chosen).is_absolute():
        raise mmhq.ImportError_('no_folder')
    folder = Path(chosen)
    if folder == default:
        return default
    if not folder.is_dir():
        raise mmhq.ImportError_('no_folder')
    folder = folder.resolve()
    # Never nest a new library inside model caches or transactional staging.
    for parent in (folder, *folder.parents):
        if parent == default.resolve() or (parent / MARKER).is_file():
            if parent != folder or parent == default.resolve():
                raise mmhq.ImportError_('folder_in_use')
            break
    target = folder if folder.name == LIBRARY else folder / LIBRARY
    if target.is_symlink() or (target.exists() and not (target / MARKER).is_file()):
        raise mmhq.ImportError_('folder_in_use')
    return target


def locations(data, chosen=None):
    """Browse the service computer. Reading a destination never creates files."""
    active = store(data)
    folder = active if chosen is None else Path(chosen) if chosen else None
    if folder is None:
        roots = mmhq.ls('')['folders']
        if sys.platform == 'darwin' and Path('/Volumes').is_dir():
            roots.extend({'name': p.name, 'path': str(p)} for p in Path('/Volumes').iterdir() if p.is_dir())
        return {'folders': roots, 'path': '', 'parent': None}
    if not folder.is_absolute():
        raise mmhq.ImportError_('no_folder')
    if not folder.is_dir() and folder != active and folder != Path(data) / 'car-editor':
        raise mmhq.ImportError_('no_folder')
    target = None
    try:
        target = _destination(data, str(folder))
    except mmhq.ImportError_:
        pass
    try:
        entries = [] if not folder.is_dir() else sorted(
            (p for p in folder.iterdir() if not p.name.startswith('.') and p.is_dir()), key=lambda p: p.name.casefold())
        parent = folder.parent
        probe = folder if folder.is_dir() else parent
        free = shutil.disk_usage(probe).free if probe.is_dir() else None
    except OSError:
        raise mmhq.ImportError_('cant_read') from None
    required = None
    if target is not None:
        cache = target / 'cache'
        checkpoint = model_download.partial_info(cache, PACK) or {}
        try:
            complete_zip = (cache / PACK['name']).stat().st_size == PACK['bytes']
        except OSError:
            complete_zip = False
        required = _required_space(checkpoint.get('done', 0), not complete_zip)
    return {'nativePicker': folder_picker.available(), 'path': str(folder), 'target': str(target) if target else None, 'active': str(active),
            'requiredBytes': required,
            'freeBytes': free, 'default': str(Path(data) / 'car-editor'),
            'parent': str(parent) if parent != folder else '',
            'folders': [{'name': p.name, 'path': str(p)} for p in entries[:2000]]}



def app_info():
    root = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1]))
    version = 'source'
    try:
        version = json.loads((root / 'fork-build.json').read_text(encoding='utf-8'))['version']
    except (OSError, ValueError, KeyError):
        try:
            version = re.search(r"^VERSION = '([^']+)'", (root / 'engine/app.py').read_text(encoding='utf-8'), re.M)[1]
        except (OSError, TypeError):
            pass
    frozen = bool(getattr(sys, 'frozen', False))
    kind = ('installed' if (Path(sys.executable).parent / 'unins000.exe').is_file() else 'portable') if frozen and os.name == 'nt' else 'app bundle' if frozen and sys.platform == 'darwin' else 'packaged' if frozen else 'source'
    return {'appBuild': version, 'os': platform.system(), 'osRelease': platform.release(),
            'architecture': platform.machine(), 'buildKind': kind, 'installerProtocol': 3}


def diagnostics(data):
    with LOCK:
        out = {**app_info(), **DIAGNOSTIC}
    out['partialBytes'] = (model_download.partial_info(store(data) / 'cache', PACK) or {}).get('done', 0)
    return out


def status(data):
    out = mmhq.status(store(data))
    out.pop('source', None)
    out.pop('detail', None)
    with LOCK:
        downloading = dict(DOWNLOAD)
        if downloading['state'] in ('running', 'error', 'cancelled'):
            out.update(downloading)
        if downloading['state'] == 'installing':
            out['state'] = 'running' if out['state'] == 'idle' else out['state']
        out['speed'] = RATE['speed'] if out.get('stage') == 'download' else 0
    partial = model_download.partial_info(store(data) / 'cache', PACK)
    out['resumeBytes'] = (partial or {}).get('done', 0)
    if out['state'] == 'idle' and out['resumeBytes']:
        out.update(state='cancelled', stage='download', done=out['resumeBytes'], total=PACK['bytes'], error='paused')
    committed = mmhq.installed(store(data)) if out['state'] != 'running' else None
    out['ready'] = bool(committed)
    out['cachedArchive'] = (store(data) / 'cache' / PACK['name']).is_file()
    out['pack'] = dict(PACK)
    out['installerProtocol'] = 3
    out['storage'] = dict(DIAGNOSTIC.get('storage') or {})
    return out


def _update(**values):
    with LOCK:
        DOWNLOAD.update(values)


def _required_space(done, needs_download):
    return PACK.get('expanded', 0) + (max(0, PACK['bytes'] - done) if needs_download else 0) + (256 << 20)


def _space(data, done=0, needs_download=True):
    cache = store(data) / 'cache'
    cache.mkdir(parents=True, exist_ok=True)
    fd, path = tempfile.mkstemp(prefix='.write-check-', dir=cache)
    os.close(fd)
    os.unlink(path)
    # Streaming writes go directly into the verified checkpoint, without a second archive.
    required = _required_space(done, needs_download)
    free = shutil.disk_usage(cache).free
    with LOCK:
        DIAGNOSTIC['storage'] = {'requiredBytes': required, 'freeBytes': free, 'enough': free >= required, 'writable': True}
    if free < required:
        raise OSError(errno.ENOSPC, 'model storage')


def _tick(data, stage, done, total, **extra):
    if stage == 'preflight':
        _space(data, done, True)
    now = time.monotonic()
    with LOCK:
        if stage == 'download':
            elapsed = now - RATE['at']
            if RATE['at'] and elapsed >= .5 and done >= RATE['done']:
                speed = (done - RATE['done']) / elapsed
                RATE['speed'] = speed if not RATE['speed'] else RATE['speed'] * .6 + speed * .4
                RATE.update(at=now, done=done)
            elif not RATE['at']:
                RATE.update(at=now, done=done)
        DOWNLOAD.update(stage=stage, done=done, total=total)
        DIAGNOSTIC.update(stage=stage, downloadedBytes=done if stage in ('download', 'retry') else DIAGNOSTIC.get('downloadedBytes', 0))
        for key in ('http', 'resumed', 'resumeOffset', 'transport', 'proxy', 'network', 'modelSource'):
            if extra.get(key) is not None:
                DIAGNOSTIC[key] = extra[key]


def _storage_error(exc):
    return ('disk_space' if exc.errno == errno.ENOSPC or getattr(exc, 'winerror', None) == 112
            else 'storage_permission' if isinstance(exc, PermissionError) or getattr(exc, 'winerror', None) == 5
            else 'storage_failed')


def _acquire(data, chosen=None):
    locks = ExitStack()
    try:
        def take(path):
            lock = updater.FileLock(path)
            if not lock.acquire():
                raise mmhq.ImportError_('busy')
            locks.callback(lock.release)
        take(Path(data) / '.model-location.lock')
        target = _destination(data, chosen)
        if target != Path(data) / 'car-editor':
            # Never recreate a disconnected volume or adopt an unrelated directory.
            if not target.exists() and chosen is not None:
                target.mkdir()
                (target / MARKER).touch(exist_ok=False)
            if not (target / MARKER).is_file():
                raise mmhq.ImportError_('location_missing')
        take(target / '.setup.lock')
        if chosen is not None and store(data) != target:
            updater.write_json(Path(data) / 'model-location.json', {'folder': str(target)})
        return locks.pop_all()
    except OSError as exc:
        code = _storage_error(exc)
        with LOCK:
            DIAGNOSTIC.clear()
            DIAGNOSTIC.update(stage='preflight', error=code, storage={'writable': False})
        raise mmhq.ImportError_(code) from None
    finally:
        locks.close()


def recover_on_start(data):
    if (store(data) / '.model-install.json').is_file():
        try:
            lock = _acquire(data)
        except mmhq.ImportError_ as exc:
            if str(exc) != 'busy':
                _settle_error(str(exc))
            return
        try:
            mmhq.recover(store(data))
        except OSError as exc:
            _settle_error(_storage_error(exc))
        finally:
            lock.close()


def _settle_error(code, **details):
    with LOCK:
        DIAGNOSTIC.update(error=code, **details)
        DOWNLOAD.update(state='cancelled' if code in ('cancelled', 'paused') else 'error', error=code)


def _install(path, data, expected=None):
    with mmhq.LOCK:
        mmhq.JOB.update(state='running', stage='scan', done=0, total=0, error='', result=None)
    _update(state='installing', stage='scan')
    mmhq._run(str(path), store(data), expected)
    result = mmhq.status(store(data))
    with LOCK:
        DIAGNOSTIC.update(stage=result.get('stage'), installationVerified=result['state'] == 'done')
    if result['state'] != 'done':
        _settle_error(result.get('error') or 'failed', installationStage=result.get('stage'))
    else:
        _update(state='done', stage='', error='')


def _download(data, proxy='', setup_lock=None):
    lock = setup_lock
    try:
        lock = lock or _acquire(data)
        mmhq.recover(store(data))
        existing = mmhq.installed(store(data))
        if existing and existing.get('packSha256') == PACK['sha256']:
            existing = mmhq.installed(store(data), deep=True, progress=lambda n, t: _tick(data, 'check', n, t))
        if existing and existing.get('packSha256') == PACK['sha256']:
            with mmhq.LOCK:
                mmhq.JOB.update(state='done', stage='', error='', result=existing)
            DIAGNOSTIC.update(installationVerified=True, checksumPassed=True, reusedModels=True)
            return _update(state='done', stage='', error='')
        tick = lambda stage, done, total, **kw: _tick(data, stage, done, total, **kw)
        archive = model_download.download(PACK, store(data) / 'cache', CANCEL, tick, proxy)
        with LOCK:
            DIAGNOSTIC.update(checksumPassed=True, downloadedBytes=PACK['bytes'])
        if CANCEL.is_set():
            raise model_download.DownloadError('cancelled')
        _space(data, needs_download=False)
        _install(archive, data, PACK)
    except model_download.DownloadError as exc:
        _settle_error(exc.code, http=exc.http, network=exc.transport, checksumPassed=False if exc.code == 'checksum' else DIAGNOSTIC.get('checksumPassed'))
    except mmhq.ImportError_ as exc:
        _settle_error(str(exc))
    except OSError as exc:
        code = _storage_error(exc)
        if code == 'storage_permission':
            DIAGNOSTIC['storage'] = {'writable': False}
        _settle_error(code, storageOperation=getattr(exc, 'model_operation', 'model_storage'),
                      osError=getattr(exc, 'winerror', None) or exc.errno)
    except Exception:
        _settle_error('failed')
    finally:
        if lock:
            lock.close()


def start_download(data, proxy='', destination=None):
    with LOCK:
        if DOWNLOAD['state'] in ('running', 'installing') or mmhq.status(store(data))['state'] == 'running':
            raise mmhq.ImportError_('busy')
        lock = _acquire(data, destination)
        CANCEL.clear()
        mmhq.CANCEL.clear()
        DIAGNOSTIC.clear()
        DIAGNOSTIC.update(checksumPassed=None, resumed=False, downloadedBytes=0, transport='system curl')
        RATE.update(at=0, done=0, speed=0)
        DOWNLOAD.update(state='running', stage='preflight', done=0, total=PACK['bytes'], error='')
        threading.Thread(target=_download, args=(data, proxy, lock), name='car-model-download', daemon=True).start()
    return status(data)


def start_import(path, data):
    with LOCK:
        if DOWNLOAD['state'] in ('running', 'installing') or mmhq.status(store(data))['state'] == 'running':
            raise mmhq.ImportError_('busy')
        lock = _acquire(data)
        CANCEL.clear()
        mmhq.CANCEL.clear()
        DOWNLOAD.update(state='installing', stage='scan', done=0, total=0, error='')
        DIAGNOSTIC.clear()
        DIAGNOSTIC.update(transport='local import', checksumPassed=None)
    def run():
        try:
            _install(path, data)
        except OSError as exc:
            _settle_error(_storage_error(exc))
        except Exception:
            _settle_error('failed')
        finally:
            lock.close()
    threading.Thread(target=run, name='car-model-import', daemon=True).start()
    return status(data)


def cancel(data):
    CANCEL.set()
    mmhq.cancel()
    return status(data)


def discard_partial(data):
    with LOCK:
        if DOWNLOAD['state'] in ('running', 'installing'):
            raise mmhq.ImportError_('busy')
        lock = _acquire(data)
        try:
            model_download.discard(store(data) / 'cache', PACK)
            DOWNLOAD.update(state='idle', stage='', done=0, error='')
        finally:
            lock.close()
    return status(data)

def clear_archive(data):
    with LOCK, _acquire(data):
        (store(data) / 'cache' / PACK['name']).unlink(missing_ok=True)
    return status(data)
