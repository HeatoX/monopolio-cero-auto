"""Variantes de imagen por escena: cada plano rota por a,b,c,d... en vez de reutilizar solo a/b."""
from pathlib import Path


def scene_variants(img_dir: Path, sc_id: int) -> list:
    out = []
    for suf in ("a", "b", "c", "d", "e", "f"):
        p = Path(img_dir) / f"scene_{sc_id:03d}_{suf}.jpg"
        if p.exists() and p.stat().st_size > 5000:
            out.append(p)
    return out


def pick_pair(variants: list, shot_idx: int, fallback_a, fallback_b):
    """Devuelve (img_a, img_b) distintas para el plano shot_idx rotando por el pool de variantes."""
    if len(variants) < 2:
        return fallback_a, fallback_b
    n = max(1, len(variants))
    return variants[(2 * shot_idx) % n], variants[(2 * shot_idx + 1) % n]
