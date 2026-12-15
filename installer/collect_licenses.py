"""Licencek összegyűjtése a telepítőhöz.

Kimenet:
  dist/PointCloudHoster/licenses/      – a beépített összetevők eredeti licencszövegei, valamint a program licence,
                                          a tájékoztató és a harmadik felek összetevőinek listája (a programmal együtt)
  build/licenc_es_tajekoztato.txt   – a telepítő licencoldala (MIT licenc és tájékoztató)
  build/jogi_informaciok.txt           – a telepítő „Információ” oldala (harmadik felek összetevői)
  build/license_and_notice.txt, build/legal_information.txt – ugyanezek angolul (angol nyelvű telepítéshez)
A build.ps1 futtatja a PyInstaller után, a projekt venv-jének Pythonjával.
"""
from __future__ import annotations

import importlib.metadata as md
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist" / "PointCloudHoster"
OUT = DIST / "licenses"
POT = ROOT / "build" / "potree"
OWNER = "HuszarosMark"
YEAR = "2026"
REPO = "https://github.com/HuszarosMark/pontfelho-ritkito"
MIT = (ROOT / "LICENSE").read_text(encoding="utf-8").strip()

# A telepítő licencoldala: a LICENSE fájl változatlan szövege, utána tájékoztató. A tájékoztató nem szűkíti
# az MIT licenc által adott jogokat.
TERMS = f"""POINT CLOUD HOSTER – LICENC ÉS TÁJÉKOZTATÓ

A Point Cloud Hoster (korábbi nevén Pontfelhő Ritkító) nyílt forráskódú szoftver, az MIT licenc
feltételei szerint. Bárki szabadon használhatja, másolhatja, módosíthatja és terjesztheti, magán- és
üzleti célra egyaránt, ha a szerzői jogi közleményt és a licenc szövegét megtartja.
Forráskód: {REPO}

A licenc irányadó szövege az alábbi, angol nyelvű szöveg.


{MIT}


A SZAVATOSSÁG ÉS A FELELŐSSÉG KIZÁRÁSA (magyar nyelvű tájékoztató fordítás)

A szoftvert „jelenlegi állapotában” bocsátjuk rendelkezésre, bármiféle kifejezett vagy hallgatólagos
szavatosság nélkül, ideértve többek között az értékesíthetőségre, az adott célra való alkalmasságra és a
jogsértéstől való mentességre vonatkozó szavatosságot. A szerzők és a szerzői jogok jogosultjai semmilyen
esetben sem felelnek a szoftverrel, annak használatával vagy más felhasználásával kapcsolatban, szerződéses,
szerződésen kívüli vagy egyéb jogalapon felmerülő igényért, kárért vagy egyéb kötelezettségért.
A kizárás a jogszabály által megengedett legteljesebb mértékben érvényes; nem érinti azt a felelősséget,
amelyet jogszabály szerint nem lehet kizárni (például Ptk. 6:152. § és 6:526. §).


TÁJÉKOZTATÓ A SZOFTVER LÉNYEGES TULAJDONSÁGAIRÓL

 - A szoftver nem hitelesített mérőeszköz, és nem helyettesíti a geodéziai, mérnöki, statikai vagy más
   szakértői munkát. Az eredményeket felhasználás előtt független módon ellenőrizni kell.
 - A ritkítás, a tisztítás és a hálókészítés adatvesztéssel járó, közelítő eljárás; a kijelzett tűrés és
   eltérés becslés. Az eredeti adatokról készítsen biztonsági másolatot.
 - A mérések pontossága a bemeneti adatoktól, a pontsűrűségtől és a pontok kijelölésétől függ; a nem sík
   felületre számolt terület közelítő érték.
 - Egyes fájlformátumok (különösen az LGSX és az LGS) beolvasása kísérleti jellegű, a gyártó támogatása
   nélkül készült, és hibás vagy hiányos eredményt adhat.
 - A hálózati szerver zárt, megbízható helyi hálózatra készült, nem az internet felőli közvetlen elérésre.
   A beállításáért és a biztonságáért az üzemeltetője felel.
 - A pontfelhők, a képek és a szervernaplók személyes adatot tartalmazhatnak; az adatvédelmi szabályok
   betartásáért a szoftver használója felel. A szoftver a készítőnek semmilyen adatot nem küld.
 - A szoftver hibákat és biztonsági réseket tartalmazhat. Támogatásra, hibajavításra és frissítésre nincs
   kötelezettség. Életvédelmi, orvosi vagy más biztonságkritikus célra nem készült.

A harmadik féltől származó összetevőkre a saját licencük vonatkozik; a listájuk a következő oldalon, a
licencszövegek a telepítési mappa „licenses” almappájában találhatók.

A Leica, a Cyclone és a TruView a Leica Geosystems AG, a Siemens és az NX a Siemens AG vagy kapcsolt
vállalkozásaik védjegyei; a szoftver csak a fájlformátumok és a kompatibilitás megjelölésére használja őket,
és nem áll kapcsolatban ezekkel a társaságokkal.
"""

TERMS_EN = f"""POINT CLOUD HOSTER – LICENCE AND NOTICE

Point Cloud Hoster (formerly Pontfelhő Ritkító / Point Cloud Thinner) is open-source software released
under the MIT License. Anyone may use, copy, modify and distribute it, for private and commercial
purposes alike, provided that the copyright notice and the licence text are retained.
Source code: {REPO}


{MIT}


ESSENTIAL CHARACTERISTICS OF THE SOFTWARE (for information; this notice does not restrict the licence)

 - The disclaimer above applies to the fullest extent permitted by law; it does not affect liability that
   cannot be excluded by law.
 - The software is not a certified measuring instrument and does not replace surveying, engineering,
   structural or other expert work. Verify results independently before relying on them.
 - Thinning, cleaning and meshing are lossy, approximate procedures; the tolerances and deviations
   displayed are estimates. Keep a backup of your original data.
 - Measurement accuracy depends on the input data, the point density and the selection of points; the area
   of a non-planar surface is approximate.
 - Reading certain file formats (in particular LGSX and LGS) is experimental, was developed without the
   manufacturer's support, and may give incorrect or incomplete results.
 - The network server is intended for a closed, trusted local network, not for direct access from the
   internet. Its operator is responsible for its configuration and security.
 - Point clouds, images and server logs may contain personal data; the user of the software is responsible
   for complying with data protection law. The software sends no data to its author.
 - The software may contain errors and security vulnerabilities. There is no obligation to provide support,
   corrections or updates. It is not designed for life-safety, medical or other safety-critical use.

Third-party components are subject to their own licences; they are listed on the next page, and the licence
texts are in the "licenses" subfolder of the installation folder.

Leica, Cyclone and TruView are trademarks of Leica Geosystems AG; Siemens and NX are trademarks of Siemens AG
or their affiliates. The software uses these names solely to identify file formats and compatibility and is
not affiliated with these companies.
"""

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

# (összetevő magyarul, angolul, szerzői jog, licenc, mappa a licenses alatt)
COMPONENTS = [
    ("Potree 1.8.2 (webes pontfelhő-megjelenítő)", "Potree 1.8.2 (web point cloud viewer)",
     "Copyright (c) 2011-2020, Markus Schütz", "BSD-2-Clause", "potree"),
    ("PotreeConverter 2.1.5", "PotreeConverter 2.1.5", "Copyright 2020 Markus Schütz", "BSD-2-Clause", "potree_converter"),
    ("A megjelenítő JavaScript-könyvtárai (three.js, jQuery UI, d3, OpenLayers, proj4, tween.js, jsTree, "
     "Spectrum, sql.js, MeshLine, plasio, geopackage, json5, brotli)",
     "JavaScript libraries of the viewer (three.js, jQuery UI, d3, OpenLayers, proj4, tween.js, jsTree, "
     "Spectrum, sql.js, MeshLine, plasio, geopackage, json5, brotli)",
     ("a mellékelt fájlok szerint", "as stated in the included files"), "MIT / BSD / Apache-2.0", "potree_libs"),
    ("LASzip (a konverter része)", "LASzip (part of the converter)",
     "Copyright (c) Martin Isenburg, rapidlasso GmbH", "LGPL-2.1", "potree_converter"),
    ("Brotli (a konverter része)", "Brotli (part of the converter)",
     "Copyright (c) 2009-2016 the Brotli Authors", "MIT", "potree_converter"),
    ("JSON for Modern C++ (a konverter része)", "JSON for Modern C++ (part of the converter)",
     "Copyright (c) 2013-2020 Niels Lohmann", "MIT", "potree_converter"),
    ("mp4-muxer 5.2.2", "mp4-muxer 5.2.2", "Copyright (c) 2023 Vanilagy", "MIT", "mp4-muxer"),
    ("PclIO (LGSX/LGS olvasás, módosított változat)", "PclIO (LGSX/LGS reading, modified version)",
     "Copyright (c) 2026 mahach666", "MIT", "pclio"),
    (".NET futtatókörnyezet (LgsxReader, PontfelhoNezo)", ".NET runtime (LgsxReader, PontfelhoNezo)",
     "Copyright (c) .NET Foundation and Contributors", "MIT", "dotnet"),
    ("Python 3.12 futtatókörnyezet", "Python 3.12 runtime",
     "Copyright (c) 2001 Python Software Foundation", "PSF-2.0", "python"),
    ("PySide6 / Shiboken6 (Qt for Python) és Qt 6", "PySide6 / Shiboken6 (Qt for Python) and Qt 6",
     "Copyright (C) The Qt Company Ltd.", "LGPL-3.0", "pyside6"),
    ("libE57Format (a pye57 része, E57 olvasás és írás)", "libE57Format (part of pye57, E57 reading and writing)",
     "Copyright (c) 2010 Stan Coleby, Kevin Ackley és mások; Copyright (c) 2020 Andy Maloney", "BSL-1.0", "pye57"),
    ("Apache Xerces-C 3.2 (a pye57 része, XML-feldolgozó)", "Apache Xerces-C 3.2 (part of pye57, XML parser)",
     "Copyright 1999-2022 The Apache Software Foundation", "Apache-2.0", "pye57"),
    ("Az Open3D beépített harmadik féltől származó könyvtárai (pl. Eigen, Embree, TBB, Filament, Assimp, GLFW, "
     "fmt, Qhull, PoissonRecon, zlib, libpng); jegyzékük: github.com/isl-org/Open3D/tree/v0.20.0/3rdparty",
     "Third-party libraries bundled in Open3D (e.g. Eigen, Embree, TBB, Filament, Assimp, GLFW, fmt, Qhull, "
     "PoissonRecon, zlib, libpng); list: github.com/isl-org/Open3D/tree/v0.20.0/3rdparty",
     ("a könyvtárak szerzői", "the authors of the libraries"), "MIT / BSD / Apache-2.0 / MPL-2.0 / zlib", "python_packages"),
]

# Csak GPL (vagy kereskedelmi) licenccel elérhető Qt-modulok: ezek NEM kerülhetnek a csomagba (a telepítő
# egésze így maradhat az MIT és a vele együtt terjeszthető licencek alatt). A build.ps1 törli őket; itt ellenőrizzük.
GPL_ONLY_QT = ("Qt6VirtualKeyboard", "qtvirtualkeyboardplugin", "Qt6Charts", "Qt6DataVisualization", "Qt6Graphs",
               "Qt6Quick3D", "Qt6NetworkAuth", "Qt6Lottie", "Qt6QuickTimeline", "Qt6WaylandCompositor",
               "Qt6HttpServer", "Qt6Coap", "Qt6Mqtt", "Qt6OpcUa", "Qt6RemoteObjects")

PY_PACKAGES = {   # terjesztési név → megjelenített név (magyarul, angolul)
    "open3d": "Open3D", "numpy": "NumPy", "scipy": "SciPy", "laspy": "laspy", "lazrs": "lazrs",
    "pye57": "pye57 (libE57Format)", "pyfqmr": "pyfqmr", "PySide6": "PySide6", "shiboken6": "Shiboken6",
    "PySide6_Essentials": "PySide6 Essentials", "PySide6_Addons": "PySide6 Addons",
    "cryptography": ("cryptography (HTTPS-tanúsítványok; beépített OpenSSL: Apache-2.0)",
                     "cryptography (HTTPS certificates; bundled OpenSSL: Apache-2.0)"), "cffi": "cffi",
}
SKIP = {"pip", "setuptools", "wheel", "pyinstaller", "pyinstaller-hooks-contrib", "altgraph", "pefile",
        "pywin32-ctypes", "packaging"}


def copy(src: Path, dst_dir: Path, name: str | None = None):
    if src.exists():
        dst_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst_dir / (name or src.name))


try:
    QT_VER = md.version("PySide6")
except md.PackageNotFoundError:
    QT_VER = "6"
QT_MINOR = ".".join(QT_VER.split(".")[:2])


def _l(v, lang: str) -> str:
    """Kétnyelvű érték: (magyar, angol) pár vagy egyetlen, nyelvfüggetlen szöveg."""
    return v if isinstance(v, str) else v[0 if lang == "hu" else 1]


def notices(lang: str, rows: list) -> list[str]:
    """A harmadik felek összetevőinek listája (a telepítő Információ oldala és a licenses mappa)."""
    hu = lang == "hu"
    text = [
        "POINT CLOUD HOSTER",
        "HARMADIK FELEK ÖSSZETEVŐI ÉS SZERZŐI JOGI KÖZLEMÉNYEK" if hu else "THIRD-PARTY COMPONENTS AND COPYRIGHT NOTICES",
        "",
    ]
    if hu:
        text += [
            f"Point Cloud Hoster – Copyright © {YEAR} {OWNER}.",
            "A Szoftver nyílt forráskódú, az MIT licenc alatt (telepítési mappa: licenses\\LICENSE.txt).",
            f"Forráskód: {REPO}",
            "",
            "A Szoftver az alábbi, harmadik féltől származó, nyílt forrású összetevőket tartalmazza. Ezek",
            "szerzői joga a feltüntetett jogosultakat illeti, és a saját licencük alatt használhatók; a",
            "licencek teljes szövege a telepítési mappa „licenses” almappájában található.",
        ]
    else:
        text += [
            f"Point Cloud Hoster – Copyright © {YEAR} {OWNER}.",
            "The Software is open source under the MIT License (installation folder: licenses\\LICENSE.txt).",
            f"Source code: {REPO}",
            "",
            "The Software contains the following third-party open-source components. Their copyright",
            "belongs to the holders indicated, and they may be used under their own licences; the full",
            "licence texts are in the \"licenses\" subfolder of the installation folder.",
        ]
    text += ["", "Beépített összetevők" if hu else "Bundled components", ""]
    for comp_hu, comp_en, cr, lic, _ in COMPONENTS:
        text.append(f"  - {comp_hu if hu else comp_en}")
        text.append(f"      {_l(cr, lang)} – {lic}")
    text += ["", "Python-könyvtárak" if hu else "Python libraries", ""]
    text += sorted(f"  - {_l(n, lang)} {v} – {_l(l, lang) if l else ('lásd licencfájl' if hu else 'see licence file')}"
                   for n, v, l in rows)
    if hu:
        text += [
            "",
            "LGPL-összetevők",
            "",
            f"A Qt for Python (PySide6, Shiboken6) {QT_VER} és a Qt {QT_VER} könyvtárak az LGPL-3.0 licenc alatt,",
            "különálló, cserélhető dinamikus könyvtárakként (DLL/PYD) szerepelnek a telepítési mappában; ezek",
            "módosított változatra cserélhetők. A pontosan ennek a változatnak megfelelő forráskód:",
            f"  - Qt {QT_VER}: https://download.qt.io/official_releases/qt/{QT_MINOR}/{QT_VER}/src/",
            f"  - PySide6 / Shiboken6 {QT_VER}: https://download.qt.io/official_releases/QtForPython/pyside6/",
            f"    (forrás: https://code.qt.io/cgit/pyside/pyside-setup.git/tag/?h=v{QT_VER})",
            "A LASzip 3.4.3 könyvtár (LGPL-2.1) a PotreeConverter része (külön laszip.dll); a teljes forráskódja",
            "a telepítési mappában található: licenses\\forraskod\\LASzip-source-PotreeConverter-2.1.5.zip.",
            "",
            "Védjegyek",
            "",
            "A Leica, a Cyclone és a TruView a Leica Geosystems AG, a Siemens és az NX a Siemens AG vagy",
            "kapcsolt vállalkozásaik védjegyei; a Szoftver ezeket kizárólag a fájlformátumok és a",
            "kompatibilitás megjelölésére használja, és nem tartalmaz tőlük származó kódot.",
            "",
            "Szavatosság",
            "",
            "A harmadik féltől származó összetevőket a szerzőik „jelenlegi állapotukban”, szavatosság",
            "nélkül bocsátják rendelkezésre; a részleteket az egyes licencek tartalmazzák.",
        ]
    else:
        text += [
            "",
            "LGPL components",
            "",
            f"Qt for Python (PySide6, Shiboken6) {QT_VER} and the Qt {QT_VER} libraries are included under the",
            "LGPL-3.0 licence as separate, replaceable dynamic libraries (DLL/PYD) in the installation folder;",
            "they may be replaced with modified versions. The source code corresponding exactly to this version:",
            f"  - Qt {QT_VER}: https://download.qt.io/official_releases/qt/{QT_MINOR}/{QT_VER}/src/",
            f"  - PySide6 / Shiboken6 {QT_VER}: https://download.qt.io/official_releases/QtForPython/pyside6/",
            f"    (source: https://code.qt.io/cgit/pyside/pyside-setup.git/tag/?h=v{QT_VER})",
            "The LASzip 3.4.3 library (LGPL-2.1) is part of PotreeConverter (separate laszip.dll); its complete",
            "source code is in the installation folder: licenses\\forraskod\\LASzip-source-PotreeConverter-2.1.5.zip.",
            "",
            "Trademarks",
            "",
            "Leica, Cyclone and TruView are trademarks of Leica Geosystems AG; Siemens and NX are trademarks",
            "of Siemens AG or their affiliates. The Software uses these names solely to identify file formats",
            "and compatibility, and contains no code originating from these companies.",
            "",
            "Warranty",
            "",
            "Third-party components are provided by their authors \"as is\", without warranty; details are",
            "set out in the individual licences.",
        ]
    return text


def main() -> int:
    if not DIST.exists():
        print("Hiányzik:", DIST)
        return 1
    gpl = sorted({f.name for f in DIST.rglob("*.dll") if f.stem.startswith(GPL_ONLY_QT)})
    if gpl:
        print("HIBA: csak GPL alatt elérhető Qt-modul a csomagban:", ", ".join(gpl))
        return 2
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)

    copy(ROOT / "LICENSE", OUT, "LICENSE.txt")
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
    # a pye57-be épített libE57Format (BSL-1.0) és Xerces-C (Apache-2.0, NOTICE fájllal)
    copy(ROOT / "third_party" / "notices" / "BSL-1.0.txt", OUT / "pye57", "libE57Format_BSL-1.0.txt")
    copy(ROOT / "third_party" / "notices" / "Xerces-C_NOTICE.txt", OUT / "pye57", "Xerces-C_NOTICE.txt")
    site0 = Path(sys.prefix) / "Lib" / "site-packages"
    apache = next(site0.glob("cryptography-*.dist-info/licenses/LICENSE.APACHE"), None)
    if apache:
        copy(apache, OUT / "pye57", "Xerces-C_LICENSE-Apache-2.0.txt")
    # az LGPL-2.1 alatti LASzip forráskódja (a PotreeConverter laszip.dll-je ebből készült)
    for f in (ROOT / "third_party" / "LASzip").glob("*"):
        copy(f, OUT / "forraskod")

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
        lic = {"scipy": "BSD-3-Clause", "numpy": ("BSD-3-Clause és mások", "BSD-3-Clause and others")}.get(name.lower(), lic)
        files = [f for f in (dist.files or []) if any(k in f.name.upper() for k in ("LICEN", "COPYING", "NOTICE"))
                 and ".dist-info" in str(f)]
        if not files:
            continue
        d = OUT / "python_packages" / f"{name}-{dist.version}"
        for f in files:
            copy(Path(dist.locate_file(f)), d, f.name)
        if name in PY_PACKAGES:
            rows.append((PY_PACKAGES[name], dist.version, lic))

    for lang, terms_text, files in (
            ("hu", TERMS, ("HARMADIK_FELEK.txt", "jogi_informaciok.txt", "LICENC_ES_TAJEKOZTATO.txt",
                           "licenc_es_tajekoztato.txt")),
            ("en", TERMS_EN, ("THIRD_PARTY_NOTICES.txt", "legal_information.txt", "LICENSE_AND_NOTICE.txt",
                              "license_and_notice.txt"))):
        summary = "\r\n".join(notices(lang, rows)) + "\r\n"
        (OUT / files[0]).write_text(summary, encoding="utf-8-sig", newline="")
        (ROOT / "build" / files[1]).write_text(summary, encoding="utf-8-sig", newline="")
        terms = terms_text.replace("\n", "\r\n")
        (OUT / files[2]).write_text(terms, encoding="utf-8-sig", newline="")
        (ROOT / "build" / files[3]).write_text(terms, encoding="utf-8-sig", newline="")
    n = sum(1 for _ in OUT.rglob("*") if _.is_file())
    print(f"licenses: {n} files -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
