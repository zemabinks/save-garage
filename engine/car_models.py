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

PACK_SHA256 = 'ad5e2df630333317a8cc7a93b8e42709aba1eb371f0cce2b2e9c46029c9e23e7'
PACK = {
    'name': 'mm-hq.zip',
    'url': f'https://nanopineo2.tail7976e9.ts.net:8443/mm-hq-{PACK_SHA256[:12]}/mm-hq.zip?sha256={PACK_SHA256}',
    'mirrors': [],
    'manualUrl': 'https://mega.nz/file/jGZFVCTD#MCnjClz_VFfqBnV8fumyWSYL9JLTj_OB2JQxYAgfeRc',
    'bytes': 3600454858,
    'expanded': 6399659933,
    'sha256': PACK_SHA256,
    'cars': 184,
    'files': 13553,
    'fitment': {'rim_offset': 6, 'rim_offset_f': 6, 'rim_offset_r': 6},
    'indexCounts': {'paint': 181, 'colours': 213, 'fitment': 18, 'handling': 12, 'rimZones': 537, 'kitRide': 52},
}
LOCK = threading.RLock()
CANCEL = threading.Event()
DOWNLOAD = {'state': 'idle', 'stage': '', 'done': 0, 'total': PACK['bytes'], 'error': ''}
DIAGNOSTIC = {}
RATE = {'at': 0.0, 'done': 0, 'speed': 0.0}


def store(data, *, active=False):
    """Setup uses the chosen destination. The viewer keeps its previous library until setup succeeds."""
    record = updater.read_json(Path(data) / 'model-location.json') or {}
    path = Path((record.get('activeFolder') if active else None) or record.get('folder') or '')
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


def locations(data, chosen=None, *, mode='install'):
    """Browse the service computer. Reading a destination never creates files."""
    if mode not in ('install', 'archive', 'import'):
        raise mmhq.ImportError_('bad_request')
    selected = store(data)
    active = store(data, active=True)
    folder = selected if chosen is None else Path(chosen) if chosen else None
    if folder is None:
        roots = mmhq.ls('')['folders']
        if sys.platform == 'darwin' and Path('/Volumes').is_dir():
            roots.extend({'name': p.name, 'path': str(p)} for p in Path('/Volumes').iterdir() if p.is_dir())
        return {'folders': roots, 'path': '', 'parent': None}
    if not folder.is_absolute():
        raise mmhq.ImportError_('no_folder')
    if not folder.is_dir() and folder not in (selected, active, Path(data) / 'car-editor'):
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
        probe = target if target and target.is_dir() else folder if folder.is_dir() else parent
        free = shutil.disk_usage(probe).free if probe.is_dir() else None
    except OSError:
        raise mmhq.ImportError_('cant_read') from None
    required = None
    current = mmhq.installed(target) if target is not None and mode == 'install' else None
    if current and current.get('packSha256') == PACK['sha256']:
        # The installer can check and activate these files in place. A failed deep check runs its repair preflight.
        required = 0
    elif target is not None and mode != 'import':
        cache = target / 'cache'
        checkpoint = model_download.partial_info(cache, PACK) or {}
        try:
            complete_zip = (cache / PACK['name']).stat().st_size == PACK['bytes']
        except OSError:
            complete_zip = False
        required = _required_space(checkpoint.get('done', 0), not complete_zip, archive_only=mode == 'archive')
    return {'mode': mode, 'nativePicker': folder_picker.available(), 'path': str(folder), 'target': str(target) if target else None, 'active': str(active),
            'archivePath': str(target / 'cache' / PACK['name']) if target else None,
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
            'architecture': platform.machine(), 'buildKind': kind, 'installerProtocol': 4}


def diagnostics(data):
    with LOCK:
        out = {**app_info(), **DIAGNOSTIC}
    out['partialBytes'] = (model_download.partial_info(store(data) / 'cache', PACK) or {}).get('done', 0)
    return out


def status(data):
    with LOCK:
        downloading = dict(DOWNLOAD)
        active = store(data, active=True)
        speed = RATE['speed']
        storage = dict(DIAGNOSTIC.get('storage') or {})
    out = mmhq.job_status()
    out.pop('source', None)
    out.pop('detail', None)
    if downloading['state'] == 'done' and downloading['stage'] == 'cached':
        out.update(downloading, archivePath=str(store(data) / 'cache' / PACK['name']))
    if downloading['state'] in ('running', 'error', 'cancelled'):
        out.update(downloading)
    if downloading['state'] == 'installing':
        # The importer may already be done while its destination is still becoming the active library.
        out['state'] = 'running'
    out['speed'] = speed if out.get('stage') == 'download' else 0
    partial = model_download.partial_info(store(data) / 'cache', PACK)
    out['resumeBytes'] = (partial or {}).get('done', 0)
    if out['state'] == 'idle' and out['resumeBytes']:
        out.update(state='cancelled', stage='download', done=out['resumeBytes'], total=PACK['bytes'], error='paused')
    committed = mmhq.installed(active) if out['state'] != 'running' else None
    out['ready'] = bool(committed)
    if committed:
        have = {key: committed[key] for key in ('cars', 'files')}
    elif out['state'] == 'running':
        have = {'cars': 0, 'files': 0}
    else:
        have = mmhq.library_counts(active)
    out['have'] = have
    installed_sha = (committed or {}).get('packSha256')
    if installed_sha:
        out['packState'] = 'current' if installed_sha == PACK['sha256'] else 'update'
    elif have['cars'] and (committed or not (active / 'mm-hq' / '.installation.json').is_file()):
        # Older unmarked libraries and manual imports can still render their local models.
        out['packState'] = 'update' if have['cars'] < PACK['cars'] or have['files'] < PACK['files'] else 'local'
    else:
        out['packState'] = 'missing'
    out['cachedArchive'] = (store(data) / 'cache' / PACK['name']).is_file()
    out['pack'] = {**PACK, 'requiredBytes': _required_space(0, True)}
    out['installerProtocol'] = 4
    out['nativePicker'] = folder_picker.available()
    out['storage'] = storage
    return out


def _update(**values):
    with LOCK:
        DOWNLOAD.update(values)


def _required_space(done, needs_download, *, archive_only=False):
    expanded = 0 if archive_only else PACK.get('expanded', 0)
    return expanded + (max(0, PACK['bytes'] - done) if needs_download else 0) + (256 << 20)


def _space(target, done=0, needs_download=True, *, archive_only=False):
    cache = target / 'cache'
    cache.mkdir(parents=True, exist_ok=True)
    fd, path = tempfile.mkstemp(prefix='.write-check-', dir=cache)
    os.close(fd)
    os.unlink(path)
    # Streaming writes go directly into the verified checkpoint, without a second archive.
    required = _required_space(done, needs_download, archive_only=archive_only)
    free = shutil.disk_usage(cache).free
    with LOCK:
        DIAGNOSTIC['storage'] = {'requiredBytes': required, 'freeBytes': free, 'enough': free >= required, 'writable': True}
    if free < required:
        raise OSError(errno.ENOSPC, 'model storage')


def _tick(target, stage, done, total, **extra):
    if stage == 'preflight':
        _space(target, done, True, archive_only=extra.get('archive_only', False))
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
            active = store(data, active=True)
            record = {'folder': str(target)}
            if active != target and (active / 'mm-hq' / 'index.json').is_file():
                record['activeFolder'] = str(active)
            updater.write_json(Path(data) / 'model-location.json', record)
        # Keep the locked folder for the whole job. A transient failure reading
        # model-location.json must never redirect an extraction to app data.
        held = locks.pop_all()
        held.target = target
        return held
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


def _activate(data):
    target = store(data)
    if store(data, active=True) != target:
        updater.write_json(Path(data) / 'model-location.json', {'folder': str(target)})


def _cached_archive(path, data):
    # The archive-only action can put our own ZIP inside the default data folder.
    # Require the exact cache location and verify the open archive before import.
    archive = Path(data) / 'car-editor' / 'cache' / PACK['name']
    return Path(path) == archive and archive.is_file() and not any(
        p.is_symlink() for p in (archive, archive.parent, archive.parent.parent))


def _install(path, data, expected=None, *, target=None):
    with mmhq.LOCK:
        mmhq.JOB.update(state='running', stage='scan', done=0, total=0, error='', result=None)
    _update(state='installing', stage='scan')
    mmhq._run(str(path), target if target is not None else store(data), expected,
              known_pack=PACK if expected is None else None,
              # Only the download path supplies a verified pack from our own cache.
              data=data if expected is None else None,
              require_pin=expected is None and _cached_archive(path, data))
    result = mmhq.job_status()
    with LOCK:
        DIAGNOSTIC.update(stage=result.get('stage'), installationVerified=result['state'] == 'done')
    if result['state'] != 'done':
        _settle_error(result.get('error') or 'failed', installationStage=result.get('stage'))
    else:
        if (result.get('result') or {}).get('packSha256') == PACK['sha256']:
            with LOCK:
                DIAGNOSTIC['checksumPassed'] = True
        _activate(data)
        _update(state='done', stage='', error='')


def _download(data, proxy='', setup_lock=None, source='rainbox', archive_only=False):
    lock = setup_lock
    try:
        lock = lock or _acquire(data)
        target = lock.target if hasattr(lock, 'target') else store(data)
        mmhq.recover(target)
        existing = None if archive_only else mmhq.installed(target)
        if existing and existing.get('packSha256') == PACK['sha256']:
            existing = mmhq.installed(target, deep=True, progress=lambda n, t: _tick(target, 'check', n, t))
        if existing and existing.get('packSha256') == PACK['sha256']:
            _activate(data)
            with mmhq.LOCK:
                mmhq.JOB.update(state='done', stage='', error='', result=existing)
            DIAGNOSTIC.update(installationVerified=True, checksumPassed=True, reusedModels=True)
            return _update(state='done', stage='', error='')
        tick = lambda stage, done, total, **kw: _tick(target, stage, done, total, archive_only=archive_only, **kw)
        selected = {**PACK, 'provider': 'mega', 'mirrors': []} if source == 'mega' else PACK
        archive = model_download.download(selected, target / 'cache', CANCEL, tick, proxy)
        with LOCK:
            DIAGNOSTIC.update(checksumPassed=True, downloadedBytes=PACK['bytes'])
        if CANCEL.is_set():
            raise model_download.DownloadError('cancelled')
        if archive_only:
            return _update(state='done', stage='cached', error='')
        _space(target, needs_download=False)
        _install(archive, data, PACK, target=target)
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


def start_download(data, proxy='', destination=None, source='rainbox', archive_only=False):
    if source not in ('rainbox', 'mega') or type(archive_only) is not bool:
        raise mmhq.ImportError_('bad_request')
    with LOCK:
        if DOWNLOAD['state'] in ('running', 'installing') or mmhq.job_status()['state'] == 'running':
            raise mmhq.ImportError_('busy')
        lock = _acquire(data, destination)
        CANCEL.clear()
        mmhq.CANCEL.clear()
        DIAGNOSTIC.clear()
        DIAGNOSTIC.update(checksumPassed=None, resumed=False, downloadedBytes=0, transport='system curl')
        RATE.update(at=0, done=0, speed=0)
        DOWNLOAD.update(state='running', stage='preflight', done=0, total=PACK['bytes'], error='')
        threading.Thread(target=_download, args=(data, proxy, lock, source, archive_only), name='car-model-download', daemon=True).start()
    return status(data)


def start_import(path, data, destination=None):
    if mmhq._inside(path, data) and not _cached_archive(path, data):
        raise mmhq.ImportError_('cant_read')
    with LOCK:
        if DOWNLOAD['state'] in ('running', 'installing') or mmhq.job_status()['state'] == 'running':
            raise mmhq.ImportError_('busy')
        lock = _acquire(data, destination)
        CANCEL.clear()
        mmhq.CANCEL.clear()
        DOWNLOAD.update(state='installing', stage='scan', done=0, total=0, error='')
        DIAGNOSTIC.clear()
        DIAGNOSTIC.update(transport='local import', checksumPassed=None)
    def run():
        try:
            _install(path, data, target=lock.target)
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
        if DOWNLOAD['stage'] == 'cached':
            DOWNLOAD.update(state='idle', stage='')
    return status(data)
