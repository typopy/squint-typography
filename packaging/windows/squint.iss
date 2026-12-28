; SPDX-License-Identifier: AGPL-3.0-only
; Build with packaging/windows/build.ps1 (passes AppVersion).
#ifndef AppVersion
  #error AppVersion must be supplied by the build script.
#endif

[Setup]
AppId={{FC2546E0-26D5-4835-9D8F-2B2238E4D7BA}
AppName=squint.
AppVersion={#AppVersion}
AppPublisher=typopy
DefaultDirName={localappdata}\Programs\squint
DefaultGroupName=squint.
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SourceDir=..\..
OutputDir=dist\installer
OutputBaseFilename=squint-{#AppVersion}-windows-x64-setup
SetupIconFile=squint.ico
UninstallDisplayIcon={app}\squint.exe
LicenseFile=dist\squint\LICENSE.txt
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "dist\squint\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\squint."; Filename: "{app}\squint.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\squint."; Filename: "{app}\squint.exe"; Tasks: desktopicon; WorkingDir: "{app}"

[Run]
Filename: "{app}\squint.exe"; Description: "Launch squint."; Flags: nowait postinstall skipifsilent
