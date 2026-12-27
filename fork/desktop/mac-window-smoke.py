"""Start the shipped CFBundleExecutable with disposable data and verify its WebKit and service lifecycle."""
import os
from pathlib import Path
import plistlib
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request


def check(app):
    info = plistlib.loads((app / 'Contents/Info.plist').read_bytes())
    assert info['CFBundleExecutable'] == 'GarageDesktop' and not info.get('LSUIElement')
    with tempfile.TemporaryDirectory(dir=app.parent, prefix='window-check-') as name:
        folder = Path(name)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        conflicting = folder / 'must-not-be-used'
        profile = folder / 'profile'
        profile.mkdir()
        (profile / 'config.json').write_text('{"autoUpdate": false}', encoding='utf-8')
        env = dict(os.environ, SAVEGARAGE_PORT=str(port), GARAGEDEV_DATA_DIR=str(profile), SAVEGARAGE_DATA=str(conflicting),
                   HOME=str(folder), CFFIXED_USER_HOME=str(folder))
        for key in ('SAVEGARAGE_TOKEN', 'SAVEGARAGE_SHELL', 'SAVEGARAGE_UPDATE_TRIAL', 'SAVEGARAGE_UPDATE_CHOSEN',
                    'SAVEGARAGE_DEV_PREVIEW', 'SAVEGARAGE_DEV_WORKER_KEY', 'GITHUB_TOKEN', 'GH_TOKEN'):
            env.pop(key, None)
        log = folder / 'window.log'
        with log.open('wb') as output:
            shell = subprocess.Popen([app / 'Contents/MacOS' / info['CFBundleExecutable']], env=env,
                                     stdout=output, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 85
            while b'Native editor loaded in WebKit' not in log.read_bytes():
                if shell.poll() is not None or time.monotonic() >= deadline:
                    raise RuntimeError('The packaged window did not render the editor. ' + log.read_text(errors='replace')[-1000:])
                time.sleep(.25)
            url = f'http://127.0.0.1:{port}/api/state'
            try:
                urllib.request.urlopen(url, timeout=2).close()
            except urllib.error.HTTPError as error:
                assert error.code == 403
            else:
                raise AssertionError('The desktop service accepted an unauthenticated request')
        finally:
            if shell.poll() is None:
                shell.send_signal(signal.SIGTERM)
                shell.wait(timeout=10)
        deadline = time.monotonic() + 10
        while True:
            try:
                socket.create_connection(('127.0.0.1', port), timeout=.5).close()
            except OSError:
                break
            if time.monotonic() >= deadline:
                raise AssertionError('The owned engine remained after its window process exited')
            time.sleep(.2)
        assert not conflicting.exists(), 'An inherited data override escaped the selected development profile'
        print('Packaged native WebKit editor, profile isolation, token protection and engine shutdown passed.')


if __name__ == '__main__':
    check(Path(sys.argv[1]).resolve())
