; Inno Setup telepítő – Pontfelhő Ritkító
; a menükben és ablakokban nyelvenként: {cm:AppName}
#define AppName "Pontfelhő Ritkító"
#define AppVersion "1.10.2"
#define AppExe "PontfelhoRitkito.exe"

[Setup]
AppId={{6B0E8F43-2C1D-4E7A-9A51-6E2B4C8D9F10}
AppName={cm:AppName}
AppVersion={#AppVersion}
AppPublisher="HuszarosMark"
AppCopyright=Copyright © 2026 HuszarosMark
VersionInfoCompany=HuszarosMark
VersionInfoCopyright=Copyright © 2026 HuszarosMark
VersionInfoProductName={#AppName}
VersionInfoVersion={#AppVersion}
DefaultDirName={autopf}\PontfelhoRitkito
DefaultGroupName={cm:AppName}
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
Name: "hungarian"; MessagesFile: "compiler:Languages\Hungarian.isl"; LicenseFile: "..\build\felhasznalasi_feltetelek.txt"; InfoBeforeFile: "..\build\jogi_informaciok.txt"
Name: "english"; MessagesFile: "compiler:Default.isl"; LicenseFile: "..\build\terms_of_use.txt"; InfoBeforeFile: "..\build\legal_information.txt"

[CustomMessages]
hungarian.AppName=Pontfelhő Ritkító
english.AppName=Point Cloud Thinner
hungarian.FirewallTask=Tűzfal-kivétel a hálózati szerver üzemhez (helyi és tartományi hálózat)
english.FirewallTask=Firewall exception for network server mode (private and domain networks)
hungarian.NetworkGroup=Hálózat:
english.NetworkGroup=Network:
hungarian.ThirdPartyIcon=harmadik felek összetevői
english.ThirdPartyIcon=third-party components
hungarian.TermsIcon=felhasználási feltételek
english.TermsIcon=terms of use

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "firewall"; Description: "{cm:FirewallTask}"; GroupDescription: "{cm:NetworkGroup}"; Check: IsAdminInstallMode

[Files]
Source: "..\dist\PontfelhoRitkito\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{cm:AppName} – {cm:ThirdPartyIcon}"; Filename: "{app}\licenses\HARMADIK_FELEK.txt"; Languages: hungarian
Name: "{autoprograms}\{cm:AppName} – {cm:TermsIcon}"; Filename: "{app}\licenses\FELHASZNALASI_FELTETELEK.txt"; Languages: hungarian
Name: "{autoprograms}\{cm:AppName} – {cm:ThirdPartyIcon}"; Filename: "{app}\licenses\THIRD_PARTY_NOTICES.txt"; Languages: english
Name: "{autoprograms}\{cm:AppName} – {cm:TermsIcon}"; Filename: "{app}\licenses\TERMS_OF_USE.txt"; Languages: english
Name: "{autoprograms}\{cm:AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{cm:AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[INI]
; a program nyelve = a telepítő nyelve (a program a language.ini-ből olvassa)
Filename: "{app}\language.ini"; Section: "app"; Key: "lang"; String: "{language}"

[UninstallDelete]
Type: files; Name: "{app}\language.ini"

[Run]
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""Pontfelho Ritkito szerver"""; Flags: runhidden; Tasks: firewall
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall add rule name=""Pontfelho Ritkito szerver"" dir=in action=allow protocol=TCP program=""{app}\{#AppExe}"" profile=private,domain enable=yes"; Flags: runhidden; Tasks: firewall
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{cm:AppName}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""Pontfelho Ritkito szerver"""; Flags: runhidden; RunOnceId: "fwdel"; Check: IsAdminInstallMode
