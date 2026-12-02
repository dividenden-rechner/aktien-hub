"""Anzeigename umbenannter Firmen aus data/umbenennungen.json (Schluessel = Ticker)."""
import json, os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DATEI = os.path.join(_ROOT, "data", "umbenennungen.json")
_CACHE = None


def _karte():
    global _CACHE
    if _CACHE is None:
        try:
            d = json.load(open(_DATEI, encoding="utf-8"))
        except Exception:
            d = {}
        _CACHE = {k: v for k, v in d.items() if not k.startswith("_") and isinstance(v, dict) and v.get("name")}
    return _CACHE


def name_fuer(sym, name):
    """Neuer Anzeigename, wenn die Firma umbenannt wurde, sonst der bisherige Name."""
    v = _karte().get(sym)
    return v["name"] if v else name
