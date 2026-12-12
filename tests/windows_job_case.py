"""Compare dev.4 helper startup and mocked save jobs with and without the native stdin watchdog."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import zipfile

import app
import garlic


class LocalService(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_body(self, body, mime='application/json'):
        self.send_response(200)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        data = self.rfile.read(int(self.headers['Content-Length']))
        op = 'decrypt' if b'\r\n\r\ndecrypt\r\n' in data else 'encrypt'
        self.send_body(json.dumps({'job_id': op}).encode())

    def do_GET(self):
        if self.path.endswith('/result'):
            body = io.BytesIO()
            with zipfile.ZipFile(body, 'w') as archive:
                if '/decrypt/' in self.path:
                    archive.writestr('folder/test.bin', b'synthetic data')
                else:
                    archive.writestr('image', b'*' * 8192)
            self.send_body(body.getvalue(), 'application/zip')
        elif self.path.endswith('/stats'):
            self.send_body(b'{}')
        else:
            self.send_body(b'{"status":"done"}')

    def do_DELETE(self):
        self.send_body(b'{}')


mode = sys.argv[1]
print('PROBE start', mode, flush=True)
if mode == 'native':
    threading.Thread(target=app.lifeline_watch, daemon=True).start()
    time.sleep(.4)

server = ThreadingHTTPServer(('127.0.0.1', 0), LocalService)
threading.Thread(target=server.serve_forever, daemon=True).start()
api = garlic.Garlic(server='http://127.0.0.1:%s' % server.server_port, key='x'*32, proxy='')
for name, cmd in [('helper', app.py_cmd('tiny_child')), ('curl', [api.curl, '--version'])]:
    for kind, stream in [('default', None), ('isolated', subprocess.DEVNULL)]:
        start = time.monotonic()
        try:
            outcome = subprocess.run(cmd, stdin=stream, timeout=5, capture_output=True, creationflags=app.NOWIN).returncode
        except subprocess.TimeoutExpired:
            outcome = 'timeout'
        print('PROBE', mode, name, kind, outcome, round(time.monotonic()-start, 2), flush=True)

start = time.monotonic()
print('PROBE', mode, 'reachable', api.reachable(), round(time.monotonic()-start, 2), flush=True)
data = Path(os.environ['GARAGEDEV_DATA_DIR'])
source = data/'image'
source.write_bytes(b'?'*8192)
workspace = data/'workspace.zip'
with zipfile.ZipFile(workspace, 'w') as archive:
    archive.writestr('test.bin', b'synthetic data')
api.encrypt(str(workspace), '1234567890abcdef', str(data/'out'))
assert (data/'out').read_bytes() == b'*'*8192
print('PROBE', mode, 'encrypt OK', flush=True)
folder = api.decrypt(str(source), str(data/'extracted'))
assert (Path(folder)/'test.bin').read_bytes() == b'synthetic data'
print('PROBE', mode, 'decrypt OK', flush=True)
server.shutdown()
server.server_close()
