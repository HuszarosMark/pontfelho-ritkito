# Módosítások az eredeti PclIO-hoz képest

Forrás: https://github.com/IOExtend/PclIO, `ab4781e` commit (2026-12-10), `src/PclIO` mappa. Licenc: MIT (lásd LICENSE).

1. **Szöveges fejléc az első pontblokk előtt** (`Formats/Leica/LgsxDocument.cs`, `SkipToBlockMagic`).
   A Cyclone 2026.1.x által írt LGSX fájlokban az első `APRN` pontblokk előtt egy szöveges fejléc áll
   (`This archive was created by myVR::mMapArchive ...`). Az eredeti olvasó a blokkot a fejléc helyén kereste,
   ezért 0 blokk után megállt („the point data ends after 0 blocks”). A javítás legfeljebb 64 KiB-ot előretekerve
   megkeresi az első `APRN` jelet.
2. **Build**: csak `net8.0` célplatform, a csomagoláshoz kapcsolódó beállítások nélkül (`../Directory.Build.props`).
