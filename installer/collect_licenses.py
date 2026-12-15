"""Licencek összegyűjtése a telepítőhöz.

Kimenet:
  dist/PointCloudHoster/licenses/      – a beépített összetevők eredeti licencszövegei, valamint a felhasználási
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
DIST = ROOT / "dist" / "PointCloudHoster"
OUT = DIST / "licenses"
POT = ROOT / "build" / "potree"
OWNER = "HuszarosMark"
YEAR = "2026"
EFFECTIVE = "2026. december 15."
EFFECTIVE_EN = "15 December 2026"

TERMS = f"""POINT CLOUD HOSTER
FELHASZNÁLÁSI FELTÉTELEK (végfelhasználói licencszerződés)

Copyright © {YEAR} {OWNER}
Hatályos: {EFFECTIVE}

Kérjük, a telepítés előtt figyelmesen olvassa el. A Szoftver telepítésével vagy használatával
Ön elfogadja az alábbi feltételeket. Ha nem fogadja el őket, ne telepítse és ne használja a Szoftvert.


KIEMELT TÁJÉKOZTATÁS
   Az alábbi rendelkezések eltérnek a jogszabályok általános szabályaitól, ezért ezekre a Jogosult
   külön felhívja a figyelmet, és ezeket a Felhasználónak kifejezetten el kell fogadnia (Ptk. 6:78. §):
   - a Szoftver díjmentes, „jelenlegi állapotában” áll rendelkezésre, szavatosság és jótállás
     nélkül (9. pont);
   - a Jogosult a jogszabály által megengedett legteljesebb mértékben kizárja a felelősségét a
     Szoftver használatából eredő károkért (10. pont);
   - a mérési és feldolgozási eredmények tájékoztató jellegűek, azokat felhasználás előtt független
     módon ellenőrizni kell (7. és 8. pont);
   - a hálózati szerver üzemeltetéséért, biztonságáért és a kezelt adatokért a Felhasználó felel
     (8. és 12. pont);
   - a nem fogyasztó Felhasználó megtéríti a Jogosultnak a Felhasználó magatartása miatt harmadik
     személyek által érvényesített igényekből eredő kárát (11. pont).


1. Fogalmak
   Szoftver: a Point Cloud Hoster program (korábbi nevén Pontfelhő Ritkító, angolul Point Cloud
   Thinner), annak telepítőkészlete, frissítései és dokumentációja, a 6. pontban említett, harmadik
   féltől származó összetevők kivételével.
   Jogosult: {OWNER}, a Szoftver szerzője, szerzői jogainak jogosultja és kiadója.
   Felhasználó: minden természetes személy, cég vagy egyéb szervezet, amely a Szoftvert telepíti
   vagy használja.
   Fogyasztó: a szakmája, önálló foglalkozása vagy üzleti tevékenysége körén kívül eljáró
   természetes személy.

2. Díjmentes felhasználási jog
   A Jogosult a Felhasználónak díjmentes, nem kizárólagos, területi korlátozás nélküli és határozatlan
   idejű felhasználási jogot ad a Szoftver telepítésére és használatára. A felhasználás magán- és
   üzleti (kereskedelmi) célra egyaránt, tetszőleges számú számítógépen megengedett. A Jogosult a
   Szoftverért sem díjat, sem más ellenszolgáltatást nem kér, és a Szoftver útján személyes adatot
   nem gyűjt.

3. A Felhasználó adatai és eredményei
   A Szoftverrel feldolgozott adatok, valamint az előállított eredmények (például ritkított
   pontfelhők, hálók, nézetek, mérések és videók) a Felhasználót illetik. Ezekre a Jogosult semmilyen
   jogot nem tart fenn, és azok tartalmáért, jogszerűségéért és felhasználásáért nem felel.

4. Továbbadás
   A Szoftver változatlan telepítőkészlete díjmentesen továbbadható, ha a jelen feltételek és a
   szerzői jogi közlemények változatlanul a telepítőkészlet részei maradnak. A Szoftverrel készített
   nézetmappák a bennük lévő megjelenítővel és licencfájlokkal együtt továbbadhatók. A Szoftver díj
   ellenében történő értékesítéséhez, bérbeadásához, más termékbe építve vagy saját néven történő
   terjesztéséhez a Jogosult előzetes írásbeli engedélye szükséges. Aki a Szoftvert továbbadja, a
   Jogosult nevében nem vállalhat szavatosságot, jótállást vagy egyéb kötelezettséget.

5. Korlátozások
   A Felhasználó nem jogosult
   a) a Szoftver módosítására, visszafejtésére, forráskódjának visszaállítására, kivéve, ha ezt
      jogszabály – különösen a szerzői jogról szóló 1999. évi LXXVI. törvény (Szjt.) – vagy a
      6. pontban említett licencek kifejezetten megengedik;
   b) a Szoftverben és a dokumentációban szereplő szerzői jogi, licenc- és védjegyközlemények
      eltávolítására vagy megváltoztatására;
   c) a Szoftver jogellenes célra vagy harmadik személyek jogait sértő módon történő használatára.
   A jelen feltételekben kifejezetten nem engedett jogokat a Jogosult fenntartja.

6. Harmadik felek összetevői
   A Szoftver nyílt forrású összetevőket tartalmaz (például Potree, Qt for Python, Open3D, NumPy).
   Ezekre a saját licencük vonatkozik; a listájuk a telepítő „Információ” oldalán, a licencszövegek
   pedig a telepítési mappa „licenses” almappájában találhatók. Ezen összetevőkre a saját
   licencük az irányadó, és a jelen feltételek egyetlen rendelkezése sem korlátozza az azok által
   biztosított jogokat. Az LGPL-3.0 licenc alatti Qt for Python könyvtárak különálló, cserélhető
   fájlokként szerepelnek; a Felhasználó jogosult azokat módosított változatra cserélni, és az
   ilyen módosítások hibakereséséhez szükséges mértékben a Szoftvert vizsgálni. A harmadik felek
   összetevőiért a Jogosult a 9. és a 10. pont szerint, a saját fejlesztésével azonos módon zárja
   ki a szavatosságot és a felelősséget.

7. Rendeltetés és a Szoftver lényeges tulajdonságai
   A Szoftver pontfelhők ritkítására, megtekintésére, hálózati megosztására és tájékoztató jellegű
   mérésére szolgáló általános célú segédprogram. A Jogosult tájékoztatja a Felhasználót, hogy
   a) a Szoftver nem hitelesített mérőeszköz, és nem helyettesíti a geodéziai, mérnöki, statikai,
      igazságügyi vagy más szakértői munkát;
   b) a ritkítás, a tisztítás és a hálókészítés adatvesztéssel járó, közelítő eljárás: valós
      részleteket is eltávolíthat vagy megváltoztathat, a kijelzett tűrés és eltérés becslés;
   c) a mérések (távolság, szög, terület, térfogat) pontossága a bemeneti adatoktól, a pontsűrűségtől
      és a pontok kijelölésétől függ; a nem sík felületre számolt terület közelítő érték;
   d) egyes fájlformátumok (különösen az LGSX és az LGS) beolvasása kísérleti jellegű, a gyártó
      támogatása nélkül készült, és hibás vagy hiányos eredményt adhat;
   e) a hálózati szerver zárt, megbízható helyi hálózatra készült, nem az internet felőli közvetlen
      elérésre; alapbeállításban saját, helyi kiadású tanúsítványt használ;
   f) a Szoftver hibákat és biztonsági réseket tartalmazhat, és váratlanul leállhat.
   A Szoftver nem használható olyan célra, ahol a hibája halált, testi sérülést, egészségkárosodást
   vagy súlyos anyagi, illetve környezeti kárt okozhat, így különösen életvédelmi, orvosi,
   közlekedésbiztonsági, ipari vezérlési vagy egyéb biztonságkritikus rendszerben.

8. A Felhasználó kötelezettségei
   A Felhasználó a Szoftvert a saját döntése alapján és a saját kockázatára használja. Köteles
   a) az eredeti adatairól a használat előtt biztonsági másolatot készíteni, és azt megőrizni;
   b) az eredményeket tervezési, gyártási, építési, statikai, hatósági, elszámolási vagy más
      jogkövetkezménnyel, illetve kockázattal járó felhasználás előtt független módon ellenőrizni;
   c) gondoskodni arról, hogy a feldolgozott és megosztott adatok kezelésére jogosult legyen;
   d) a hálózati szervert megfelelően beállítani és védeni (jelszó, tűzfal, tanúsítvány, hozzáférések,
      frissítések), és a hozzáférőket a jelen feltételekről tájékoztatni.

9. Szavatosság és jótállás kizárása
   A Szoftvert a Jogosult díjmentesen, „jelenlegi állapotában” és „ahogy elérhető” bocsátja
   rendelkezésre. A jogszabályok által megengedett legteljesebb mértékben a Jogosult kizár minden
   kifejezett vagy hallgatólagos szavatosságot és jótállást, így különösen azt, hogy a Szoftver
   hibamentes, pontos, biztonságos, megszakítás nélkül működik, egy adott célra alkalmas, más
   rendszerekkel összeegyeztethető, vagy hogy használata harmadik személy jogát nem sérti.
   A Jogosult nem köteles támogatást, karbantartást, hibajavítást vagy frissítést nyújtani, és a
   Szoftver fejlesztését és terjesztését bármikor, következmények nélkül megszüntetheti.

10. Felelősség kizárása és korlátozása
   10.1. A jogszabályok által megengedett legteljesebb mértékben a Jogosult – a jogalaptól (szerződésszegés,
   szerződésen kívüli károkozás vagy egyéb) függetlenül – nem felel a Szoftver letöltéséből,
   telepítéséből, használatából, hibájából, eredményeiből vagy használhatatlanságából eredő
   semmilyen kárért, így különösen
   a) az adatok elvesztéséért, sérüléséért vagy illetéktelen megismeréséért;
   b) a hibás vagy pontatlan mérésből, hálóból vagy egyéb eredményből és az ezekre alapozott
      döntésekből, munkákból, gyártásból vagy kivitelezésből eredő kárért;
   c) az elmaradt vagyoni előnyért, az üzemszünetért, a hírnév sérelméért, a közvetett és
      következményi károkért;
   d) a hálózati szerver beállításából vagy elérhetőségéből, illetve az ahhoz való jogosulatlan
      hozzáférésből eredő kárért;
   e) harmadik felek összetevőiből, hardveréből, fájljaiból vagy szolgáltatásaiból eredő kárért.
   A kizárás a Jogosult gondatlanságára is kiterjed, és akkor is érvényes, ha a Jogosult a kár
   lehetőségéről tudhatott.
   10.2. Ha a Jogosult felelőssége jogszabály alapján nem zárható ki, de korlátozható, a Jogosult
   felelőssége a nem fogyasztó Felhasználóval szemben valamennyi igényre együttesen legfeljebb
   10 000 Ft (tízezer forint).
   10.3. A jelen feltételek nem zárják ki és nem korlátozzák azt a felelősséget, amelyet jogszabály
   szerint nem lehet kizárni vagy korlátozni, így a szándékosan okozott, valamint az emberi életet,
   testi épséget vagy egészséget megkárosító szerződésszegésért, illetve károkozásért (Ptk. 6:152. §
   és 6:526. §), továbbá – ha annak feltételei fennállnak – a termékkárért (Ptk. 6:559. §) való
   felelősséget.

11. Harmadik személyek igényei
   Ha harmadik személy a Jogosulttal szemben azért érvényesít igényt, mert a nem fogyasztó
   Felhasználó a Szoftvert vagy annak eredményeit használta, megosztotta, a hálózati szervert
   üzemeltette, harmadik személy jogát vagy a jelen feltételeket megsértette, a Felhasználó a
   Jogosultat mentesíti az igény alól, és megtéríti az ebből eredő igazolt kárát és költségeit,
   az ésszerű jogi költségeket is ideértve. Ez nem vonatkozik arra a kárra, amelyért a Jogosult a
   10.3. pont alapján felel.

12. Adatvédelem és hálózati szerver
   A Szoftver a feldolgozott adatokat a Felhasználó számítógépén kezeli, és azokat nem továbbítja a
   Jogosultnak. A hálózati szerver üzemmódban az adatok a Felhasználó által beállított hálózaton, a
   Felhasználó által megadott jelszóval érhetők el. A pontfelhők, a képek és a szervernaplók (például
   IP-címek) személyes adatot tartalmazhatnak; ezek tekintetében az adatkezelő a Felhasználó, és ő
   felel az adatvédelmi jogszabályok (különösen az (EU) 2016/679 rendelet, GDPR) betartásáért.
   A Jogosult ezekhez az adatokhoz nem fér hozzá, és sem adatkezelőnek, sem adatfeldolgozónak nem
   minősül.

13. Védjegyek
   A Leica, a Cyclone és a TruView a Leica Geosystems AG, a Siemens és az NX a Siemens AG vagy
   kapcsolt vállalkozásaik védjegyei. A Szoftver ezeket a neveket kizárólag a fájlformátumok és a
   kompatibilitás megjelölésére használja. A Jogosult ezekkel a társaságokkal nem áll kapcsolatban,
   és a Szoftver nem tartalmaz tőlük származó kódot.

14. A felhasználási jog megszűnése
   A felhasználási jog megszűnik, ha a Felhasználó a jelen feltételeket megszegi. Ebben az esetben
   a Szoftver használatát be kell fejeznie, és a Szoftvert el kell távolítania. A 3. és a 7–15. pont
   a felhasználási jog megszűnése után is alkalmazandó.

15. Irányadó jog és záró rendelkezések
   A jelen feltételekre a magyar jog, különösen a Polgári Törvénykönyvről szóló 2013. évi V. törvény
   (Ptk.) és az Szjt. az irányadó. A nem fogyasztó Felhasználóval fennálló jogvitára a Jogosult
   lakóhelye vagy székhelye szerinti magyar bíróság kizárólagosan illetékes. Fogyasztónak minősülő
   Felhasználó esetén a feltételek nem korlátozzák a fogyasztót kötelező jogszabályok alapján
   megillető jogokat. Ha a feltételek valamely rendelkezése érvénytelen, az a többi rendelkezés
   érvényességét nem érinti. A Szoftver minden változatára az azzal együtt közzétett feltételek
   vonatkoznak. A feltételektől eltérni csak a Jogosulttal kötött írásbeli megállapodással lehet.
"""

TERMS_EN = f"""POINT CLOUD HOSTER
TERMS OF USE (end-user licence agreement)

Copyright © {YEAR} {OWNER}
Effective: {EFFECTIVE_EN}

Please read these terms carefully before installation. By installing or using the Software you
accept the terms below. If you do not accept them, do not install or use the Software.

This English text is a translation provided for convenience. In the event of any discrepancy,
the Hungarian version (FELHASZNALASI_FELTETELEK.txt) prevails.


IMPORTANT NOTICE
   The following provisions depart from the general rules of law. The Licensor therefore draws
   special attention to them, and the User must expressly accept them (section 6:78 of the
   Hungarian Civil Code):
   - the Software is free of charge and provided "as is", without any warranty or guarantee
     (section 9);
   - to the fullest extent permitted by law, the Licensor excludes its liability for damage arising
     from the use of the Software (section 10);
   - measurement and processing results are for information only and must be verified independently
     before they are relied upon (sections 7 and 8);
   - the User is responsible for operating and securing the network server and for the data handled
     (sections 8 and 12);
   - a User who is not a consumer compensates the Licensor for damage resulting from third-party
     claims caused by that User's conduct (section 11).


1. Definitions
   Software: the Point Cloud Hoster program (formerly Pontfelhő Ritkító, in English Point Cloud
   Thinner), its installation package, updates and documentation, excluding the third-party
   components referred to in section 6.
   Licensor: {OWNER}, the author, copyright holder and publisher of the Software.
   User: any natural person, company or other organisation that installs or uses the Software.
   Consumer: a natural person acting outside their trade, profession or business.

2. Free licence to use
   The Licensor grants the User a free, non-exclusive, worldwide and perpetual licence to install
   and use the Software. Use is permitted for both private and business (commercial) purposes, on
   any number of computers. The Licensor asks for neither a fee nor any other consideration for the
   Software, and collects no personal data through it.

3. The User's data and results
   The data processed with the Software and the results produced (for example thinned point
   clouds, meshes, views, measurements and videos) belong to the User. The Licensor reserves no
   rights in them and is not responsible for their content, lawfulness or use.

4. Redistribution
   The unmodified installation package of the Software may be redistributed free of charge,
   provided that these terms and the copyright notices remain unchanged parts of the package.
   View folders created with the Software may be passed on together with the viewer and licence
   files they contain. Selling or renting the Software, incorporating it into another product, or
   distributing it under another name requires the Licensor's prior written permission. Anyone
   passing on the Software may not give any warranty, guarantee or other commitment on behalf of
   the Licensor.

5. Restrictions
   The User may not
   a) modify, reverse engineer or decompile the Software, except where this is expressly permitted
      by law – in particular by Hungarian Act LXXVI of 1999 on Copyright (Szjt.) – or by the
      licences referred to in section 6;
   b) remove or alter any copyright, licence or trademark notices in the Software or its
      documentation;
   c) use the Software for unlawful purposes or in a way that infringes the rights of others.
   All rights not expressly granted in these terms are reserved by the Licensor.

6. Third-party components
   The Software contains open-source components (for example Potree, Qt for Python, Open3D,
   NumPy). These are subject to their own licences; they are listed on the "Information" page of
   the installer, and the licence texts are in the "licenses" subfolder of the installation folder.
   These components are governed by their own licences, and nothing in these terms restricts the
   rights granted by those licences. The Qt for Python libraries licensed under LGPL-3.0 are
   included as separate, replaceable files; the User may replace them with modified versions and
   may examine the Software to the extent necessary to debug such modifications. The Licensor
   excludes warranty and liability for third-party components under sections 9 and 10 in the same
   way as for its own work.

7. Intended use and essential characteristics of the Software
   The Software is a general-purpose utility for thinning, viewing, sharing on a network and
   informally measuring point clouds. The Licensor informs the User that
   a) the Software is not a certified measuring instrument and does not replace surveying,
      engineering, structural, forensic or other expert work;
   b) thinning, cleaning and meshing are lossy, approximate procedures: they may remove or alter
      real details, and the tolerances and deviations displayed are estimates;
   c) the accuracy of measurements (distance, angle, area, volume) depends on the input data, the
      point density and the selection of points; the area of a non-planar surface is approximate;
   d) reading certain file formats (in particular LGSX and LGS) is experimental, was developed
      without the manufacturer's support, and may give incorrect or incomplete results;
   e) the network server is intended for a closed, trusted local network, not for direct access from
      the internet; by default it uses its own, locally issued certificate;
   f) the Software may contain errors and security vulnerabilities and may stop unexpectedly.
   The Software must not be used where its failure could cause death, personal injury, damage to
   health or serious financial or environmental damage, in particular in life-safety, medical,
   traffic-safety, industrial control or other safety-critical systems.

8. The User's obligations
   The User uses the Software by their own decision and at their own risk. The User must
   a) make and keep a backup copy of the original data before use;
   b) verify the results independently before using them for design, manufacturing, construction,
      structural, regulatory, billing or any other purpose with legal consequences or risk;
   c) ensure that they are entitled to process and share the data concerned;
   d) configure and protect the network server properly (password, firewall, certificate, access
      rights, updates) and inform those who are given access of these terms.

9. Exclusion of warranties
   The Software is provided by the Licensor free of charge, "as is" and "as available". To the
   fullest extent permitted by law, the Licensor excludes all express and implied warranties and
   guarantees, in particular that the Software is error-free, accurate or secure, operates without
   interruption, is fit for a particular purpose, is compatible with other systems, or that its use
   does not infringe third-party rights.
   The Licensor is not obliged to provide support, maintenance, corrections or updates, and may
   discontinue the development and distribution of the Software at any time without consequences.

10. Exclusion and limitation of liability
   10.1. To the fullest extent permitted by law, and regardless of the legal basis (breach of contract,
   non-contractual damage or other), the Licensor is not liable for any damage arising from the
   download, installation, use, defects, results or unavailability of the Software, in particular for
   a) loss of, damage to or unauthorised disclosure of data;
   b) damage arising from incorrect or inaccurate measurements, meshes or other results, or from
      decisions, works, manufacturing or construction based on them;
   c) lost profits, business interruption, damage to reputation, and indirect or consequential
      damage;
   d) damage arising from the configuration or availability of the network server or from
      unauthorised access to it;
   e) damage arising from third-party components, hardware, files or services.
   This exclusion also covers the Licensor's negligence and applies even if the Licensor could have
   known of the possibility of the damage.
   10.2. Where the Licensor's liability cannot be excluded by law but can be limited, its total
   liability towards a User who is not a consumer is limited to HUF 10,000 (ten thousand Hungarian
   forints) for all claims together.
   10.3. Nothing in these terms excludes or limits liability that cannot be excluded or limited by
   law, such as liability for intentional breach or damage and for breach or damage causing injury to
   life, physical integrity or health (sections 6:152 and 6:526 of the Hungarian Civil Code), and,
   where its conditions are met, product liability (section 6:559 of the Civil Code).

11. Third-party claims
   If a third party brings a claim against the Licensor because a User who is not a consumer used or
   shared the Software or its results, operated the network server, infringed third-party rights or
   breached these terms, that User shall indemnify the Licensor against the claim and reimburse the
   resulting proven damage and costs, including reasonable legal costs. This does not apply to damage
   for which the Licensor is liable under section 10.3.

12. Data protection and network server
   The Software processes data on the User's computer and does not transmit it to the Licensor. In
   network server mode the data is accessible on the network configured by the User, with the
   password set by the User. Point clouds, images and server logs (for example IP addresses) may
   contain personal data; the User is the controller of such data and is responsible for complying
   with data protection law, in particular Regulation (EU) 2016/679 (GDPR). The Licensor has no
   access to this data and is neither a controller nor a processor of it.

13. Trademarks
   Leica, Cyclone and TruView are trademarks of Leica Geosystems AG; Siemens and NX are trademarks
   of Siemens AG or their affiliates. The Software uses these names solely to identify file
   formats and compatibility. The Licensor is not affiliated with these companies, and the
   Software contains no code originating from them.

14. Termination
   The licence terminates if the User breaches these terms. In that case the User must stop using
   the Software and remove it. Sections 3 and 7 to 15 survive termination of the licence.

15. Governing law and final provisions
   These terms are governed by Hungarian law, in particular Act V of 2013 on the Civil Code (Ptk.)
   and the Copyright Act (Szjt.). Disputes with a User who is not a consumer fall under the
   exclusive jurisdiction of the Hungarian court competent for the Licensor's residence or
   registered office. Where the User is a consumer, these terms do not limit the rights the consumer
   is entitled to under mandatory law. If any provision of these terms is invalid, the validity of
   the remaining provisions is not affected. Each version of the Software is governed by the terms
   published with it. Any deviation from these terms requires a written agreement with the Licensor.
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
        "POINT CLOUD HOSTER",
        "HARMADIK FELEK ÖSSZETEVŐI ÉS SZERZŐI JOGI KÖZLEMÉNYEK" if hu else "THIRD-PARTY COMPONENTS AND COPYRIGHT NOTICES",
        "",
    ]
    if hu:
        text += [
            f"Point Cloud Hoster – Copyright © {YEAR} {OWNER}.",
            "A Szoftver díjmentesen használható magán- és üzleti célra; a részletes feltételeket a",
            "„Felhasználási feltételek” tartalmazzák (telepítési mappa: licenses\\FELHASZNALASI_FELTETELEK.txt).",
            "",
            "A Szoftver az alábbi, harmadik féltől származó, nyílt forrású összetevőket tartalmazza. Ezek",
            "szerzői joga a feltüntetett jogosultakat illeti, és a saját licencük alatt használhatók; a",
            "licencek teljes szövege a telepítési mappa „licenses” almappájában található.",
        ]
    else:
        text += [
            f"Point Cloud Hoster – Copyright © {YEAR} {OWNER}.",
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
