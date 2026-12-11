"""Compile and exercise the real Windows shell against the staged source engine."""
import importlib.util
import os
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[2]
version = sys.argv[1]
spec = importlib.util.spec_from_file_location('desktop_build', ROOT / 'fork/desktop/build.py')
packager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packager)
packager.BUILD = ROOT / 'build_out/fork-native-check'
packager.OUT = packager.BUILD / 'release'
stage = packager.stage(version)
icon = packager.icons() / 'development.ico'
folder = packager.BUILD / 'window'
window = runpy.run_path(str(ROOT / 'fork/desktop/build_windows_native.py'))
window['build'](folder, ROOT / 'fork/desktop/WindowsWindow.cs', icon, version, packager.BUILD / 'dependencies')
print('WebView2 Runtime:', window['ensure_runtime'](folder), flush=True)
runpy.run_path(str(ROOT / 'fork/desktop/windows-native-smoke.py'))['check'](
    folder / 'GarageDevBuild.exe', packager.BUILD / 'evidence',
    engine=Path(sys.executable), script=stage / 'engine/main.py')
