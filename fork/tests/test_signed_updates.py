"""The isolated fork channel cannot authorize official or unsigned package installation."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import secrets
import stat
import subprocess
import sys
import tempfile
import threading
from types import SimpleNamespace
from unittest.mock import Mock, patch
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'fork/desktop')]
import fork_boot as boot
import fork_channel as channel
import fork_release as release
import sign_updates as signer
import updater as up

OLD, NEW = '1.60.1-dev.9', '1.60.1-dev.10'
SYSTEM = 'windows-x64'
NAME = channel.package(NEW, SYSTEM)


@pytest.fixture
def tmp_path(tmp_path):
    # Pytest can retain even successful runs. Keep real bundle names, but
    # exclude this module's scratch tree from Spotlight even on a hard exit.
    with tempfile.TemporaryDirectory(dir=tmp_path, suffix='.noindex') as work:
        yield Path(work)


def row(version=NEW, **overrides):
    names = [channel.package(version, SYSTEM), channel.INDEX, channel.SIGNATURE]
    return dict(dict(tag_name='v' + version, draft=False, prerelease=True,
                     assets=[dict(name=name, state='uploaded', size=1) for name in names]), **overrides)


def test_manual_and_numeric_selection(tmp_path, monkeypatch):
    monkeypatch.setattr(channel, 'PIN', None)
    fetch = Mock()
    fetch.get.return_value = json.dumps([
        row(OLD), row(), row('1.60.1-dev.8'), row('2.0.0-dev.1', draft=True),
        row('2.0.0-dev.2', prerelease=False), row('3.0.0-dev.3', assets=[]),
        row('1.60.1-dev.011'), row(tag_name='v1.61.0'), row(prerelease='true')])
    app = release.ForkUpdater(OLD, tmp_path, home=tmp_path, system=SYSTEM, fetch=fetch)
    app.check()
    assert fetch.get.call_count == 1 and fetch.get.call_args.args[0] == channel.FEED
    assert channel.FEED.startswith('https://api.github.com/repos/zemabinks/save-garage/releases?')
    assert app.public()['latest'] == NEW and app.public()['action'] == 'download'
    assert app.public()['notes'] == 'https://github.com/zemabinks/save-garage/releases/tag/v' + NEW
    assert app.install_now(NEW) == 'no_update' and not app.ready()
    assert not app.prepare_restart(NEW)
    assert not list(tmp_path.iterdir())


@pytest.fixture
def signed(tmp_path, monkeypatch):
    seed = secrets.token_bytes(32)
    monkeypatch.setattr(channel, 'PIN', up.ed25519.public_key(seed))
    archive = tmp_path / NAME
    with zipfile.ZipFile(archive, 'w') as z:
        z.writestr('GarageDevBuild/GarageEngine.exe', b'inert test bytes')
        z.writestr('GarageDevBuild/_internal/fork-build.json', json.dumps(dict(
            source='https://github.com/' + channel.REPO, sourceCommit='a'*40, official=False,
            version=NEW, updates='signed-v1', updateKey=channel.PIN.hex(), platform='win32', architecture='AMD64')))
    entry = signer.inspect_package(archive, NEW, SYSTEM, 'a'*40)
    index = signer.manifest(NEW, {NAME: entry}, 'Signed notes')
    payload = {NAME: archive.read_bytes(), channel.INDEX: index, channel.SIGNATURE: up.ed25519.sign(seed, index)}
    feed = row()
    for asset in feed['assets']:
        asset['size'] = len(payload[asset['name']])
    def fetch(url, limit, timeout, **kw):
        if url == channel.FEED:
            return json.dumps([feed]).encode()
        assert url.startswith(channel.RELEASES + '/download/v' + NEW + '/')
        data = payload[url.split('/')[-1]]
        if 'sink' not in kw:
            return data
        kw['sink'](data)
        kw['progress'](len(data))
    client = Mock()
    client.get.side_effect = fetch
    obj = release.ForkUpdater(OLD, tmp_path, home=tmp_path, system=SYSTEM, fetch=client)
    return obj, payload, seed


def test_consent_cache_restart_and_tamper(signed, tmp_path):
    app, files, _ = signed
    app.check()
    assert app.notes()['notes'] == 'Signed notes' and app.public()['action'] == 'install'
    assert app.fetch.get.call_count == 3 and not (tmp_path / NEW).exists()
    assert app.install_now(OLD) == app.install_now() == 'no_update'
    assert app.install_now(NEW) is None and app.install_now(NEW) == 'busy'
    app.check()
    assert app.ready() and app.public()['action'] == 'restart'
    assert not app.prepare_restart(OLD)
    app.set_skip(NEW)
    assert not app.ready() and app.public()['skip'] == NEW
    assert release._downloads(tmp_path) == {NEW}
    app.set_skip(None)
    assert app.install_now(NEW) is None
    app.check()
    assert app.fetch.get.call_count == 4 and app.ready()
    assert app.prepare_restart(NEW)
    exe = boot.checked_slot(tmp_path, NEW, SYSTEM)
    exe.write_bytes(b'changed')
    assert boot.checked_slot(tmp_path, NEW, SYSTEM) is None
    assert boot.checked_slot(tmp_path, '../' + NEW, SYSTEM) is None


@pytest.mark.parametrize('bad', ['signature', 'official', 'wrong_platform', 'offline', 'unsigned', 'different_key'])
def test_reject_before_download(signed, bad, monkeypatch):
    app, payload, seed = signed
    if bad == 'signature':
        payload[channel.SIGNATURE] = bytes(64)
    elif bad == 'official':
        data = payload[channel.INDEX].replace(channel.REPO.encode(), b'NotHGM/save-garage')
        payload[channel.INDEX] = data
        payload[channel.SIGNATURE] = up.ed25519.sign(seed, data)
    elif bad == 'wrong_platform':
        app.system = 'macos-arm64'
    elif bad == 'offline':
        app.fetch.get.side_effect = up.UpdateError('network')
    elif bad == 'unsigned':
        app.fetch.get.side_effect = lambda *a, **k: json.dumps([row(assets=row()['assets'][:1])])
    else:
        monkeypatch.setattr(channel, 'PIN', up.PUBLIC_KEY)
    app.check()
    assert app.public()['action'] is None
    assert app.install_now(NEW) == 'no_update' and not app.ready()


@pytest.mark.parametrize('bad', ['cancel', 'corrupt', 'truncated', 'full', 'permission', 'interrupt'])
def test_failed_download_preserves_existing_files(signed, tmp_path, bad, monkeypatch):
    app, payload, _ = signed
    app.check()
    app.install_now(NEW)
    if bad == 'cancel':
        app.cancel()
    elif bad == 'corrupt':
        payload[NAME] = bytes(len(payload[NAME]))
    elif bad == 'truncated':
        payload[NAME] = payload[NAME][:-1]
    elif bad == 'full':
        monkeypatch.setattr(release.shutil, 'disk_usage', lambda p: SimpleNamespace(free=0))
    elif bad == 'permission':
        monkeypatch.setattr(release.tempfile, 'TemporaryDirectory', Mock(side_effect=PermissionError()))
    else:
        app.fetch.get.side_effect = up.UpdateError('network')
    app.check()
    assert not app.ready() and app.public()['status'] == ('available' if bad == 'cancel' else 'failed')
    assert not (tmp_path / 'active.json').exists() and not (tmp_path / NEW).exists()
    assert not list(tmp_path.glob('incoming-*'))


@pytest.mark.parametrize('member,target', [
    ('../escaped', None), ('Contents/._metadata', None), ('Contents/file', '/absolute'), ('Contents/file', '../../outside'),
    ('Contents/link', 'dir'), ('Contents/a', '../missing')])
def test_reject_unsafe_mac_members(tmp_path, member, target):
    assert tmp_path.suffix == '.noindex'  # A rejected ZIP can leave a partial bundle.
    top = channel.bundle('macos-x64')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        z.writestr(top + '/Contents/dir/data', 'safe')
        if target:
            info = zipfile.ZipInfo(top + '/' + member)
            info.create_system = 3
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            z.writestr(info, target)
            if member.endswith('/link'):
                z.writestr(top + '/' + member + '/file', 'conflict')
        else:
            z.writestr(top + '/' + member, 'bad')
    with pytest.raises(up.UpdateError):
        channel.extract(buf, tmp_path, NEW, 'macos-x64')
    assert not (tmp_path / 'escaped').exists()


def test_inspection_excludes_partial_bundle_from_spotlight(tmp_path, monkeypatch):
    archive = tmp_path / 'bad.zip'
    archive.write_bytes(b'bad')
    destinations = []

    def interrupted(archive, dest, version, system):
        assert dest.is_dir() and dest.suffix == '.noindex'
        destinations.append(dest)
        (dest / channel.bundle(system)).mkdir()
        raise up.UpdateError('bad_archive')

    monkeypatch.setattr(channel, 'extract', interrupted)
    with pytest.raises(up.UpdateError, match='bad_archive'):
        signer.inspect_package(archive, NEW, 'macos-x64', 'a'*40)
    assert len(destinations) == 1 and not destinations[0].exists()


def test_upgrade_excludes_interrupted_build_from_spotlight(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location('upgrade', ROOT / 'fork/desktop/check-upgrade.py')
    upgrade = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(upgrade)
    monkeypatch.setattr(upgrade, 'ROOT', tmp_path)
    monkeypatch.setattr(upgrade, 'OUTPUT', tmp_path / 'build_out/check')
    monkeypatch.setattr(upgrade, 'SYSTEM', 'macos-x64')
    destinations = []

    def interrupted(work, base, port):
        assert work.is_dir() and work.suffix == '.noindex'
        destinations.append(work)
        (work / channel.bundle(upgrade.SYSTEM)).mkdir()
        raise InterruptedError

    monkeypatch.setattr(upgrade, 'packages', interrupted)
    with pytest.raises(InterruptedError):
        upgrade.run()
    assert len(destinations) == 1 and not destinations[0].exists()


@pytest.mark.parametrize('action', ['prepare', 'sign'])
def test_missing_interface_checks_stop_before_creating_an_update(signed, tmp_path, monkeypatch, action):
    _, payload, _ = signed
    commit = 'a' * 40
    record = dict(source='https://github.com/' + channel.REPO, version=NEW, sourceCommit=commit,
                  official=False, packages=json.loads(payload[channel.INDEX])['packages'])
    (tmp_path / 'BUILD-INFO.json').write_text(json.dumps(record))
    monkeypatch.setattr(channel, 'TARGETS', {SYSTEM: channel.TARGETS[SYSTEM]})
    request = Mock(side_effect=AssertionError('The approval prompt must not be reached'))
    monkeypatch.setattr(signer, 'request_approval', request)
    with pytest.raises(ValueError, match='compatibility'):
        signer.process(tmp_path, NEW, commit, 'Reviewed notes',
                       owner_app=(tmp_path / 'Sign Update.app' if action == 'sign' else None))
    request.assert_not_called()
    assert not (tmp_path / channel.INDEX).exists()


def test_prepare_and_verify_owner_release(signed, tmp_path, monkeypatch):
    check = Mock()
    monkeypatch.setattr(signer.ui_compatibility, 'require_release', check)
    _, payload, seed = signed
    commit = 'a' * 40
    record = dict(source='https://github.com/' + channel.REPO, version=NEW, sourceCommit=commit,
                  official=False, packages=json.loads(payload[channel.INDEX])['packages'])
    info = tmp_path / 'BUILD-INFO.json'
    info.write_text(json.dumps(record))
    with pytest.raises(FileNotFoundError):
        signer.process(tmp_path, NEW, commit, 'Reviewed notes')
    check.assert_called_once_with(tmp_path / 'paired-editor', commit, NEW)
    monkeypatch.setattr(channel, 'TARGETS', {SYSTEM: channel.TARGETS[SYSTEM]})
    signer.process(tmp_path, NEW, commit, 'Reviewed notes')
    with pytest.raises(FileExistsError):
        signer.process(tmp_path, NEW, commit, 'Reviewed notes')
    index = (tmp_path / channel.INDEX).read_bytes()
    signature = tmp_path / channel.SIGNATURE
    signature.write_bytes(up.ed25519.sign(seed, index))
    check.reset_mock()
    signer.process(tmp_path, NEW, commit, 'Reviewed notes', verify=True)
    check.assert_not_called()
    with pytest.raises(ValueError):
        signer.process(tmp_path, NEW, commit, 'Different notes', verify=True)
    signature.write_bytes(bytes(64))
    with pytest.raises(up.UpdateError):
        signer.process(tmp_path, NEW, commit, 'Reviewed notes', verify=True)


def test_one_prompt_release_retry_and_verify(signed, tmp_path, monkeypatch):
    check = Mock()
    monkeypatch.setattr(signer.ui_compatibility, 'require_release', check)
    _, payload, seed = signed
    commit = 'a' * 40
    record = dict(source='https://github.com/' + channel.REPO, version=NEW, sourceCommit=commit,
                  official=False, packages=json.loads(payload[channel.INDEX])['packages'])
    (tmp_path / 'BUILD-INFO.json').write_text(json.dumps(record))
    monkeypatch.setattr(channel, 'TARGETS', {SYSTEM: channel.TARGETS[SYSTEM]})
    request = Mock(side_effect=subprocess.CalledProcessError(2, 'SignUpdate'))
    monkeypatch.setattr(signer, 'request_approval', request)
    app = tmp_path / 'Sign Update.app'
    target, sig = tmp_path / channel.INDEX, tmp_path / channel.SIGNATURE

    def sign():
        signer.process(tmp_path, NEW, commit, 'Reviewed notes', owner_app=app, compatibility=tmp_path / 'reports')

    with pytest.raises(subprocess.CalledProcessError):
        sign()
    check.assert_called_once_with(tmp_path / 'reports', commit, NEW)
    original = target.read_bytes()
    request.assert_called_once_with(app, target, NEW, original)
    assert not sig.exists()
    target.write_bytes(original + b' ')
    with pytest.raises(ValueError, match='does not match'):
        sign()
    assert request.call_count == 1
    target.write_bytes(original)
    request.side_effect = lambda *args: sig.write_bytes(up.ed25519.sign(seed, args[-1]))
    sign()
    with pytest.raises(ValueError, match='Already signed'):
        sign()
    assert request.call_count == 2
    sig.unlink()
    request.side_effect = lambda *args: sig.write_bytes(bytes(64))
    with pytest.raises(up.UpdateError):
        sign()
    sig.unlink()

    def changed_during_approval(*args):
        sig.write_bytes(up.ed25519.sign(seed, args[-1]))
        target.write_bytes(original + b' ')

    request.side_effect = changed_during_approval
    with pytest.raises(ValueError, match='does not match'):
        sign()


@pytest.mark.skipif(sys.platform != 'darwin', reason='Mac release owner only')
def test_owner_command_passes_only_the_reviewed_request(tmp_path):
    app = tmp_path / 'Sign Update.app'
    assert app.parent.suffix == '.noindex'
    exe = app / 'Contents/MacOS/SignUpdate'
    exe.parent.mkdir(parents=True)
    exe.touch()
    target = tmp_path / 'Release Å' / channel.INDEX
    data = b'fixture'
    with patch.object(signer.subprocess, 'run') as run:
        signer.request_approval(app, target, NEW, data)
        assert run.call_count == 2
        run.assert_called_with([exe.resolve(), '--sign-reviewed', target.absolute(), NEW,
                                hashlib.sha256(data).hexdigest(), channel.PIN.hex()], check=True)
        run.reset_mock()
        run.side_effect = subprocess.CalledProcessError(1, 'codesign')
        with pytest.raises(subprocess.CalledProcessError):
            signer.request_approval(app, target, NEW, data)
        assert run.call_count == 1


def test_job_and_mutation_barriers(tmp_path):
    import car_models
    import mmhq
    app = SimpleNamespace(JOB_THREAD={'t': None}, key_in_use=Mock(return_value=False),
                          DECRYPTS={'running': []}, SIGNIN={'status': 'idle'})
    manager = release.create(OLD, tmp_path, {}, '', app)
    lock, event = threading.RLock(), threading.Event()
    with manager.mutation(lock, event, '/api/update/restart') as allowed:
        assert allowed and not manager.busy_now()
        with manager.mutation(lock, event, '/api/patch') as posting:
            assert posting and manager.busy_now()
    for state, key, value in [(app.SIGNIN, 'status', 'waiting'), (app.DECRYPTS, 'running', [1]),
                              (car_models.DOWNLOAD, 'state', 'installing'), (mmhq.JOB, 'state', 'running')]:
        with patch.dict(state, {key: value}):
            assert manager.busy_now()
    app.key_in_use.return_value = True
    assert manager.busy_now()
    event.set()
    with manager.mutation(lock, event, '/api/patch') as allowed:
        assert not allowed


def test_interrupted_or_failed_trial_keeps_original(signed, tmp_path, monkeypatch):
    app, _, _ = signed
    app.check()
    app.install_now(NEW)
    app.check()
    original = tmp_path / 'original'
    boot.request(tmp_path, NEW)  # stale intent from an interrupted session
    calls = []
    def launch(exe, home, failed, **opts):
        calls.append((exe, failed))
        if len(calls) == 1:
            assert not (home / 'restart.json').exists()
            boot.request(home, NEW)
        return Mock(wait=Mock(return_value=boot.RESTART if len(calls) == 1 else 0)), 'nonce'
    monkeypatch.setattr(boot, '_launch', launch)
    monkeypatch.setattr(boot, '_healthy', lambda *args: False)
    monkeypatch.setattr(boot.bootstrap, 'stop', Mock())
    assert boot.supervise(tmp_path, SYSTEM, OLD, original) == 0
    assert len(calls) == 3 and calls[-1] == (original, NEW)
    assert boot.active(tmp_path).get('failed') == NEW and not boot.active(tmp_path).get('active')


def test_cleanup_preserves_unrecognized_download_record(signed, tmp_path):
    app, _, _ = signed
    path = tmp_path / 'downloads.json'
    path.write_bytes(b'other content')
    app.check()
    app.install_now(NEW)
    app.check()
    assert app.ready() and path.read_bytes() == b'other content'


def test_cleanup_window_counts_published_releases_not_installs():
    import build as packager
    rows = [('v1.63.1-dev.1', '2026-12-15T22:48:30Z'), ('v1.62.0-dev.1', '2026-12-14T20:36:11Z'),
            ('v1.64.0-dev.7', None), ('v1.64.0', '2026-12-16T00:00:00Z')]
    for i, version in enumerate(('1.64.0-dev.1', '1.64.0-dev.4', '1.64.1-dev.1', '1.65.0-dev.1',
                                 '1.67.0-dev.2', '1.67.0-dev.3', '1.68.0-dev.1')):
        assert packager.legacy_cleanup(version, rows) is (i < 5)
        rows.append(('v' + version, f'2026-12-{16+i}T00:00:00Z'))
        assert packager.legacy_cleanup(version, rows[::-1]) is (i < 5)
    assert packager.legacy_cleanup('1.67.0-dev.2', rows + rows)
    assert not packager.legacy_cleanup('1.63.1-dev.1', rows)
    assert not packager.legacy_cleanup('1.69.0-dev.1', [])


def test_cleanup_release_history_pages(tmp_path, monkeypatch):
    import build as packager
    version = '1.67.0-dev.1'
    monkeypatch.delenv('GARAGEDEV_RELEASE_HISTORY', raising=False)
    assert not packager.release_cleanup(version)
    history = tmp_path / 'history.json'
    monkeypatch.setenv('GARAGEDEV_RELEASE_HISTORY', str(history))
    anchor = dict(tag_name='v1.63.1-dev.1', published_at='2026-12-15T22:48:30Z', draft=False)
    updates = [dict(tag_name=f'v1.64.0-dev.{i}', published_at=f'2026-12-{16+i}T00:00:00Z',
                    draft=i == 5) for i in range(1, 6)]
    history.write_text(json.dumps([updates, [anchor]]))
    assert packager.release_cleanup(version)
    updates[-1]['draft'] = False
    history.write_text(json.dumps([updates, [anchor]]))
    assert not packager.release_cleanup(version)


def installed_slot(home, version, system, seed):
    slot = home / version
    root = slot / channel.bundle(system)
    exe = root / channel.TARGETS[system][2]
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b'engine')
    entry = dict(bytes=8, sha256='1'*64, tree=channel.tree_digest(root, system))
    index = signer.manifest(version, {channel.package(version, system): entry}, 'fixture')
    (slot / channel.INDEX).write_bytes(index)
    (slot / channel.SIGNATURE).write_bytes(up.ed25519.sign(seed, index))
    return exe


@pytest.mark.parametrize('system', list(channel.TARGETS))
@pytest.mark.parametrize('legacy', [True, False])
def test_retire_after_health_even_with_old_launcher(signed, tmp_path, monkeypatch, system, legacy):
    _, _, seed = signed
    if system.startswith('macos-'):
        assert tmp_path.suffix == '.noindex'
    home = tmp_path / ('.Garage Development Build.app.updates' if system.startswith('macos-') else '.garage-updates')
    stale = installed_slot(home, '1.59.5-dev.1', system, seed)
    skipped = installed_slot(home, '1.60.1-dev.8', system, seed)
    prior = installed_slot(home, OLD, system, seed)
    current = installed_slot(home, NEW, system, seed)
    future = installed_slot(home, '1.70.0-dev.1', system, seed)
    up.write_json(home / 'downloads.json', {'versions': [NEW, '1.60.1-dev.8', '1.70.0-dev.1', '../' + OLD]})
    monkeypatch.setattr(channel, 'check_bundle', lambda path: None)
    monkeypatch.setattr(sys, 'executable', str(current))
    monkeypatch.setattr(up, 'FROZEN', True)
    monkeypatch.setattr(release, 'LEGACY_CLEANUP', legacy)
    monkeypatch.setenv(boot.PROBE, 'abc')
    manager = release.ForkUpdater(NEW, tmp_path, home=home, system=system, auto=False)
    state = dict(active=NEW, previous=OLD)
    up.write_json(home / 'active.json', dict(active=OLD, failed=NEW))
    manager._cleanup()
    assert prior.exists() and stale.exists()
    def commit(_delay):
        assert prior.exists() and stale.exists()
        up.write_json(home / 'active.json', state)
    with patch.object(release.time, 'sleep', side_effect=commit), patch.object(up.Updater, '_loop') as check:
        manager._loop()
        check.assert_called_once()
    assert current.exists() and future.exists() and not prior.exists()
    assert not skipped.exists() and release._downloads(home) == {'1.70.0-dev.1'}
    assert stale.exists() is not legacy
    assert boot.active(home) == {'active': NEW}
    manager._cleanup()
    assert current.exists() and future.exists()


def test_cleanup_skips_unowned_and_modified_files(signed, tmp_path, monkeypatch):
    _, _, seed = signed
    home = tmp_path / '.garage-updates'
    current = installed_slot(home, NEW, SYSTEM, seed)
    outside = installed_slot(tmp_path, OLD, SYSTEM, seed)
    changed = installed_slot(home, '1.60.1-dev.1', SYSTEM, seed)
    changed.write_bytes(b'user data')
    extra = installed_slot(home, '1.60.1-dev.2', SYSTEM, seed)
    (extra.parent.parent / 'save').write_bytes(b'private')
    forged = installed_slot(home, '1.60.1-dev.3', SYSTEM, seed)
    (forged.parent.parent / channel.SIGNATURE).write_bytes(bytes(64))
    good = installed_slot(home, '1.60.1-dev.4', SYSTEM, seed)
    unknown = home / 'incoming-not-ours'
    unknown.mkdir()
    if sys.platform != 'win32':
        (home / OLD).symlink_to(tmp_path / OLD, target_is_directory=True)
    monkeypatch.setattr(release, 'LEGACY_CLEANUP', True)
    monkeypatch.setattr(up, 'FROZEN', True)
    manager = release.ForkUpdater(NEW, tmp_path, home=home, system=SYSTEM)
    up.write_json(home / 'active.json', dict(active=NEW, previous='../' + OLD))
    manager._cleanup()
    assert good.exists()
    monkeypatch.setattr(sys, 'executable', str(current))
    manager._cleanup()
    assert outside.exists() and changed.exists() and extra.exists() and forged.exists()
    assert unknown.exists() and not good.exists()


def test_cleanup_rechecks_selection_and_retries_locked_files(signed, tmp_path, monkeypatch):
    _, _, seed = signed
    home = tmp_path / '.garage-updates'
    current = installed_slot(home, NEW, SYSTEM, seed)
    prior = installed_slot(home, OLD, SYSTEM, seed)
    monkeypatch.setattr(up, 'FROZEN', True)
    monkeypatch.setattr(sys, 'executable', str(current))
    manager = release.ForkUpdater(NEW, tmp_path, home=home, system=SYSTEM)
    state = dict(active=NEW, previous=OLD)
    up.write_json(home / 'active.json', state)
    with patch.object(boot, 'active', side_effect=[state, dict(active=OLD)]):
        manager._cleanup()
    with patch.object(release.shutil, 'rmtree', side_effect=PermissionError()):
        manager._cleanup()
    assert prior.exists() and current.exists() and boot.active(home) == state
    manager._cleanup()
    assert current.exists() and not prior.exists()


def test_explicit_partial_release(signed, tmp_path, monkeypatch):
    gate = Mock()
    monkeypatch.setattr(signer.ui_compatibility, 'require_release', gate)
    _, payload, seed = signed
    commit = 'a' * 40
    record = dict(source='https://github.com/' + channel.REPO, version=NEW, sourceCommit=commit,
                  official=False, packages=json.loads(payload[channel.INDEX])['packages'],
                  tag='v' + NEW, updateTargets=[SYSTEM])
    (tmp_path / 'BUILD-INFO.json').write_text(json.dumps(record))
    for targets in (None, [], [SYSTEM, SYSTEM], ['unknown'], ['macos-arm64']):
        with pytest.raises(ValueError):
            signer.process(tmp_path, NEW, commit, 'Notes', targets=targets)
    other = tmp_path / channel.package(NEW, 'macos-arm64')
    other.write_bytes(b'unreviewed')
    with pytest.raises(ValueError, match='outside'):
        signer.process(tmp_path, NEW, commit, 'Notes', targets=[SYSTEM])
    other.unlink()

    def approve(app, target, version, index):
        assert json.loads(index)['updateTargets'] == [SYSTEM]
        (tmp_path / channel.SIGNATURE).write_bytes(up.ed25519.sign(seed, index))

    monkeypatch.setattr(signer, 'request_approval', approve)
    signer.process(tmp_path, NEW, commit, 'Notes', targets=[SYSTEM], owner_app=tmp_path)
    gate.assert_called_with(tmp_path / 'paired-editor', commit, NEW)
    for system in channel.TARGETS:
        assert bool(list(channel.release_candidates([row()], OLD, system, True))) == (system == SYSTEM)
    (tmp_path / NAME).unlink()
    with pytest.raises(FileNotFoundError):
        signer.process(tmp_path, NEW, commit, 'Notes', targets=[SYSTEM], verify=True)
