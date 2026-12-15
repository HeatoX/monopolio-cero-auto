"""Rastreador Global de Assets — MONOPOLIO CERO.

Combina:
1. Deduplicación perceptual en memoria por SHA-256 + Perceptual dHash 64-bit para evitar planos idénticos.
2. Registro histórico persistente en disco (brain/asset_tracker.json) para evitar repetición entre Shorts y Documentales producidos en días consecutivos.
"""

import sys
import json
import hashlib
import threading
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Set, Dict, List
import numpy as np

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

try:
    import cv2
except ImportError:
    cv2 = None

ROOT = Path(__file__).resolve().parents[1]
BRAIN_DIR = ROOT / "brain"
TRACKER_FILE = BRAIN_DIR / "asset_tracker.json"


# ═══════════════════════════════════════════════════════════════
# Hasheo Perceptual dHash 64-bit (Visual & Video Frame Matching)
# ═══════════════════════════════════════════════════════════════

def compute_visual_dhash(path: Path) -> Optional[int]:
    """Calcula dHash perceptual de 64 bits (9x8 grayscale) para imagen o frame central de video MP4."""
    if cv2 is None:
        return None
    try:
        p_obj = Path(path)
        if not p_obj.exists():
            return None
        p_str = str(p_obj)
        ext = p_obj.suffix.lower()
        frame = None
        if ext in (".mp4", ".mov", ".webm", ".mkv", ".avi"):
            cap = cv2.VideoCapture(p_str)
            if cap.isOpened():
                n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
                if n_frames > 4:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, n_frames // 2)
                ok, frm = cap.read()
                if ok and frm is not None:
                    frame = frm
            cap.release()
        else:
            frame = cv2.imread(p_str)

        if frame is None or frame.size == 0:
            return None

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        resized = cv2.resize(gray, (9, 8), interpolation=cv2.INTER_AREA)
        diff = resized[:, 1:] > resized[:, :-1]
        bits = diff.flatten()
        val = 0
        for b in bits:
            val = (val << 1) | int(bool(b))
        return val
    except Exception:
        return None


def hamming_distance(h1: int, h2: int) -> int:
    """Distancia de Hamming entre dos hashes perceptuales de 64 bits."""
    return (h1 ^ h2).bit_count()


# ═══════════════════════════════════════════════════════════════
# Almacenamiento Persistente en Disco (brain/asset_tracker.json)
# ═══════════════════════════════════════════════════════════════

def _load_tracker() -> dict:
    """Carga el tracker desde disco."""
    if not TRACKER_FILE.exists():
        return {"assets": [], "queries": []}
    try:
        with open(TRACKER_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return {"assets": [], "queries": []}
        if "assets" not in data:
            data["assets"] = []
        if "queries" not in data:
            data["queries"] = []
        return data
    except Exception:
        return {"assets": [], "queries": []}


def _save_tracker(data: dict):
    """Guarda el tracker a disco."""
    try:
        BRAIN_DIR.mkdir(parents=True, exist_ok=True)
        with open(TRACKER_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[tracker] ⚠️ Error guardando asset_tracker.json: {e}")


def _hash_path(path: str) -> str:
    """Genera hash corto de una ruta/URL para comparación rápida."""
    return hashlib.md5(str(path).lower().strip().encode()).hexdigest()[:12]


def register_asset(asset_path: str, short_slug: str, asset_type: str = "video"):
    """Registra un asset (clip, foto, imagen) usado en un Short o Documental."""
    data = _load_tracker()
    entry = {
        "hash": _hash_path(asset_path),
        "path": str(asset_path)[:200],
        "slug": short_slug,
        "type": asset_type,
        "date": datetime.now().isoformat()
    }
    data["assets"].append(entry)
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
# Clase AssetTracker Singleton (Compatible con app.py, master_director y stock_footage)
# ═══════════════════════════════════════════════════════════════

class AssetTracker:
    """Gestor unificado de rastreo de assets con soporte para:
    - reset() por producción (garantiza cero repetición en el documental/short actual).
    - deduplicación perceptual dHash 64-bit y SHA-256.
    - persistencia en disco de queries y assets.
    """
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._hashes: Set[str] = set()
                    cls._instance._dhashes: List[int] = []
                    cls._instance._paths: Set[str] = set()
                    cls._instance._categories: Dict[str, int] = {}
        return cls._instance

    def _hash_file(self, path: Path) -> Optional[str]:
        try:
            h = hashlib.sha256()
            with open(path, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b''):
                    h.update(chunk)
            return h.hexdigest()
        except Exception:
            return None

    def is_visually_similar(self, path: Path, max_hamming: int = 5) -> bool:
        """Verifica si una imagen o video es visualmente idéntico/casi idéntico por dHash."""
        dh = compute_visual_dhash(Path(path))
        if dh is None:
            return False
        for existing_dh in self._dhashes:
            if hamming_distance(dh, existing_dh) <= max_hamming:
                return True
        return False

    def register(self, path, category: str = 'image', max_hamming: int = 5, slug: str = "", asset_type: str = "") -> bool:
        """Registra un asset tanto en memoria (dHash/SHA256) como en disco."""
        with self._lock:
            p_obj = Path(path)
            path_str = str(p_obj.resolve()) if p_obj.exists() else str(path)
            if path_str in self._paths:
                print(f"[tracker] ⚠️ DUPLICADO detectado: {p_obj.name} (ya usado en producción actual)")
                return False
            file_hash = self._hash_file(p_obj) if p_obj.exists() and p_obj.is_file() else None
            if file_hash and file_hash in self._hashes:
                print(f"[tracker] ⚠️ DUPLICADO por hash: {p_obj.name} (contenido idéntico a otro asset)")
                return False
            dh = compute_visual_dhash(p_obj) if p_obj.exists() else None
            if dh is not None:
                for existing_dh in self._dhashes:
                    if hamming_distance(dh, existing_dh) <= max_hamming:
                        print(f"[tracker] ⚠️ DUPLICADO perceptual dHash: {p_obj.name} (distancia <= {max_hamming})")
                        return False
                self._dhashes.append(dh)
            self._paths.add(path_str)
            if file_hash:
                self._hashes.add(file_hash)
            self._categories[category] = self._categories.get(category, 0) + 1

            # Registrar también en disco para persistencia entre ejecuciones
            register_asset(path_str, slug or "current", asset_type or category)
            return True

    def is_used(self, path, max_hamming: int = 5, days: int = 7) -> bool:
        """Verifica si un asset fue usado en la sesión actual o en los últimos N días."""
        p_obj = Path(path)
        path_str = str(p_obj.resolve()) if p_obj.exists() else str(path)
        if path_str in self._paths:
            return True
        if p_obj.exists() and p_obj.is_file():
            if (h := self._hash_file(p_obj)) and h in self._hashes:
                return True
            if self.is_visually_similar(p_obj, max_hamming=max_hamming):
                return True
        return is_asset_used_recently(path_str, days=days)

    def register_search(self, query: str, slug: str = ""):
        """Registra un search query usado."""
        register_query(query, slug or "unknown")

    def used_queries(self, days: int = 7) -> set:
        """Retorna queries usados recientemente."""
        return get_used_queries(days)

    def stats(self) -> dict:
        return self.get_stats()

    def get_stats(self) -> dict:
        """Retorna estadísticas tanto en memoria como globales en disco."""
        disk_stats = get_stats()
        return {
            'session_paths': len(self._paths),
            'session_hashes': len(self._hashes),
            'session_dhashes': len(self._dhashes),
            'session_by_category': dict(self._categories),
            'disk_stats': disk_stats
        }

    def reset(self):
        """Reinicia el registro en memoria para garantizar una producción limpia."""
        with self._lock:
            self._hashes.clear()
            self._dhashes.clear()
            self._paths.clear()
            self._categories.clear()
            print("[tracker] 🔄 Asset tracker reseteado para nueva producción")


_AssetTracker = AssetTracker
tracker = AssetTracker()
