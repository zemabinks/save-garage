"""Serve the real Connect screen with synthetic Windows profiles. No UAC or PS5 calls."""
from http.server import ThreadingHTTPServer
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root / name) for name in ('engine', 'vendor')]


def run(folder, script):
    os.environ.update(SAVEGARAGE_DATA=folder, SAVEGARAGE_SHELL='windows/1.0')
    import app
    app.LINE.warm = lambda: None
    app.garlic_health = lambda: {}
    app.update_state = lambda: {}
    app.winfirewall.supported = lambda: True
    app.winfirewall.status = lambda program: app.winfirewall.evaluate(
        {'profiles': [{'category': 'Private'}]}, program)
    def unexpected(*args, **kwargs):
        raise AssertionError('The UI test must intercept this request')
    app.winfirewall.allow = app.winfirewall.disable_blocks = app.discover = unexpected
    with ThreadingHTTPServer(('127.0.0.1', 0), app.H) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            subprocess.run(['node', str(script),
                            'http://127.0.0.1:%s' % server.server_port], check=True, timeout=100)
        finally:
            server.shutdown()


if __name__ == '__main__':
    for test in ('windows-setup-gui.cjs', 'xbox-preview-gui.cjs'):
        with tempfile.TemporaryDirectory() as temp:
            run(temp, Path(__file__).with_name(test))
