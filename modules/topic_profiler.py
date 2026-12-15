"""Módulo de Perfilado Temático y Biblia Visual Dinámica (Topic Profiler).

Elimina toda dependencia de cadenas o nombres hardcodeados en el proyecto.
Analiza cualquier tema documental y extrae dinámicamente:
1. Entidad principal, sector industrial y palabras clave de relevancia.
2. Figuras históricas clave (fundadores, directores, litigantes).
3. Consultas optimizadas para fotos auténticas en Wikimedia Commons.
4. Consultas optimizadas de stock/B-roll cinematográfico (objetos físicos reales).
5. Filtro semántico negativo (elementos prohibidos que no pertenecen al tema).
6. Hitos cronológicos con años reales (Timeline Milestones).
7. Nodos de poder y estructura corporativa para árboles de red (Network Tree).
8. Citas y tesis editoriales contundentes estilo MagnatesMedia / HBO.
"""

import os
import re
import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import List, Dict, Any, Optional

ROOT = Path(__file__).resolve().parents[1]


@dataclass
class TopicProfile:
    entity: str = "EMPRESA"
    full_name: str = ""
    sector: str = "CORPORATIVO"
    key_figures: List[str] = field(default_factory=list)
    wiki_topics: List[str] = field(default_factory=list)
    wiki_queries: List[str] = field(default_factory=list)
    stock_queries: List[str] = field(default_factory=list)
    documentary_queries: List[str] = field(default_factory=list)
    allowed_keywords: List[str] = field(default_factory=list)
    negative_keywords: List[str] = field(default_factory=list)
    timeline_milestones: List[Dict[str, str]] = field(default_factory=list)
    network_nodes: List[Dict[str, str]] = field(default_factory=list)
    financial_stats: List[Dict[str, Any]] = field(default_factory=list)
    quotes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TopicProfile":
        if not isinstance(data, dict):
            return cls()
        return cls(
            entity=str(data.get("entity") or "EMPRESA").strip(),
            full_name=str(data.get("full_name") or data.get("entity") or "").strip(),
            sector=str(data.get("sector") or "INDUSTRIA").strip(),
            key_figures=list(data.get("key_figures") or []),
            wiki_topics=list(data.get("wiki_topics") or []),
            wiki_queries=list(data.get("wiki_queries") or []),
            stock_queries=list(data.get("stock_queries") or []),
            documentary_queries=list(data.get("documentary_queries") or []),
            allowed_keywords=list(data.get("allowed_keywords") or []),
            negative_keywords=list(data.get("negative_keywords") or []),
            timeline_milestones=list(data.get("timeline_milestones") or []),
            network_nodes=list(data.get("network_nodes") or []),
            financial_stats=list(data.get("financial_stats") or []),
            quotes=list(data.get("quotes") or [])
        )


def _extract_heuristic_profile(topic_title: str, scenes: List[Dict[str, Any]], style: str = "monopolio") -> TopicProfile:
    """Extractor NLP determinista y local (sin API) de respaldo absoluto."""
    title_clean = topic_title.split(":")[0].strip() if ":" in topic_title else topic_title.strip()
    # Limpiar prefijos comunes como 'El Monopolio de', 'La Caída de', 'El Secreto de'
    for prefix in ("el monopolio de", "la caída de", "la caida de", "el imperio oculto de", "el imperio de", "el cártel de", "el cartel de", "la guerra de", "los dueños de", "el secreto de", "la trampa de"):
        if title_clean.lower().startswith(prefix):
            title_clean = title_clean[len(prefix):].strip()

    _svd_brief = {}
    try:
        from modules.smart_visual_director import KNOWN_TOPIC_INTELLIGENCE
        t_low = topic_title.lower()
        for k, data in KNOWN_TOPIC_INTELLIGENCE.items():
            if k in t_low or any(kw.lower() in t_low for kw in data.get("keywords", [])):
                _svd_brief = data
                break
    except Exception:
        _svd_brief = {}

    try:
        from modules.shorts_pro_engine import _extract_company_from_title
        extracted_co = _extract_company_from_title(topic_title)
    except Exception:
        extracted_co = ""

    _svd_ents = _svd_brief.get("entities") or []
    if _svd_ents and _svd_ents[0] and str(_svd_ents[0]).lower() not in ("monopolio", "corporate monopoly"):
        entity_cand = str(_svd_ents[0]).strip()
    elif extracted_co and extracted_co != "Monopolio":
        entity_cand = extracted_co
    else:
        entity_cand = title_clean.strip()

    full_text = " ".join([
        topic_title,
        " ".join(sc.get("narration_es", "") or sc.get("narration", "") for sc in scenes),
        " ".join(sc.get("visual_description", "") for sc in scenes)
    ])

    # 1. Extraer años de 4 dígitos
    raw_years = sorted(list(set(re.findall(r'\b(18\d\d|19\d\d|20\d\d)\b', full_text))))
    milestones = []
    for y in raw_years[:6]:
        # Buscar la frase donde aparece este año
        m_sent = re.search(rf'([^.!?\n]*\b{y}\b[^.!?\n]*)', full_text)
        desc_h = m_sent.group(1).strip() if m_sent else f"Operaciones de {entity_cand} en el año {y}."
        milestones.append({
            "year": y,
            "title": f"EXPEDIENTE {y}",
            "desc": desc_h[:120]
        })
    if not milestones:
        milestones = [
            {"year": "1990", "title": "ORIGEN DEL MONOPOLIO", "desc": f"Primeros pasos y expansión inicial de {entity_cand}."},
            {"year": "2005", "title": "CÉNIT DEL PODER", "desc": f"Control hegemónico del mercado internacional por {entity_cand}."},
            {"year": "2020", "title": "CRISIS Y REVELACIÓN", "desc": f"Apertura de expedientes y litigios contra {entity_cand}."}
        ]

    # 2. Extraer posibles personas (capitalized bigrams tras palabras clave)
    people_found = []
    person_matches = re.findall(r'(?:fundó|creó|dirigió|lideró|CEO|presidente|magnate|directivo|fundador|junto a|con)\s+([A-Z][a-záéíóú]+(?:\s+[A-Z][a-záéíóú]+){1,2})', full_text)
    for p in person_matches:
        if p not in people_found and len(p.split()) >= 2:
            people_found.append(p)

    # 3. Consultas wiki y stock priorizando páginas y consultas verificadas de Smart Visual Director
    wiki_queries = list(_svd_brief.get("wikimedia_queries") or []) + [
        f"{entity_cand} headquarters",
        f"{entity_cand} logo",
        f"{entity_cand} archive photo",
        f"{entity_cand} building",
        f"{entity_cand} operations",
    ]
    for p in people_found[:3]:
        wiki_queries.append(f"{p} portrait")

    stock_queries = []
    for sc in scenes:
        bqs = sc.get("broll_queries", [])
        if isinstance(bqs, list):
            for q in bqs:
                if q and q not in stock_queries and len(stock_queries) < 30:
                    stock_queries.append(q)

    # Catálogo universal de B-roll físico documental tangible (Ciencia/Espacio vs Corporativo)
    if str(style).lower() == "sapiens":
        universal_physical_broll = [
            f"{entity_cand} science engineering laboratory",
            "deep space nebula stars galaxy telescope observatory night",
            "futuristic robotics mechanical arm laboratory precision testing",
            "microscopic cells atoms quantum physics glowing blue simulation",
            "rocket launch flame propulsion aerospace pad slow motion",
            "cleanroom microchip silicon wafer macro robotics fabrication",
            "particle accelerator tunnel physics laboratory scientific instruments",
            "deep ocean abyssal underwater volcano bioluminescence expedition",
            "server rack supercomputer quantum cryostat cooling hardware",
            "engineer scientist examining microscope optical laser beam dark lab"
        ]
    else:
        universal_physical_broll = [
            f"{entity_cand} corporate operations archive",
            "heavy steel bank vault door opening dark lighting",
            "briefcase full of cash money hundred dollar bills opening",
            "vintage stock exchange trading floor panic crowd shouting",
            "courtroom judge wooden gavel strike justice law",
            "police emergency flashing red and blue lights night",
            "vintage typewriter typing confidential legal document close up",
            "rotary printing press printing newspaper rolls high speed",
            "corporate boardroom executive mahogany table meeting silhouettes",
            "financial balance sheet confidential audit numbers stamp red",
            "wire transfer electronic banking green terminal screen 1980s",
            "vintage telephone wiretap audio reel to reel tape spinning",
            "handcuffs placed on wooden desk interrogation room mood",
            "microfilm reader looking at classified newspaper archive dark",
            "armored cash transport truck driving city night",
            "private executive jet taxiing airport runway night rain",
            "fountain pen signing confidential legal contract settlement",
            "modern corporate skyscraper glass elevator ascending night",
            "press conference camera flashes paparazzi vintage microphones",
            "wall street ticker tape machine numbers running falling",
            "industrial manufacturing assembly line machinery sparks",
            "warehouse rows cardboard boxes logistics distribution center",
            "scales of justice brass balance dark cinematic lighting",
            "security surveillance cctv camera rotating corner dark",
            "vintage radio microphone on desk broadcast studio"
        ]
    for pb in universal_physical_broll:
        if pb not in stock_queries and len(stock_queries) < 40:
            stock_queries.append(pb)

    documentary_queries = [
        f"{entity_cand} historical archive footage vintage",
        f"{entity_cand} news broadcast investigative report",
        f"{entity_cand} press conference announcement vintage",
        f"{entity_cand} corporate documentary 1980s 1990s",
        f"{entity_cand} scandal trial courtroom news",
        f"{entity_cand} commercial broadcast vintage archive"
    ]
    for sc in scenes:
        doc_q = sc.get("documentary_archive_query")
        if doc_q and str(doc_q).strip() and str(doc_q) not in documentary_queries and len(documentary_queries) < 25:
            documentary_queries.append(str(doc_q).strip())

    network_nodes = [
        {"title": "CONCENTRACIÓN DE CAPITAL", "desc": f"Monopolio de recursos y capacidad financiera de {entity_cand}.", "stat": "CONTROL TOTAL"},
        {"title": "CADENA DE DISTRIBUCIÓN", "desc": "Red territorial exclusiva y bloqueo a competidores emergentes.", "stat": "BARRERA DE ENTRADA"},
        {"title": "INFLUENCIA Y REGULACIÓN", "desc": "Capacidad de fijar precios y condiciones de mercado unilateralmente.", "stat": "PODER PRIVADO"}
    ]

    quotes = [
        f"QUIEN CONTROLA LAS REGLAS DE {entity_cand.upper()}, CONTROLA EL MERCADO ENTERO.",
        f"EL VERDADERO PODER DE {entity_cand.upper()} NUNCA FUE COMPETIR: FUE BORRAR LA COMPETENCIA.",
        "EN EL MUNDO DE LOS MONOPOLIOS, LA EFICIENCIA ES SÓLO LA MÁSCARA DEL DOMINIO PRIVADO."
    ]

    return TopicProfile(
        entity=entity_cand,
        full_name=title_clean,
        sector="CORPORATIVO",
        key_figures=people_found[:4],
        wiki_topics=[entity_cand],
        wiki_queries=wiki_queries,
        stock_queries=stock_queries,
        documentary_queries=documentary_queries,
        allowed_keywords=[w.lower() for w in entity_cand.split() if len(w) > 2],
        negative_keywords=[],
        timeline_milestones=milestones,
        network_nodes=network_nodes,
        financial_stats=[{"value": 100, "display": "$100B+", "label": f"VALORACIÓN · {entity_cand.upper()}", "sub": "HEGEMONÍA GLOBAL"}],
        quotes=quotes
    )


def _generate_ai_profile(topic_title: str, scenes: List[Dict[str, Any]], style: str = "monopolio") -> Optional[TopicProfile]:
    """Genera la Biblia Visual completa con failover multi-modelo de Gemini."""
    try:
        from modules.script import generate_gemini_content, safe_json_loads

        # Sintetizar contexto breve para el prompt
        sample_narrations = []
        for idx, sc in enumerate(scenes[:8]):
            txt = sc.get("narration_es") or sc.get("narration") or sc.get("visual_description", "")
            if txt:
                sample_narrations.append(f"Escena {idx+1}: {txt[:200]}")
        context_str = "\n".join(sample_narrations)

        if str(style).lower() == "sapiens":
            system_prompt = (
                "Eres el Director de Investigación Científica y Archivo de Veritasium, NASA y Discovery Science. "
                "Analiza este documental de ciencia extrema, IA, espacio o fenómenos reales y genera su Perfil Temático en JSON estricto.\n\n"
                "REGLAS CRÍTICAS:\n"
                "1. 'entity': Nombre limpio del objeto, fenómeno o proyecto científico (ej: 'Voyager 1', 'Noyron AI', 'ITER Fusion', 'Antikythera').\n"
                "2. 'sector': Rama científica (ej: 'Astrofísica', 'Robótica e IA', 'Física Cuántica', 'Bioingeniería').\n"
                "3. 'key_figures': 2-4 científicos, ingenieros o instituciones clave.\n"
                "4. 'wiki_topics': 4-6 páginas de Wikipedia científicas relacionadas.\n"
                "5. 'wiki_queries': 8-12 términos Wikimedia (telescopios, prototipos, microscopía, mapas reales).\n"
                "6. 'documentary_queries': 12-16 búsquedas en inglés para metraje real científico (NASA footage, MIT lab demo, BBC Science archive).\n"
                "7. 'stock_queries': 25-35 términos físicos tangibles de ciencia/espacio/laboratorio/naturaleza extrema (CERO bancos, CERO Wall Street, CERO tribunales).\n"
                "8. 'allowed_keywords', 'negative_keywords', 'timeline_milestones', 'network_nodes', 'quotes' adaptados al asombro científico."
            )
        else:
            system_prompt = (
                "Eres el Director de Investigación Histórica y Archivo de HBO y Discovery Channel. "
                "Tu tarea es analizar un documental sobre un monopolio o corporación y generar su "
                "Perfil Temático Visual y de Archivo en formato JSON estricto.\n\n"
                "REGLAS CRÍTICAS:\n"
                "1. 'entity': Nombre limpio de la empresa o protagonista (ej: 'De Beers', 'BlackRock', 'Blockbuster', 'Boeing', 'ASML', 'Nintendo').\n"
                "2. 'sector': Sector industrial específico (ej: 'Minería y Diamantes', 'Alquiler de Video y Retail', 'Litografía y Microchips', 'Fondos de Inversión').\n"
                "3. 'key_figures': Nombres completos reales de 3 a 5 fundadores, CEOs o personajes clave históricos (ej: ['Wayne Huizenga', 'John Antioco', 'Reed Hastings']).\n"
                "4. 'wiki_topics': 4 a 6 páginas de Wikipedia vinculadas para extraer fotos históricas.\n"
                "5. 'wiki_queries': 8 a 12 términos de búsqueda específicos de Wikimedia Commons (fotos de fachadas, máquinas, fundadores, documentos).\n"
                "6. 'documentary_queries': 12 a 18 consultas precisas en inglés para buscar metraje real en YouTube/archivos documentales (ej: 'Blockbuster 1990s store customers footage', 'Blockbuster VHS rental archive 1993', 'Blockbuster liquidation store closing news 2010', 'Blockbuster commercial 1990s'). Obligatorio metraje documental real histórico.\n"
                "7. 'stock_queries': 25 a 35 términos físicos y tangibles de B-roll de video en inglés repartidos en al menos 6 categorías temáticas distintas (banca/bóvedas/dinero, tribunales/justicia, policía/investigación, bolsa/mercados, prensa/noticias, y sedes/operaciones). MÁXIMO 2 consultas del mismo motivo para garantizar variedad visual absoluta.\n"
                "8. 'allowed_keywords': 10 palabras en minúsculas que validan que una foto descargada pertenece a este tema.\n"
                "9. 'negative_keywords': 8 a 12 palabras en minúsculas de otros sectores que ESTÁN TOTALMENTE PROHIBIDAS (ej: si no es marítimo, prohibir 'ship', 'cargo', 'container', 'port'; si no es chips, prohibir 'wafer', 'cleanroom').\n"
                "10. 'timeline_milestones': 4 a 6 objetos {year: '1985', title: 'CIUDAD O EVENTO', desc: 'Descripción del hito'} con fechas históricas reales.\n"
                "11. 'network_nodes': 3 objetos {title: 'NOMBRE NODO', desc: 'Descripción', stat: 'Cifra destacada'} para el gráfico de árbol de poder.\n"
                "12. 'quotes': 3 frases lapidarias y contundentes sobre este caso (en español neutro cinematográfico)."
            )

        user_content = f"TÍTULO DOCUMENTAL: {topic_title}\n\nFRAGMENTO DEL GUION:\n{context_str}"

        resp = generate_gemini_content(
            contents=user_content,
            system_instruction=system_prompt,
            json_mode=True,
            temperature=0.3
        )

        if resp:
            raw_text = resp.text if hasattr(resp, "text") else str(resp)
            parsed = safe_json_loads(raw_text)
            if isinstance(parsed, dict):
                return TopicProfile.from_dict(parsed)
    except Exception as e:
        print(f"[topic_profiler] Aviso: Fallback a análisis local por excepción IA: {e}")
        return None


def get_or_create_topic_profile(topic_title: str,
                                scenes: List[Dict[str, Any]] = None,
                                work_dir: Optional[Path] = None,
                                log_callback=None,
                                style: str = "monopolio") -> TopicProfile:
    """Función maestra de descubrimiento dinámico.

    Garantiza que cualquier documental nuevo tenga su perfil visual completo
    sin requerir ninguna modificación manual de código.
    """
    scenes = scenes or []

    # 1. Verificar si ya existe en disco (caché persistente instantáneo)
    if work_dir:
        cache_file = work_dir / "topic_profile.json"
        if cache_file.exists() and cache_file.stat().st_size > 200:
            try:
                cached_data = json.loads(cache_file.read_text(encoding="utf-8"))
                profile = TopicProfile.from_dict(cached_data)
                if profile.entity and profile.entity != "EMPRESA":
                    return profile
            except Exception:
                pass

    if log_callback:
        log_callback(f"🧠 [Topic Profiler]: Analizando dinámica visual y archivo histórico para '{topic_title}'...")

    # 2. Intentar perfilado avanzado por IA
    profile = _generate_ai_profile(topic_title, scenes, style=style)

    # 3. Si la IA no está disponible, aplicar extractor heurístico local
    if not profile or not profile.entity or profile.entity == "EMPRESA":
        profile = _extract_heuristic_profile(topic_title, scenes, style=style)

    # 4. Guardar en disco para todas las etapas de la producción
    if work_dir:
        try:
            cache_file = work_dir / "topic_profile.json"
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(json.dumps(profile.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    if log_callback:
        log_callback(f"✅ [Topic Profiler]: Perfil listo para '{profile.entity}' ({profile.sector}) | {len(profile.wiki_queries)} consultas wiki | {len(profile.stock_queries)} consultas B-roll.")

    return profile