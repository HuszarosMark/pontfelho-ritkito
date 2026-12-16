"""Hálózati szerver üzem: jelszóval védett webes portál a helyi hálózatra.

A kliensek böngészőből érik el (https://<szerver>:<port>/; HTTPS kikapcsolva http://). Látják a megosztott mappa Potree nézeteit és
pontfelhő-fájljait, és a szerveren futtathatnak feldolgozást (tisztítás, ritkítás, Potree nézet készítése) –
a számítás a szerver erőforrásait használja, a kliensen csak a megjelenítés fut (a böngésző videokártyáján).

Felépítés (az összeomlás-tűrés miatt):
  * a felület (gui.py) indítja ezt a szervert külön folyamatként (``--server``), figyeli a szívverését,
    és ha leállna, újraindítja;
  * minden feldolgozás újabb külön folyamatban fut (``--job``), alacsonyabb prioritással; ha az elszáll
    (pl. elfogy a memória), a szerver és a nézők nem érzik meg.
Ez a modul szándékosan nem tölti be a nehéz könyvtárakat (numpy, open3d) – a szerver gyorsan indul.
"""
from __future__ import annotations

import ctypes
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import socket
import ssl
import subprocess
import sys
import threading
import time
import traceback
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlparse
from . import winsafe
from .i18n import tr

DEFAULT_PORT = 8765
POTREE_MARKER = ".pontfelho_nezo"   # = core.POTREE_MARKER
INPUT_EXTS = {".lgsx", ".lgs", ".e57", ".las", ".laz", ".ply", ".pts", ".ptx", ".pcd", ".xyz", ".txt", ".csv"}
EXPORT_EXTS = {"": "", "e57": ".e57", "las": ".las", "laz": ".laz", "pts": ".pts", "ply": ".ply"}
SESSION_HOURS = 12
HEARTBEAT_SEC = 3
EXIT_CONFIG = 3          # beállítási hiba (pl. foglalt port) – újraindítással nem javul

MIME = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
        ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
        ".json": "application/json; charset=utf-8", ".png": "image/png", ".jpg": "image/jpeg",
        ".svg": "image/svg+xml", ".gif": "image/gif", ".wasm": "application/wasm",
        ".bin": "application/octet-stream", ".map": "application/json", ".woff": "font/woff",
        ".woff2": "font/woff2", ".ttf": "font/ttf"}


# ---------------------------------------------------------------------------- beállítások
def config_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    d = Path(base) / "PontfelhoRitkito"   # a program korábbi neve: a meglévő beállítások miatt marad
    d.mkdir(parents=True, exist_ok=True)
    return d


def config_path() -> Path:
    return config_dir() / "szerver.json"


def state_path() -> Path:
    return config_dir() / "szerver_allapot.json"


def log_path() -> Path:
    return config_dir() / "szerver.log"


FW_NAME = "Point Cloud Hoster szerver"
FW_NAMES_OLD = (FW_NAME, "Pontfelho Ritkito szerver")   # 2.0.1 előtti, port nélküli szabálynevek


def fw_rule_name(port: int) -> str:
    """Portonként külön szabály: egy másik példány (más felhasználó, más port) szabályát ne írjuk felül."""
    return f"{FW_NAME} ({port})"


def default_config() -> dict:
    return {"port": DEFAULT_PORT, "pw_salt": "", "pw_hash": "", "library": "", "autostart": True,
            "allow_download": False, "bind": "0.0.0.0",
            # HTTPS: "auto" = saját helyi CA + szervertanúsítvány, "own" = megadott PEM fájlok (tls.py)
            "https": True, "tls_mode": "auto", "tls_cert": "", "tls_key": "",
            # tűzfal-szabály (a felület Tűzfal ablaka állítja)
            "fw_name": "", "fw_mode": "program_port", "fw_profiles": ["domain", "private"],
            "fw_remoteip": "LocalSubnet", "fw_localip": "any"}


def load_config(path: Path | None = None) -> dict:
    cfg = default_config()
    try:
        data = json.loads((path or config_path()).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    if isinstance(data, dict):   # sérült vagy kézzel elrontott érték helyett az alapértelmezés marad
        cfg.update({k: v for k, v in data.items() if k not in cfg or type(v) is type(cfg[k])})
    if not 1 <= cfg["port"] <= 65535:
        cfg["port"] = DEFAULT_PORT
    if cfg.get("fw_name") in FW_NAMES_OLD:
        cfg["fw_name"] = ""          # üres: a portból képzett név
    return cfg


def save_config(cfg: dict, path: Path | None = None) -> None:
    p = path or config_path()
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def hash_password(pw: str, salt: str | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), bytes.fromhex(salt), 200_000).hex()
    return salt, h


def check_password(cfg: dict, pw: str) -> bool:
    if not cfg.get("pw_hash"):
        return False
    return hmac.compare_digest(hash_password(pw, cfg["pw_salt"])[1], cfg["pw_hash"])


def config_problem(cfg: dict) -> str:
    """Üres szöveg, ha a szerver indítható; különben a hiba magyarul."""
    if not cfg.get("pw_hash"):
        return tr("Adj meg jelszót.")
    lib = cfg.get("library") or ""
    if not lib or not Path(lib).is_absolute() or not Path(lib).is_dir():
        return tr("Válassz létező megosztott mappát.")
    if not 1 <= int(cfg.get("port", 0)) <= 65535:
        return tr("Érvénytelen port.")
    b = cfg.get("bind") or "0.0.0.0"
    if b != "0.0.0.0" and b not in local_addresses() and b != "127.0.0.1":
        return tr('A figyelő cím ({0}) nem tartozik ehhez a géphez. Válassz másikat a Tűzfal / hálózat ablakban.').format(b)
    return ""


def local_addresses() -> list[str]:
    """A gép helyi hálózati IPv4 címei (amin a kliensek elérik)."""
    ips = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(info[4][0])
    except OSError:
        pass
    try:   # az alapértelmezett útvonal címe (csomag nem megy ki)
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ips.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    return sorted(i for i in ips if not i.startswith(("127.", "169.254.")))


# ---------------------------------------------------------------------------- folyamatok
def pid_alive(pid: int) -> bool:
    return winsafe.process_started(pid) != 0


def is_ours(rec: dict) -> bool:
    """A feljegyzett folyamat él-e, és valóban az-e, amit elindítottunk (a pid közben másé is lehet).
    A létrehozás ideje nélküli (2.0.1 előtti) feljegyzésnél az exe teljes útjának kell egyeznie."""
    try:
        pid = int(rec.get("pid") or 0)
    except (TypeError, ValueError):
        return False
    now = winsafe.process_started(pid)
    if not now:
        return False
    if rec.get("started_ft"):
        return rec["started_ft"] == now
    return os.path.normcase(winsafe.process_image(pid)) == os.path.normcase(sys.executable)


def kill_ours(rec: dict) -> None:
    """Leállítja a feljegyzett saját folyamatot és a gyerekeit; ha a pid már nem a miénk, nem tesz semmit."""
    if is_ours(rec):
        winsafe.kill_own(int(rec["pid"]), winsafe.process_started(int(rec["pid"])))


def self_command(*args: str) -> list[str]:
    """Ugyanennek a programnak az indítása más üzemmódban (telepítve és fejlesztéskor is)."""
    if getattr(sys, "frozen", False):
        return [sys.executable, *args]
    main = Path(__file__).resolve().parent.parent / "main.py"
    return [sys.executable, str(main), *args]


def read_state() -> dict:
    try:
        return json.loads(state_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def server_alive(st: dict | None = None) -> bool:
    """Fut-e a szerverfolyamat (friss szívverés és élő folyamat)."""
    st = read_state() if st is None else st
    return bool(st.get("pid")) and st.get("state") == "running" and is_ours(st) \
        and time.time() - float(st.get("beat", 0)) < HEARTBEAT_SEC * 5


def leftover_pid() -> int:
    """Élő szerverfolyamat, amelynek a szívverése elavult (pl. a gép most ébredt alvásból, vagy a szerver lefagyott)."""
    st = read_state()
    return int(st["pid"]) if st.get("state") == "running" and is_ours(st) else 0


def jobs_active() -> bool:
    """Van-e futó vagy várakozó feldolgozás a szerveren."""
    try:
        jobs = json.loads((config_dir() / "munkak" / "munkak.json").read_text(encoding="utf-8"))
        return any(j.get("state") in ("running", "queued") for j in jobs)
    except (OSError, ValueError, AttributeError, TypeError):
        return False


def _log(msg: str) -> None:
    try:
        p = log_path()
        if p.exists() and p.stat().st_size > 2_000_000:
            os.replace(p, p.with_suffix(".log.1"))
        with open(p, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg.rstrip() + "\n")
    except OSError:
        pass


# ---------------------------------------------------------------------------- feldolgozó munkák
_RESERVED = re.compile(r"(?i)^(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³])(\..*)?$")   # Windows eszköznevek


def _safe_name(name: str) -> str:
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")[:80].strip(" .")
    if _RESERVED.match(name):
        name = "_" + name
    return name or "nezet"


class JobQueue:
    """Egyszerre egy feldolgozás fut (a memória miatt); a többi sorban vár."""

    def __init__(self, library: Path, work: Path):
        self.library, self.work = library, work
        self.work.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.jobs: list[dict] = []
        self.procs: dict[str, subprocess.Popen] = {}
        self._load()
        threading.Thread(target=self._loop, daemon=True).start()

    def _file(self) -> Path:
        return self.work / "munkak.json"

    def _load(self):
        try:
            self.jobs = json.loads(self._file().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.jobs = []
        for j in self.jobs:   # egy előző futásból ottmaradt munkák
            if j["state"] in ("running", "queued"):
                if j.get("started_ft"):      # csak az igazolhatóan saját, ottmaradt feldolgozás
                    kill_ours(j)
                j["state"], j["message"] = "error", tr("Megszakadt (a szerver újraindult).")
        self.jobs = self.jobs[-50:]
        self._save()

    def _save(self):
        tmp = self._file().with_suffix(".tmp")
        tmp.write_text(json.dumps(self.jobs, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self._file())

    def public(self) -> list[dict]:
        keys = ("id", "source", "name", "state", "progress", "message", "created", "finished", "params")
        with self.lock:
            return [{k: j.get(k) for k in keys} for j in reversed(self.jobs)]

    def add(self, source: str, name: str, params: dict) -> dict:
        with self.lock:
            busy_names = {j["name"].lower() for j in self.jobs if j["state"] in ("queued", "running")}
            base, n = _safe_name(name), 1
            final = base

            def taken(nm: str) -> bool:
                # a nézet mappája ÉS minden lehetséges exportfájl (pl. nev.e57) szabad legyen: a feldolgozás
                # soha ne írjon felül meglévő fájlt (pl. az eredeti mérést) a megosztott mappában
                return nm.lower() in busy_names or any((self.library / (nm + ext)).exists()
                                                       for ext in EXPORT_EXTS.values())
            while taken(final):
                n += 1
                final = f"{base}_{n}"
            job = {"id": secrets.token_hex(6), "source": source, "name": final, "params": params,
                   "state": "queued", "progress": 0.0, "message": tr("Sorban vár…"), "created": time.time(),
                   "finished": None, "pid": 0}
            self.jobs.append(job)
            self.jobs = self.jobs[-50:]
            self._save()
            return job

    def cancel(self, jid: str) -> bool:
        with self.lock:
            for j in self.jobs:
                if j["id"] == jid and j["state"] in ("queued", "running"):
                    if j["state"] == "running" and j.get("pid"):
                        kill_ours(j)
                    j["state"], j["message"], j["finished"] = "cancelled", tr("Megszakítva."), time.time()
                    self._save()
                    return True
        return False

    def shutdown(self):
        with self.lock:
            for j in self.jobs:
                if j["state"] == "running" and j.get("pid"):
                    kill_ours(j)

    def _loop(self):
        while True:
            try:
                self._step()
            except Exception:  # noqa: BLE001 – a sor soha ne álljon le
                _log("munkasor hiba:\n" + traceback.format_exc())
            time.sleep(0.7)

    def _step(self):
        with self.lock:
            running = next((j for j in self.jobs if j["state"] == "running"), None)
            if running is None:
                nxt = next((j for j in self.jobs if j["state"] == "queued"), None)
                if nxt is None:
                    return
                spec = {"source": str(self.library / nxt["source"]), "out": str(self.library / nxt["name"]),
                        "title": nxt["name"], "status": str(self.work / f"{nxt['id']}.json"), **nxt["params"]}
                if nxt["params"].get("export"):
                    spec["export_path"] = str(self.library / (nxt["name"] + EXPORT_EXTS[nxt["params"]["export"]]))
                specf = self.work / f"{nxt['id']}_spec.json"
                specf.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
                flags = subprocess.CREATE_NO_WINDOW | 0x00004000   # BELOW_NORMAL_PRIORITY_CLASS
                p = subprocess.Popen(self_command("--job", str(specf)), creationflags=flags,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                self.procs[nxt["id"]] = p
                nxt.update(state="running", pid=p.pid, started_ft=winsafe.process_started(p.pid),
                           message=tr("Indul…"), started=time.time())
                self._save()
                return
            # a futó munka állapota
            stf = self.work / f"{running['id']}.json"
            try:
                st = json.loads(stf.read_text(encoding="utf-8"))
                running["progress"], running["message"] = float(st.get("progress", 0)), st.get("message", "")
            except (OSError, ValueError):
                st = {}
            p = self.procs.get(running["id"])
            ended = p.poll() is not None if p else not is_ours(running)
            if st.get("state") in ("done", "error") or ended:
                if st.get("state") == "done":
                    running["state"], running["progress"] = "done", 1.0
                else:
                    running["state"] = "error"
                    if not st.get("state"):
                        running["message"] = tr("A feldolgozás váratlanul leállt.")
                running["finished"] = time.time()
                self.procs.pop(running["id"], None)
                self._save()


def _n(n: int) -> str:
    from .i18n import fmt_n
    return fmt_n(n)


def run_job(spec_file: str) -> int:
    """A feldolgozó folyamat (``--job``): beolvasás → tisztítás → ritkítás → Potree nézet (+ export)."""
    spec = json.loads(Path(spec_file).read_text(encoding="utf-8"))
    stf = Path(spec["status"])
    last = [0.0]

    def write(state, progress, message, force=False):
        now = time.time()
        if not force and now - last[0] < 0.4:
            return
        last[0] = now
        tmp = stf.with_suffix(".tmp")
        tmp.write_text(json.dumps({"state": state, "progress": progress, "message": message},
                                  ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, stf)

    def stage(lo, hi):
        return lambda f, m: write("running", lo + (hi - lo) * max(0.0, min(1.0, f)), m)

    try:
        write("running", 0.0, tr("Programkönyvtárak betöltése…"), True)
        winsafe.limit_this_process()      # a gépen futó más szolgáltatásoknak is maradjon memória
        from . import core
        pc = core.load_cloud(spec["source"], 1, stage(0.0, 0.35))
        write("running", 0.35, tr("Pontsűrűség mérése…"), True)
        s = core.estimate_spacing(pc.xyz)
        n0 = len(pc)
        notes = [tr('eredeti: {0} pont, pontköz {1:.1f} mm').format(_n(n0), s * 1000)]
        flo = core.default_clean_params(len(pc), s) if spec.get("floating") else None
        frac = float(spec.get("sparse_frac") or 0)
        spa = (0.0, frac / 100.0) if frac > 0 else None
        if flo or spa:
            pc, st = core.clean_cloud(pc, floating=flo, sparse=spa, progress=stage(0.36, 0.5))
            notes.append(tr('tisztítás: {0} pont törölve').format(_n(st['removed'])))
        voxel = float(spec.get("voxel_mm") or 0) / 1000.0
        if voxel > s:
            write("running", 0.5, tr("Ritkítás…"), True)
            pc = core.voxel_downsample(pc, voxel)
            notes.append(tr('ritkítva: {0} pont ({1:.1f} mm)').format(_n(len(pc)), voxel * 1000))
        if spec.get("export_path"):
            winsafe.check_disk(Path(spec["export_path"]).parent, len(pc) * 80)
            core.export_cloud(pc, spec["export_path"], stage(0.52, 0.6))
            notes.append(tr("export: ") + Path(spec["export_path"]).name)
        core.export_potree(pc, spec["out"], spec["title"], stage(0.6, 0.99))
        write("done", 1.0, tr("Kész – ") + "; ".join(notes), True)
        return 0
    except Exception as ex:  # noqa: BLE001
        _log("feldolgozás hiba:\n" + traceback.format_exc())
        write("error", 0.0, tr("Hiba: {0}").format(ex), True)
        return 1


# ---------------------------------------------------------------------------- HTTP
def _page(name: str) -> bytes:
    """A webes portál oldalai (a csomag web mappájából)."""
    base = Path(sys._MEIPASS) / "pontfelho_ritkito" if hasattr(sys, "_MEIPASS") else Path(__file__).resolve().parent
    from .i18n import LANG
    if LANG != "hu":   # nyelvi változat: login.en.html stb.
        loc = base / "web" / name.replace(".html", f".{LANG}.html")
        if loc.exists():
            return loc.read_bytes()
    return (base / "web" / name).read_bytes()


class App:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.library = Path(cfg["library"]).resolve()
        self.sessions: dict[str, float] = {}
        self.fails: dict[str, list[float]] = {}
        self.lock = threading.Lock()
        self.jobs = JobQueue(self.library, config_dir() / "munkak")

    # -- munkamenetek
    def new_session(self) -> str:
        tok = secrets.token_urlsafe(32)
        with self.lock:
            now = time.time()
            self.sessions = {k: v for k, v in self.sessions.items() if v > now}
            self.sessions[tok] = now + SESSION_HOURS * 3600
        return tok

    def valid(self, tok: str | None) -> bool:
        if not tok:
            return False
        with self.lock:
            exp = self.sessions.get(tok)
            if exp and exp > time.time():
                self.sessions[tok] = time.time() + SESSION_HOURS * 3600
                return True
            return False

    def drop(self, tok: str | None):
        with self.lock:
            self.sessions.pop(tok or "", None)

    def locked_out(self, ip: str) -> int:
        """Hány másodpercig van még kizárva (5 rossz jelszó 5 percen belül → 60 mp)."""
        with self.lock:
            now = time.time()
            f = [t for t in self.fails.get(ip, []) if now - t < 300]
            self.fails[ip] = f
            if len(f) >= 5:
                return max(0, int(60 - (now - f[-1])))
            return 0

    def failed(self, ip: str):
        with self.lock:
            self.fails.setdefault(ip, []).append(time.time())

    # -- könyvtár
    def resolve(self, rel: str) -> Path | None:
        """Csak a megosztott mappán belüli út (nincs .. kiszökés)."""
        if not rel or "\x00" in rel:
            return None
        p = (self.library / rel).resolve()
        try:
            p.relative_to(self.library)
        except ValueError:
            return None
        return p

    def listing(self) -> dict:
        views, files = [], []
        try:
            entries = list(os.scandir(self.library))
        except OSError:
            entries = []
        for e in entries:
            try:
                if e.is_dir():
                    d = Path(e.path)
                    if (d / POTREE_MARKER).exists() and (d / "pointcloud" / "metadata.json").exists():
                        pts = 0
                        try:
                            pts = int(json.loads((d / "pointcloud" / "metadata.json").read_text("utf-8"))["points"])
                        except (OSError, ValueError, KeyError):
                            pass
                        views.append({"name": e.name, "points": pts,
                                      "mtime": (d / "pointcloud" / "metadata.json").stat().st_mtime})
                elif Path(e.name).suffix.lower() in INPUT_EXTS:
                    st = e.stat()
                    files.append({"name": e.name, "size": st.st_size, "mtime": st.st_mtime})
            except OSError:
                continue
        views.sort(key=lambda v: -v["mtime"])
        files.sort(key=lambda f: f["name"].lower())
        return {"views": views, "files": files, "allow_download": bool(self.cfg.get("allow_download")),
                "jobs": self.jobs.public(), "host": socket.gethostname()}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "PointCloudHoster"
    sys_version = ""
    timeout = 120
    app: App = None  # type: ignore[assignment]
    tls = False                       # HTTPS-en fut-e (a süti ekkor Secure)

    def log_message(self, fmt, *args):   # a sikeres kéréseket nem naplózzuk (Potree: sok ezer kérés)
        pass

    # -- segédek
    def _cookie(self) -> str | None:
        c = SimpleCookie()
        try:
            c.load(self.headers.get("Cookie", ""))
        except Exception:  # noqa: BLE001
            return None
        m = c.get("pr_sid")
        return m.value if m else None

    def _send(self, code: int, body: bytes, ctype: str, headers: dict | None = None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, obj, code: int = 200, headers: dict | None = None):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8",
                   headers)

    def _body(self) -> dict:
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = -1
        if n < 0 or n > 100_000:   # negatív hossz: a read(-1) a kapcsolat végéig, korlát nélkül olvasna
            self.close_connection = True
            raise ValueError(tr("túl nagy kérés"))
        raw = self.rfile.read(n) if n else b"{}"
        return json.loads(raw.decode("utf-8") or "{}")

    def _redirect(self, to: str):
        self._send(302, b"", "text/plain", {"Location": to})

    def _same_origin(self) -> bool:
        """Írási kéréseknél: csak a saját oldalunkról (CSRF ellen)."""
        origin = self.headers.get("Origin")
        if not origin:
            return True
        return urlparse(origin).netloc == self.headers.get("Host", "")

    # -- kiszolgálás
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        try:
            self._get()
        except (ConnectionError, TimeoutError):
            pass
        except Exception:  # noqa: BLE001
            _log("GET hiba " + self.path + "\n" + traceback.format_exc())
            try:
                self._send(500, tr("Belső hiba").encode("utf-8"), "text/plain; charset=utf-8")
            except Exception:  # noqa: BLE001
                pass

    def do_POST(self):
        try:
            self._post()
        except (ConnectionError, TimeoutError):
            pass
        except Exception as ex:  # noqa: BLE001
            _log("POST hiba " + self.path + "\n" + traceback.format_exc())
            try:
                self._json({"error": tr("Hiba: {0}").format(ex)}, 500)
            except Exception:  # noqa: BLE001
                pass

    def _get(self):
        url = urlparse(self.path)
        path = unquote(url.path)
        if path == "/login":
            return self._send(200, _page("login.html"), "text/html; charset=utf-8")
        if path == "/favicon.ico":
            return self._send(204, b"", "image/x-icon")
        if path in ("/tanusitvany", "/ca.crt"):
            page = cert_page(self.app.cfg, path)
            if page:
                return self._send(200, page[0], page[1], page[2])
        if not self.app.valid(self._cookie()):
            if path.startswith("/api/"):
                return self._json({"error": tr("Lépj be újra.")}, 401)
            return self._redirect("/login")
        if path in ("/", "/index.html"):
            return self._send(200, _page("portal.html"), "text/html; charset=utf-8")
        if path == "/api/library":
            return self._json(self.app.listing())
        if path.startswith("/v/"):
            parts = path[3:].split("/", 1)
            view = self.app.resolve(parts[0])
            if view is None or not (view / POTREE_MARKER).exists():
                return self._send(404, tr("Nincs ilyen nézet").encode("utf-8"), "text/plain; charset=utf-8")
            if len(parts) == 1:
                return self._redirect("/v/" + url.path[3:].split("/", 1)[0] + "/index.html")
            rel = parts[1] or "index.html"
            f = (view / rel).resolve()
            try:
                f.relative_to(view)
            except ValueError:
                return self._send(404, b"", "text/plain")
            return self._file(f)
        if path.startswith("/dl/"):
            if not self.app.cfg.get("allow_download"):
                return self._send(403, tr("A letöltés ki van kapcsolva a szerveren.").encode("utf-8"),
                                  "text/plain; charset=utf-8")
            f = self.app.resolve(path[4:])
            if f is None or f.parent != self.app.library or f.suffix.lower() not in INPUT_EXTS:
                return self._send(404, b"", "text/plain")
            return self._file(f, attachment=True)
        return self._send(404, tr("Nincs ilyen oldal").encode("utf-8"), "text/plain; charset=utf-8")

    def _file(self, f: Path, attachment: bool = False):
        if not f.is_file():
            return self._send(404, b"", "text/plain")
        ctype = MIME.get(f.suffix.lower()) or mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        size = f.stat().st_size
        start, end = 0, size - 1
        rng = self.headers.get("Range")
        code = 200
        if rng and rng.startswith("bytes="):
            a, _, b = rng[6:].split(",")[0].partition("-")
            try:
                if a == "":
                    start = max(0, size - int(b))
                else:
                    start = int(a)
                    if b:
                        end = min(int(b), size - 1)
            except ValueError:
                start, end = 0, size - 1
            if start > end or start >= size:
                return self._send(416, b"", "text/plain", {"Content-Range": f"bytes */{size}"})
            code = 206
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-cache")
        if code == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        if attachment:
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(f.name)}")
        self.end_headers()
        if self.command == "HEAD":
            return
        with open(f, "rb") as fh:
            fh.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = fh.read(min(262144, left))
                if not chunk:
                    break
                self.wfile.write(chunk)
                left -= len(chunk)

    def _post(self):
        path = urlparse(self.path).path
        ip = self.client_address[0]
        if not self._same_origin():
            return self._json({"error": tr("Tiltott kérés.")}, 403)
        if path == "/api/login":
            wait = self.app.locked_out(ip)
            if wait:
                return self._json({"error": tr('Túl sok hibás próbálkozás. Várj {0} másodpercet.').format(wait)}, 429)
            pw = str(self._body().get("password", ""))
            if not check_password(self.app.cfg, pw):
                self.app.failed(ip)
                _log(f"hibás jelszó: {ip}")
                time.sleep(0.6)
                return self._json({"error": tr("Hibás jelszó.")}, 403)
            tok = self.app.new_session()
            _log(f"belépés: {ip}")
            return self._json({"ok": True}, 200, {
                "Set-Cookie": f"pr_sid={tok}; Path=/; HttpOnly; SameSite=Strict; Max-Age={SESSION_HOURS * 3600}"
                              + ("; Secure" if self.tls else "")})
        if path == "/api/logout":
            self.app.drop(self._cookie())
            return self._json({"ok": True}, 200, {"Set-Cookie": "pr_sid=; Path=/; Max-Age=0"})
        if not self.app.valid(self._cookie()):
            return self._json({"error": tr("Lépj be újra.")}, 401)
        if path == "/api/jobs":
            b = self._body()
            src = self.app.resolve(str(b.get("source", "")))
            if src is None or not src.is_file() or src.parent != self.app.library \
                    or src.suffix.lower() not in INPUT_EXTS:
                return self._json({"error": tr("Nincs ilyen forrásfájl a megosztott mappában.")}, 400)
            exp = str(b.get("export") or "")
            if exp not in EXPORT_EXTS:
                return self._json({"error": tr("Ismeretlen exportformátum.")}, 400)
            params = {"voxel_mm": max(0.0, min(1000.0, float(b.get("voxel_mm") or 0))),
                      "floating": bool(b.get("floating")),
                      "sparse_frac": max(0.0, min(90.0, float(b.get("sparse_frac") or 0))),
                      "export": exp}
            name = str(b.get("name") or Path(src.name).stem + "_nezet")
            job = self.app.jobs.add(src.name, name, params)
            _log(f"új feldolgozás {job['id']} ({ip}): {src.name} → {job['name']} {params}")
            return self._json({"ok": True, "id": job["id"], "name": job["name"]})
        m = re.fullmatch(r"/api/jobs/([0-9a-f]+)/cancel", path)
        if m:
            return self._json({"ok": self.app.jobs.cancel(m.group(1))})
        return self._json({"error": tr("Ismeretlen kérés.")}, 404)


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False      # Windowson a reuse két szervert engedne ugyanarra a portra
    request_queue_size = 64

    ssl_ctx = None                   # HTTPS-nél a TLS-környezet
    cfg: dict = {}

    def finish_request(self, request, client_address):
        """HTTPS-nél itt (a kérés saját szálában) történik a TLS kézfogás, így egy lassú kliens nem
        tartja fel a többit. Ha a böngésző sima http://-vel jön ugyanerre a portra, átirányítjuk."""
        if self.ssl_ctx is None:
            return super().finish_request(request, client_address)
        request.settimeout(15)
        try:
            first = request.recv(1, socket.MSG_PEEK)
        except OSError:
            return
        if not first:
            return
        if first != b"\x16":            # nem TLS ClientHello → sima HTTP kérés
            return _plain_http(request, self.cfg)
        try:
            tls_sock = self.ssl_ctx.wrap_socket(request, server_side=True)
        except (ssl.SSLError, OSError):
            return                        # pl. a kliens nem fogadta el a tanúsítványt
        try:
            super().finish_request(tls_sock, client_address)
        finally:
            try:
                tls_sock.close()
            except OSError:
                pass

    def handle_error(self, request, client_address):   # a kapcsolatonkénti hibák ne kerüljenek a konzolra
        exc = sys.exc_info()[1]
        if not isinstance(exc, (ConnectionError, TimeoutError)):
            _log("kapcsolat hiba:\n" + traceback.format_exc())


def cert_page(cfg: dict, path: str) -> tuple[bytes, str, dict] | None:
    """A helyi CA letöltése és a telepítési útmutató (bejelentkezés nélkül is: nyilvános adat)."""
    if path not in ("/tanusitvany", "/ca.crt") or not cfg.get("https") or cfg.get("tls_mode") == "own":
        return None
    from . import tls
    ca = tls.ca_cert_path()
    if not ca.exists():
        return None
    if path == "/ca.crt":
        host = re.sub(r"[^A-Za-z0-9_-]", "_", socket.gethostname())
        return ca.read_bytes(), "application/x-x509-ca-cert", {
            "Content-Disposition": f'attachment; filename="PointCloudHoster-CA-{host}.crt"'}
    html = _page("tanusitvany.html").decode("utf-8")
    html = html.replace("{{FP}}", tls.fingerprint(ca)).replace("{{HOST}}", socket.gethostname())
    return html.encode("utf-8"), "text/html; charset=utf-8", {}


def _plain_http(sock: socket.socket, cfg: dict) -> None:
    """Sima HTTP kérés a HTTPS portra: a tanúsítvány-oldalt kiszolgáljuk, minden mást átirányítunk."""
    data = b""
    try:
        while b"\r\n\r\n" not in data and len(data) < 16384:
            chunk = sock.recv(4096)
            if not chunk:
                break
            data += chunk
        head = data.split(b"\r\n\r\n", 1)[0].decode("latin-1", "replace").split("\r\n")
        parts = head[0].split(" ")
        target = parts[1] if len(parts) >= 2 and parts[1].startswith("/") else "/"
        host = next((h.split(":", 1)[1].strip() for h in head[1:] if h.lower().startswith("host:")), "")
        if not re.fullmatch(r"[A-Za-z0-9.\-\[\]:]{1,255}", host):
            host = ""
        page = cert_page(cfg, urlparse(target).path)
        if page:
            body, ctype, extra = page
            hdr = f"HTTP/1.1 200 OK\r\nContent-Type: {ctype}\r\nContent-Length: {len(body)}\r\n" \
                  + "".join(f"{k}: {v}\r\n" for k, v in extra.items()) \
                  + "Cache-Control: no-store\r\nConnection: close\r\n\r\n"
            sock.sendall(hdr.encode("latin-1") + (body if parts[0] != "HEAD" else b""))
        elif host:
            port = int(cfg.get("port") or 0)
            if not re.search(r":\d+$", host) and port not in (0, 443):
                host += f":{port}"       # a 80-as portnál a böngésző a Host fejlécben nem küldi a portot
            body = tr("Ez a szerver csak HTTPS-en érhető el.").encode("utf-8")
            sock.sendall((f"HTTP/1.1 301 Moved Permanently\r\nLocation: https://{host}{target}\r\n"
                          f"Content-Type: text/plain; charset=utf-8\r\nContent-Length: {len(body)}\r\n"
                          "Connection: close\r\n\r\n").encode("latin-1") + body)
        else:
            sock.sendall(b"HTTP/1.1 400 Bad Request\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
    except OSError:
        pass


def run_server(cfg_file: str | None = None) -> int:
    """A szerverfolyamat (``--server``). Csak a leállításig (kill) fut."""
    winsafe.lower_priority()      # a gépen futó más szolgáltatások kapjanak előnyt
    cfg = load_config(Path(cfg_file) if cfg_file else None)

    def state(**kw):
        st = {"pid": os.getpid(), "started_ft": winsafe.process_started(os.getpid()), "port": cfg.get("port"), "beat": time.time(), **kw}
        try:
            tmp = state_path().with_suffix(".tmp")
            tmp.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, state_path())
        except OSError:
            pass

    prob = config_problem(cfg)
    if prob:
        state(state="error", error=prob)
        return EXIT_CONFIG
    port = int(cfg["port"])
    ctx = None
    if cfg.get("https"):
        try:
            from . import tls
            ctx = tls.server_context(cfg)
        except Exception as ex:  # noqa: BLE001
            msg = str(ex) if isinstance(ex, RuntimeError) else f"HTTPS: {ex}"
            _log(msg + "\n" + traceback.format_exc())
            state(state="error", error=msg)
            return EXIT_CONFIG
    # Automatikus indításnál és újraindításnál is: foglalt portra soha nem ülünk rá (a Windows egy konkrét címen
    # engedné, és elvennénk a másik szolgáltatás forgalmát). Az épp leálló saját szerverre pár másodpercet várunk.
    bind = cfg.get("bind") or "0.0.0.0"
    msg = winsafe.port_error(port, bind)
    for _ in range(6):
        if not msg or not any(os.path.normcase(winsafe.process_image(p)) == os.path.normcase(sys.executable)
                              for _a, p in winsafe.port_conflicts(port, bind)):
            break
        time.sleep(0.5)
        msg = winsafe.port_error(port, bind)
    if msg:
        state(state="error", error=msg)
        _log(msg)
        return EXIT_CONFIG
    try:
        httpd = _Server((bind, port), Handler)
    except OSError as ex:
        msg = tr('A {0}-as port foglalt vagy nem használható ({1}). Válassz másik portot.').format(port, ex.strerror or ex)
        state(state="error", error=msg)
        _log(msg)
        return EXIT_CONFIG
    httpd.ssl_ctx, httpd.cfg = ctx, cfg
    Handler.app = App(cfg)
    Handler.tls = ctx is not None
    scheme = "https" if ctx else "http"
    extra = {"scheme": scheme}
    if ctx and cfg.get("tls_mode") != "own":
        from . import tls
        extra["ca_fp"] = tls.fingerprint(tls.ca_cert_path())
    _log(f"szerver indult: {scheme}, port {port}, mappa {cfg['library']}")

    def beat():
        b = cfg.get("bind") or "0.0.0.0"
        known, checked = local_addresses(), time.time()
        while True:
            addrs = local_addresses()
            state(state="running", bind=b, addresses=addrs if b == "0.0.0.0" else [b], **extra)
            # a saját tanúsítvány megújítása futás közben is (új IP-cím, naponta a lejárat miatt)
            if ctx and cfg.get("tls_mode") != "own" and (addrs != known or time.time() - checked > 86400):
                known, checked = addrs, time.time()
                try:
                    httpd.ssl_ctx = tls.server_context(cfg)
                    extra["ca_fp"] = tls.fingerprint(tls.ca_cert_path())
                except Exception:  # noqa: BLE001
                    _log("tanúsítvány megújítása sikertelen:\n" + traceback.format_exc())
            time.sleep(HEARTBEAT_SEC)

    threading.Thread(target=beat, daemon=True).start()
    while True:   # a kiszolgáló hurok hibája se állítsa le a szervert
        try:
            httpd.serve_forever(poll_interval=0.5)
        except Exception:  # noqa: BLE001
            _log("kiszolgáló hurok hiba:\n" + traceback.format_exc())
            time.sleep(1)

