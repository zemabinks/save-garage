"""Compile the fork's Windows window against a pinned WebView2 SDK; never bundle a browser copy."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import urllib.request
import zipfile

SDK_VERSION = '1.0.4370.26'
SDK_SHA256 = '1c0dacac84b70109b3fd42f90c53a0ba942abc3a87590d7a4e0ccd86e4a06cf4'
SDK_URL = f'https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/{SDK_VERSION}/microsoft.web.webview2.{SDK_VERSION}.nupkg'
BOOTSTRAPPER_URL = 'https://go.microsoft.com/fwlink/p/?LinkId=2124703'


def fetch(url, destination, maximum, digest=None):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.is_file() and (digest is None or hashlib.sha256(destination.read_bytes()).hexdigest() == digest):
        return destination
    temporary = destination.with_suffix(destination.suffix + '.incoming')
    try:
        with urllib.request.urlopen(url, timeout=90) as response:
            data = response.read(maximum + 1)
        if len(data) > maximum or (digest and hashlib.sha256(data).hexdigest() != digest):
            raise ValueError('Dependency download did not match its verified identity')
        temporary.write_bytes(data)
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


def verify_microsoft(executable):
    # PowerShell 7 may pass its incompatible modules to the Windows PowerShell 5.1 child.
    system_shell = Path(os.environ.get('SystemRoot') or r'C:\Windows') / 'System32/WindowsPowerShell/v1.0'
    env = {key: value for key, value in os.environ.items() if key.lower() != 'psmodulepath'}
    env.update(PSModulePath=str(system_shell / 'Modules'), GARAGEDEV_WEBVIEW_SETUP=str(executable.resolve()))
    script = r"""$ErrorActionPreference='Stop'
        [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
        $signature=Get-AuthenticodeSignature -LiteralPath $env:GARAGEDEV_WEBVIEW_SETUP
        [pscustomobject]@{
            status=[string]$signature.Status; statusMessage=$signature.StatusMessage
            publisher=$signature.SignerCertificate.Subject; thumbprint=$signature.SignerCertificate.Thumbprint
            timestampThumbprint=$signature.TimeStamperCertificate.Thumbprint
        } | ConvertTo-Json -Compress
        if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch '(^|,\s*)O=Microsoft Corporation(,|$)') {
            exit 1
        }
    """
    result = subprocess.run([str(system_shell / 'powershell.exe'), '-NoProfile', '-NonInteractive', '-Command', script],
                            env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if result.returncode:
        digest = hashlib.sha256(executable.read_bytes()).hexdigest()
        detail = (result.stdout + '\n' + result.stderr).strip()[:4096]
        raise RuntimeError(f'WebView2 signature verification failed (exit {result.returncode}, '
                           f'{executable.stat().st_size} bytes, SHA-256 {digest}): {detail}')
    return json.loads(result.stdout)


def ensure_runtime(folder):
    """Use the already verified Microsoft bootstrapper only if the shared runtime is missing."""
    folder = Path(folder)
    command = [str(folder / 'GarageDevBuild.exe'), '--runtime-status']
    status = subprocess.run(command, capture_output=True, text=True, timeout=30)
    if status.returncode:
        subprocess.run([str(folder / 'WebView2Setup.exe'), '/silent', '/install'], check=True, timeout=300)
        status = subprocess.run(command, capture_output=True, text=True, timeout=30)
    if status.returncode:
        raise RuntimeError('The shared Microsoft WebView2 Runtime did not become available')
    return status.stdout.strip()


def build(folder, source, icon, version, cache):
    if os.name != 'nt':
        raise RuntimeError('Compile and verify the Windows window on Windows')
    folder, source, icon, cache = map(Path, (folder, source, icon, cache))
    folder.mkdir(parents=True, exist_ok=True)
    sdk = fetch(SDK_URL, cache / f'webview2-{SDK_VERSION}.nupkg', 32 << 20, SDK_SHA256)
    copies = {
        'lib/net462/Microsoft.Web.WebView2.Core.dll': 'Microsoft.Web.WebView2.Core.dll',
        'lib/net462/Microsoft.Web.WebView2.WinForms.dll': 'Microsoft.Web.WebView2.WinForms.dll',
        'runtimes/win-x64/native/WebView2Loader.dll': 'runtimes/win-x64/native/WebView2Loader.dll',
        'LICENSE.txt': 'third-party-licenses/Microsoft.Web.WebView2/LICENSE.txt',
    }
    with zipfile.ZipFile(sdk) as package:
        for name, relative in copies.items():
            target = folder / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(package.read(name))
    setup = fetch(BOOTSTRAPPER_URL, cache / 'WebView2Setup.exe', 8 << 20)
    signature = verify_microsoft(setup)
    shutil.copyfile(setup, folder / 'WebView2Setup.exe')
    matched = re.fullmatch(r'(\d+)\.(\d+)\.(\d+)-dev\.(\d+)', version)
    if not matched:
        raise ValueError('An explicit development version is required')
    numeric = '.'.join(matched.groups())
    assembly = cache / 'WindowsAssemblyInfo.cs'
    assembly.write_text('using System.Reflection;\n' + '\n'.join([
        '[assembly:AssemblyTitle("Garage Development Build")]',
        '[assembly:AssemblyCompany("zemabinks/save-garage contributors (unofficial)")]',
        f'[assembly:AssemblyVersion("{numeric}")]', f'[assembly:AssemblyFileVersion("{numeric}")]',
        f'[assembly:AssemblyInformationalVersion("{version}")]',
    ]) + '\n', encoding='utf-8')
    compiler = Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    if not compiler.is_file():
        raise RuntimeError('The Windows .NET Framework compiler is unavailable')
    command = [str(compiler), '/nologo', '/target:winexe', '/platform:x64', '/codepage:65001',
               '/out:' + str(folder / 'GarageDevBuild.exe'), '/win32icon:' + str(icon)]
    for reference in ['System.dll', 'System.Core.dll', 'System.Drawing.dll', 'System.Windows.Forms.dll',
                      'System.Net.Http.dll', 'System.Web.Extensions.dll']:
        command.append('/reference:' + reference)
    for reference in ['Microsoft.Web.WebView2.Core.dll', 'Microsoft.Web.WebView2.WinForms.dll']:
        command.append('/reference:' + str(folder / reference))
    manifest = cache / 'WindowsWindow.manifest'
    manifest.write_text('''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
  <assemblyIdentity version="1.0.0.0" processorArchitecture="amd64" name="GarageDevBuild" type="win32"/>
  <trustInfo xmlns="urn:schemas-microsoft-com:asm.v3"><security><requestedPrivileges><requestedExecutionLevel level="asInvoker" uiAccess="false"/></requestedPrivileges></security></trustInfo>
  <application xmlns="urn:schemas-microsoft-com:asm.v3"><windowsSettings>
    <dpiAware xmlns="http://schemas.microsoft.com/SMI/2005/WindowsSettings">true/pm</dpiAware>
    <dpiAwareness xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">PerMonitorV2</dpiAwareness>
    <longPathAware xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">true</longPathAware>
  </windowsSettings></application>
</assembly>''', encoding='utf-8')
    subprocess.run(command + ['/win32manifest:' + str(manifest), str(source), str(assembly)], check=True)
    (folder / 'Start in browser.cmd').write_text('@echo off\n"%~dp0GarageEngine.exe" --open\n', encoding='utf-8')
    receipt = {'sdkVersion': SDK_VERSION, 'sdkSha256': SDK_SHA256,
               'runtimeInstallerSha256': hashlib.sha256(setup.read_bytes()).hexdigest(),
               'runtimeInstallerSignature': signature, 'runtimeDistribution': 'Microsoft Evergreen; install only when missing',
               'launcher': 'GarageDevBuild.exe', 'engine': 'GarageEngine.exe'}
    (folder / 'third-party-licenses/Microsoft.Web.WebView2/VERSIONS.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(receipt))
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for name in ['folder', 'source', 'icon', 'cache']:
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--version', required=True)
    options = parser.parse_args()
    build(options.folder, options.source, options.icon, options.version, options.cache)
