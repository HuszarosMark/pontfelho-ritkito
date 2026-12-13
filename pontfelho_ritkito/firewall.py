"""Tűzfal és hálózat ablak: pontosan megmutatja és kézzel is szerkeszthetővé teszi, mit állít a program.

A szabály a Windows Defender tűzfal HELYI tárolójába kerül (netsh advfirewall → „Windows Defender tűzfal fokozott
biztonsággal” › Bejövő szabályok, wf.msc). Ha a tűzfalat csoportházirend (GPO) kezeli, a helyi szabályokat a
házirend felülbírálhatja vagy figyelmen kívül hagyhatja – ilyenkor a parancsot / a paramétereket az IT-nek kell átadni.
"""
from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import tempfile
import threading
from ctypes import wintypes
from pathlib import Path

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPlainTextEdit,
    QPushButton, QSpinBox, QVBoxLayout,
)

from . import server as netsrv

MODES = [("program_port", "Program ÉS port (a legszűkebb)"), ("port", "Csak port (bármely program)"),
         ("program", "Csak program (bármely port)")]
PROFILES = [("domain", "Tartományi"), ("private", "Magán"), ("public", "Nyilvános")]
NETSH = r"%SystemRoot%\System32\netsh.exe"


def program_path() -> str:
    """A ténylegesen figyelő folyamat exe-je (a szerver ugyanez a program ``--server`` kapcsolóval)."""
    return sys.executable


def build_commands(name: str, mode: str, program: str, port: int, profiles: list[str], remoteip: str,
                   localip: str) -> str:
    q = lambda v: '"' + v.replace('"', "") + '"'   # noqa: E731
    add = [NETSH, "advfirewall firewall add rule", f"name={q(name)}", "dir=in", "action=allow", "protocol=TCP"]
    if mode in ("program_port", "port"):
        add.append(f"localport={port}")
    if mode in ("program_port", "program"):
        add.append(f"program={q(program)}")
    add.append("profile=" + (",".join(profiles) if profiles else "any"))
    add.append(f"remoteip={remoteip.strip() or 'any'}")
    add.append(f"localip={localip.strip() or 'any'}")
    add += ["enable=yes", 'description="Pontfelho Ritkito halozati szerver (bejovo HTTP)"']
    return "\r\n".join([
        "rem A korábbi, azonos nevű szabály(ok) törlése (ha nincs ilyen, a hibaüzenet ártalmatlan):",
        f"{NETSH} advfirewall firewall delete rule name={q(name)} dir=in",
        "rem Új bejövő engedélyező szabály:",
        " ".join(add),
        "rem Ellenőrzés:",
        f"{NETSH} advfirewall firewall show rule name={q(name)} verbose",
    ])


def run_elevated(script: str) -> tuple[bool, str]:
    """A parancsokat rendszergazdaként futtatja (UAC), és visszaadja a kimenetüket."""
    d = Path(tempfile.mkdtemp(prefix="pr_fw_"))
    cmd, out = d / "tuzfal.cmd", d / "kimenet.txt"
    cmd.write_text("@echo on\r\nchcp 65001 >nul\r\n" + script + "\r\n", encoding="utf-8")

    class SEI(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("fMask", ctypes.c_ulong), ("hwnd", wintypes.HWND),
                    ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR), ("lpParameters", wintypes.LPCWSTR),
                    ("lpDirectory", wintypes.LPCWSTR), ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE),
                    ("lpIDList", ctypes.c_void_p), ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY),
                    ("dwHotKey", wintypes.DWORD), ("hIcon", wintypes.HANDLE), ("hProcess", wintypes.HANDLE)]

    sei = SEI(cbSize=ctypes.sizeof(SEI), fMask=0x40, lpVerb="runas",   # SEE_MASK_NOCLOSEPROCESS
              lpFile=os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "cmd.exe"),
              lpParameters=f'/d /c ""{cmd}" > "{out}" 2>&1"', nShow=0)
    if not ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(sei)) or not sei.hProcess:
        return False, "Nem futott le: a rendszergazdai jóváhagyás elmaradt vagy nem engedélyezett."
    ctypes.windll.kernel32.WaitForSingleObject(sei.hProcess, 120_000)
    ctypes.windll.kernel32.CloseHandle(sei.hProcess)
    try:
        text = out.read_bytes().decode("utf-8", errors="replace")
    except OSError:
        text = "(nincs kimenet)"
    return True, text


def query_rule(name: str) -> str:
    """Az azonos nevű szabály(ok) jelenlegi állapota (rendszergazda nélkül is lekérdezhető)."""
    try:
        r = subprocess.run(["netsh", "advfirewall", "firewall", "show", "rule", f"name={name}", "verbose"],
                           capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=30)
        return (r.stdout + r.stderr).decode("oem", errors="replace").strip() or "(nincs kimenet)"
    except Exception as ex:  # noqa: BLE001
        return f"A lekérdezés nem sikerült: {ex}"


class _Done(QObject):
    sig = Signal(bool, str)


class FirewallDialog(QDialog):
    def __init__(self, parent, port: int):
        super().__init__(parent)
        self.setWindowTitle("Tűzfal és hálózat – Pontfelhő Ritkító szerver")
        self.resize(860, 760)
        self.cfg = netsrv.load_config()
        self._manual = False
        lay = QVBoxLayout(self)

        info = QLabel(
            "<b>Mit állít a program:</b> egy <b>bejövő, engedélyező</b> szabályt a <b>Windows Defender tűzfal helyi "
            "tárolójában</b> (ugyanaz, mint a <i>wf.msc › Bejövő szabályok</i>; a <i>netsh advfirewall</i> paranccsal). "
            "Csak TCP-t enged, csak a megadott feltételekkel, rendszergazdai jóváhagyással.<br>"
            "<b>Vállalati gépen:</b> ha a tűzfalat csoportházirend (GPO / Intune) kezeli, a helyi szabály hatástalan "
            "lehet (<i>„Helyi tűzfalszabályok egyesítése: Nem”</i>). Ilyenkor a lenti paramétereket vagy parancsot add át "
            "az informatikának. A szerver kimenő kapcsolatot nem igényel.")
        info.setWordWrap(True)
        info.setTextFormat(Qt.RichText)
        lay.addWidget(info)

        g = QGridLayout()
        g.setHorizontalSpacing(10)
        row = 0

        def add(label, w, hint=""):
            nonlocal row
            g.addWidget(QLabel(label), row, 0, Qt.AlignTop)
            g.addWidget(w, row, 1)
            if hint:
                h = QLabel(hint)
                h.setObjectName("muted")
                h.setWordWrap(True)
                g.addWidget(h, row, 2)
            row += 1

        addrs = netsrv.local_addresses()
        self.bind = QComboBox()
        self.bind.setEditable(True)
        self.bind.addItems(["0.0.0.0"] + addrs + ["127.0.0.1"])
        self.bind.setCurrentText(self.cfg.get("bind") or "0.0.0.0")
        add("Szerver figyelő címe", self.bind,
            "0.0.0.0 = minden hálózati kártyán. Több hálózatos (pl. IoT + irodai) gépen válaszd annak a kártyának "
            "a címét, amelyiken a klienseknek el kell érniük. (A szerverbeállítás része, újraindításkor lép életbe.)")
        self.name = QLineEdit(self.cfg.get("fw_name") or "Pontfelho Ritkito szerver")
        add("Szabály neve", self.name, "Ezen a néven látszik a wf.msc-ben; az azonos nevű régi szabályt lecseréli.")
        self.mode = QComboBox()
        for k, t in MODES:
            self.mode.addItem(t, k)
        self.mode.setCurrentIndex(max(0, self.mode.findData(self.cfg.get("fw_mode", "program_port"))))
        add("Szűrés", self.mode, "Program ÉS port: csak ez a program, csak ezen a porton fogadhat kapcsolatot.")
        self.program = QLineEdit(program_path())
        add("Program (program=)", self.program, "A figyelő folyamat: a telepített PontfelhoRitkito.exe.")
        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(port)
        add("Helyi port (localport=)", self.port, "A szerver kártyán beállított port.")
        pw = QHBoxLayout()
        self.prof = {}
        for k, t in PROFILES:
            c = QCheckBox(t)
            c.setChecked(k in (self.cfg.get("fw_profiles") or []))
            self.prof[k] = c
            pw.addWidget(c)
        pw.addStretch(1)
        g.addWidget(QLabel("Hálózati profil (profile=)"), row, 0)
        g.addLayout(pw, row, 1)
        h = QLabel("Az IoT / nem azonosított hálózatokat a Windows gyakran „Nyilvános”-nak sorolja be – ilyenkor "
                   "vagy jelöld be a Nyilvánost (és szűkítsd a távoli címeket), vagy sorold át a hálózatot.")
        h.setObjectName("muted")
        h.setWordWrap(True)
        g.addWidget(h, row, 2)
        row += 1
        self.remote = QLineEdit(self.cfg.get("fw_remoteip") or "LocalSubnet")
        add("Távoli címek (remoteip=)", self.remote,
            "Kik csatlakozhatnak. Pl.: LocalSubnet · 10.20.0.0/16 · 192.168.5.10-192.168.5.60 · több vesszővel · any")
        self.local = QComboBox()
        self.local.setEditable(True)
        self.local.addItems(["any"] + addrs)
        self.local.setCurrentText(self.cfg.get("fw_localip") or "any")
        add("Helyi cím (localip=)", self.local, "Melyik saját címre érkező kapcsolatot engedje (any = mindegyik).")
        g.setColumnStretch(1, 2)
        g.setColumnStretch(2, 3)
        lay.addLayout(g)

        hl = QHBoxLayout()
        hl.addWidget(QLabel("<b>A végrehajtandó parancsok</b> (rendszergazdaként futnak; kézzel is átírhatók):"))
        hl.addStretch(1)
        b_regen = QPushButton("Újragenerálás a mezőkből")
        b_regen.clicked.connect(lambda: self._regen(force=True))
        hl.addWidget(b_regen)
        lay.addLayout(hl)
        mono = QFont("Consolas", 9)
        self.cmds = QPlainTextEdit()
        self.cmds.setFont(mono)
        self.cmds.setMinimumHeight(130)
        self.cmds.textChanged.connect(self._edited)
        lay.addWidget(self.cmds)
        self.lbl_manual = QLabel("")
        self.lbl_manual.setObjectName("muted")
        lay.addWidget(self.lbl_manual)

        lay.addWidget(QLabel("<b>Eredmény / jelenlegi állapot</b>"))
        self.out = QPlainTextEdit()
        self.out.setReadOnly(True)
        self.out.setFont(mono)
        lay.addWidget(self.out, 1)

        br = QHBoxLayout()
        b_q = QPushButton("Jelenlegi szabály lekérdezése")
        b_q.clicked.connect(self._query)
        b_c = QPushButton("Parancsok másolása")
        b_c.clicked.connect(lambda: (QGuiApplication.clipboard().setText(self.cmds.toPlainText()),
                                     self.out.setPlainText("A parancsok a vágólapon vannak.")))
        b_del = QPushButton("Szabály törlése")
        b_del.clicked.connect(self._delete)
        self.b_run = QPushButton("Végrehajtás rendszergazdaként")
        self.b_run.setObjectName("primary")
        self.b_run.clicked.connect(self._run)
        b_close = QPushButton("Bezárás")
        b_close.clicked.connect(self.accept)
        for b in (b_q, b_c, b_del):
            br.addWidget(b)
        br.addStretch(1)
        br.addWidget(self.b_run)
        br.addWidget(b_close)
        lay.addLayout(br)

        for w in (self.name, self.program, self.remote):
            w.textChanged.connect(lambda *_: self._regen())
        for w in (self.mode, self.local):
            w.currentTextChanged.connect(lambda *_: self._regen())
        self.local.editTextChanged.connect(lambda *_: self._regen())
        self.port.valueChanged.connect(lambda *_: self._regen())
        for c in self.prof.values():
            c.toggled.connect(lambda *_: self._regen())
        self._done = _Done()
        self._done.sig.connect(self._finished, Qt.QueuedConnection)
        self._regen(force=True)
        self._query()

    # -- parancsok
    def _params(self):
        return dict(name=self.name.text().strip(), mode=self.mode.currentData(), program=self.program.text().strip(),
                    port=self.port.value(), profiles=[k for k, c in self.prof.items() if c.isChecked()],
                    remoteip=self.remote.text(), localip=self.local.currentText())

    def _regen(self, force=False):
        if self._manual and not force:
            self.lbl_manual.setText("⚠ A parancsokat kézzel módosítottad – a mezők változása nem írja felül. "
                                    "„Újragenerálás a mezőkből” visszaállítja.")
            return
        self._setting = True
        self.cmds.setPlainText(build_commands(**self._params()))
        self._setting = False
        self._manual = False
        self.lbl_manual.setText("A parancs a mezőkből készült. Ha átírod, pontosan az átírt szöveg fut le.")

    def _edited(self):
        if not getattr(self, "_setting", False):
            self._manual = True
            self.lbl_manual.setText("⚠ Kézzel módosított parancsok – pontosan ez fut le.")

    def _save(self):
        p = self._params()
        self.cfg = netsrv.load_config()
        self.cfg.update(bind=self.bind.currentText().strip() or "0.0.0.0", fw_name=p["name"], fw_mode=p["mode"],
                        fw_profiles=p["profiles"], fw_remoteip=p["remoteip"].strip() or "any",
                        fw_localip=p["localip"].strip() or "any")
        netsrv.save_config(self.cfg)

    # -- műveletek
    def _query(self):
        name = self.name.text().strip()
        self.out.setPlainText(f"netsh advfirewall firewall show rule name=\"{name}\" verbose\n\n" + query_rule(name))

    def _start(self, script: str, what: str):
        self.b_run.setEnabled(False)
        self.out.setPlainText(what + " – várakozás a rendszergazdai jóváhagyásra (UAC)…")
        threading.Thread(target=lambda: self._done.sig.emit(*run_elevated(script)), daemon=True).start()

    def _run(self):
        p = self._params()
        if not self._manual and not p["profiles"]:
            QMessageBox.warning(self, "Tűzfal", "Jelölj be legalább egy hálózati profilt.")
            return
        if not self._manual and "public" in p["profiles"] and p["remoteip"].strip().lower() == "any":
            if QMessageBox.question(self, "Tűzfal", "Nyilvános profilon bárhonnan (any) engedélyezed a kapcsolatot. "
                                    "Biztosan így akarod?") != QMessageBox.Yes:
                return
        self._save()
        self._start(self.cmds.toPlainText(), "Végrehajtás")

    def _delete(self):
        name = self.name.text().strip()
        if QMessageBox.question(self, "Tűzfal", f"Törlöd a(z) „{name}” nevű bejövő szabály(oka)t?") != QMessageBox.Yes:
            return
        self._start(f'{NETSH} advfirewall firewall delete rule name="{name}" dir=in', "Törlés")

    def _finished(self, ok: bool, text: str):
        self.b_run.setEnabled(True)
        self.out.setPlainText(("" if ok else "HIBA: ") + text)
        if ok:
            self.out.appendPlainText("\n--- Jelenlegi állapot ---\n" + query_rule(self.name.text().strip()))

    def accept(self):
        self._save()
        super().accept()

    def reject(self):
        self._save()
        super().reject()
