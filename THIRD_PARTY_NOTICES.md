# Harmadik féltől származó összetevők

| Összetevő | Licenc | Szerep |
| --- | --- | --- |
| [PclIO](https://github.com/IOExtend/PclIO) (forrás: ab4781e, 2026-12-10; © mahach666), javítva, `third_party/PclIO` | MIT | LGSX/LGS és egyéb formátumok olvasása (LgsxReader.exe) |
| [Open3D](https://www.open3d.org/) 0.20.0 és beépített könyvtárai ([jegyzék](https://github.com/isl-org/Open3D/tree/v0.20.0/3rdparty)) | MIT és egyebek | Háló készítése (Poisson), egyszerűsítés, STL írás |
| [mp4-muxer](https://github.com/Vanilagy/mp4-muxer) 5.2.2 (© Vanilagy) | MIT | MP4 videó írása a böngészős nézetben |
| [pyfqmr](https://github.com/Kramer84/pyfqmr-Fast-quadric-Mesh-Reduction) (Fast Quadric Mesh Simplification, © Sven Forstmann) | MIT | Pontosságtartó hálóegyszerűsítés |
| [laspy](https://github.com/laspy/laspy) / lazrs | BSD-2 / MIT/Apache-2.0 | LAS/LAZ olvasás-írás |
| [pye57](https://github.com/davidcaron/pye57) | MIT | E57 olvasás-írás |
| [libE57Format](https://github.com/asmaloney/libE57Format) (a pye57 része) | BSL-1.0 | E57 formátum |
| [Apache Xerces-C](https://xerces.apache.org/xerces-c/) 3.2 (a pye57 része) | Apache-2.0 (NOTICE: `third_party/notices`) | XML-feldolgozás az E57-ben |
| [PySide6 / Qt](https://www.qt.io/qt-for-python) 6.12.1 | LGPL-3.0 | Grafikus felület (különálló, cserélhető DLL-ek; forrás: download.qt.io) |
| NumPy, SciPy | BSD-3 | Számítás |
| [PotreeConverter](https://github.com/potree/PotreeConverter) 2.1.5 (© Markus Schütz) | BSD-2 | Potree webes nézet készítése |
| [Potree](https://github.com/potree/potree) 1.8.2 (© Markus Schütz) és mellékelt JS könyvtárai (three.js, jQuery, d3, OpenLayers …) | BSD-2 / MIT és egyebek, lásd `libs` | Böngészős pontfelhő-nézet |
| [LASzip](https://laszip.org/) 3.4.3 (a PotreeConverter mellett, laszip.dll) | LGPL-2.1 | LAS/LAZ olvasás a konverterben; teljes forrása: `third_party/LASzip`, a telepítésben `licenses\forraskod` |

A PclIO nem áll kapcsolatban a Leica Geosystems céggel. A Leica, Leica Geosystems és Cyclone a jogtulajdonosaik védjegyei;
itt csak a fájlformátum megnevezésére szolgálnak. A program nem tartalmaz Leica kódot vagy binárist.

A csak GPL alatt elérhető Qt-modulok (pl. Qt Virtual Keyboard) nem részei a programnak; a build ezt ellenőrzi.
A teljes licencszövegeket a telepítő a telepítési mappa `licenses` almappájába gyűjti.
