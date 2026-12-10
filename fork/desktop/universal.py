"""Reproduce the exact release packaging recipe with PyInstaller's universal2 target on Intel macOS."""
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile

root = Path.cwd()
version, commit = sys.argv[1:]
def run(*cmd):
    subprocess.run(list(map(str, cmd)), check=True)
def output(*cmd):
    return subprocess.check_output(list(map(str, cmd)), text=True).strip()
assert platform.machine() == 'x86_64' and output('git', 'rev-parse', 'HEAD') == commit
from PyInstaller.depend.bindepend import get_python_library_path
run('lipo', get_python_library_path(), '-verify_arch', 'x86_64', 'arm64')
records = {}
with tempfile.TemporaryDirectory() as work:
    for dist in ('cffi', 'psutil', 'Pillow'):
        requirement = dist + '==' + importlib.metadata.version(dist)
        wheels = []
        for arch in ('x86_64', 'arm64'):
            dest = Path(work) / dist / arch
            dest.mkdir(parents=True)
            run(sys.executable, '-m', 'pip', 'download', '--only-binary=:all:', '--no-deps',
                '--platform', 'macosx_26_0_' + arch, '--implementation', 'cp', '--python-version', '3.12',
                '--abi', 'cp312', '--abi', 'abi3', '--dest', dest, requirement)
            wheel, = dest.glob('*.whl')
            wheels.append(wheel)
            records[wheel.name] = hashlib.sha256(wheel.read_bytes()).hexdigest()
        dest = Path(work) / dist / 'universal'
        dest.mkdir()
        run('delocate-merge', *wheels, '-w', dest)
        wheel, = dest.glob('*.whl')
        run(sys.executable, '-m', 'pip', 'install', '--force-reinstall', '--no-deps', wheel)

# Derive only compiler flags and target labels. The original source checkout and staging code stay intact.
recipe = root / 'fork/desktop/build.py'
source = recipe.read_text(encoding='utf-8')
def change(old, new):
    global source
    assert source.count(old) == 1, old
    source = source.replace(old, new, 1)
change("cmd += ['--windowed','--icon'", "cmd += ['--target-arch','universal2','--windowed','--icon'")
change('architecture=platform.machine()', "architecture='universal2'")
change("arch = 'arm64' if platform.machine().lower() in ('arm64','aarch64') else 'x64'", "arch = 'universal2'")
driver = recipe.with_name('build_universal_generated.py')
driver.write_text(source, encoding='utf-8')
run(sys.executable, driver, '--version', version, '--model-gui')

app = root/'build_out/fork/dist/Garage Development Build.app'
run('codesign', '--verify', '--all-architectures', '--deep', '--strict', app)
magic = {bytes.fromhex(n) for n in ('cffaedfe','feedfacf','cefaedfe','feedface','cafebabe','bebafeca','cafebabf','bfbafeca')}
seen = []
exe = app/'Contents/MacOS'
frameworks = app/'Contents/Frameworks'
for p in app.rglob('*'):
    if p.is_symlink() or not p.is_file(): continue
    with p.open('rb') as f:
        if f.read(4) not in magic: continue
    run('lipo',p,'-verify_arch','arm64','x86_64')
    entries = output('otool','-arch','arm64','-L',p).splitlines()[1:]
    paths = re.findall(r'cmd LC_RPATH\s+cmdsize \d+\s+path (.*?) \(offset', output('otool','-arch','arm64','-l',p))
    def expand(v):
        return Path(v.replace('@executable_path', str(exe)).replace('@loader_path', str(p.parent)))
    for line in entries:
        dep = line.strip().split(' (compatibility version')[0]
        if dep.startswith(('/System/Library/','/usr/lib/')): continue
        if dep.startswith('@rpath/'):
            suffix = dep.removeprefix('@rpath/')
            candidates = [expand(x)/suffix for x in paths] + [frameworks/suffix, p.parent/suffix]
        else:
            candidates = [expand(dep)]
        assert any(c.exists() and c.resolve().is_relative_to(app) for c in candidates), (p, dep)
    seen.append(str(p.relative_to(app)))
assert len(seen) > 20 and 'Contents/MacOS/GarageDevBuild' in seen
meta = json.loads((root/'build_out/fork/stage/fork-build.json').read_text())
assert meta['architecture'] == 'universal2' and meta['sourceCommit'] == commit
report = {'sourceCommit':commit,'buildArchitecture':'universal2','executionArchitecture':'x86_64',
          'armNativeExecution':False,'allMachOSlicesAndBundledArmDependenciesChecked':len(seen),
          'binaries':sorted(seen),'wheelSHA256':records}
(root/'build_out/fork/universal-audit.json').write_text(json.dumps(report,indent=2))
