; Inno Setup telepítő – Point Cloud Hoster
; a menükben és ablakokban nyelvenként: {cm:AppName}
#define AppName "Point Cloud Hoster"
#define AppVersion "2.0.1"
#define AppExe "PointCloudHoster.exe"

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
DefaultDirName={autopf}\Point Cloud Hoster
DefaultGroupName={cm:AppName}
UninstallDisplayIcon={app}\{#AppExe}
SetupIconFile=..\assets\icon.ico
OutputDir=..\dist
OutputBaseFilename=PointCloudHoster-Setup-{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
LZMANumBlockThreads=8
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
WizardStyle=modern
DisableProgramGroupPage=yes
; éles szerveren: csak a saját programunkat zárhatja be, más szolgáltatást nem, és újraindítást sem kér
CloseApplications=yes
CloseApplicationsFilter={#AppExe},PontfelhoRitkito.exe,PontfelhoNezo.exe,LgsxReader.exe,PotreeConverter.exe
RestartApplications=no
RestartIfNeededByRun=no
AlwaysRestart=no

[Languages]
Name: "hungarian"; MessagesFile: "compiler:Languages\Hungarian.isl"; LicenseFile: "..\build\licenc_es_tajekoztato.txt"; InfoBeforeFile: "..\build\jogi_informaciok.txt"
Name: "english"; MessagesFile: "compiler:Default.isl"; LicenseFile: "..\build\license_and_notice.txt"; InfoBeforeFile: "..\build\legal_information.txt"

[CustomMessages]
hungarian.AppName=Point Cloud Hoster
english.AppName=Point Cloud Hoster
hungarian.FirewallTask=Tűzfal-kivétel a hálózati szerver üzemhez (helyi és tartományi hálózat)
english.FirewallTask=Firewall exception for network server mode (private and domain networks)
hungarian.NetworkGroup=Hálózat:
english.NetworkGroup=Network:
hungarian.ThirdPartyIcon=harmadik felek összetevői
english.ThirdPartyIcon=third-party components
hungarian.TermsIcon=licenc
english.TermsIcon=licence

; a szavatosság és a felelősség kizárásának külön tudomásulvétele (Ptk. 6:78. §); a licencet nem szűkíti
hungarian.KeyTermsTitle=Fontos tudnivalók
english.KeyTermsTitle=Important information
hungarian.KeyTermsSub=A folytatáshoz kérjük, olvassa el és fogadja el.
english.KeyTermsSub=Please read and accept to continue.
hungarian.KeyTermsText=A szoftver ingyenes és nyílt forráskódú (MIT licenc), és „jelenlegi állapotában”, szavatosság és jótállás nélkül áll rendelkezésre.%n%nA szerzők a jogszabály által megengedett legteljesebb mértékben kizárják a felelősségüket a szoftver használatából eredő károkért, ideértve az adatvesztést, a hibás mérést és az ezekre alapozott döntéseket.%n%nA mérési és feldolgozási eredmények tájékoztató jellegűek. A szoftver nem hitelesített mérőeszköz; az eredményeket felhasználás előtt független módon ellenőrizni kell.%n%nA hálózati szerver biztonságáért és a kezelt (személyes) adatokért a szoftver használója, illetve a szerver üzemeltetője felel.
english.KeyTermsText=The software is free and open source (MIT License) and is provided "as is", without any warranty or guarantee.%n%nTo the fullest extent permitted by law, the authors exclude their liability for damage arising from the use of the software, including loss of data, incorrect measurements and decisions based on them.%n%nMeasurement and processing results are for information only. The software is not a certified measuring instrument; results must be verified independently before use.%n%nThe user of the software or the operator of the server is responsible for the security of the network server and for the (personal) data handled.
hungarian.KeyTermsAccept=A fentieket megismertem, és kifejezetten elfogadom.
english.KeyTermsAccept=I have read the above and expressly accept it.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "firewall"; Description: "{cm:FirewallTask}"; GroupDescription: "{cm:NetworkGroup}"; Check: IsAdminInstallMode

[Files]
Source: "..\dist\PointCloudHoster\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
Type: files; Name: "{app}\licenses\FELHASZNALASI_FELTETELEK.txt"
Type: files; Name: "{app}\licenses\TERMS_OF_USE.txt"
; 2.0 előtti név (Pontfelhő Ritkító / Point Cloud Thinner): a régi indítófájl és parancsikonok eltávolítása
Type: files; Name: "{app}\PontfelhoRitkito.exe"
Type: files; Name: "{autoprograms}\Point Cloud Hoster – felhasználási feltételek.lnk"
Type: files; Name: "{autoprograms}\Point Cloud Hoster – terms of use.lnk"
Type: files; Name: "{autoprograms}\Pontfelhő Ritkító.lnk"
Type: files; Name: "{autoprograms}\Pontfelhő Ritkító – *.lnk"
Type: files; Name: "{autoprograms}\Point Cloud Thinner.lnk"
Type: files; Name: "{autoprograms}\Point Cloud Thinner – *.lnk"
Type: files; Name: "{autodesktop}\Pontfelhő Ritkító.lnk"
Type: files; Name: "{autodesktop}\Point Cloud Thinner.lnk"

[Icons]
Name: "{autoprograms}\{cm:AppName} – {cm:ThirdPartyIcon}"; Filename: "{app}\licenses\HARMADIK_FELEK.txt"; Languages: hungarian
Name: "{autoprograms}\{cm:AppName} – {cm:TermsIcon}"; Filename: "{app}\licenses\LICENC_ES_TAJEKOZTATO.txt"; Languages: hungarian
Name: "{autoprograms}\{cm:AppName} – {cm:ThirdPartyIcon}"; Filename: "{app}\licenses\THIRD_PARTY_NOTICES.txt"; Languages: english
Name: "{autoprograms}\{cm:AppName} – {cm:TermsIcon}"; Filename: "{app}\licenses\LICENSE_AND_NOTICE.txt"; Languages: english
Name: "{autoprograms}\{cm:AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{cm:AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[INI]
; a program nyelve = a telepítő nyelve (a program a language.ini-ből olvassa)
Filename: "{app}\language.ini"; Section: "app"; Key: "lang"; String: "{language}"

[UninstallDelete]
Type: files; Name: "{app}\language.ini"

[Run]
; csak az EBBEN a mappában lévő programra szóló szabály törlődik, más példányé nem
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""Pontfelho Ritkito szerver"" dir=in program=""{app}\PontfelhoRitkito.exe"""; Flags: runhidden; Tasks: firewall
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""Point Cloud Hoster szerver"" dir=in program=""{app}\{#AppExe}"""; Flags: runhidden; Tasks: firewall
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall add rule name=""Point Cloud Hoster szerver"" dir=in action=allow protocol=TCP program=""{app}\{#AppExe}"" profile=private,domain enable=yes"; Flags: runhidden; Tasks: firewall
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{cm:AppName}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""Point Cloud Hoster szerver"" dir=in program=""{app}\{#AppExe}"""; Flags: runhidden; RunOnceId: "fwdel"; Check: IsAdminInstallMode

[Code]
var
  KeyTermsPage: TWizardPage;
  KeyTermsCheck: TNewCheckBox;

procedure KeyTermsClick(Sender: TObject);
begin
  WizardForm.NextButton.Enabled := KeyTermsCheck.Checked;
end;

procedure InitializeWizard();
var
  Memo: TNewMemo;
begin
  KeyTermsPage := CreateCustomPage(wpLicense, CustomMessage('KeyTermsTitle'), CustomMessage('KeyTermsSub'));
  KeyTermsCheck := TNewCheckBox.Create(KeyTermsPage);
  KeyTermsCheck.Parent := KeyTermsPage.Surface;
  KeyTermsCheck.Left := 0;
  KeyTermsCheck.Width := KeyTermsPage.SurfaceWidth;
  KeyTermsCheck.Height := ScaleY(22);
  KeyTermsCheck.Top := KeyTermsPage.SurfaceHeight - KeyTermsCheck.Height;
  KeyTermsCheck.Anchors := [akLeft, akRight, akBottom];
  KeyTermsCheck.Caption := CustomMessage('KeyTermsAccept');
  KeyTermsCheck.OnClick := @KeyTermsClick;
  Memo := TNewMemo.Create(KeyTermsPage);
  Memo.Parent := KeyTermsPage.Surface;
  Memo.SetBounds(0, 0, KeyTermsPage.SurfaceWidth, KeyTermsCheck.Top - ScaleY(8));
  Memo.Anchors := [akLeft, akTop, akRight, akBottom];
  Memo.ReadOnly := True;
  Memo.ScrollBars := ssVertical;
  Memo.Text := CustomMessage('KeyTermsText');
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  // csendes telepítésnél nincs felület; a licenc és a tájékoztató a licenses mappába kerül
  Result := (PageID = KeyTermsPage.ID) and WizardSilent;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID = KeyTermsPage.ID then
    WizardForm.NextButton.Enabled := KeyTermsCheck.Checked;
end;
