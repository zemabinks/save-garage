"""Exercise the packaged executable against disposable data, never a player's saves."""
import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]


def smoke(command, version, models=False, gui=None, evidence=None):
    work=ROOT/'build_out/fork'; work.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='Studio Å test ',dir=work) as td:
        data=Path(td)/'runtime'
        data.mkdir()
        (data/'config.json').write_text('{"autoUpdate": false}', encoding='utf-8')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
        env=dict(os.environ, GARAGEDEV_DATA_DIR=str(data), SAVEGARAGE_DATA=str(data), SAVEGARAGE_DESKTOP='1', SAVEGARAGE_NO_BROWSER='1')
        for key in ['SAVEGARAGE_HOST','SAVEGARAGE_ALLOW','SAVEGARAGE_TOKEN','SAVEGARAGE_SHELL','SAVEGARAGE_UPDATE_TRIAL','SAVEGARAGE_UPDATE_CHOSEN',
                    'SAVEGARAGE_DEV_PREVIEW','SAVEGARAGE_DEV_WORKER_KEY','GITHUB_TOKEN','GH_TOKEN']:
            env.pop(key,None)
        if sys.platform == 'win32' and len(command) == 1:
            # Exercise the actual frozen engine without shipping a test module
            # or writing to the installer, user's library or distributable.
            exe = Path(command[0])
            probe = Path(td)/'probe'
            shutil.copytree(exe.parent, probe)
            shutil.copyfile(ROOT/'tests/windows_import_case.py', probe/'_internal/vendor/windows_import_case.py')
            test_data = Path(td)/'test'
            test_data.mkdir()
            check_env = dict(env, GARAGEDEV_DATA_DIR=str(test_data), SAVEGARAGE_DATA=str(test_data))
            # Match the native launcher's open stdin. subprocess.run would close
            # the pipe before the helper starts and conceal a Windows startup hang.
            with subprocess.Popen([str((probe/exe.name).resolve()), '--mod', 'windows_import_case', str(test_data)],
                                  cwd=test_data, env=check_env, stdin=subprocess.PIPE,
                                  creationflags=subprocess.CREATE_NO_WINDOW) as child:
                try:
                    code = child.wait(timeout=60)
                except subprocess.TimeoutExpired:
                    child.kill()
                    raise
                if code or not (test_data/'passed').is_file():
                    raise RuntimeError(f'Windows helper or import test ended early (exit {code})')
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
            u = state['update']
            assert u['current'] == version and not u.get('installed')
            assert u['auto'] is False, 'The engine did not read the isolated smoke-test profile'
            # Source runs and all unprovisioned builds are notification-only.
            signed = (ROOT / 'fork/desktop/fork_channel.py').read_text(encoding='utf-8').find('\nPIN = bytes.fromhex(') >= 0
            if signed and len(command) == 1 and Path(command[0]).name != 'GarageDevBuild.exe':
                assert u['mode'] == 'install' and u['why'] is None, u
            else:
                assert u['mode'] == 'notify' and u['why'] == 'fork_manual', u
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
            assert 'https://github.com/zemabinks/save-garage/releases' in js
            assert 'Download and install' in js and 'Open the download page' in js and 'Check automatically' in js
            assert 'Car Editor Studio' in js and 'Change plates on many cars' in js and 'gaBulkPlateBar' not in js
            assert 'PlateGallery' in get('/plate-preview.js').decode()
            if sys.platform == 'win32' and len(command) == 1:
                # Check that the packaged discovery module loads and returns within
                # its deadline. Only contact loopback, without broadcasting or pairing.
                assert 'fw-setup-allow' in js
                probe = urllib.request.Request(base+'/api/console', data=b'{"host":"127.0.0.1"}',
                                               headers={'Content-Type':'application/json'})
                try:
                    urllib.request.urlopen(probe, timeout=10).close()
                except urllib.error.HTTPError as error:
                    assert json.load(error)['error'] == 'console_not_found'
                else:
                    raise AssertionError('Unexpected console on the test machine')
                print('Packaged Windows PS5 loopback check passed')
            assert 'editor-example-runtime.js' in html and 'car-editor-models.js' in html
            get('/car-editor-models.js'); get('/editor-preview.js'); get('/viewer3d.js')
            model_status=json.loads(get('/api/mymods/hq'))
            assert model_status.get('state')!='running' and model_status.get('have',{}).get('cars',0)==0
            example=json.loads(get('/api/editor-example/state')); assert example['hasSession'] and len(example['slots'])>=1
            # The sandbox resets sessionStorage on navigation, so even one version mismatch loops forever.
            assert example['version'] == example['update']['current'] == version
            assert f'src="app.js?v={version}"' in get('/?editor-example=1').decode()
            garage=json.loads(get('/api/editor-example/garage')); assert isinstance(garage,dict) and 'error' not in garage
            try: post('/api/editor-example/patch')
            except urllib.error.HTTPError as error: assert error.code in (403,405)
            else: raise AssertionError('Example accepted a mutation')
            try: post('/api/update/install')
            except urllib.error.HTTPError as error: assert error.code>=400
            else: raise AssertionError('A fork package must never install an official update')
            if gui:
                assert not (data/'car-editor/cache/mm-hq.zip').exists()
                report = work / ('model-gui-' + evidence + '.json')
                selected = Path(td)/'Selected model drive'
                selected.mkdir()
                subprocess.run(['node', str(ROOT/'fork/desktop/model-gui.cjs'), base, gui, str(report), str(selected)],
                               cwd=ROOT, check=True, timeout=5400)
                assert json.loads(report.read_text(encoding='utf-8'))['status'] == 'passed'
            if models or gui:
                # Opt-in native release gate: use the actual packaged API and the pinned public archive.
                # Disposable model data belongs to this test only; a user's profile is never opened.
                if not gui:
                    post('/api/mymods/hq/download')
                deadline=time.monotonic()+1200
                last=None; report_at=0
                while True:
                    model_status=json.loads(get('/api/mymods/hq'))
                    stage=(model_status['state'],model_status.get('stage'))
                    if stage!=last or time.monotonic()>=report_at:
                        print('Model installation:',json.dumps({k:model_status.get(k) for k in ('state','stage','done','total','error','have')}),flush=True)
                        last=stage; report_at=time.monotonic()+20
                    if model_status['state']!='running': break
                    assert p.poll() is None, 'Packaged app exited during model installation'
                    assert time.monotonic()<deadline, 'Native model installation timed out'
                    time.sleep(.5)
                if model_status['state'] != 'done':
                    raise AssertionError('Native model installation failed: ' + get('/api/mymods/hq/diagnostics').decode())
                assert model_status['packState']=='current' and model_status['have']=={'cars':184,'files':13553}, model_status['have']
                index=json.loads(get('/mm-hq/index.json'))
                assert index['fitment']['rim_offset']['n']==6
                assert all(x in index['fitment'] for x in ('rim_offset_f','rim_offset_r','camber','rim_size'))
                asset=index['cars'][index['fitment']['rim_offset']['m']]
                assert get('/mm-hq/'+asset+'.glb')[:4]==b'glTF'
                cached=(selected/'Garage Studio Models' if gui else data/'car-editor')/'cache/mm-hq.zip'
                assert cached.stat().st_size==3600454858
                digest=hashlib.sha256()
                with cached.open('rb') as archive:
                    while chunk:=archive.read(1<<20): digest.update(chunk)
                assert digest.hexdigest()=='ad5e2df630333317a8cc7a93b8e42709aba1eb371f0cce2b2e9c46029c9e23e7'
            final=json.loads(get('/api/state')); assert not final.get('hasSession') and not final.get('slots')
            assert data.is_dir(), 'Runtime data override was not used'
            result=dict(status='passed',version=version,platform=sys.platform,nativeExecutable=str(command[0]),
                        checks=['startup','isolated disposable data','unofficial identity and legal credits','fork-only updates and explicit consent',
                                'model installer','bulk plates','actual in-memory Edit and garage','example writes blocked','empty real session'])
            if models or gui:
                result['checks']+=['live HTTPS model download through ' + ('pink GUI button from ' + gui if gui else 'packaged API'),'complete pinned archive size and SHA-256',
                                   '184 cars and 13553 files imported','front/rear fitment and six rim offsets indexed','installed GLB served']
                result['models']={**model_status['have'],'archiveBytes':cached.stat().st_size,'sha256':digest.hexdigest()}
            (work/('smoke-result-' + evidence + '.json' if evidence else 'smoke-result.json')).write_text(json.dumps(result,indent=2)+'\n', encoding='utf-8')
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
    parser.add_argument('--version',required=True)
    parser.add_argument('--models',action='store_true',help='Download and fully install the pinned model pack in disposable test data')
    parser.add_argument('--gui', choices=['main', 'preview'], help='Run the full pink-button installation using the installed Chrome browser')
    parser.add_argument('--evidence', choices=['mac', 'linux', 'portable', 'installed'], help='Keep native results for each packaging form')
    a=parser.parse_args()
    if a.gui and not a.evidence: parser.error('--gui requires --evidence')
    smoke([a.exe] if a.exe else [sys.executable,a.source],a.version,a.models,a.gui,a.evidence)
