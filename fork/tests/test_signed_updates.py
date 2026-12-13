"""The isolated fork channel cannot authorize official or unsigned package installation."""
import hashlib
import io
import json
from pathlib import Path
import secrets
import stat
import subprocess
import sys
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


def test_prepare_and_verify_owner_release(signed, tmp_path, monkeypatch):
    _, payload, seed = signed
    commit = 'a' * 40
    record = dict(source='https://github.com/' + channel.REPO, version=NEW, sourceCommit=commit,
                  official=False, packages=json.loads(payload[channel.INDEX])['packages'])
    info = tmp_path / 'BUILD-INFO.json'
    info.write_text(json.dumps(record))
    with pytest.raises(FileNotFoundError):
        signer.process(tmp_path, NEW, commit, 'Reviewed notes')
    monkeypatch.setattr(channel, 'TARGETS', {SYSTEM: channel.TARGETS[SYSTEM]})
    signer.process(tmp_path, NEW, commit, 'Reviewed notes')
    with pytest.raises(FileExistsError):
        signer.process(tmp_path, NEW, commit, 'Reviewed notes')
    index = (tmp_path / channel.INDEX).read_bytes()
    signature = tmp_path / channel.SIGNATURE
    signature.write_bytes(up.ed25519.sign(seed, index))
    signer.process(tmp_path, NEW, commit, 'Reviewed notes', verify=True)
    with pytest.raises(ValueError):
        signer.process(tmp_path, NEW, commit, 'Different notes', verify=True)
    signature.write_bytes(bytes(64))
    with pytest.raises(up.UpdateError):
        signer.process(tmp_path, NEW, commit, 'Reviewed notes', verify=True)


def test_one_prompt_release_retry_and_verify(signed, tmp_path, monkeypatch):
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
        signer.process(tmp_path, NEW, commit, 'Reviewed notes', owner_app=app)

    with pytest.raises(subprocess.CalledProcessError):
        sign()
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
