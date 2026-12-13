"""Stable launcher for signed development builds. Commit a new engine only after a healthy first start."""
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

import bootstrap
import fork_channel as channel
import updater as up

RESTART = 73
HOME = 'GARAGEDEV_UPDATE_HOME'
CHILD = 'GARAGEDEV_ENGINE_CHILD'
PROBE = 'GARAGEDEV_START_PROBE'


def checked_slot(home, version, system):
    """The journal is not trusted to supply a command, package name or digest."""
    if not channel.version_key(version):
        return None
    slot = home / version
    if slot.is_symlink() or not slot.is_dir():
        return None
    try:
        for name, limit in ((channel.INDEX, up.SUMS_LIMIT), (channel.SIGNATURE, 64)):
            f = slot / name
            if f.is_symlink() or not f.is_file() or f.stat().st_size > limit:
                return None
        index = (slot / channel.INDEX).read_bytes()
        signature = (slot / channel.SIGNATURE).read_bytes()
        entry = channel.verify(index, signature, version, system)
        root = slot / channel.bundle(system)
        if channel.tree_digest(root, system) != entry['tree']:
            return None
        if system.startswith('macos-'):
            channel.check_bundle(root)
        return root / channel.TARGETS[system][2]
    except (OSError, up.UpdateError, subprocess.SubprocessError, ValueError):
        return None


def request(home, version):
    up.write_json(home / 'restart.json', {'version': version})


def _launch(exe, home, failed, *, trial=False, reopen=False):
    # Keep the original desktop host and its authenticated session, pipes and port.
    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT='1', GARAGEDEV_ENGINE_CHILD='1',
               GARAGEDEV_UPDATE_HOME=str(home), GARAGEDEV_FAILED=failed or '')
    if trial:
        env[PROBE] = secrets.token_hex(16)
    if reopen:
        env['SAVEGARAGE_NO_BROWSER'] = '1'
    pipes = {}
    if os.name == 'nt' and env.get('SAVEGARAGE_LIFELINE') == 'stdin':
        pipes = dict(stdin=0, stdout=1, stderr=2)
    p = subprocess.Popen([str(exe), *sys.argv[1:]], env=env, creationflags=up.NOWIN, **pipes)
    return p, env.get(PROBE)


def _healthy(child, version, home, nonce):
    end = time.monotonic() + bootstrap.HEALTH_TIMEOUT
    signal = home / ('listening-' + nonce)
    try:
        while child.poll() is None and time.monotonic() < end:
            if signal.is_file():
                state = bootstrap.answer('127.0.0.1', int(os.environ.get('SAVEGARAGE_PORT', '7387')))
                if isinstance(state, dict):
                    return (state.get('update', {}).get('current') == version and not state.get('uiMissing')
                            and state.get('version') == version.split('-')[0] and child.poll() is None)
            time.sleep(.2)
        return False
    finally:
        signal.unlink(missing_ok=True)


def active(home):
    state = up.read_json(home / 'active.json')
    return state if isinstance(state, dict) else {}


def supervise(home, system, base, original):
    """Two generations plus the immutable original. A crash before the atomic commit keeps the old selection."""
    restart = home / 'restart.json'
    restart.unlink(missing_ok=True)
    state = active(home)
    current, exe, failed = base, original, state.get('failed')
    if not channel.version_key(failed):
        failed = None
    for v in (state.get('active'), state.get('previous')):
        if channel.version_key(v) > channel.version_key(base):
            path = checked_slot(home, v, system)
            if path:
                current, exe = v, path
                break
            failed = v
    child, _ = _launch(exe, home, failed)
    while True:
        rc = child.wait()
        if rc != RESTART:
            return rc
        choice = up.read_json(restart)
        restart.unlink(missing_ok=True)
        version = choice.get('version') if isinstance(choice, dict) else None
        trial = None
        try:
            if channel.version_key(version) <= channel.version_key(current):
                raise up.UpdateError('bad_version')
            next_exe = checked_slot(home, version, system)
            if not next_exe:
                raise up.UpdateError('bad_checksum')
            trial, nonce = _launch(next_exe, home, None, trial=True, reopen=True)
            if not _healthy(trial, version, home, nonce):
                raise up.UpdateError('start_failed')
            new_state = {'active': version, 'previous': current}
            up.write_json(home / 'active.json', new_state)
            state = new_state
        except (OSError, ValueError, up.UpdateError, subprocess.SubprocessError):
            if trial:
                bootstrap.stop(trial)
            failed = version if channel.version_key(version) else None
            try:
                up.write_json(home / 'active.json', dict(state, failed=failed))
            except OSError:
                pass  # The old pointer is already intact on disk.
            child, _ = _launch(exe, home, failed, reopen=True)
        else:
            current, exe, child = version, next_exe, trial


def run(base_version):
    if os.environ.pop(CHILD, None) == '1':
        return
    os.environ.pop(HOME, None)
    os.environ.pop(PROBE, None)
    system = channel.target()
    if (not channel.PIN or channel.PIN == up.PUBLIC_KEY or not system or not up.FROZEN
            or os.environ.get('SAVEGARAGE_HOST', '127.0.0.1') != '127.0.0.1'):
        return
    exe = Path(sys.executable).resolve()
    app = exe.parents[2] if system.startswith('macos-') else exe.parent
    if exe != app / channel.TARGETS[system][2] or 'AppTranslocation' in app.parts:
        return
    # Keep the native launcher and uninstaller where the user installed them. Never write into a signed .app.
    home = app.with_name('.' + app.name + '.updates') if system.startswith('macos-') else app / '.garage-updates'
    try:
        home.mkdir(mode=0o700, exist_ok=True)
        if home.is_symlink() or not home.is_dir():
            return
        if os.name == 'posix' and (home.stat().st_uid != os.getuid() or home.stat().st_mode & 0o077):
            return
        lock = up.FileLock(home / 'run.lock')
        if not lock.acquire():
            raise SystemExit('Another copy of this installation is running.')
    except OSError:
        return  # read-only media and protected locations retain manual downloads
    try:
        # Only the serving child should have the engine startup watchdog.
        import faulthandler
        faulthandler.cancel_dump_traceback_later()
        raise SystemExit(supervise(home, system, base_version, exe))
    finally:
        lock.release()
