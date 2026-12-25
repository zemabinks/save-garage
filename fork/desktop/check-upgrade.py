"""Build two real disposable packages with an ephemeral pin and a loopback-only release feed."""
from contextlib import ExitStack, contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'engine'))
import fork_channel as channel
import sign_updates as signer
import updater as up

SYSTEM = channel.target()
OUTPUT = ROOT / 'build_out/fork/upgrade-check'
# Both disposable builds must use the upstream version in this checkout.
UPSTREAM = re.search(r"^VERSION = '([0-9]+\.[0-9]+\.[0-9]+)'", (ROOT / 'engine/app.py').read_text(encoding='utf-8'), re.M).group(1)
OLD, NEW = UPSTREAM + '-dev.9', UPSTREAM + '-dev.10'


def port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def wait(test, seconds=100):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if value := test():
                return value
        except (OSError, ValueError):
            pass
        time.sleep(.25)
    raise RuntimeError('Timed out waiting for ' + str(test))


class Feed(BaseHTTPRequestHandler):
    files = {'/feed': b'[]'}
    downloads = 0

    def log_message(self, *args):
        pass

    def do_GET(self):
        data = self.files.get(self.path)
        if data is None:
            self.send_error(404)
            return
        if isinstance(data, Path):
            Feed.downloads += 1
            data = data.read_bytes()
        self.send_response(200)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def replace(path, before, after):
    text = path.read_text(encoding='utf-8')
    assert text.count(before) == 1, before
    path.write_text(text.replace(before, after), encoding='utf-8', newline='\n')


def packages(tmp, base, native_port):
    # All substitutions live in a throwaway clone. No production trust or feed overrides.
    clone = tmp / 'source'
    subprocess.run(['git', 'clone', '--quiet', '--no-local', '--depth', '1', '--no-checkout', str(ROOT), str(clone)], check=True)
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    subprocess.run(['git', 'checkout', '-q', '--detach', commit], cwd=clone, check=True)
    seed = secrets.token_bytes(32)
    path = clone / 'fork/desktop/fork_channel.py'
    replace(path, 'PIN = None' if not channel.PIN else "PIN = bytes.fromhex('%s')" % channel.PIN.hex(),
            "PIN = bytes.fromhex('%s')" % up.ed25519.public_key(seed).hex())
    channel.PIN = up.ed25519.public_key(seed)
    replace(path, "RELEASES = 'https://github.com/' + REPO + '/releases'", 'RELEASES = ' + repr(base))
    replace(path, "FEED = 'https://api.github.com/repos/' + REPO + '/releases?per_page=30'", 'FEED = ' + repr(base + '/feed'))
    # Only the disposable native test window on this port clicks automatically. The browser test uses Playwright.
    with (clone / 'ui/app.js').open('a', encoding='utf-8') as f:
        f.write("""
if (location.port === '%s') {
  const timer = setInterval(() => {
    // A brand new profile can offer optional model setup before the update check returns.
    const close = document.querySelector('dialog[open] [data-cm-close]');
    if (close) { close.click(); return; }
    const button = document.querySelector('#update-dlg[open] [data-act="update-go"]:enabled');
    if (!button) return;
    if (button.textContent.trim() === 'Restart') clearInterval(timer);
    button.click();
  }, 400);
}
""" % native_port)
    # A test-only startup failure after a genuine signed download, before health confirmation.
    replace(clone / 'fork/desktop/fork_release.py', '    def listening(self):', """    def listening(self):
        if self.trial and (self.dir.parent / 'fail-probe').is_file():
            raise SystemExit(29)""")
    out = clone / 'build_out/fork/release'
    for version in (OLD, NEW):
        print('Building disposable', version, SYSTEM, flush=True)
        subprocess.run([sys.executable, 'fork/desktop/build.py', '--version', version],
                       cwd=clone, check=True, timeout=1500)
    name = channel.package(NEW, SYSTEM)
    entry = signer.inspect_package(out / name, NEW, SYSTEM, commit)
    index = signer.manifest(NEW, {name: entry}, 'Signed upgrade test')
    items = {name: out / name, channel.INDEX: index, channel.SIGNATURE: up.ed25519.sign(seed, index)}
    assets = []
    for filename, data in items.items():
        assets.append(dict(name=filename, state='uploaded', size=data.stat().st_size if isinstance(data, Path) else len(data)))
        Feed.files['/download/v' + NEW + '/' + filename] = data
    Feed.files['/feed'] = json.dumps([dict(tag_name='v'+NEW, prerelease=True, draft=False, assets=assets)]).encode()
    # A previous signed cache entry must survive a failed upgrade and disappear
    # on success. Use the same old package without building another release.
    old_name = channel.package(OLD, SYSTEM)
    old_entry = signer.inspect_package(out / old_name, OLD, SYSTEM, commit)
    old_index = signer.manifest(OLD, {old_name: old_entry}, 'Previous engine')
    return out, old_index, up.ed25519.sign(seed, old_index)


def environment(root, number):
    data = root / 'disposable profile'
    env = dict(os.environ, SAVEGARAGE_PORT=str(number), SAVEGARAGE_NO_BROWSER='1', SAVEGARAGE_DESKTOP='1',
               GARAGEDEV_DATA_DIR=str(data), SAVEGARAGE_DATA=str(data), SAVEGARAGE_ASSET_GRANT_URL='off')
    for key in ('SAVEGARAGE_TOKEN', 'SAVEGARAGE_SHELL', 'SAVEGARAGE_LIFELINE', 'SAVEGARAGE_HOST',
                'SAVEGARAGE_ALLOW', 'SAVEGARAGE_DEV_WORKER_KEY'):
        env.pop(key, None)
    return env


def sentinels(root):
    data = root / 'disposable profile'
    files = {}
    for name in ('originals/slot', 'backups/slot', 'edits/draft', 'presets/example', 'models/part.glb', 'private/test'):
        path = data / name
        path.parent.mkdir(parents=True, exist_ok=True)
        files[path] = secrets.token_bytes(128)
    files[data / 'config.json'] = json.dumps({'autoUpdate': True, 'testLocation': str(data / 'models')}).encode()
    for path, content in files.items():
        path.write_bytes(content)
    return files


@contextmanager
def engine(root, app):
    number = port()
    base = 'http://127.0.0.1:' + str(number)

    def api(path='/api/state', body=None):
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(base + path, data=data, headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(request, timeout=4) as reply:
            return json.load(reply)

    with (root / 'browser.log').open('ab') as log:
        proc = subprocess.Popen([app / channel.TARGETS[SYSTEM][2], '--no-browser'], env=environment(root, number),
                                stdout=log, stderr=subprocess.STDOUT)
        try:
            wait(lambda: api()['update'])
            yield base, api
        except Exception:
            try:
                status = api()['update']
                print({k: status.get(k) for k in ('current', 'latest', 'status', 'phase', 'error', 'progress')})
            except (OSError, ValueError):
                pass
            print((root / 'browser.log').read_text(encoding='utf-8', errors='replace')[-1800:])
            raise
        finally:
            if proc.poll() is None:
                try:
                    api('/api/quit', {})
                except (OSError, ValueError):
                    pass
                try:
                    proc.wait(15)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    raise


def browser(root, app, home):
    start = Feed.downloads
    with engine(root, app) as (base, api):
        wait(lambda: api()['update']['action'] == 'install')
        assert Feed.downloads == start
        subprocess.run(['node', ROOT / 'fork/desktop/gui/upgrade.cjs', base, OLD, NEW, OUTPUT],
                       check=True, timeout=300)
        u = api()['update']
        assert u['current'] == NEW and u['installed'] == NEW
        assert up.read_json(home / 'active.json')['active'] == NEW
        wait(lambda: not (home / OLD).exists())
    with engine(root, app) as (_, api):
        assert api()['update']['current'] == NEW
    assert Feed.downloads == start + 1
    print('Browser upgrade and reopening the original launcher passed', SYSTEM, flush=True)


def rollback(root, app, home):
    (home.parent / 'fail-probe').touch()
    with engine(root, app) as (_, api):
        wait(lambda: api()['update']['action'] == 'install')
        api('/api/update/install', dict(version=NEW))
        wait(lambda: api()['update']['action'] == 'restart')
        api('/api/update/restart', dict(version=NEW))
        wait(lambda: api()['update']['error'] == 'start_failed')
        u = api()['update']
        assert u['current'] == OLD and not u['installed'] and u['action'] == 'download'
        assert not up.read_json(home / 'active.json').get('active')
        assert (home / OLD / channel.bundle(SYSTEM) / channel.TARGETS[SYSTEM][2]).is_file()
    print('Unhealthy first start recovered to', OLD, SYSTEM, flush=True)


def native(root, app, home, number):
    windows = os.name == 'nt'
    exe = app / ('GarageDevBuild.exe' if windows else 'Contents/MacOS/GarageDesktop')
    with (root / 'native.log').open('wb') as log:
        proc = subprocess.Popen([exe], env=environment(root, number), stdout=log, stderr=subprocess.STDOUT)
        try:
            def committed():
                state = up.read_json(home / 'active.json') or {}
                if proc.poll() is not None or state.get('failed'):
                    raise RuntimeError('Native startup or health check failed')
                return state.get('active') == NEW
            wait(committed, 210)
            wait(lambda: not (home / OLD).exists())
            time.sleep(3)
            assert proc.poll() is None
            if not windows:
                wait(lambda: (root / 'native.log').read_bytes().count(b'Native editor loaded in WebKit') >= 2, 35)
        except Exception:
            print('Native window exit', proc.poll(), 'downloads', Feed.downloads,
                  'files', [x.name for x in home.iterdir()] if home.is_dir() else [])
            raise
        finally:
            if proc.poll() is None:
                if windows:
                    subprocess.run(['powershell', '-NoProfile', '-Command',
                                    '(Get-Process -Id %d).CloseMainWindow()' % proc.pid], check=True)
                else:
                    proc.send_signal(signal.SIGTERM)
                proc.wait(20)
    print('Native window installed and restarted', SYSTEM, flush=True)


def run():
    assert SYSTEM in channel.TARGETS
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / 'build_out', prefix='up-', suffix='.noindex') as name, \
            ThreadingHTTPServer(('127.0.0.1', 0), Feed) as server, ExitStack() as cleanup:
        server.daemon_threads = True
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        cleanup.callback(server.shutdown)
        tmp = Path(name)
        number = port()
        out, old_index, old_signature = packages(tmp, 'http://127.0.0.1:%s' % server.server_port, number)
        cases = ['browser', 'rollback']
        if sys.platform in ('win32', 'darwin'):
            cases.append('native')
        for case in cases:
            root = tmp / (case + ' custom Å')
            root.mkdir()
            installed = case == 'native' and os.name == 'nt'
            if installed:
                app = root / 'Installed'
                setup = out / (channel.package(OLD, SYSTEM)[:-4] + '-setup.exe')
                subprocess.run([setup, '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/SP-', '/DIR=' + str(app)], check=True)
            else:
                app = channel.extract(out / channel.package(OLD, SYSTEM), root, OLD, SYSTEM)
            home = root / ('.' + app.name + '.updates') if sys.platform == 'darwin' else app / '.garage-updates'
            home.mkdir(mode=0o700, exist_ok=True)
            slot = home / OLD
            slot.mkdir()
            channel.extract(out / channel.package(OLD, SYSTEM), slot, OLD, SYSTEM)
            (slot / channel.INDEX).write_bytes(old_index)
            (slot / channel.SIGNATURE).write_bytes(old_signature)
            files = sentinels(root)
            try:
                if case == 'native':
                    native(root, app, home, number)
                else:
                    (browser if case == 'browser' else rollback)(root, app, home)
                assert all(file.read_bytes() == data for file, data in files.items())
            finally:
                if installed:
                    subprocess.run([app / 'unins000.exe', '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART'], check=True)
        print('PASS', SYSTEM, cases, 'profile bytes preserved', flush=True)


if __name__ == '__main__':
    run()
