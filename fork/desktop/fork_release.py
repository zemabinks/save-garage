"""Fork release selection and consent, using the upstream updater thread, transport and UI contract."""
from contextlib import contextmanager
import hashlib
import json
import os
import shutil
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit

import fork_boot

import fork_channel as channel
import updater as up


def create(version, data, config, proxy, app):
    def busy():
        import car_models
        import mmhq
        worker = app.JOB_THREAD['t']
        return bool(app.key_in_use() or app.DECRYPTS['running'] or (worker and worker.is_alive())
                    or app.SIGNIN['status'] in ('starting', 'waiting', 'cooling')
                    or car_models.DOWNLOAD['state'] in ('running', 'installing')
                    or mmhq.job_status()['state'] == 'running')

    home = os.environ.get(fork_boot.HOME)
    return ForkUpdater(version, data, home=Path(home) if home else None, busy=busy,
                       auto=config.get('autoUpdate', True) is not False, skip=config.get('skipVersion'),
                       fetch=up.Fetcher(proxy, user_agent='GarageDevBuild/' + version))


class ForkUpdater(up.Updater):
    def __init__(self, version, data, *, home=None, fetch=None, auto=True, skip=None, system=None, busy=None):
        self.posts = 0
        self.trial = bool(home and os.environ.get(fork_boot.PROBE))
        self.home = home
        self.system = system or channel.target()
        enabled = bool(home and channel.PIN and channel.PIN != up.PUBLIC_KEY and self.system)
        # Do not let the official updater load or delete its staged files during initialization.
        layout = SimpleNamespace(data=Path(data), mode='notify', why='fork_manual', flavour=self.system)
        super().__init__(version, layout, auto=auto, fetch=fetch, busy=busy,
                         source=up.Source(), skip=None)
        self.dir = Path(home) if enabled else Path(data) / 'fork-checks'
        if enabled:
            layout.mode, layout.why = 'install', None
        self.skip = skip if channel.version_key(skip) else None
        self.cancelled = threading.Event()
        self.pending = None
        self.failed = os.environ.get('GARAGEDEV_FAILED')
        if self.failed and channel.version_key(self.failed) > channel.version_key(version):
            self.st.update(status='failed', latest=self.failed, error='start_failed', final=True)

    def listening(self):
        if self.trial:
            (self.dir / ('listening-' + os.environ[fork_boot.PROBE])).touch(exist_ok=False)

    def starting(self):
        if self.trial and fork_boot.active(self.dir).get('active') == self.version:
            self._set(installed=self.version)
            self.trial = False
        return self.trial

    def busy_now(self):
        return bool(self.posts or self.starting() or self.busy())

    @contextmanager
    def mutation(self, lock, restart, path):
        # Account for synchronous writes too. Never hold the app lock during a request.
        with lock:
            allowed = not restart.is_set() and not self.starting()
            counted = allowed and urlsplit(path).path != '/api/update/restart'
            if counted:
                self.posts += 1
        try:
            yield allowed
        finally:
            if counted:
                with lock:
                    self.posts -= 1

    def prepare_restart(self, version):
        # Called under the same app lock that sets RESTART and gates new jobs.
        with self.lock:
            if not version or version != self.pending or self.st['status'] != 'ready':
                return False
            fork_boot.request(self.dir, version)
            return True

    def action(self, state):
        if state['status'] in ('checking', 'idle', 'current', 'check_failed') or not state['latest']:
            return None
        if state['status'] == 'ready':
            return 'restart'
        if self.layout.mode != 'install' or state['final']:
            return 'download'
        return 'install'

    def public(self):
        state = super().public()
        state['notes'] = channel.RELEASES
        if state['latest']:
            state['notes'] += '/tag/v' + state['latest']
        return state

    def notes(self):
        # The feed body is not signed. Only show text from the verified index.
        rel = self.release or {}
        return dict(version=rel.get('version'), notes=rel.get('notes', ''), title='', cut=False,
                    url=channel.RELEASES)

    def set_auto(self, on):
        self.auto = bool(on)  # checks only, never consent to a download
        if on:
            self.check_now()

    def set_skip(self, version):
        with self.lock:
            self.skip = version
            if version and version == self.st['latest']:
                self.cancelled.set()
                self.chosen = self.pending = None
                if self.st['status'] == 'ready':
                    self.st.update(status='available', phase=None, progress=None)

    def install_now(self, version=None):
        with self.lock:
            if self.layout.mode != 'install' or not self.release or self.release['version'] != version:
                return 'no_update'
            if self.st['status'] not in ('available', 'failed') or self.action(self.st) != 'install':
                return 'busy'
            self.cancelled.clear()
            self.chosen = version
            self.want = self.manual = True
            self.st.update(status='downloading', phase='download', progress=0,
                           total=self.release['entry']['bytes'], error=None)
        self.wake.set()

    def cancel(self):
        with self.lock:
            if self.st['status'] == 'downloading':
                self.cancelled.set()

    def ready(self):
        with self.lock:
            return self.st['status'] == 'ready' and self.pending is not None

    def check_now(self):
        if not self.ready():
            super().check_now()

    def _find(self):
        data = self.fetch.get(channel.FEED, 2 << 20, 20, accept='application/vnd.github+json')
        candidates = channel.release_candidates(json.loads(data), self.version, self.system,
                                                bool(channel.PIN))
        for version, assets in sorted(candidates, key=lambda x: channel.version_key(x[0]), reverse=True):
            if not channel.PIN:
                return dict(version=version)
            base = channel.RELEASES + '/download/v' + version + '/'
            index = self.fetch.get(base + channel.INDEX, up.SUMS_LIMIT, 20)
            sig = self.fetch.get(base + channel.SIGNATURE, up.SIG_LIMIT, 20)
            try:
                entry = channel.verify(index, sig, version, self.system)
            except up.UpdateError as error:
                if error.code == 'runtime':
                    return dict(version=version, manual=True)
                raise
            name = channel.package(version, self.system)
            if entry['bytes'] != assets[name]:
                raise up.UpdateError('bad_checksum')
            return dict(version=version, entry=entry, url=base + name, index=index, signature=sig,
                        notes=up.clean_text(json.loads(index).get('notes'), up.NOTES_LIMIT)[0])
        return None

    def check(self, manual=False):
        self.last = time.monotonic()
        with self.lock:
            if self.st['status'] == 'ready':
                return
            install, self.want = self.want, False
            if not install:
                self.st.update(status='checking', error=None, phase=None, progress=None)
        if install:
            return self._download()
        try:
            rel = self._find()
        except (up.UpdateError, OSError, TypeError, ValueError) as e:
            self._set(status='check_failed', latest=None, error=getattr(e, 'code', 'network'),
                      checked=int(time.time()))
            return
        with self.lock:
            self.release = rel
            incompatible = bool(rel and rel.get('manual'))
            version = rel and rel['version']
            failed = bool(version and version == self.failed)
            self.st.update(status='failed' if failed else 'available' if version else 'current',
                           latest=version, checked=int(time.time()), final=failed or incompatible,
                           error='start_failed' if failed else 'runtime' if incompatible else None)

    def _download(self):
        rel = self.release
        try:
            slot = self._stage(rel)
        except (OSError, up.UpdateError) as e:
            code = getattr(e, 'code', 'disk')
            if self.cancelled.is_set() or code == 'cancelled':
                self._set(status='available', error=None, phase=None, progress=None)
            else:
                self._set(status='failed', error=code, phase=None, progress=None)
            return
        with self.lock:
            if self.cancelled.is_set():
                self.st.update(status='available', progress=None, phase=None)
            else:
                self.pending = slot
                self.st.update(status='ready', progress=None, phase=None)

    def _stage(self, rel):
        entry, v = rel['entry'], rel['version']
        if self.cancelled.is_set():
            raise up.UpdateError('cancelled')
        dest = self.dir / v
        if dest.exists():
            if (fork_boot.checked_slot(self.dir, v, self.system)
                    and (dest / channel.INDEX).read_bytes() == rel['index']):
                return v
            raise up.UpdateError('bad_checksum')
        if shutil.disk_usage(self.dir).free < up.MAX_TOTAL + entry['bytes'] + (64 << 20):
            raise up.UpdateError('disk')
        with tempfile.TemporaryDirectory(prefix='incoming-', dir=self.dir) as tmp:
            work = Path(tmp)
            archive = work / 'download'
            digest = hashlib.sha256()
            with archive.open('xb') as f:
                def sink(chunk):
                    f.write(chunk)
                    digest.update(chunk)
                self.fetch.get(rel['url'], entry['bytes'], 900, sink=sink, stop=self.cancelled.is_set,
                               progress=lambda n: self._set(progress=n))
            self._set(phase='verify')
            if archive.stat().st_size != entry['bytes'] or digest.hexdigest() != entry['sha256']:
                raise up.UpdateError('bad_checksum')
            if self.cancelled.is_set():
                raise up.UpdateError('cancelled')
            root = channel.extract(archive, work, v, self.system)
            archive.unlink()
            if channel.tree_digest(root, self.system) != entry['tree']:
                raise up.UpdateError('bad_checksum')
            (work / channel.INDEX).write_bytes(rel['index'])
            (work / channel.SIGNATURE).write_bytes(rel['signature'])
            if self.cancelled.is_set():
                raise up.UpdateError('cancelled')
            os.rename(work, dest)
        return v
