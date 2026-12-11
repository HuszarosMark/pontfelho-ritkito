"""Pontfelhő Ritkító – egyszerű grafikus felület."""
from __future__ import annotations

import math
import threading
import traceback
from pathlib import Path

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QGridLayout,
    QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit,
    QProgressBar, QPushButton, QSlider, QSpinBox, QVBoxLayout, QWidget,
)

from . import core
from . import __version__

SLIDER_MAX = 1000
RANGE_FACTOR = 200.0  # a csúszka a jelenlegi pontköz 1×–200×-áig állít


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
        self.resize(760, 720)
        self.cloud: core.PointCloud | None = None
        self.info: core.CloudInfo | None = None
        self.spacing = 0.0
        self.reduced: core.PointCloud | None = None
        self.reduced_voxel = -1.0
        self._jobs = []

        w = QWidget()
        root = QVBoxLayout(w)
        self.setCentralWidget(w)

        # --- bemenet
        g_in = QGroupBox("1. Bemeneti pontfelhő")
        l_in = QGridLayout(g_in)
        self.in_path = QLineEdit()
        self.in_path.setPlaceholderText("LGSX, E57, LAS/LAZ, PTS, PLY …")
        b_in = QPushButton("Tallózás…")
        b_in.clicked.connect(self.pick_input)
        self.pre_step = QSpinBox()
        self.pre_step.setRange(1, 1000)
        self.pre_step.setToolTip("Nagyon nagy fájlnál csak minden N-edik pontot olvassa be (memória kímélése).")
        self.b_load = QPushButton("Beolvasás és sűrűség mérése")
        self.b_load.clicked.connect(self.load)
        l_in.addWidget(self.in_path, 0, 0, 1, 3)
        l_in.addWidget(b_in, 0, 3)
        l_in.addWidget(QLabel("Előritkítás beolvasáskor (minden N-edik pont):"), 1, 0, 1, 2)
        l_in.addWidget(self.pre_step, 1, 2)
        l_in.addWidget(self.b_load, 1, 3)
        self.lbl_info = QLabel("Még nincs beolvasott fájl.")
        self.lbl_info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.lbl_info.setWordWrap(True)
        l_in.addWidget(self.lbl_info, 2, 0, 1, 4)
        root.addWidget(g_in)

        # --- sűrűség
        g_d = QGroupBox("2. Új pontsűrűség")
        l_d = QGridLayout(g_d)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, SLIDER_MAX)
        self.slider.setEnabled(False)
        self.slider.valueChanged.connect(self.slider_moved)
        self.slider.sliderReleased.connect(self.preview)
        self.spin_mm = QDoubleSpinBox()
        self.spin_mm.setDecimals(2)
        self.spin_mm.setRange(0.01, 100000)
        self.spin_mm.setSuffix(" mm")
        self.spin_mm.setEnabled(False)
        self.spin_mm.editingFinished.connect(self.spin_changed)
        self.lbl_target = QLabel("–")
        self.lbl_target.setWordWrap(True)
        l_d.addWidget(QLabel("Rácsméret:"), 0, 0)
        l_d.addWidget(self.slider, 0, 1)
        l_d.addWidget(self.spin_mm, 0, 2)
        l_d.addWidget(self.lbl_target, 1, 0, 1, 3)
        root.addWidget(g_d)

        # --- pontfelhő mentés
        g_out = QGroupBox("3. Ritkított pontfelhő mentése")
        l_out = QGridLayout(g_out)
        self.out_fmt = QComboBox()
        self.out_fmt.addItems(core.OUTPUT_FORMATS.keys())
        self.out_fmt.currentIndexChanged.connect(self.fmt_changed)
        self.out_path = QLineEdit()
        b_out = QPushButton("Tallózás…")
        b_out.clicked.connect(self.pick_output)
        self.b_save = QPushButton("Mentés")
        self.b_save.setEnabled(False)
        self.b_save.clicked.connect(self.save_cloud)
        note = QLabel("ℹ <b>TruView</b>: csak LGS/LGSX-et nyit meg, ezt pedig csak a Leica Cyclone tud írni. Mentsd "
                      "<b>E57</b>-be, a Cyclone REGISTER 360 PLUS-ban importáld, és onnan publikáld LGSX-ként. "
                      "Licenc nélküli alternatíva: <b>Potree webes nézet</b> (böngészőben nézhető, mérhető, "
                      "mappaként megosztható).<br>"
                      "ℹ <b>NX</b>: a felülethez a lenti <b>STL</b> (File › Import › STL), kevés ponthoz a <b>CSV</b> "
                      "(File › Import › Points from File). Ha együtt használod őket, az STL-nél kapcsold ki az "
                      "origóba tolást, és kapcsold be a m → mm átváltást, hogy fedjék egymást.")
        note.setWordWrap(True)
        note.setStyleSheet("color:#555")
        l_out.addWidget(QLabel("Formátum:"), 0, 0)
        l_out.addWidget(self.out_fmt, 0, 1, 1, 2)
        l_out.addWidget(QLabel("Kimenet:"), 1, 0)
        l_out.addWidget(self.out_path, 1, 1)
        l_out.addWidget(b_out, 1, 2)
        l_out.addWidget(self.b_save, 1, 3)
        l_out.addWidget(note, 2, 0, 1, 4)
        root.addWidget(g_out)

        # --- STL
        g_stl = QGroupBox("4. Low poly STL export (opcionális)")
        l_stl = QGridLayout(g_stl)
        self.tri_slider = QSlider(Qt.Horizontal)
        self.tri_slider.setRange(0, 100)
        self.tri_slider.setValue(50)
        self.tri_slider.valueChanged.connect(self.tri_changed)
        self.lbl_tri = QLabel()
        self.depth = QSpinBox()
        self.depth.setRange(6, 11)
        self.depth.setValue(9)
        self.depth.setToolTip("Poisson-mélység: nagyobb = részletesebb felület, lassabb.")
        self.chk_origin = QCheckBox("Origóba tolás (ajánlott, főleg geodéziai koordinátáknál)")
        self.chk_origin.setChecked(True)
        self.chk_mm = QCheckBox("Méter → milliméter (×1000, 3D nyomtatáshoz)")
        self.chk_from_reduced = QCheckBox("A ritkított felhőből készüljön (különben az eredetiből)")
        self.chk_from_reduced.setChecked(True)
        self.stl_path = QLineEdit()
        b_stl_p = QPushButton("Tallózás…")
        b_stl_p.clicked.connect(self.pick_stl)
        self.b_stl = QPushButton("STL mentése")
        self.b_stl.setEnabled(False)
        self.b_stl.clicked.connect(self.save_stl)
        l_stl.addWidget(QLabel("Háromszögek:"), 0, 0)
        l_stl.addWidget(self.tri_slider, 0, 1, 1, 2)
        l_stl.addWidget(self.lbl_tri, 0, 3)
        l_stl.addWidget(QLabel("Részletesség:"), 1, 0)
        l_stl.addWidget(self.depth, 1, 1)
        l_stl.addWidget(self.chk_origin, 2, 0, 1, 4)
        l_stl.addWidget(self.chk_mm, 3, 0, 1, 4)
        l_stl.addWidget(self.chk_from_reduced, 4, 0, 1, 4)
        l_stl.addWidget(QLabel("Kimenet:"), 5, 0)
        l_stl.addWidget(self.stl_path, 5, 1, 1, 1)
        l_stl.addWidget(b_stl_p, 5, 2)
        l_stl.addWidget(self.b_stl, 5, 3)
        l_stl.setColumnStretch(1, 1)
        root.addWidget(g_stl)
        self.tri_changed()

        # --- állapot
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(500)
        root.addWidget(self.bar)
        root.addWidget(self.log, 1)

    # ------------------------------------------------------------------ segédek
    def msg(self, text: str):
        self.log.appendPlainText(text)

    def busy(self, on: bool):
        for b in (self.b_load, self.b_save, self.b_stl):
            b.setEnabled(not on and (b is self.b_load or self.cloud is not None))
        self.slider.setEnabled(not on and self.cloud is not None)
        self.spin_mm.setEnabled(not on and self.cloud is not None)

    def run(self, fn, *args, done=None, **kwargs):
        self.busy(True)
        worker = Worker(fn, *args, **kwargs)  # a fő szálon jön létre, a jelzések sorba állítva érkeznek
        thread = threading.Thread(target=worker.run, daemon=True)
        pair = (thread, worker)
        self._jobs.append(pair)  # referencia megtartása, amíg a szál fut
        worker.progress.connect(lambda f, m: (self.bar.setValue(int(f * 1000)), self.statusBar().showMessage(m)),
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
            self.statusBar().showMessage("Kész – kattints a „Beolvasás és sűrűség mérése” gombra.")
            if isinstance(info, Exception):
                self.msg("Fejléc nem olvasható: " + str(info))
                return
            self.msg(f"{Path(f).name}: {info.fmt}, {fmt_n(info.point_count)} pont")
            for wmsg in info.warnings:
                self.msg("Figyelmeztetés: " + wmsg)
            if info.point_count == 0:
                self.msg("A fájlban nem található olvasható pont – ezt a változatot a beépített olvasó nem ismeri. "
                         "Exportáld a felhőt E57-be a Cyclone-ból, és azt nyisd meg.")
            self.pre_step.setValue(max(1, math.ceil(info.point_count / 150_000_000)))
            if self.pre_step.value() > 1:
                self.msg(f"Nagy fájl: előritkítás javasolt (minden {self.pre_step.value()}. pont).")

        self.run(job, done=done)

    def load(self):
        path = self.in_path.text().strip()
        if not path or not Path(path).exists():
            QMessageBox.warning(self, "Hiányzó fájl", "Válassz ki egy létező bemeneti fájlt.")
            return

        def job(progress):
            pc = core.load_cloud(path, self.pre_step.value(), progress)
            progress(0.97, "Pontsűrűség mérése…")
            s = core.estimate_spacing(pc.xyz)
            return pc, s

        self.run(job, done=self.loaded)

    def loaded(self, res):
        self.cloud, self.spacing = res
        self.reduced, self.reduced_voxel = None, -1
        pc = self.cloud
        ext = pc.xyz.max(axis=0) - pc.xyz.min(axis=0)
        s_mm = self.spacing * 1000
        dens = 1.0 / (self.spacing ** 2) if self.spacing > 0 else 0
        self.lbl_info.setText(
            f"<b>Pontok:</b> {fmt_n(len(pc))} &nbsp; <b>Kiterjedés:</b> {ext[0]:.2f} × {ext[1]:.2f} × {ext[2]:.2f} m<br>"
            f"<b>Jelenlegi átlagos pontköz:</b> {s_mm:.2f} mm &nbsp; (≈ {fmt_n(int(dens))} pont/m² felületen)<br>"
            f"Szín: {'van' if pc.rgb is not None else 'nincs'}, intenzitás: {'van' if pc.intensity is not None else 'nincs'}"
            + (f"<br><i>Előritkítva beolvasva (minden {self.pre_step.value()}. pont) – az eredeti fájl sűrűbb.</i>"
               if self.pre_step.value() > 1 else "")
        )
        self.msg(f"Beolvasva: {fmt_n(len(pc))} pont, pontköz {s_mm:.2f} mm")
        self.spin_mm.setRange(max(0.01, s_mm), max(s_mm * RANGE_FACTOR, 1.0))
        self.slider.blockSignals(True)
        self.slider.setValue(int(SLIDER_MAX * math.log(4) / math.log(RANGE_FACTOR)))  # alapból 4× ritkább
        self.slider.blockSignals(False)
        self.slider_moved(self.slider.value())
        self.busy(False)
        self.bar.setValue(1000)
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

    def preview(self):
        if self.cloud is None:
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
                    core.open_potree(path)

            self.run(pjob, done=pdone)
            return

        def job(progress):
            r = self.get_reduced(progress)
            core.export_cloud(r, path, progress)
            return len(r)

        self.run(job, done=lambda n: self.msg(f"Mentve: {path} ({fmt_n(n)} pont)"))

    # ------------------------------------------------------------------ STL
    def tri_count(self) -> int:
        # 1 000 … 1 000 000 háromszög, logaritmikus skálán
        return int(round(1000 * 1000 ** (self.tri_slider.value() / 100), -2))

    def tri_changed(self):
        self.lbl_tri.setText(fmt_n(self.tri_count()))

    def save_stl(self):
        path = self.stl_path.text().strip()
        if self.cloud is None or not self.check_target(path):
            return
        tris, depth = self.tri_count(), self.depth.value()
        origin, scale = self.chk_origin.isChecked(), 1000.0 if self.chk_mm.isChecked() else 1.0
        use_reduced = self.chk_from_reduced.isChecked()

        def job(progress):
            src = self.get_reduced(progress) if use_reduced else self.cloud
            sp = self.reduced_voxel if use_reduced else self.spacing
            return core.export_stl(src, path, tris, depth, sp, origin, scale, progress)

        self.run(job, done=lambda n: self.msg(f"STL mentve: {path} ({fmt_n(n)} háromszög)"))


def main():
    import sys
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())
