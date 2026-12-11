# PontfelhÅ‘ RitkÃ­tÃ³

EgyszerÅ± Windows-program pontfelhÅ‘k (elsÅ‘sorban **Leica LGSX**) ritkÃ­tÃ¡sÃ¡ra Ã©s **low poly STL** exportjÃ¡ra.

![FelÃ¼let](assets/screenshot.png)

## Mit tud

1. **Beolvas**: LGSX, LGS, E57, LAS/LAZ, PTS, PTX, PLY, RCS, XYZ/TXT/CSV, PCD â€¦
2. **Felismeri a jelenlegi sÅ±rÅ±sÃ©get**: Ã¡tlagos pontkÃ¶z (mm) Ã©s pont/mÂ².
3. **CsÃºszkÃ¡n** (vagy mm-ben) beÃ¡llÃ­tod a ritkÃ­tÃ³ rÃ¡cs mÃ©retÃ©t. LÃ¡tod, hÃ¡ny pont marad, Ã©s mennyi lett a tÃ©nylegesen mÃ©rt Ãºj pontkÃ¶z.
4. **Menti** a ritkÃ­tott felhÅ‘t: **E57**, LAS 1.4, LAZ, PTS, PLY, XYZ, **CSV (NX pontok, mm)** formÃ¡tumba, vagy **Potree webes nÃ©zetkÃ©nt** (bÃ¶ngÃ©szÅ‘ben nÃ©zhetÅ‘ mappa). A szÃ­nt Ã©s az intenzitÃ¡st megtartja, a koordinÃ¡tÃ¡k pontosak maradnak (geodÃ©ziai koordinÃ¡tÃ¡knÃ¡l is).
5. **Low poly STL**: Poisson-felÃ¼letet illeszt, majd a megadott hÃ¡romszÃ¶gszÃ¡mra (1 000 â€“ 1 000 000) egyszerÅ±sÃ­t. KÃ©rÃ©sre origÃ³ba tolja a modellt, Ã©s mÃ©terrÅ‘l mm-re skÃ¡lÃ¡zza.

## Fontos: LGSX mentÃ©s

LGSX fÃ¡jlt **csak a Leica sajÃ¡t, licences LGSx SDK-ja tud Ã­rni**. Ezt a Leica csak partnereinek adja ki (Geosystems Partners Network), fejlesztÅ‘i Ã©s terjesztÃ©si licenckulccsal.
EzÃ©rt a program LGSX-be nem ment. Helyette:

> Mentsd **E57**-be â†’ a Cyclone REGISTER 360-ban importÃ¡ld â†’ onnan publikÃ¡ld **LGSX**-kÃ©nt.

Az LGSX beolvasÃ¡sa a fÃ¼ggetlen, MIT licencÅ± [PclIO](https://github.com/IOExtend/PclIO) kÃ¶nyvtÃ¡r javÃ­tott, beÃ©pÃ­tett pÃ©ldÃ¡nyÃ¡val tÃ¶rtÃ©nik (`third_party/PclIO`, lÃ¡sd [PATCHES.md](third_party/PclIO/PATCHES.md)). Ez **kÃ­sÃ©rleti** olvasÃ³ (a 22-es verziÃ³jÃº pontblokkokat ismeri). Ha egy fÃ¡jlt nem tud beolvasni, a program kiÃ­rja a hibÃ¡t; ilyenkor exportÃ¡ld a felhÅ‘t E57-be a Cyclone-bÃ³l.

## Melyik kimenet mire valÃ³

| CÃ©l | Kimenet | TeendÅ‘ |
| --- | --- | --- |
| **Leica TruView** | E57 â†’ LGSX | A TruView csak LGS/LGSX-et nyit meg, ezt csak a Leica Cyclone tudja Ã­rni. A ritkÃ­tott **E57**-et importÃ¡ld a Cyclone REGISTER 360 PLUS-ba, Ã©s publikÃ¡ld LGSX-kÃ©nt. (Az eredeti LGSX-et a TruView kÃ¶zvetlenÃ¼l is megnyitja.) |
| **Siemens NX â€“ felÃ¼let** | **STL** | File â€º Import â€º STL. Az NX facet/convergent testkÃ©nt hozza be. Mm-es part esetÃ©n kapcsold be a m â†’ mm Ã¡tvÃ¡ltÃ¡st. |
| **Siemens NX â€“ pontok** | **CSV** (mm) | File â€º Import â€º Points from File. Minden pont kÃ¼lÃ¶n objektum lesz, ezÃ©rt legfeljebb kb. 100 000 pontot hasznÃ¡lj. Ha az STL-lel egyÃ¼tt hasznÃ¡lod, az STL-nÃ©l kapcsold ki az origÃ³ba tolÃ¡st. |
| **NÃ©zegetÃ©s TruView helyett** | **Potree webes nÃ©zet** | Egy mappa, amit a benne lÃ©vÅ‘ `Megnyitas.bat` indÃ­t: bÃ¶ngÃ©szÅ‘ben forgathatÃ³, mÃ©rhetÅ‘ (tÃ¡volsÃ¡g, terÃ¼let, magassÃ¡g, metszet). Csak a sajÃ¡t gÃ©pen fut (127.0.0.1), semmit nem tÃ¶lt fel az internetre. A mappa egyben mÃ¡solhatÃ³, vagy feltehetÅ‘ a cÃ©g belsÅ‘ webszerverÃ©re. |
| EgyÃ©b (ReCap, CloudCompare, Cyclone 3DR â€¦) | E57 / LAS / LAZ / PTS | KÃ¶zvetlenÃ¼l megnyithatÃ³. |

## TelepÃ­tÃ©s

A [Releases](../../releases) oldalrÃ³l tÃ¶ltsd le a `PontfelhoRitkito-Setup-x.y.z.exe` fÃ¡jlt, Ã©s futtasd. Rendszergazdai jog nem kell.

## HasznÃ¡lat

1. **TallÃ³zÃ¡sâ€¦** â†’ vÃ¡laszd ki a fÃ¡jlt. Nagyon nagy (150 milliÃ³ pont feletti) felhÅ‘nÃ©l a program elÅ‘ritkÃ­tÃ¡st javasol (minden N-edik pontot olvassa be), hogy elfÃ©rjen a memÃ³riÃ¡ban.
2. **BeolvasÃ¡s Ã©s sÅ±rÅ±sÃ©g mÃ©rÃ©se**.
3. ÃllÃ­tsd a **RÃ¡csmÃ©ret** csÃºszkÃ¡t. ElengedÃ©skor kiszÃ¡molja, hÃ¡ny pont marad, Ã©s megmÃ©ri az Ãºj Ã¡tlagos pontkÃ¶zt.
   - **RitkÃ­tott felhÅ‘ megnÃ©zÃ©se**: mentÃ©s nÃ©lkÃ¼l megnyitja a ritkÃ­tott felhÅ‘t a bÃ¶ngÃ©szÅ‘ben (Potree), forgathatÃ³ Ã©s mÃ©rhetÅ‘. A **Mentett nÃ©zet megnyitÃ¡saâ€¦** gombbal egy korÃ¡bban mentett Potree nÃ©zet mappÃ¡t lehet megnyitni. A programbÃ³l nyitott nÃ©zetek a program bezÃ¡rÃ¡sakor bezÃ¡rulnak, az ideiglenes elÅ‘nÃ©zet tÃ¶rlÅ‘dik.
4. VÃ¡lassz formÃ¡tumot Ã©s kimeneti fÃ¡jlt â†’ **MentÃ©s**.
5. (OpcionÃ¡lis) STL: hÃ¡romszÃ¶gszÃ¡m, rÃ©szletessÃ©g (6â€“11) â†’ **STL mentÃ©se**.

MemÃ³riaigÃ©ny: nagyjÃ¡bÃ³l 50 bÃ¡jt pontonkÃ©nt (100 milliÃ³ pont â‰ˆ 5 GB RAM).

## FejlesztÃ©s / build

KÃ¶vetelmÃ©nyek: Python 3.12, .NET 8 SDK, Inno Setup 6.

```powershell
.\build.ps1
```

EredmÃ©ny: `dist\PontfelhoRitkito-Setup-1.2.1.exe`.

FelÃ©pÃ­tÃ©s:

- `pontfelho_ritkito/core.py`: beolvasÃ¡s, sÅ±rÅ±sÃ©gbecslÃ©s, voxeles ritkÃ­tÃ¡s (pontonkÃ©nt az eredeti pont marad, nincs Ã¡tlagolÃ¡s), export, STL.
- `pontfelho_ritkito/gui.py`: PySide6 felÃ¼let.
- `lgsx_reader/`: .NET 8 segÃ©dprogram (PclIO). Az LGSX blokkokat csoportonkÃ©nt, pÃ¡rhuzamosan dekÃ³dolja, kb. 4 GB memÃ³riÃ¡val. Az LGSX-et egy egyszerÅ± binÃ¡ris kÃ¶ztes fÃ¡jlba bontja ki.
- `viewer_template/index.html`: a Potree nÃ©zet oldala.
- `viewer_server/`: kis .NET helyi webszerver (PontfelhoNezo.exe) a Potree nÃ©zethez, Range-kÃ©rÃ©s tÃ¡mogatÃ¡ssal.
- `installer/PontfelhoRitkito.iss`: Inno Setup telepÃ­tÅ‘.

Ã–nteszt (felÃ¼let nÃ©lkÃ¼l): `PontfelhoRitkito.exe --selftest <bemenet> <kimeneti mappa>` â†’ `selftest.log`.

Harmadik fÃ©ltÅ‘l szÃ¡rmazÃ³ Ã¶sszetevÅ‘k: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
