# Teljes build: LGSX segédprogram + Python csomag + telepítő
# Követelmények: Python 3.12, .NET 8 SDK, Inno Setup 6
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python -m pip install -r requirements.txt

dotnet publish lgsx_reader\LgsxReader.csproj -c Release -r win-x64 --self-contained true `
  -p:PublishSingleFile=true -p:InvariantGlobalization=true -o build\lgsx_reader

.\.venv\Scripts\pyinstaller --noconfirm --clean --windowed --name PontfelhoRitkito --icon assets\icon.ico `
  --add-binary "build\lgsx_reader\LgsxReader.exe;lgsx_reader" `
  --collect-binaries open3d --collect-data open3d --collect-all pye57 --collect-all lazrs --collect-submodules laspy `
  --hidden-import pontfelho_ritkito.gui `
  --exclude-module torch --exclude-module tensorflow --exclude-module matplotlib --exclude-module tkinter --exclude-module IPython `
  --distpath dist --workpath build\pyi main.py

$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe") |
  Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "Inno Setup 6 nem található (winget install JRSoftware.InnoSetup)" }
& $iscc /Q installer\PontfelhoRitkito.iss
Write-Host "Kész: dist\PontfelhoRitkito-Setup-*.exe"
