"""One real signature and WinForms folder-picker control under PowerShell 7's module path."""
from concurrent.futures import ThreadPoolExecutor
import ctypes
from ctypes import wintypes
import hashlib
import os
from pathlib import Path
import queue
import runpy
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'engine'))
base = '9902dfc7104d9477dd999d409476ab81fb83280d'
u = ctypes.windll.user32
callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
u.EnumWindows.argtypes = [callback,wintypes.LPARAM]
u.GetWindowThreadProcessId.argtypes = [wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
u.IsWindowVisible.argtypes = [wintypes.HWND]
u.IsWindowEnabled.argtypes = [wintypes.HWND]
u.GetClassNameW.argtypes = [wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
u.GetDlgItem.argtypes = [wintypes.HWND,ctypes.c_int]
u.GetDlgItem.restype = wintypes.HWND
u.PostMessageW.argtypes = [wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]

def press_dialog(pid, button_id):
    buttons=[]
    @callback
    def visit(hwnd,_):
        p=wintypes.DWORD()
        u.GetWindowThreadProcessId(hwnd,ctypes.byref(p))
        if p.value==pid and u.IsWindowVisible(hwnd):
            name=ctypes.create_unicode_buffer(256)
            u.GetClassNameW(hwnd,name,256)
            if name.value=='#32770':
                b=u.GetDlgItem(hwnd,button_id)
                if b and u.IsWindowEnabled(b):buttons.append(b)
        return True
    u.EnumWindows(visit,0)
    if not buttons:return False
    assert len(buttons)==1 and u.PostMessageW(buttons[0],0x00F5,0,0)
    return True

def choose(picker, initial, action, original=False):
    started=queue.Queue()
    diagnostics=[]
    run=subprocess.run
    popen=subprocess.Popen
    def record(*a,**kw):
        result=run(*a,**kw)
        diagnostics.append(result.stderr.strip())
        return result
    def launch(*a,**kw):
        proc=popen(*a,**kw)
        started.put(proc)
        return proc
    with patch.object(subprocess,'Popen',launch), patch.object(subprocess,'run',record), ThreadPoolExecutor(max_workers=1) as pool:
        future=pool.submit(picker['choose'],initial)
        proc=started.get(timeout=8)
        pressed=False
        try:
            until=time.monotonic()+35
            while not future.done() and time.monotonic()<until:
                if press_dialog(proc.pid,2 if action=='cancel' else 1):
                    pressed=True
                    break
                time.sleep(.15)
            if not pressed and not future.done():
                raise RuntimeError('No matching dialog belonging to the known child PID')
            try:result=future.result(timeout=12)
            except picker['PickerError']:
                if original and any('CouldNotAutoloadMatchingModule' in s or 'could not be loaded' in s for s in diagnostics):
                    print('Original picker failed under inherited PS7 modules:',diagnostics[0][:900])
                    return False
                raise RuntimeError('Native picker failed: '+str(diagnostics))
            assert pressed
            assert result is None if action=='cancel' else Path(result).resolve()==initial.resolve()
            print('Observed genuine WinForms',action,'for owned PID',proc.pid,'original' if original else 'candidate')
            return True
        finally:
            if proc.poll() is None:proc.terminate()

with tempfile.TemporaryDirectory() as d:
    temp=Path(d)
    current=runpy.run_path(str(root/'fork/desktop/build_windows_native.py'))
    setup=current['fetch'](current['BOOTSTRAPPER_URL'], temp/'WebView2Setup.exe', 8<<20)
    old={}
    for key,source in [('builder','fork/desktop/build_windows_native.py'),('picker','engine/folder_picker.py')]:
        copy=temp/(key+'.py')
        copy.write_bytes(subprocess.check_output(['git','show',base+':'+source],cwd=root))
        old[key]=runpy.run_path(str(copy))
    try:old['builder']['verify_microsoft'](setup)
    except RuntimeError as err:
        assert 'CouldNotAutoloadMatchingModule' in str(err) or 'could not be loaded' in str(err),str(err)
        print('Original signature failure reproduced:',str(err)[:900])
    else:raise AssertionError('Inherited PowerShell 7 module path did not reproduce the failure')
    sig=current['verify_microsoft'](setup)
    assert sig['status']=='Valid' and 'O=Microsoft Corporation' in sig['publisher']
    print('Genuine bootstrapper accepted:',hashlib.sha256(setup.read_bytes()).hexdigest(),sig)
    unsigned=temp/'unsigned.exe'
    unsigned.write_bytes(b'Not signed')
    try:current['verify_microsoft'](unsigned)
    except RuntimeError as err:
        assert hashlib.sha256(unsigned.read_bytes()).hexdigest() in str(err) and '"status"' in str(err)
        print('Unsigned fixture rejected:',str(err)[:600])
    else:raise AssertionError('Unsigned file accepted')
    folder=temp/'Studio Å folders'
    folder.mkdir()
    original_works=choose(old['picker'],folder,'cancel',original=True)
    if original_works:choose(old['picker'],folder,'accept',original=True)
    fixed=runpy.run_path(str(root/'engine/folder_picker.py'))
    choose(fixed,folder,'cancel')
    choose(fixed,folder,'accept')
    print('Original picker worked under polluted module path:',original_works)
