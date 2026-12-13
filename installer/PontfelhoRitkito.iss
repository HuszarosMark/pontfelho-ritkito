; Inno Setup telepítő – Pontfelhő Ritkító
#define AppName "Pontfelhő Ritkító"
#define AppVersion "1.8.0"
#define AppExe "PontfelhoRitkito.exe"

[Setup]
AppId={{6B0E8F43-2C1D-4E7A-9A51-6E2B4C8D9F10}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher="HuszarosMark"
AppCopyright=Copyright (c) 2026 HuszarosMark · Potree (c) 2011-2020 Markus Schütz (BSD-2-Clause)
VersionInfoCompany=HuszarosMark
VersionInfoCopyright=Copyright (c) 2026 HuszarosMark
VersionInfoProductName={#AppName}
VersionInfoVersion={#AppVersion}
InfoBeforeFile=..\build\jogi_informaciok.txt
DefaultDirName={autopf}\PontfelhoRitkito
DefaultGroupName={#AppName}
UninstallDisplayIcon={app}\{#AppExe}
SetupIconFile=..\assets\icon.ico
OutputDir=..\dist
OutputBaseFilename=PontfelhoRitkito-Setup-{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
LZMANumBlockThreads=8
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
WizardStyle=modern
DisableProgramGroupPage=yes

[Languages]
Name: "hungarian"; MessagesFile: "compiler:Languages\Hungarian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "firewall"; Description: "Tűzfal-kivétel a hálózati szerver üzemhez (helyi és tartományi hálózat)"; GroupDescription: "Hálózat:"; Check: IsAdminInstallMode

[Files]
Source: "..\dist\PontfelhoRitkito\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName} – licencek"; Filename: "{app}\licenses\HARMADIK_FELEK.txt"
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""Pontfelho Ritkito szerver"""; Flags: runhidden; Tasks: firewall
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall add rule name=""Pontfelho Ritkito szerver"" dir=in action=allow protocol=TCP program=""{app}\{#AppExe}"" profile=private,domain enable=yes"; Flags: runhidden; Tasks: firewall
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""Pontfelho Ritkito szerver"""; Flags: runhidden; RunOnceId: "fwdel"; Check: IsAdminInstallMode
