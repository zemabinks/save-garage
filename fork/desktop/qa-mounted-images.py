"""Mount and verify the exact release producer's two Apple disk images without executing their apps."""
import hashlib
import json
import os
from pathlib import Path
import plistlib
import stat
import subprocess
import tempfile
import time
import zipfile

REPO = 'zemabinks/save-garage'
RUN = 48994458458
APP = '2dce7ea7f0e07f7afe8b896765c4319024d985ae'
CONTROL = APP
VERSION = '1.59.5-dev.3'
BUNDLE = 'Garage Development Build.app'
EVIDENCE = Path('mounted-image-evidence')

def github(path):
    return json.loads(subprocess.check_output(['gh', 'api', 'repos/' + REPO + '/' + path]))

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def save(name, value):
    (EVIDENCE / name).write_text(json.dumps(value, indent=2) + '\n')

def zip_entries(archive):
    result = {}
    prefix = BUNDLE + '/'
    with zipfile.ZipFile(archive) as z:
        for entry in z.infolist():
            if entry.is_dir() or not entry.filename.startswith(prefix):
                continue
            name = entry.filename[len(prefix):]
            assert name and name not in result and '..' not in name.split('/'), name
            if stat.S_ISLNK(entry.external_attr >> 16):
                result[name] = {'link': z.read(entry).decode()}
            else:
                with z.open(entry) as stream:
                    digest = hashlib.file_digest(stream, 'sha256').hexdigest()
                result[name] = {'bytes': entry.file_size, 'sha256': digest}
    assert result
    return result

def mounted_entries(bundle):
    result = {}
    for path in bundle.rglob('*'):
        name = path.relative_to(bundle).as_posix()
        if path.is_symlink():
            result[name] = {'link': os.readlink(path)}
        elif path.is_file():
            result[name] = {'bytes': path.stat().st_size, 'sha256': sha(path)}
        else:
            assert path.is_dir(), name
    return result

def verify(arch, artifact, folder, producer, control):
    name = 'development-macos-' + arch
    subprocess.run(['gh','run','download',str(producer),'--repo',REPO,'--name',name,'--dir',str(folder)],check=True)
    stem = f'GarageDevBuild-{VERSION}-macos-{arch}'
    zip_path, dmg = folder / (stem + '.zip'), folder / (stem + '.dmg')
    assert set(folder.iterdir()) == {zip_path, dmg}
    expected = zip_entries(zip_path)
    subprocess.run(['hdiutil','verify',str(dmg)], check=True)
    mount = folder / 'read-only-mount'
    mount.mkdir()
    subprocess.run(['hdiutil','attach','-readonly','-nobrowse','-mountpoint',str(mount),str(dmg)],check=True)
    try:
        assert os.statvfs(mount).f_flag & os.ST_RDONLY, 'Expected a read-only mount'
        bundle = mount / BUNDLE
        assert bundle.is_dir() and not bundle.is_symlink()
        assert (mount / 'Applications').is_symlink() and os.readlink(mount / 'Applications') == '/Applications'
        assert (mount / 'START-HERE.txt').read_bytes() == (bundle / 'Contents/Resources/START-HERE.txt').read_bytes()
        subprocess.run(['codesign','--verify','--deep','--strict',str(bundle)],check=True)
        signature = subprocess.run(['codesign','--display','--verbose=4',str(bundle)],check=True,capture_output=True,text=True)
        assert 'Signature=adhoc' in signature.stderr
        actual = mounted_entries(bundle)
        assert actual == expected, {
            'missing': sorted(expected.keys() - actual.keys())[:8],
            'extra': sorted(actual.keys() - expected.keys())[:8],
            'different': sorted(k for k in actual.keys() & expected.keys() if actual[k] != expected[k])[:8]}
        metadata = json.loads((bundle / 'Contents/Resources/fork-build.json').read_bytes())
        assert (metadata['sourceCommit'],metadata['version'],metadata['official']) == (APP, VERSION, False)
        assert plistlib.loads((bundle/'Contents/Info.plist').read_bytes())['CFBundleExecutable'] == 'GarageDesktop'
        architectures = {}
        for binary in ('GarageDesktop', 'GarageDevBuild'):
            architectures[binary] = subprocess.check_output(['lipo',str(bundle/'Contents/MacOS'/binary),'-archs'],text=True).split()
            assert architectures[binary] == ['x86_64' if arch == 'x64' else 'arm64']
        return {'producerRun':producer, 'producerControl':control, 'artifactId':artifact['id'],
                'artifactDigest':artifact.get('digest'), 'sourceCommit':APP, 'version':VERSION,
                'zipSHA256':sha(zip_path), 'dmgSHA256':sha(dmg), 'comparedEntries':len(actual),
                'symlinks':sum('link' in entry for entry in actual.values()), 'architectures':architectures,
                'readOnlyMount':True, 'allFilesAndSymlinksIdentical':True, 'strictAdHocSignatureVerified':True}
    finally:
        subprocess.run(['hdiutil','detach',str(mount)],check=True)

def main():
    EVIDENCE.mkdir()
    run = github(f'actions/runs/{RUN}')
    assert (run['id'],run['head_sha'],run['event'],run['head_branch'],run['path']) == (
        RUN,CONTROL,'workflow_dispatch','fix/windows-local-save-import','.github/workflows/development-downloads.yml')
    assert run['repository']['full_name'] == run['head_repository']['full_name'] == REPO
    save('producer.json',{k:run[k] for k in ('id','head_sha','event','head_branch','path','run_attempt')})
    arm = 49004397328
    arm_head = 'b94456ec9c96bf718222fc8624394b8fae6e4bfd'
    armrun = github(f'actions/runs/{arm}')
    assert (armrun['head_sha'],armrun['head_branch'],armrun['path'],armrun['event']) == (
        arm_head,'qa/mac-arm-15953-xcode','.github/workflows/mac-development-fallback.yml','workflow_dispatch')
    assert armrun['repository']['full_name'] == armrun['head_repository']['full_name'] == REPO
    save('arm-producer.json', dict(id=arm, head_sha=arm_head))
    deadline = time.monotonic() + 45 * 60
    result = {}
    for arch in ('x64','arm64'):
        producer, control = (RUN, CONTROL) if arch == 'x64' else (arm, arm_head)
        name = 'development-macos-' + arch
        while True:
            artifacts = github(f'actions/runs/{producer}/artifacts?per_page=100')['artifacts']
            matched = [a for a in artifacts if a['name'] == name and not a['expired']]
            if matched:
                artifact, = matched
                assert artifact['workflow_run']['id'] == producer and artifact['workflow_run']['head_sha'] == control
                break
            if time.monotonic() >= deadline:
                raise TimeoutError('Timed out waiting for '+name)
            print('Waiting for',name,'from run',RUN,flush=True)
            time.sleep(30)
        with tempfile.TemporaryDirectory(dir=os.environ['RUNNER_TEMP']) as scratch:
            result[arch] = verify(arch, artifact, Path(scratch), producer, control)
        save('mounted-' + arch + '.json', result[arch])
        print(json.dumps(result[arch]),flush=True)
    save('mounted-images.json',result)

if __name__ == '__main__':
    main()
