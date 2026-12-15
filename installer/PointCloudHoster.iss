; Inno Setup telepítő – Point Cloud Hoster
; a menükben és ablakokban nyelvenként: {cm:AppName}
#define AppName "Point Cloud Hoster"
#define AppVersion "2.0.0"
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

[Languages]
Name: "hungarian"; MessagesFile: "compiler:Languages\Hungarian.isl"; LicenseFile: "..\build\felhasznalasi_feltetelek.txt"; InfoBeforeFile: "..\build\jogi_informaciok.txt"
Name: "english"; MessagesFile: "compiler:Default.isl"; LicenseFile: "..\build\terms_of_use.txt"; InfoBeforeFile: "..\build\legal_information.txt"

[CustomMessages]
hungarian.AppName=Point Cloud Hoster
english.AppName=Point Cloud Hoster
hungarian.FirewallTask=Tűzfal-kivétel a hálózati szerver üzemhez (helyi és tartományi hálózat)
english.FirewallTask=Firewall exception for network server mode (private and domain networks)
hungarian.NetworkGroup=Hálózat:
english.NetworkGroup=Network:
hungarian.ThirdPartyIcon=harmadik felek összetevői
english.ThirdPartyIcon=third-party components
hungarian.TermsIcon=felhasználási feltételek
english.TermsIcon=terms of use

; a lényeges, a jogszabályoktól eltérő feltételek külön elfogadása (Ptk. 6:78. §)
hungarian.KeyTermsTitle=Kiemelt feltételek
english.KeyTermsTitle=Key terms
hungarian.KeyTermsSub=Ezeket a rendelkezéseket külön el kell fogadnia.
english.KeyTermsSub=These provisions require your separate acceptance.
hungarian.KeyTermsText=A Szoftver díjmentes, és „jelenlegi állapotában”, szavatosság és jótállás nélkül áll rendelkezésre (9. pont).%n%nA kiadó a jogszabály által megengedett legteljesebb mértékben kizárja a felelősségét a Szoftver használatából eredő károkért, ideértve az adatvesztést, a hibás mérést és az ezekre alapozott döntéseket (10. pont).%n%nA mérési és feldolgozási eredmények tájékoztató jellegűek. A Szoftver nem hitelesített mérőeszköz; az eredményeket felhasználás előtt független módon ellenőrizni kell (7. és 8. pont).%n%nA hálózati szerver üzemeltetéséért, biztonságáért és a kezelt (személyes) adatokért a Felhasználó felel (8. és 12. pont).%n%nA nem fogyasztó Felhasználó megtéríti a kiadónak a Felhasználó magatartása miatt harmadik személyek által érvényesített igényekből eredő kárát (11. pont).
english.KeyTermsText=The Software is free of charge and provided "as is", without any warranty or guarantee (section 9).%n%nTo the fullest extent permitted by law, the publisher excludes its liability for damage arising from the use of the Software, including loss of data, incorrect measurements and decisions based on them (section 10).%n%nMeasurement and processing results are for information only. The Software is not a certified measuring instrument; results must be verified independently before use (sections 7 and 8).%n%nThe User is responsible for operating and securing the network server and for the (personal) data handled (sections 8 and 12).%n%nA User who is not a consumer compensates the publisher for damage resulting from third-party claims caused by that User's conduct (section 11).
hungarian.KeyTermsAccept=A fenti rendelkezéseket megismertem, és kifejezetten elfogadom.
english.KeyTermsAccept=I have read the above provisions and expressly accept them.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "firewall"; Description: "{cm:FirewallTask}"; GroupDescription: "{cm:NetworkGroup}"; Check: IsAdminInstallMode

[Files]
Source: "..\dist\PointCloudHoster\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; 2.0 előtti név (Pontfelhő Ritkító / Point Cloud Thinner): a régi indítófájl és parancsikonok eltávolítása
Type: files; Name: "{app}\PontfelhoRitkito.exe"
Type: files; Name: "{autoprograms}\Pontfelhő Ritkító.lnk"
Type: files; Name: "{autoprograms}\Pontfelhő Ritkító – *.lnk"
Type: files; Name: "{autoprograms}\Point Cloud Thinner.lnk"
Type: files; Name: "{autoprograms}\Point Cloud Thinner – *.lnk"
Type: files; Name: "{autodesktop}\Pontfelhő Ritkító.lnk"
Type: files; Name: "{autodesktop}\Point Cloud Thinner.lnk"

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
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""Point Cloud Hoster szerver"""; Flags: runhidden; Tasks: firewall
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall add rule name=""Point Cloud Hoster szerver"" dir=in action=allow protocol=TCP program=""{app}\{#AppExe}"" profile=private,domain enable=yes"; Flags: runhidden; Tasks: firewall
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{cm:AppName}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""Point Cloud Hoster szerver"""; Flags: runhidden; RunOnceId: "fwdel"; Check: IsAdminInstallMode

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
  // csendes telepítésnél nincs felület; a feltételek bevezetője szerint a telepítés is elfogadás
  Result := (PageID = KeyTermsPage.ID) and WizardSilent;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID = KeyTermsPage.ID then
    WizardForm.NextButton.Enabled := KeyTermsCheck.Checked;
end;
