"""Verify the frozen portable artifact and its one native, full-pack Windows installation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import time
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
RELEASE_SHA = 'e52afd61efc733bbd499aee6aa993f4f5a44200a'
PACK_SHA = 'f892a1634a506e3b2e257eae5819a790651b080f59f1f53773795ae45f2a1ee3'
PACK_URL = f'https://nanopineo2.tail7976e9.ts.net:8443/mm-hq.zip?sha256={PACK_SHA}'
PACK_BYTES = 3_555_211_367


def record(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def artifact(source, workspace, version):
    if not re.fullmatch(r'1\.59\.0-dev\.[0-9]+', version):
        raise ValueError('Expected an explicit 1.59 development package version')
    portable = source / f'GarageDevBuild-{version}-windows-x64.zip'
    with zipfile.ZipFile(portable) as package:
        names = package.namelist()
        meta = [n for n in names if Path(n).name == 'fork-build.json']
        if len(meta) != 1 or any(n.startswith(('/', '\\')) or '\\' in n or ':' in n or '..' in n.split('/') or
                n.split('/')[0] != 'GarageDevBuild' for n in names):
            raise ValueError('Package layout did not match the Windows portable build')
        info = json.loads(package.read(meta[0]))
        if (info.get('sourceCommit'), info.get('version')) != (RELEASE_SHA, version):
            raise ValueError('Embedded package does not match the frozen source and requested version')
        package.extractall(workspace)
    exe = workspace / 'GarageDevBuild/GarageDevBuild.exe'
    if not all(p.is_file() for p in (exe, exe.with_name('GarageEngine.exe'))):
        raise FileNotFoundError('Expected native WebView2 launcher and its paired engine')
    return exe, {'source': RELEASE_SHA, 'version': version, 'package': portable.name,
                 'packageSha256': digest(portable), 'launcherSha256': digest(exe)}


def public_sample():
    with urllib.request.urlopen(urllib.request.Request(PACK_URL, method='HEAD'), timeout=45) as response:
        if response.status != 200 or int(response.headers['Content-Length']) != PACK_BYTES:
            raise ValueError('Public model archive size did not match the frozen pin')
    offset = 2 ** 31
    req = urllib.request.Request(PACK_URL, headers={'Range': f'bytes={offset}-{offset}', 'Accept-Encoding': 'identity'})
    with urllib.request.urlopen(req, timeout=45) as response:
        if response.status != 206 or response.headers.get('Content-Range') != f'bytes {offset}-{offset}/{PACK_BYTES}':
            raise ValueError('Public source did not return the requested one-byte range')
        sample = response.read(2)
        if len(sample) != 1:
            raise ValueError('Unexpected public range response length')
        return sample


def ports():
    with socket.socket() as first, socket.socket() as second:
        for sock in (first, second):
            sock.bind(('127.0.0.1', 0))
        return first.getsockname()[1], second.getsockname()[1]


def verify_library(folder):
    archive = folder / 'cache/mm-hq.zip'
    if archive.stat().st_size != PACK_BYTES or digest(archive) != PACK_SHA:
        raise ValueError('Downloaded ZIP failed independent size/SHA verification')
    with archive.open('rb') as stream:
        stream.seek(2 ** 31)
        range_byte = stream.read(1).hex()
    models = folder / 'mm-hq'
    manifest = json.loads((models / '.installation.json').read_bytes())
    index = json.loads((models / 'index.json').read_bytes())
    files = manifest['files']
    assert manifest['packSha256'] == PACK_SHA and len(index['cars']) == 184
    assert len(files) == len(index['files']) == 13521 and set(files) == set(index['files'])
    assert {p.name for p in models.iterdir()} == set(files) | {'index.json','search.json','.installation.json'}
    assert digest(models/'index.json') == manifest['indexSha256'] and digest(models/'search.json') == manifest['searchSha256']
    total = 0
    for name, (size, sha) in files.items():
        path = models / name
        if path.name != name or path.is_symlink() or path.stat().st_size != size or digest(path) != sha:
            raise ValueError('Installed model differs from its manifest: ' + name)
        total += size
    assert total == 6_328_698_160
    return {'cars':184, 'verifiedFiles':len(files), 'verifiedBytes':total, 'zipBytes':PACK_BYTES,
            'zipSha256':PACK_SHA, 'indexSha256':manifest['indexSha256'], 'searchSha256':manifest['searchSha256'],
            'publicRangeOffset':2**31, 'cachedRangeByte':range_byte}


def close_owned(process, port):
    if process.poll() is None:
        try:
            subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',
                            str(HERE/'native-model-dialog.ps1'),'-LauncherPid',str(process.pid),'-Action','close'],
                           check=True, timeout=50)
            process.wait(timeout=45)
        finally:
            if process.poll() is None:
                process.terminate()  # Disposable runner process; the engine's inherited stdin lifeline closes.
                process.wait(timeout=15)
                raise RuntimeError('Owned native app failed to finish guarded WM_CLOSE')
    if process.returncode:
        raise RuntimeError(f'Native app exited with {process.returncode}')
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        try:
            socket.create_connection(('127.0.0.1', port), timeout=.4).close()
        except OSError:
            return
        time.sleep(.2)
    raise RuntimeError('The owned engine remained after native Quit')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('artifact','workspace','evidence'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--version', required=True)
    args = parser.parse_args()
    if os.name != 'nt' or os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Live acceptance runs only on its disposable Windows Actions runner')
    work, evidence = args.workspace.resolve(), args.evidence.resolve()
    work.mkdir(parents=True, exist_ok=False)
    evidence.mkdir(parents=True, exist_ok=True)
    exe, receipt = artifact(args.artifact.resolve(), work, args.version)
    record(evidence/'package-identity.json', receipt)
    if shutil.disk_usage(work).free < PACK_BYTES + 6_331_240_852 + (256 << 20):
        raise RuntimeError('Runner storage cannot hold one full model installation')
    setup = HERE/'build_windows_native.py'
    # The release package contains its already verified Microsoft bootstrapper for runners missing Evergreen.
    import runpy
    receipt['runtime'] = runpy.run_path(str(setup))['ensure_runtime'](exe.parent)
    record(evidence/'package-identity.json', receipt)
    profile, destination = work/'Native user profile', work/'Native models Å'
    (profile/'car-editor').mkdir(parents=True)
    destination.mkdir()
    port, debug = ports()
    env = {k:v for k,v in os.environ.items() if not k.startswith(('GARAGEDEV_', 'SAVEGARAGE_', 'WEBVIEW2_'))}
    env.update(GARAGEDEV_DATA_DIR=str(profile), SAVEGARAGE_DATA=str(profile), SAVEGARAGE_PORT=str(port),
               GARAGEDEV_WEBVIEW2_DEBUG_PORT=str(debug))
    logfile = work/'launcher.log'
    with logfile.open('wb') as log:
        proc = subprocess.Popen([str(exe)],cwd=exe.parent,env=env,stdout=log,stderr=subprocess.STDOUT)
    try:
        subprocess.run(['node',str(HERE/'native-live-models.cjs'),str(port),str(debug),str(proc.pid),
                        str(destination),str(evidence)],check=True,timeout=155*60)
    finally:
        try:
            close_owned(proc, port)
        finally:
            # Only the native lifecycle marker is necessary; never retain navigations, cookies or session tokens.
            receipt['nativeEditorLoaded'] = 'Native editor loaded in WebView2' in logfile.read_text(encoding='utf-8',errors='replace')
            record(evidence/'package-identity.json',receipt)
    assert receipt['nativeEditorLoaded']
    pointer = json.loads((profile/'model-location.json').read_bytes())
    library = (destination/'Garage Studio Models').resolve()
    assert Path(pointer['folder']).samefile(library)
    proof = verify_library(library)
    proof.update(guardedNativeQuit=True, oneLiveInstallation=True)
    record(evidence/'verified-windows-library.json',proof)
    if public_sample().hex() != proof['cachedRangeByte']:
        raise ValueError('Public range differs from installed cache archive')
    proof.update(publicRangeBytes=1, publicRangeVerified=True)
    record(evidence/'verified-windows-library.json',proof)
    print(json.dumps(proof))


if __name__ == '__main__':
    main()
