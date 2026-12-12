"""Trace the historical import timeout using only synthetic recovery fixtures."""
from pathlib import Path
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile


def compare():
    mode, data, version = sys.argv[1:]
    import app
    import windows_import_case as fixture
    if mode == 'native':
        threading.Thread(target=app.lifeline_watch,daemon=True).start()
        time.sleep(0.5)
    sess, slot, live, _ = fixture.session(Path(data), True)
    source = sess/'enc'/slot['file']
    original = (live/slot['file']).read_bytes()
    source.write_bytes(b'changed image'*512)
    helper = app.run_tool
    called = []
    def bounded(args, timeout=120):
        assert args[:2]==['poc.dt_local_saves','import']
        called.append(args[0])
        return helper(args,timeout=10)
    app.run_tool = bounded
    start = time.monotonic()
    try:
        app.import_slot(sess,slot,{'path':source,'reused':True})
        status='ready'
        assert (live/slot['file']).read_bytes()==source.read_bytes()
    except subprocess.TimeoutExpired as e:
        assert 'poc.dt_local_saves' in e.cmd and app.JOB['stage']=='importing'
        assert (live/slot['file']).read_bytes()==original
        status='timeout'
    print('RECOVERY',version,mode,'import',status,round(time.monotonic()-start,2),'helper calls',len(called),flush=True)
    assert status==('timeout' if version=='dev2' and mode=='native' else 'ready')
    assert len(called)==int(version=='dev2')
    assert (sess/'orig'/slot['file']).read_bytes()==original
    (Path(data)/'checked').touch()


def run(root, version):
    if version == 'dev5':
        archive,=Path('artifacts').glob('*windows-x64.zip')
    else:
        tag='1.59.5-dev.'+version[-1]
        url=f'https://github.com/zemabinks/save-garage/releases/download/v{tag}/GarageDevBuild-{tag}-windows-x64.zip'
        archive=root/'test.zip'
        urllib.request.urlretrieve(url,archive)
    expected={'dev2':'9c2bdd664c26aa9707ba847469f71a22125010d1d036e0a4c5867edddaa1d88c',
              'dev4':'f67d70ca03bb17c1fbc2dff015f30f672f2596da35b0005d1c026fb200109ab7',
              'dev5':'ba75f46a48cd10cb9af00ee937cfc2af407fd1ce9a1f99125a28bd62013a5560'}
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==expected[version]
    with zipfile.ZipFile(archive) as z:
        z.extractall(root)
    folder=root/'GarageDevBuild'
    vendor=folder/'_internal'/'vendor'
    for name in ('windows_import_case.py','windows_import_history.py'):
        shutil.copyfile(Path(__file__).with_name(name),vendor/name)
    for mode in ('browser','native'):
        data=root/mode
        data.mkdir()
        env=dict(os.environ,SAVEGARAGE_DATA=str(data),GARAGEDEV_DATA_DIR=str(data))
        if mode=='native':
            env.update(SAVEGARAGE_LIFELINE='stdin',SAVEGARAGE_SHELL='windows/1.0',SAVEGARAGE_DESKTOP='1')
        with subprocess.Popen([str(folder/'GarageEngine.exe'),'--mod','windows_import_history',mode,str(data),version],
                              cwd=folder, env=env, stdin=subprocess.PIPE if mode=='native' else subprocess.DEVNULL,
                              creationflags=subprocess.CREATE_NO_WINDOW if mode=='native' else 0) as p:
            try:
                assert p.wait(40)==0 and (data/'checked').is_file()
            except subprocess.TimeoutExpired:
                p.kill()
                raise


if __name__=='__main__':
    if getattr(sys,'frozen',False):
        compare()
    else:
        with tempfile.TemporaryDirectory() as td:
            for version in ('dev2','dev4','dev5'):
                version_dir=Path(td)/version
                version_dir.mkdir()
                run(version_dir,version)
