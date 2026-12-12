"""Choose a model directory on the local service computer with its system dialog."""
import os
from pathlib import Path
import subprocess
import sys
import threading

LOCK = threading.Lock()


class PickerError(Exception):
    pass


def available():
    return sys.platform in ('darwin', 'win32')


def choose(initial):
    if not available():
        raise PickerError('picker_unavailable')
    if not LOCK.acquire(blocking=False):
        raise PickerError('picker_busy')
    try:
        folder = Path(initial)
        if not folder.is_absolute():
            raise PickerError('no_folder')
        while not folder.is_dir() and folder.parent != folder:
            folder = folder.parent
        env = dict(os.environ, SAVEGARAGE_PICKER_FOLDER=str(folder))
        if sys.platform == 'darwin':
            script = '''on run argv
                try
                    activate
                    set chosen to choose folder with prompt "Choose where to store Car Editor Studio models" default location (POSIX file (item 1 of argv))
                    return POSIX path of chosen
                on error number -128
                    return ""
                end try
            end run'''
            command = ['/usr/bin/osascript', '-e', script, str(folder)]
        else:
            from xbox_cloud.native_bridge import powershell
            try:
                executable = powershell()
            except Exception as exc:
                raise PickerError('picker_unavailable') from exc
            # The system Windows PowerShell needs its own modules even when launched from pwsh 7.
            env = {key: value for key, value in env.items() if key.lower() != 'psmodulepath'}
            env['PSModulePath'] = str(Path(os.environ.get('SystemRoot') or r'C:\Windows') /
                                      'System32/WindowsPowerShell/v1.0/Modules')
            script = '''$ErrorActionPreference='Stop'
                [Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
                Add-Type -AssemblyName System.Windows.Forms
                [Windows.Forms.Application]::EnableVisualStyles()
                $owner=New-Object Windows.Forms.Form
                $owner.TopMost=$true
                $dialog=New-Object Windows.Forms.FolderBrowserDialog
                $dialog.Description='Choose where to store Car Editor Studio models'
                $dialog.SelectedPath=$env:SAVEGARAGE_PICKER_FOLDER
                try {
                    if ($dialog.ShowDialog($owner) -eq 'OK') { [Console]::Write($dialog.SelectedPath) }
                } finally { $dialog.Dispose(); $owner.Dispose() }'''
            command = [executable, '-NoProfile', '-STA', '-Command', script]
        result = subprocess.run(command, env=env, capture_output=True, text=True, encoding='utf-8',
                                timeout=300, creationflags=0x08000000 if sys.platform == 'win32' else 0)
        if result.returncode:
            raise PickerError('picker_failed')
        selected = result.stdout.rstrip('\r\n') if sys.platform == 'darwin' else result.stdout
        if not selected:
            return None
        path = Path(selected)
        if not path.is_absolute() or not path.is_dir():
            raise PickerError('no_folder')
        return str(path)
    except (OSError, subprocess.SubprocessError) as exc:
        raise PickerError('picker_failed') from exc
    finally:
        LOCK.release()
