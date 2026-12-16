<img src="assets/icon.png" width="96" alt="">

# Point Cloud Hoster

**An open-source Windows application for cleaning, thinning, meshing, viewing and sharing laser-scanned point clouds.**

Point Cloud Hoster reads large point clouds (Leica LGSX, E57, LAS/LAZ and other common formats), removes noise and thins the cloud to the point spacing you choose. The result can be saved in a standard format, as an STL mesh, or as a self-contained 3D view that opens in a web browser. A built-in HTTPS server can share the views on your local network. All processing happens on your own computer; nothing is sent to the internet.

Free for private and commercial use under the [MIT License](LICENSE).

*Versions 1.x were called Pontfelhő Ritkító / Point Cloud Thinner.*

![The main window](assets/screenshot.png)

---

## Contents

- [Features](#features)
- [System requirements](#system-requirements)
- [Installation](#installation)
- [Usage](#usage)
- [Supported formats](#supported-formats)
- [Which output to use](#which-output-to-use)
- [Browser view and measurements](#browser-view-and-measurements)
- [Network server](#network-server)
- [Privacy and security](#privacy-and-security)
- [LGSX files](#lgsx-files)
- [Building from source](#building-from-source)
- [Contributing](#contributing)
- [Licence and disclaimer](#licence-and-disclaimer)

---

## Features

| Area | Description |
| --- | --- |
| **Import** | LGSX, LGS, E57, LAS/LAZ, PLY, PTS, PTX, PTG, RCS/RCP, PCD, XYZ/TXT/CSV. Colour and intensity are kept, and large geodetic coordinates stay precise. |
| **Density** | Measures the average point spacing (mm) and the surface density (points/m²). |
| **Cleaning** | Removes floating points (dust, traces of moving people and objects) and sparse, noisy areas. Can be undone. |
| **Thinning** | Grid-based thinning with an adjustable grid size. Original points are kept, not averaged, and the new spacing is measured. |
| **STL mesh** | Creates a mesh for a given tolerance (mm) and then checks whether 95% of the points are within it. |
| **3D view** | A self-contained browser view (Potree) with measuring tools, clipping, profiles and fly-through video. |
| **Network server** | Computers on the local network can open views and start processing on the server from a browser, protected by a password and HTTPS. |
| **Languages** | Complete English and Hungarian user interface. |

## System requirements

- Windows 10 or 11, 64-bit.
- Memory: roughly 50 bytes per point (100 million points ≈ 5 GB of RAM). The program warns you if a file is larger than the free memory.
- Google Chrome or Microsoft Edge for the 3D view and for recording video.
- A dedicated graphics card is recommended. On laptops the view also requests the high-performance GPU.

## Installation

1. Download the latest `PointCloudHoster-Setup-x.y.z.exe` from the [Releases](../../releases) page.
2. Run it and choose a language. This also sets the language of the program and of the views.
3. Administrator rights are not required. If you install as administrator, the installer also offers to create the firewall rule for the network server.

The installer is not code-signed, so Windows SmartScreen may show a warning.

**Upgrading from 1.x:** your settings are kept, and the old executable and shortcuts are removed. Because the name of the executable has changed, the firewall rule of the network server has to be created again, either in the installer (as administrator) or in the **Firewall / network…** window.

## Usage

1. **Load:** select a point cloud file and load it. The program reads the whole cloud and shows the number of points, the spacing and the density.
2. **Clean** (optional, before thinning, can be undone). There are two independent modes, and both work on the original cloud:
   - **Floating points:** deletes groups of points in the air that are not connected to the structure (walls, floor, ceiling). You can set the connection distance (default 10 cm) and the smallest group to keep (default 0.5% of the cloud).
   - **Sparse areas:** deletes points where the local density is below a given percentage of the typical density (default 10%). Areas far from the scanner and thin objects such as cables and pipes are naturally sparser, so start with a low threshold.
3. **Thin:** set the grid size with the slider or type it in mm. The program calculates how many points remain and the spacing actually achieved. You can preview the result in the browser without saving it.
4. **Save:** choose the format and the output file.
5. **STL mesh** (optional, separate tab): enter the permitted deviation in mm. The program sets the level of detail from this value and the measured density, estimates the time needed, and finally reports the number of triangles and the measured deviation. It can also move the model to the origin and scale it from metres to millimetres. Large clouds are processed in tiles.

> Self-test without a user interface: `PointCloudHoster.exe --selftest <input> <output folder>`. The result is written to `selftest.log`.

## Supported formats

| Format | Read | Write | Notes |
| --- | :---: | :---: | --- |
| LGSX, LGS (Leica) | ✔ | – | Experimental, see [LGSX files](#lgsx-files) |
| E57 | ✔ | ✔ | Recommended exchange format |
| LAS 1.4 / LAZ | ✔ | ✔ | |
| PLY | ✔ | ✔ | |
| PTS | ✔ | ✔ | |
| XYZ / TXT | ✔ | ✔ (XYZ) | |
| CSV | ✔ | ✔ | Written in mm, for importing points into Siemens NX |
| PTX, PTG, RCS/RCP, PCD | ✔ | – | |
| STL | – | ✔ | Mesh |
| Browser view (Potree) | ✔ (open) | ✔ | Self-contained folder that can be passed on |

## Which output to use

| Goal | Output | What to do |
| --- | --- | --- |
| **Leica TruView / Cyclone** | E57 → LGSX | Import the thinned E57 into Cyclone REGISTER 360 and publish it from there as LGSX. |
| **Siemens NX, surface** | STL | File › Import › STL. Turn on the m → mm conversion for a millimetre part. |
| **Siemens NX, points** | CSV (mm) | File › Import › Points from File. Every point becomes a separate object, so use no more than about 100,000 points. If you combine it with the STL, turn off moving the STL to the origin. |
| **Viewing, measuring, sharing** | Browser view | Start it with `Open view.bat` (`Megnyitas.bat` if the program runs in Hungarian). The folder can be copied as a whole or placed on an internal web server. |
| **Presentation video** | Browser view → Video | Screen recording or a key-point fly-through, H.264 MP4, up to 4K / 60 fps. |
| **Other software** (ReCap, CloudCompare, Cyclone 3DR …) | E57 / LAS / LAZ / PTS | Open the file directly. |

## Browser view and measurements

A view is a self-contained folder. Its small local web server can be reached only from the same computer (`127.0.0.1`), and it opens the browser with a separate profile. Views opened from the program always run with the installed viewer, never with an executable found in the view folder.

### Measuring tools

| Tool | Result |
| --- | --- |
| **Point** | X, Y and Z coordinates |
| **Distance** | 3D distance, its horizontal and vertical components, and the slope in degrees and percent |
| **Polyline** | Total length and segment lengths |
| **Height** | Height difference between two points |
| **Angle** | Angle at the middle point (the vertex), the supplementary angle and the length of the sides |
| **Area** | **3D** surface of a net stretched between the selected points, on horizontal, vertical and inclined surfaces, plus its horizontal projection. If the points are not in one plane, the largest deviation from the plane is also shown. |
| **Volume** | Volume and dimensions of a measuring box |
| **Height profile** | Section along any line, in a separate window |

The **Measurements** panel lists every value and lets you copy or delete it with one click. Step-by-step hints guide you while measuring, and **Esc** cancels the measurement.

**About area measurement:** on a flat surface, at any inclination, the result is the exact area of the selected polygon. On a curved surface the program stretches an elastic net over the points and reports the area of that net, which is drawn semi-transparently in the view. If you measure around a corner, the net cuts across it, so measure the two walls separately.

### Other tools

- **Clipping:** box and polygon, with selectable clipping modes.
- **Navigation:** orbit, fly, pan, zoom to extent, standard views, perspective or orthographic projection. The flying speed can be set on the toolbar or with the + and − keys.
- **Display:** point budget, point size, near clipping, colouring (RGB, intensity, height, single colour), background, eye-dome lighting, field of view and point quality.
- **Video:** screen recording or a key-point fly-through rendered frame by frame. Native resolution, Full HD, QHD or 4K, 30 or 60 fps, 25–160 Mbps. If the hardware encoder fails, the program continues with software encoding.

## Network server

The program can serve views to the local network. Set the port, the password and the shared folder on the network server card, then start the server.

- Clients sign in with the password in a browser (`https://<server-ip>:<port>/`). They can open the views in the folder and start processing of the point clouds **on the server**: cleaning, thinning, creating views, and export to E57, LAS, LAZ, PTS or PLY. Processing never overwrites existing files.
- The server runs as a separate, supervised process and is restarted if it stops. Every job runs in its own process.
- When you close the window, the program moves to the notification area and the server keeps running. Stop it with the stop button or from the menu of the tray icon. The server can also start automatically with the program.
- **Firewall / network…** shows exactly which inbound rule will be created in Windows Defender Firewall, and you can edit the `netsh` commands before approving them. You can also choose the network interface to listen on. On computers managed by group policy (GPO/Intune), pass the commands on to your IT department.
- **HTTPS…** connections are encrypted by default (TLS 1.2/1.3), and `http://` addresses are redirected. There are two modes:
  - **Local certificate authority** (default): the program creates a local CA that has to be installed once on each client. The download and instructions are at `http://<server>:<port>/tanusitvany`, and the fingerprint can be checked in the HTTPS window. The CA can issue certificates only for the server's name, its own subnet and the local computer. The server certificate is renewed automatically when the IP address changes or before it expires.
  - **Company certificate:** a PEM certificate (with its chain) and a key without a password.

### Running next to other services

The program is designed not to disturb other services on the same computer:

- **Ports:** before starting, it reads the Windows TCP table and refuses any port another program is listening on, on any address. It names that program and suggests a free port. It never connects to the other service and never takes over its port, including on automatic start.
- **Processes:** it stops only processes it started itself, identified by process ID and creation time.
- **Resources:** the program, the server and its jobs run at below-normal priority. A server job has a memory limit that leaves at least 15% of RAM (minimum 2 GB) free when it starts, and large temporary and view files are written only if a disk reserve remains. A job that exceeds its limit stops with an error.
- **Firewall:** each port has its own rule, and the firewall window refuses a rule name that belongs to another program.
- **Installer:** it does not request a restart and closes only this program's own executables.

Loading a very large cloud in the desktop window has no hard memory limit; the program asks for confirmation if it would leave too little memory. On a production server, process large files as server jobs, or thin them on another computer.

The server is designed for a closed, trusted local network. **Do not expose it directly to the internet.**

## Privacy and security

- The program and the views **send no data to the internet**.
- The server password is stored as a salted PBKDF2-SHA256 hash. Session cookies are HttpOnly, Secure and SameSite=Strict, the origin of requests is checked, and repeated failed sign-ins are slowed down.
- Files outside the shared folder cannot be accessed, and the size of requests is limited.
- The server log contains IP addresses. These can be personal data, and the operator of the server is responsible for handling them.

If you find a security problem, please do not include exploit details in a public issue. Open an issue that only asks for a contact, and the details can be agreed on from there.

## LGSX files

**LGSX files can be written only with Leica's own licensed LGSx SDK**, which is available only to Leica's partners. The program therefore does not save LGSX. The recommended route is:

> Save as **E57** → import into Cyclone REGISTER 360 → publish as **LGSX**.

LGSX is read with a patched, bundled copy of the independent, MIT-licensed [PclIO](https://github.com/IOExtend/PclIO) library (`third_party/PclIO`, see [PATCHES.md](third_party/PclIO/PATCHES.md)). This reader is experimental. If a file cannot be read, the program shows the error; in that case export the cloud from Cyclone as E57.

## Building from source

**Requirements:** Python 3.12, .NET 8 SDK, Inno Setup 6, and the GitHub CLI (`gh`), which downloads Potree on the first build.

```powershell
.\build.ps1
```

The build script:

1. creates the Python environment (`.venv`) and installs the dependencies;
2. compiles the .NET helpers (LgsxReader, PontfelhoNezo) and downloads PotreeConverter and Potree from their official releases;
3. assembles the viewer page;
4. creates the PyInstaller package;
5. collects the licences and notices;
6. creates the installer: `dist\PointCloudHoster-Setup-<version>.exe`.

During development, start the program with `python main.py`. The default language is Hungarian; set the environment variable `PR_LANG=en` for English.

### Project structure

| Path | Contents |
| --- | --- |
| `pontfelho_ritkito/core.py` | Import, density estimation, cleaning, thinning, export, STL, creating views |
| `pontfelho_ritkito/gui.py` | PySide6 user interface |
| `pontfelho_ritkito/server.py`, `tls.py`, `firewall.py` | Network server, HTTPS and certificates, firewall setup |
| `pontfelho_ritkito/i18n.py`, `i18n_en.py` | Translation (the Hungarian text is the key) |
| `pontfelho_ritkito/web/` | Pages of the network portal |
| `lgsx_reader/` | .NET 8 helper that reads LGSX/LGS (PclIO) |
| `viewer_server/` | PontfelhoNezo.exe, the local .NET web server of the view |
| `viewer_template/` | The viewer page: `index.html`, `ui/` (toolbar, measurements, 3D area, translation), `video/` |
| `installer/` | Inno Setup script and licence collector |
| `third_party/` | Bundled third-party sources and notices |

The project started in Hungarian, so the code comments and some internal names (such as the `pontfelho_ritkito` package) are Hungarian.

## Contributing

Bug reports and pull requests are welcome. Please describe the input format, the steps and the error message in issues, and **do not upload confidential scans**. New user-interface texts need both a Hungarian and an English version. Contributions are accepted under the MIT License.

## Licence and disclaimer

Point Cloud Hoster is released under the [MIT License](LICENSE). Copyright © 2026 HuszarosMark.

Third-party components are subject to their own licences; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and the `licenses` subfolder of the installation folder.

The software is provided "as is", without warranty of any kind, and to the fullest extent permitted by law the authors accept no liability for its use. It is **not a certified measuring instrument**: measurement and processing results are for information only and must be verified independently before they are relied upon.

Leica, Cyclone and TruView are trademarks of Leica Geosystems AG; Siemens and NX are trademarks of Siemens AG or their affiliates. The names are used only to identify file formats and compatibility. This project is not affiliated with these companies and contains no Leica code.
