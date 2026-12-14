# Pontfelhő Ritkító

Egyszerű Windows-program pontfelhők (elsősorban **Leica LGSX**) ritkítására és **low poly STL** exportjára.

![Felület](assets/screenshot.png)

## Mit tud

1. **Beolvas**: LGSX, LGS, E57, LAS/LAZ, PTS, PTX, PLY, RCS, XYZ/TXT/CSV, PCD …
2. **Felismeri a jelenlegi sűrűséget**: átlagos pontköz (mm) és pont/m².
3. **Tisztítás** (nem kötelező, a ritkítás előtt, visszavonható), két külön kapcsolható móddal:
   - **Lebegő pontok törlése**: a falhoz, plafonhoz, padlóhoz nem kapcsolódó, levegőben lebegő pontok és csoportok (por, zaj, mozgó emberek/tárgyak nyomai). Kockarácson keresi az összefüggő részeket; ami bármin keresztül a szerkezethez ér, megmarad. Állítható: kapcsolódási távolság (alap 10 cm), legkisebb önálló csoport (alap a felhő 0,5%-a).
   - **Ritka területek törlése**: ahol a helyi pontsűrűség a felhő jellemző (medián) sűrűségének egy százaléka alatt van (zajfátyol, szóródás). Állítható: küszöb (alap 10%), környezetméret (alap automatikus, kb. 200 pont/környezet). A szkennertől távoli részek és a vékony elemek (kábel, cső) természetesen ritkábbak, ezért kis küszöbbel érdemes kezdeni.
   A két mód egymástól függetlenül, az eredeti felhőn dönt. Szimulált 28 millió pontos csarnokon a kettő együtt kb. 20 mp.
4. **Csúszkán** (vagy mm-ben) beállítod a ritkító rács méretét. Látod, hány pont marad, és mennyi lett a ténylegesen mért új pontköz.
5. **Menti** a ritkított felhőt: **E57**, LAS 1.4, LAZ, PTS, PLY, XYZ, **CSV (NX pontok, mm)** formátumba, vagy **Potree webes nézetként** (böngészőben nézhető mappa). A színt és az intenzitást megtartja, a koordináták pontosak maradnak (geodéziai koordinátáknál is).
6. **STL háló megadott pontossággal**: csak a megengedett eltérést kell megadni mm-ben. A program ebből és a mért pontsűrűségből állítja be a mintavételt, a felület részletességét és a háromszögszámot. Nagy felhőt csempékre bontva hálóz, a végén megméri, hogy a pontok 95%-a a tűrésen belül van-e, és az eredményt kiírja. Kérésre origóba tolja a modellt, és méterről mm-re skálázza.
7. **Hálózati szerver üzem**: a jobb oldali „Hálózati szerver” kártyán beállítod a portot, a jelszót és a megosztott mappát, aztán **Szerver indítása**. A helyi hálózat gépei böngészőből érik el (`http://<szerver-ip>:<port>/`), jelszóval lépnek be. Látják a mappa Potree nézeteit, megnyithatják őket, és a mappában lévő pontfelhőkből a **szerveren** futtathatnak feldolgozást: tisztítás, ritkítás, nézet készítése, kérésre E57/LAS/LAZ/PTS/PLY fájl is. A megjelenítés a kliens böngészőjében fut.
   - A szerver külön folyamat, a program felügyeli: ha leállna, újraindítja. Minden feldolgozás újabb külön folyamatban fut, így egy elszálló munka nem viszi magával a szervert.
   - Az ablak bezárásakor a program a tálcára kerül, és a szerver tovább fut. Leállítás: **Leállítás** gomb, vagy a tálcaikon menüjében **Szerver leállítása és kilépés**.
   - Ha be van jelölve, a program indulásakor a szerver is elindul.
   - **Tűzfal / hálózat…** ablak: pontosan kiírja, mit állít és hova. Egy bejövő, engedélyező TCP-szabályt tesz a Windows Defender tűzfal helyi tárolójába (wf.msc › Bejövő szabályok, `netsh advfirewall`).
     - Mezőkben állítható: a szabály neve; a szűrés (program és port, csak port vagy csak program); a profilok (tartományi, magán, nyilvános); a távoli címek (pl. `LocalSubnet`, `10.20.0.0/16`, címtartomány); a helyi cím.
     - A végrehajtandó netsh parancsok láthatók és kézzel átírhatók. Pontosan az fut le, ami a szövegdobozban van, rendszergazdai jóváhagyással.
     - Egyéb gombok: lekérdezés (rendszergazda nélkül is), törlés, másolás az informatikának.
     - Itt állítható a szerver figyelő címe is: több hálózatos (IoT + irodai) gépen csak a kiválasztott hálózati kártyán figyel.
     - Ha a tűzfalat csoportházirend (GPO/Intune) kezeli, a helyi szabály hatástalan lehet; ilyenkor a parancsot add át az informatikának.
     - A telepítő rendszergazdai telepítésnél egy alap szabályt is felajánl (program, tartományi és magán profil).
   - **HTTPS** (alapból bekapcsolva, „HTTPS (titkosított kapcsolat)” jelölő): a kliensek `https://<szerver-ip>:<port>/` címen érik el, a jelszó és az adatforgalom titkosítva (TLS 1.2/1.3) megy. Ha valaki `http://`-vel nyitja meg ugyanazt a portot, a szerver átirányítja HTTPS-re. A **HTTPS…** ablakban két mód van:
     - **Saját helyi tanúsítványkiadó** (alap): a program létrehoz egy helyi CA-t, és azzal aláírja a szervertanúsítványt a gép összes címére és nevére. A klienseken a CA-t egyszer telepíteni kell, onnan nincs figyelmeztetés. A letöltés és az útmutató a `http://<szerver>:<port>/tanusitvany` oldalon van, a bejelentkező oldalról is elérhető. Az ujjlenyomat a HTTPS ablakban ellenőrizhető, a CA onnan menthető az informatikának (GPO/Intune). A CA névkorlátozott: csak magánhálózati címekre, a gép saját címeire és nevére érvényes, idegen oldalak hamisítására nem használható. Új IP-cím vagy lejárat előtt a szervertanúsítvány indításkor magától megújul.
     - **Céges / saját tanúsítvány**: PEM tanúsítvány (lánccal) és jelszó nélküli kulcs.
   - HTTPS nélkül a kapcsolat titkosítatlan: csak megbízható belső hálózaton használd. Ilyenkor a böngésző a flyover videó kódolását is letiltja.

## Fontos: LGSX mentés

LGSX fájlt **csak a Leica saját, licences LGSx SDK-ja tud írni**. Ezt a Leica csak partnereinek adja ki (Geosystems Partners Network), fejlesztői és terjesztési licenckulccsal.
Ezért a program LGSX-be nem ment. Helyette:

> Mentsd **E57**-be → a Cyclone REGISTER 360-ban importáld → onnan publikáld **LGSX**-ként.

Az LGSX beolvasása a független, MIT licencű [PclIO](https://github.com/IOExtend/PclIO) könyvtár javított, beépített példányával történik (`third_party/PclIO`, lásd [PATCHES.md](third_party/PclIO/PATCHES.md)). Ez **kísérleti** olvasó (a 22-es verziójú pontblokkokat ismeri). Ha egy fájlt nem tud beolvasni, a program kiírja a hibát; ilyenkor exportáld a felhőt E57-be a Cyclone-ból.

## Webes nézet

- **Eszközsor:**
  - mérés: pont, távolság, magasság, szög, terület, térfogat, magassági metszet;
  - vágás: vágótest, vágósokszög, vágás módja;
  - nézet: körbeforgatás, repülés, mozgatás, teljes kiterjedés, irányok, perspektivikus vagy ortografikus vetítés.
- **Mérések panel:** az összes mérés értékei, egyenként törölhetők; a metszet innen is megnyitható.
- **Megjelenítés panel:**
  - pontkeret, pontméret, max. pontméret, közeli vágás, méretezés;
  - színezés (valós szín, intenzitás, magasság, egyszínű), háttér, mélységárnyékolás, látószög;
  - mozgási sebesség.
- **Videó panel:** felvétel és flyover. A kulcspontok listájában mindegyikre lehet ugrani, felülírható az aktuális nézettel, átrendezhető és törölhető.
- **Repülési sebesség:** az eszközsorban − / + gombbal, gyorsválasztóval, vagy a + és − billentyűvel állítható. A beállított érték megmarad.
- **Pontminőség:** Normál vagy Magas, alapból Magas.

## Melyik kimenet mire való

| Cél | Kimenet | Teendő |
| --- | --- | --- |
| **Leica TruView** | E57 → LGSX | A TruView csak LGS/LGSX-et nyit meg, ezt csak a Leica Cyclone tudja írni. A ritkított **E57**-et importáld a Cyclone REGISTER 360 PLUS-ba, és publikáld LGSX-ként. (Az eredeti LGSX-et a TruView közvetlenül is megnyitja.) |
| **Siemens NX – felület** | **STL** | File › Import › STL. Az NX facet/convergent testként hozza be. Mm-es part esetén kapcsold be a m → mm átváltást. |
| **Siemens NX – pontok** | **CSV** (mm) | File › Import › Points from File. Minden pont külön objektum lesz, ezért legfeljebb kb. 100 000 pontot használj. Ha az STL-lel együtt használod, az STL-nél kapcsold ki az origóba tolást. |
| **Nézegetés TruView helyett** | **Potree webes nézet** | Egy mappa, amit a benne lévő `Megnyitas.bat` indít: böngészőben forgatható, mérhető (távolság, terület, magasság, metszet). Csak a saját gépen fut (1.8.1.0.1), semmit nem tölt fel az internetre. Chrome-ban vagy Edge-ben nyílik, külön profillal, a **dedikált videokártyát** kérve (laptopon nem az integrált kártyán fut); a használt kártya neve a *Megjelenítés* panelen látszik. Ugyanitt: *Max. pontméret*, *Közeli vágás* (a kamerához közeli pontok elrejtése repüléskor). A mappa egyben másolható, vagy feltehető a cég belső webszerverére. |
| **Flyover videó** | **Potree nézet → 🎬 Videó (MP4)** | A böngészős nézetben: *Képernyőfelvétel* (amit egérrel csinálsz; csak a 3D-s kép vagy a képernyő/ablak/fül), vagy *Flyover útvonalon* kulcspontokkal, képkockánként renderelve. H.264 MP4, natív felbontás vagy Full HD / QHD / 4K, 30/60 fps, 25–160 Mbps. Csak a 3D-s kép kerül a videóba. Ha a hardveres kódoló renderelés közben leáll (pl. 4K 60 fps nagy bitrátán), a flyover automatikusan szoftveres kódolással kezdődik újra. Chrome vagy Edge kell hozzá. |
| Egyéb (ReCap, CloudCompare, Cyclone 3DR …) | E57 / LAS / LAZ / PTS | Közvetlenül megnyitható. |

## Telepítés

A [Releases](../../releases) oldalról töltsd le a `PontfelhoRitkito-Setup-x.y.z.exe` fájlt, és futtasd. Rendszergazdai jog nem kell.

## Használat

1. **Tallózás…** → válaszd ki a fájlt. A program mindig a teljes felhőt olvassa be. Ha a fájl nagyobb, mint amennyi szabad memória van, figyelmeztet.
2. **Beolvasás és sűrűség mérése**.
3. Beolvasás után nincs ritkítás (a csúszka a bal szélén, eredeti sűrűségen áll). Állítsd a **Rácsméret** csúszkát. Elengedéskor kiszámolja, hány pont marad, és megméri az új átlagos pontközt.
   - **Ritkított felhő megnézése**: mentés nélkül megnyitja a ritkított felhőt a böngészőben (Potree), forgatható és mérhető. A **Mentett nézet megnyitása…** gombbal egy korábban mentett Potree nézet mappát lehet megnyitni. A programból nyitott nézetek a program bezárásakor bezárulnak, az ideiglenes előnézet törlődik.
4. Válassz formátumot és kimeneti fájlt → **Mentés**.
5. (Opcionális) **STL háló** fül: add meg a pontosságot mm-ben. A program kiírja a várható időt, aztán **STL mentése**. A végén megmutatja a háromszögszámot és a mért eltérést.

Memóriaigény: nagyjából 50 bájt pontonként (100 millió pont ≈ 5 GB RAM).

## Fejlesztés / build

Követelmények: Python 3.12, .NET 8 SDK, Inno Setup 6.

```powershell
.\build.ps1
```

Eredmény: `dist\PontfelhoRitkito-Setup-1.8.1.exe`.

Felépítés:

- `pontfelho_ritkito/core.py`: beolvasás, sűrűségbecslés, voxeles ritkítás (pontonként az eredeti pont marad, nincs átlagolás), export, STL.
- `pontfelho_ritkito/gui.py`: PySide6 felület.
- `lgsx_reader/`: .NET 8 segédprogram (PclIO). Az LGSX blokkokat csoportonként, párhuzamosan dekódolja, kb. 4 GB memóriával. Az LGSX-et egy egyszerű bináris köztes fájlba bontja ki.
- `viewer_template/index.html`: a Potree nézet oldala.
- `viewer_server/`: kis .NET helyi webszerver (PontfelhoNezo.exe) a Potree nézethez, Range-kérés támogatással.
- `installer/PontfelhoRitkito.iss`: Inno Setup telepítő.

Önteszt (felület nélkül): `PontfelhoRitkito.exe --selftest <bemenet> <kimeneti mappa>` → `selftest.log`.

Harmadik féltől származó összetevők: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
