; Fork-only per-user installer. Never changes the official app or deletes runtime data.
[Setup]
AppId={{EAA9CA04-25AD-4A8B-9B22-9C3AC512F43A}
AppName=Garage Development Build
AppVersion={#BuildVersion}
AppPublisher=zemabinks/save-garage contributors (unofficial)
AppPublisherURL=https://github.com/zemabinks/save-garage
AppSupportURL=https://github.com/zemabinks/save-garage/issues/new/choose
DefaultDirName={localappdata}\Programs\GarageDevBuild
DefaultGroupName=Garage Development Build
PrivilegesRequired=lowest
MinVersion=10.0.17763
OutputDir={#Output}
OutputBaseFilename={#OutputName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\GarageDevBuild.exe
InfoBeforeFile={#Stage}\START-HERE.txt
CloseApplications=yes
[Files]
Source: "{#Stage}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\Garage Development Build"; Filename: "{app}\GarageDevBuild.exe"
Name: "{autodesktop}\Garage Development Build"; Filename: "{app}\GarageDevBuild.exe"; Tasks: desktopicon
[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked
[Code]
function NeedsWebView2: Boolean;
var Version: String;
begin
  Result := not ((RegQueryStringValue(HKLM32, 'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', Version) and (Version <> '') and (Version <> '0.0.0.0')) or
                 (RegQueryStringValue(HKCU, 'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', Version) and (Version <> '') and (Version <> '0.0.0.0')));
end;

[Run]
Filename: "{app}\WebView2Setup.exe"; Parameters: "/silent /install"; StatusMsg: "Installing the shared Microsoft WebView2 component..."; Check: NeedsWebView2; Flags: waituntilterminated
Filename: "{app}\GarageDevBuild.exe"; Description: "Open Garage Development Build"; Flags: nowait postinstall skipifsilent
