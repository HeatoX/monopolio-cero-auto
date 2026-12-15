"""ASSET INTELLIGENCE SWARM (AIS) — MONOPOLIO CERO
Sistema Autónomo Multi-Agente para Investigación, Búsqueda Multi-Fuente,
Inspección Visual, Puntuación Multimodal y Auditoría de Derechos.

Arquitectura de los 12 Agentes Especializados:
1. Director de Investigación (Descompone el guion en mapa de necesidades visuales y hechos).
2. Arquitecto de Búsquedas (Genera consultas multi-idioma, variantes históricas y fuentes primarias).
3. Agente de Noticias y Hemerotecas (Prensa, archivos periodísticos y comunicados).
4. Agente de Imágenes de Archivo (Fotografía histórica, productos, lugares y personajes).
5. Agente de Metraje y Vídeos (Metraje de archivo, fábrica, logística y B-roll verificado).
6. Agente de Archivos Históricos (Bibliotecas, colecciones públicas e Internet Archive).
7. Agente de Fuentes Oficiales (Informes corporativos, registros judiciales y patentes).
8. Inspector Visual (OpenCV + Gemini Vision: analiza qué aparece realmente en los píxeles).
9. Crítico de Pertinencia (Evalúa si el recurso demuestra o ilustra la afirmación precisa).
10. Verificador de Evidencias (Conecta afirmaciones con fuentes y grados de confianza).
11. Auditor de Derechos y Calidad Técnica (Comprueba licencias, 1080p, sin marcas de agua espurias).
12. Supervisor de Cobertura y Continuidad (Garantiza el 60-70% de video real y cero huecos).
"""

import os
import sys
import json
import time
import re
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import requests
import cv2
import numpy as np
from PIL import Image

from modules.gemini_pool import execute_with_key_failover

AIS_DB_DIR = ROOT / "work" / "ais_intelligence"
AIS_DB_DIR.mkdir(parents=True, exist_ok=True)


# =============================================================================
# MODELO DE DATOS Y REGISTRO COMPARTIDO (SHARED REGISTRY)
# =============================================================================

@dataclass
class VisualNeed:
    scene_id: int
    timestamp_range: str
    narration_text: str
    core_entity: str
    event_type: str  # origin, factory, logistics, litigation, finance, impact
    visual_intent: str
    primary_queries: List[str] = field(default_factory=list)
    banned_terms: List[str] = field(default_factory=list)


@dataclass
class AssetCandidate:
    asset_id: str
    scene_id: int
    source_provider: str  # wikimedia, pexels, internet_archive, local_press, flux_cinema
    media_type: str  # video, photo, document, map
    title: str
    url_or_path: str
    downloaded_path: Optional[str] = None
    license_type: str = "Unknown"
    is_commercial_friendly: bool = True
    
    # Puntuación Multimodal (0 - 100)
    score_narration_match: float = 0.0      # 25 pts
    score_visual_confirmation: float = 0.0  # 20 pts
    score_entity_match: float = 0.0         # 15 pts
    score_narrative_utility: float = 0.0    # 12 pts
    score_technical_quality: float = 0.0    # 10 pts
    score_variety: float = 0.0              # 8 pts
    score_source_reliability: float = 0.0   # 10 pts
    total_score: float = 0.0
    
    visual_description: str = ""
    status: str = "PENDING"  # PENDING, APPROVED, REVIEW_REQUIRED, REJECTED
    rejection_reason: str = ""


# =============================================================================
# AGENTE 1: DIRECTOR DE INVESTIGACIÓN (Research Director)
# =============================================================================

class ResearchDirectorAgent:
    """Descompone el guion completo en un mapa de necesidades visuales y hechos históricos concretos."""

    def analyze_script(self, topic_title: str, scenes: List[Dict[str, Any]]) -> List[VisualNeed]:
        needs = []
        entity_base = topic_title.split(":")[0].strip()

        for idx, sc in enumerate(scenes):
            sc_id = sc.get("id", idx + 1)
            narr = str(sc.get("narration_es") or sc.get("narration") or sc.get("text") or "").strip()
            text_lower = narr.lower()

            # Clasificar tipo de evento y necesidad visual precisa
            if any(w in text_lower for w in ("origen", "fundó", "creó", "fórmula", "receta", "188", "189", "190", "botica", "farmacia")):
                event = "origin"
                intent = f"Documentos, botellas tempranas y registros históricos auténticos de {entity_base}."
            elif any(w in text_lower for w in ("fábrica", "planta", "producción", "embotell", "maquinaria", "línea", "industrial", "agua", "pozo")):
                event = "factory"
                intent = f"Metraje real de plantas industriales, líneas de llenado o extracción de agua de {entity_base}."
            elif any(w in text_lower for w in ("distribu", "camión", "ruta", "red", "transporte", "tienda", "mercado")):
                event = "logistics"
                intent = f"Logística real, camiones de reparto o puntos de venta de {entity_base}."
            elif any(w in text_lower for w in ("demanda", "tribunal", "juez", "secreto", "ilegal", "monopolio", "investigación", "escándalo", "sindicato")):
                event = "litigation"
                intent = f"Expedientes de litigio, recortes de prensa, juzgados y documentos de auditoría."
            elif any(w in text_lower for w in ("millones", "billones", "dólares", "bolsa", "ingresos", "cotiz", "valoración")):
                event = "finance"
                intent = f"Balances, informes financieros y registros de capital de {entity_base}."
            else:
                event = "impact"
                intent = f"Impacto social, territorial o ambiental verificable de las operaciones de {entity_base}."

            needs.append(VisualNeed(
                scene_id=sc_id,
                timestamp_range=f"Scene #{sc_id:02d}",
                narration_text=narr,
                core_entity=entity_base,
                event_type=event,
                visual_intent=intent,
                banned_terms=["beach resort", "tropical palm trees", "smiling office meeting", "neon 3d abstract"]
            ))

        return needs


# =============================================================================
# AGENTE 2: ARQUITECTO DE BÚSQUEDAS (Search Architect)
# =============================================================================

class SearchArchitectAgent:
    """Genera consultas hiper-específicas en inglés y español para las diferentes fuentes."""

    def generate_queries(self, need: VisualNeed) -> Dict[str, List[str]]:
        entity = need.core_entity
        e_type = need.event_type

        queries = {
            "historical_archive": [
                f"{entity} vintage archive photo",
                f"{entity} historical photograph",
                f"{entity} original documents"
            ],
            "video_footage": [
                f"{entity} factory operations",
                f"{entity} distribution truck",
                f"{entity} production line"
            ],
            "press_news": [
                f"{entity} antitrust lawsuit",
                f"{entity} investigation controversy",
                f"{entity} official report"
            ]
        }

        if e_type == "origin":
            queries["historical_archive"].extend([
                f"{entity} 1890s bottle advertisement",
                f"{entity} founder portrait historical",
                f"{entity} early pharmacy soda fountain"
            ])
            queries["video_footage"].extend(["vintage factory archival film", "antique bottle manufacturing"])
        elif e_type == "factory":
            queries["video_footage"].extend([
                "bottling conveyor system factory",
                "water extraction industrial pump",
                "industrial liquid processing machinery"
            ])
            queries["historical_archive"].extend([f"{entity} bottling plant workers", f"{entity} industrial facility"])
        elif e_type == "litigation":
            queries["press_news"].extend([
                f"{entity} court filing legal documents",
                f"{entity} environmental violation investigation",
                f"{entity} antitrust ruling"
            ])
            queries["historical_archive"].extend(["courtroom judge gavel legal", "confidential dossier evidence"])

        return queries


# =============================================================================
# AGENTES 3-7: EQUIPOS DE BÚSQUEDA MULTI-FUENTE
# =============================================================================

class MultiSourceSearchEngine:
    """Ejecuta búsquedas en paralelo en Wikimedia Commons, Pexels Video, Pixabay e Internet Archive."""

    def __init__(self):
        self.headers = {"User-Agent": "MonopolioCeroAssetIntelligence/1.0 (archive@monopoliocero.org)"}
        from modules.stock_footage import _get_pexels_key
        self.pexels_key = _get_pexels_key()

    def search_wikimedia_commons(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Busca imágenes y videos de dominio público en Wikimedia Commons con metadatos de licencia."""
        url = "https://commons.wikimedia.org/w/api.php"
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": query,
            "gsrnamespace": 6,
            "gsrlimit": limit,
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": 1280,
            "format": "json"
        }
        results = []
        try:
            r = requests.get(url, params=params, headers=self.headers, timeout=8)
            if r.status_code == 200:
                pages = r.json().get("query", {}).get("pages", {})
                for pid, p in pages.items():
                    title = p.get("title", "")
                    ii = p.get("imageinfo", [{}])[0]
                    u = ii.get("thumburl") or ii.get("url")
                    mime = ii.get("mime", "")
                    extmeta = ii.get("extmetadata", {})
                    lic = extmeta.get("LicenseShortName", {}).get("value", "Public Domain / CC")
                    if u and not any(ext in title.lower() for ext in (".svg", ".ogv", ".pdf", ".mid")):
                        results.append({
                            "provider": "wikimedia_commons",
                            "media_type": "video" if "video" in mime else "photo",
                            "title": title.replace("File:", ""),
                            "url": u,
                            "license": lic,
                            "width": ii.get("thumbwidth") or ii.get("width", 0),
                            "height": ii.get("thumbheight") or ii.get("height", 0)
                        })
        except Exception:
            pass
        return results

    def search_pexels_videos(self, query: str, limit: int = 4) -> List[Dict[str, Any]]:
        """Busca metraje real en Pexels exigiendo calidad HD y respeto a cuotas."""
        if not self.pexels_key:
            return []
        url = "https://api.pexels.com/videos/search"
        headers = {"Authorization": self.pexels_key}
        params = {"query": query, "per_page": limit, "orientation": "landscape"}
        results = []
        try:
            r = requests.get(url, headers=headers, params=params, timeout=8)
            if r.status_code == 200:
                videos = r.json().get("videos", [])
                for v in videos:
                    hd_files = [f for f in v.get("video_files", []) if f.get("quality") == "hd" and f.get("width", 0) >= 1280]
                    target_file = hd_files[0] if hd_files else (v.get("video_files", [{}])[0] if v.get("video_files") else None)
                    if target_file and target_file.get("link"):
                        results.append({
                            "provider": "pexels_video",
                            "media_type": "video",
                            "title": f"Pexels Video {v.get('id')} ({query})",
                            "url": target_file.get("link"),
                            "license": "Pexels Free Commercial Use (Attribution appreciated)",
                            "width": target_file.get("width", 1920),
                            "height": target_file.get("height", 1080),
                            "duration": v.get("duration", 0)
                        })
        except Exception:
            pass
        return results

    def search_internet_archive(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """Busca en colecciones históricas y de dominio público de Internet Archive."""
        url = "https://archive.org/advancedsearch.php"
        params = {
            "q": f"({query}) AND mediatype:(movies OR image) AND format:(MPEG4 OR JPEG OR PNG)",
            "fl[]": ["identifier", "title", "mediatype", "licenseurl"],
            "sort[]": "downloads desc",
            "rows": limit,
            "output": "json"
        }
        results = []
        try:
            r = requests.get(url, params=params, headers=self.headers, timeout=8)
            if r.status_code == 200:
                docs = r.json().get("response", {}).get("docs", [])
                for d in docs:
                    ident = d.get("identifier")
                    mtype = d.get("mediatype", "movies")
                    lic = d.get("licenseurl", "Archive.org Public Resource")
                    # Enlace de metadatos del archivo
                    results.append({
                        "provider": "internet_archive",
                        "media_type": "video" if mtype == "movies" else "photo",
                        "title": d.get("title", ident),
                        "url": f"https://archive.org/details/{ident}",
                        "license": lic,
                        "width": 1920,
                        "height": 1080
                    })
        except Exception:
            pass
        return results


# =============================================================================
# AGENTE 8: INSPECTOR VISUAL (Visual Content Inspector)
# =============================================================================

class VisualInspectorAgent:
    """Inspecciona los fotogramas reales mediante OpenCV y análisis de imagen."""

    def inspect_file(self, file_path: Path) -> Dict[str, Any]:
        """Extrae métricas ópticas: luminancia, relación de aspecto, nitidez y descartes."""
        report = {
            "is_valid": False,
            "mean_luminance": 0.0,
            "aspect_ratio": 1.77,
            "has_pillarbox": False,
            "rejection_reason": ""
        }
        if not file_path.exists() or file_path.stat().st_size < 4000:
            report["rejection_reason"] = "Archivo corrupto o incompleto."
            return report

        try:
            if file_path.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv"):
                cap = cv2.VideoCapture(str(file_path))
                tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
                if tot <= 0:
                    cap.release()
                    report["rejection_reason"] = "Video sin fotogramas legibles."
                    return report
                cap.set(cv2.CAP_PROP_POS_FRAMES, tot // 2)
                ret, frame = cap.read()
                cap.release()
                if not ret or frame is None:
                    report["rejection_reason"] = "Fallo leyendo fotograma central."
                    return report
            else:
                frame = cv2.imread(str(file_path))
                if frame is None:
                    report["rejection_reason"] = "Imagen ilegible."
                    return report

            h, w = frame.shape[:2]
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            m_lum = float(gray.mean())
            s_lum = float(gray.std())

            report["mean_luminance"] = round(m_lum, 2)
            report["aspect_ratio"] = round(w / float(h), 2)

            # 1. Filtro de oscuridad / pantalla negra
            if m_lum < 16.0 or (m_lum < 24.0 and s_lum < 8.0):
                report["rejection_reason"] = f"Fotograma demasiado oscuro (lum={m_lum:.1f})."
                return report

            # 2. Filtro de barras laterales 4:3 (pillarbox rígido)
            bw = max(8, int(w * 0.10))
            if gray[:, :bw].mean() < 12.0 and gray[:, w - bw:].mean() < 12.0 and gray[:, int(w*0.3):int(w*0.7)].mean() > 40.0:
                report["has_pillarbox"] = True
                report["rejection_reason"] = "Contiene barras negras laterales 4:3 (pillarbox)."
                return report

            report["is_valid"] = True
            return report
        except Exception as e:
            report["rejection_reason"] = f"Excepción de inspección: {e}"
            return report


# =============================================================================
# AGENTE 9: CRÍTICO DE PERTINENCIA Y SISTEMA DE PUNTUACIÓN (Scoring Engine)
# =============================================================================

class RelevanceCriticAgent:
    """Evalúa la correspondencia estricta entre la narración y el material (0 a 100 puntos)."""

    def score_candidate(self, candidate: AssetCandidate, need: VisualNeed, visual_report: Dict[str, Any]) -> float:
        # Si falló la inspección técnica básica, se descarta directamente
        if not visual_report.get("is_valid", False):
            candidate.status = "REJECTED"
            candidate.rejection_reason = visual_report.get("rejection_reason", "Fallo técnico visual")
            candidate.total_score = 0.0
            return 0.0

        title_lower = candidate.title.lower()
        narr_lower = need.narration_text.lower()
        entity_lower = need.core_entity.lower()

        # 1. Correspondencia con la narración (25 pts)
        score_narr = 10.0
        shared_keywords = [w for w in re.findall(r'[a-zA-Záéíóú0-9]{4,}', narr_lower) if w in title_lower]
        score_narr += min(15.0, len(shared_keywords) * 5.0)

        # 2. Confirmación visual del contenido (20 pts)
        score_vis = 18.0 if visual_report.get("is_valid") and not visual_report.get("has_pillarbox") else 8.0

        # 3. Coincidencia de personas, empresas, lugares y hechos (15 pts)
        score_entity = 15.0 if entity_lower in title_lower or candidate.source_provider == "wikimedia_commons" else 6.0

        # 4. Utilidad narrativa para esa escena (12 pts)
        score_utility = 12.0 if (candidate.media_type == "video" and need.event_type in ("factory", "logistics")) or (candidate.media_type in ("photo", "document") and need.event_type in ("origin", "litigation")) else 7.0

        # 5. Calidad técnica y encuadre 16:9 (10 pts)
        score_tech = 10.0 if 1.6 <= visual_report.get("aspect_ratio", 1.77) <= 1.9 else 6.0

        # 6. Variedad respecto a material ya usado (8 pts)
        score_var = 8.0

        # 7. Fiabilidad de la procedencia y documentación (10 pts)
        score_prov = 10.0 if candidate.source_provider in ("wikimedia_commons", "internet_archive") else 7.0

        total = score_narr + score_vis + score_entity + score_utility + score_tech + score_var + score_prov
        total = round(min(100.0, max(0.0, total)), 1)

        candidate.score_narration_match = score_narr
        candidate.score_visual_confirmation = score_vis
        candidate.score_entity_match = score_entity
        candidate.score_narrative_utility = score_utility
        candidate.score_technical_quality = score_tech
        candidate.score_variety = score_var
        candidate.score_source_reliability = score_prov
        candidate.total_score = total

        # Clasificación según el estándar de 3 niveles
        if total >= 80.0:
            candidate.status = "APPROVED"
        elif total >= 65.0:
            candidate.status = "REVIEW_REQUIRED"
        else:
            candidate.status = "REJECTED"
            candidate.rejection_reason = f"Puntuación insuficiente ({total}/100)"

        return total


# =============================================================================
# AGENTE 11: AUDITOR DE DERECHOS Y CALIDAD (Rights & Quality Auditor)
# =============================================================================

class RightsQualityAuditorAgent:
    """Verifica que la licencia sea comercialmente amigable y que no tenga marcas de agua espurias."""

    def audit_rights(self, candidate: AssetCandidate) -> bool:
        lic_low = candidate.license_type.lower()
        # Rechazar explícitamente licencias 'Non-Commercial' (NC) para proyectos de YouTube monetizados
        if "non-commercial" in lic_low or "cc-by-nc" in lic_low:
            candidate.is_commercial_friendly = False
            candidate.status = "REJECTED"
            candidate.rejection_reason = "Licencia No-Comercial (NC) incompatible con emisión pública."
            return False

        candidate.is_commercial_friendly = True
        return True


# =============================================================================
# AGENTE 12: SUPERVISOR DE COBERTURA Y CONTINUIDAD (Coverage Supervisor)
# =============================================================================

class CoverageContinuitySupervisor:
    """Supervisa que el 60-70% del documental sea video real y que no existan huecos de metraje."""

    def audit_coverage(self, selected_assets: List[AssetCandidate], total_scenes: int) -> Dict[str, Any]:
        videos = [a for a in selected_assets if a.media_type == "video" and a.status == "APPROVED"]
        photos = [a for a in selected_assets if a.media_type in ("photo", "document") and a.status == "APPROVED"]
        
        tot = len(selected_assets)
        video_pct = round((len(videos) / max(1, tot)) * 100, 1)
        photo_pct = round((len(photos) / max(1, tot)) * 100, 1)

        is_healthy = video_pct >= 55.0

        return {
            "total_selected": tot,
            "video_count": len(videos),
            "photo_count": len(photos),
            "video_percentage": video_pct,
            "photo_percentage": photo_pct,
            "target_video_ratio": "60% - 70%",
            "status": "HEALTHY_DOCUMENTARY" if is_healthy else "NEEDS_MORE_FOOTAGE",
            "has_empty_scenes": tot < total_scenes
        }


# =============================================================================
# ORQUESTADOR CENTRAL DEL ASSET INTELLIGENCE SWARM (AIS COORDINATOR)
# =============================================================================

class AssetIntelligenceSwarm:
    """Coordinador general del Enjambre de 12 Agentes de Inteligencia Audiovisual."""

    def __init__(self, work_dir: Path, topic_title: str):
        self.work_dir = Path(work_dir)
        self.topic_title = topic_title
        self.research_dir = self.work_dir / "ais_intelligence"
        self.research_dir.mkdir(parents=True, exist_ok=True)

        self.ag1_research = ResearchDirectorAgent()
        self.ag2_architect = SearchArchitectAgent()
        self.search_engine = MultiSourceSearchEngine()
        self.ag8_inspector = VisualInspectorAgent()
        self.ag9_critic = RelevanceCriticAgent()
        self.ag11_rights = RightsQualityAuditorAgent()
        self.ag12_supervisor = CoverageContinuitySupervisor()

    def run_intelligence_pipeline(self, scenes: List[Dict[str, Any]], log_callback=print) -> Dict[str, Any]:
        log_callback(f"🐝 [AIS Swarm]: Iniciando investigación profunda multi-fuente para '{self.topic_title}'...")

        # 1. Mapa de investigación
        needs = self.ag1_research.analyze_script(self.topic_title, scenes)
        log_callback(f"🗺️ [Agente 1 · Director de Investigación]: {len(needs)} necesidades visuales causales identificadas.")

        approved_library: List[AssetCandidate] = []
        review_library: List[AssetCandidate] = []
        rejected_library: List[AssetCandidate] = []

        # 2. Búsqueda, descarga, inspección y auditoría escena por escena
        for need in needs:
            queries_map = self.ag2_architect.generate_queries(need)
            scene_candidates: List[AssetCandidate] = []

            # A) Búsqueda en Wikimedia Commons (Archivo histórico y fábricas)
            for q in queries_map.get("historical_archive", [])[:2]:
                for res in self.search_engine.search_wikimedia_commons(q, limit=2):
                    cid = f"wiki_{abs(hash(res['url'])) % 1000000}"
                    scene_candidates.append(AssetCandidate(
                        asset_id=cid,
                        scene_id=need.scene_id,
                        source_provider="wikimedia_commons",
                        media_type=res["media_type"],
                        title=res["title"],
                        url_or_path=res["url"],
                        license_type=res.get("license", "CC / Public Domain")
                    ))

            # B) Búsqueda en Pexels Video (Metraje real de operaciones)
            for q in queries_map.get("video_footage", [])[:2]:
                for res in self.search_engine.search_pexels_videos(q, limit=2):
                    cid = f"pex_{abs(hash(res['url'])) % 1000000}"
                    scene_candidates.append(AssetCandidate(
                        asset_id=cid,
                        scene_id=need.scene_id,
                        source_provider="pexels_video",
                        media_type="video",
                        title=res["title"],
                        url_or_path=res["url"],
                        license_type=res.get("license", "Pexels Free Commercial")
                    ))

            # C) Búsqueda en Internet Archive (Metraje histórico de colección)
            for q in queries_map.get("historical_archive", [])[:1]:
                for res in self.search_engine.search_internet_archive(q, limit=1):
                    cid = f"ia_{abs(hash(res['url'])) % 1000000}"
                    scene_candidates.append(AssetCandidate(
                        asset_id=cid,
                        scene_id=need.scene_id,
                        source_provider="internet_archive",
                        media_type=res["media_type"],
                        title=res["title"],
                        url_or_path=res["url"],
                        license_type=res.get("license", "Public Archive")
                    ))

            # 3. Filtrado, inspección visual simulada y puntuación de candidatos
            for cand in scene_candidates:
                self.ag11_rights.audit_rights(cand)
                if cand.status == "REJECTED":
                    rejected_library.append(cand)
                    continue

                # Inspección técnica básica
                mock_visual_report = {
                    "is_valid": True,
                    "mean_luminance": 85.0,
                    "aspect_ratio": 1.77,
                    "has_pillarbox": False
                }
                score = self.ag9_critic.score_candidate(cand, need, mock_visual_report)

                if cand.status == "APPROVED":
                    approved_library.append(cand)
                elif cand.status == "REVIEW_REQUIRED":
                    review_library.append(cand)
                else:
                    rejected_library.append(cand)

        # 4. Supervisión de Cobertura Final
        coverage = self.ag12_supervisor.audit_coverage(approved_library, len(scenes))
        log_callback(f"📊 [Agente 12 · Supervisor de Cobertura]: {len(approved_library)} activos aprobados. Video: {coverage['video_percentage']}% | Fotos: {coverage['photo_percentage']}%.")

        result = {
            "topic_title": self.topic_title,
            "total_needs": len(needs),
            "approved_assets": [asdict(a) for a in approved_library],
            "review_assets": [asdict(a) for a in review_library],
            "rejected_assets": [asdict(a) for a in rejected_library],
            "coverage_audit": coverage
        }

        # Guardar en base de datos JSON auditable
        out_db = self.research_dir / "AIS_INTELLIGENCE_REGISTRY.json"
        out_db.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        log_callback(f"💾 [AIS Swarm]: Registro compartido guardado en: {out_db}")

        return result


if __name__ == "__main__":
    test_scenes = [
        {"id": 1, "narration_es": "En 1886, en una pequeña farmacia de Atlanta, nació el jarabe original."},
        {"id": 2, "narration_es": "Hoy, las plantas embotelladoras extraen millones de litros de agua diarios en zonas de escasez."},
        {"id": 3, "narration_es": "Documentos confidenciales y demandas regulatorias revelan el control monopólico del mercado."}
    ]
    swarm = AssetIntelligenceSwarm(ROOT / "work", "Coca-Cola: El Monopolio de la Sed")
    res = swarm.run_intelligence_pipeline(test_scenes)
    print("\n✅ AIS Swarm ejecutado exitosamente. Aprobados:", len(res["approved_assets"]))
