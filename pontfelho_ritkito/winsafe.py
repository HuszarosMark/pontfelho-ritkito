"""Óvatos rendszerműveletek: a program ugyanazon a gépen futhat, mint más (éles) szolgáltatások.

  * folyamat csak akkor állítható le, ha igazolhatóan a miénk (a folyamatszám mellett a létrehozás ideje is egyezik;
    a Windows a folyamatszámokat újra kiosztja);
  * portot csak akkor használunk, ha azon a gép egyetlen érintett címén sem figyel más – a lekérdezés passzív
    (a rendszer TCP-táblája), nem kapcsolódik más szolgáltatáshoz;
  * a szerveres feldolgozás memóriája korlátozott, és lemezből is marad tartalék.
"""
from __future__ import annotations

import ctypes
import os
import shutil
import socket
import struct
from ctypes import wintypes
from pathlib import Path

from .i18n import tr

_k = ctypes.WinDLL("kernel32", use_last_error=True)
_k.OpenProcess.restype = wintypes.HANDLE
_k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_k.CloseHandle.argtypes = [wintypes.HANDLE]
_k.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
_k.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
_k.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
_k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
_k.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                          ctypes.POINTER(wintypes.DWORD)]
_k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
_k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
_k.GetCurrentProcess.restype = wintypes.HANDLE
_k.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
_k.CreateJobObjectW.restype = wintypes.HANDLE
_k.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
_k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
_k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]

_QUERY, _TERMINATE, _SYNC = 0x1000, 0x0001, 0x00100000


# ---------------------------------------------------------------------------- folyamatok
def _started(h) -> int:
    c, e, k, u = (wintypes.FILETIME() for _ in range(4))
    if not _k.GetProcessTimes(h, *(ctypes.byref(x) for x in (c, e, k, u))):
        return 0
    return (c.dwHighDateTime << 32) | c.dwLowDateTime


def process_started(pid: int) -> int:
    """Az ÉLŐ folyamat létrehozásának ideje (0, ha nem fut vagy nem kérdezhető le). A pid-del együtt egyedi."""
    if pid <= 0:
        return 0
    h = _k.OpenProcess(_QUERY, False, pid)
    if not h:
        return 0
    try:
        code = wintypes.DWORD()
        _k.GetExitCodeProcess(h, ctypes.byref(code))
        return _started(h) if code.value == 259 else 0      # STILL_ACTIVE
    finally:
        _k.CloseHandle(h)


def process_image(pid: int) -> str:
    """A folyamat exe-jének teljes útja ('' ha nem kérdezhető le)."""
    h = _k.OpenProcess(_QUERY, False, pid)
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(32768)
        n = wintypes.DWORD(len(buf))
        return buf.value if _k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) else ""
    finally:
        _k.CloseHandle(h)


class _PE32(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("pid", wintypes.DWORD),
                ("heap", ctypes.c_void_p), ("module", wintypes.DWORD), ("threads", wintypes.DWORD),
                ("ppid", wintypes.DWORD), ("pri", wintypes.LONG), ("flags", wintypes.DWORD),
                ("exe", wintypes.WCHAR * 260)]


_k.Process32FirstW.argtypes = _k.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PE32)]


def _parents() -> dict[int, int]:
    snap = _k.CreateToolhelp32Snapshot(2, 0)
    if not snap or snap == wintypes.HANDLE(-1).value:
        return {}
    out, e = {}, _PE32()
    e.dwSize = ctypes.sizeof(_PE32)
    try:
        more = _k.Process32FirstW(snap, ctypes.byref(e))
        while more:
            out[e.pid] = e.ppid
            more = _k.Process32NextW(snap, ctypes.byref(e))
    finally:
        _k.CloseHandle(snap)
    return out


def own_tree(pid: int, started: int) -> list[tuple[int, int]]:
    """A (pid, started) folyamat és valódi leszármazottai. Gyerek csak az lehet, ami a szülője UTÁN indult:
    különben egy újra kiosztott folyamatszám miatt idegen folyamat is a fába kerülhetne (a taskkill /T ezért nem jó)."""
    if not started or process_started(pid) != started:
        return []
    par = _parents()
    tree, queue = [(pid, started)], [(pid, started)]
    while queue:
        p, t = queue.pop()
        for c, pp in par.items():
            if pp == p and c != p and all(c != x for x, _ in tree):
                ct = process_started(c)
                if ct >= t:
                    tree.append((c, ct))
                    queue.append((c, ct))
    return tree


def kill_own(pid: int, started: int) -> bool:
    """Leállítja a saját folyamatunkat a gyerekeivel együtt. Ha a pid közben másé lett, semmit nem tesz."""
    tree = own_tree(pid, started)
    for p, t in tree:
        if p == os.getpid() or p <= 4:
            continue
        h = _k.OpenProcess(_QUERY | _TERMINATE | _SYNC, False, p)
        if not h:
            continue
        try:
            if _started(h) == t:             # a megnyitott handle már nem cserélődhet ki alattunk
                _k.TerminateProcess(h, 1)
                _k.WaitForSingleObject(h, 5000)
        finally:
            _k.CloseHandle(h)
    return bool(tree)


def lower_priority() -> None:
    """Normál alatti prioritás: a többi szolgáltatás mindig előnyt kap a processzoron (a gyerekfolyamatok öröklik)."""
    _k.SetPriorityClass(_k.GetCurrentProcess(), 0x00004000)


# ---------------------------------------------------------------------------- portok
def _listeners(port: int) -> list[tuple[str, int]]:
    """(cím, pid) párok: ki figyel ezen a TCP-porton (IPv4 és IPv6), passzív lekérdezéssel."""
    ip = ctypes.WinDLL("iphlpapi")
    out = []
    for family, row, addr_len in ((socket.AF_INET, 24, 4), (socket.AF_INET6, 56, 16)):
        size = wintypes.DWORD(0)
        ip.GetExtendedTcpTable(None, ctypes.byref(size), False, int(family), 3, 0)   # TCP_TABLE_OWNER_PID_LISTENER
        for _ in range(5):       # a tábla közben nőhet
            buf = ctypes.create_string_buffer(size.value + 4096)
            size = wintypes.DWORD(len(buf))
            rc = ip.GetExtendedTcpTable(buf, ctypes.byref(size), False, int(family), 3, 0)
            if rc != 122:        # ERROR_INSUFFICIENT_BUFFER
                break
        if rc != 0:
            continue
        for i in range(struct.unpack_from("<I", buf, 0)[0]):
            o = 4 + i * row
            if family == socket.AF_INET:
                addr, p, pid = buf.raw[o + 4:o + 8], o + 8, o + 20
            else:
                addr, p, pid = buf.raw[o:o + addr_len], o + 20, o + 52
            if struct.unpack_from(">H", buf, p)[0] == port:
                out.append((socket.inet_ntop(family, addr), struct.unpack_from("<I", buf, pid)[0]))
    return out


def port_conflicts(port: int, bind: str = "0.0.0.0", own_pids=()) -> list[tuple[str, int]]:
    """Más programok figyelői, amelyekkel ütköznénk. A Windows egy konkrét címen akkor is engedne figyelni, ha egy
    másik szolgáltatás a 0.0.0.0-n használja a portot – ekkor ELVENNÉNK tőle az oda érkező forgalmat."""
    res = []
    for addr, pid in _listeners(port):
        if pid in own_pids:
            continue
        if (bind or "0.0.0.0") == "0.0.0.0" or addr in ("0.0.0.0", "::", bind):
            res.append((addr, pid))
    return res


def port_error(port: int, bind: str = "0.0.0.0", own_pids=()) -> str:
    """Üres szöveg, ha a port használható; különben érthető hiba a portot használó programmal és egy szabad porttal."""
    conf = port_conflicts(port, bind, own_pids)
    if not conf:
        if any(pid in own_pids for _, pid in _listeners(port)) or _can_bind(port, bind):
            return ""
        return tr("A {0}. portot a Windows nem engedi használni (lefoglalt tartomány).").format(port) + _suggest(port, bind)
    pid = conf[0][1]
    name = "Windows (HTTP.sys / IIS)" if pid == 4 else Path(process_image(pid)).name or tr("ismeretlen program")
    return tr("A {0}. portot már használja: {1} (PID {2}).").format(port, name, pid) + _suggest(port, bind)


def _can_bind(port: int, bind: str) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind((bind or "0.0.0.0", port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def _suggest(port: int, bind: str) -> str:
    for p in range(max(port, 8765) + 1, min(65535, max(port, 8765) + 300)):
        if not port_conflicts(p, bind) and _can_bind(p, bind):
            return " " + tr("Szabad például: {0}.").format(p)
    return ""


# ---------------------------------------------------------------------------- erőforrások
class _MS(ctypes.Structure):
    _fields_ = [("dwLength", wintypes.DWORD), ("load", wintypes.DWORD)] + [
        (n, ctypes.c_ulonglong) for n in ("totalPhys", "availPhys", "totalPage", "availPage", "totalVirt",
                                          "availVirt", "availExt")]


def usable_ram() -> int:
    """Ennyi memóriát használhatunk úgy, hogy a gép többi programjának is maradjon (min. 2 GB vagy a RAM 15%-a)."""
    m = _MS()
    m.dwLength = ctypes.sizeof(_MS)
    if not _k.GlobalMemoryStatusEx(ctypes.byref(m)):
        return 0
    return max(0, int(min(m.availPhys, m.availPage)) - max(2 << 30, int(m.totalPhys * 0.15)))


class _BASIC(ctypes.Structure):
    _fields_ = [("t1", ctypes.c_int64), ("t2", ctypes.c_int64), ("LimitFlags", wintypes.DWORD),
                ("minWs", ctypes.c_size_t), ("maxWs", ctypes.c_size_t), ("active", wintypes.DWORD),
                ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD), ("sched", wintypes.DWORD)]


class _EXT(ctypes.Structure):
    _fields_ = [("basic", _BASIC), ("io", ctypes.c_ulonglong * 6), ("procMem", ctypes.c_size_t),
                ("jobMem", ctypes.c_size_t), ("peakProc", ctypes.c_size_t), ("peakJob", ctypes.c_size_t)]


_job = None


def limit_this_process(limit: int | None = None) -> int:
    """A jelenlegi folyamat és gyerekei együtt legfeljebb ennyi memóriát foglalhatnak, normál alatti prioritással.
    A korlátot átlépve a feldolgozás hibával áll le, nem a gép többi szolgáltatása fogy ki a memóriából."""
    global _job
    limit = usable_ram() if limit is None else limit
    if limit < 512 << 20:
        raise RuntimeError(tr("Kevés a szabad memória a szerveren, a feldolgozás nem indult el."))
    lower_priority()
    _job = _k.CreateJobObjectW(None, None)
    info = _EXT()
    info.basic.LimitFlags = 0x200 | 0x2000        # JOB_MEMORY | KILL_ON_JOB_CLOSE (a gyerekek se maradjanak ott)
    info.jobMem = limit
    if not (_job and _k.SetInformationJobObject(_job, 9, ctypes.byref(info), ctypes.sizeof(info))
            and _k.AssignProcessToJobObject(_job, _k.GetCurrentProcess())):
        raise RuntimeError(tr("A feldolgozás memóriakorlátja nem állítható be."))
    return limit


def check_disk(folder, need: int) -> None:
    """Hiba, ha az írás után nem maradna elég szabad hely a meghajtón (tartalék: 5%, de 2–20 GB)."""
    p = Path(folder).resolve()
    while not p.exists() and p != p.parent:
        p = p.parent
    u = shutil.disk_usage(p)
    reserve = min(20 << 30, max(2 << 30, u.total // 20))
    if u.free - need < reserve:
        raise RuntimeError(tr("Kevés a szabad hely a(z) {0} meghajtón: kb. {1:.1f} GB kell, és {2:.0f} GB tartaléknak "
                              "meg kell maradnia (szabad: {3:.1f} GB).").format(
            p.drive or p, need / 2**30, reserve / 2**30, u.free / 2**30))

