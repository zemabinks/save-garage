param(
    [Parameter(Mandatory=$true)][int]$LauncherPid,
    [Parameter(Mandatory=$true)][ValidateSet('cancel','accept','dismiss','window','close')][string]$Action
)
$ErrorActionPreference = 'Stop'
Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
public static class QaWindows {
    private delegate bool EnumCallback(IntPtr handle, IntPtr unused);
    [DllImport("user32.dll")] private static extern bool EnumWindows(EnumCallback callback, IntPtr unused);
    [DllImport("user32.dll")] private static extern uint GetWindowThreadProcessId(IntPtr handle, out uint pid);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] private static extern int GetClassName(IntPtr handle, StringBuilder value, int size);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] private static extern int GetWindowText(IntPtr handle, StringBuilder value, int size);
    [DllImport("user32.dll")] private static extern bool IsWindowVisible(IntPtr handle);
    [DllImport("user32.dll")] public static extern IntPtr GetDlgItem(IntPtr handle, int id);
    [DllImport("user32.dll")] public static extern bool IsWindowEnabled(IntPtr handle);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr handle, uint message, IntPtr wParam, IntPtr lParam);
    public static IntPtr Find(int pid, bool dialog) {
        IntPtr found = IntPtr.Zero;
        EnumWindows(delegate(IntPtr h, IntPtr u) {
            uint owner; GetWindowThreadProcessId(h, out owner);
            if (owner != pid || !IsWindowVisible(h)) return true;
            var text = new StringBuilder(256);
            if (dialog) { GetClassName(h,text,256); if (text.ToString() != "#32770") return true; }
            else { GetWindowText(h,text,256); if (text.ToString() != "Garage Development Build") return true; }
            found=h; return false;
        },IntPtr.Zero);
        return found;
    }
}
'@
$deadline = [DateTime]::UtcNow.AddSeconds(35)
do {
    if ($Action -in 'window','close') {
        $h = [QaWindows]::Find($LauncherPid,$false)
        if ($h -ne [IntPtr]::Zero) {
            if ($Action -eq 'close' -and ![QaWindows]::PostMessage($h,0x10,[IntPtr]::Zero,[IntPtr]::Zero)) { throw 'Owned WM_CLOSE failed' }
            @{action=$Action;launcherPid=$LauncherPid;windowTitle='Garage Development Build'} | ConvertTo-Json -Compress
            exit 0
        }
    } else {
        $processes = @(Get-CimInstance Win32_Process -Property ProcessId,ParentProcessId,Name,CommandLine)
        $engineIds = @($processes | Where-Object { $_.ParentProcessId -eq $LauncherPid -and $_.Name -eq 'GarageEngine.exe' } | ForEach-Object ProcessId)
        $pickers = $processes | Where-Object { $_.ParentProcessId -in $engineIds -and $_.Name -eq 'powershell.exe' }
        if ($Action -eq 'dismiss') {
            # Recover from an inaccessible dialog only in this disposable runner. Match the exact picker script
            # as well as both parent process identities; never close another PowerShell window.
            $owned = @($pickers | Where-Object { $_.CommandLine -match 'Windows.Forms.FolderBrowserDialog' })
            foreach ($item in $owned) { Stop-Process -Id $item.ProcessId -ErrorAction SilentlyContinue }
            @{action=$Action;launcherPid=$LauncherPid;dismissed=$owned.Count} | ConvertTo-Json -Compress
            exit 0
        }
        foreach ($picker in $pickers) {
            $h = [QaWindows]::Find($picker.ProcessId,$true)
            if ($h -eq [IntPtr]::Zero) { continue }
            $id = if ($Action -eq 'accept') { 1 } else { 2 }
            $button = [QaWindows]::GetDlgItem($h,$id)
            if ($button -eq [IntPtr]::Zero -or ![QaWindows]::IsWindowEnabled($button)) { continue }
            if (![QaWindows]::PostMessage($button,0xF5,[IntPtr]::Zero,[IntPtr]::Zero)) { throw 'Owned folder dialog button failed' }
            @{action=$Action;launcherPid=$LauncherPid;enginePid=$picker.ParentProcessId;pickerPid=$picker.ProcessId;buttonId=$id} | ConvertTo-Json -Compress
            exit 0
        }
    }
    Start-Sleep -Milliseconds 250
} while ([DateTime]::UtcNow -lt $deadline)
throw "Could not locate the owned $Action window or enabled control"
