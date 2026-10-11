"""Asset Tracker Global — Previene repetición de material visual (SHA-256 + Perceptual dHash 64-bit)."""
import hashlib
import threading
from pathlib import Path
from typing import Optional, Set, Dict, List
import cv2
import numpy as np


def compute_visual_dhash(path: Path) -> Optional[int]:
    """Calcula dHash perceptual de 64 bits (9x8 grayscale) para imagen o frame central de video MP4."""
    try:
        p_str = str(path)
        ext = path.suffix.lower()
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


class AssetTracker:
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
    
    def register(self, path: Path, category: str = 'image', max_hamming: int = 5) -> bool:
        """Registra un asset. Retorna True si es NUEVO, False si ya fue usado (por ruta, SHA256 o dHash)."""
        with self._lock:
            p_obj = Path(path)
            path_str = str(p_obj.resolve())
            if path_str in self._paths:
                print(f"[tracker] ⚠️ DUPLICADO detectado: {p_obj.name} (ya usado)")
                return False
            file_hash = self._hash_file(p_obj)
            if file_hash and file_hash in self._hashes:
                print(f"[tracker] ⚠️ DUPLICADO por hash: {p_obj.name} (contenido idéntico a otro asset)")
                return False
            dh = compute_visual_dhash(p_obj)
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
            return True
    
    def is_used(self, path: Path, max_hamming: int = 5) -> bool:
        p_obj = Path(path)
        path_str = str(p_obj.resolve())
        if path_str in self._paths:
            return True
        if (h := self._hash_file(p_obj)) and h in self._hashes:
            return True
        return self.is_visually_similar(p_obj, max_hamming=max_hamming)
    
    def get_stats(self) -> dict:
        return {
            'total': len(self._paths),
            'unique_hashes': len(self._hashes),
            'unique_dhashes': len(self._dhashes),
            'by_category': dict(self._categories)
        }
    
    def reset(self):
        with self._lock:
            self._hashes.clear()
            self._dhashes.clear()
            self._paths.clear()
            self._categories.clear()
            print("[tracker] 🔄 Asset tracker reseteado")

tracker = AssetTracker()

