"""HTTPS ablak: a hálózati szerver tanúsítványának beállítása és a helyi CA kiadása a klienseknek."""
from __future__ import annotations

import shutil
import socket

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QButtonGroup, QDialog, QFileDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
    QRadioButton, QVBoxLayout,
)

from . import server as netsrv
from . import tls
from .i18n import tr


class HttpsDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(tr("HTTPS – titkosított kapcsolat"))
        self.setMinimumWidth(620)
        self.cfg = netsrv.load_config()
        v = QVBoxLayout(self)
        v.setSpacing(10)

        intro = QLabel(
            tr("A kliensek <b>https://</b> címen érik el a szervert: a jelszó és az adatforgalom titkosítva megy. "
            "A böngésző csak akkor nyitja meg figyelmeztetés nélkül, ha megbízik a tanúsítvány kiadójában."))
        intro.setWordWrap(True)
        v.addWidget(intro)

        self.r_auto = QRadioButton(tr("Saját helyi tanúsítványkiadó (ajánlott, ha nincs céges tanúsítvány)"))
        self.r_own = QRadioButton(tr("Céges / saját tanúsítvány (PEM fájlok)"))
        grp = QButtonGroup(self)
        grp.addButton(self.r_auto)
        grp.addButton(self.r_own)
        (self.r_own if self.cfg.get("tls_mode") == "own" else self.r_auto).setChecked(True)

        # --- automatikus mód
        v.addWidget(self.r_auto)
        self.auto_info = QLabel()
        self.auto_info.setWordWrap(True)
        self.auto_info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.auto_info.setContentsMargins(22, 0, 0, 0)
        v.addWidget(self.auto_info)
        r = QHBoxLayout()
        r.setContentsMargins(22, 0, 0, 0)
        self.b_make = QPushButton(tr("Tanúsítvány elkészítése"))
        self.b_make.clicked.connect(self._make)
        self.b_save_ca = QPushButton(tr("CA mentése…"))
        self.b_save_ca.clicked.connect(self._save_ca)
        self.b_copy_fp = QPushButton(tr("Ujjlenyomat másolása"))
        self.b_copy_fp.clicked.connect(self._copy_fp)
        self.b_new_ca = QPushButton(tr("Új tanúsítványkiadó…"))
        self.b_new_ca.clicked.connect(self._new_ca)
        for b in (self.b_make, self.b_save_ca, self.b_copy_fp, self.b_new_ca):
            r.addWidget(b)
        r.addStretch(1)
        v.addLayout(r)

        # --- saját tanúsítvány
        v.addWidget(self.r_own)
        g = QGridLayout()
        g.setContentsMargins(22, 0, 0, 0)
        self.own_cert = QLineEdit(self.cfg.get("tls_cert") or "")
        self.own_cert.setPlaceholderText(tr("Tanúsítvány (.crt / .pem, a teljes lánccal)"))
        self.own_key = QLineEdit(self.cfg.get("tls_key") or "")
        self.own_key.setPlaceholderText(tr("Titkos kulcs (.key / .pem, jelszó nélkül)"))
        for row, (lbl, ed, flt) in enumerate(((tr("Tanúsítvány"), self.own_cert, tr("Tanúsítvány (*.crt *.pem *.cer)")),
                                              (tr("Kulcs"), self.own_key, tr("Kulcs (*.key *.pem)")))):
            g.addWidget(QLabel(lbl), row, 0)
            g.addWidget(ed, row, 1)
            b = QPushButton("…")
            b.setFixedWidth(36)
            b.clicked.connect(lambda _=False, e=ed, f=flt: self._pick(e, f))
            g.addWidget(b, row, 2)
        g.setColumnStretch(1, 1)
        v.addLayout(g)
        own_note = QLabel(tr("A tanúsítványnak a kliensek által használt címre (IP vagy gépnév) kell szólnia. "
                          "Az informatikától kérhető, vagy a céges CA-ból állítható ki."))
        own_note.setWordWrap(True)
        own_note.setStyleSheet("color:#6b7280")
        own_note.setContentsMargins(22, 0, 0, 0)
        v.addWidget(own_note)

        r = QHBoxLayout()
        r.addStretch(1)
        ok = QPushButton(tr("Mentés"))
        ok.setObjectName("primary")
        ok.clicked.connect(self.accept)
        cancel = QPushButton(tr("Mégse"))
        cancel.clicked.connect(self.reject)
        r.addWidget(ok)
        r.addWidget(cancel)
        v.addLayout(r)

        self.r_auto.toggled.connect(self._refresh)
        self._refresh()

    # ------------------------------------------------------------------
    def _refresh(self):
        auto = self.r_auto.isChecked()
        for w in (self.own_cert, self.own_key):
            w.setEnabled(not auto)
        ca = tls.ca_cert_path()
        have = ca.exists()
        self.b_save_ca.setEnabled(auto and have)
        self.b_copy_fp.setEnabled(auto and have)
        self.b_make.setEnabled(auto)
        self.b_new_ca.setEnabled(auto and have)
        self.b_make.setText(tr("Tanúsítvány frissítése") if have else tr("Tanúsítvány elkészítése"))
        if have:
            port = int(self.cfg.get("port") or netsrv.DEFAULT_PORT)
            host = socket.gethostname()
            self.auto_info.setText(
                tr('Helyi CA: <code>{0}</code><br>SHA-256: <code>{1}</code><br>A kliensek innen tölthetik le és telepíthetik: <b>http://{2}:{3}/tanusitvany</b> (vagy az IP-címmel).').format(ca, tls.fingerprint(ca), host, port))
            bind = self.cfg.get("bind") or "0.0.0.0"
            miss = tls.uncovered_ips(bind)
            if miss:
                self.auto_info.setText(self.auto_info.text() + (
                    tr("<br><span style='color:#b45309'>Ezekre az új címekre a mostani tanúsítványkiadó nem érvényes: {0}. Gépnévvel elérhető marad; IP-vel csak új tanúsítványkiadóval (azt a klienseken újra telepíteni kell).</span>").format(', '.join(miss))))
            if tls.ca_is_broad():
                self.auto_info.setText(self.auto_info.text() + tr(
                    "<br><span style='color:#b45309'>Ez a tanúsítványkiadó egy korábbi változattal készült, és a teljes "
                    "belső hálózatra érvényes. Biztonsági okból javasolt egy újat készíteni (Új tanúsítványkiadó…), "
                    "amely csak erre a gépre és az alhálózatára szól; utána a klienseken újra telepíteni kell.</span>"))
        else:
            self.auto_info.setText(tr("Még nincs tanúsítvány – a szerver első HTTPS-indításakor elkészül, "
                                   "vagy most a gombbal."))

    def _pick(self, edit: QLineEdit, flt: str):
        f, _ = QFileDialog.getOpenFileName(self, tr("Fájl kiválasztása"), edit.text(), flt + tr(";;Minden fájl (*)"))
        if f:
            edit.setText(f)

    def _make(self):
        try:
            tls.ensure_auto_certs(self.cfg.get("bind") or "0.0.0.0")
        except Exception as ex:  # noqa: BLE001
            QMessageBox.warning(self, "HTTPS", tr('Nem sikerült a tanúsítvány elkészítése: {0}').format(ex))
        self._refresh()

    def _new_ca(self):
        if QMessageBox.question(
                self, "HTTPS", tr("Új tanúsítványkiadó készül. A régit telepítő kliensek ezután figyelmeztetést kapnak, "
                "amíg az újat nem telepítik. Folytatja?")) != QMessageBox.Yes:
            return
        try:
            tls.new_ca(self.cfg.get("bind") or "0.0.0.0")
        except Exception as ex:  # noqa: BLE001
            QMessageBox.warning(self, "HTTPS", tr('Nem sikerült: {0}').format(ex))
        self._refresh()

    def _save_ca(self):
        name = f"PointCloudHoster-CA-{socket.gethostname()}.crt"
        f, _ = QFileDialog.getSaveFileName(self, tr("CA mentése (az informatikának / a kliensekre)"), name,
                                           tr("Tanúsítvány (*.crt)"))
        if f:
            shutil.copyfile(tls.ca_cert_path(), f)

    def _copy_fp(self):
        QGuiApplication.clipboard().setText(tls.fingerprint(tls.ca_cert_path()))

    def accept(self):
        own = self.r_own.isChecked()
        if own:
            cfg = dict(self.cfg, tls_mode="own", tls_cert=self.own_cert.text().strip(),
                       tls_key=self.own_key.text().strip())
            try:
                tls.server_context(cfg)      # betölthető-e (hibás fájl ne derüljön ki csak indításkor)
            except RuntimeError as ex:
                QMessageBox.warning(self, "HTTPS", str(ex))
                return
        else:
            cfg = dict(self.cfg, tls_mode="auto")
        current = netsrv.load_config()      # a közben máshol mentett beállítások megmaradjanak
        current.update({k: cfg[k] for k in ("tls_mode", "tls_cert", "tls_key")})
        netsrv.save_config(current)
        super().accept()
