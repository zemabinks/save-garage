"""Run a synthetic encrypted image through the packaged editor from WebView2 and Chrome."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import urllib.request
import zipfile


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
        if self.path != '/api/v1/jobs':
            self.send_error(404)
            return
        op = 'decrypt' if b'\r\n\r\ndecrypt\r\n' in data else 'encrypt'
        self.server.operations.append(op)
        self.send_body(json.dumps({'job_id': op}).encode())

    def do_GET(self):
        if self.path.endswith('/result'):
            self.send_body(self.server.results[self.path.split('/')[-2]], 'application/zip')
        elif self.path.startswith('/api/v1/jobs/'):
            self.send_body(b'{"status":"done"}')
        else:
            self.send_body(b'{}')

    def do_DELETE(self):
        self.send_body(b'{}')


def port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return str(sock.getsockname()[1])


def exercise(root, package, service, source, digest, mode):
    profile = root/('app data Å '+mode)
    profile.mkdir()
    (profile/'config.json').write_text(json.dumps({'serverUrl':'http://127.0.0.1:%s'%service.server_port, 'proxy':''}))
    http_port, debug = port(), port()
    env = dict(os.environ, SAVEGARAGE_DEV_WORKER_KEY='x'*40, GARAGEDEV_DATA_DIR=str(profile),
               SAVEGARAGE_DATA=str(profile), HTTPS_PROXY='http://127.0.0.1:1', ALL_PROXY='http://127.0.0.1:1',
               GARAGEDEV_WEBVIEW2_DEBUG_PORT=debug, SAVEGARAGE_PORT=http_port, NO_PROXY='127.0.0.1')
    exe = [str(package/'GarageDevBuild.exe')] if mode == 'native' else [str(package/'GarageEngine.exe'), '--no-browser']
    service.operations = []
    process = subprocess.Popen(exe, cwd=package, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        script = 'win-crypto-ui.cjs' if os.environ.get('TEST_WINDOW_CONTROLS') else 'win-crypto.cjs'
        subprocess.run(['node', 'fork/desktop/'+script, mode, http_port, debug, source, digest],
                       timeout=220, check=True)
        assert service.operations == ['decrypt','encrypt'], service.operations
    finally:
        if process.poll() is None:
            # Only the disposable test app, its children and its isolated profile.
            subprocess.run(['taskkill', '/pid', str(process.pid), '/T', '/F'], capture_output=True, timeout=20)
            process.wait(10)


def run(root):
    os.environ['SAVEGARAGE_DATA'] = str(root/'fixture')
    os.environ['GARAGEDEV_DATA_DIR'] = str(root/'fixture')
    from test_encrypted_saves import Backend, Api, image, money_jsav
    source = root/Api.NAME
    source.write_bytes(image())
    Backend(money_jsav()).decrypt(str(source), str(root/'decrypted'))
    decrypted = Path(shutil.make_archive(str(root/'d'), 'zip', root/'decrypted'))
    result = image()[:-1]+b'X'
    assert source.read_bytes() != result
    with zipfile.ZipFile(root/'e.zip','w') as archive:
        archive.writestr(Api.NAME, result)
    if len(sys.argv)>1:
        package=Path(sys.argv[1]).resolve()
    else:
        url='https://github.com/zemabinks/save-garage/releases/download/v1.59.5-dev.4/GarageDevBuild-1.59.5-dev.4-windows-x64.zip'
        archive=root/'dev4.zip'
        urllib.request.urlretrieve(url,archive)
        assert hashlib.sha256(archive.read_bytes()).hexdigest()=='f67d70ca03bb17c1fbc2dff015f30f672f2596da35b0005d1c026fb200109ab7'
        with zipfile.ZipFile(archive) as z:
            z.extractall(root)
        package=root/'GarageDevBuild'
    import windows_recovery_probe
    windows_recovery_probe.check(package)
    with ThreadingHTTPServer(('127.0.0.1',0), LocalService) as service:
        service.results={'decrypt':decrypted.read_bytes(),'encrypt':(root/'e.zip').read_bytes()}
        threading.Thread(target=service.serve_forever,daemon=True).start()
        try:
            for mode in ('browser','native'):
                exercise(root, package, service, source, hashlib.sha256(result).hexdigest(), mode)
        finally:
            service.shutdown()


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as td:
        run(Path(td))
