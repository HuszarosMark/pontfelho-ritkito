"""Licencek összegyűjtése a telepítőhöz.

Kimenet:
  dist/PontfelhoRitkito/licenses/      – a beépített összetevők eredeti licencszövegei, valamint a felhasználási
                                          feltételek és a harmadik felek összetevőinek listája (a programmal együtt)
  build/felhasznalasi_feltetelek.txt   – a telepítő licencoldala (elfogadandó felhasználási feltételek)
  build/jogi_informaciok.txt           – a telepítő „Információ” oldala (harmadik felek összetevői)
  build/terms_of_use.txt, build/legal_information.txt – ugyanezek angolul (angol nyelvű telepítéshez)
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
EFFECTIVE = "2026. december 14."
EFFECTIVE_EN = "14 December 2026"

TERMS = f"""PONTFELHŐ RITKÍTÓ
FELHASZNÁLÁSI FELTÉTELEK (végfelhasználói licencszerződés)

Copyright © {YEAR} {OWNER}
Hatályos: {EFFECTIVE}

Kérjük, a telepítés előtt figyelmesen olvassa el. A Szoftver telepítésével vagy használatával
Ön elfogadja az alábbi feltételeket. Ha nem fogadja el őket, ne telepítse és ne használja a Szoftvert.


1. Fogalmak
   Szoftver: a Pontfelhő Ritkító program, annak telepítőkészlete, frissítései és dokumentációja,
   a 6. pontban felsorolt, harmadik féltől származó összetevők kivételével.
   Jogosult: {OWNER}, a Szoftver szerzője és szerzői jogainak jogosultja.
   Felhasználó: minden természetes személy, cég vagy egyéb szervezet, amely a Szoftvert telepíti
   vagy használja.

2. Díjmentes felhasználási jog
   A Jogosult a Felhasználónak díjmentes, nem kizárólagos, területi korlátozás nélküli és határozatlan
   idejű felhasználási jogot ad a Szoftver telepítésére és használatára. A felhasználás magán- és
   üzleti (kereskedelmi) célra egyaránt, tetszőleges számú számítógépen megengedett.

3. A Felhasználó adatai és eredményei
   A Szoftverrel feldolgozott adatok, valamint az előállított eredmények (például ritkított
   pontfelhők, hálók, nézetek, mérések és videók) a Felhasználót illetik. Ezekre a Jogosult semmilyen
   jogot nem tart fenn.

4. Továbbadás
   A Szoftver változatlan telepítőkészlete díjmentesen továbbadható, ha a jelen feltételek és a
   szerzői jogi közlemények változatlanul a telepítőkészlet részei maradnak. A Szoftver díj
   ellenében történő értékesítéséhez, bérbeadásához, más termékbe építve vagy saját néven történő
   terjesztéséhez a Jogosult előzetes írásbeli engedélye szükséges.

5. Korlátozások
   A Felhasználó nem jogosult
   a) a Szoftver módosítására, visszafejtésére, forráskódjának visszaállítására, kivéve, ha ezt
      jogszabály – különösen a szerzői jogról szóló 1999. évi LXXVI. törvény (Szjt.) – vagy a
      6. pontban említett licencek kifejezetten megengedik;
   b) a Szoftverben és a dokumentációban szereplő szerzői jogi, licenc- és védjegyközlemények
      eltávolítására vagy megváltoztatására.
   A jelen feltételekben kifejezetten nem engedett jogokat a Jogosult fenntartja.

6. Harmadik felek összetevői
   A Szoftver nyílt forrású összetevőket tartalmaz (például Potree, Qt for Python, Open3D, NumPy).
   Ezekre a saját licencük vonatkozik; a listájuk a telepítő következő oldalán, a licencszövegek
   pedig a telepítési mappa „licenses” almappájában találhatók. Ezen összetevőkre a saját
   licencük az irányadó, és a jelen feltételek egyetlen rendelkezése sem korlátozza az azok által
   biztosított jogokat. Az LGPL-3.0 licenc alatti Qt for Python könyvtárak különálló, cserélhető
   fájlokként szerepelnek; a Felhasználó jogosult azokat módosított változatra cserélni, és az
   ilyen módosítások hibakereséséhez szükséges mértékben a Szoftvert vizsgálni.

7. Szavatosság kizárása
   A Szoftvert a Jogosult díjmentesen, „jelenlegi állapotában” bocsátja rendelkezésre. A Jogosult
   nem szavatolja, hogy a Szoftver hibamentesen vagy megszakítás nélkül működik, illetve hogy egy
   adott célra alkalmas. A Szoftver mérési és feldolgozási eredményeinek pontossága (távolság,
   szög, terület, térfogat, hálópontosság) a bemeneti adatok minőségétől függ. Tervezési, gyártási,
   építési, hatósági vagy más jogkövetkezménnyel járó döntés előtt a Felhasználó köteles az
   eredményeket független módon ellenőrizni.

8. Felelősség korlátozása
   A jogszabályok által megengedett legteljesebb mértékben a Jogosult nem felel a Szoftver
   használatából vagy használhatatlanságából eredő károkért, így különösen az adatvesztésért, az
   elmaradt haszonért és a közvetett károkért. A korlátozás nem vonatkozik a szándékosan, a súlyos
   gondatlansággal vagy bűncselekménnyel okozott, valamint az emberi életet, testi épséget vagy
   egészséget megsértő szerződésszegésért való felelősségre (Ptk. 6:152. §).

9. Adatvédelem
   A Szoftver a feldolgozott adatokat kizárólag a Felhasználó számítógépén kezeli, és semmilyen
   adatot nem továbbít a Jogosultnak vagy harmadik félnek. A hálózati szerver üzemmódban az adatok
   csak a Felhasználó által beállított hálózaton, a Felhasználó által megadott jelszóval érhetők el.
   E hozzáférés beállításáért és a hálózat biztonságáért a Felhasználó felel.

10. Védjegyek
   A Leica, a Cyclone és a TruView a Leica Geosystems AG, a Siemens és az NX a Siemens AG vagy
   kapcsolt vállalkozásaik védjegyei. A Szoftver ezeket a neveket kizárólag a fájlformátumok és a
   kompatibilitás megjelölésére használja. A Jogosult ezekkel a társaságokkal nem áll kapcsolatban,
   és a Szoftver nem tartalmaz tőlük származó kódot.

11. A felhasználási jog megszűnése
   A felhasználási jog megszűnik, ha a Felhasználó a jelen feltételeket megszegi. Ebben az esetben
   a Szoftver használatát be kell fejeznie, és a Szoftvert el kell távolítania.

12. Irányadó jog
   A jelen feltételekre a magyar jog, különösen a Polgári Törvénykönyvről szóló 2013. évi V. törvény
   (Ptk.) és az Szjt. az irányadó. Fogyasztónak minősülő Felhasználó esetén a feltételek nem
   korlátozzák a fogyasztót kötelező jogszabályok alapján megillető jogokat. Ha a feltételek
   valamely rendelkezése érvénytelen, az a többi rendelkezés érvényességét nem érinti.
"""

TERMS_EN = f"""POINT CLOUD THINNER (PONTFELHŐ RITKÍTÓ)
TERMS OF USE (end-user licence agreement)

Copyright © {YEAR} {OWNER}
Effective: {EFFECTIVE_EN}

Please read these terms carefully before installation. By installing or using the Software you
accept the terms below. If you do not accept them, do not install or use the Software.

This English text is a translation provided for convenience. In the event of any discrepancy,
the Hungarian version (FELHASZNALASI_FELTETELEK.txt) prevails.


1. Definitions
   Software: the Point Cloud Thinner (Pontfelhő Ritkító) program, its installation package, updates
   and documentation, excluding the third-party components listed in section 6.
   Licensor: {OWNER}, the author and copyright holder of the Software.
   User: any natural person, company or other organisation that installs or uses the Software.

2. Free licence to use
   The Licensor grants the User a free, non-exclusive, worldwide and perpetual licence to install
   and use the Software. Use is permitted for both private and business (commercial) purposes, on
   any number of computers.

3. The User's data and results
   The data processed with the Software and the results produced (for example thinned point
   clouds, meshes, views, measurements and videos) belong to the User. The Licensor reserves no
   rights in them.

4. Redistribution
   The unmodified installation package of the Software may be redistributed free of charge,
   provided that these terms and the copyright notices remain unchanged parts of the package.
   Selling or renting the Software, incorporating it into another product, or distributing it
   under another name requires the Licensor's prior written permission.

5. Restrictions
   The User may not
   a) modify, reverse engineer or decompile the Software, except where this is expressly permitted
      by law – in particular by Hungarian Act LXXVI of 1999 on Copyright (Szjt.) – or by the
      licences referred to in section 6;
   b) remove or alter any copyright, licence or trademark notices in the Software or its
      documentation.
   All rights not expressly granted in these terms are reserved by the Licensor.

6. Third-party components
   The Software contains open-source components (for example Potree, Qt for Python, Open3D,
   NumPy). These are subject to their own licences; they are listed on the next page of the
   installer, and the licence texts are in the "licenses" subfolder of the installation folder.
   These components are governed by their own licences, and nothing in these terms restricts the
   rights granted by those licences. The Qt for Python libraries licensed under LGPL-3.0 are
   included as separate, replaceable files; the User may replace them with modified versions and
   may examine the Software to the extent necessary to debug such modifications.

7. Disclaimer of warranty
   The Software is provided by the Licensor free of charge and "as is". The Licensor does not
   warrant that the Software will operate without errors or interruption, or that it is fit for a
   particular purpose. The accuracy of the Software's measurement and processing results
   (distance, angle, area, volume, mesh accuracy) depends on the quality of the input data. Before
   making any design, manufacturing, construction, regulatory or other decision with legal
   consequences, the User must verify the results independently.

8. Limitation of liability
   To the fullest extent permitted by law, the Licensor is not liable for any damage arising from
   the use of or inability to use the Software, including in particular loss of data, lost profits
   and indirect damage. This limitation does not apply to liability for breach of contract caused
   intentionally, by gross negligence or by a criminal act, or causing injury to life, physical
   integrity or health (section 6:152 of the Hungarian Civil Code).

9. Data protection
   The Software processes data exclusively on the User's computer and does not transmit any data
   to the Licensor or to third parties. In network server mode the data is only accessible on the
   network configured by the User, with the password set by the User. The User is responsible for
   configuring this access and for the security of the network.

10. Trademarks
   Leica, Cyclone and TruView are trademarks of Leica Geosystems AG; Siemens and NX are trademarks
   of Siemens AG or their affiliates. The Software uses these names solely to identify file
   formats and compatibility. The Licensor is not affiliated with these companies, and the
   Software contains no code originating from them.

11. Termination
   The licence terminates if the User breaches these terms. In that case the User must stop using
   the Software and remove it.

12. Governing law
   These terms are governed by Hungarian law, in particular Act V of 2013 on the Civil Code (Ptk.)
   and the Copyright Act (Szjt.). Where the User is a consumer, these terms do not limit the rights
   the consumer is entitled to under mandatory law. If any provision of these terms is invalid,
   the validity of the remaining provisions is not affected.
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

# Csak GPL (vagy kereskedelmi) licenccel elérhető Qt-modulok: ezek NEM kerülhetnek a csomagba (a zárt
# felhasználási feltételekkel nem férnek össze). A build.ps1 törli őket; itt ellenőrizzük.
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
        "PONTFELHŐ RITKÍTÓ" if hu else "POINT CLOUD THINNER (PONTFELHŐ RITKÍTÓ)",
        "HARMADIK FELEK ÖSSZETEVŐI ÉS SZERZŐI JOGI KÖZLEMÉNYEK" if hu else "THIRD-PARTY COMPONENTS AND COPYRIGHT NOTICES",
        "",
    ]
    if hu:
        text += [
            f"Pontfelhő Ritkító – Copyright © {YEAR} {OWNER}.",
            "A Szoftver díjmentesen használható magán- és üzleti célra; a részletes feltételeket a",
            "„Felhasználási feltételek” tartalmazzák (telepítési mappa: licenses\\FELHASZNALASI_FELTETELEK.txt).",
            "",
            "A Szoftver az alábbi, harmadik féltől származó, nyílt forrású összetevőket tartalmazza. Ezek",
            "szerzői joga a feltüntetett jogosultakat illeti, és a saját licencük alatt használhatók; a",
            "licencek teljes szövege a telepítési mappa „licenses” almappájában található.",
        ]
    else:
        text += [
            f"Point Cloud Thinner – Copyright © {YEAR} {OWNER}.",
            "The Software may be used free of charge for private and business purposes; the detailed terms",
            "are set out in the Terms of Use (installation folder: licenses\\TERMS_OF_USE.txt).",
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
            ("hu", TERMS, ("HARMADIK_FELEK.txt", "jogi_informaciok.txt", "FELHASZNALASI_FELTETELEK.txt",
                           "felhasznalasi_feltetelek.txt")),
            ("en", TERMS_EN, ("THIRD_PARTY_NOTICES.txt", "legal_information.txt", "TERMS_OF_USE.txt",
                              "terms_of_use.txt"))):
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
