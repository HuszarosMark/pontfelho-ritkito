; Inno Setup telepÃ­tÅ‘ â€“ PontfelhÅ‘ RitkÃ­tÃ³
#define AppName "PontfelhÅ‘ RitkÃ­tÃ³"
#define AppVersion "1.2.1"
#define AppExe "PontfelhoRitkito.exe"

[Setup]
AppId={{6B0E8F43-2C1D-4E7A-9A51-6E2B4C8D9F10}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher="HuszarosMark"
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

[Files]
Source: "..\dist\PontfelhoRitkito\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
