"""A fő exe verzióinformációja (Tulajdonságok › Részletek) a PyInstallerhez: build/version_info.txt."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ver = re.search(r'"([\d.]+)"', (ROOT / "pontfelho_ritkito" / "__init__.py").read_text(encoding="utf-8")).group(1)
nums = tuple((list(map(int, ver.split("."))) + [0, 0, 0, 0])[:4])
strings = {"CompanyName": "HuszarosMark", "FileDescription": "Point Cloud Hoster", "FileVersion": ver,
           "InternalName": "PointCloudHoster", "LegalCopyright": "Copyright © 2026 HuszarosMark",
           "OriginalFilename": "PointCloudHoster.exe", "ProductName": "Point Cloud Hoster", "ProductVersion": ver}
items = ", ".join(f"StringStruct({k!r}, {v!r})" for k, v in strings.items())
(ROOT / "build").mkdir(exist_ok=True)
(ROOT / "build" / "version_info.txt").write_text(
    f"VSVersionInfo(ffi=FixedFileInfo(filevers={nums}, prodvers={nums}, mask=0x3f, flags=0x0, OS=0x40004, "
    f"fileType=0x1, subtype=0x0, date=(0, 0)),\n"
    f"  kids=[StringFileInfo([StringTable('040904B0', [{items}])]),\n"
    f"        VarFileInfo([VarStruct('Translation', [1033, 1200])])])\n", encoding="utf-8")
