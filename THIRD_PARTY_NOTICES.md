# Third-party components

| Component | Licence | Purpose |
| --- | --- | --- |
| [PclIO](https://github.com/IOExtend/PclIO) (source: ab4781e, 2026-12-10; © mahach666), patched, `third_party/PclIO` | MIT | Reading LGSX/LGS and other formats (LgsxReader.exe) |
| [Open3D](https://www.open3d.org/) 0.20.0 and its bundled libraries ([list](https://github.com/isl-org/Open3D/tree/v0.20.0/3rdparty)) | MIT and others | Meshing (Poisson), simplification, writing STL |
| [mp4-muxer](https://github.com/Vanilagy/mp4-muxer) 5.2.2 (© Vanilagy) | MIT | Writing MP4 video in the browser view |
| [pyfqmr](https://github.com/Kramer84/pyfqmr-Fast-quadric-Mesh-Reduction) (Fast Quadric Mesh Simplification, © Sven Forstmann) | MIT | Accuracy-preserving mesh simplification |
| [laspy](https://github.com/laspy/laspy) / lazrs | BSD-2 / MIT/Apache-2.0 | Reading and writing LAS/LAZ |
| [pye57](https://github.com/davidcaron/pye57) | MIT | Reading and writing E57 |
| [libE57Format](https://github.com/asmaloney/libE57Format) (part of pye57) | BSL-1.0 | E57 format |
| [Apache Xerces-C](https://xerces.apache.org/xerces-c/) 3.2 (part of pye57) | Apache-2.0 (NOTICE: `third_party/notices`) | XML processing for E57 |
| [PySide6 / Qt](https://www.qt.io/qt-for-python) 6.12.1 | LGPL-3.0 | User interface (separate, replaceable DLLs; source: download.qt.io) |
| [cryptography](https://github.com/pyca/cryptography) (with OpenSSL) | Apache-2.0 / BSD-3 (OpenSSL: Apache-2.0) | HTTPS certificates |
| NumPy, SciPy | BSD-3 | Numerical computing |
| [PotreeConverter](https://github.com/potree/PotreeConverter) 2.1.5 (© Markus Schütz) | BSD-2 | Creating the Potree web view |
| [Potree](https://github.com/potree/potree) 1.8.2 (© Markus Schütz) and its bundled JS libraries (three.js, jQuery, d3, OpenLayers …) | BSD-2 / MIT and others, see `libs` | Point cloud view in the browser |
| [LASzip](https://laszip.org/) 3.4.3 (with PotreeConverter, laszip.dll) | LGPL-2.1 | Reading LAS/LAZ in the converter; complete source: `third_party/LASzip`, in an installation `licenses\forraskod` |

PclIO is not affiliated with Leica Geosystems. Leica, Leica Geosystems and Cyclone are trademarks of their owners and are used
here only to identify the file format. The program contains no Leica code or binaries.

Qt modules that are available only under the GPL (such as Qt Virtual Keyboard) are not part of the program; the build checks this.
The installer places the full licence texts in the `licenses` subfolder of the installation folder.
