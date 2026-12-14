"""Nyelvválasztás és fordítás (magyar / angol).

A nyelvet a telepítő írja a program mappájába (``language.ini``: ``[app] lang=hungarian|english``).
Felülírható a ``PR_LANG`` környezeti változóval (``hu`` / ``en``). A gyerekfolyamatok (szerver,
feldolgozás, LGSX-olvasó, nézőszerver) a ``PR_LANG``-ot öröklik, így mind ugyanazon a nyelven szól.

A fordítás kulcsa maga a magyar szöveg: ``tr("Mentés")`` angolul ``"Save"``, magyarul változatlan.
Ha egy szövegnek nincs fordítása, magyarul jelenik meg (nem omlik össze).
"""
from __future__ import annotations

import configparser
import os
import sys
from pathlib import Path


def _detect() -> str:
    env = (os.environ.get("PR_LANG") or "").strip().lower()
    if env in ("hu", "en"):
        return env
    base = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
    ini = base / "language.ini"
    if ini.exists():
        cp = configparser.ConfigParser()
        try:
            cp.read(ini, encoding="utf-8-sig")
            v = cp.get("app", "lang", fallback="").strip().lower()
            if v in ("english", "en"):
                return "en"
            if v in ("hungarian", "hu"):
                return "hu"
        except (configparser.Error, OSError):
            pass
    return "hu"


LANG = _detect()
os.environ["PR_LANG"] = LANG          # a gyerekfolyamatok is ezt kapják

if LANG == "en":
    from .i18n_en import EN as _EN
else:
    _EN = {}


def tr(text: str) -> str:
    """A felhasználónak szóló szöveg az aktuális nyelven."""
    return _EN.get(text, text) if _EN else text


def fmt_n(n: int) -> str:
    """Egész szám ezres tagolással (magyar: szóköz, angol: vessző)."""
    s = f"{n:,}"
    return s if LANG == "en" else s.replace(",", " ")
