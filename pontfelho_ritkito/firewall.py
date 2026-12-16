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
import threading
from ctypes import wintypes

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPlainTextEdit,
    QPushButton, QSpinBox, QVBoxLayout,
)

from . import server as netsrv
from .i18n import tr

MODES = [("program_port", tr("Program és port")), ("port", tr("Csak port")),
         ("program", tr("Csak program"))]
PROFILES = [("domain", tr("Tartományi")), ("private", tr("Magán")), ("public", tr("Nyilvános"))]
NETSH = r"%SystemRoot%\System32\netsh.exe"


def program_path() -> str:
    """A ténylegesen figyelő folyamat exe-je (a szerver ugyanez a program ``--server`` kapcsolóval)."""
    return sys.executable


def bad_rule_name(name: str) -> bool:
    """Üres név vagy „all”: a netsh ezzel az ÖSSZES szabályt érintené (a törlés is)."""
    return name.replace('"', "").strip().lower() in ("", "all")


def foreign_rules(name: str) -> list[str]:
    """Az azonos nevű, de MÁS programhoz tartozó szabályok (a netsh név szerint töröl, ezeket is elvinné)."""
    import winreg
    name = name.replace('"', "").strip().lower()
    out = []
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\SharedAccess"
                                                        r"\Parameters\FirewallPolicy\FirewallRules")
    except OSError:
        return out
    with key:
        for i in range(winreg.QueryInfoKey(key)[1]):
            val = str(winreg.EnumValue(key, i)[1])
            f = dict(x.split("=", 1) for x in val.split("|") if "=" in x)
            if f.get("Name", "").strip().lower() != name or f.get("Dir") != "In":
                continue
            app = os.path.basename(f.get("App", "")).lower()
            ours = f.get("Desc", "").startswith(("Point Cloud Hoster", "Pontfelho Ritkito")) or app in (
                "pointcloudhoster.exe", "pontfelhoritkito.exe", os.path.basename(program_path()).lower())
            if not ours:
                out.append(f.get("App") or f.get("LPort") or "?")
    return out


def build_commands(name: str, mode: str, program: str, port: int, profiles: list[str], remoteip: str,
                   localip: str) -> str:
    q = lambda v: '"' + v.replace('"', "") + '"'   # noqa: E731
    add = [NETSH, "advfirewall firewall add rule", f"name={q(name)}", "dir=in", "action=allow", "protocol=TCP"]
    if mode in ("program_port", "port"):
        add.append(f"localport={port}")
    if mode in ("program_port", "program"):
        add.append(f"program={q(program)}")
    add.append("profile=" + (",".join(profiles) if profiles else "any"))
    add.append(f"remoteip={_ips(remoteip)}")
    add.append(f"localip={_ips(localip)}")
    add += ["enable=yes", 'description="Point Cloud Hoster halozati szerver (bejovo HTTP/HTTPS)"']
    return "\r\n".join([
        tr("rem Azonos nevű korábbi szabály törlése"),
        f"{NETSH} advfirewall firewall delete rule name={q(name)} dir=in",
        tr("rem Bejövő szabály létrehozása"),
        " ".join(add),
        tr("rem Ellenőrzés"),
        f"{NETSH} advfirewall firewall show rule name={q(name)} verbose",
    ])


def inline_command(script: str) -> str:
    """A parancsok egyetlen cmd.exe-sorban (a „rem” megjegyzések nélkül).

    Szándékosan nincs ideiglenes parancs- vagy kimeneti fájl: azt a felhasználó jogaival futó más program
    a UAC-jóváhagyás előtt kicserélhetné, és az így rendszergazdaként futna, illetve a kimeneti fájl helyére
    tett hivatkozással (junction) rendszergazdaként írhatna más fájlt. Az eredményt a hívó utána,
    rendszergazda nélkül kérdezi le (query_rule)."""
    lines = [ln.strip() for ln in script.replace("\r", "").split("\n")]
    return " & ".join(ln for ln in lines if ln and not ln.lower().startswith(("rem ", "rem\t", "::")) and ln.lower() != "rem")


def run_elevated(script: str) -> tuple[bool, str]:
    """A parancsokat rendszergazdaként futtatja (UAC). Visszaad: (lefutott-e, rövid eredmény)."""
    line = inline_command(script)
    if not line:
        return False, tr("(nincs kimenet)")

    class SEI(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("fMask", ctypes.c_ulong), ("hwnd", wintypes.HWND),
                    ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR), ("lpParameters", wintypes.LPCWSTR),
                    ("lpDirectory", wintypes.LPCWSTR), ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE),
                    ("lpIDList", ctypes.c_void_p), ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY),
                    ("dwHotKey", wintypes.DWORD), ("hIcon", wintypes.HANDLE), ("hProcess", wintypes.HANDLE)]

    sei = SEI(cbSize=ctypes.sizeof(SEI), fMask=0x40, lpVerb="runas",   # SEE_MASK_NOCLOSEPROCESS
              lpFile=os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "cmd.exe"),
              lpParameters=f'/d /s /c "{line}"', nShow=0)
    if not ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(sei)) or not sei.hProcess:
        return False, tr("Nem futott le: a rendszergazdai jóváhagyás elmaradt.")
    ctypes.windll.kernel32.WaitForSingleObject(sei.hProcess, 120_000)
    code = wintypes.DWORD()
    ctypes.windll.kernel32.GetExitCodeProcess(sei.hProcess, ctypes.byref(code))
    ctypes.windll.kernel32.CloseHandle(sei.hProcess)
    return True, tr("Lefutott rendszergazdaként: {0}\nKilépési kód: {1}").format(line, code.value)


def query_rule(name: str) -> str:
    """Az azonos nevű szabály(ok) jelenlegi állapota (rendszergazda nélkül is lekérdezhető)."""
    try:
        r = subprocess.run(["netsh", "advfirewall", "firewall", "show", "rule", f"name={name}", "verbose"],
                           capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=30)
        return (r.stdout + r.stderr).decode("oem", errors="replace").strip() or tr("(nincs kimenet)")
    except Exception as ex:  # noqa: BLE001
        return tr('A lekérdezés nem sikerült: {0}').format(ex)


def _ips(v: str) -> str:
    """Címlista a netsh-nak: szóköz nélkül (a „a, b” alakot hibás paraméternek venné)."""
    return "".join(v.split()) or "any"


class _Done(QObject):
    sig = Signal(bool, str)


class FirewallDialog(QDialog):
    def __init__(self, parent, port: int):
        super().__init__(parent)
        self.setWindowTitle(tr("Tűzfal és hálózat"))
        self.resize(820, 680)
        self.cfg = netsrv.load_config()
        self._manual = False
        lay = QVBoxLayout(self)

        info = QLabel(tr("<b>Cél:</b> Windows Defender tűzfal · helyi tároló · bejövő szabály (TCP, engedélyezés)"))
        info.setTextFormat(Qt.RichText)
        lay.addWidget(info)

        g = QGridLayout()
        g.setHorizontalSpacing(10)
        row = 0

        def add(label, w):
            nonlocal row
            g.addWidget(QLabel(label), row, 0)
            g.addWidget(w, row, 1)
            row += 1

        addrs = netsrv.local_addresses()
        self.bind = QComboBox()
        self.bind.setEditable(True)
        self.bind.addItems(["0.0.0.0"] + addrs + ["127.0.0.1"])
        self.bind.setCurrentText(self.cfg.get("bind") or "0.0.0.0")
        add(tr("Figyelő cím"), self.bind)
        self.name = QLineEdit(self.cfg.get("fw_name") or netsrv.fw_rule_name(port))
        self._auto_name = netsrv.fw_rule_name(port)
        add(tr("Szabály neve"), self.name)
        self.mode = QComboBox()
        for k, t in MODES:
            self.mode.addItem(t, k)
        self.mode.setCurrentIndex(max(0, self.mode.findData(self.cfg.get("fw_mode", "program_port"))))
        add(tr("Szűrés"), self.mode)
        self.program = QLineEdit(program_path())
        add(tr("Program"), self.program)
        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(port)
        add(tr("Helyi port"), self.port)
        pw = QHBoxLayout()
        pw.setSpacing(18)
        self.prof = {}
        for k, t in PROFILES:
            c = QCheckBox(t)
            c.setChecked(k in (self.cfg.get("fw_profiles") or []))
            self.prof[k] = c
            pw.addWidget(c)
        pw.addStretch(1)
        g.addWidget(QLabel(tr("Profil")), row, 0)
        g.addLayout(pw, row, 1)
        row += 1
        self.remote = QLineEdit(self.cfg.get("fw_remoteip") or "LocalSubnet")
        add(tr("Távoli címek"), self.remote)
        self.local = QComboBox()
        self.local.setEditable(True)
        self.local.addItems(["any"] + addrs)
        self.local.setCurrentText(self.cfg.get("fw_localip") or "any")
        add(tr("Helyi cím"), self.local)
        g.setColumnStretch(1, 1)
        self.remote.setPlaceholderText("LocalSubnet · 10.20.0.0/16 · 192.168.5.10-192.168.5.60 · any")
        lay.addLayout(g)

        hl = QHBoxLayout()
        hl.addWidget(QLabel(tr("<b>Parancsok</b>")))
        hl.addStretch(1)
        b_regen = QPushButton(tr("Újragenerálás"))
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

        lay.addWidget(QLabel(tr("<b>Eredmény</b>")))
        self.out = QPlainTextEdit()
        self.out.setReadOnly(True)
        self.out.setFont(mono)
        lay.addWidget(self.out, 1)

        br = QHBoxLayout()
        b_q = QPushButton(tr("Lekérdezés"))
        b_q.clicked.connect(self._query)
        b_c = QPushButton(tr("Másolás"))
        b_c.clicked.connect(lambda: (QGuiApplication.clipboard().setText(self.cmds.toPlainText()),
                                     self.out.setPlainText(tr("Vágólapra másolva."))))
        b_del = QPushButton(tr("Szabály törlése"))
        b_del.clicked.connect(self._delete)
        self.b_run = QPushButton(tr("Végrehajtás (rendszergazda)"))
        self.b_run.setObjectName("primary")
        self.b_run.clicked.connect(self._run)
        b_close = QPushButton(tr("Bezárás"))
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
        self.port.valueChanged.connect(self._port_changed)
        for c in self.prof.values():
            c.toggled.connect(lambda *_: self._regen())
        self._done = _Done()
        self._done.sig.connect(self._finished, Qt.QueuedConnection)
        self._regen(force=True)
        self._query()

    # -- parancsok
    def _port_changed(self, port: int):
        if self.name.text().strip() == self._auto_name:      # a portból képzett név kövesse a portot
            self.name.setText(netsrv.fw_rule_name(port))
        self._auto_name = netsrv.fw_rule_name(port)
        self._regen()

    def _params(self):
        return dict(name=self.name.text().strip(), mode=self.mode.currentData(), program=self.program.text().strip(),
                    port=self.port.value(), profiles=[k for k, c in self.prof.items() if c.isChecked()],
                    remoteip=self.remote.text(), localip=self.local.currentText())

    def _regen(self, force=False):
        if self._manual and not force:
            self.lbl_manual.setText(tr("Kézzel módosítva"))
            return
        self._setting = True
        self.cmds.setPlainText(build_commands(**self._params()))
        self._setting = False
        self._manual = False
        self.lbl_manual.setText("")

    def _edited(self):
        if not getattr(self, "_setting", False):
            self._manual = True
            self.lbl_manual.setText(tr("Kézzel módosítva"))

    def _save(self) -> bool:
        """Ment; hibás figyelő címnél szól, és azt az egy értéket nem menti (False)."""
        p = self._params()
        self.cfg = netsrv.load_config()
        bind = self.bind.currentText().strip() or "0.0.0.0"
        ok = bind in ("0.0.0.0", "127.0.0.1", self.cfg.get("bind")) or bind in netsrv.local_addresses()
        self.cfg.update(bind=bind if ok else self.cfg["bind"], fw_mode=p["mode"], fw_profiles=p["profiles"],
                        fw_name=self.cfg["fw_name"] if bad_rule_name(p["name"])
                        else "" if p["name"] == self._auto_name else p["name"],
                        fw_remoteip=_ips(p["remoteip"]), fw_localip=_ips(p["localip"]))
        netsrv.save_config(self.cfg)
        if not ok:
            QMessageBox.warning(self, tr("Tűzfal és hálózat"), tr(
                "A figyelő cím ({0}) nem tartozik ehhez a géphez, ezért nem került mentésre.").format(bind))
        return ok

    def _name_ok(self) -> bool:
        if bad_rule_name(self.name.text()):
            QMessageBox.warning(self, tr("Tűzfal"), tr("Adj meg egyedi szabálynevet (az „all” minden szabályt érintene)."))
            return False
        other = foreign_rules(self.name.text())
        if other:
            QMessageBox.warning(self, tr("Tűzfal"), tr(
                "Ilyen nevű szabálya már van egy másik programnak ({0}). Adj meg másik nevet, hogy az ne sérüljön."
            ).format(", ".join(other[:3])))
            return False
        return True

    # -- műveletek
    def _query(self):
        name = self.name.text().strip()
        self.out.setPlainText(f"netsh advfirewall firewall show rule name=\"{name}\" verbose\n\n" + query_rule(name))

    def _start(self, script: str, what: str):
        self.b_run.setEnabled(False)
        self.out.setPlainText(what + "…")
        threading.Thread(target=lambda: self._done.sig.emit(*run_elevated(script)), daemon=True).start()

    def _run(self):
        p = self._params()
        if not self._manual and not self._name_ok():
            return
        if not self._manual and not p["profiles"]:
            QMessageBox.warning(self, tr("Tűzfal"), tr("Jelölj be legalább egy hálózati profilt."))
            return
        if not self._manual and "public" in p["profiles"] and p["remoteip"].strip().lower() == "any":
            if QMessageBox.question(self, tr("Tűzfal"), tr("Nyilvános profil, korlátozás nélküli távoli címek. "
                                    "Folytatod?")) != QMessageBox.Yes:
                return
        if not self._save():
            return
        self._start(self.cmds.toPlainText(), tr("Végrehajtás"))

    def _delete(self):
        if not self._name_ok():
            return
        name = self.name.text().replace('"', "").strip()
        if QMessageBox.question(self, tr("Tűzfal"), tr('Törlöd a(z) „{0}” nevű bejövő szabály(oka)t?').format(name)) != QMessageBox.Yes:
            return
        self._start(f'{NETSH} advfirewall firewall delete rule name="{name}" dir=in', tr("Törlés"))

    def _finished(self, ok: bool, text: str):
        self.b_run.setEnabled(True)
        self.out.setPlainText(("" if ok else tr("HIBA: ")) + text)
        if ok:
            self.out.appendPlainText(tr("\n--- Állapot ---\n") + query_rule(self.name.text().strip()))

    def accept(self):
        if self._save():
            super().accept()

    def reject(self):
        self._save()
        super().reject()
