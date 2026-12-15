"""Run the actual editor against a synthetic download. No console, backups or external services."""
from pathlib import Path
import tempfile
import threading
import subprocess
import sys
import os
from http.server import ThreadingHTTPServer

root = Path.cwd()
sys.path[:0] = [str(root / name) for name in ('engine', 'tests', 'vendor')]
from test_platforms import money_jsav


def run(folder):
    os.environ['SAVEGARAGE_DATA'] = str(folder)
    import app
    from test_recovery import CONSOLE
    app.DATA = folder
    app.G.key = 'test'
    # Stand in for the console-only steps. Save edits and serving the JSAV use the real engine.
    app.job_send_prep = lambda *a: app.stage('send_ready')
    app.send_prep_state = lambda: {'pending': 0, 'copies': []}
    app.LINE.warm = lambda: None
    app.backup_ready = lambda *a, **k: True
    app.date_edited = lambda *a: None
    app.fresh_revision = lambda *a: None
    app.prepare_encrypt = lambda *a: None
    app.garlic_state = lambda: {'signedIn': True}
    app.garlic_health = lambda: {}
    app.update_state = lambda: {}
    slots = []
    for i, name in enumerate(('sdimg_SAVEDATASARC0013', 'sdimg_sce_sdmemory')):
        d = folder / 'dec' / name
        d.mkdir(parents=True)
        (d / app.inner_name(name)).write_bytes(money_jsav(cash=100 + i))
        slots.append(app.read_slot(name, d, standalone=True))
    app.STATE.update(console=CONSOLE, paired=True, user={'id': 'test', 'name': 'Test'}, users=[], title='Test',
                     entryId=1, session=str(folder), selectionId='synthetic', slots=slots, fileCount=2, localEdit=False)
    with ThreadingHTTPServer(('127.0.0.1', 0), app.H) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            # Slow Intel Mac runners need time for the complete multi-page export and reimport journey.
            # Keep each browser action bounded by its existing 30-second timeout.
            subprocess.run(['node', str(Path(__file__).with_suffix('.cjs')),
                            'http://127.0.0.1:%s' % server.server_port, str(folder)], check=True, timeout=480 if sys.platform == 'darwin' else 160)
        finally:
            server.shutdown()


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as temp:
        run(Path(temp))
