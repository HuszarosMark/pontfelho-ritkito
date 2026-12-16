"""Pontfelhő beolvasás, sűrűségbecslés, ritkítás és exportálás."""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

import numpy as np
from . import winsafe
from .i18n import tr, fmt_n, LANG

# A nehéz modulokat a fő szálon, induláskor töltjük be (szálbeli import a PySide-dal ütközhet).
import laspy
import open3d as o3d
import pye57
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ProgressCb = Optional[Callable[[float, str], None]]

# Formátumok, amelyeket a beépített LgsxReader (PclIO) olvas
HELPER_EXTS = {".lgsx", ".lgs", ".pts", ".ptx", ".ptg", ".rcs", ".rcp", ".fls", ".pcd", ".xyz", ".txt", ".csv", ".asc"}
INPUT_FILTER = (
    tr("Pontfelhők (*.lgsx *.lgs *.e57 *.las *.laz *.ply *.pts *.ptx *.ptg *.rcs *.rcp *.pcd *.xyz *.txt *.csv);;"
    "Leica LGSX (*.lgsx *.lgs);;E57 (*.e57);;LAS/LAZ (*.las *.laz);;Minden fájl (*.*)")
)
OUTPUT_FORMATS = {
    "E57 (*.e57)": ".e57",
    "LAS 1.4 (*.las)": ".las",
    "LAZ (*.laz)": ".laz",
    "PTS (*.pts)": ".pts",
    "PLY (*.ply)": ".ply",
    "XYZ (*.xyz)": ".xyz",
    tr("CSV – pontok, mm (*.csv)"): ".csv",
    tr("Webes nézet (mappa)"): "",
}

NX_CSV_WARN = 100_000  # ennél több pont az NX-ben már nagyon lassú (minden pont külön objektum)


def _creationflags() -> int:
    return subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0


def helper_exe() -> Path:
    """A LgsxReader.exe helye (telepített programban és fejlesztéskor is)."""
    candidates = []
    if hasattr(sys, "_MEIPASS"):
        candidates.append(Path(sys._MEIPASS) / "lgsx_reader" / "LgsxReader.exe")
    exe_dir = Path(sys.executable).parent
    candidates.append(exe_dir / "lgsx_reader" / "LgsxReader.exe")
    root = Path(__file__).resolve().parent.parent
    candidates.append(root / "build" / "lgsx_reader" / "LgsxReader.exe")
    for c in candidates:
        if c.exists():
            return c
    raise FileNotFoundError(tr("Nem található a LgsxReader.exe segédprogram (LGSX olvasó)."))


@dataclass
class CloudInfo:
    path: str
    fmt: str
    point_count: int
    bounds: Optional[tuple] = None
    has_colors: bool = False
    has_intensity: bool = False
    warnings: list = field(default_factory=list)


@dataclass
class PointCloud:
    xyz: np.ndarray                      # (N,3) float64
    rgb: Optional[np.ndarray] = None     # (N,3) uint8
    intensity: Optional[np.ndarray] = None  # (N,) float32, 0..1

    def __len__(self) -> int:
        return int(self.xyz.shape[0])

    def subset(self, idx: np.ndarray) -> "PointCloud":
        return PointCloud(
            self.xyz[idx],
            None if self.rgb is None else self.rgb[idx],
            None if self.intensity is None else self.intensity[idx],
        )


# --------------------------------------------------------------------------- info

def read_info(path: str) -> CloudInfo:
    ext = Path(path).suffix.lower()
    if ext in (".las", ".laz"):
        with laspy.open(path) as f:
            h = f.header
            dims = set(h.point_format.dimension_names)
            return CloudInfo(path, f"LAS {h.version}", int(h.point_count),
                             (*h.mins, *h.maxs), "red" in dims, "intensity" in dims)
    if ext == ".e57":
        e = pye57.E57(path)
        n, mins, maxs, col, inten = 0, [], [], False, False
        for i in range(e.scan_count):
            sh = e.get_header(i)
            n += sh.point_count
            fields = set(sh.point_fields)
            col |= "colorRed" in fields
            inten |= "intensity" in fields
        return CloudInfo(path, f"E57 ({e.scan_count} scan)", n, None, col, inten)
    if ext == ".ply":
        pc = o3d.io.read_point_cloud(path)
        b = pc.get_axis_aligned_bounding_box()
        return CloudInfo(path, "PLY", len(pc.points), (*b.min_bound, *b.max_bound), pc.has_colors(), False)
    # LGSX és a többi: segédprogram
    out = subprocess.run([str(helper_exe()), "info", path], capture_output=True, text=True,
                         encoding="utf-8", creationflags=_creationflags())
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or tr("LgsxReader hiba ({0})").format(out.returncode))
    d = json.loads(out.stdout)
    return CloudInfo(path, d["kind"], int(d["pointCount"]),
                     tuple(d["bounds"]) if d.get("bounds") else None,
                     d["hasColors"], d["hasIntensities"], d.get("warnings", []))


# --------------------------------------------------------------------------- load

def _norm_intensity(i: Optional[np.ndarray]) -> Optional[np.ndarray]:
    if i is None or len(i) == 0:
        return None
    i = i.astype(np.float32)
    lo, hi = float(np.min(i)), float(np.max(i))
    if hi <= lo:
        return None if hi == 0 else np.ones_like(i)
    if lo >= 0 and hi <= 1.0:
        return i
    return (i - lo) / (hi - lo)


def load_cloud(path: str, step: int = 1, progress: ProgressCb = None) -> PointCloud:
    ext = Path(path).suffix.lower()
    step = max(1, int(step))
    p = progress or (lambda f, m: None)
    p(0.0, tr("Beolvasás…"))

    if ext in (".las", ".laz"):
        las = laspy.read(path)
        xyz = np.vstack([las.x, las.y, las.z]).T[::step].astype(np.float64)
        dims = set(las.point_format.dimension_names)
        rgb = None
        if "red" in dims:
            c = np.vstack([las.red, las.green, las.blue]).T[::step]
            rgb = (c >> 8).astype(np.uint8) if c.max() > 255 else c.astype(np.uint8)
        inten = _norm_intensity(np.asarray(las.intensity)[::step]) if "intensity" in dims else None
        pc = PointCloud(xyz, rgb, inten)

    elif ext == ".e57":
        e = pye57.E57(path)
        xs, cs, ins = [], [], []
        for i in range(e.scan_count):
            p(i / max(1, e.scan_count), f"E57 scan {i + 1}/{e.scan_count}")
            d = e.read_scan(i, colors=True, intensity=True, transform=True, ignore_missing_fields=True)
            xs.append(np.vstack([d["cartesianX"], d["cartesianY"], d["cartesianZ"]]).T[::step])
            if "colorRed" in d and d["colorRed"] is not None and len(d["colorRed"]):
                cs.append(np.vstack([d["colorRed"], d["colorGreen"], d["colorBlue"]]).T[::step])
            if "intensity" in d and d["intensity"] is not None and len(d["intensity"]):
                ins.append(np.asarray(d["intensity"])[::step])
        xyz = np.concatenate(xs).astype(np.float64)
        rgb = None
        if cs and len(cs) == len(xs):
            c = np.concatenate(cs)
            rgb = (c / 257).astype(np.uint8) if c.max() > 255 else c.astype(np.uint8)
        inten = _norm_intensity(np.concatenate(ins)) if ins and len(ins) == len(xs) else None
        pc = PointCloud(xyz, rgb, inten)

    elif ext == ".ply":
        o = o3d.io.read_point_cloud(path)
        xyz = np.asarray(o.points)[::step].astype(np.float64)
        rgb = (np.asarray(o.colors)[::step] * 255).round().astype(np.uint8) if o.has_colors() else None
        pc = PointCloud(xyz, rgb, None)

    else:
        pc = _load_via_helper(path, step, p)

    if len(pc) == 0:
        raise RuntimeError(tr("A fájlból egyetlen pontot sem sikerült beolvasni."))
    finite = np.isfinite(pc.xyz).all(axis=1)
    if not finite.all():
        pc = pc.subset(finite)
    p(1.0, tr("Beolvasva: {0} pont").format(fmt_n(len(pc))))
    return pc


def _load_via_helper(path: str, step: int, p) -> PointCloud:
    winsafe.check_disk(tempfile.gettempdir(), os.path.getsize(path) * 4)     # kibontott köztes fájl
    fd, tmp = tempfile.mkstemp(suffix=".pclb")
    os.close(fd)
    try:
        proc = subprocess.Popen([str(helper_exe()), "dump", path, tmp, "--step", str(step)],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                encoding="utf-8", creationflags=_creationflags())
        err_lines: list = []
        t_err = threading.Thread(target=lambda: err_lines.extend(proc.stderr), daemon=True)
        t_err.start()  # a hibakimenetet párhuzamosan olvassuk, hogy ne teljen be a puffer
        for line in proc.stdout:
            parts = line.split()
            if parts and parts[0] == "PROGRESS":
                done, total = int(parts[1]), max(1, int(parts[2]))
                p(min(0.9, done / total * 0.9), tr('LGSX dekódolás: {0} pont').format(fmt_n(done)))
        rc = proc.wait()
        t_err.join(5)
        err = "".join(err_lines).strip()
        if rc != 0:
            raise RuntimeError(err or tr("LgsxReader hiba"))
        with open(tmp, "rb") as f:
            if f.read(4) != b"PCLB":
                raise RuntimeError(tr("Hibás köztes fájl"))
            f.read(4)
            flags = f.read(1)[0]
            n = int(np.frombuffer(f.read(8), "<i8")[0])
        if n == 0:
            raise RuntimeError(tr("A fájlból egyetlen pontot sem sikerült beolvasni.\n") + err)
        p(0.92, tr("Pontok átvétele…"))
        dt = np.dtype([("x", "<f8"), ("y", "<f8"), ("z", "<f8"),
                       ("r", "u1"), ("g", "u1"), ("b", "u1"), ("i", "<f4")])
        rec = np.memmap(tmp, dtype=dt, mode="r", offset=17, shape=(n,))  # nem duplikálja a memóriát
        xyz = np.empty((n, 3), np.float64)
        xyz[:, 0], xyz[:, 1], xyz[:, 2] = rec["x"], rec["y"], rec["z"]
        rgb = None
        if flags & 1:
            rgb = np.empty((n, 3), np.uint8)
            rgb[:, 0], rgb[:, 1], rgb[:, 2] = rec["r"], rec["g"], rec["b"]
        inten = _norm_intensity(np.array(rec["i"])) if flags & 2 else None
        del rec
        return PointCloud(xyz, rgb, inten)
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


# --------------------------------------------------------------------------- sűrűség

def estimate_spacing(xyz: np.ndarray, samples: int = 24, seed: int = 0) -> float:
    """Medián legközelebbi-szomszéd távolság (méterben, a fájl egységében).

    Véletlen helyeken kis kockákat vág ki a teljes felhőből, és azokban méri a
    szomszédos pontok távolságát, így nagy felhőn is gyors és nem torzít.
    """
    n = len(xyz)
    if n < 3:
        return 0.0
    rng = np.random.default_rng(seed)
    if n <= 400_000:
        t = cKDTree(xyz)
        q = xyz[rng.choice(n, min(n, 20_000), replace=False)]
        d, _ = t.query(q, k=2)
        return float(np.median(d[:, 1]))

    # Durva becslés egy véletlen részhalmazból: felületi eloszlásnál a pontköz ~ 1/sqrt(pontszám)
    k = 200_000
    sub = xyz[rng.choice(n, k, replace=False)]
    d_sub, _ = cKDTree(sub).query(sub[:20_000], k=2)
    s0 = max(float(np.median(d_sub[:, 1])) * np.sqrt(k / n), 1e-9)

    x = np.ascontiguousarray(xyz[:, 0])
    dists = []
    seeds = xyz[rng.choice(n, samples, replace=False)]

    def crop(c, h):
        cand = np.flatnonzero(np.abs(x - c[0]) <= h)          # 1D előszűrés: gyors nagy felhőn is
        q = xyz[cand]
        return q[np.all(np.abs(q - c) <= h, axis=1)]

    for c in seeds:
        h = s0 * 60
        for _ in range(6):
            pts = crop(c, h)
            if len(pts) < 500:
                h *= 2
            elif len(pts) > 80_000:
                h /= 2
            else:
                break
        if len(pts) < 10:
            continue
        inner = np.all(np.abs(pts - c) <= h * 0.6, axis=1)
        if inner.sum() < 5:
            continue
        t = cKDTree(pts)
        d, _ = t.query(pts[inner], k=2)
        dists.append(d[:, 1])
    if not dists:
        return float(s0)
    return float(np.median(np.concatenate(dists)))


# --------------------------------------------------------------------------- ritkítás

def voxel_downsample(pc: PointCloud, voxel: float) -> PointCloud:
    """Egy pont marad minden `voxel` élhosszú kockában (az eredeti pont, átlagolás nélkül)."""
    if voxel <= 0 or len(pc) == 0:
        return pc
    mn = pc.xyz.min(axis=0)
    mx = pc.xyz.max(axis=0)
    dims = np.floor((mx - mn) / voxel).astype(np.int64) + 1
    if float(dims[0]) * float(dims[1]) * float(dims[2]) < 9e18:
        # oszloponként építjük a voxelkulcsot, hogy kevés ideiglenes memória kelljen
        key = np.floor((pc.xyz[:, 2] - mn[2]) / voxel).astype(np.int64)
        for ax in (1, 0):
            key *= dims[ax]
            key += np.floor((pc.xyz[:, ax] - mn[ax]) / voxel).astype(np.int64)
        _, first = np.unique(key, return_index=True)
        del key
    else:
        idx = np.floor((pc.xyz - mn) / voxel).astype(np.int64)
        _, first = np.unique(idx, axis=0, return_index=True)
    first.sort()
    return pc.subset(first)


# --------------------------------------------------------------------------- tisztítás

def default_clean_params(n_points: int, spacing: float) -> tuple[float, int]:
    """Javasolt kapcsolódási távolság (m) és legkisebb megtartott csoport (pont)."""
    # 10 cm: a ritkán mintázott vékony elemek (kábel, cső) sem szakadnak le, a lebegő zaj mégis elkülönül
    link = max(0.10, 6.0 * spacing)
    # a szerkezethez nem kapcsolódó részből csak a nagy (a teljes felhő ≥ 0,5%-a) marad meg
    min_pts = int(max(1000, n_points * 0.005))
    return round(link, 3), min_pts


def find_floating(xyz: np.ndarray, link: float, min_pts: int, progress: ProgressCb = None):
    """Lebegő pontok keresése: a falhoz, plafonhoz, padlóhoz nem kapcsolódó kis pontcsoportok.

    A teret `link` élhosszú kockákra osztja. Két foglalt kocka összetartozik, ha érintkezik (oldallal,
    éllel vagy csúccsal), így az egymástól `link`-nél közelebbi pontok egy csoportba kerülnek. A szerkezet
    (falak, födém, padló és minden, ami hozzájuk ér) egy nagy összefüggő csoport; a `min_pts`-nél kevesebb
    pontból álló, sehová nem kapcsolódó csoportok a lebegő pontok.

    Visszaad: (megtartandó maszk, statisztika dict).
    """
    p = progress or (lambda f, m: None)
    n = len(xyz)
    if n == 0 or link <= 0:
        return np.ones(n, bool), {"removed": 0, "groups": 0, "removed_groups": 0, "largest": n}
    mn = xyz.min(axis=0)
    dims = (np.floor((xyz.max(axis=0) - mn) / link).astype(np.int64) + 3)   # +1 szegély mindkét oldalon
    if float(dims[0]) * float(dims[1]) * float(dims[2]) >= 9e18:
        raise ValueError(tr("Túl kicsi kapcsolódási távolság ehhez a kiterjedéshez."))

    p(0.05, tr("Tisztítás: rácskockák kiosztása…"))
    key = np.floor((xyz[:, 0] - mn[0]) / link).astype(np.int64) + 1
    for ax in (1, 2):
        key *= dims[ax]
        key += np.floor((xyz[:, ax] - mn[ax]) / link).astype(np.int64) + 1
    p(0.15, tr("Tisztítás: foglalt kockák rendezése…"))
    vox, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    del key
    inv = inv.astype(np.int32 if len(vox) < 2**31 else np.int64, copy=False)
    m = len(vox)

    # a 26 szomszédból elég a 13 "előre" irány: minden kapcsolatot egyszer találunk meg
    offs = [(dx, dy, dz) for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1)
            if (dx, dy, dz) > (0, 0, 0)]
    stride = np.array([dims[1] * dims[2], dims[2], 1], dtype=np.int64)
    lab = np.arange(m, dtype=np.int64)
    for k, o in enumerate(offs):
        p(0.25 + 0.6 * k / len(offs), tr('Tisztítás: összefüggő részek keresése ({0}/{1})…').format(k + 1, len(offs)))
        nb = vox + int(np.dot(o, stride))           # a szegély miatt nem csordul át a rács szélén
        j = np.searchsorted(vox, nb)
        j[j == m] = 0
        hit = np.flatnonzero(vox[j] == nb)
        if not len(hit):
            continue
        a, b = lab[hit], lab[j[hit]]
        diff = a != b
        if not diff.any():
            continue
        a, b = a[diff], b[diff]
        # csak az aktuális csoportcímkék között egyesítünk → kevés él, kevés memória
        g = coo_matrix((np.ones(len(a), np.int8), (a, b)), shape=(m, m)).tocsr()
        _, comp = connected_components(g, directed=False)
        lab = comp[lab]
        del g, a, b, nb, j, hit
    p(0.9, tr("Tisztítás: csoportok mérete…"))
    _, lab = np.unique(lab, return_inverse=True)
    size = np.bincount(lab, weights=cnt).astype(np.int64)
    keep_group = size >= max(1, int(min_pts))
    keep_group[np.argmax(size)] = True              # a legnagyobb rész (a szerkezet) mindig marad
    keep = keep_group[lab][inv]
    removed = int(n - keep.sum())
    return keep, {"removed": removed, "groups": int(len(size)),
                  "removed_groups": int((~keep_group).sum()), "largest": int(size.max())}


SPARSE_TARGET = 200   # ennyi pont legyen egy átlagos pont környezetében (stabil sűrűségbecslés)


def default_sparse_params(spacing: float) -> tuple[float, float]:
    """Javasolt környezetméret (0 = automatikus) és küszöb (a jellemző sűrűség hányada)."""
    return 0.0, 0.10


def _local_counts(xyz: np.ndarray, cell: float, p=None, lo=0.0, hi=1.0):
    """Pontonként: hány pont van a pont körüli 3×3×3 rácskockában. Visszaad: (kockánkénti érték,
    pont→kocka index, kockánkénti pontszám)."""
    p = p or (lambda f, m: None)
    mn = xyz.min(axis=0)
    dims = (np.floor((xyz.max(axis=0) - mn) / cell).astype(np.int64) + 3)
    if float(dims[0]) * float(dims[1]) * float(dims[2]) >= 9e18:
        raise ValueError(tr("Túl kicsi környezetméret ehhez a kiterjedéshez."))
    key = np.floor((xyz[:, 0] - mn[0]) / cell).astype(np.int64) + 1
    for ax in (1, 2):
        key *= dims[ax]
        key += np.floor((xyz[:, ax] - mn[ax]) / cell).astype(np.int64) + 1
    p(lo + 0.1 * (hi - lo), tr("Ritka területek: foglalt kockák rendezése…"))
    vox, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    del key
    inv = inv.astype(np.int32 if len(vox) < 2**31 else np.int64, copy=False)
    m = len(vox)
    stride = np.array([dims[1] * dims[2], dims[2], 1], dtype=np.int64)
    local = np.zeros(m, np.int64)
    offs = [(dx, dy, dz) for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1)]
    for k, o in enumerate(offs):
        p(lo + (0.2 + 0.8 * k / len(offs)) * (hi - lo), tr('Ritka területek: helyi sűrűség ({0}/{1})…').format(k + 1, len(offs)))
        nb = vox + int(np.dot(o, stride))
        j = np.searchsorted(vox, nb)
        j[j == m] = 0
        hit = vox[j] == nb
        local[hit] += cnt[j[hit]]
    return local, inv, cnt


def _weighted_median(local, cnt) -> int:
    order = np.argsort(local)
    cum = np.cumsum(cnt[order])
    return int(local[order[min(len(order) - 1, np.searchsorted(cum, cum[-1] / 2))]])


def auto_sparse_cell(xyz: np.ndarray, seed: int = 0) -> float:
    """Olyan kockaméret, amellyel egy átlagos pont környezetében kb. SPARSE_TARGET pont van."""
    n = len(xyz)
    rng = np.random.default_rng(seed)
    sub = xyz if n <= 2_000_000 else xyz[rng.choice(n, 2_000_000, replace=False)]
    scale = n / len(sub)                 # a részminta pontszámát a teljesre vetítjük
    ext = float(np.max(sub.max(axis=0) - sub.min(axis=0)))
    cell = max(ext / 500.0, 0.005)
    for _ in range(4):
        local, _, cnt = _local_counts(sub, cell)
        med = _weighted_median(local, cnt) * scale
        f = np.sqrt(SPARSE_TARGET / max(med, 1.0))     # felületen a darabszám ~ méret²
        cell = float(np.clip(cell * np.clip(f, 0.25, 4.0), 0.005, 2.0))
        if 0.8 < f < 1.25:
            break
    return cell


def find_sparse(xyz: np.ndarray, cell: float, frac: float, progress: ProgressCb = None):
    """Ritka területek keresése: ahol a helyi pontsűrűség a jellemző sűrűség `frac`-szorosánál kisebb.

    A helyi sűrűség: hány pont van a pont körüli 3×3×3 kockában (`cell` élhosszú kockák, tehát kb.
    3·cell oldalú környezet; cell ≤ 0 esetén automatikus). A jellemző sűrűség ennek a mediánja.
    Visszaad: (megtartandó maszk, statisztika dict).
    """
    p = progress or (lambda f, m: None)
    n = len(xyz)
    if n == 0 or frac <= 0:
        return np.ones(n, bool), {"removed": 0, "median": 0, "limit": 0, "cell": cell}
    if cell <= 0:
        p(0.02, tr("Ritka területek: környezetméret megválasztása…"))
        cell = auto_sparse_cell(xyz)
    local, inv, cnt = _local_counts(xyz, cell, p, 0.1, 0.9)
    p(0.92, tr("Ritka területek: küszöb…"))
    median = _weighted_median(local, cnt)
    limit = frac * median
    keep = (local >= limit)[inv]
    return keep, {"removed": int(n - keep.sum()), "median": median, "limit": float(limit), "cell": float(cell)}


def clean_cloud(pc: PointCloud, floating: Optional[tuple] = None, sparse: Optional[tuple] = None,
                progress: ProgressCb = None):
    """Tisztítás: ritka területek (cell, frac) és lebegő pontok (link, min_pts) törlése.

    Mindkét szűrés az eredeti felhőn dönt, és a végén a két törlés uniója kerül ki. Így a ritkaság-szűrés
    által elvékonyított kábel miatt a rajta lógó lámpa nem válik "lebegővé" (nincs láncreakció)."""
    p = progress or (lambda f, m: None)
    st = {"sparse": 0, "floating": 0, "removed_groups": 0, "median": 0, "cell": 0.0}
    keep = np.ones(len(pc), bool)
    if sparse:
        k1, s1 = find_sparse(pc.xyz, sparse[0], sparse[1], lambda f, m: p(f * (0.5 if floating else 1.0), m))
        st["sparse"], st["median"], st["cell"] = s1["removed"], s1["median"], s1["cell"]
        keep &= k1
    if floating:
        k2, s2 = find_floating(pc.xyz, floating[0], floating[1],
                               lambda f, m: p((0.5 + 0.5 * f) if sparse else f, m))
        st["removed_groups"] = s2["removed_groups"]
        st["floating"] = int((~k2 & keep).sum())        # amit a ritkaság-szűrés még nem vitt
        keep &= k2
    st["removed"] = int(len(pc) - keep.sum())
    return (pc if st["removed"] == 0 else pc.subset(np.flatnonzero(keep))), st


def remove_floating(pc: PointCloud, link: float, min_pts: int, progress: ProgressCb = None):
    keep, st = find_floating(pc.xyz, link, min_pts, progress)
    return (pc if st["removed"] == 0 else pc.subset(np.flatnonzero(keep))), st


# --------------------------------------------------------------------------- export

def export_cloud(pc: PointCloud, path: str, progress: ProgressCb = None) -> None:
    ext = Path(path).suffix.lower()
    p = progress or (lambda f, m: None)
    p(0.1, tr('Mentés: {0}').format(Path(path).name))
    tmp = path + ".tmp" + ext
    if ext in (".las", ".laz"):
        fmt = 7 if pc.rgb is not None else 6
        hdr = laspy.LasHeader(point_format=fmt, version="1.4")
        hdr.offsets = pc.xyz.min(axis=0)
        hdr.scales = np.array([0.0001, 0.0001, 0.0001])
        las = laspy.LasData(hdr)
        las.x, las.y, las.z = pc.xyz[:, 0], pc.xyz[:, 1], pc.xyz[:, 2]
        if pc.intensity is not None:
            las.intensity = (pc.intensity * 65535).round().astype(np.uint16)
        if pc.rgb is not None:
            c = pc.rgb.astype(np.uint16) * 257
            las.red, las.green, las.blue = c[:, 0], c[:, 1], c[:, 2]
        las.write(tmp)
    elif ext == ".e57":
        # Nagy (geodéziai) koordináták pontosságáért helyi koordinátákat írunk,
        # az eltolás a scan pozíciójába (pose) kerül – az olvasók visszaalkalmazzák.
        origin = np.floor(pc.xyz.mean(axis=0))
        loc = pc.xyz - origin
        data = {"cartesianX": loc[:, 0], "cartesianY": loc[:, 1], "cartesianZ": loc[:, 2]}
        if pc.intensity is not None:
            data["intensity"] = pc.intensity.astype(np.float64)
        if pc.rgb is not None:
            data["colorRed"] = pc.rgb[:, 0].astype(np.uint8)
            data["colorGreen"] = pc.rgb[:, 1].astype(np.uint8)
            data["colorBlue"] = pc.rgb[:, 2].astype(np.uint8)
        e = pye57.E57(tmp, mode="w")
        e.write_scan_raw(data, name=Path(path).stem,
                         rotation=np.array([1.0, 0.0, 0.0, 0.0]), translation=origin)
        e.close()
    elif ext == ".ply":
        _write_ply(pc, tmp)
    elif ext in (".pts", ".xyz"):
        _write_text(pc, tmp, pts=(ext == ".pts"))
    elif ext == ".csv":
        _write_nx_csv(pc, tmp)
    else:
        raise ValueError(tr('Nem támogatott kimeneti formátum: {0}').format(ext))
    os.replace(tmp, path)
    p(1.0, tr("Mentve: {0}").format(path))


def _write_ply(pc: PointCloud, path: str) -> None:
    n = len(pc)
    fields = [("x", "<f8"), ("y", "<f8"), ("z", "<f8")]
    props = ["property double x", "property double y", "property double z"]
    if pc.rgb is not None:
        fields += [("red", "u1"), ("green", "u1"), ("blue", "u1")]
        props += ["property uchar red", "property uchar green", "property uchar blue"]
    if pc.intensity is not None:
        fields += [("intensity", "<f4")]
        props += ["property float intensity"]
    arr = np.empty(n, dtype=fields)
    arr["x"], arr["y"], arr["z"] = pc.xyz[:, 0], pc.xyz[:, 1], pc.xyz[:, 2]
    if pc.rgb is not None:
        arr["red"], arr["green"], arr["blue"] = pc.rgb[:, 0], pc.rgb[:, 1], pc.rgb[:, 2]
    if pc.intensity is not None:
        arr["intensity"] = pc.intensity
    header = "ply\nformat binary_little_endian 1.0\nelement vertex %d\n%s\nend_header\n" % (n, "\n".join(props))
    with open(path, "wb") as f:
        f.write(header.encode("ascii"))
        arr.tofile(f)


def _write_text(pc: PointCloud, path: str, pts: bool) -> None:
    n = len(pc)
    inten = pc.intensity if pc.intensity is not None else np.ones(n, np.float32)
    rgb = pc.rgb if pc.rgb is not None else np.full((n, 3), 255, np.uint8)
    chunk = 1_000_000
    with open(path, "w", encoding="ascii", newline="\n") as f:
        if pts:
            f.write(f"{n}\n")
        for s in range(0, n, chunk):
            e = min(n, s + chunk)
            if pts:  # X Y Z intenzitás(-2048..2047) R G B
                i = (inten[s:e] * 4095 - 2048).round().astype(np.int32)
                block = np.column_stack([pc.xyz[s:e], i, rgb[s:e]])
                np.savetxt(f, block, fmt="%.4f %.4f %.4f %d %d %d %d")
            else:
                block = np.column_stack([pc.xyz[s:e], rgb[s:e]])
                np.savetxt(f, block, fmt="%.4f %.4f %.4f %d %d %d")


def _write_nx_csv(pc: PointCloud, path: str) -> None:
    """NX „Import Points from File”: soronként x,y,z vesszővel, milliméterben (az NX alap mértékegysége)."""
    n = len(pc)
    with open(path, "w", encoding="ascii", newline="\n") as f:
        for s in range(0, n, 1_000_000):
            np.savetxt(f, pc.xyz[s:s + 1_000_000] * 1000.0, fmt="%.3f", delimiter=",")


# --------------------------------------------------------------------------- STL

STL_TILE_POINTS = 600_000   # ennyi pont fölött csempékre bontjuk a hálózást (memória, idő)
STL_MAX_DEPTH = 12
STL_SEC_PER_TILE = 34.0     # mért: valódi szkennen ~34 mp/csempe (egyszerű geometrián kevesebb)
STL_POINT_FACTOR = 1.6      # a ritkított pontszám a pontközből becsülve kb. ennyiszer alulbecsült


def plan_stl(n_points: int, spacing: float, tol: float) -> dict:
    """A megadott pontosságból (m) levezetett paraméterek és becslés, a hálózás előtt."""
    voxel = max(spacing, 0.75 * tol)
    est = int(n_points * min(1.0, STL_POINT_FACTOR * (spacing / voxel) ** 2)) if spacing > 0 else n_points
    # a medián szerinti felezés 2 hatványnyi csempét ad
    tiles = 1 if est <= STL_TILE_POINTS else 2 ** math.ceil(math.log2(est / STL_TILE_POINTS))
    warn = []
    if tol < spacing:
        warn.append(tr('A kért pontosság ({0:.1f} mm) finomabb, mint a pontfelhő pontköze ({1:.1f} mm) – a háló ennél részletesebb nem lehet.').format(tol * 1000, spacing * 1000))
    return {"tol": tol, "voxel": voxel, "points": est, "tiles": tiles,
            "seconds": tiles * STL_SEC_PER_TILE + 10, "warnings": warn}


def _kd_tiles(xy: np.ndarray, idx: np.ndarray, box, limit: int, out: list):
    """Medián szerinti felezés XY-ban, amíg egy csempében legfeljebb 'limit' pont marad."""
    if len(idx) <= limit:
        out.append(box)
        return
    pts = xy[idx]
    ext = pts.max(axis=0) - pts.min(axis=0)
    ax = int(np.argmax(ext))
    k = len(idx) // 2
    part = np.argpartition(pts[:, ax], k)
    cut = float(pts[part[k], ax])
    lo, hi = idx[part[:k]], idx[part[k:]]
    b_lo, b_hi = list(box), list(box)
    b_lo[2 * ax + 1] = cut
    b_hi[2 * ax] = cut
    _kd_tiles(xy, lo, tuple(b_lo), limit, out)
    _kd_tiles(xy, hi, tuple(b_hi), limit, out)


def _orient_normals(pcd, voxel: float):
    """Egységes normálirány: a lassú gráfos irányítást ritka mintán végezzük, és onnan visszük át."""
    from scipy.spatial import cKDTree
    sub = pcd.voxel_down_sample(voxel * 4)
    if len(sub.points) < 30:
        sub = pcd
    sub.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=voxel * 20, max_nn=30))
    try:
        sub.orient_normals_consistent_tangent_plane(15)
    except RuntimeError:
        sub.orient_normals_towards_camera_location(sub.get_center() + np.array([0, 0, 1e6]))
    pts = np.asarray(pcd.points)
    _, j = cKDTree(np.asarray(sub.points)).query(pts, workers=-1)
    n = np.asarray(pcd.normals).copy()
    flip = (n * np.asarray(sub.normals)[j]).sum(axis=1) < 0
    n[flip] *= -1
    pcd.normals = o3d.utility.Vector3dVector(n)


def _simplify_to_tolerance(mesh, check: np.ndarray, tol: float):
    """Lépcsőzetes egyszerűsítés (Fast Quadric Mesh Simplification), amíg a pontok 95%-a a tűrésen
    belül marad; a nyitott széleket (csempehatár) megtartja. Visszaad: (háló, távolságok)."""
    import pyfqmr

    def simplify(m, target):
        s = pyfqmr.Simplify()
        s.setMesh(np.asarray(m.vertices), np.asarray(m.triangles))
        s.simplify_mesh(target_count=int(target), aggressiveness=7, preserve_border=True, verbose=False)
        v, f, _ = s.getMesh()
        return o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(v), o3d.utility.Vector3iVector(f))

    best, best_d = mesh, _point_mesh_dist(mesh, check)
    if np.quantile(best_d, 0.95) > tol:
        return best, best_d          # már a felületillesztés sem éri el – nincs mit egyszerűsíteni
    n = len(mesh.triangles)
    fail = None
    while n > 50:
        target = max(20, n // 4)
        cand = simplify(best, target)
        if len(cand.triangles) >= n * 0.9:
            break                    # tovább nem csökkenthető (pl. megtartott szélek)
        d = _point_mesh_dist(cand, check)
        if np.quantile(d, 0.95) <= tol:
            best, best_d, n = cand, d, len(cand.triangles)
        else:
            fail = target
            break
    if fail is not None:             # finomítás a legutolsó jó és az első rossz lépés között
        lo, hi = fail, len(best.triangles)
        for _ in range(3):
            mid = int(np.sqrt(lo * hi))
            if mid <= lo or mid >= hi:
                break
            cand = simplify(best, mid)
            d = _point_mesh_dist(cand, check)
            if np.quantile(d, 0.95) <= tol:
                best, best_d, hi = cand, d, len(cand.triangles)
            else:
                lo = mid
    return best, best_d


def _point_mesh_dist(mesh, pts: np.ndarray) -> np.ndarray:
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    return scene.compute_distance(o3d.core.Tensor(pts.astype(np.float32))).numpy()


def export_stl(pc: PointCloud, path: str, tol: float, spacing: float = 0.0,
               to_origin: bool = True, scale: float = 1.0, progress: ProgressCb = None) -> dict:
    """STL háló a megadott pontossággal (tol, méterben).

    A mintavétel, a Poisson-mélység és az egyszerűsítés mértéke a pontosságból adódik; nagy
    felhőt csempénként hálóz. A végén a pontok hálótól mért távolságát ellenőrzi (95%-os érték)."""
    import time
    p = progress or (lambda f, m: None)
    t0 = time.time()
    if spacing <= 0:
        spacing = estimate_spacing(pc.xyz)
    plan = plan_stl(len(pc), spacing, tol)
    voxel = plan["voxel"]
    p(0.01, tr('Mintavétel {0:.1f} mm-es rácsra…').format(voxel * 1000))
    work = voxel_downsample(pc, voxel) if voxel > spacing * 1.05 else pc
    offset = np.floor(work.xyz.mean(axis=0))
    xyz = work.xyz - offset
    del work

    lo, hi = xyz.min(axis=0), xyz.max(axis=0)
    tiles: list = []
    _kd_tiles(xyz[:, :2], np.arange(len(xyz)), (-np.inf, np.inf, -np.inf, np.inf), STL_TILE_POINTS, tiles)
    margin = max(12 * voxel, 3 * tol)
    verts_all, tris_all, dist_samples = [], [], []
    nv = 0
    fallback = 0
    rng = np.random.default_rng(1)
    for ti, (x0, x1, y0, y1) in enumerate(tiles):
        base = ti / len(tiles)
        step = 1 / len(tiles)
        tp = lambda f, m: p(0.03 + 0.92 * (base + step * f), tr("Csempe {0}/{1}: {2}").format(ti + 1, len(tiles), m))
        x, y = xyz[:, 0], xyz[:, 1]
        sel = (x >= x0 - margin) & (x < x1 + margin) & (y >= y0 - margin) & (y < y1 + margin)
        pts = xyz[sel]
        core_m = (pts[:, 0] >= x0) & (pts[:, 0] < x1) & (pts[:, 1] >= y0) & (pts[:, 1] < y1)
        if core_m.sum() < 50:
            continue
        tp(0.0, tr('normálvektorok ({0} pont)').format(fmt_n(len(pts))))
        pcd = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(pts))
        pcd.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=voxel * 5, max_nn=30))
        _orient_normals(pcd, voxel)
        ext = float((pts.max(axis=0) - pts.min(axis=0)).max())
        depth = int(np.clip(math.ceil(math.log2(max(ext * 1.1 / voxel, 2))), 6, STL_MAX_DEPTH))
        tp(0.35, tr('felületillesztés (mélység {0})').format(depth))
        mesh, dens = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(pcd, depth=depth, linear_fit=True)
        dens = np.asarray(dens)
        mesh.remove_vertices_by_mask(dens < np.quantile(dens, 0.04))
        # csak a csempe saját területére eső háromszögek maradnak (a szomszéd csempe hálózza a többit)
        v = np.asarray(mesh.vertices)
        t = np.asarray(mesh.triangles)
        c = v[t].mean(axis=1)
        zlo, zhi = pts[:, 2].min() - margin, pts[:, 2].max() + margin
        keep = (c[:, 0] >= x0) & (c[:, 0] < x1) & (c[:, 1] >= y0) & (c[:, 1] < y1) & \
               (c[:, 2] >= zlo) & (c[:, 2] <= zhi)
        mesh.triangles = o3d.utility.Vector3iVector(t[keep])
        mesh.remove_unreferenced_vertices()
        if len(mesh.triangles) == 0:
            continue
        check = pts[core_m]
        if len(check) > 200_000:
            check = check[rng.choice(len(check), 200_000, replace=False)]
        tp(0.75, tr("egyszerűsítés a pontosság megtartásával"))
        best, best_d = _simplify_to_tolerance(mesh, check, tol)
        if np.quantile(best_d, 0.95) > tol:
            fallback += 1
        dist_samples.append(best_d[rng.choice(len(best_d), min(len(best_d), 20_000), replace=False)])
        verts_all.append(np.asarray(best.vertices))
        tris_all.append(np.asarray(best.triangles) + nv)
        nv += len(best.vertices)

    if not tris_all:
        raise RuntimeError(tr("Nem sikerült felületet illeszteni a pontfelhőre."))
    p(0.96, tr("Csempék összefűzése…"))
    mesh = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(np.vstack(verts_all)),
                                     o3d.utility.Vector3iVector(np.vstack(tris_all)))
    mesh.remove_duplicated_vertices()
    mesh.remove_degenerate_triangles()
    mesh.remove_duplicated_triangles()
    mesh.remove_unreferenced_vertices()
    verts = np.asarray(mesh.vertices)
    verts = verts - verts.min(axis=0) if to_origin else verts + offset
    mesh.vertices = o3d.utility.Vector3dVector(verts * scale)
    mesh.compute_triangle_normals()
    p(0.98, tr("STL írása…"))
    if not o3d.io.write_triangle_mesh(path, mesh, write_ascii=False):
        raise RuntimeError(tr("Az STL fájl írása nem sikerült."))
    d = np.concatenate(dist_samples)
    res = {"triangles": len(mesh.triangles), "tiles": len(tiles), "voxel": voxel,
           "p50": float(np.median(d)), "p95": float(np.quantile(d, 0.95)), "within": float((d <= tol).mean()),
           "fallback_tiles": fallback, "seconds": time.time() - t0, "warnings": plan["warnings"]}
    p(1.0, tr('STL mentve: {0} háromszög, 95%-os eltérés {1:.1f} mm').format(fmt_n(res['triangles']), res['p95'] * 1000))
    return res


# --------------------------------------------------------------------------- Potree webes nézet

POTREE_MARKER = ".pontfelho_nezo"


def potree_dir() -> Path:
    """A Potree erőforrások (konverter, webes könyvtárak, nézőoldal, helyi szerver) mappája."""
    candidates = []
    if hasattr(sys, "_MEIPASS"):
        candidates.append(Path(sys._MEIPASS) / "potree")
    candidates.append(Path(sys.executable).parent / "potree")
    candidates.append(Path(__file__).resolve().parent.parent / "build" / "potree")
    for c in candidates:
        if (c / "converter" / "PotreeConverter.exe").exists():
            return c
    raise FileNotFoundError(tr("Hiányzó programösszetevő: nézet-konverter."))


def potree_target_status(path: str) -> str:
    """'new': nem létezik vagy üres; 'ours': korábbi Potree nézet (felülírható); 'foreign': más tartalmú mappa."""
    p = Path(path)
    if not p.exists():
        return "new"
    if p.is_file():
        return "foreign"
    if (p / POTREE_MARKER).exists():
        return "ours"
    return "new" if not any(p.iterdir()) else "foreign"


def export_potree(pc: PointCloud, outdir: str, title: str = "", progress: ProgressCb = None) -> Path:
    """Böngészőben nézhető Potree mappa: pontfelhő (Brotli), nézőoldal és helyi szerver."""
    import re
    import shutil
    p = progress or (lambda f, m: None)
    res = potree_dir()
    out = Path(outdir)
    status = potree_target_status(outdir)
    if status == "foreign":
        raise RuntimeError(tr('A célmappa nem üres, és nem nézetmappa:\n{0}').format(outdir))
    if status == "ours":
        # előbb átnevezzük: ha a nézet még fut (zárolt fájlok), semmi nem törlődik félúton
        old = out.with_name(out.name + ".regi_torlendo")
        shutil.rmtree(old, ignore_errors=True)
        try:
            out.rename(old)
        except OSError:
            raise RuntimeError(tr("A korábbi nézet használatban van. "
                               "Zárd be, és próbáld újra.")) from None
        shutil.rmtree(old, ignore_errors=True)
    out.mkdir(parents=True, exist_ok=True)
    title = title or out.name
    winsafe.check_disk(tempfile.gettempdir(), len(pc) * 40)      # ideiglenes LAS
    winsafe.check_disk(out, len(pc) * 60)

    tmpdir = Path(tempfile.mkdtemp(prefix="potree_"))
    try:
        las = tmpdir / "cloud.las"
        p(0.02, tr("Ideiglenes LAS írása…"))
        export_cloud(pc, str(las))
        # a pozíciót a konverter magától hozzáadja; ha megadnánk, kétszer kerülne a metaadatba (hibás JSON)
        attrs = (["rgb"] if pc.rgb is not None else []) + (["intensity"] if pc.intensity is not None else [])
        cmd = [str(res / "converter" / "PotreeConverter.exe"), str(las), "-o", str(out / "pointcloud"),
               "-m", "poisson", "--encoding", "BROTLI"] + (["--attributes", *attrs] if attrs else [])
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                encoding="utf-8", errors="replace", creationflags=_creationflags())
        tail = []
        for line in proc.stdout:
            tail = (tail + [line.rstrip()])[-15:]
            m = re.match(r"\[(\d+)%", line)
            if m:
                p(0.1 + 0.8 * int(m.group(1)) / 100, tr('Nézet konvertálása: {0}%').format(m.group(1)))
        if proc.wait() != 0 or not (out / "pointcloud" / "metadata.json").exists():
            raise RuntimeError(tr("A nézet-konverzió hibával leállt:\n") + "\n".join(tail))
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    p(0.92, tr("Nézőoldal másolása…"))
    for junk in ("log.txt",):
        (out / "pointcloud" / junk).unlink(missing_ok=True)
    shutil.copytree(res / "libs", out / "libs", dirs_exist_ok=True)
    for sub in ("video", "ui"):   # a nézőoldal saját szkriptjei
        if (res / sub).exists():
            shutil.copytree(res / sub, out / sub, dirs_exist_ok=True)
    shutil.copy2(res / "PontfelhoNezo.exe", out / "PontfelhoNezo.exe")
    _copy_view_licenses(out)
    attribute = "rgba" if pc.rgb is not None else ("intensity" if pc.intensity is not None else "elevation")
    html = (res / "index.html").read_text(encoding="utf-8")
    safe_title = (title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                  .replace('"', "&quot;").replace("\\", "/"))
    bat = "Open view.bat" if LANG == "en" else "Megnyitas.bat"
    if LANG == "en":   # a sablon magyar; a többi feliratot a nézőoldal ui/i18n.js-e fordítja
        for a, b in (('<html lang="hu">', '<html lang="en">'),
                     ("– Pontfelhő nézet</title>", "– Point cloud view</title>"),
                     ("{{POINTS}} pont · Point Cloud Hoster · a mérések tájékoztató jellegűek",
                      "{{POINTS}} points · Point Cloud Hoster · measurements are for information only"),
                     ("A nézet nem indult el.<br>Indítás: <b>Megnyitas.bat</b>",
                      f"The view did not start.<br>Start it with: <b>{bat}</b>")):
            html = html.replace(a, b)
    html = (html.replace("{{TITLE}}", safe_title).replace("{{ATTRIBUTE}}", attribute)
            .replace("{{POINTS}}", fmt_n(len(pc))))
    (out / "index.html").write_text(html, encoding="utf-8")
    (out / "ui").mkdir(exist_ok=True)
    (out / "ui" / "lang.js").write_text(f'window.PR_LANG = "{LANG}";\n', encoding="utf-8")
    (out / bat).write_text('@echo off\r\nstart "" "%~dp0PontfelhoNezo.exe"\r\n', encoding="ascii")
    (out / POTREE_MARKER).write_text(tr("Point Cloud Hoster – Potree nézet\n"), encoding="utf-8")
    p(1.0, tr('Potree nézet kész: {0}').format(out))
    return out


def _copy_view_licenses(out: Path) -> None:
    """A nézetmappa továbbadható: mellé kerülnek a benne lévő összetevők közleményei is (a PontfelhoNezo.exe-be
    épített .NET futtatókörnyezet MIT-közleménye, a program feltételei és a harmadik felek listája; a Potree és
    a JavaScript-könyvtárak licencei már a libs mappában vannak)."""
    import shutil
    exe_dir = Path(sys.executable).parent if getattr(sys, "frozen", False) \
        else Path(__file__).resolve().parent.parent / "dist" / "PointCloudHoster"
    src = exe_dir / "licenses"
    if not src.is_dir():
        return
    dst = out / "licenses"
    try:
        if (src / "dotnet").is_dir():
            shutil.copytree(src / "dotnet", dst / "dotnet", dirs_exist_ok=True)
        for name in ("LICENSE.txt", "LICENC_ES_TAJEKOZTATO.txt", "HARMADIK_FELEK.txt", "LICENSE_AND_NOTICE.txt",
                     "THIRD_PARTY_NOTICES.txt"):
            if (src / name).is_file():
                dst.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src / name, dst / name)
    except OSError:
        pass


def is_potree_view(path: str) -> bool:
    p = Path(path)
    return (p / "index.html").exists() and (p / "pointcloud" / "metadata.json").exists()


def preview_root() -> Path:
    """Ideiglenes előnézetek helye (a program bezárásakor törlődik)."""
    base = os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()
    return Path(base) / "PontfelhoRitkito" / "elonezet"


def open_potree(outdir: str, hidden: bool = False) -> subprocess.Popen:
    """Elindítja a helyi nézőszervert a mappára, ami megnyitja a böngészőt.
    Mindig a program SAJÁT (telepített) nézőjét futtatja, a mappában lévő PontfelhoNezo.exe-t soha: egy kívülről
    kapott nézetmappában az exe ki lehet cserélve, és megnyitáskor idegen program futna.
    hidden=True: konzolablak nélkül fut, a hívó állítja le (a programból indított nézetek)."""
    viewer = potree_dir() / "PontfelhoNezo.exe"
    return subprocess.Popen([str(viewer), str(Path(outdir).resolve())], cwd=outdir,
                            creationflags=_creationflags() if hidden else 0)
