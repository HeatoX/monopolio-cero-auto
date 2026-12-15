"""Motor de Diversidad Temática y Control de Motivos Visuales (Motif Director).

Garantiza que ningún documental quede saturado por un único motivo visual
(ej. puentes, ríos, fachadas de edificios, o planos estáticos repetidos).

Reglas de Oro:
1. Cuota máxima global por motivo:
   - 'bridge': Máximo 3 planos en todo el documental (1 en cold open, 1 en clímax, 1 en epílogo).
   - 'river_water': Máximo 3 planos en todo el documental.
   - 'headquarters_facade': Máximo 2 planos en todo el documental.
   - 'nature_forest': 0 planos en temas financieros/corporativos.
2. Barrera semántica contextual de escena:
   - Un plano de puente o río SÓLO se permite si la escena actual menciona explícitamente
     términos como 'puente', 'bridge', 'blackfriars', 'río', 'támesis', 'thames'.
   - En escenas de bancos, balances, logia P2, Vaticano o juicios: BLOQUEO TOTAL de puentes y ríos.
3. Diversidad en Cold Open / Tráiler:
   - Máximo 1 plano de puente en los 12 planos iniciales.
   - Variedad obligatoria: Hook -> Retrato de Protagonista -> Dinero/Bóveda -> Sede/Vaticano -> Antagonista -> Prensa.
"""

from __future__ import annotations
import os
import re
import json
from pathlib import Path
from typing import Optional, Tuple, Dict, Any
from collections import Counter

# Palabras clave por motivo visual
MOTIF_KEYWORDS = {
    "bridge": (
        "bridge", "puente", "blackfriars", "viaduct", "overpass",
        "tower bridge", "london bridge", "pont", "puentes"
    ),
    "river_water": (
        "river", "thames", "tamesis", "waterway", "fluvial", "canal", "estuary", "aguas turbias"
    ),
    "nature_forest": (
        "nature", "tree", "forest", "bosque", "flower", "foliage", "leaves",
        "jungle", "wildlife", "garden", "meadow", "senderos", "park", "parque",
        "lake", "laguna", "sunny day", "walking in the park"
    ),
    "headquarters_facade": (
        "headquarter", "building", "campus", "facade", "office", "exterior_building",
        "skyscraper", "corporate building"
    ),
    "banking_finance": (
        "bank", "banco", "vault", "bóveda", "boveda", "ledger", "money", "cash",
        "dinero", "billetes", "currency", "counter", "calculator", "financial",
        "deposit", "trading", "stocks", "wall street", "ambrosiano", "briefcase",
        "contabilidad", "fajos"
    ),
    "courtroom_legal": (
        "court", "judge", "tribunal", "juez", "gavel", "lawsuit", "verdict",
        "trial", "hearing", "dossier", "juicio", "audiencia", "tribunale"
    ),
    "police_forensics": (
        "police", "policía", "policia", "forensic", "forense", "investigation",
        "crime", "crimen", "siren", "sirena", "evidence", "detective", "patrulla"
    ),
    "church_vatican": (
        "vatican", "vaticano", "church", "iglesia", "cathedral", "catedral",
        "basilica", "pope", "papa", "archbishop", "arzobispo", "marcinkus", "sant'angelo"
    ),
    "press_media": (
        "press", "prensa", "newspaper", "periódico", "periodico", "headline",
        "titular", "typewriter", "máquina de escribir", "broadcast", "newsroom", "printing"
    ),
    "portrait_figure": (
        "portrait", "retrato", "face", "founder", "calvi", "sindona", "gelli",
        "marcinkus", "andreotti", "headshot", "mugshot", "historical figure"
    )
}

# Límites máximos por documental completo
GLOBAL_MOTIF_LIMITS = {
    "bridge": 3,
    "river_water": 3,
    "headquarters_facade": 2,
    "nature_forest": 0,
}

_CATALOG_CACHE: Dict[str, Dict[str, Any]] = {}


def _get_catalog_meta(asset_path: Path) -> str:
    """Busca en semantic_visual_catalog.json la descripción y tags del archivo."""
    try:
        # Encontrar directorio work del proyecto
        parent = asset_path.parent
        work_dir = parent.parent if parent.name in ("clips", "real_assets", "images", "archive") else parent
        cat_file = work_dir / "semantic_visual_catalog.json"
        cat_key = str(cat_file.resolve())
        if cat_key not in _CATALOG_CACHE:
            if cat_file.exists():
                data = json.loads(cat_file.read_text(encoding="utf-8"))
                _CATALOG_CACHE[cat_key] = data.get("items", {})
            else:
                _CATALOG_CACHE[cat_key] = {}
        items = _CATALOG_CACHE[cat_key]
        # Buscar por nombre base o ruta completa
        fname = asset_path.name
        for k, v in items.items():
            if Path(k).name == fname:
                subj = v.get("subject", "")
                tags = " ".join(v.get("tags", []))
                return f"{subj} {tags}"
    except Exception:
        pass
    return ""


def classify_visual_motif(asset_path: str | Path, meta_desc: str = "", catalog: Optional[Dict] = None) -> str:
    """Clasifica un recurso visual en una categoría temática o motivo."""
    p = Path(asset_path) if asset_path else None
    p_str = p.name.lower() if p else ""
    desc_str = str(meta_desc or "").lower()

    if p and not desc_str:
        if catalog and isinstance(catalog, dict):
            items = catalog.get("items", catalog)
            for k, v in items.items():
                if Path(k).name == p.name:
                    desc_str = (v.get("subject", "") + " " + " ".join(v.get("tags", []))).lower()
                    break
        if not desc_str:
            desc_str = _get_catalog_meta(p).lower()

    combined = f"{p_str} {desc_str}"

    # Evaluar por orden de especificidad crítica
    for kw in MOTIF_KEYWORDS["bridge"]:
        if kw in combined:
            return "bridge"

    for kw in MOTIF_KEYWORDS["river_water"]:
        if kw in combined:
            return "river_water"

    for kw in MOTIF_KEYWORDS["nature_forest"]:
        if kw in combined:
            return "nature_forest"

    for kw in MOTIF_KEYWORDS["headquarters_facade"]:
        if kw in combined:
            return "headquarters_facade"

    for kw in MOTIF_KEYWORDS["courtroom_legal"]:
        if kw in combined:
            return "courtroom_legal"

    for kw in MOTIF_KEYWORDS["police_forensics"]:
        if kw in combined:
            return "police_forensics"

    for kw in MOTIF_KEYWORDS["church_vatican"]:
        if kw in combined:
            return "church_vatican"

    for kw in MOTIF_KEYWORDS["banking_finance"]:
        if kw in combined:
            return "banking_finance"

    for kw in MOTIF_KEYWORDS["press_media"]:
        if kw in combined:
            return "press_media"

    for kw in MOTIF_KEYWORDS["portrait_figure"]:
        if kw in combined:
            return "portrait_figure"

    return "general"


def is_scene_bridge_relevant(scene_narration: str = "", scene_desc: str = "") -> bool:
    """Determina si la escena actual trata realmente sobre el puente o el río."""
    combined = f"{scene_narration} {scene_desc}".lower()
    bridge_terms = ("puente", "bridge", "blackfriars", "támesis", "tamesis", "thames")
    return any(bt in combined for bt in bridge_terms)


class DocumentaryMotifDirector:
    """Director de Continuidad y Diversidad de Motivos Visuales para Documentales Maestros."""

    def __init__(self, topic_title: str = "", catalog: Optional[Dict] = None):
        self.topic_title = topic_title
        self.motif_counts = Counter()
        self.used_asset_paths = set()
        self.catalog = catalog
        self.is_financial_topic = any(
            k in topic_title.lower() for k in
            ("banco", "bank", "dinero", "money", "fraude", "monopolio", "calvi", "ambrosiano", "vaticano")
        )

    def can_use_asset(
        self,
        asset_path: str | Path,
        scene_narration: str = "",
        scene_desc: str = "",
        meta_desc: str = "",
        in_cold_open: bool = False
    ) -> Tuple[bool, str]:
        """Evalúa si un activo visual cumple con las reglas de diversidad y pertinencia contextual.

        Retorna: (permitido: bool, motivo_rechazo: str)
        """
        p_str = str(Path(asset_path).resolve()) if asset_path else ""
        if not p_str or not Path(p_str).exists():
            return False, "ARCHIVO_NO_EXISTE"

        motif = classify_visual_motif(asset_path, meta_desc, catalog=self.catalog)

        # Regla 1: Descartar clips de naturaleza en documentales financieros
        if motif == "nature_forest" and self.is_financial_topic:
            return False, "NATURALEZA_AJENA_A_TEMA_FINANCIERO"

        # Regla 2: Cuota en Cold Open (Máximo 1 plano de puente/río en el tráiler completo)
        if in_cold_open and motif in ("bridge", "river_water"):
            if self.motif_counts["bridge"] >= 1 or self.motif_counts["river_water"] >= 1:
                return False, "CUOTA_PUENTE_COLD_OPEN_ALCANZADA_MAX_1"

        # Regla 3: Cuota global en todo el documental
        limit = GLOBAL_MOTIF_LIMITS.get(motif)
        if limit is not None and self.motif_counts[motif] >= limit:
            return False, f"CUOTA_MAXIMA_{motif.upper()}_ALCANZADA_MAX_{limit}"

        # Regla 4: Barrera semántica contextual de escena
        # Si el motivo es puente o río, pero la escena NO habla del puente/río: BLOQUEAR
        if motif in ("bridge", "river_water"):
            if not is_scene_bridge_relevant(scene_narration, scene_desc) and not in_cold_open:
                return False, "ESCENA_NO_MENCIONA_PUENTE_RECHAZO_CONTEXTUAL"

        return True, "APROBADO"

    def record_asset_usage(self, asset_path: str | Path, meta_desc: str = ""):
        """Registra el uso de un activo e incrementa su contador de motivo."""
        motif = classify_visual_motif(asset_path, meta_desc, catalog=self.catalog)
        self.motif_counts[motif] += 1
        p_str = str(Path(asset_path).resolve()) if asset_path else ""
        if p_str:
            self.used_asset_paths.add(p_str)

    def get_summary(self) -> Dict[str, Any]:
        """Retorna un reporte de distribución de motivos."""
        return {
            "motif_counts": dict(self.motif_counts),
            "total_assets_used": len(self.used_asset_paths),
            "bridge_count": self.motif_counts.get("bridge", 0),
            "river_water_count": self.motif_counts.get("river_water", 0),
            "headquarters_count": self.motif_counts.get("headquarters_facade", 0),
            "banking_count": self.motif_counts.get("banking_finance", 0),
            "legal_count": self.motif_counts.get("courtroom_legal", 0),
            "police_count": self.motif_counts.get("police_forensics", 0),
        }
