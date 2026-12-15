"""Choose a model ZIP or directory on the local service computer with its system dialog."""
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


def choose(initial, kind='destination'):
    if kind not in ('destination', 'zip', 'folder'):
        raise PickerError('bad_request')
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
        env = dict(os.environ, SAVEGARAGE_PICKER_FOLDER=str(folder), SAVEGARAGE_PICKER_KIND=kind)
        if sys.platform == 'darwin':
            script = '''on run argv
                try
                    activate
                    set startFolder to POSIX file (item 1 of argv)
                    set pickerKind to system attribute "SAVEGARAGE_PICKER_KIND"
                    if pickerKind is "zip" then
                        set chosen to choose file with prompt "Choose a model ZIP" of type {"zip"} default location startFolder
                    else if pickerKind is "folder" then
                        set chosen to choose folder with prompt "Choose a model folder to import" default location startFolder
                    else
                        set chosen to choose folder with prompt "Choose where to store Car Editor Studio models" default location startFolder
                    end if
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
            script = '''$ErrorActionPreference='Stop'
                [Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
                Add-Type -AssemblyName System.Windows.Forms
                [Windows.Forms.Application]::EnableVisualStyles()
                $owner=New-Object Windows.Forms.Form
                $owner.TopMost=$true
                $zip=$env:SAVEGARAGE_PICKER_KIND -eq 'zip'
                if ($zip) {
                    $dialog=New-Object Windows.Forms.OpenFileDialog
                    $dialog.Title='Choose a model ZIP'
                    $dialog.Filter='ZIP archives (*.zip)|*.zip'
                    $dialog.InitialDirectory=$env:SAVEGARAGE_PICKER_FOLDER
                    $dialog.CheckFileExists=$true
                    $dialog.RestoreDirectory=$true
                } else {
                    $dialog=New-Object Windows.Forms.FolderBrowserDialog
                    $dialog.Description='Choose a model folder to import'
                    $dialog.ShowNewFolderButton=$env:SAVEGARAGE_PICKER_KIND -eq 'destination'
                    if ($dialog.ShowNewFolderButton) { $dialog.Description='Choose where to store Car Editor Studio models' }
                    $dialog.SelectedPath=$env:SAVEGARAGE_PICKER_FOLDER
                }
                try {
                    if ($dialog.ShowDialog($owner) -eq 'OK') {
                        if ($zip) { [Console]::Write($dialog.FileName) }
                        else { [Console]::Write($dialog.SelectedPath) }
                    }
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
        if kind == 'zip':
            if not path.is_absolute() or path.suffix.lower() != '.zip' or not path.is_file():
                raise PickerError('bad_zip')
        elif not path.is_absolute() or not path.is_dir():
            raise PickerError('no_folder')
        return str(path)
    except (OSError, subprocess.SubprocessError) as exc:
        raise PickerError('picker_failed') from exc
    finally:
        LOCK.release()
