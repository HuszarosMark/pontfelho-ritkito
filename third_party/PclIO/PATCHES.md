# Changes compared with the original PclIO

Source: https://github.com/IOExtend/PclIO, commit `ab4781e` (2026-12-10), folder `src/PclIO`. Licence: MIT (see LICENSE).

1. **Text header before the first point block** (`Formats/Leica/LgsxDocument.cs`, `SkipToBlockMagic`).
   In LGSX files written by Cyclone 2026.1.x, a text header precedes the first `APRN` point block
   (`This archive was created by myVR::mMapArchive ...`). The original reader looked for the block at the position of
   the header and therefore stopped after 0 blocks ("the point data ends after 0 blocks"). The fix scans ahead by at
   most 64 KiB to find the first `APRN` marker.
2. **Build:** `net8.0` target only, without the packaging settings (`../Directory.Build.props`).
