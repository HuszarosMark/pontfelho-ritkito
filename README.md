<img src="assets/icon.png" width="96" alt="">

# Point Cloud Hoster

**Windows-program lézerszkennelt pontfelhők tisztítására, ritkítására, háló készítésére, böngészős megtekintésére és helyi hálózati megosztására.**

*A program korábbi neve (1.x): Pontfelhő Ritkító / Point Cloud Thinner.*

A program nagy pontfelhőket (elsősorban Leica LGSX, valamint E57, LAS/LAZ és más szabványos formátumok) olvas be, eltávolítja belőlük a zajt, és megadott pontközre ritkítja őket. Az eredményt szabványos formátumba, mérethű STL hálóba vagy önálló, böngészőben megnyitható 3D nézetbe menti. A feldolgozás teljes egészében a saját gépen történik; a program semmilyen adatot nem küld az internetre.

Díjmentesen használható magánszemélyeknek és cégeknek egyaránt, a [felhasználási feltételek](#licenc) szerint.

![A program felülete](assets/screenshot.png)

---

## Tartalom

- [Főbb funkciók](#főbb-funkciók)
- [Rendszerkövetelmények](#rendszerkövetelmények)
- [Telepítés](#telepítés)
- [Használat](#használat)
- [Támogatott formátumok](#támogatott-formátumok)
- [Melyik kimenet mire való](#melyik-kimenet-mire-való)
- [Böngészős 3D nézet és mérés](#böngészős-3d-nézet-és-mérés)
- [Hálózati szerver](#hálózati-szerver)
- [Adatkezelés és biztonság](#adatkezelés-és-biztonság)
- [LGSX-fájlok](#lgsx-fájlok)
- [Fejlesztés](#fejlesztés)
- [Licenc](#licenc)
- [English summary](#english-summary)

---

## Főbb funkciók

| Terület | Leírás |
| --- | --- |
| **Beolvasás** | LGSX, LGS, E57, LAS/LAZ, PLY, PTS, PTX, PTG, RCS/RCP, PCD, XYZ/TXT/CSV. Színt és intenzitást megtartja, geodéziai koordinátáknál is pontosan. |
| **Sűrűségmérés** | Az átlagos pontköz (mm) és a felületi sűrűség (pont/m²) automatikus meghatározása. |
| **Tisztítás** | Lebegő pontok (por, mozgó emberek és tárgyak nyomai) és ritka, zajos területek eltávolítása; visszavonható. |
| **Ritkítás** | Rácsalapú ritkítás állítható rácsmérettel. Az eredeti pontok maradnak meg, átlagolás nélkül; a program az új pontközt is megméri. |
| **STL háló** | Háló a megengedett eltérés (mm) megadásával. A program a végén ellenőrzi, hogy a pontok 95%-a a tűrésen belül van-e. |
| **3D nézet** | Önálló, böngészőben megnyitható nézet (Potree), mérőeszközökkel, metszettel és flyover videókészítéssel. |
| **Hálózati szerver** | A helyi hálózat gépei böngészőből érik el a nézeteket, és a szerveren indíthatnak feldolgozást. Jelszóval és HTTPS-sel védett. |
| **Nyelv** | Teljes magyar és angol felület (program, nézet, telepítő); a telepítéskor választott nyelv szerint. |

## Rendszerkövetelmények

- Windows 10 vagy 11, 64 bites.
- Memória: nagyjából 50 bájt pontonként (100 millió pont ≈ 5 GB RAM). Ha a fájl nagyobb a szabad memóriánál, a program figyelmeztet.
- A 3D nézethez Google Chrome vagy Microsoft Edge; a videókészítéshez is ezek kellenek.
- Ajánlott dedikált videokártya. A nézet laptopon is a nagy teljesítményű kártyát kéri.

## Telepítés

1. Töltse le a legfrissebb `PointCloudHoster-Setup-x.y.z.exe` telepítőt a [Releases](../../releases) oldalról.
2. Futtassa, és válassza ki a nyelvet. Ez lesz a program és a nézetek nyelve is.
3. Rendszergazdai jog nem szükséges. Rendszergazdaként telepítve a telepítő felajánlja a hálózati szerverhez szükséges tűzfalszabályt is.

Frissítéskor a beállítások megmaradnak. Az 1.x változatról (Pontfelhő Ritkító) frissítve a telepítő a régi indítófájlt és parancsikonokat eltávolítja. Mivel az exe neve megváltozott, a hálózati szerver tűzfalszabályát a frissítés után újra létre kell hozni: rendszergazdai telepítésnél a telepítő felajánlja, egyébként a **Tűzfal / hálózat…** ablakban tehető meg.

## Használat

1. **Tallózás…** – válassza ki a pontfelhőfájlt, majd **Beolvasás és sűrűség mérése**. A program a teljes felhőt olvassa be, és kiírja a pontszámot, a pontközt és a sűrűséget.
2. **Tisztítás** (nem kötelező, a ritkítás előtt, visszavonható). Két, egymástól független mód; mindkettő az eredeti felhőn dönt:
   - **Lebegő pontok törlése:** a szerkezethez (fal, padló, plafon) nem kapcsolódó, levegőben lévő pontcsoportokat törli. Állítható a kapcsolódási távolság (alapértelmezés 10 cm) és a legkisebb önálló csoport mérete (alapértelmezés a felhő 0,5%-a).
   - **Ritka területek törlése:** ahol a helyi sűrűség a felhőre jellemző érték adott százaléka alatt van (alapértelmezés 10%). A szkennertől távoli részek és a vékony elemek (kábel, cső) természetesen ritkábbak, ezért érdemes kis küszöbbel kezdeni.
3. **Ritkítás:** állítsa be a **Rácsméret** csúszkát (vagy adja meg mm-ben). Elengedéskor a program kiszámolja a megmaradó pontok számát és a ténylegesen elért pontközt.
   - **Ritkított felhő megnézése:** mentés nélkül megnyitja az eredményt a böngészős nézetben.
   - **Mentett nézet megnyitása…:** egy korábban mentett nézetmappát nyit meg.
4. Válassza ki a formátumot és a kimeneti fájlt, majd **Mentés**.
5. **STL háló** (nem kötelező, külön fül): adja meg a megengedett eltérést mm-ben. A program ebből és a mért pontsűrűségből állítja be a háló részletességét, kiírja a várható időt, a végén pedig a háromszögszámot és a mért eltérést. Kérésre a modellt az origóba tolja, és méterről milliméterre skálázza. Nagy felhőt csempékre bontva dolgoz fel.

> Felület nélküli önteszt: `PointCloudHoster.exe --selftest <bemenet> <kimeneti mappa>` – az eredmény a `selftest.log` fájlba kerül.

## Támogatott formátumok

| Formátum | Beolvasás | Mentés | Megjegyzés |
| --- | :---: | :---: | --- |
| LGSX, LGS (Leica) | ✔ | – | Lásd: [LGSX-fájlok](#lgsx-fájlok) |
| E57 | ✔ | ✔ | Javasolt csereformátum |
| LAS 1.4 / LAZ | ✔ | ✔ | |
| PLY | ✔ | ✔ | |
| PTS | ✔ | ✔ | |
| XYZ / TXT | ✔ | ✔ (XYZ) | |
| CSV | ✔ | ✔ | Mentéskor Siemens NX pontimporthoz, mm-ben |
| PTX, PTG, RCS/RCP, PCD | ✔ | – | |
| STL | – | ✔ | Háló, a megadott pontossággal |
| Böngészős nézet (Potree) | ✔ (megnyitás) | ✔ | Önálló, továbbadható mappa |

## Melyik kimenet mire való

| Cél | Kimenet | Teendő |
| --- | --- | --- |
| **Leica TruView / Cyclone** | E57 → LGSX | A ritkított E57-et importálja a Cyclone REGISTER 360-ba, és onnan publikálja LGSX-ként. |
| **Siemens NX – felület** | STL | File › Import › STL. Milliméteres parthoz kapcsolja be a m → mm átváltást. |
| **Siemens NX – pontok** | CSV (mm) | File › Import › Points from File. Minden pont külön objektum lesz, ezért legfeljebb kb. 100 000 pontot használjon. Ha az STL-lel együtt használja, az STL-nél kapcsolja ki az origóba tolást. |
| **Megtekintés, mérés, megosztás** | Böngészős nézet | A mappában lévő `Megnyitas.bat` (angol telepítésnél `Open view.bat`) indítja; a mappa egyben másolható, vagy feltehető belső webszerverre. |
| **Bemutató videó** | Böngészős nézet → Videó | Képernyőfelvétel vagy kulcspontokra épülő flyover, H.264 MP4, legfeljebb 4K / 60 fps. |
| **Egyéb programok** (ReCap, CloudCompare, Cyclone 3DR …) | E57 / LAS / LAZ / PTS | Közvetlenül megnyitható. |

## Böngészős 3D nézet és mérés

A nézet egy önálló mappa: a benne lévő kis helyi webszerver csak a saját gépről érhető el (`127.0.0.1`), és a böngészőt külön profillal, a dedikált videokártyát kérve nyitja meg. A programból indított nézetek mindig a telepített program saját nézőjével futnak.

### Mérőeszközök

| Eszköz | Eredmény |
| --- | --- |
| **Pont** | X, Y, Z koordináta |
| **Távolság** | Térbeli távolság, a vízszintes és a magassági összetevő, valamint a dőlés fokban és százalékban |
| **Vonallánc** | Teljes hossz és szakaszhosszak |
| **Magasság** | Két pont szintkülönbsége |
| **Szög** | A szög a középső (csúcs)pontnál, a kiegészítő szög és a szárak hossza |
| **Terület** | A kijelölt pontok közé kifeszített háló **térbeli** felülete (vízszintes, függőleges és ferde felületen egyaránt), alatta a vízszintes vetület. Ha a pontok nem esnek egy síkba, a program jelzi a síktól való legnagyobb eltérést. |
| **Térfogat** | Mérődoboz térfogata és méretei |
| **Magassági metszet** | Metszet tetszőleges vonal mentén, külön ablakban |

A **Mérések** panel az összes mérés értékét mutatja; egy kattintással vágólapra másolhatók vagy törölhetők. A felvétel közben lépésenkénti útmutató segít, és az **Esc** billentyű megszakítja a mérést.

**A területmérésről:** sík felületen, bármilyen dőlésben, az eredmény a kijelölt sokszög pontos területe. Görbült felületen (például íves falon vagy két fal találkozásán) a program a pontokra egy rugalmas, kifeszített hálót illeszt, és annak a felületét adja meg; a háló áttetszően látszik a nézetben. Sarok körbemérésekor a háló a sarkot átfeszíti, ezért két falat pontosabb külön-külön mérni.

### További eszközök

- **Vágás:** vágódoboz és vágósokszög, a vágás módjának választásával.
- **Navigáció:** körbeforgatás, repülés, mozgatás, teljes kiterjedés, nézetirányok, perspektivikus vagy ortografikus vetítés; a repülési sebesség az eszközsorban vagy a + és − billentyűvel állítható.
- **Megjelenítés:** pontkeret, pontméret, közeli vágás, színezés (valós szín, intenzitás, magasság, egyszínű), háttér, mélységárnyékolás, látószög, pontminőség.
- **Videó:** képernyőfelvétel vagy flyover kulcspontokkal, képkockánként renderelve. Natív felbontás vagy Full HD / QHD / 4K, 30 / 60 fps, 25–160 Mbps. Ha a hardveres kódoló leáll, a program automatikusan szoftveres kódolással folytatja.

## Hálózati szerver

A program a helyi hálózatnak is kiszolgálhatja a nézeteket. A jobb oldali **Hálózati szerver** kártyán adja meg a portot, a jelszót és a megosztott mappát, majd válassza a **Szerver indítása** gombot.

- A kliensek böngészőből, jelszóval lépnek be (`https://<szerver-ip>:<port>/`). Megnyithatják a mappa nézeteit, és a mappában lévő pontfelhőkből a **szerveren** indíthatnak feldolgozást: tisztítást, ritkítást, nézetkészítést, illetve E57, LAS, LAZ, PTS vagy PLY exportot. A meglévő fájlokat a feldolgozás soha nem írja felül.
- A szerver külön, felügyelt folyamatként fut: ha leáll, a program újraindítja. Minden feldolgozás saját folyamatban fut.
- Az ablak bezárásakor a program a tálcára kerül, és a szerver tovább fut. Leállítás: **Leállítás** gomb, vagy a tálcaikon menüjében **Szerver leállítása és kilépés**. Beállítható, hogy a szerver a program indulásakor is elinduljon.
- **Tűzfal / hálózat…:** a program pontosan megmutatja, milyen bejövő szabályt hoz létre a Windows Defender tűzfalban (név, szűrés, profilok, távoli címek), és a végrehajtandó `netsh` parancsok jóváhagyás előtt átírhatók. Itt állítható a figyelő hálózati kártya is. Csoportházirenddel (GPO/Intune) kezelt gépen a parancsot érdemes az informatikának átadni.
- **HTTPS…:** a kapcsolat alapértelmezés szerint titkosított (TLS 1.2/1.3); a `http://` címet a szerver átirányítja. Két mód közül lehet választani:
  - **Saját helyi tanúsítványkiadó** (alapértelmezett): a program létrehoz egy helyi CA-t, amelyet a klienseken egyszer kell telepíteni. A letöltés és az útmutató a `http://<szerver>:<port>/tanusitvany` oldalon érhető el, az ujjlenyomat a HTTPS ablakban ellenőrizhető. A CA csak a szerver nevére, a szerver saját alhálózatára és a helyi gépre adhat ki tanúsítványt. A szervertanúsítvány IP-cím-változáskor vagy lejárat előtt magától megújul.
  - **Céges tanúsítvány:** PEM tanúsítvány (lánccal) és jelszó nélküli kulcs.

## Adatkezelés és biztonság

- A program és a nézetek **semmilyen adatot nem küldenek az internetre**; a feldolgozás a saját gépen, illetve hálózati üzemben a saját szerveren történik.
- A szerver jelszava sózott PBKDF2-SHA256 kivonatként tárolódik. A munkamenet-süti HttpOnly, Secure és SameSite=Strict, a kérések eredetét a szerver ellenőrzi, az ismételt hibás belépéseket pedig lassítja.
- A megosztott mappán kívüli fájlok nem érhetők el, a kérések mérete korlátozott.
- A tűzfalszabályt rendszergazdai jóváhagyással, ideiglenes fájlok nélkül hozza létre a program.
- A szerver naplójában IP-címek szerepelnek. Ezek személyes adatnak minősülhetnek, kezelésükért a szerver üzemeltetője felel.

## LGSX-fájlok

LGSX fájlt **csak a Leica saját, licences LGSx SDK-ja tud írni**, ezt a Leica csak partnereinek adja ki. A program ezért LGSX-be nem ment; a javasolt út:

> Mentés **E57**-be → importálás a Cyclone REGISTER 360-ba → publikálás **LGSX**-ként.

Az LGSX beolvasása a független, MIT licencű [PclIO](https://github.com/IOExtend/PclIO) könyvtár javított, beépített példányával történik (`third_party/PclIO`, lásd [PATCHES.md](third_party/PclIO/PATCHES.md)). Ez kísérleti olvasó. Ha egy fájlt nem tud beolvasni, a program kiírja a hibát; ilyenkor a felhőt a Cyclone-ból érdemes E57-be exportálni.

A Leica, a Leica Geosystems és a Cyclone a jogtulajdonosaik védjegyei; itt csak a fájlformátumok megnevezésére szolgálnak. A program nem tartalmaz Leica kódot.

## Fejlesztés

**Követelmények:** Python 3.12, .NET 8 SDK, Inno Setup 6, valamint GitHub CLI (`gh`) a Potree első letöltéséhez.

```powershell
.\build.ps1
```

A build lépései:

1. Python-környezet (`.venv`) és a függőségek telepítése;
2. a .NET segédprogramok (LgsxReader, PontfelhoNezo) fordítása, a PotreeConverter és a Potree letöltése a hivatalos kiadásokból;
3. a nézőoldal összeállítása;
4. PyInstaller-csomag;
5. a licencek és közlemények összegyűjtése;
6. Inno Setup telepítő: `dist\PointCloudHoster-Setup-<verzió>.exe`.

Fejlesztés közben a program `python main.py` paranccsal indítható; a nyelv a `PR_LANG=en` környezeti változóval állítható át.

### Felépítés

| Útvonal | Tartalom |
| --- | --- |
| `pontfelho_ritkito/core.py` | Beolvasás, sűrűségbecslés, tisztítás, ritkítás, export, STL, nézetkészítés |
| `pontfelho_ritkito/gui.py` | PySide6 felület |
| `pontfelho_ritkito/server.py`, `tls.py`, `firewall.py` | Hálózati szerver, HTTPS és tanúsítványkezelés, tűzfalbeállítás |
| `pontfelho_ritkito/i18n.py`, `i18n_en.py` | Fordítás (a kulcs a magyar szöveg) |
| `pontfelho_ritkito/web/` | A hálózati portál oldalai |
| `lgsx_reader/` | .NET 8 segédprogram az LGSX/LGS olvasásához (PclIO) |
| `viewer_server/` | PontfelhoNezo.exe: helyi .NET webszerver a nézethez |
| `viewer_template/` | A nézőoldal: `index.html`, `ui/` (eszközsor, mérések, térbeli területmérés, fordítás), `video/` |
| `installer/` | Inno Setup szkript és a licencgyűjtő |
| `third_party/` | Beépített harmadik féltől származó források és közlemények |

## Licenc

A Point Cloud Hoster **zárt forráskódú, díjmentes szoftver**. Magán- és üzleti célra, tetszőleges számú gépen szabadon használható, és változatlan telepítője díjmentesen továbbadható. A pontos feltételek a telepítőben és a telepítési mappában találhatók (`licenses\FELHASZNALASI_FELTETELEK.txt`, angolul `TERMS_OF_USE.txt`). A programmal előállított eredmények a felhasználót illetik.

**Felelősség:** a program „jelenlegi állapotában”, szavatosság és jótállás nélkül áll rendelkezésre, és a kiadó a jogszabály által megengedett legteljesebb mértékben kizárja a használatából eredő károkért való felelősségét. A program nem hitelesített mérőeszköz: a mérési és feldolgozási eredmények tájékoztató jellegűek, felhasználás előtt független módon ellenőrizni kell őket.

A harmadik féltől származó összetevőkre a saját licencük vonatkozik: lásd [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) és a telepítési mappa `licenses` almappáját.

Copyright © 2026 HuszarosMark.

---

## English summary

**Point Cloud Hoster** is a Windows application for cleaning, thinning, meshing and viewing laser-scanned point clouds.

- **Input:** Leica LGSX/LGS, E57, LAS/LAZ, PLY, PTS, PTX, PTG, RCS/RCP, PCD, XYZ/TXT/CSV.
- **Processing:** density measurement, removal of floating points and sparse noise, grid-based thinning that keeps original points.
- **Output:** E57, LAS 1.4, LAZ, PLY, PTS, XYZ, CSV (mm, for Siemens NX), STL meshes with a configurable target tolerance, and self-contained browser views (Potree).
- **Browser view:** point, distance (with horizontal, vertical and slope components), polyline, height, angle, true 3D area (stretched mesh, with horizontal projection), volume and profile measurements; clipping; MP4 fly-through videos up to 4K / 60 fps.
- **Network server:** password-protected HTTPS portal for the local network, with server-side processing.
- **Privacy:** no data is sent to the internet.
- **Language:** full Hungarian and English user interface, chosen in the installer.

The software is proprietary and free of charge for private and commercial use; see `TERMS_OF_USE.txt` in the installation folder. It is provided "as is", without warranty; to the fullest extent permitted by law the publisher excludes liability for its use. Measurements are for information only and must be verified independently. Download the installer from the [Releases](../../releases) page.
