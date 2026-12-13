"""Pontfelhő Ritkító – egyszerű grafikus felület."""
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
from . import __version__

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
    m = re.match(r"The container lists (\d+) setup entries; points are not assigned", w)
    if m:
        return (f"a fájlban {m.group(1)} szkennerállás van; a pontok egy közös felhőként töltődnek be "
                "(ritkításhoz és exporthoz ez nem gond).")
    if w.startswith("Scan poses and bounds are not read"):
        return ("az állások pozíciói nem kerülnek át, a pontok a fájl közös (regisztrált) "
                "koordinátarendszerében vannak.")
    return w


def fmt_n(n: int) -> str:
    return f"{n:,}".replace(",", " ")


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


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Pontfelhő Ritkító {__version__}")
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
        t = QLabel("Pontfelhő Ritkító")
        t.setObjectName("appTitle")
        sub = QLabel("Pontfelhő ritkítás, böngészős nézet és STL háló – LGSX, E57, LAS/LAZ, PTS, PLY")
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
        c1 = self._card(left, "1", "Forrás")
        r = QHBoxLayout()
        self.in_path = QLineEdit()
        self.in_path.setPlaceholderText("Válassz pontfelhőt: LGSX, E57, LAS/LAZ, PTS, PLY, XYZ …")
        b_in = QPushButton("Tallózás…")
        b_in.clicked.connect(self.pick_input)
        r.addWidget(self.in_path, 1)
        r.addWidget(b_in)
        c1.addLayout(r)
        r = QHBoxLayout()
        r.addStretch(1)
        self.b_load = QPushButton("Beolvasás és sűrűség mérése")
        self.b_load.setObjectName("primary")
        self.b_load.clicked.connect(self.load)
        r.addWidget(self.b_load)
        c1.addLayout(r)
        self.lbl_info = self._muted("Még nincs beolvasott fájl.")
        self.lbl_info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        c1.addWidget(self.lbl_info)

        # 2. tisztítás: lebegő pontok
        cc = self._card(left, "2", "Tisztítás (nem kötelező)")
        self.chk_sparse = QCheckBox("Ritka területek törlése – ahol a pontsűrűség jóval kisebb a jellemzőnél")
        self.chk_sparse.setToolTip("Zajfátyol, üvegen/tükrön át mért pontok, a szélek ritka szóródása. Vigyázat: "
                                   "a szkennertől távoli részek természetesen ritkábbak – kis küszöbbel kezdd.")
        cc.addWidget(self.chk_sparse)
        r = QHBoxLayout()
        r.addSpacing(22)
        r.addWidget(QLabel("Küszöb"))
        self.sparse_frac = QSlider(Qt.Horizontal)
        self.sparse_frac.setRange(1, 90)
        self.sparse_frac.setValue(10)
        self.sparse_frac.setMaximumWidth(220)
        self.sparse_frac.setToolTip("Az a pont törlődik, amelynek környezetében a pontsűrűség kisebb, mint a "
                                    "felhő jellemző (medián) sűrűségének ennyi százaléka.")
        self.lbl_sparse_frac = QLabel()
        self.sparse_frac.valueChanged.connect(
            lambda v: self.lbl_sparse_frac.setText(f"a jellemző sűrűség {v}%-a alatt"))
        self.sparse_frac.valueChanged.emit(self.sparse_frac.value())
        r.addWidget(self.sparse_frac)
        r.addWidget(self.lbl_sparse_frac)
        r.addSpacing(12)
        r.addWidget(QLabel("Környezet"))
        self.sparse_cell = QDoubleSpinBox()
        self.sparse_cell.setDecimals(1)
        self.sparse_cell.setRange(0, 500)
        self.sparse_cell.setValue(0)
        self.sparse_cell.setSuffix(" cm")
        self.sparse_cell.setSpecialValueText("automatikus")
        self.sparse_cell.setToolTip("Mekkora területen méri a sűrűséget (rácskocka; a vizsgált környezet ennek "
                                    "kb. háromszorosa). Automatikus: kb. 200 pont jut egy pont környezetére.")
        r.addWidget(self.sparse_cell)
        r.addStretch(1)
        cc.addLayout(r)
        self.chk_floating = QCheckBox("Lebegő pontok törlése – a falhoz, plafonhoz, padlóhoz nem kapcsolódó "
                                      "pontok és csoportok")
        self.chk_floating.setChecked(True)
        self.chk_floating.setToolTip("Por, zaj, mozgó emberek/tárgyak nyomai. Ami bármin keresztül a "
                                     "szerkezethez ér, megmarad.")
        cc.addWidget(self.chk_floating)
        r = QHBoxLayout()
        r.addSpacing(22)
        r.addWidget(QLabel("Kapcsolódási távolság"))
        self.clean_link = QDoubleSpinBox()
        self.clean_link.setDecimals(1)
        self.clean_link.setRange(0.5, 200)
        self.clean_link.setValue(10.0)
        self.clean_link.setSuffix(" cm")
        self.clean_link.setToolTip("Az ennél közelebbi pontok összetartoznak. Nagyobb érték: kevesebb valódi "
                                   "vékony elem (kábel, cső) szakad le, de a felülethez nagyon közeli zaj megmarad.")
        r.addWidget(self.clean_link)
        r.addSpacing(12)
        r.addWidget(QLabel("Legkisebb önálló csoport"))
        self.clean_min = QSpinBox()
        self.clean_min.setRange(1, 2_000_000_000)
        self.clean_min.setSingleStep(1000)
        self.clean_min.setValue(1000)
        self.clean_min.setSuffix(" pont")
        self.clean_min.setGroupSeparatorShown(True)
        self.clean_min.setToolTip("A szerkezethez nem kapcsolódó csoport csak akkor marad meg, ha legalább "
                                  "ennyi pontból áll. Beolvasáskor a program javasol értéket (a felhő 0,5%-a).")
        r.addWidget(self.clean_min)
        r.addStretch(1)
        cc.addLayout(r)
        r = QHBoxLayout()
        self.b_clean = QPushButton("Tisztítás")
        self.b_clean.setEnabled(False)
        self.b_clean.clicked.connect(self.clean_floating)
        self.b_unclean = QPushButton("Visszaállítás")
        self.b_unclean.setToolTip("A tisztítás előtti felhő visszaállítása.")
        self.b_unclean.setEnabled(False)
        self.b_unclean.clicked.connect(self.undo_clean)
        r.addWidget(self.b_clean)
        r.addWidget(self.b_unclean)
        r.addStretch(1)
        cc.addLayout(r)
        self.lbl_clean = self._muted("Beolvasás után használható. Előbb a ritka területek, aztán a lebegő pontok "
                                     "törlődnek. A ritkítás és az export a tisztított felhőből dolgozik.")
        cc.addWidget(self.lbl_clean)

        # 3. sűrűség + megtekintés
        c2 = self._card(left, "3", "Új pontsűrűség")
        r = QHBoxLayout()
        r.addWidget(QLabel("Rácsméret"))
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
        self.lbl_target = self._muted("Beolvasás után állítható.")
        c2.addWidget(self.lbl_target)
        r = QHBoxLayout()
        self.b_view = QPushButton("Megnézés böngészőben")
        self.b_view.setToolTip("A beállított rácsmérettel ritkított felhőt megnyitja a böngészőben "
                               "(forgatás, nagyítás, mérés). Nem kell előtte menteni.")
        self.b_view.setEnabled(False)
        self.b_view.clicked.connect(self.view_reduced)
        b_open_view = QPushButton("Mentett nézet megnyitása…")
        b_open_view.setToolTip("Egy korábban „Potree webes nézet” formátumban mentett mappa megnyitása.")
        b_open_view.clicked.connect(self.open_saved_view)
        r.addWidget(self.b_view)
        r.addWidget(b_open_view)
        r.addStretch(1)
        c2.addLayout(r)
        c2.addWidget(self._muted("A nézet csak ezen a gépen fut, semmit nem tölt fel. "
                                 "A program bezárásakor bezárul."))

        # 3. exportálás
        c3 = self._card(left, "4", "Exportálás")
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
        b_out = QPushButton("Tallózás…")
        b_out.clicked.connect(self.pick_output)
        form.addWidget(QLabel("Formátum"), 0, 0)
        form.addWidget(self.out_fmt, 0, 1, 1, 2)
        form.addWidget(QLabel("Kimenet"), 1, 0)
        form.addWidget(self.out_path, 1, 1)
        form.addWidget(b_out, 1, 2)
        form.setColumnStretch(1, 1)
        lp.addLayout(form)
        r = QHBoxLayout()
        r.addStretch(1)
        self.b_save = QPushButton("Ritkított felhő mentése")
        self.b_save.setObjectName("primary")
        self.b_save.setEnabled(False)
        self.b_save.clicked.connect(self.save_cloud)
        r.addWidget(self.b_save)
        lp.addLayout(r)
        lp.addWidget(self._muted(
            "<b>TruView</b>: csak LGS/LGSX-et nyit meg, ezt csak a Leica Cyclone tud írni. Mentsd <b>E57</b>-be, "
            "és a Cyclone REGISTER 360 PLUS-ból publikáld LGSX-ként. Licenc nélküli alternatíva: "
            "<b>Potree webes nézet</b>.<br><b>NX</b>: felülethez az <b>STL háló</b> fül (File › Import › STL), "
            "kevés ponthoz a <b>CSV</b> (File › Import › Points from File)."))
        lp.addStretch(1)
        self.tabs.addTab(tp, "Pontfelhő")

        # -- STL fül
        ts = QWidget()
        ls = QVBoxLayout(ts)
        ls.setContentsMargins(0, 10, 0, 0)
        ls.setSpacing(10)
        r = QHBoxLayout()
        r.addWidget(QLabel("Pontosság (megengedett eltérés)"))
        self.stl_tol = QDoubleSpinBox()
        self.stl_tol.setDecimals(1)
        self.stl_tol.setRange(0.5, 1000)
        self.stl_tol.setValue(10.0)
        self.stl_tol.setSuffix(" mm")
        self.stl_tol.setMinimumWidth(110)
        self.stl_tol.setToolTip("A háló legfeljebb ennyivel térhet el a pontoktól (a pontok 95%-ánál). "
                                "A mintavételt, a felület részletességét és a háromszögszámot a program "
                                "ebből és a mért pontsűrűségből állítja be.")
        self.stl_tol.valueChanged.connect(self.update_stl_plan)
        r.addWidget(self.stl_tol)
        r.addStretch(1)
        ls.addLayout(r)
        self.lbl_stl_plan = self._muted("Beolvasás után a program kiszámolja a háló beállításait.")
        ls.addWidget(self.lbl_stl_plan)
        self.chk_origin = QCheckBox("Origóba tolás (ajánlott, főleg geodéziai koordinátáknál)")
        self.chk_origin.setChecked(True)
        self.chk_mm = QCheckBox("Méter → milliméter (×1000, NX-hez és 3D nyomtatáshoz)")
        ls.addWidget(self.chk_origin)
        ls.addWidget(self.chk_mm)
        r = QHBoxLayout()
        r.addWidget(QLabel("Kimenet"))
        self.stl_path = QLineEdit()
        b_stl_p = QPushButton("Tallózás…")
        b_stl_p.clicked.connect(self.pick_stl)
        r.addWidget(self.stl_path, 1)
        r.addWidget(b_stl_p)
        ls.addLayout(r)
        r = QHBoxLayout()
        self.lbl_stl_result = QLabel("")
        self.lbl_stl_result.setWordWrap(True)
        r.addWidget(self.lbl_stl_result, 1)
        self.b_stl = QPushButton("STL mentése")
        self.b_stl.setObjectName("primary")
        self.b_stl.setEnabled(False)
        self.b_stl.clicked.connect(self.save_stl)
        r.addWidget(self.b_stl, 0, Qt.AlignTop)
        ls.addLayout(r)
        ls.addStretch(1)
        self.tabs.addTab(ts, "STL háló")
        left.addStretch(1)

        # ---------------- jobb oszlop: áttekintés + folyamat
        right = QVBoxLayout()
        right.setSpacing(14)
        body.addLayout(right, 2)
        co = self._card(right, "", "Áttekintés")
        g = QGridLayout()
        g.setSpacing(10)
        self.t_points = self._tile(g, 0, 0, "PONTOK")
        self.t_spacing = self._tile(g, 0, 1, "ÁTLAGOS PONTKÖZ")
        self.t_extent = self._tile(g, 1, 0, "KITERJEDÉS")
        self.t_reduced = self._tile(g, 1, 1, "RITKÍTVA")
        co.addLayout(g)
        self._build_server_card(right)
        cp = self._card(right, "", "Folyamat")
        self.lbl_status = self._muted("Válassz egy pontfelhőt a kezdéshez.")
        cp.addWidget(self.lbl_status)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        cp.addWidget(self.bar)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(500)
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
            self.msg("HIBA: " + err)
            QMessageBox.critical(self, "Hiba", err)

        worker.finished.connect(ok, Qt.QueuedConnection)
        worker.failed.connect(fail, Qt.QueuedConnection)
        thread.start()

    def voxel_m(self) -> float:
        return self.spin_mm.value() / 1000.0

    # ------------------------------------------------------------------ bemenet
    def pick_input(self):
        f, _ = QFileDialog.getOpenFileName(self, "Pontfelhő megnyitása", "", core.INPUT_FILTER)
        if not f:
            return
        self.in_path.setText(f)
        self.suggest_outputs()

        def job(progress):
            progress(0.0, "Fejléc olvasása…")
            try:
                return core.read_info(f)
            except Exception as ex:  # noqa: BLE001
                return ex

        def done(info):
            self.bar.setValue(0)
            self.set_status("Kész – kattints a „Beolvasás és sűrűség mérése” gombra.")
            if isinstance(info, Exception):
                self.msg("Fejléc nem olvasható: " + str(info))
                return
            self.msg(f"{Path(f).name}: {info.fmt}, {fmt_n(info.point_count)} pont")
            for wmsg in info.warnings:
                self.msg("Megjegyzés: " + translate_warning(wmsg))
            if info.point_count == 0:
                self.msg("A fájlban nem található olvasható pont – ezt a változatot a beépített olvasó nem ismeri. "
                         "Exportáld a felhőt E57-be a Cyclone-ból, és azt nyisd meg.")
            need, avail = info.point_count * 64, _free_ram()   # ~64 bájt/pont csúcs a beolvasásnál
            if avail and need > avail:
                self.msg(f"Figyelem: a beolvasáshoz kb. {need / 2**30:.0f} GB memória kellhet, most "
                         f"{avail / 2**30:.0f} GB szabad. Zárj be más programokat, különben a beolvasás "
                         "lassú lehet vagy elfogyhat a memória.")

        self.run(job, done=done)

    def load(self):
        path = self.in_path.text().strip()
        if not path or not Path(path).exists():
            QMessageBox.warning(self, "Hiányzó fájl", "Válassz ki egy létező bemeneti fájlt.")
            return

        def job(progress):
            pc = core.load_cloud(path, 1, progress)
            progress(0.97, "Pontsűrűség mérése…")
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
        self.lbl_clean.setText("Nincs tisztítva. A javasolt beállítások a felhő méretéből és sűrűségéből számolva.")
        pc = self.cloud
        ext = pc.xyz.max(axis=0) - pc.xyz.min(axis=0)
        s_mm = self.spacing * 1000
        dens = 1.0 / (self.spacing ** 2) if self.spacing > 0 else 0
        self.lbl_info.setText(
            f"{Path(self.in_path.text()).name} · ≈ {fmt_n(int(dens))} pont/m² felületen · "
            f"szín: {'van' if pc.rgb is not None else 'nincs'} · "
            f"intenzitás: {'van' if pc.intensity is not None else 'nincs'}"

        )
        self.msg(f"Beolvasva: {fmt_n(len(pc))} pont, pontköz {s_mm:.2f} mm")
        self.t_points.setText(fmt_n(len(pc)))
        self.t_spacing.setText(f"{s_mm:.2f} mm")
        self.t_extent.setText(f"{ext[0]:.1f} × {ext[1]:.1f} × {ext[2]:.1f} m")
        self.t_reduced.setText("–")
        self.stl_tol.blockSignals(True)
        self.stl_tol.setValue(max(self.stl_tol.value(), round(s_mm, 1)))
        self.stl_tol.blockSignals(False)
        self.update_stl_plan()
        self.set_status("Beolvasva. Állítsd be a rácsméretet, aztán exportálj.")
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
            QMessageBox.information(self, "Tisztítás", "Jelölj be legalább egy tisztítási módot.")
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
                parts.append(f"ritka területek: {fmt_n(st['sparse'])} pont "
                             f"(környezet {st['cell'] * 100:.1f} cm, küszöb {spa[1] * 100:.0f}%)")
            if flo:
                parts.append(f"lebegő: {fmt_n(st['floating'])} pont, {fmt_n(st['removed_groups'])} csoport")
            self.lbl_clean.setText(
                f"Törölve: <b>{fmt_n(rem)}</b> pont ({100 * rem / max(1, n0):.2f}%) – " + "; ".join(parts) +
                f". Megmaradt: {fmt_n(len(cleaned))} pont. Nézd meg a böngészőben; ha túl sok/kevés tűnt el, "
                "állíts a beállításokon és futtasd újra (mindig az eredetiből indul).")
            self.msg("Tisztítás: " + "; ".join(parts))
            self.set_status("Tisztítva. A ritkítás és az export már a tisztított felhőből dolgozik.")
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
        self.lbl_clean.setText("Visszaállítva a tisztítás előtti felhőre.")
        self.msg("Tisztítás visszavonva.")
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
        self.lbl_target.setText(f"Rácsméret: {mm:.2f} mm (legfeljebb ≈ {fmt_n(int(1e6 / mm ** 2))} pont/m²) – "
                                "engedd el a csúszkát az eredmény kiszámításához.")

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
            f"Eredeti sűrűség ({self.spacing * 1000:.2f} mm átlagos pontköz) – nincs ritkítás. "
            "Mozdítsd a csúszkát, vagy írj be nagyobb rácsméretet a ritkításhoz.")

    def preview(self):
        if self.cloud is None:
            return
        if self.is_original():
            self.reduced, self.reduced_voxel = None, -1
            self.show_original()
            return
        v = self.voxel_m()

        def job(progress):
            progress(0.2, "Ritkítás számítása…")
            r = core.voxel_downsample(self.cloud, v)
            progress(0.8, "Az új pontköz mérése…")
            s = core.estimate_spacing(r.xyz)
            progress(1.0, "Kész")
            return v, r, s

        def done(res):
            self.reduced_voxel, self.reduced, s_new = res
            n0, n1 = len(self.cloud), len(self.reduced)
            self.t_reduced.setText(f"{fmt_n(n1)}  ({100 * n1 / max(1, n0):.1f}%)")
            self.lbl_target.setText(
                f"Rácsméret: {v * 1000:.2f} mm → <b>{fmt_n(n1)}</b> pont "
                f"({100 * n1 / max(1, n0):.1f}% marad, {100 * (1 - n1 / max(1, n0)):.1f}% csökkenés)<br>"
                f"Mért átlagos pontköz: <b>{s_new * 1000:.2f} mm</b> (eredetileg {self.spacing * 1000:.2f} mm)")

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
            f, _ = QFileDialog.getSaveFileName(self, "Potree nézet mappájának neve", self.out_path.text(), "Mappa (*)")
            if f:
                self.out_path.setText(f)
            return
        f, _ = QFileDialog.getSaveFileName(self, "Mentés másként", self.out_path.text(), self.out_fmt.currentText())
        if f:
            self.out_path.setText(str(Path(f).with_suffix(self.out_ext())))

    def pick_stl(self):
        f, _ = QFileDialog.getSaveFileName(self, "STL mentése", self.stl_path.text(), "STL (*.stl)")
        if f:
            self.stl_path.setText(str(Path(f).with_suffix(".stl")))

    def check_target(self, path: str) -> bool:
        if not path:
            QMessageBox.warning(self, "Hiányzó kimenet", "Add meg a kimeneti fájlt.")
            return False
        if Path(path).resolve() == Path(self.in_path.text()).resolve():
            QMessageBox.warning(self, "Hiba", "A kimenet nem lehet azonos a bemeneti fájllal.")
            return False
        if self.is_potree() and path == self.out_path.text().strip():
            st = core.potree_target_status(path)
            if st == "foreign":
                QMessageBox.warning(self, "Foglalt mappa", f"{path}\nmár létezik, és nem korábbi Potree nézet.\n"
                                    "Adj meg új vagy üres mappát.")
                return False
            if st == "ours":
                return QMessageBox.question(self, "Felülírás",
                                            f"{path}\nmár tartalmaz egy Potree nézetet. Felülírod?") == QMessageBox.Yes
            return True
        if Path(path).exists():
            return QMessageBox.question(self, "Felülírás", f"{path}\nmár létezik. Felülírod?") == QMessageBox.Yes
        return True

    def get_reduced(self, progress):
        if self.is_original():
            return self.cloud                # nincs ritkítás: az eredeti felhő megy tovább
        v = self.voxel_m()
        if self.reduced is None or abs(self.reduced_voxel - v) > 1e-12:
            progress(0.05, "Ritkítás…")
            self.reduced, self.reduced_voxel = core.voxel_downsample(self.cloud, v), v
        return self.reduced

    def save_cloud(self):
        path = self.out_path.text().strip()
        if self.cloud is None or not self.check_target(path):
            return
        if Path(path).suffix.lower() == ".csv":
            n = len(self.reduced) if self.reduced is not None else len(self.cloud)
            if n > core.NX_CSV_WARN and QMessageBox.question(
                    self, "Sok pont az NX-hez",
                    f"A ritkított felhő {fmt_n(n)} pontból áll. Az NX minden pontot külön objektumként hoz létre, "
                    f"ezért {fmt_n(core.NX_CSV_WARN)} pont fölött nagyon lassú lehet.\n"
                    "Növeld a rácsméretet, vagy használd az STL exportot. Így is mented?") != QMessageBox.Yes:
                return

        if self.is_potree():
            title = Path(self.in_path.text()).stem

            def pjob(progress):
                r = self.get_reduced(progress)
                core.export_potree(r, path, title, progress)
                return len(r)

            def pdone(n):
                self.msg(f"Potree nézet kész: {path} ({fmt_n(n)} pont). Megnyitás: Megnyitas.bat a mappában.")
                if QMessageBox.question(self, "Potree nézet kész",
                                        "A nézet elkészült. A mappát egyben másolhatod vagy megoszthatod; "
                                        "a benne lévő Megnyitas.bat indítja.\n\nMegnyitod most a böngészőben?") \
                        == QMessageBox.Yes:
                    self._start_viewer(path)

            self.run(pjob, done=pdone)
            return

        def job(progress):
            r = self.get_reduced(progress)
            core.export_cloud(r, path, progress)
            return len(r)

        self.run(job, done=lambda n: self.msg(f"Mentve: {path} ({fmt_n(n)} pont)"))

    # ------------------------------------------------------------------ STL
    # ------------------------------------------------------------------ megtekintés
    def _start_viewer(self, folder: str):
        self._servers.append(core.open_potree(folder, hidden=True))
        self.msg(f"Nézet megnyitva a böngészőben: {folder}")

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
            self.msg("Előnézet újra megnyitva a böngészőben.")
            return
        self._stop_preview()
        self._preview_seq += 1
        folder = str(core.preview_root() / f"{os.getpid()}_{self._preview_seq}")
        title = Path(key[0]).stem + " (előnézet)"

        def job(progress):
            r = self.get_reduced(progress)
            core.export_potree(r, folder, title, progress)
            return len(r)

        def done(n):
            self._preview_dir, self._preview_key = folder, key
            self._preview_proc = core.open_potree(folder, hidden=True)
            self.msg(f"Előnézet megnyitva a böngészőben ({fmt_n(n)} pont, rács {key[1] * 1000:.2f} mm).")

        self.run(job, done=done)

    def open_saved_view(self):
        start = self.out_path.text().strip() if self.is_potree() else ""
        d = QFileDialog.getExistingDirectory(self, "Mentett Potree nézet mappája", start)
        if not d:
            return
        if not core.is_potree_view(d):
            QMessageBox.warning(self, "Nem Potree nézet",
                                f"{d}\nnem Potree nézet mappa.\n\nVálaszd ki azt a mappát, amit a program a "
                                "„Potree webes nézet (mappa)” formátummal mentett (benne van a Megnyitas.bat).")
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
                self._tray.showMessage("Pontfelhő Ritkító", "A hálózati szerver tovább fut. Leállítás: "
                                       "jobb klikk a tálcaikonon › Szerver leállítása és kilépés.",
                                       QSystemTrayIcon.Information, 6000)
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
        t = "kevesebb mint 1 perc" if mins < 1 else (f"≈ {mins:.0f} perc" if mins < 90 else f"≈ {mins / 60:.1f} óra")
        txt = (f"Automatikus beállítás: mintavétel <b>{pl['voxel'] * 1000:.1f} mm</b>-es rácson · "
               f"≈ {fmt_n(pl['points'])} munkapont · {pl['tiles']} csempe · várható idő: <b>{t}</b>.<br>"
               "A háromszögszámot a program úgy választja meg, hogy a pontok 95%-a a tűrésen belül maradjon, "
               "és ezt a végén meg is méri.")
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
                self, "Hosszú számítás",
                f"Ezzel a pontossággal a háló készítése kb. {pl['seconds'] / 60:.0f} percig tart "
                f"({pl['tiles']} csempe). Durvább pontossággal sokkal gyorsabb.\n\nElindítod?") != QMessageBox.Yes:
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
                f"<span style='color:{color}'><b>{mark} {fmt_n(res['triangles'])} háromszög</b> · a pontok "
                f"{res['within'] * 100:.1f}%-a {tol * 1000:.1f} mm-en belül · 95%-os eltérés "
                f"{res['p95'] * 1000:.1f} mm, medián {res['p50'] * 1000:.1f} mm</span>")
            self.msg(f"STL mentve: {path} – {fmt_n(res['triangles'])} háromszög, {res['tiles']} csempe, "
                     f"95%-os eltérés {res['p95'] * 1000:.2f} mm, {res['seconds'] / 60:.1f} perc")
            if not ok:
                self.msg("Figyelem: a kért pontosság nem mindenhol teljesült (zajos vagy hiányos részek, "
                         "vagy a pontköznél finomabb tűrés).")

        self.run(job, done=done)

    # ------------------------------------------------------------------ hálózati szerver
    def _build_server_card(self, parent):
        cs = self._card(parent, "", "Hálózati szerver")
        self.lbl_srv = QLabel("")
        self.lbl_srv.setWordWrap(True)
        self.lbl_srv.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.LinksAccessibleByMouse)
        self.lbl_srv.setOpenExternalLinks(True)
        cs.addWidget(self.lbl_srv)
        cfg = netsrv.load_config()
        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.addWidget(QLabel("Port"), 0, 0)
        self.srv_port = QSpinBox()
        self.srv_port.setRange(1024, 65535)
        self.srv_port.setValue(int(cfg.get("port") or netsrv.DEFAULT_PORT))
        g.addWidget(self.srv_port, 0, 1)
        g.addWidget(QLabel("Jelszó"), 1, 0)
        self.srv_pw = QLineEdit()
        self.srv_pw.setEchoMode(QLineEdit.Password)
        g.addWidget(self.srv_pw, 1, 1)
        g.addWidget(QLabel("Mappa"), 2, 0)
        r = QHBoxLayout()
        self.srv_lib = QLineEdit(cfg.get("library") or "")
        self.srv_lib.setPlaceholderText("Megosztott mappa: ide kerülnek a fájlok és a nézetek")
        b = QPushButton("…")
        b.setFixedWidth(36)
        b.clicked.connect(self._pick_srv_lib)
        r.addWidget(self.srv_lib, 1)
        r.addWidget(b)
        g.addLayout(r, 2, 1)
        g.setColumnStretch(1, 1)
        cs.addLayout(g)
        self.srv_auto = QCheckBox("A program indulásakor a szerver is induljon el")
        self.srv_auto.setChecked(bool(cfg.get("autostart", True)))
        self.srv_dl = QCheckBox("A kliensek letölthetik a fájlokat")
        self.srv_dl.setChecked(bool(cfg.get("allow_download")))
        cs.addWidget(self.srv_auto)
        cs.addWidget(self.srv_dl)
        r = QHBoxLayout()
        self.b_srv_start = QPushButton("Szerver indítása")
        self.b_srv_start.setObjectName("primary")
        self.b_srv_start.clicked.connect(self.start_server)
        self.b_srv_stop = QPushButton("Leállítás")
        self.b_srv_stop.clicked.connect(self.stop_server)
        b_fw = QPushButton("Tűzfal")
        b_fw.setToolTip("Bejövő kapcsolatok engedélyezése a Windows tűzfalon ehhez a programhoz "
                        "(helyi és tartományi hálózat; rendszergazdai jóváhagyást kér).")
        b_fw.clicked.connect(self._open_firewall)
        r.addWidget(self.b_srv_start)
        r.addWidget(self.b_srv_stop)
        r.addStretch(1)
        r.addWidget(b_fw)
        cs.addLayout(r)

    def _pick_srv_lib(self):
        d = QFileDialog.getExistingDirectory(self, "Megosztott mappa", self.srv_lib.text().strip())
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
            self._tray.setToolTip("Pontfelhő Ritkító")
            m = QMenu()
            m.addAction("Megnyitás", self._show_from_tray)
            m.addSeparator()
            m.addAction("Szerver leállítása és kilépés", self._quit_all)
            self._tray.setContextMenu(m)
            self._tray.activated.connect(
                lambda r: self._show_from_tray() if r in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick) else None)
        cfg = netsrv.load_config()
        if netsrv.server_alive():
            self._srv_want = True        # egy korábbi indításból még fut: átvesszük a felügyeletét
            self.msg("A hálózati szerver már fut – a program átvette a felügyeletét.")
        elif cfg.get("autostart") and not netsrv.config_problem(cfg):
            self._launch_server()
        self._update_server_ui()

    def _show_from_tray(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _quit_all(self):
        self._quitting = True
        self.close()
        QApplication.quit()

    def _save_server_config(self) -> str:
        cfg = netsrv.load_config()
        pw = self.srv_pw.text()
        if pw:
            if len(pw) < 6:
                return "A jelszó legyen legalább 6 karakter."
            cfg["pw_salt"], cfg["pw_hash"] = netsrv.hash_password(pw)
        cfg.update(port=self.srv_port.value(), library=self.srv_lib.text().strip(),
                   autostart=self.srv_auto.isChecked(), allow_download=self.srv_dl.isChecked())
        prob = netsrv.config_problem(cfg)
        if prob:
            return prob
        netsrv.save_config(cfg)
        self.srv_pw.clear()
        return ""

    def start_server(self):
        """Indítás, vagy futó szervernél a módosított beállítások alkalmazása (újraindítás)."""
        prob = self._save_server_config()
        if prob:
            QMessageBox.warning(self, "Hálózati szerver", prob)
            return
        if self._srv_pid():
            self._kill_server()
        port = self.srv_port.value()
        if not netsrv.port_free(port):
            QMessageBox.warning(self, "Hálózati szerver", f"A {port}-as portot már használja egy másik program. "
                                                          "Válassz másik portot.")
            return
        self._srv_restarts = []
        self._launch_server()
        self.msg(f"Hálózati szerver indítása a {port}-as porton…")
        self._update_server_ui()

    def _launch_server(self):
        st = netsrv.state_path()
        st.unlink(missing_ok=True)
        self._srv_want = True
        self._srv_proc = subprocess.Popen(
            netsrv.self_command("--server"), creationflags=0x08000000)   # CREATE_NO_WINDOW
        self._srv_started = time.time()

    def _kill_server(self):
        pid = self._srv_pid()
        if pid:
            netsrv.kill_tree(pid)
        if self._srv_proc is not None:
            try:
                self._srv_proc.wait(5)
            except Exception:  # noqa: BLE001
                pass
        self._srv_proc = None
        netsrv.state_path().unlink(missing_ok=True)

    def stop_server(self):
        self._srv_want = False
        self._kill_server()
        self.msg("Hálózati szerver leállítva.")
        self._update_server_ui()

    def _watch_server(self):
        """Felügyelet: ha a szervernek futnia kellene, de leállt, újraindítjuk."""
        if self._srv_want and not self._srv_pid():
            st = netsrv.read_state()
            starting = self._srv_proc is not None and self._srv_proc.poll() is None
            if starting and time.time() - getattr(self, "_srv_started", 0) < 20:
                pass                                     # még indul (szívverés még nincs)
            elif (self._srv_proc is not None and self._srv_proc.poll() == netsrv.EXIT_CONFIG) \
                    or st.get("state") == "error":
                self._srv_want = False
                self._srv_proc = None
                err = st.get("error") or "A szerver nem indult el."
                self.msg("Hálózati szerver: " + err)
                QMessageBox.warning(self, "Hálózati szerver", err)
            else:
                now = time.time()
                self._srv_restarts = [t for t in self._srv_restarts if now - t < 600] + [now]
                if len(self._srv_restarts) > 20:
                    self._srv_want = False
                    self.msg("Hálózati szerver: túl sokszor állt le 10 percen belül – nem indítom újra. "
                             "Napló: " + str(netsrv.log_path()))
                else:
                    if self._srv_proc is not None and self._srv_proc.poll() is None:
                        netsrv.kill_tree(self._srv_proc.pid)
                    self.msg("Hálózati szerver: leállt, újraindítom…")
                    self._launch_server()
        self._update_server_ui()

    def _update_server_ui(self):
        pid = self._srv_pid()
        cfg = netsrv.load_config()
        self.srv_pw.setPlaceholderText("beállítva – írj újat a cseréhez" if cfg.get("pw_hash")
                                       else "legalább 6 karakter")
        if pid:
            st = netsrv.read_state()
            port = st.get("port")
            links = " · ".join(f"<a href='http://{a}:{port}/'>http://{a}:{port}/</a>"
                               for a in (st.get("addresses") or ["<gépnév>"]))
            self.lbl_srv.setText(f"<span style='color:#15803d'>●</span> <b>Fut</b> – a hálózatról: {links}")
            self.b_srv_start.setText("Beállítások alkalmazása")
            self.b_srv_stop.setEnabled(True)
            if self._tray is not None:
                self._tray.setToolTip(f"Pontfelhő Ritkító – szerver fut ({port}-as port)")
                self._tray.show()
        else:
            txt = "indul…" if self._srv_want else "leállítva"
            self.lbl_srv.setText(f"<span style='color:#9ca3af'>●</span> <b>{txt.capitalize()}</b> – "
                                 "jelszóval védett elérés a helyi hálózatról, a feldolgozás a szerver gépen fut.")
            self.b_srv_start.setText("Szerver indítása")
            self.b_srv_stop.setEnabled(self._srv_want)
            if self._tray is not None and not self._srv_want:
                self._tray.hide()

    def _open_firewall(self):
        import ctypes
        import sys as _sys
        exe = _sys.executable
        name = "Pontfelho Ritkito szerver"
        args = (f'/c netsh advfirewall firewall delete rule name="{name}" & '
                f'netsh advfirewall firewall add rule name="{name}" dir=in action=allow protocol=TCP '
                f'program="{exe}" profile=private,domain enable=yes')
        r = ctypes.windll.shell32.ShellExecuteW(None, "runas", "cmd.exe", args, None, 0)
        if r > 32:
            self.msg("Tűzfal-kivétel hozzáadva (helyi és tartományi hálózat). Ha a géped hálózata "
                     "„Nyilvános” besorolású, azt állítsd „Magánhálózat”-ra a Windows beállításaiban.")
        else:
            self.msg("A tűzfal-kivétel nem lett hozzáadva (a jóváhagyás elmaradt).")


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
    app = QApplication(sys.argv)
    apply_style(app)
    app.setQuitOnLastWindowClosed(False)
    w = MainWindow()
    w.show()
    app.lastWindowClosed.connect(lambda: None if w._srv_want else app.quit())
    sys.exit(app.exec())
