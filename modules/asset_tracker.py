"""Rastreador Global de Assets — MONOPOLIO CERO.

Evita la repetición de clips de stock, fotos y queries de búsqueda
entre Shorts producidos en la misma semana.
"""

import json
import hashlib
from pathlib import Path
from datetime import datetime, timedelta

ROOT = Path(__file__).resolve().parents[1]
BRAIN_DIR = ROOT / "brain"
TRACKER_FILE = BRAIN_DIR / "asset_tracker.json"


def _load_tracker() -> dict:
    """Carga el tracker desde disco."""
    if not TRACKER_FILE.exists():
        return {"assets": [], "queries": []}
    try:
        with open(TRACKER_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if "assets" not in data:
            data["assets"] = []
        if "queries" not in data:
            data["queries"] = []
        return data
    except Exception:
        return {"assets": [], "queries": []}


def _save_tracker(data: dict):
    """Guarda el tracker a disco."""
    BRAIN_DIR.mkdir(parents=True, exist_ok=True)
    with open(TRACKER_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _hash_path(path: str) -> str:
    """Genera hash corto de una ruta/URL para comparación rápida."""
    return hashlib.md5(str(path).lower().strip().encode()).hexdigest()[:12]


def register_asset(asset_path: str, short_slug: str, asset_type: str = "video"):
    """Registra un asset (clip, foto, imagen) usado en un Short."""
    data = _load_tracker()
    entry = {
        "hash": _hash_path(asset_path),
        "path": str(asset_path)[:200],
        "slug": short_slug,
        "type": asset_type,
        "date": datetime.now().isoformat()
    }
    data["assets"].append(entry)
    # Limpiar entries más viejas de 30 días para no crecer infinito
    cutoff = (datetime.now() - timedelta(days=30)).isoformat()
    data["assets"] = [a for a in data["assets"] if a.get("date", "") > cutoff]
    _save_tracker(data)


def is_asset_used_recently(asset_path: str, days: int = 7) -> bool:
    """Verifica si un asset fue usado en los últimos N días."""
    data = _load_tracker()
    target_hash = _hash_path(asset_path)
    cutoff = (datetime.now() - timedelta(days=days)).isoformat()
    for entry in data.get("assets", []):
        if entry.get("hash") == target_hash and entry.get("date", "") > cutoff:
            return True
    return False


def register_query(query: str, short_slug: str):
    """Registra un search query usado para buscar stock footage."""
    data = _load_tracker()
    entry = {
        "query": query.lower().strip(),
        "slug": short_slug,
        "date": datetime.now().isoformat()
    }
    data["queries"].append(entry)
    cutoff = (datetime.now() - timedelta(days=30)).isoformat()
    data["queries"] = [q for q in data["queries"] if q.get("date", "") > cutoff]
    _save_tracker(data)


def get_used_queries(days: int = 7) -> set:
    """Retorna los search queries ya usados recientemente."""
    data = _load_tracker()
    cutoff = (datetime.now() - timedelta(days=days)).isoformat()
    return {
        q.get("query", "")
        for q in data.get("queries", [])
        if q.get("date", "") > cutoff
    }


def get_stats() -> dict:
    """Retorna estadísticas del tracker."""
    data = _load_tracker()
    cutoff_7d = (datetime.now() - timedelta(days=7)).isoformat()
    recent_assets = [a for a in data.get("assets", []) if a.get("date", "") > cutoff_7d]
    recent_queries = [q for q in data.get("queries", []) if q.get("date", "") > cutoff_7d]
    return {
        "total_assets": len(data.get("assets", [])),
        "recent_assets_7d": len(recent_assets),
        "total_queries": len(data.get("queries", [])),
        "recent_queries_7d": len(recent_queries),
        "unique_queries_7d": len({q.get("query", "") for q in recent_queries})
    }


# ═══════════════════════════════════════════════════════════════
# Objeto tracker singleton (compatibilidad con stock_footage.py)
# ═══════════════════════════════════════════════════════════════

class _AssetTracker:
    """Wrapper OOP para compatibilidad con `from modules.asset_tracker import tracker`."""

    def register(self, asset_path, asset_type: str = "video", slug: str = ""):
        """Registra un asset usado."""
        register_asset(str(asset_path), slug or "unknown", asset_type)

    def is_used(self, asset_path, days: int = 7) -> bool:
        """Verifica si un asset fue usado recientemente."""
        return is_asset_used_recently(str(asset_path), days)

    def register_search(self, query: str, slug: str = ""):
        """Registra un search query."""
        register_query(query, slug or "unknown")

    def used_queries(self, days: int = 7) -> set:
        """Retorna queries usados recientemente."""
        return get_used_queries(days)

    def stats(self) -> dict:
        return get_stats()


tracker = _AssetTracker()
