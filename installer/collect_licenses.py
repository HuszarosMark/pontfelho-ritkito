"""Licencek összegyűjtése a telepítőhöz.

Kimenet:
  dist/PontfelhoRitkito/licenses/   – a beépített összetevők eredeti licencszövegei (telepítéskor a programmal együtt)
  build/jogi_informaciok.txt         – a telepítő „Információ” oldala (szerzői jog + összetevők listája)
A build.ps1 futtatja a PyInstaller után, a projekt venv-jének Pythonjával.
"""
from __future__ import annotations

import importlib.metadata as md
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist" / "PontfelhoRitkito"
OUT = DIST / "licenses"
POT = ROOT / "build" / "potree"
OWNER = "HuszarosMark"
YEAR = "2026"

MP4_MUXER_MIT = """MIT License

Copyright (c) 2023 Vanilagy

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

# (összetevő, szerzői jog, licenc, mappa a licenses alatt)
COMPONENTS = [
    ("Potree 1.8.2 (webes pontfelhő-megjelenítő)", "Copyright (c) 2011-2020, Markus Schütz", "BSD-2-Clause", "potree"),
    ("PotreeConverter 2.1.5", "Copyright 2020 Markus Schütz", "BSD-2-Clause", "potree_converter"),
    ("A megjelenítő JavaScript-könyvtárai (three.js, jQuery UI, d3, OpenLayers, proj4, tween.js, jsTree, "
     "Spectrum, sql.js, MeshLine, plasio, geopackage, json5, brotli)", "a mellékelt fájlok szerint",
     "MIT / BSD / Apache-2.0", "potree_libs"),
    ("LASzip (a konverter része)", "Copyright (c) Martin Isenburg, rapidlasso GmbH", "LGPL-2.1", "potree_converter"),
    ("Brotli (a konverter része)", "Copyright (c) 2009-2016 the Brotli Authors", "MIT", "potree_converter"),
    ("JSON for Modern C++ (a konverter része)", "Copyright (c) 2013-2020 Niels Lohmann", "MIT", "potree_converter"),
    ("mp4-muxer 5.2.2", "Copyright (c) 2023 Vanilagy", "MIT", "mp4-muxer"),
    ("PclIO (LGSX/LGS olvasás, módosított változat)", "Copyright (c) 2026 mahach666", "MIT", "pclio"),
    (".NET futtatókörnyezet (LgsxReader, PontfelhoNezo)", "Copyright (c) .NET Foundation and Contributors",
     "MIT", "dotnet"),
    ("Python 3.12 futtatókörnyezet", "Copyright (c) 2001 Python Software Foundation", "PSF-2.0", "python"),
    ("PySide6 / Shiboken6 (Qt for Python) és Qt 6", "Copyright (C) The Qt Company Ltd.", "LGPL-3.0", "pyside6"),
]

PY_PACKAGES = {   # terjesztési név → megjelenített név
    "open3d": "Open3D", "numpy": "NumPy", "scipy": "SciPy", "laspy": "laspy", "lazrs": "lazrs",
    "pye57": "pye57 (libE57Format)", "pyfqmr": "pyfqmr", "PySide6": "PySide6", "shiboken6": "Shiboken6",
    "PySide6_Essentials": "PySide6 Essentials", "PySide6_Addons": "PySide6 Addons",
    "cryptography": "cryptography (HTTPS-tanúsítványok; beépített OpenSSL: Apache-2.0)", "cffi": "cffi",
}
SKIP = {"pip", "setuptools", "wheel", "pyinstaller", "pyinstaller-hooks-contrib", "altgraph", "pefile",
        "pywin32-ctypes", "packaging"}


def copy(src: Path, dst_dir: Path, name: str | None = None):
    if src.exists():
        dst_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst_dir / (name or src.name))


def main() -> int:
    if not DIST.exists():
        print("Hiányzik:", DIST)
        return 1
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)

    copy(POT / "LICENSE_potree.txt", OUT / "potree", "LICENSE.txt")
    for f in (POT / "converter" / "licenses").glob("*"):
        copy(f, OUT / "potree_converter")
    for f in (POT / "libs").glob("*/LICENSE*"):
        copy(f, OUT / "potree_libs", f"{f.parent.name}_{f.name}")
    (OUT / "mp4-muxer").mkdir()
    (OUT / "mp4-muxer" / "LICENSE.txt").write_text(MP4_MUXER_MIT, encoding="utf-8")
    copy(ROOT / "third_party" / "PclIO" / "LICENSE", OUT / "pclio", "LICENSE.txt")
    dotnet = next((d for d in (Path(r"C:\Program Files\dotnet"), Path.home() / ".dotnet")
                   if (d / "LICENSE.txt").exists()), Path(r"C:\Program Files\dotnet"))
    copy(dotnet / "LICENSE.txt", OUT / "dotnet")
    copy(dotnet / "ThirdPartyNotices.txt", OUT / "dotnet")
    copy(Path(sys.base_prefix) / "LICENSE.txt", OUT / "python")

    # a GPL/LGPL 3 teljes szövege (a Qt for Python LGPL-3.0 alatt használva)
    site = Path(sys.prefix) / "Lib" / "site-packages"
    lgpl = site / "setuptools" / "_vendor" / "autocommand-2.2.2.dist-info" / "LICENSE"
    if lgpl.exists() and lgpl.read_text(encoding="utf-8").lstrip().startswith("GNU LESSER GENERAL PUBLIC LICENSE"):
        copy(lgpl, OUT / "pyside6", "LGPL-3.0.txt")
    sl = next(site.glob("scipy-*.dist-info"), None)
    if sl and (sl / "LICENSE.txt").exists():
        t = (sl / "LICENSE.txt").read_text(encoding="utf-8")
        i = t.find("                    GNU GENERAL PUBLIC LICENSE\n                       Version 3")
        if i >= 0:
            (OUT / "pyside6" / "GPL-3.0.txt").write_text(t[i:], encoding="utf-8")

    # Python-csomagok licencfájljai
    rows = []
    for dist in md.distributions():
        name = dist.metadata["Name"] or ""
        if not name or name.lower() in SKIP:
            continue
        lic = dist.metadata.get("License-Expression") or dist.metadata.get("License") or ""
        lic = lic.splitlines()[0][:60] if lic else ""
        lic = {"scipy": "BSD-3-Clause", "numpy": "BSD-3-Clause és mások"}.get(name.lower(), lic)
        files = [f for f in (dist.files or []) if any(k in f.name.upper() for k in ("LICEN", "COPYING", "NOTICE"))
                 and ".dist-info" in str(f)]
        if not files:
            continue
        d = OUT / "python_packages" / f"{name}-{dist.version}"
        for f in files:
            copy(Path(dist.locate_file(f)), d, f.name)
        if name in PY_PACKAGES:
            rows.append(f"  - {PY_PACKAGES[name]} {dist.version} – {lic or 'lásd licencfájl'}")

    text = [
        f"Pontfelhő Ritkító",
        f"Copyright (c) {YEAR} {OWNER}. Minden jog fenntartva.",
        "",
        "A program harmadik féltől származó, nyílt forrású összetevőket tartalmaz. Ezek a saját licencük",
        "alatt állnak; a licencek teljes szövege a telepítési mappa „licenses” almappájában található.",
        "",
        "Beépített összetevők:",
    ]
    for comp, cr, lic, _ in COMPONENTS:
        text.append(f"  - {comp}")
        text.append(f"      {cr} – {lic}")
    text.append("")
    text.append("Python-könyvtárak:")
    text += sorted(rows)
    text += [
        "",
        "A Qt for Python (PySide6/Shiboken6) és a Qt könyvtárak az LGPL-3.0 alatt, különálló, cserélhető",
        "dinamikus könyvtárakként (DLL/PYD) szerepelnek a telepítési mappában. A forráskódjuk a Qt Company",
        "nyilvános tárolóiból elérhető (download.qt.io, code.qt.io).",
        "",
        "A Leica és a Cyclone a jogtulajdonosuk védjegyei; csak a fájlformátumok megnevezésére szolgálnak.",
        "A program nem tartalmaz Leica kódot.",
        "",
        "A harmadik féltől származó összetevőket a szerzőik „ahogy van” alapon, mindennemű garancia",
        "nélkül bocsátják rendelkezésre (lásd az egyes licenceket).",
    ]
    summary = "\r\n".join(text) + "\r\n"
    (OUT / "HARMADIK_FELEK.txt").write_text(summary, encoding="utf-8-sig")
    (ROOT / "build" / "jogi_informaciok.txt").write_text(summary, encoding="utf-8-sig")
    n = sum(1 for _ in OUT.rglob("*") if _.is_file())
    print(f"licenses: {n} files -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
