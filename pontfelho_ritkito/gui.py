"""Point Cloud Hoster – egyszerű grafikus felület."""
from __future__ import annotations

import math
import os
import sys
import subprocess
import threading
import time
import traceback
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFrame, QGridLayout,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit, QProgressBar,
    QMenu, QPushButton, QScrollArea, QSlider, QSpinBox, QSystemTrayIcon, QTabWidget, QVBoxLayout, QWidget,
)
from PySide6.QtGui import QFont, QIcon, QPixmap

from . import core
from . import server as netsrv
from . import __version__, winsafe
from .i18n import tr, fmt_n as _fmt_n

SLIDER_MAX = 1000
RANGE_FACTOR = 200.0  # a csúszka a jelenlegi pontköz 1×–200×-áig állít


def _pid_alive(pid: int) -> bool:
    import ctypes
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    code = ctypes.c_ulong()
    k.GetExitCodeProcess(h, ctypes.byref(code))
    k.CloseHandle(h)
    return code.value == 259  # STILL_ACTIVE


def cleanup_old_previews():
    """Egy korábbi, nem rendesen bezárt futás ottmaradt előnézeteinek törlése."""
    import shutil
    root = core.preview_root()
    if not root.exists():
        return
    for d in root.iterdir():
        try:
            pid = int(d.name.split("_")[0])
        except ValueError:
            continue
        if pid != os.getpid() and not _pid_alive(pid):
            shutil.rmtree(d, ignore_errors=True)


def _free_ram() -> int:
    """Szabad fizikai memória bájtban (Windows); 0, ha nem kérdezhető le."""
    try:
        import ctypes

        class MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = MS()
        m.dwLength = ctypes.sizeof(MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return int(m.ullAvailPhys)
    except Exception:  # noqa: BLE001
        return 0


def translate_warning(w: str) -> str:
    """Az LGSX-olvasó angol figyelmeztetései magyarul."""
    import re
    from .i18n import LANG
    if LANG == "en":
        return w
    m = re.match(r"The container lists (\d+) setup entries; points are not assigned", w)
    if m:
        return (tr('a fájlban {0} szkennerállás van; a pontok egy közös felhőként töltődnek be (ritkításhoz és exporthoz ez nem gond).').format(m.group(1)))
    if w.startswith("Scan poses and bounds are not read"):
        return (tr("az állások pozíciói nem kerülnek át, a pontok a fájl közös (regisztrált) "
                "koordinátarendszerében vannak."))
    return w


def fmt_n(n: int) -> str:
    return _fmt_n(n)


class Worker(QObject):
    progress = Signal(float, str)
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, fn, *args, **kwargs):
        super().__init__()
        self.fn, self.args, self.kwargs = fn, args, kwargs

    def run(self):
        try:
            res = self.fn(*self.args, progress=lambda f, m: self.progress.emit(f, m), **self.kwargs)
            self.finished.emit(res)
        except Exception as ex:  # noqa: BLE001
            traceback.print_exc()
            self.failed.emit(str(ex))


class PortSpin(QSpinBox):
    """Portszám-mező: minden érvényes port beírható, és a görgetés csak akkor állítja, ha a mező aktív
    (a beállítások lapozásakor ne változzon meg véletlenül)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setRange(1, 65535)
        self.setFocusPolicy(Qt.StrongFocus)

    def wheelEvent(self, event):
        if self.hasFocus():
            super().wheelEvent(event)
        else:
            event.ignore()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(tr('Point Cloud Hoster {0}').format(__version__))
        self.resize(1180, 800)
        self.cloud: core.PointCloud | None = None
        self.cloud_raw: core.PointCloud | None = None   # tisztítás előtti felhő (visszaállításhoz)
        self.info: core.CloudInfo | None = None
        self.spacing = 0.0
        self.reduced: core.PointCloud | None = None
        self.reduced_voxel = -1.0
        self._jobs = []
        self._servers = []           # a programból indított nézetszerverek (bezáráskor leállnak)
        self._preview_proc = None    # az aktuális előnézet szervere
        self._preview_dir = None
        self._preview_key = None
        self._preview_seq = 0
        cleanup_old_previews()
        self._srv_want = False       # a felhasználó szerint fusson-e a hálózati szerver
        self._srv_proc = None
        self._srv_restarts = []
        self._srv_stale = 0.0        # mióta nem ad életjelet az átvett szerver
        self._quitting = False
        self._tray = None

        self._build_ui()
        self._init_server()

    # ------------------------------------------------------------------ felület
    def _card(self, parent_layout, step: str, title: str, subtitle: str = "") -> QVBoxLayout:
        card = QFrame()
        card.setObjectName("card")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(10)
        head = QHBoxLayout()
        head.setSpacing(10)
        if step:
            badge = QLabel(step)
            badge.setObjectName("badge")
            badge.setAlignment(Qt.AlignCenter)
            head.addWidget(badge)
        t = QLabel(title)
        t.setObjectName("cardTitle")
        head.addWidget(t)
        if subtitle:
            st = QLabel(subtitle)
            st.setObjectName("muted")
            head.addWidget(st)
        head.addStretch(1)
        lay.addLayout(head)
        parent_layout.addWidget(card)
        return lay

    def _tile(self, grid, row, col, caption: str) -> QLabel:
        f = QFrame()
        f.setObjectName("tile")
        l = QVBoxLayout(f)
        l.setContentsMargins(12, 10, 12, 10)
        l.setSpacing(2)
        c = QLabel(caption)
        c.setObjectName("tileCaption")
        v = QLabel("–")
        v.setObjectName("tileValue")
        v.setWordWrap(True)
        l.addWidget(c)
        l.addWidget(v)
        grid.addWidget(f, row, col)
        return v

    @staticmethod
    def _muted(text: str) -> QLabel:
        l = QLabel(text)
        l.setObjectName("muted")
        l.setWordWrap(True)
        return l

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(20, 16, 20, 16)
        outer.setSpacing(14)

        # fejléc
        hdr = QHBoxLayout()
        logo = QLabel()
        ico = Path(__file__).resolve().parent.parent / "assets" / "icon.png"
        if hasattr(sys, "_MEIPASS"):
            ico = Path(sys._MEIPASS) / "assets" / "icon.png"
        if ico.exists():
            self.setWindowIcon(QIcon(str(ico)))
            logo.setPixmap(QPixmap(str(ico)).scaled(38, 38, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        hdr.addWidget(logo)
        tbox = QVBoxLayout()
        tbox.setSpacing(0)
        t = QLabel(tr("Point Cloud Hoster"))
        t.setObjectName("appTitle")
        sub = QLabel(tr("Pontfelhő-feldolgozás, webes nézet és STL háló"))
        sub.setObjectName("muted")
        tbox.addWidget(t)
        tbox.addWidget(sub)
        hdr.addLayout(tbox)
        hdr.addStretch(1)
        ver = QLabel(f"v{__version__}")
        ver.setObjectName("pill")
        hdr.addWidget(ver, 0, Qt.AlignTop)
        outer.addLayout(hdr)

        body = QHBoxLayout()
        body.setSpacing(16)
        outer.addLayout(body, 1)

        # ---------------- bal oszlop: munkafolyamat
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        left_w = QWidget()
        left_w.setObjectName("leftCol")
        left = QVBoxLayout(left_w)
        left.setContentsMargins(0, 0, 6, 0)
        left.setSpacing(14)
        scroll.setWidget(left_w)
        body.addWidget(scroll, 3)

        # 1. forrás
        c1 = self._card(left, "1", tr("Forrás"))
        r = QHBoxLayout()
        self.in_path = QLineEdit()
        self.in_path.setPlaceholderText("LGSX, E57, LAS/LAZ, PTS, PLY, XYZ")
        b_in = QPushButton(tr("Tallózás…"))
        b_in.clicked.connect(self.pick_input)
        r.addWidget(self.in_path, 1)
        r.addWidget(b_in)
        c1.addLayout(r)
        r = QHBoxLayout()
        r.addStretch(1)
        self.b_load = QPushButton(tr("Beolvasás"))
        self.b_load.setObjectName("primary")
        self.b_load.clicked.connect(self.load)
        r.addWidget(self.b_load)
        c1.addLayout(r)
        self.lbl_info = self._muted(tr("Nincs beolvasott fájl."))
        self.lbl_info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        c1.addWidget(self.lbl_info)

        # 2. tisztítás: lebegő pontok
        cc = self._card(left, "2", tr("Tisztítás"))
        self.chk_sparse = QCheckBox(tr("Ritka területek törlése"))
        cc.addWidget(self.chk_sparse)
        r = QHBoxLayout()
        r.addSpacing(22)
        r.addWidget(QLabel(tr("Küszöb")))
        self.sparse_frac = QSlider(Qt.Horizontal)
        self.sparse_frac.setRange(1, 90)
        self.sparse_frac.setValue(10)
        self.sparse_frac.setMaximumWidth(220)
        self.sparse_frac.setToolTip(tr("Törlési küszöb a medián helyi sűrűséghez képest"))
        self.lbl_sparse_frac = QLabel()
        self.sparse_frac.valueChanged.connect(
            lambda v: self.lbl_sparse_frac.setText(f"{v}%"))
        self.sparse_frac.valueChanged.emit(self.sparse_frac.value())
        r.addWidget(self.sparse_frac)
        r.addWidget(self.lbl_sparse_frac)
        r.addSpacing(12)
        r.addWidget(QLabel(tr("Környezet")))
        self.sparse_cell = QDoubleSpinBox()
        self.sparse_cell.setDecimals(1)
        self.sparse_cell.setRange(0, 500)
        self.sparse_cell.setValue(0)
        self.sparse_cell.setSuffix(" cm")
        self.sparse_cell.setSpecialValueText(tr("automatikus"))
        r.addWidget(self.sparse_cell)
        r.addStretch(1)
        cc.addLayout(r)
        self.chk_floating = QCheckBox(tr("Lebegő pontok törlése"))
        self.chk_floating.setChecked(True)
        cc.addWidget(self.chk_floating)
        r = QHBoxLayout()
        r.addSpacing(22)
        r.addWidget(QLabel(tr("Kapcsolódás")))
        self.clean_link = QDoubleSpinBox()
        self.clean_link.setDecimals(1)
        self.clean_link.setRange(0.5, 200)
        self.clean_link.setValue(10.0)
        self.clean_link.setSuffix(" cm")
        r.addWidget(self.clean_link)
        r.addSpacing(12)
        r.addWidget(QLabel(tr("Min. csoport")))
        self.clean_min = QSpinBox()
        self.clean_min.setRange(1, 2_000_000_000)
        self.clean_min.setSingleStep(1000)
        self.clean_min.setValue(1000)
        self.clean_min.setSuffix(tr(" pont"))
        self.clean_min.setGroupSeparatorShown(True)
        r.addWidget(self.clean_min)
        r.addStretch(1)
        cc.addLayout(r)
        r = QHBoxLayout()
        self.b_clean = QPushButton(tr("Tisztítás"))
        self.b_clean.setEnabled(False)
        self.b_clean.clicked.connect(self.clean_floating)
        self.b_unclean = QPushButton(tr("Visszaállítás"))
        self.b_unclean.setEnabled(False)
        self.b_unclean.clicked.connect(self.undo_clean)
        r.addWidget(self.b_clean)
        r.addWidget(self.b_unclean)
        r.addStretch(1)
        cc.addLayout(r)
        self.lbl_clean = self._muted("")
        cc.addWidget(self.lbl_clean)

        # 3. sűrűség + megtekintés
        c2 = self._card(left, "3", tr("Pontsűrűség"))
        r = QHBoxLayout()
        r.addWidget(QLabel(tr("Rácsméret")))
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, SLIDER_MAX)
        self.slider.setEnabled(False)
        self.slider.valueChanged.connect(self.slider_moved)
        self.slider.sliderReleased.connect(self.preview)
        r.addWidget(self.slider, 1)
        self.spin_mm = QDoubleSpinBox()
        self.spin_mm.setDecimals(2)
        self.spin_mm.setRange(0.01, 100000)
        self.spin_mm.setSuffix(" mm")
        self.spin_mm.setMinimumWidth(110)
        self.spin_mm.setEnabled(False)
        self.spin_mm.editingFinished.connect(self.spin_changed)
        r.addWidget(self.spin_mm)
        c2.addLayout(r)
        self.lbl_target = self._muted("")
        c2.addWidget(self.lbl_target)
        r = QHBoxLayout()
        self.b_view = QPushButton(tr("Megtekintés"))
        self.b_view.setEnabled(False)
        self.b_view.clicked.connect(self.view_reduced)
        b_open_view = QPushButton(tr("Mentett nézet…"))
        b_open_view.clicked.connect(self.open_saved_view)
        r.addWidget(self.b_view)
        r.addWidget(b_open_view)
        r.addStretch(1)
        c2.addLayout(r)

        # 3. exportálás
        c3 = self._card(left, "4", tr("Exportálás"))
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        c3.addWidget(self.tabs)

        # -- pontfelhő fül
        tp = QWidget()
        lp = QVBoxLayout(tp)
        lp.setContentsMargins(0, 10, 0, 0)
        lp.setSpacing(10)
        form = QGridLayout()
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(10)
        self.out_fmt = QComboBox()
        self.out_fmt.addItems(core.OUTPUT_FORMATS.keys())
        self.out_fmt.currentIndexChanged.connect(self.fmt_changed)
        self.out_path = QLineEdit()
        b_out = QPushButton(tr("Tallózás…"))
        b_out.clicked.connect(self.pick_output)
        form.addWidget(QLabel(tr("Formátum")), 0, 0)
        form.addWidget(self.out_fmt, 0, 1, 1, 2)
        form.addWidget(QLabel(tr("Kimenet")), 1, 0)
        form.addWidget(self.out_path, 1, 1)
        form.addWidget(b_out, 1, 2)
        form.setColumnStretch(1, 1)
        lp.addLayout(form)
        r = QHBoxLayout()
        r.addStretch(1)
        self.b_save = QPushButton(tr("Mentés"))
        self.b_save.setObjectName("primary")
        self.b_save.setEnabled(False)
        self.b_save.clicked.connect(self.save_cloud)
        r.addWidget(self.b_save)
        lp.addLayout(r)
        lp.addStretch(1)
        self.tabs.addTab(tp, tr("Pontfelhő"))

        # -- STL fül
        ts = QWidget()
        ls = QVBoxLayout(ts)
        ls.setContentsMargins(0, 10, 0, 0)
        ls.setSpacing(10)
        r = QHBoxLayout()
        r.addWidget(QLabel(tr("Tűrés")))
        self.stl_tol = QDoubleSpinBox()
        self.stl_tol.setDecimals(1)
        self.stl_tol.setRange(0.5, 1000)
        self.stl_tol.setValue(10.0)
        self.stl_tol.setSuffix(" mm")
        self.stl_tol.setMinimumWidth(110)
        self.stl_tol.setToolTip(tr("Megengedett eltérés (95. percentilis)"))
        self.stl_tol.valueChanged.connect(self.update_stl_plan)
        r.addWidget(self.stl_tol)
        r.addStretch(1)
        ls.addLayout(r)
        self.lbl_stl_plan = self._muted("")
        ls.addWidget(self.lbl_stl_plan)
        self.chk_origin = QCheckBox(tr("Origóba tolás"))
        self.chk_origin.setChecked(True)
        self.chk_mm = QCheckBox(tr("Méter → milliméter (×1000)"))
        ls.addWidget(self.chk_origin)
        ls.addWidget(self.chk_mm)
        r = QHBoxLayout()
        r.addWidget(QLabel(tr("Kimenet")))
        self.stl_path = QLineEdit()
        b_stl_p = QPushButton(tr("Tallózás…"))
        b_stl_p.clicked.connect(self.pick_stl)
        r.addWidget(self.stl_path, 1)
        r.addWidget(b_stl_p)
        ls.addLayout(r)
        r = QHBoxLayout()
        self.lbl_stl_result = QLabel("")
        self.lbl_stl_result.setWordWrap(True)
        r.addWidget(self.lbl_stl_result, 1)
        self.b_stl = QPushButton(tr("STL mentése"))
        self.b_stl.setObjectName("primary")
        self.b_stl.setEnabled(False)
        self.b_stl.clicked.connect(self.save_stl)
        r.addWidget(self.b_stl, 0, Qt.AlignTop)
        ls.addLayout(r)
        ls.addStretch(1)
        self.tabs.addTab(ts, tr("STL háló"))
        left.addStretch(1)

        # ---------------- jobb oszlop: áttekintés + folyamat
        rscroll = QScrollArea()
        rscroll.setWidgetResizable(True)
        rscroll.setFrameShape(QFrame.NoFrame)
        right_w = QWidget()
        right_w.setObjectName("leftCol")
        right = QVBoxLayout(right_w)
        right.setContentsMargins(0, 0, 6, 0)
        right.setSpacing(14)
        rscroll.setWidget(right_w)
        body.addWidget(rscroll, 2)
        co = self._card(right, "", tr("Áttekintés"))
        g = QGridLayout()
        g.setSpacing(10)
        self.t_points = self._tile(g, 0, 0, tr("PONTOK"))
        self.t_spacing = self._tile(g, 0, 1, tr("ÁTLAGOS PONTKÖZ"))
        self.t_extent = self._tile(g, 1, 0, tr("KITERJEDÉS"))
        self.t_reduced = self._tile(g, 1, 1, tr("RITKÍTVA"))
        co.addLayout(g)
        self._build_server_card(right)
        cp = self._card(right, "", tr("Folyamat"))
        self.lbl_status = self._muted(tr("Kész."))
        cp.addWidget(self.lbl_status)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        cp.addWidget(self.bar)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(500)
        self.log.setMinimumHeight(160)
        cp.addWidget(self.log, 1)
        right.setStretch(2, 1)

    def set_status(self, text: str):
        self.lbl_status.setText(text)

    # ------------------------------------------------------------------ segédek
    def msg(self, text: str):
        self.log.appendPlainText(text)

    def busy(self, on: bool):
        for b in (self.b_load, self.b_save, self.b_stl, self.b_view):
            b.setEnabled(not on and (b is self.b_load or self.cloud is not None))
        self.slider.setEnabled(not on and self.cloud is not None)
        self.b_clean.setEnabled(not on and self.cloud is not None)
        self.b_unclean.setEnabled(not on and self.cloud_raw is not None)
        self.spin_mm.setEnabled(not on and self.cloud is not None)

    def run(self, fn, *args, done=None, **kwargs):
        self.busy(True)
        worker = Worker(fn, *args, **kwargs)  # a fő szálon jön létre, a jelzések sorba állítva érkeznek
        thread = threading.Thread(target=worker.run, daemon=True)
        pair = (thread, worker)
        self._jobs.append(pair)  # referencia megtartása, amíg a szál fut
        worker.progress.connect(lambda f, m: (self.bar.setValue(int(f * 1000)), self.set_status(m)),
                                Qt.QueuedConnection)

        def ok(res):
            self._jobs.remove(pair)
            self.busy(False)
            if done:
                done(res)

        def fail(err):
            self._jobs.remove(pair)
            self.busy(False)
            self.bar.setValue(0)
            self.msg(tr("HIBA: ") + err)
            QMessageBox.critical(self, tr("Hiba"), err)

        worker.finished.connect(ok, Qt.QueuedConnection)
        worker.failed.connect(fail, Qt.QueuedConnection)
        thread.start()

    def voxel_m(self) -> float:
        return self.spin_mm.value() / 1000.0

    # ------------------------------------------------------------------ bemenet
    def pick_input(self):
        f, _ = QFileDialog.getOpenFileName(self, tr("Pontfelhő megnyitása"), "", core.INPUT_FILTER)
        if not f:
            return
        self.in_path.setText(f)
        self.suggest_outputs()

        def job(progress):
            progress(0.0, tr("Fejléc olvasása…"))
            try:
                return core.read_info(f)
            except Exception as ex:  # noqa: BLE001
                return ex

        def done(info):
            self.bar.setValue(0)
            self.set_status(tr("Kész."))
            if isinstance(info, Exception):
                self.msg(tr("Fejléc nem olvasható: ") + str(info))
                return
            self.msg(tr("{0}: {1}, {2} pont").format(Path(f).name, info.fmt, fmt_n(info.point_count)))
            for wmsg in info.warnings:
                self.msg(tr("Megjegyzés: ") + translate_warning(wmsg))
            if info.point_count == 0:
                self.msg(tr("A fájlban nincs olvasható pont (nem támogatott változat). Használj E57 formátumot."))
            need, avail = info.point_count * 64, _free_ram()   # ~64 bájt/pont csúcs a beolvasásnál
            self._need_ram = (f, need)
            if avail and need > avail:
                self.msg(tr('Figyelem: szükséges memória kb. {0:.0f} GB, szabad {1:.0f} GB.').format(need / 2**30, avail / 2**30))

        self.run(job, done=done)

    def load(self):
        path = self.in_path.text().strip()
        if not path or not Path(path).exists():
            QMessageBox.warning(self, tr("Hiányzó fájl"), tr("Válassz ki egy létező bemeneti fájlt."))
            return
        known, need = getattr(self, "_need_ram", ("", 0))
        if known == path and need > winsafe.usable_ram() and QMessageBox.question(
                self, tr("Kevés memória"),
                tr("A beolvasáshoz kb. {0:.0f} GB memória kell, és a gép többi programjának nem maradna elég. "
                   "Ha ezen a gépen más szolgáltatás is fut, az leállhat. Folytatod?").format(need / 2**30),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return

        def job(progress):
            pc = core.load_cloud(path, 1, progress)
            progress(0.97, tr("Pontsűrűség mérése…"))
            s = core.estimate_spacing(pc.xyz)
            return pc, s

        self.run(job, done=self.loaded)

    def loaded(self, res):
        self.cloud, self.spacing = res
        self.cloud_raw = None
        self.reduced, self.reduced_voxel = None, -1
        link, mp = core.default_clean_params(len(self.cloud), self.spacing)
        self.clean_link.setValue(link * 100)
        self.clean_min.setValue(mp)
        self.lbl_clean.setText("")
        pc = self.cloud
        ext = pc.xyz.max(axis=0) - pc.xyz.min(axis=0)
        s_mm = self.spacing * 1000
        dens = 1.0 / (self.spacing ** 2) if self.spacing > 0 else 0
        self.lbl_info.setText(
            tr('{0} · ≈ {1} pont/m² felületen · szín: {2} · intenzitás: {3}').format(Path(self.in_path.text()).name, fmt_n(int(dens)), tr('van') if pc.rgb is not None else tr('nincs'), tr('van') if pc.intensity is not None else tr('nincs'))

        )
        self.msg(tr('Beolvasva: {0} pont, pontköz {1:.2f} mm').format(fmt_n(len(pc)), s_mm))
        self.t_points.setText(fmt_n(len(pc)))
        self.t_spacing.setText(f"{s_mm:.2f} mm")
        self.t_extent.setText(f"{ext[0]:.1f} × {ext[1]:.1f} × {ext[2]:.1f} m")
        self.t_reduced.setText("–")
        self.stl_tol.blockSignals(True)
        self.stl_tol.setValue(max(self.stl_tol.value(), round(s_mm, 1)))
        self.stl_tol.blockSignals(False)
        self.update_stl_plan()
        self.set_status(tr("Beolvasva."))
        self.spin_mm.setRange(max(0.01, s_mm), max(s_mm * RANGE_FACTOR, 1.0))
        self.slider.blockSignals(True)
        self.slider.setValue(0)              # alapból nincs ritkítás – a felhasználó dönt
        self.slider.blockSignals(False)
        self.spin_mm.blockSignals(True)
        self.spin_mm.setValue(s_mm)
        self.spin_mm.blockSignals(False)
        self.show_original()
        self.busy(False)
        self.bar.setValue(1000)

    # ------------------------------------------------------------------ tisztítás
    def clean_floating(self):
        if self.cloud is None:
            return
        if not (self.chk_floating.isChecked() or self.chk_sparse.isChecked()):
            QMessageBox.information(self, tr("Tisztítás"), tr("Jelölj be legalább egy tisztítási módot."))
            return
        src = self.cloud_raw if self.cloud_raw is not None else self.cloud   # mindig az eredetiből
        flo = (self.clean_link.value() / 100.0, self.clean_min.value()) if self.chk_floating.isChecked() else None
        spa = (self.sparse_cell.value() / 100.0, self.sparse_frac.value() / 100.0) if self.chk_sparse.isChecked() else None

        def job(progress):
            return core.clean_cloud(src, floating=flo, sparse=spa, progress=progress)

        def done(res):
            cleaned, st = res
            self.cloud_raw = src
            self.cloud = cleaned
            self.reduced, self.reduced_voxel = None, -1
            n0, rem = len(src), st["removed"]
            self.t_points.setText(fmt_n(len(cleaned)))
            parts = []
            if spa:
                parts.append(tr('ritka területek: {0} pont (környezet {1:.1f} cm, küszöb {2:.0f}%)').format(fmt_n(st['sparse']), st['cell'] * 100, spa[1] * 100))
            if flo:
                parts.append(tr('lebegő: {0} pont, {1} csoport').format(fmt_n(st['floating']), fmt_n(st['removed_groups'])))
            self.lbl_clean.setText(
                tr('Törölve: <b>{0}</b> pont ({1:.2f}%) – ').format(fmt_n(rem), 100 * rem / max(1, n0)) + "; ".join(parts) +
                tr(". Megmaradt: {0} pont.").format(fmt_n(len(cleaned))))
            self.msg(tr("Tisztítás: ") + "; ".join(parts))
            self.set_status(tr("Tisztítva."))
            self.b_unclean.setEnabled(True)
            self.bar.setValue(1000)
            if not self.is_original():
                self.preview()

        self.run(job, done=done)

    def undo_clean(self):
        if self.cloud_raw is None:
            return
        self.cloud, self.cloud_raw = self.cloud_raw, None
        self.reduced, self.reduced_voxel = None, -1
        self.t_points.setText(fmt_n(len(self.cloud)))
        self.lbl_clean.setText(tr("Visszaállítva."))
        self.msg(tr("Tisztítás visszavonva."))
        self.b_unclean.setEnabled(False)
        if not self.is_original():
            self.preview()

    # ------------------------------------------------------------------ sűrűség
    def slider_moved(self, v):
        if self.spacing <= 0:
            return
        mm = self.spacing * 1000 * RANGE_FACTOR ** (v / SLIDER_MAX)
        self.spin_mm.blockSignals(True)
        self.spin_mm.setValue(mm)
        self.spin_mm.blockSignals(False)
        self.lbl_target.setText(tr('Rácsméret: {0:.2f} mm · max. ≈ {1} pont/m²').format(mm, fmt_n(int(1e6 / mm ** 2))))

    def spin_changed(self):
        if self.spacing <= 0:
            return
        mm = self.spin_mm.value()
        t = math.log(max(mm / (self.spacing * 1000), 1.0)) / math.log(RANGE_FACTOR)
        self.slider.blockSignals(True)
        self.slider.setValue(int(round(t * SLIDER_MAX)))
        self.slider.blockSignals(False)
        self.preview()

    def is_original(self) -> bool:
        """A csúszka a bal szélén: eredeti sűrűség, nincs ritkítás."""
        return self.slider.value() == 0 and self.spin_mm.value() <= self.spacing * 1000 + 0.005

    def show_original(self):
        self.t_reduced.setText("–")
        self.lbl_target.setText(
            tr('Eredeti sűrűség · átlagos pontköz {0:.2f} mm').format(self.spacing * 1000))

    def preview(self):
        if self.cloud is None:
            return
        if self.is_original():
            self.reduced, self.reduced_voxel = None, -1
            self.show_original()
            return
        v = self.voxel_m()

        def job(progress):
            progress(0.2, tr("Ritkítás számítása…"))
            r = core.voxel_downsample(self.cloud, v)
            progress(0.8, tr("Az új pontköz mérése…"))
            s = core.estimate_spacing(r.xyz)
            progress(1.0, tr("Kész"))
            return v, r, s

        def done(res):
            self.reduced_voxel, self.reduced, s_new = res
            n0, n1 = len(self.cloud), len(self.reduced)
            self.t_reduced.setText(f"{fmt_n(n1)}  ({100 * n1 / max(1, n0):.1f}%)")
            self.lbl_target.setText(
                tr('Rácsméret {0:.2f} mm → <b>{1}</b> pont ({2:.1f}%) · átlagos pontköz <b>{3:.2f} mm</b>').format(v * 1000, fmt_n(n1), 100 * n1 / max(1, n0), s_new * 1000))

        self.run(job, done=done)

    # ------------------------------------------------------------------ kimenet
    def out_ext(self) -> str:
        return core.OUTPUT_FORMATS[self.out_fmt.currentText()]

    def is_potree(self) -> bool:
        return self.out_ext() == ""

    def default_out_name(self, stem: str) -> str:
        return stem + ("_nezet" if self.is_potree() else "_ritkitott" + self.out_ext())

    def suggest_outputs(self):
        p = Path(self.in_path.text())
        if p.name:
            self.out_path.setText(str(p.with_name(self.default_out_name(p.stem))))
            self.stl_path.setText(str(p.with_name(p.stem + "_lowpoly.stl")))

    def fmt_changed(self):
        t, src = self.out_path.text().strip(), Path(self.in_path.text().strip())
        folder = Path(t).parent if t else src.parent
        if src.name:
            self.out_path.setText(str(folder / self.default_out_name(src.stem)))
        elif t and not self.is_potree():
            self.out_path.setText(str(Path(t).with_suffix(self.out_ext())))

    def pick_output(self):
        if self.is_potree():
            f, _ = QFileDialog.getSaveFileName(self, tr("Nézet mappája"), self.out_path.text(), tr("Mappa (*)"))
            if f:
                self.out_path.setText(f)
            return
        f, _ = QFileDialog.getSaveFileName(self, tr("Mentés másként"), self.out_path.text(), self.out_fmt.currentText())
        if f:
            self.out_path.setText(str(Path(f).with_suffix(self.out_ext())))

    def pick_stl(self):
        f, _ = QFileDialog.getSaveFileName(self, tr("STL mentése"), self.stl_path.text(), "STL (*.stl)")
        if f:
            self.stl_path.setText(str(Path(f).with_suffix(".stl")))

    def check_target(self, path: str) -> bool:
        if not path:
            QMessageBox.warning(self, tr("Hiányzó kimenet"), tr("Add meg a kimeneti fájlt."))
            return False
        if Path(path).resolve() == Path(self.in_path.text()).resolve():
            QMessageBox.warning(self, tr("Hiba"), tr("A kimenet nem lehet azonos a bemeneti fájllal."))
            return False
        if self.is_potree() and path == self.out_path.text().strip():
            st = core.potree_target_status(path)
            if st == "foreign":
                QMessageBox.warning(self, tr("Foglalt mappa"), tr('{0}\nmár létezik, és nem nézetmappa.\nAdj meg új vagy üres mappát.').format(path))
                return False
            if st == "ours":
                return QMessageBox.question(self, tr("Felülírás"),
                                            tr('{0}\nmár tartalmaz egy nézetet. Felülírod?').format(path)) == QMessageBox.Yes
            return True
        if Path(path).exists():
            return QMessageBox.question(self, tr("Felülírás"), tr('{0}\nmár létezik. Felülírod?').format(path)) == QMessageBox.Yes
        return True

    def get_reduced(self, progress):
        if self.is_original():
            return self.cloud                # nincs ritkítás: az eredeti felhő megy tovább
        v = self.voxel_m()
        if self.reduced is None or abs(self.reduced_voxel - v) > 1e-12:
            progress(0.05, tr("Ritkítás…"))
            self.reduced, self.reduced_voxel = core.voxel_downsample(self.cloud, v), v
        return self.reduced

    def save_cloud(self):
        path = self.out_path.text().strip()
        if self.cloud is None or not self.check_target(path):
            return
        if Path(path).suffix.lower() == ".csv":
            n = len(self.reduced) if self.reduced is not None else len(self.cloud)
            if n > core.NX_CSV_WARN and QMessageBox.question(
                    self, tr("Nagy CSV"),
                    tr('A felhő {0} pontból áll (ajánlott legfeljebb {1}). Így is mented?').format(fmt_n(n), fmt_n(core.NX_CSV_WARN))) != QMessageBox.Yes:
                return

        if self.is_potree():
            title = Path(self.in_path.text()).stem

            def pjob(progress):
                r = self.get_reduced(progress)
                core.export_potree(r, path, title, progress)
                return len(r)

            def pdone(n):
                self.msg(tr('Nézet kész: {0} ({1} pont)').format(path, fmt_n(n)))
                if QMessageBox.question(self, tr("Nézet kész"), tr("A nézet elkészült. Megnyitod?")) \
                        == QMessageBox.Yes:
                    self._start_viewer(path)

            self.run(pjob, done=pdone)
            return

        def job(progress):
            r = self.get_reduced(progress)
            core.export_cloud(r, path, progress)
            return len(r)

        self.run(job, done=lambda n: self.msg(tr("Mentve: {0} ({1} pont)").format(path, fmt_n(n))))

    # ------------------------------------------------------------------ STL
    # ------------------------------------------------------------------ megtekintés
    def _start_viewer(self, folder: str):
        self._servers.append(core.open_potree(folder, hidden=True))
        self.msg(tr('Nézet megnyitva: {0}').format(folder))

    def _stop_preview(self):
        import shutil
        if self._preview_proc is not None:
            if self._preview_proc.poll() is None:
                self._preview_proc.kill()
                self._preview_proc.wait(5)
            self._preview_proc = None
        if self._preview_dir:
            shutil.rmtree(self._preview_dir, ignore_errors=True)
            self._preview_dir, self._preview_key = None, None

    def view_reduced(self):
        if self.cloud is None:
            return
        key = (self.in_path.text().strip(), round(self.voxel_m(), 9), id(self.cloud), len(self.cloud))  # tisztítás után új
        if key == self._preview_key and self._preview_dir and core.is_potree_view(self._preview_dir):
            if self._preview_proc is not None and self._preview_proc.poll() is None:
                self._preview_proc.kill()
            self._preview_proc = core.open_potree(self._preview_dir, hidden=True)
            self.msg(tr("Előnézet megnyitva."))
            return
        self._stop_preview()
        self._preview_seq += 1
        folder = str(core.preview_root() / f"{os.getpid()}_{self._preview_seq}")
        title = Path(key[0]).stem + tr(" (előnézet)")

        def job(progress):
            r = self.get_reduced(progress)
            core.export_potree(r, folder, title, progress)
            return len(r)

        def done(n):
            self._preview_dir, self._preview_key = folder, key
            self._preview_proc = core.open_potree(folder, hidden=True)
            self.msg(tr('Előnézet megnyitva ({0} pont, rács {1:.2f} mm).').format(fmt_n(n), key[1] * 1000))

        self.run(job, done=done)

    def open_saved_view(self):
        start = self.out_path.text().strip() if self.is_potree() else ""
        d = QFileDialog.getExistingDirectory(self, tr("Nézet mappája"), start)
        if not d:
            return
        if not core.is_potree_view(d):
            QMessageBox.warning(self, tr("Nem nézetmappa"), tr('{0}\nnem a program által mentett nézet.').format(d))
            return
        self._start_viewer(d)

    def closeEvent(self, event):
        import shutil
        if self._srv_want and not self._quitting and self._tray is not None:
            # a szerver tovább fut: az ablak csak a tálcára kerül
            event.ignore()
            self.hide()
            if not getattr(self, "_tray_told", False):
                self._tray_told = True
                self._tray.showMessage(tr("Point Cloud Hoster"), tr("A hálózati szerver fut."),
                                       QSystemTrayIcon.Information, 4000)
            return
        if self._srv_want:
            self.stop_server()
        for p in self._servers + ([self._preview_proc] if self._preview_proc else []):
            if p.poll() is None:
                p.kill()
        for p in self._servers + ([self._preview_proc] if self._preview_proc else []):
            try:
                p.wait(5)
            except Exception:  # noqa: BLE001
                pass
        root = core.preview_root()
        if root.exists():
            for d in root.glob(f"{os.getpid()}_*"):
                shutil.rmtree(d, ignore_errors=True)
        super().closeEvent(event)

    def update_stl_plan(self):
        if self.cloud is None or self.spacing <= 0:
            return
        pl = core.plan_stl(len(self.cloud), self.spacing, self.stl_tol.value() / 1000)
        mins = pl["seconds"] / 60
        t = tr("kevesebb mint 1 perc") if mins < 1 else (tr("≈ {0:.0f} perc").format(mins) if mins < 90 else tr('≈ {0:.1f} óra').format(mins / 60))
        txt = (tr('Mintavétel {0:.1f} mm · ≈ {1} pont · {2} csempe · várható idő: <b>{3}</b>').format(pl['voxel'] * 1000, fmt_n(pl['points']), pl['tiles'], t))
        for w in pl["warnings"]:
            txt += f"<br><span style='color:#b45309'>⚠ {w}</span>"
        self.lbl_stl_plan.setText(txt)

    def save_stl(self):
        path = self.stl_path.text().strip()
        if self.cloud is None or not self.check_target(path):
            return
        tol = self.stl_tol.value() / 1000
        pl = core.plan_stl(len(self.cloud), self.spacing, tol)
        if pl["seconds"] > 20 * 60 and QMessageBox.question(
                self, tr("Hosszú számítás"),
                tr('Ezzel a pontossággal a háló készítése kb. {0:.0f} percig tart ({1} csempe). Durvább pontossággal sokkal gyorsabb.\n\nElindítod?').format(pl['seconds'] / 60, pl['tiles'])) != QMessageBox.Yes:
            return
        origin, scale = self.chk_origin.isChecked(), 1000.0 if self.chk_mm.isChecked() else 1.0
        cloud, spacing = self.cloud, self.spacing
        self.lbl_stl_result.setText("")

        def job(progress):
            return core.export_stl(cloud, path, tol, spacing, origin, scale, progress)

        def done(res):
            ok = res["p95"] <= tol
            color = "#15803d" if ok else "#b45309"
            mark = "✓" if ok else "⚠"
            self.lbl_stl_result.setText(
                tr("<span style='color:{0}'><b>{1} {2} háromszög</b> · a pontok {3:.1f}%-a {4:.1f} mm-en belül · 95%-os eltérés {5:.1f} mm, medián {6:.1f} mm</span>").format(color, mark, fmt_n(res['triangles']), res['within'] * 100, tol * 1000, res['p95'] * 1000, res['p50'] * 1000))
            self.msg(tr('STL mentve: {0} – {1} háromszög, {2} csempe, 95%-os eltérés {3:.2f} mm, {4:.1f} perc').format(path, fmt_n(res['triangles']), res['tiles'], res['p95'] * 1000, res['seconds'] / 60))
            if not ok:
                self.msg(tr("Figyelem: a kért pontosság nem mindenhol teljesült (zajos vagy hiányos részek, "
                         "vagy a pontköznél finomabb tűrés)."))

        self.run(job, done=done)

    # ------------------------------------------------------------------ hálózati szerver
    def _build_server_card(self, parent):
        cs = self._card(parent, "", tr("Hálózati szerver"))
        self.lbl_srv = QLabel("")
        self.lbl_srv.setWordWrap(True)
        self.lbl_srv.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.LinksAccessibleByMouse)
        self.lbl_srv.setOpenExternalLinks(True)
        cs.addWidget(self.lbl_srv)
        cfg = netsrv.load_config()
        g = QGridLayout()
        g.setHorizontalSpacing(10)
        g.setVerticalSpacing(8)
        g.addWidget(QLabel("Port"), 0, 0)
        self.srv_port = PortSpin()
        self.srv_port.setValue(int(cfg.get("port") or netsrv.DEFAULT_PORT))
        g.addWidget(self.srv_port, 0, 1)
        g.addWidget(QLabel(tr("Jelszó")), 1, 0)
        self.srv_pw = QLineEdit()
        self.srv_pw.setEchoMode(QLineEdit.Password)
        g.addWidget(self.srv_pw, 1, 1)
        g.addWidget(QLabel(tr("Mappa")), 2, 0)
        r = QHBoxLayout()
        self.srv_lib = QLineEdit(cfg.get("library") or "")
        self.srv_lib.setPlaceholderText(tr("Megosztott mappa"))
        b = QPushButton("…")
        b.setFixedWidth(36)
        b.clicked.connect(self._pick_srv_lib)
        r.addWidget(self.srv_lib, 1)
        r.addWidget(b)
        g.addLayout(r, 2, 1)
        g.setColumnStretch(1, 1)
        for wdg in (self.srv_port, self.srv_pw, self.srv_lib, b):
            wdg.setMinimumHeight(34)
        cs.addLayout(g)
        self.srv_auto = QCheckBox(tr("Automatikus indítás"))
        self.srv_auto.setChecked(bool(cfg.get("autostart", True)))
        self.srv_dl = QCheckBox(tr("Letöltés engedélyezése"))
        self.srv_dl.setChecked(bool(cfg.get("allow_download")))
        self.srv_https = QCheckBox(tr("HTTPS (titkosított kapcsolat)"))
        self.srv_https.setChecked(bool(cfg.get("https", True)))
        cs.addWidget(self.srv_auto)
        cs.addWidget(self.srv_dl)
        cs.addWidget(self.srv_https)
        r = QHBoxLayout()
        self.b_srv_start = QPushButton(tr("Indítás"))
        self.b_srv_start.setObjectName("primary")
        self.b_srv_start.clicked.connect(self.start_server)
        self.b_srv_stop = QPushButton(tr("Leállítás"))
        self.b_srv_stop.clicked.connect(self._stop_clicked)
        b_fw = QPushButton(tr("Tűzfal / hálózat…"))
        b_fw.clicked.connect(self._open_firewall)
        b_tls = QPushButton("HTTPS…")
        b_tls.clicked.connect(self._open_https)
        r.addWidget(self.b_srv_start)
        r.addWidget(self.b_srv_stop)
        r.addStretch(1)
        r.addWidget(b_tls)
        r.addWidget(b_fw)
        cs.addLayout(r)
        self.lbl_srv_hint = QLabel(tr("Módosított beállítások: az Alkalmazás gombbal lépnek életbe (a szerver újraindul)."))
        self.lbl_srv_hint.setWordWrap(True)
        self.lbl_srv_hint.setStyleSheet("color:#b45309")
        self.lbl_srv_hint.hide()
        cs.addWidget(self.lbl_srv_hint)
        self.srv_port.valueChanged.connect(lambda *_: self._server_edited())
        self.srv_pw.textChanged.connect(lambda *_: self._server_edited())
        self.srv_lib.textChanged.connect(lambda *_: self._server_edited())
        for c in (self.srv_auto, self.srv_dl, self.srv_https):
            c.toggled.connect(lambda *_: self._server_edited())

    def _server_form(self) -> dict:
        """A felületen beállított értékek (a jelszó nélkül)."""
        return dict(port=self.srv_port.value(), library=self.srv_lib.text().strip().strip('"').strip(),
                    allow_download=self.srv_dl.isChecked(), https=self.srv_https.isChecked())

    def _server_edited(self):
        """Módosítás a kártyán: az automatikus indítás azonnal mentődik, a többi álló szervernél szintén;
        futó szervernél az Alkalmazás gombbal lép életbe."""
        cfg = netsrv.load_config()
        new = dict(cfg, autostart=self.srv_auto.isChecked())
        if not self._srv_want:
            new.update(self._server_form())
        if new != cfg:
            netsrv.save_config(new)
        self._update_server_hint()

    def _update_server_hint(self):
        cfg = netsrv.load_config()
        form = self._server_form()
        self.lbl_srv_hint.setVisible(bool(self._srv_pid()) and (
            bool(self.srv_pw.text()) or any(cfg.get(k) != v for k, v in form.items())))

    def _pick_srv_lib(self):
        d = QFileDialog.getExistingDirectory(self, tr("Megosztott mappa"), self.srv_lib.text().strip())
        if d:
            self.srv_lib.setText(d)

    def _srv_pid(self) -> int:
        if self._srv_proc is not None and self._srv_proc.poll() is None:
            return self._srv_proc.pid
        st = netsrv.read_state()
        return int(st.get("pid") or 0) if netsrv.server_alive(st) else 0

    def _init_server(self):
        self.srv_timer = QTimer(self)
        self.srv_timer.timeout.connect(self._watch_server)
        self.srv_timer.start(2000)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self._tray = QSystemTrayIcon(self.windowIcon(), self)
            self._tray.setToolTip(tr("Point Cloud Hoster"))
            m = QMenu()
            m.addAction(tr("Megnyitás"), self._show_from_tray)
            m.addSeparator()
            m.addAction(tr("Szerver leállítása és kilépés"), self._quit_all)
            self._tray.setContextMenu(m)
            self._tray.activated.connect(
                lambda r: self._show_from_tray() if r in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick) else None)
        cfg = netsrv.load_config()
        if netsrv.server_alive() or netsrv.leftover_pid():
            self._srv_want = True        # egy korábbi indításból még fut: átvesszük a felügyeletét
            self.msg(tr("Hálózati szerver: fut."))
        elif cfg.get("autostart") and not netsrv.config_problem(cfg):
            self._launch_server()
        self._update_server_ui()

    def _show_from_tray(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _confirm_stop(self) -> bool:
        """Futó feldolgozás mellett a leállítás vagy újraindítás megerősítést kér."""
        if not (self._srv_pid() and netsrv.jobs_active()):
            return True
        return QMessageBox.question(
            self, tr("Hálózati szerver"),
            tr("A szerveren feldolgozás fut vagy várakozik, ez most megszakadna. Folytatod?")) == QMessageBox.Yes

    def _stop_clicked(self):
        if self._confirm_stop():
            self.stop_server()

    def _quit_all(self):
        if not self._confirm_stop():
            return
        self._quitting = True
        self.close()
        QApplication.quit()

    def _collect_server_config(self) -> tuple[dict, str]:
        """(új beállítások, hiba): még nem ment, hogy hibánál a futó szerver beállításai érintetlenek maradjanak."""
        cfg = netsrv.load_config()
        pw = self.srv_pw.text()
        if pw:
            if len(pw) < 6:
                return cfg, tr("A jelszó legyen legalább 6 karakter.")
            cfg["pw_salt"], cfg["pw_hash"] = netsrv.hash_password(pw)
        cfg.update(self._server_form(), autostart=self.srv_auto.isChecked())
        return cfg, netsrv.config_problem(cfg)

    def start_server(self):
        """Indítás, vagy futó szervernél a módosított beállítások alkalmazása (újraindítás)."""
        self.srv_port.interpretText()
        cfg, prob = self._collect_server_config()
        port = cfg["port"]
        # minden ellenőrzés a futó szerver leállítása előtt, hogy hibánál az tovább működjön
        if not prob:
            own = {netsrv.read_state().get("pid")} if netsrv.leftover_pid() else set()
            prob = winsafe.port_error(port, cfg.get("bind") or "0.0.0.0", own)
        if not prob and cfg.get("https") and cfg.get("tls_mode") == "own":
            from . import tls
            try:
                tls.server_context(cfg)
            except RuntimeError as ex:
                prob = str(ex)
        if prob:
            QMessageBox.warning(self, tr("Hálózati szerver"), prob)
            return
        if not self._confirm_stop():
            return
        netsrv.save_config(cfg)
        self.srv_lib.setText(cfg["library"])
        self.srv_pw.clear()
        self._restart_server(port)

    def _restart_server(self, port: int):
        """A mentett beállításokkal indítja (újra) a szervert."""
        self._kill_server()
        self._srv_restarts = []
        self._launch_server()
        self.msg(tr('Hálózati szerver indítása a {0}-as porton…').format(port))
        self._update_server_ui()

    def _launch_server(self):
        self._srv_stale = 0.0
        st = netsrv.state_path()
        st.unlink(missing_ok=True)
        self._srv_want = True
        self._srv_proc = subprocess.Popen(
            netsrv.self_command("--server"), creationflags=0x08000000)   # CREATE_NO_WINDOW
        self._srv_started = time.time()

    def _kill_server(self):
        netsrv.kill_ours(netsrv.read_state())
        if self._srv_proc is not None:
            if self._srv_proc.poll() is None:     # még indul: a saját, nyitott handle-ünk, a pid nem lehet másé
                winsafe.kill_own(self._srv_proc.pid, winsafe.process_started(self._srv_proc.pid))
            try:
                self._srv_proc.wait(5)
            except Exception:  # noqa: BLE001
                pass
        self._srv_proc = None
        netsrv.state_path().unlink(missing_ok=True)

    def stop_server(self):
        self._srv_want = False
        self._kill_server()
        self.msg(tr("Hálózati szerver leállítva."))
        self._server_edited()        # a még nem alkalmazott módosítások is megmaradjanak
        self._update_server_ui()

    def _watch_server(self):
        """Felügyelet: ha a szervernek futnia kellene, de leállt, újraindítjuk."""
        if self._srv_want and not self._srv_pid():
            st = netsrv.read_state()
            starting = self._srv_proc is not None and self._srv_proc.poll() is None
            if starting and time.time() - getattr(self, "_srv_started", 0) < 20:
                pass                                     # még indul (szívverés még nincs)
            elif self._srv_proc is None and netsrv.leftover_pid() \
                    and time.time() - (self._srv_stale or time.time()) < 20:
                # átvett szerver friss életjel nélkül (pl. alvás után): előbb várunk rá
                self._srv_stale = self._srv_stale or time.time()
            elif (self._srv_proc is not None and self._srv_proc.poll() == netsrv.EXIT_CONFIG) \
                    or st.get("state") == "error":
                self._srv_want = False
                self._srv_proc = None
                err = st.get("error") or tr("A szerver nem indult el.")
                self.msg(tr("Hálózati szerver: ") + err)
                self._show_if_hidden()
                QMessageBox.warning(self, tr("Hálózati szerver"), err)
            else:
                now = time.time()
                self._srv_restarts = [t for t in self._srv_restarts if now - t < 600] + [now]
                if len(self._srv_restarts) > 20:
                    self._srv_want = False
                    self.msg(tr("Hálózati szerver: ismételt leállás, automatikus újraindítás felfüggesztve. "
                             "Napló: ") + str(netsrv.log_path()))
                    self._show_if_hidden()
                else:
                    self._kill_server()
                    self.msg(tr("Hálózati szerver: újraindítás…"))
                    self._launch_server()
        elif self._srv_want:
            self._srv_stale = 0.0
        self._update_server_ui()

    def _show_if_hidden(self):
        """Ha a szerver végleg leállt, a tálcaikon eltűnik: a tálcára rejtett ablak ne maradjon elérhetetlen."""
        if not self.isVisible():
            self._show_from_tray()

    def _update_server_ui(self):
        self._update_server_hint()
        pid = self._srv_pid()
        cfg = netsrv.load_config()
        self.srv_pw.setPlaceholderText(tr("•••••• (beállítva)") if cfg.get("pw_hash")
                                       else tr("min. 6 karakter"))
        if pid:
            st = netsrv.read_state()
            port = st.get("port")
            sch = st.get("scheme") or "http"
            links = " · ".join(f"<a href='{sch}://{a}:{port}/'>{sch}://{a}:{port}/</a>"
                               for a in (st.get("addresses") or [tr("<gépnév>")]))
            lock = "🔒 " if sch == "https" else tr("<span style='color:#b45309'>titkosítatlan</span> · ")
            self.lbl_srv.setText(f"<span style='color:#15803d'>●</span> <b>" + tr("Fut") + f"</b> · {lock}{links}")
            self.b_srv_start.setText(tr("Alkalmazás"))
            self.b_srv_stop.setEnabled(True)
            if self._tray is not None:
                self._tray.setToolTip(tr('Point Cloud Hoster – szerver fut ({0}-as port)').format(port))
                self._tray.show()
        else:
            txt = tr("indul…") if self._srv_want else tr("leállítva")
            self.lbl_srv.setText(f"<span style='color:#9ca3af'>●</span> <b>{txt.capitalize()}</b>")
            self.b_srv_start.setText(tr("Indítás"))
            self.b_srv_stop.setEnabled(self._srv_want)
            if self._tray is not None and not self._srv_want:
                self._tray.hide()

    def _open_https(self):
        from .https_dialog import HttpsDialog
        before = self._tls_state()
        HttpsDialog(self).exec()
        cfg = netsrv.load_config()
        # új tanúsítványkiadónál a Mégse után is újra kell indulnia: a futó szerver még a régit használja
        if self._tls_state() != before and self._srv_pid() and cfg.get("https") and self._confirm_stop():
            QMessageBox.information(self, tr("Hálózati szerver"), tr("A HTTPS beállítás megváltozott, a szerver újraindul."))
            self._restart_server(cfg["port"])

    @staticmethod
    def _tls_state() -> tuple:
        from . import tls
        cfg, ca = netsrv.load_config(), tls.ca_cert_path()
        return (*(cfg.get(k) for k in ("tls_mode", "tls_cert", "tls_key")), ca.read_bytes() if ca.exists() else b"")

    def _open_firewall(self):
        from .firewall import FirewallDialog
        before = netsrv.load_config().get("bind")
        FirewallDialog(self, self.srv_port.value()).exec()
        cfg = netsrv.load_config()
        after = cfg.get("bind")
        if after != before:
            self.msg(tr('Szerver figyelő címe: {0}.').format(after))
            if self._srv_pid() and self._confirm_stop():
                QMessageBox.information(self, tr("Hálózati szerver"), tr("A figyelő cím megváltozott, a szerver újraindul."))
                self._restart_server(cfg["port"])


STYLE = """
* { font-family: 'Segoe UI'; font-size: 10pt; color: #1f2937; }
QMainWindow, QWidget#leftCol { background: #f3f5f9; }
QScrollArea { background: transparent; }
QFrame#card { background: #ffffff; border: 1px solid #e3e7ee; border-radius: 12px; }
QFrame#card QLabel, QFrame#card QCheckBox { background: transparent; }
QLabel#appTitle { font-size: 17pt; font-weight: 600; }
QLabel#cardTitle { font-size: 12pt; font-weight: 600; }
QLabel#muted { color: #6b7280; }
QLabel#pill { background: #e0e7ff; color: #3730a3; border-radius: 10px; padding: 3px 10px; font-weight: 600; }
QFrame#card QLabel#badge { background: #2563eb; color: white; border-radius: 12px; font-weight: 700;
               min-width: 24px; max-width: 24px; min-height: 24px; max-height: 24px; }
QFrame#tile { background: #f8fafc; border: 1px solid #edf1f7; border-radius: 10px; }
QLabel#tileCaption { color: #6b7280; font-size: 8pt; font-weight: 600; letter-spacing: 0.5px; }
QLabel#tileValue { font-size: 13pt; font-weight: 600; }
QPushButton { background: #ffffff; border: 1px solid #d1d5db; border-radius: 8px; padding: 7px 14px; }
QPushButton:hover { background: #f3f4f6; border-color: #c4c9d2; }
QPushButton:pressed { background: #e5e7eb; }
QPushButton#primary { background: #2563eb; color: white; border: 1px solid #2563eb; font-weight: 600; }
QPushButton#primary:hover { background: #1d4ed8; border-color: #1d4ed8; }
QPushButton:disabled, QPushButton#primary:disabled { background: #f3f4f6; color: #9ca3af; border-color: #e5e7eb; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
    background: #ffffff; border: 1px solid #d1d5db; border-radius: 8px; padding: 6px 8px; }
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus { border: 1px solid #2563eb; }
QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled { background: #f9fafb; color: #9ca3af; }
QComboBox::drop-down { border: none; width: 24px; }
QSlider::groove:horizontal { height: 6px; background: #e5e7eb; border-radius: 3px; }
QSlider::sub-page:horizontal { background: #2563eb; border-radius: 3px; }
QSlider::sub-page:horizontal:disabled { background: #cbd5e1; }
QSlider::handle:horizontal { background: #ffffff; border: 2px solid #2563eb; width: 14px; height: 14px;
                             margin: -6px 0; border-radius: 9px; }
QSlider::handle:horizontal:disabled { border-color: #cbd5e1; }
QProgressBar { background: #e5e7eb; border: none; border-radius: 4px; }
QProgressBar::chunk { background: #2563eb; border-radius: 4px; }
QTabWidget::pane { border: none; border-top: 1px solid #e5e7eb; }
QTabBar::tab { background: transparent; border: none; padding: 8px 16px; color: #6b7280; font-weight: 600; }
QTabBar::tab:selected { color: #2563eb; border-bottom: 2px solid #2563eb; }
QTabBar::tab:hover { color: #1f2937; }
QPlainTextEdit { background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 8px;
                 font-family: Consolas; font-size: 9pt; color: #374151; }
QCheckBox { spacing: 8px; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid #9ca3af; border-radius: 4px; background: #ffffff; }
QCheckBox::indicator:hover { border-color: #2563eb; }
QCheckBox::indicator:checked { background: #2563eb; border-color: #2563eb; image: url(%CHECK%); }
QToolTip { background: #111827; color: #f9fafb; border: none; padding: 6px; border-radius: 6px; }
QScrollBar:vertical { background: transparent; width: 10px; }
QScrollBar::handle:vertical { background: #d1d5db; border-radius: 5px; min-height: 30px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
"""


def _check_icon() -> str:
    """Fehér pipa ikon a jelölőnégyzethez (ideiglenes SVG fájl)."""
    import tempfile
    f = Path(tempfile.gettempdir()) / "pontfelho_ritkito_check.svg"
    if not f.exists():
        f.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16">'
                     '<path d="M3.5 8.5l3 3 6-7" fill="none" stroke="#fff" stroke-width="2.2" '
                     'stroke-linecap="round" stroke-linejoin="round"/></svg>', encoding="utf-8")
    return f.as_posix()


def apply_style(app: QApplication):
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE.replace("%CHECK%", _check_icon()))


def main():
    import sys
    winsafe.lower_priority()       # a gépen futó más szolgáltatások kapjanak előnyt
    app = QApplication(sys.argv)
    # a Qt saját szövegei (Igen/Nem/Mégse gombok, szövegmező-menük) a program nyelvén
    from PySide6.QtCore import QLibraryInfo, QLocale, QTranslator
    from .i18n import LANG
    QLocale.setDefault(QLocale(QLocale.Hungarian if LANG == "hu" else QLocale.English))
    qt_tr = QTranslator(app)
    if qt_tr.load(f"qtbase_{LANG}", QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
        app.installTranslator(qt_tr)
    apply_style(app)
    app.setQuitOnLastWindowClosed(False)
    w = MainWindow()
    w.show()
    app.lastWindowClosed.connect(lambda: None if w._srv_want else app.quit())
    sys.exit(app.exec())
