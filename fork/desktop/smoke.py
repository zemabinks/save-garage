"""Exercise the packaged executable against disposable data, never a player's saves."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]


def smoke(command, version):
    work=ROOT/'build_out/fork'; work.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='smoke-',dir=work) as td:
        data=Path(td)/'runtime'
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
        env=dict(os.environ, GARAGEDEV_DATA_DIR=str(data), SAVEGARAGE_DESKTOP='1', SAVEGARAGE_NO_BROWSER='1')
        for key in ['SAVEGARAGE_HOST','SAVEGARAGE_ALLOW','SAVEGARAGE_TOKEN','SAVEGARAGE_SHELL','SAVEGARAGE_UPDATE_TRIAL','SAVEGARAGE_UPDATE_CHOSEN','SAVEGARAGE_DEV_WORKER_KEY']:
            env.pop(key,None)
        log=Path(td)/'process.log'
        with log.open('wb') as output:
            p=subprocess.Popen([str(x) for x in command]+['--port',str(port),'--no-browser'],env=env,stdout=output,stderr=subprocess.STDOUT)
        base='http://127.0.0.1:'+str(port)
        def get(path):
            with urllib.request.urlopen(base+path,timeout=30) as r: return r.read()
        def post(path):
            with urllib.request.urlopen(urllib.request.Request(base+path,data=b'{}',headers={'Content-Type':'application/json'}),timeout=10) as r: return r.read()
        try:
            for _ in range(120):
                if p.poll() is not None: raise AssertionError('Packaged process exited: '+log.read_text(errors='replace', encoding='utf-8'))
                try:
                    state=json.loads(get('/api/state')); break
                except (OSError,ValueError): time.sleep(.5)
            else: raise AssertionError('Packaged app did not start: '+log.read_text(errors='replace', encoding='utf-8'))
            assert state['version']==version.split('-')[0]
            assert not state.get('hasSession') and not state.get('localEdit') and not state.get('slots')
            assert state['update']['mode']=='notify' and state['update']['why']=='fork_manual' and state['update']['auto'] is False
            with urllib.request.urlopen(base+'/',timeout=10) as response:
                html=response.read().decode('utf-8'); policy=response.headers['Content-Security-Policy']
            # HTML normalizes CRLF before applying CSP hashes. Verify the exact browser interpretation.
            import base64, hashlib, re
            scripts=re.findall(r'<script type="importmap">(.*?)</script>',html.replace('\r\n','\n'),re.S)
            assert scripts and all('sha256-'+base64.b64encode(hashlib.sha256(x.encode()).digest()).decode() in policy for x in scripts)
            assert "script-src 'self' 'sha256-" in policy and "script-src 'self' 'unsafe-inline'" not in policy
            assert 'Garage Development Build' in html and 'art/development-mark.svg' in html
            assert 'Based on Save Garage by NotHGM' in html and 'https://savegarage.dev/support' in html
            js=get('/app.js').decode()
            assert version+' · Downloads' in js and 'Manual updates' in js
            assert 'Car Editor Studio' in js and 'Change all plates' in js
            assert 'editor-example-runtime.js' in html and 'car-editor-models.js' in html
            get('/car-editor-models.js'); get('/editor-preview.js'); get('/viewer3d.js')
            models=json.loads(get('/api/mymods/hq'))
            assert models.get('state')!='running' and models.get('have',{}).get('cars',0)==0
            example=json.loads(get('/api/editor-example/state')); assert example['hasSession'] and len(example['slots'])>=1
            garage=json.loads(get('/api/editor-example/garage')); assert isinstance(garage,dict) and 'error' not in garage
            try: post('/api/editor-example/patch')
            except urllib.error.HTTPError as error: assert error.code in (403,405)
            else: raise AssertionError('Example accepted a mutation')
            try: post('/api/update/install')
            except urllib.error.HTTPError as error: assert error.code>=400
            else: raise AssertionError('A fork package must never install an official update')
            final=json.loads(get('/api/state')); assert not final.get('hasSession') and not final.get('slots')
            assert data.is_dir(), 'Runtime data override was not used'
            result=dict(status='passed',version=version,platform=sys.platform,nativeExecutable=str(command[0]),
                        checks=['startup','isolated disposable data','unofficial identity and legal credits','manual updates only',
                                'model installer','bulk plates','actual in-memory Edit and garage','example writes blocked','empty real session'])
            (work/'smoke-result.json').write_text(json.dumps(result,indent=2)+'\n', encoding='utf-8')
            print(json.dumps(result,indent=2))
        finally:
            if p.poll() is None:
                try: post('/api/quit')
                except OSError: pass
                try: p.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    p.kill(); p.wait(timeout=10)
            if p.returncode not in (0,None):
                print('Process diagnostic:',log.read_text(errors='replace', encoding='utf-8'),file=sys.stderr)


if __name__=='__main__':
    parser=argparse.ArgumentParser(); target=parser.add_mutually_exclusive_group(required=True)
    target.add_argument('--exe',type=Path); target.add_argument('--source',type=Path)
    parser.add_argument('--version',required=True); a=parser.parse_args()
    smoke([a.exe] if a.exe else [sys.executable,a.source],a.version)
