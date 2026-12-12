"""Run against a temporary copy of the public, hash-pinned Windows package."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile

with tempfile.TemporaryDirectory() as td:
    root = Path(td)
    archive, = list(Path('build_out/fork/release').glob('*windows-x64.zip'))
    with zipfile.ZipFile(archive) as z:
        z.extractall(root)
    exe, = list(root.rglob('GarageEngine.exe'))
    vendor = exe.parent/'_internal'/'vendor'
    shutil.copyfile(Path(__file__).with_name('windows_job_case.py'), vendor/'windows_job_case.py')
    (vendor/'tiny_child.py').write_text('print("OK")\n')
    failed = []
    for mode in ('browser', 'native'):
        data = root/mode
        data.mkdir()
        env = dict(os.environ, GARAGEDEV_DATA_DIR=str(data), SAVEGARAGE_DATA=str(data), NO_PROXY='127.0.0.1')
        if mode == 'native':
            env.update(SAVEGARAGE_LIFELINE='stdin', SAVEGARAGE_SHELL='windows/1.0', SAVEGARAGE_DESKTOP='1',
                       SAVEGARAGE_HOST='127.0.0.1', SAVEGARAGE_ALLOW='127.0.0.0/8',
                       SAVEGARAGE_NO_BROWSER='1', SAVEGARAGE_TOKEN=os.urandom(24).hex())
        log = root/(mode+'.txt')
        with log.open('wb') as stream:
            child = subprocess.Popen([str(exe), '--mod', 'windows_job_case', mode], cwd=exe.parent, env=env,
                                     stdin=subprocess.PIPE if mode == 'native' else subprocess.DEVNULL,
                                     stdout=stream, stderr=subprocess.STDOUT,
                                     creationflags=subprocess.CREATE_NO_WINDOW if mode == 'native' else 0)
            try:
                child.wait(timeout=95)
            except subprocess.TimeoutExpired:
                print(mode, 'process timeout')
                child.kill()
                child.wait(timeout=10)
            finally:
                if child.stdin:
                    child.stdin.close()
        output = log.read_text(encoding='utf-8', errors='replace')
        print(output, flush=True)
        if child.returncode or 'decrypt OK' not in output or 'timeout' in output or 'reachable True' not in output:
            failed.append(mode)
    if failed:
        raise SystemExit('Failed '+', '.join(failed))
