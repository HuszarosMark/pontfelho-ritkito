# Teljes build: LGSX segédprogram + Python csomag + telepítő
# Követelmények: Python 3.12, .NET 8 SDK, Inno Setup 6, GitHub CLI (gh) a Potree letöltéséhez
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python -m pip install -r requirements.txt

dotnet publish lgsx_reader\LgsxReader.csproj -c Release -r win-x64 --self-contained true `
  -p:PublishSingleFile=true -p:InvariantGlobalization=true -o build\lgsx_reader

# Potree: konverter + webes nézet könyvtárai (hivatalos GitHub kiadások), helyi nézőszerver
if (-not (Test-Path build\potree\converter\PotreeConverter.exe)) {
  $dl = "build\dl"; New-Item -ItemType Directory -Force $dl | Out-Null
  gh release download 2.1.5 -R potree/PotreeConverter -p "PotreeConverter_2.1.5_x64_windows.zip" -D $dl --clobber
  gh release download 1.8.2 -R potree/potree -p "Potree_1.8.2.zip" -D $dl --clobber
  Expand-Archive "$dl\PotreeConverter_2.1.5_x64_windows.zip" "$dl\conv" -Force
  Expand-Archive "$dl\Potree_1.8.2.zip" "$dl\potree" -Force
  $c = "$dl\conv\PotreeConverter_2.1.5_x64_windows"
  New-Item -ItemType Directory -Force build\potree\converter | Out-Null
  Copy-Item "$c\PotreeConverter.exe","$c\laszip.dll","$c\README.md" build\potree\converter\
  Copy-Item "$c\licenses" build\potree\converter\ -Recurse -Force
  Copy-Item "$c\resources\page_template\libs" build\potree\libs -Recurse -Force
  Copy-Item "$dl\potree\Potree_1.8.2\LICENSE" build\potree\LICENSE_potree.txt
}
dotnet publish viewer_server\PontfelhoNezo.csproj -c Release -r win-x64 --self-contained true `
  -p:PublishSingleFile=true -p:PublishTrimmed=true -p:EnableCompressionInSingleFile=true -o build\viewer_server
Copy-Item build\viewer_server\PontfelhoNezo.exe build\potree\ -Force
Copy-Item viewer_template\index.html build\potree\index.html -Force
Copy-Item viewer_template\video build\potree\ -Recurse -Force
Copy-Item viewer_template\ui build\potree\ -Recurse -Force
New-Item -ItemType Directory -Force build\potree\libs\potree\resources\lang\hu | Out-Null
Copy-Item viewer_template\lang\hu\translation.json build\potree\libs\potree\resources\lang\hu\ -Force

.\.venv\Scripts\python installer\version_info.py
.\.venv\Scripts\pyinstaller --noconfirm --clean --windowed --name PointCloudHoster --icon assets\icon.ico --version-file build\version_info.txt `
  --add-binary "build\lgsx_reader\LgsxReader.exe;lgsx_reader" --add-data "build\potree;potree" --add-data "assets\icon.png;assets" --add-data "pontfelho_ritkito\web;pontfelho_ritkito\web" --collect-all pyfqmr `
  --collect-binaries open3d --collect-data open3d --collect-all pye57 --collect-all lazrs --collect-submodules laspy `
  --hidden-import pontfelho_ritkito.gui --hidden-import pontfelho_ritkito.server --hidden-import pontfelho_ritkito.firewall --hidden-import pontfelho_ritkito.tls --hidden-import pontfelho_ritkito.https_dialog --hidden-import pontfelho_ritkito.i18n --hidden-import pontfelho_ritkito.i18n_en `
  --exclude-module torch --exclude-module tensorflow --exclude-module matplotlib --exclude-module tkinter --exclude-module IPython `
  --distpath dist --workpath build\pyi main.py

# A Qt Virtual Keyboard csak GPL-3 (vagy kereskedelmi) licenccel érhető el, és a program nem használja:
# a PyInstaller Qt-hookja behúzná, ezért töröljük (a collect_licenses.py ellenőrzi, hogy nincs a csomagban).
Get-ChildItem dist\PointCloudHoster\_internal\PySide6 -Recurse -Include Qt6VirtualKeyboard*.dll,qtvirtualkeyboardplugin.dll |
  Remove-Item -Force

.\.venv\Scripts\python installer\collect_licenses.py
if ($LASTEXITCODE -ne 0) { throw "Licencek összegyűjtése sikertelen" }

$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe") |
  Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "Inno Setup 6 nem található (winget install JRSoftware.InnoSetup)" }
& $iscc /Q installer\PointCloudHoster.iss
Write-Host "Kész: dist\PointCloudHoster-Setup-*.exe"
