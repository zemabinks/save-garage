"""Build native, separately identified fork packages from tracked source only (GPL-3.0 + NOTICE)."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
NAME = 'GarageDevBuild'
DISPLAY = 'Garage Development Build'
RELEASES = 'https://github.com/zemabinks/save-garage/releases'
ATTRIBUTION = 'Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)'
BUILD = ROOT / 'build_out' / 'fork'
OUT = BUILD / 'release'
# Keep the smoke-test app and temporary DMG copy out of Spotlight from creation.
MAC_STAGE = BUILD / 'mac.noindex'


def run(*args, **kw):
    subprocess.run([str(x) for x in args], check=True, **kw)


def change(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Packaging overlay no longer matches upstream: ' + old[:80])
    return text.replace(old, new)


def js_function(text, name, body):
    pattern = r'  function ' + re.escape(name) + r'\([^\n]*\) \{\n.*?\n  \}\n'
    text, count = re.subn(pattern, lambda _: '  function ' + name + '() {\n' + body + '\n  }\n', text, flags=re.S)
    if count != 1:
        raise ValueError('Packaging UI overlay no longer matches: ' + name)
    return text


def legacy_cleanup(version, releases):
    """Include the historical sweep only in the first five published builds after the audit."""
    anchor = 'v1.63.1-dev.1'
    published = {tag: date for tag, date in releases
                 if date and re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+-dev\.[0-9]+', tag)}
    if anchor not in published:
        return False
    tag = 'v' + version
    date = published.get(tag)
    if date and date <= published[anchor]:
        return False
    return sum(1 for when in published.values()
               if published[anchor] < when and (not date or when < date)) < 5


def release_cleanup(version):
    # Release jobs supply GitHub's full publication history. Local and QA builds stay offline.
    history = os.environ.get('GARAGEDEV_RELEASE_HISTORY')
    if not history:
        return False
    pages = json.loads(Path(history).read_bytes())
    return legacy_cleanup(version, [(r['tag_name'], r['published_at']) for page in pages
                                    for r in page if r['draft'] is False])


def stage(version):
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+-dev\.[0-9]+', version):
        raise ValueError('Use an explicit development version, e.g. 1.56.0-dev.1')
    upstream = re.search(r"^VERSION = '([^']+)'", (ROOT / 'engine/app.py').read_text(encoding='utf-8'), re.M).group(1)
    if version.split('-')[0] != upstream:
        raise ValueError('Build version must identify its actual upstream base')
    target = BUILD / 'stage'
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
    roots = {'engine', 'ui', 'vendor', 'docs'}
    files = {'LICENSE', 'NOTICE', 'CREDITS.md', 'README.md', 'requirements.txt'}
    for name in filter(None, tracked):
        p = Path(name)
        if p.parts[0] in roots or name in files:
            if p.name == 'relay.token' or p.is_absolute() or '..' in p.parts:
                raise ValueError('A credential/runtime file must never be shipped')
            dst = target / p
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / p, dst)
            if p.suffix == '.html': dst.write_bytes(dst.read_bytes().replace(b'\r\n',b'\n'))
    for asset in ('zema-design.js', 'zema-design.css', 'zema-panels.js', 'zema-panels.css',
                  'zema-vehicle.js', 'zema-sections.css', 'zema-outfit.css', 'zema-silhouettes.svg',
                  'zema-studio.css', 'zema-studio.js',
                  'zema-menu.css', 'zema-settings.js', 'zema-settings.css', 'art/zema-wardrobe.jpg',
                  'art/zema-progress.jpg', 'art/zema-plane.svg', 'art/zema-palms.svg'):
        if not (target / 'ui' / asset).is_file():
            raise ValueError(f'Build is missing a tracked design asset: {asset}')
    for module in ('fork_boot.py', 'fork_channel.py', 'fork_release.py'):
        shutil.copyfile(ROOT / 'fork/desktop' / module, target / 'engine' / module)
    cleanup = release_cleanup(version)
    if cleanup:
        release = target / 'engine/fork_release.py'
        release.write_text(change(release.read_text(encoding='utf-8'), 'LEGACY_CLEANUP = False',
                                  'LEGACY_CLEANUP = True'), encoding='utf-8', newline='\n')
    channel = (target / 'engine/fork_channel.py').read_text(encoding='utf-8')
    pin = re.search(r"^PIN = bytes.fromhex\('([0-9a-f]{64})'\)$", channel, re.M)
    if not pin and '\nPIN = None\n' not in channel:
        raise ValueError('Unrecognized update key configuration')
    p = target / 'engine/app.py'
    s = change(p.read_text(encoding='utf-8'), "DATA = APP_SUPPORT / 'SaveGarage' if DESKTOP else ROOT / 'data'",
               "DATA = Path(os.environ.get('GARAGEDEV_DATA_DIR') or (APP_SUPPORT / 'GarageDevBuild'))")
    s = change(s, "PORT =int(os.environ.get('SAVEGARAGE_PORT', '7283'))", "PORT = int(os.environ.get('SAVEGARAGE_PORT', '7387'))")
    start = s.index('UPDATER = updater.Updater(')
    end = s.index("\nRESTART =", start)
    s = s[:start] + f"""import fork_release, fork_boot
UPDATER = fork_release.create({version!r}, DATA, CFG, G.proxy, sys.modules[__name__])
""" + s[end:]
    s = change(s, "u['restarting'] = RESTART.is_set()", "u['restarting'] = RESTART.is_set() or UPDATER.starting()")
    s = change(s, "not updater.parse_version(skip)", "not fork_release.channel.version_key(skip)")
    s = change(s, "JOB['status'] != 'running' and not RESTART.is_set()", "not UPDATER.busy_now() and not RESTART.is_set()")
    s = change(s, "            self._do_post()", """            with UPDATER.mutation(LOCK, RESTART, self.path) as allowed:
                if not allowed:
                    return self._send(409, {'error': 'busy'})
                self._do_post()""")
    s = change(s, "if not client.is_loopback and (path.startswith(('/api/local-',", "if not client.is_loopback and (path.startswith(('/api/update/', '/api/local-',")
    s = change(s, "why = UPDATER.install_now()", """if body.get('cancel') is True:
                    UPDATER.cancel()
                    return self._send(200, update_state())
                why = UPDATER.install_now(body.get('version'))""")
    s = change(s, "if not UPDATER.ready() or not SRV['s']:", """if UPDATER.busy_now():
                        raise Fail('busy')
                    if not SRV['s'] or not UPDATER.prepare_restart(body.get('version')):""")
    s = change(s, "        updater.restart_process(chosen=UPDATER.chosen)", "        raise SystemExit(fork_boot.RESTART)")
    s = change(s, "    UPDATER.start()", "    UPDATER.listening()\n    UPDATER.start()")
    s = change(s, ' + VERSION.encode() + ', ' + UPDATER.version.encode() + ')
    # Native app menus own Quit, including child drafts and exports; browser-only mode keeps its page button.
    s = change(s, "s['canQuit'] = DESKTOP", "s['canQuit'] = DESKTOP and not SHELL")
    s = s.replace('<title>Save Garage</title>', '<title>Garage Development Build</title>')
    p.write_text(s, encoding='utf-8', newline='\n')
    p = target / 'engine/winfirewall.py'
    firewall = change(p.read_text(encoding='utf-8'), "RULE_TCP = 'Save Garage PS5 TCP 1004-1005'", "RULE_TCP = 'Garage Development Build PS5 TCP 1004-1005'")
    p.write_text(change(firewall, "RULE_UDP = 'Save Garage PS5 UDP 1006'", "RULE_UDP = 'Garage Development Build PS5 UDP 1006'"), encoding='utf-8', newline='\n')
    p = target / 'engine/main.py'
    p.write_text(change(p.read_text(encoding='utf-8'), '        bootstrap.run(BASE)', f'        import fork_boot\n        fork_boot.run({version!r})' ), encoding='utf-8', newline='\n')
    main_text = p.read_text(encoding='utf-8')
    main_text = change(main_text, "        _options(sys.argv[1:])", """        if sys.platform == 'darwin' and os.environ.get('SAVEGARAGE_SHELL') == 'macos/1.0':
            sys.stdout = os.fdopen(os.dup(1), 'w', encoding='utf-8', buffering=1)
        _options(sys.argv[1:])""")
    p.write_text(main_text, encoding='utf-8', newline='\n')
    p = target / 'ui/index.html'
    s = p.read_text(encoding='utf-8').replace('Unofficial development build — Save Garage fork', DISPLAY + ' — unofficial Save Garage fork')
    s = change(s, '<strong>Development build</strong>', '<strong>' + DISPLAY + '</strong>')
    p.write_text(s, encoding='utf-8', newline='\n')
    p = target / 'ui/app.js'
    s = change(p.read_text(encoding='utf-8'), "const RELEASES = 'https://github.com/NotHGM/save-garage/releases'", "const RELEASES = '" + RELEASES + "'")
    s = change(s, '  function onState(st) {', """  function onState(st) {
    if (st.update?.current) st = {...st, version: st.update.current};""")
    s = change(s, "const UPD_LATER = 'save-garage-update-later'", "const UPD_LATER = 'garage-development-update-later'")
    start = s.index("para('With Update automatically on,")
    end = s.index("\n", s.index("With Update automatically off,", start))
    s = s[:start] + """para('Check automatically looks for new development builds at startup and every 6 hours. You can also check manually.',
          'Download and install verifies the selected build. Finish your edits, then choose Restart. If installation is unavailable, open the download page.',""" + s[end:]
    s = s.replace('Update automatically', 'Check automatically')
    s = s.replace('Save Garage is up to date', 'This development build is up to date')
    s = s.replace('Save Garage ${u.latest} is out', 'Development build ${u.latest} is available')
    s = s.replace('Installing Save Garage ${u.latest', 'Installing development build ${u.latest')
    s = change(s, 'This version needs a newer Python than the one this copy came with, so it has to be downloaded by hand. Download it from the release page.',
               'This update also changes the desktop launcher. Download the full build to continue.')
    s = change(s, 'S.restarting.down || st.version !== S.restarting.from', "S.restarting.down || st.version !== S.restarting.from || st.update?.error === 'start_failed'")
    s = change(s, 'Save Garage couldn’t reach GitHub. It keeps working on the version you have.', 'Couldn’t check for updates')
    s = change(s, 'Every update is signed by the maintainer and checked before it installs. Your saves, backups and sign-in are never touched.',
               'Unofficial development builds. Only verified updates can install here.')
    s = change(s, '    const busy = running();\n    const later =', """    const pending = mode === 'ready' && S.state?.slots?.some(x => dirty(x));
    const busy = running() || (mode === 'ready' && (!u.canRestart || pending));
    const later =""")
    s = change(s, "+ (busy ? `<p class=\"note\">${want ?",
               "+ (pending ? '<p class=\"note\" role=\"status\">Save or discard your edits before restarting.</p>' : busy ? `<p class=\"note\">${want ?")
    s = change(s, "actions = (want ? '' : go('Update and restart')) + later + skip;",
               """actions = (verify ? '' : '<button class="btn" type="button" data-act="update-cancel">Cancel</button>') + later;""")
    s = change(s, """    } else if (mode === 'available') {
      actions = go('Update and restart') + later + skip;""", """    } else if (mode === 'available') {
      actions = go('Download and install') + later + skip;""")
    s = change(s, "actions = go('Update and restart') + later + skip;", "actions = go('Restart') + later + skip;")
    s = s.replace('Downloaded and checked. It installs when Save Garage starts again.', 'Download verified. Restart when ready.')
    s = s.replace('${u.latest} will install next time you start Save Garage.', '${u.latest} is ready. Restart when ready.')
    s = change(s, "if (a === 'update-go') { updGo(); return; }", """if (a === 'update-go') { updGo(); return; }
    if (a === 'update-cancel') { api('/api/update/install', {cancel: true}).catch(problemToast); return; }""")
    s = js_function(s, 'updGo', """    const u = S.state?.update;
    if (u?.action === 'restart') { updRestart(); return; }
    if (u?.action !== 'install' || u.status === 'downloading') return;
    S.updErr = null;
    api('/api/update/install', {version: u.latest}).then(next => { if (S.state) S.state.update = next; })
      .catch(e => { S.updErr = e.code || 'internal'; }).finally(renderUpdate);""")
    s = change(s, "    dkFlush(false).then(() => api('/api/update/restart', {}))", """    if (!S.state?.update?.canRestart || running() || S.restarting) return;
    if (S.state.slots?.some(x => dirty(x)) || ST.pv) {
      toast('Save or discard your edits before restarting.'); return;
    }
    const version = S.state.update.latest;
    Promise.resolve(dkFlush(false)).then(() => api('/api/update/restart', {version}))""")
    s = change(s, """      if (unsaved && !confirm(T('Restart Save Garage now? Edits you haven’t saved here are lost.'))) return;""",
               """      if (unsaved) { toast('Save or discard your edits before restarting.'); return; }""")
    p.write_text(s, encoding='utf-8', newline='\n')
    # Extend only the staged translation files. Keep upstream's language switching and RTL handling.
    labels = json.loads((ROOT / 'fork/desktop/update-labels.json').read_text(encoding='utf-8'))
    for lang, additions in labels.items():
        path = target / 'ui/i18n' / (lang + '.json')
        words = json.loads(path.read_text(encoding='utf-8'))
        words.update(additions)
        if lang == 'ar':
            # Surround development versions with Unicode direction isolates in RTL text.
            for key in (*additions, 'You have version {0}.', 'Update available: Save Garage {0}'):
                if '{0}' in key:
                    words[key] = words[key].replace('{0}', '\u2066{0}\u2069')
        path.write_text(json.dumps(words, ensure_ascii=False), encoding='utf-8')
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    metadata = dict(name=DISPLAY, version=version, upstreamVersion=upstream, sourceCommit=commit,
                    source='https://github.com/zemabinks/save-garage', official=False,
                    updates='signed-v1' if pin else 'manual', updateKey=pin[1] if pin else None,
                    legacyCleanup=cleanup,
                    platform=sys.platform, architecture=platform.machine(), python=platform.python_version())
    (target / 'fork-build.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8', newline='\n')
    (target / 'START-HERE.txt').write_text(f'''{DISPLAY} {version} — UNOFFICIAL DEVELOPMENT BUILD
{ATTRIBUTION}
Modified by zema and contributors; not made, checked or supported by NotHGM.
Car Editor Studio is adapted from expcodes/save-garage. See CREDITS.md and docs/CAR-EDITOR-STUDIO.md.

Open GarageDevBuild.exe on Windows, Garage Development Build.app on macOS, or ./GarageDevBuild on Linux.
On Mac the editor opens in its own window. Choose View > Open in Browser to use a browser tab.
On Windows it opens in its own window; use View > Open in Browser or Start in browser.cmd for browser mode.
On Linux it opens in your browser. Python is bundled; no Python setup or terminal commands are needed.
Windows setup installs Microsoft's shared WebView2 Runtime only if it is missing.
Use Preview the editor to explore without connecting, signing in or opening a save.
The 3D models button shows the optional pack's download size and required space on the selected drive.

Keep this build's own data folder between upgrades: GarageDevBuild in your user application-data directory.
It is separate from the official SaveGarage data folder. Nothing imports or overwrites the official app's data.
Linux requires curl and the network permissions described in docs/transfer-network.md for PS5 transfers.
Check for updates in the app. Manual downloads are available at {RELEASES}.

These development builds have no Apple notarization or Windows publisher certificate.
They are experimental. Automated tests are not physical console verification. Keep original backups.
Licence: GPL-3.0 with the additional terms in NOTICE. Original copyright and support remain with NotHGM.
Corresponding source and all build scripts: repository tag v{version}; SOURCE is available on the release page.
Official project: https://github.com/NotHGM/save-garage
Support the original project: https://savegarage.dev/support
''', encoding='utf-8', newline='\n')
    return target


def licenses(target):
    """Keep the bundled Python/runtime and bootloader licence texts with the app."""
    import importlib.metadata
    import urllib.request
    folder=target/'third-party-licenses'; folder.mkdir(exist_ok=True)
    versions=[]
    for name in ['pyinstaller','pyinstaller-hooks-contrib','cryptography','psutil','cffi','altgraph']:
        try: dist=importlib.metadata.distribution(name)
        except importlib.metadata.PackageNotFoundError: continue
        versions.append(name+' '+dist.version)
        for item in dist.files or []:
            path=Path(str(item))
            if '..' in path.parts or path.is_absolute(): continue
            if not (path.name.upper().startswith(('LICENSE','LICENCE','COPYING','NOTICE')) or 'licenses' in path.parts): continue
            original=Path(dist.locate_file(item))
            if original.is_file() and original.stat().st_size < 2*1024*1024:
                dest=folder/name/path; dest.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(original,dest)
    url='https://raw.githubusercontent.com/python/cpython/v'+platform.python_version()+'/LICENSE'
    with urllib.request.urlopen(url,timeout=30) as response: license_text=response.read(2*1024*1024)
    if b'PYTHON SOFTWARE FOUNDATION' not in license_text.upper(): raise ValueError('Missing Python distribution licence')
    (folder/'Python-LICENSE.txt').write_bytes(license_text)
    (folder/'VERSIONS.txt').write_text('Python '+platform.python_version()+'\n'+'\n'.join(versions)+'\n', encoding='utf-8', newline='\n')


def icons():
    # Rasterize the existing neutral code-brackets mark for native executable formats.
    from PIL import Image, ImageDraw
    d = BUILD / 'icons'; d.mkdir(exist_ok=True)
    im = Image.new('RGBA', (1024, 1024)); draw = ImageDraw.Draw(im)
    draw.rounded_rectangle((32,32,992,992), radius=192, fill='#211e3d')
    for points in [[(11,10),(5,16),(11,22)],[(21,10),(27,16),(21,22)],[(18,7),(14,25)]]:
        draw.line([(x*32,y*32) for x,y in points], fill='#c2bedb', width=64, joint='curve')
    im.save(d/'development.ico', sizes=[(n,n) for n in (16,32,48,64,128,256)])
    im.save(d/'development.icns')
    im.save(d/'development.png')
    return d


def verify_macos_arch(app, target):
    """Check both entry points and every bundled native dependency before signing."""
    contents = app / 'Contents'
    binaries = {contents / 'MacOS' / name for name in ('GarageDesktop', NAME)}
    # 64-bit Mach-O, fat and fat64 headers, in either byte order. Frameworks
    # can include binaries without a suffix, notably the Python runtime.
    magic = {bytes.fromhex(x) for x in ('cffaedfe', 'feedfacf', 'cafebabe', 'bebafeca', 'cafebabf', 'bfbafeca')}
    for path in (contents / 'Frameworks').rglob('*'):
        if path.is_symlink() or not path.is_file():
            continue
        with path.open('rb') as stream:
            if path.suffix in ('.dylib', '.so') or stream.read(4) in magic:
                binaries.add(path)
    for binary in sorted(binaries):
        slices = subprocess.check_output(['lipo', '-archs', str(binary)], text=True).split()
        if target not in slices:
            raise ValueError(f'{binary.relative_to(app)} lacks {target} support (found {slices})')


def trim_linux_debug(folder):
    """Keep the update within older clients' limit without dropping runtime files."""
    internal = folder / '_internal'
    libraries = [p for p in internal.glob('libpython*.so.*') if not p.is_symlink() and p.is_file()]
    if len(libraries) != 1:
        raise ValueError(f'Expected one bundled Linux Python library, found {len(libraries)}')
    library, = libraries
    # Write a separate output so even a hard-linked staging file cannot change
    # the build environment. Smoke and upgrade tests run against this exact copy.
    with tempfile.TemporaryDirectory(dir=internal) as temp:
        trimmed = Path(temp) / library.name
        run('strip', '--strip-debug', '-o', trimmed, library)
        if not 0 < trimmed.stat().st_size <= library.stat().st_size:
            raise ValueError('Invalid stripped Linux Python library size')
        shutil.copymode(library, trimmed)
        trimmed.replace(library)


def build(version, model_gui=False):
    def smoke(exe, form, entry):
        args = ['--gui', entry, '--evidence', form] if model_gui else []
        run(sys.executable, ROOT/'fork/desktop/smoke.py', '--exe', exe, '--version', version, *args)

    target = stage(version); licenses(target); ico = icons(); OUT.mkdir(parents=True, exist_ok=True)
    scratch = MAC_STAGE if sys.platform == 'darwin' else BUILD
    dist = scratch / 'dist'; work = scratch / 'work'
    cmd = [sys.executable, '-m', 'PyInstaller', str(target/'engine/main.py'), '--name', NAME, '--onedir', '--noconfirm', '--clean',
           '--distpath', str(dist), '--workpath', str(work), '--specpath', str(BUILD), '--paths', str(target/'engine'),
           '--collect-all', 'cryptography', '--collect-all', 'psutil']
    sep = os.pathsep
    for p in ['engine','vendor','ui','docs','LICENSE','NOTICE','CREDITS.md','README.md','requirements.txt','START-HERE.txt','fork-build.json','third-party-licenses']:
        cmd += ['--add-data', str(target/p)+sep+p if p in ['engine','vendor','ui','docs','third-party-licenses'] else str(target/p)+sep+'.']
    # Workers and experimental tools are selected by module name at runtime.
    for p in sorted((target/'engine').glob('*.py')):
        cmd += ['--hidden-import', p.stem]
    cmd += ['--collect-submodules','xbox_cloud']
    if sys.platform == 'darwin':
        # Our update channel ships separate downloads for Intel and Apple Silicon.
        arch_target = {'x86_64': 'x86_64', 'arm64': 'arm64'}[platform.machine().lower()]
        cmd += ['--target-arch',arch_target,'--windowed','--icon',str(ico/'development.icns'),'--osx-bundle-identifier','io.github.zemabinks.garagedevbuild']
    elif os.name == 'nt':
        # The native GUI hides the console engine and gives it real startup/lifeline pipes.
        cmd += ['--console','--icon',str(ico/'development.ico')]
    run(*cmd)
    arch = 'arm64' if platform.machine().lower() in ('arm64','aarch64') else 'x64'
    flavour = 'macos' if sys.platform == 'darwin' else 'windows' if os.name == 'nt' else 'linux'
    stem = f'{NAME}-{version}-{flavour}-{arch}'
    if sys.platform == 'darwin':
        import plistlib
        app = dist/(NAME+'.app'); plist = app/'Contents/Info.plist'
        meta = plistlib.loads(plist.read_bytes())
        meta.update(CFBundleDisplayName=DISPLAY, CFBundleName=DISPLAY, CFBundleShortVersionString=version.split('-')[0],
                    CFBundleVersion=version.split('-dev.')[1], CFBundleExecutable="GarageDesktop", LSUIElement=False,
                    NSLocalNetworkUsageDescription='Find your PS5 and transfer your own test save over your home network.')
        swift = ('xcrun', 'swiftc', '-O', '-target', arch_target + '-apple-macos12.0')
        export = ROOT/'fork/desktop/MacExport.swift'
        check = BUILD/'mac-export-check'
        run(*swift, export, ROOT/'fork/desktop/mac-export-check.swift', '-o', check)
        run(check)
        run(*swift, export, ROOT/'fork/desktop/MacWindow.swift', '-o', app/'Contents/MacOS/GarageDesktop')
        meta['LSMinimumSystemVersion'] = '12.0'
        meta['NSAppTransportSecurity'] = {'NSExceptionDomains': {
            '127.0.0.1': {'NSExceptionAllowsInsecureHTTPLoads': True}}}
        plist.write_bytes(plistlib.dumps(meta))
        renamed = dist/(DISPLAY+'.app')
        if renamed.exists(): shutil.rmtree(renamed)
        app.rename(renamed)
        verify_macos_arch(renamed, arch_target)
        run('codesign','--force','--deep','--sign','-',renamed)
        run('codesign','--verify','--deep','--strict',renamed)
        run(sys.executable, ROOT/'fork/desktop/mac-window-smoke.py', renamed)
        smoke(renamed/'Contents/MacOS'/NAME, 'mac', 'preview')
        zipout=OUT/(stem+'.zip')
        if zipout.exists(): zipout.unlink()
        # Resource sidecars from the build drive would become extra files in the signed bundle.
        run('ditto','-c','-k','--norsrc','--noextattr','--keepParent',renamed,zipout)
        with tempfile.TemporaryDirectory(dir=MAC_STAGE, prefix='dmg-') as name:
            dmgstage = Path(name) / 'dmg'
            dmgstage.mkdir()
            shutil.copytree(renamed, dmgstage/renamed.name, symlinks=True)
            (dmgstage/'Applications').symlink_to('/Applications')
            shutil.copyfile(target/'START-HERE.txt', dmgstage/'START-HERE.txt')
            dmg = OUT/(stem+'.dmg')
            if dmg.exists(): dmg.unlink()
            run('hdiutil','create','-volname',DISPLAY,'-srcfolder',dmgstage,'-ov','-format','UDZO',dmg)
    else:
        folder=dist/NAME; exe=folder/(NAME+'.exe' if os.name=='nt' else NAME)
        shutil.copyfile(target/'START-HERE.txt',folder/'START-HERE.txt')
        if sys.platform == 'linux':
            trim_linux_debug(folder)
        smoke(exe, 'portable' if os.name == 'nt' else 'linux', 'main' if os.name == 'nt' else 'preview')
        if os.name == 'nt':
            # Keep the existing executable name as the GUI entry point; the engine remains available for browser mode.
            engine = folder/'GarageEngine.exe'
            exe.rename(engine)
            import importlib.util
            spec = importlib.util.spec_from_file_location('windows_native_build', ROOT/'fork/desktop/build_windows_native.py')
            native = importlib.util.module_from_spec(spec); spec.loader.exec_module(native)
            native.build(folder, ROOT/'fork/desktop/WindowsWindow.cs', ico/'development.ico', version, BUILD/'dependencies')
            native.ensure_runtime(folder)
            run(sys.executable, ROOT/'fork/desktop/windows-native-smoke.py', '--exe', folder/(NAME+'.exe'), '--evidence', BUILD/'native-portable-check')
            # The native smoke launch may have created its private runtime lock.
            lock_dir = folder / '.garage-updates'
            if lock_dir.exists():
                (lock_dir / 'run.lock').unlink(missing_ok=True)
                lock_dir.rmdir()
            shutil.make_archive(str(OUT/stem),'zip',dist,NAME)
            compiler=shutil.which('ISCC') or r'C:\Program Files (x86)\Inno Setup 6\ISCC.exe'
            run(compiler,f'/DStage={folder}',f'/DOutput={OUT}',f'/DBuildVersion={version}',f'/DOutputName={stem}-setup',ROOT/'fork/desktop/windows.iss')
            setup=OUT/(stem+'-setup.exe'); installed=BUILD/'installed-test'
            run(setup,'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-',f'/DIR={installed}')
            smoke(installed/'GarageEngine.exe', 'installed', 'preview')
            run(sys.executable, ROOT/'fork/desktop/windows-native-smoke.py', '--exe', installed/(NAME+'.exe'), '--evidence', BUILD/'native-installed-check')
            run(installed/'unins000.exe','/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART')
        else:
            with tarfile.open(OUT/(stem+'.tar.gz'),'w:gz') as archive:
                archive.add(folder, arcname=NAME, filter=lambda item: None if
                            item.name == NAME + '/.garage-updates' else item)
            print('Linux update archive bytes:', (OUT / (stem + '.tar.gz')).stat().st_size)
    print('PACKAGES:',*[p.name for p in sorted(OUT.iterdir())])


if __name__ == '__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--version',required=True); parser.add_argument('--stage-only',action='store_true')
    parser.add_argument('--model-gui', action='store_true', help='Verify every native package form with the real model setup dialog')
    args=parser.parse_args()
    print(stage(args.version)) if args.stage_only else build(args.version,args.model_gui)
