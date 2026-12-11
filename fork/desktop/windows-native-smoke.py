"""Exercise the actual Windows window with disposable data and its normal guarded Quit."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time


def check(executable, evidence, *, engine=None, script=None):
    if os.name != 'nt':
        raise RuntimeError('The native Windows check must run on Windows')
    evidence = Path(evidence).resolve()
    evidence.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='Native Studio Å ', dir=evidence) as temporary:
        profile = Path(temporary) / 'profile'
        env = {k: v for k, v in os.environ.items() if not k.startswith(('SAVEGARAGE_', 'GARAGEDEV_'))}
        env['GARAGEDEV_DATA_DIR'] = str(profile)
        conflicting = Path(temporary) / 'must-not-be-used'
        env['SAVEGARAGE_DATA'] = str(conflicting)
        if engine:
            env['GARAGEDEV_NATIVE_TEST_ENGINE'] = str(engine)
            env['GARAGEDEV_NATIVE_TEST_SCRIPT'] = str(script)
        log = evidence / 'native-window.log'
        with log.open('wb') as output:
            process = subprocess.Popen([str(executable), '--native-check'], env=env, stdout=output, stderr=subprocess.STDOUT)
        try:
            process.wait(timeout=180)
        finally:
            if process.poll() is None:
                callback = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
                ctypes.windll.user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
                ctypes.windll.user32.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
                ctypes.windll.user32.EnumWindows.argtypes = [callback, ctypes.c_void_p]
                def close(window, unused):
                    pid = ctypes.c_ulong()
                    ctypes.windll.user32.GetWindowThreadProcessId(window, ctypes.byref(pid))
                    if pid.value == process.pid:
                        ctypes.windll.user32.PostMessageW(window, 0x0010, 0, 0)
                    return True
                ctypes.windll.user32.EnumWindows(callback(close), 0)
                try:
                    process.wait(timeout=12)
                except subprocess.TimeoutExpired:
                    process.terminate()  # Owned disposable QA window only; never a user's app or save task.
                    process.wait(timeout=10)
        text = log.read_text(encoding='utf-8', errors='replace')
        if process.returncode != 0:
            raise AssertionError('The native window failed: ' + text[-2000:])
        assert 'Native editor loaded in WebView2' in text
        rows = [json.loads(row[len('NATIVE_CHECK '):]) for row in text.splitlines() if row.startswith('NATIVE_CHECK ')]
        assert len(rows) == 1, text[-2000:]
        report = rows[0]
        assert all(report[k] is True for k in ['editorRendered', 'tokenProtection', 'editGuard', 'externalNavigationBlocked', 'footerQuitSuppressed', 'exportConsentProtected'])
        deadline = time.monotonic() + 15
        while True:
            try:
                socket.create_connection(('127.0.0.1', report['port']), timeout=.5).close()
            except OSError:
                break
            if time.monotonic() >= deadline:
                raise AssertionError('The owned engine remained after native guarded Quit')
            time.sleep(.2)
        assert not conflicting.exists(), 'An inherited data override escaped the selected development profile'
        report.update(nativeWindow=True, guardedQuit=True, ownedEngineClosed=True,
                      profileIsolated=True, executable=str(executable), engineKind='source' if engine else 'packaged')
        (evidence / 'native-window-check.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(report))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--engine', type=Path)
    parser.add_argument('--script', type=Path)
    args = parser.parse_args()
    check(args.exe, args.evidence, engine=args.engine, script=args.script)
