"""Check the frozen app's result download with the host's real curl and loopback HTTP."""
import contextlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'engine'))
import garlic

image = b'local fixture result' * 100
payload = io.BytesIO()
with zipfile.ZipFile(payload, 'w') as archive:
    archive.writestr('image', image)
body = payload.getvalue()
requests = []

class LocalResult(BaseHTTPRequestHandler):
    def do_GET(self):
        requests.append(self.path)
        if self.path != '/api/v1/jobs/cwd-fixture/result':
            self.send_error(404)
            return
        status = 502 if len(requests) == 1 else 200
        content = b'temporary local error' if status == 502 else body
        self.send_response(status)
        self.send_header('Content-Type', 'text/plain' if status == 502 else 'application/zip')
        self.send_header('Content-Length', str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, fmt, *args):
        pass

with tempfile.TemporaryDirectory() as work, ThreadingHTTPServer(('127.0.0.1', 0), LocalResult) as server:
    process_dir = Path(work).resolve() / 'runner'
    process_dir.mkdir()
    folder = Path(work).resolve() / 'Résultats sauvegardés 名前'
    target = folder / 'out.img.zip'
    client = garlic.Garlic(f'http://127.0.0.1:{server.server_port}', 'x' * 32, '')
    client.RESULT_WAITS = (0.01,) * 5
    client.RESULT_TRIES = 2
    if os.name == 'nt':
        assert garlic.CURL_RELATIVE and Path(client.curl).name.lower() == 'curl.exe'
    invocations = []
    def record(event, values):
        if event == 'subprocess.Popen':
            command = values[1]
            if isinstance(command, (list, tuple)) and '-o' in command:
                invocations.append((Path(values[2]).resolve(), command[command.index('-o') + 1]))
            elif isinstance(command, str) and ' -o ' in command:
                # On Windows CPython's Popen audit reports the quoted command line.
                assert command.endswith(' -o ' + target.name), 'Unexpected curl -o argument'
                invocations.append((Path(values[2]).resolve(), target.name))
    sys.addaudithook(record)
    worker = threading.Thread(target=server.serve_forever)
    worker.start()
    try:
        # Windows uses the application's own default. On POSIX, exercise its relative-path branch.
        relative = contextlib.nullcontext() if os.name == 'nt' else patch.object(garlic, 'CURL_RELATIVE', True)
        with relative, contextlib.chdir(process_dir), patch.dict(os.environ, {'NO_PROXY':'127.0.0.1', 'no_proxy':'127.0.0.1'}):
            given, cwd = garlic.curl_file(str(target))
            assert given == target.name and Path(cwd).resolve() == folder
            client._result('cwd-fixture', str(target))
        assert requests == ['/api/v1/jobs/cwd-fixture/result'] * 2
        assert invocations == [(folder, target.name)] * 2, invocations
        assert not list(process_dir.iterdir())
        assert target.read_bytes() == body
        with zipfile.ZipFile(target) as archive:
            assert archive.read('image') == image
        print(json.dumps({'system':sys.platform, 'curl':Path(client.curl).name, 'http':[502,200],
                          'realSubprocesses':len(invocations), 'relativeOutput':given, 'unicodeFolder':True,
                          'archiveBytes':len(body), 'extractedBytes':len(image), 'processCwdEmpty':True}))
    finally:
        server.shutdown()
        worker.join(timeout=10)
        assert not worker.is_alive()
