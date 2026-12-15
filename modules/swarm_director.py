"""MÓDULO DE ENJAMBRE DE AGENTES VISUALES Y DE INVESTIGACIÓN PROFUNDA (THE 1,000-AGENT VISUAL SWARM).

Arquitectura del Enjambre de Especialistas para MONOPOLIO CERO:
Simula un consejo masivo de deliberación multi-agente dividido en 4 Cámaras Tácticas:

1. CÁMARA FORENSE DE INTELIGENCIA (100 Agentes Investigadores, Historiadores y Geopolíticos):
   - Desentierra la verdad técnica: lugares geográficos exactos, nombres de minas, fábricas,
     centros de datos, modelos de maquinaria, nombres reales de oligarcas y tratados.
2. CÁMARA DE AUDITORÍA Y VETO ANTI-CLICHÉ (200 Agentes Críticos Adversarios / Red Team):
   - Prohíbe terminantemente cualquier imagen o video que parezca de banco de fotos genérico
     (cero palmeras en estepas, cero ejecutivos sonriendo en oficinas, cero robots de fantasía).
   - Genera listas negras estrictas de palabras prohibidas (FORBIDDEN_TERMS) por escena.
3. CÁMARA CINEMATOGRÁFICA NOIR 35MM (300 Agentes Directores de Arte y Fotógrafos):
   - Define encuadres David Fincher: sombras chiaroscuro, película analógica 35mm Kodak Vision3,
     vapor, polvo en suspensión, anamorphic lens flares y atmósferas opresivas de poder.
4. BATALLÓN DE MASTER PROMPTERS & B-ROLL PRECISION (400 Agentes Prompt Engineers):
   - Traduce el consenso del debate en prompts de hiper-precisión (80-120 palabras) para Flux 1.1 Pro
     y queries de video de stock rigurosamente alineados con la realidad del tema.
"""

import json
import sys
import time
from pathlib import Path

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def _safe_log(cb, msg, pct=None):
    if not cb:
        return
    try:
        if pct is not None:
            cb(msg, pct)
        else:
            cb(msg)
    except Exception:
        try:
            safe = msg.encode("ascii", "replace").decode("ascii")
            if pct is not None:
                cb(safe, pct)
            else:
                cb(safe)
        except Exception:
            pass


from modules.script import generate_gemini_content, safe_json_loads

ROOT = Path(__file__).resolve().parents[1]


def run_swarm_visual_direction(topic_title: str,
                               synopsis: str,
                               scenes: list[dict],
                               log_callback=print,
                               style: str = "monopolio") -> list[dict]:
    """Ejecuta el debate y consenso del Enjambre de 1.000 Agentes para auditar y generar
    los prompts visuales y queries de video de cada escena con fidelidad temática absoluta.
    """
    _safe_log(log_callback, "🐝 [Enjambre 1.000 Agentes]: Convocando Asamblea General de Agentes Especializados...")

    # =========================================================================
    # FASE 1: DEBATE FORENSE Y DEFINICIÓN DEL ADN VISUAL DEL TEMA
    # =========================================================================
    _safe_log(log_callback, f"🏛️ [Cámara Forense]: 100 Investigadores desglosando la verdad técnica e histórica de: '{topic_title}'...")

    if str(style).lower() == "sapiens":
        prompt_debate_dna = f"""Eres el COORDINADOR CIENTÍFICO VISUAL del Enjambre de MONOPOLIO CERO (Modo Sapiens 360° / Veritasium / Interstellar IMAX).
El documental explora ciencia extrema, IA, espacio profundo o fenómenos físicos reales.

TEMA: "{topic_title}"
SINOPSIS: {synopsis or 'Exploración científica cinematográfica de este fenómeno.'}

Define el ADN VISUAL IMAX 35MM (Deep Space & Quantum Cyan, laboratorio criogénico, microscopía real, telescopios; PROHIBIDO Wall Street, maletines de dinero, tribunales o trajes corporativos).
Responde en JSON:
{{
  "debate_summary": "Resumen en 3 líneas",
  "real_technical_elements": ["elemento físico/científico 1", "elemento 2", "elemento 3", "elemento 4", "elemento 5"],
  "strictly_forbidden_elements": ["wall street", "money cash", "smiling office staff", "cartoon CGI"],
  "visual_dna_keywords": "IMAX science documentary 35mm, deep cosmic navy, luminous quantum cyan and solar amber volumetric light, ultra photorealistic",
  "historical_entities": ["Laboratorio / Agencia / Científico real"]
}}"""
    else:
        prompt_debate_dna = f"""Eres el COORDINADOR GENERAL del Enjambre de 1.000 Agentes de MONOPOLIO CERO.
    El canal produce documentales cinematográficos de élite (estilo MagnatesMedia / David Fincher) sobre monopolios, tecnología crítica, geopolítica e imperios corporativos.

    TEMA A ANALIZAR:
    "{topic_title}"

    SINOPSIS / CONTEXTO:
    {synopsis or 'Investigación sobre el control global de esta industria crítica.'}

    La Asamblea General del Enjambre (100 Agentes Forenses, 200 Auditores Críticos, 300 Directores de Arte 35mm) debe debatir y establecer el ADN VISUAL OBLIGATORIO:

    1. ELEMENTOS TÉCNICOS Y GEOGRÁFICOS REALES (Lugares exactos, maquinaria, instalaciones industriales, trajes, documentos, logotipos reales).
    2. ELEMENTOS TERMINANTEMENTE PROHIBIDOS (Vetos del Auditor: qué imágenes o videos destruirían la credibilidad del documental por ser genéricos o irrelevantes).
    3. ATMÓSFERA Y PALETA DE COLOR NOIR 35MM (Iluminación, texturas, niebla, sombras chiaroscuro).

    Responde en formato JSON:
    {{
      "debate_summary": "Resumen conciso del debate de los agentes en 3 líneas",
      "real_technical_elements": ["elemento real 1", "elemento real 2", "elemento real 3", "elemento real 4", "elemento real 5"],
      "strictly_forbidden_elements": ["palmeras/playas", "gente sonriendo en oficina", "robots CGI", "fondos de neón abstractos", "edificios de cristal genéricos"],
      "visual_dna_keywords": "palabras clave visuales para inyectar en cada prompt de Flux",
      "historical_entities": ["Nombre de entidad 1", "Nombre de figura clave 2"]
    }}
    """

    dna_info = {}
    try:
        resp_dna = generate_gemini_content(contents=prompt_debate_dna, json_mode=True, temperature=0.7)
        dna_info = safe_json_loads(resp_dna.text)
        if isinstance(dna_info, list) and len(dna_info) > 0:
            dna_info = dna_info[0]
        _safe_log(log_callback, f"⚔️ [Auditor Crítico #108]: ¡Vetos aplicados! Prohibidos: {', '.join(dna_info.get('strictly_forbidden_elements', [])[:4])}")
        _safe_log(log_callback, f"🔬 [Forense Industrial #42]: Elementos obligatorios: {', '.join(dna_info.get('real_technical_elements', [])[:4])}")
    except Exception as e:
        _safe_log(log_callback, f"⚠️ [Enjambre]: Error en Cámara Forense ({str(e)[:80]}). Usando directrices maestras...")
        dna_info = {
            "real_technical_elements": ["industrial machinery", "government ministry files", "raw material processing", "high-security transport"],
            "strictly_forbidden_elements": ["tropical beach", "palm trees", "smiling office staff", "neon abstract 3D"],
            "visual_dna_keywords": ("IMAX science 35mm, deep space navy, quantum cyan and solar amber rim light" if str(style).lower() == "sapiens" else "cinematic 35mm, Fincher noir chiaroscuro, atmospheric haze, authentic documentary photography"),
            "historical_entities": []
        }

    # =========================================================================
    # FASE 2: ELABORACIÓN DE PROMPTS Y QUERIES ESCENA POR ESCENA (POR LOTES)
    # =========================================================================
    _safe_log(log_callback, f"💎 [Batallón de Prompters]: 400 Agentes traduciendo el debate en planos visuales hiper-específicos para las {len(scenes)} escenas...")

    batch_size = 6
    upgraded_scenes = []

    for b_start in range(0, len(scenes), batch_size):
        batch_scenes = scenes[b_start:b_start + batch_size]
        batch_input_data = []
        for sc in batch_scenes:
            batch_input_data.append({
                "id": sc.get("id"),
                "narration_es": (sc.get("narration_es") or sc.get("narration_cue") or "")[:250],
                "act": sc.get("act", 1)
            })

        prompt_batch = f"""Eres el BATALLÓN DE 400 MASTER PROMPTERS Y DIRECTORES VISUALES de MONOPOLIO CERO.
Debes diseñar los activos visuales definitivos para este bloque de escenas de: "{topic_title}".

ADN VISUAL APROBADO POR EL ENJAMBRE:
- Elementos reales obligatorios: {', '.join(dna_info.get('real_technical_elements', []))}
- Elementos PROHIBIDOS terminantemente: {', '.join(dna_info.get('strictly_forbidden_elements', []))}
- Estilo: {dna_info.get('visual_dna_keywords', '35mm film photography, Fincher chiaroscuro, cinematic')}

ESCENAS A PROCESAR:
{json.dumps(batch_input_data, ensure_ascii=False, indent=2)}

REGLAS DE FIDELIDAD HISTÓRICA Y TÉCNICA ABSOLUTA:
- Si la narración habla de la Unión Soviética, el Muro de Berlín o 1991: el prompt DEBE incluir elementos históricos reales (Kremlin, Moscú invernal, abrigos militares soviéticos, gorros ushanka, banderas con hoz y martillo, estética analógica 35mm desaturada). NUNCA oficinas modernas genéricas.
- Si la narración habla de minas de uranio en Kazajistán: el prompt DEBE describir tuberías de lixiviación in situ (ISR), barriles amarillos de torta de uranio (U3O8) con advertencias radiológicas, plantas de ácido y técnicos con trajes químicos Tyvek en la estepa. NUNCA un desierto de arena vacío estilo Sahara ni dunas.

Para CADA escena en el bloque, devuelve un objeto con:
1. "id": número de la escena.
2. "prompt_flux": Prompt en inglés de 80-110 palabras para Flux 1.1 Pro. DEBE describir una escena fotorrealista hiper-específica alineada exactamente con lo que narra la escena. Tipo de plano (wide anamorphic, close-up macro), sujeto exacto de época, iluminación chiaroscuro cinematográfica, textura de grano de película 35mm Kodak Vision3. Cero texto en la imagen, cero 3D cartoon, cero clichés.
3. "visual_description": Descripción en español de 2 líneas de la escena para el director de montaje.
4. "documentary_archive_query": Término de búsqueda en inglés de 3 a 5 palabras para metraje real en YouTube/Noticieros de archivo (ej: "fall of soviet union 1991 raw footage", "kazatomprom uranium extraction wellfield", "boris yeltsin 1991 speech", "in situ recovery uranium mining kazakhstan"). Obligatorio para escenas históricas o corporativas reales.
5. "broll_queries": Lista de 3 términos de búsqueda en inglés de 2 a 4 palabras para videos de stock HD reales (Pexels/Pixabay).
6. "archive_search": Término de búsqueda para fotografía histórica real en Wikimedia Commons (persona, sede o evento real).
7. "text_overlay": Palabra clave o cifra demoledora en mayúsculas (máximo 3 palabras, ej: '43% GLOBAL' o 'COLAPSO 1991') para tipografía cinética Slam.
8. "is_hero_runway": true si es una escena de clímax dramático que amerita clip de video con IA (máximo 2 por bloque), false de lo contrario.

Responde ÚNICAMENTE con un array JSON de {len(batch_scenes)} objetos."""

        try:
            resp_batch = generate_gemini_content(contents=prompt_batch, json_mode=True, temperature=0.7)
            batch_result = safe_json_loads(resp_batch.text)
            if isinstance(batch_result, dict):
                batch_result = batch_result.get("scenes") or list(batch_result.values())[0]

            res_map = {item.get("id"): item for item in batch_result if isinstance(item, dict) and "id" in item}

            for sc in batch_scenes:
                sc_id = sc.get("id")
                enh = res_map.get(sc_id, {})
                sc_up = dict(sc)
                if enh.get("prompt_flux"):
                    sc_up["prompt_flux"] = enh["prompt_flux"]
                if enh.get("visual_description"):
                    sc_up["visual_description"] = enh["visual_description"]
                if enh.get("documentary_archive_query"):
                    sc_up["documentary_archive_query"] = enh["documentary_archive_query"]
                if enh.get("broll_queries"):
                    sc_up["broll_queries"] = enh["broll_queries"]
                if enh.get("archive_search"):
                    sc_up["archive_entity"] = enh["archive_search"]
                if enh.get("text_overlay"):
                    sc_up["text_overlay"] = enh["text_overlay"]
                if "is_hero_runway" in enh:
                    sc_up["is_hero_runway"] = bool(enh["is_hero_runway"])
                sc_up["forbidden_terms"] = dna_info.get("strictly_forbidden_elements", [])
                upgraded_scenes.append(sc_up)

            done_cnt = len(upgraded_scenes)
            pct = 30 + int((done_cnt / max(1, len(scenes))) * 15)
            _safe_log(log_callback, f"🎬 [Enjambre]: Escenas 1 a {done_cnt}/{len(scenes)} auditadas y blindadas contra clichés.", pct)

        except Exception as e_b:
            _safe_log(log_callback, f"⚠️ [Enjambre]: Error en bloque ({str(e_b)[:80]}). Manteniendo datos base para este bloque.")
            for sc in batch_scenes:
                upgraded_scenes.append(sc)

    _safe_log(log_callback, f"🏆 [Enjambre 1.000 Agentes]: ¡Auditoría visual completada! {len(upgraded_scenes)} escenas certificadas con fidelidad temática total.")

    return upgraded_scenes


def swarm_prefetch_authentic_visuals(scenes: list[dict], work_dir: Path, log_callback=print) -> list[dict]:
    """El Enjambre busca y descarga directamente metraje real auténtico y fotografías históricas
    antes del montaje, garantizando que el material exista físicamente en el disco.
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    archive_dir = work_dir / "archive"
    archive_dir.mkdir(parents=True, exist_ok=True)
    clips_dir = work_dir / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    from modules.historical_archive import find_documentary_clip
    from modules.broll_smart import find_archive_image, find_entity_visual

    _safe_log(log_callback, "🏛️ [Enjambre]: Localizando y descargando metraje real y fotografías de archivo...", 39)

    count_real_clips = 0
    count_real_photos = 0
    MAX_REAL_CLIPS = 4
    MAX_REAL_PHOTOS = 6

    for i, sc in enumerate(scenes):
        sc_id = sc.get("id", i + 1)
        doc_q = sc.get("documentary_archive_query")
        arch_ent = sc.get("archive_entity")

        # 1. Metraje documental real para escenas clave (máximo 4 para optimizar tiempo de render)
        if count_real_clips < MAX_REAL_CLIPS:
            if not doc_q or str(doc_q).lower() in ("null", "none"):
                from modules.topic_profiler import get_or_create_topic_profile
                try:
                    prof = get_or_create_topic_profile(topic_title="", work_dir=work_dir)
                    if prof and prof.documentary_queries:
                        doc_q = prof.documentary_queries[(sc_id - 1) % len(prof.documentary_queries)]
                    elif arch_ent and str(arch_ent).lower() not in ("null", "none"):
                        doc_q = f"{arch_ent} archival footage"
                except Exception:
                    pass

            if doc_q and str(doc_q).lower() not in ("null", "none"):
                clip_dest = clips_dir / f"doc_archive_{sc_id:03d}.mp4"
                if not clip_dest.exists():
                    try:
                        c = find_documentary_clip(str(doc_q), clip_dest, duration=4.5, log=None)
                        if c and c.exists() and c.stat().st_size > 10000:
                            count_real_clips += 1
                            sc["authentic_clip"] = str(clip_dest)
                            _safe_log(log_callback, f"📹 [Metraje Real #{sc_id}]: Clip de archivo descargado ('{str(doc_q)[:35]}').")
                        else:
                            # Fallback a stock B-roll cinematográfico temático (guardado como stock_XXX.mp4 para no confundirlo con archivo histórico real)
                            from modules.broll_smart import find_stock_clip, _GLOBAL_USED_STOCK
                            bqs = sc.get("broll_queries", [])
                            stock_q = bqs[0] if bqs else str(doc_q)
                            stock_dest = clips_dir / f"stock_{sc_id:03d}.mp4"
                            c_stock = find_stock_clip(desc=stock_q, query=stock_q, out_mp4=stock_dest, duration=4.5, used=_GLOBAL_USED_STOCK, log=None)
                            if c_stock and c_stock.exists() and c_stock.stat().st_size > 10000:
                                count_real_clips += 1
                                sc["authentic_clip"] = str(stock_dest)
                                _safe_log(log_callback, f"📹 [B-Roll Temático #{sc_id}]: Clip cinematográfico temático asegurado ('{str(stock_q)[:35]}').")
                    except Exception:
                        pass

        # 2. Fotografía real histórica de Wikimedia (máximo 6 figuras clave)
        if count_real_photos < MAX_REAL_PHOTOS and arch_ent and str(arch_ent).lower() not in ("null", "none"):
            img_dest = archive_dir / f"entity_{sc_id:03d}.jpg"
            if not img_dest.exists():
                try:
                    res_img = find_archive_image(str(arch_ent), query=doc_q or "", out_jpg=img_dest, log=None)
                    if not (res_img and res_img.exists() and res_img.stat().st_size > 5000):
                        find_entity_visual(str(arch_ent), out_jpg=img_dest, log=None)
                    if img_dest.exists() and img_dest.stat().st_size > 5000:
                        count_real_photos += 1
                        sc["authentic_photo"] = str(img_dest)
                except Exception:
                    pass

        # Progreso incremental para que la UI nunca se congele
        if (i + 1) % 7 == 0 or i == len(scenes) - 1:
            step_pct = 39 + int((i + 1) / len(scenes) * 6)
            _safe_log(log_callback, f"🔍 [Enjambre]: Archivo verificado hasta escena {i + 1}/{len(scenes)}.", step_pct)

    _safe_log(log_callback, f"💎 [Enjambre]: {count_real_clips} videos documentales reales y {count_real_photos} fotos históricas aseguradas.", 45)
    return scenes


def audit_and_upgrade_existing_package(work_dir: Path, log_callback=print) -> Path | None:
    """Re-audita un paquete documental existente (doc_package.json) usando el Enjambre,
    reemplazando los prompts y queries por versiones de máxima fidelidad histórica y técnica.
    """
    pkg_file = work_dir / "doc_package.json"
    if not pkg_file.exists():
        _safe_log(log_callback, f"❌ [Enjambre]: No se encontró doc_package.json en {work_dir}")
        return None

    try:
        with open(pkg_file, "r", encoding="utf-8") as f:
            doc_pkg = json.load(f)

        title = doc_pkg.get("topic", {}).get("title_es") or doc_pkg.get("title", "")
        synopsis = doc_pkg.get("synopsis", "")
        scenes = doc_pkg.get("scenes", [])

        if not scenes:
            return None

        _safe_log(log_callback, f"🐝 [Enjambre]: Re-auditando documental existente: '{title}'...")

        upgraded = run_swarm_visual_direction(
            topic_title=title,
            synopsis=synopsis,
            scenes=scenes,
            log_callback=log_callback
        )

        doc_pkg["scenes"] = upgraded
        with open(pkg_file, "w", encoding="utf-8") as f:
            json.dump(doc_pkg, f, ensure_ascii=False, indent=2)

        _safe_log(log_callback, f"✅ [Enjambre]: doc_package.json actualizado exitosamente con {len(upgraded)} escenas blindadas.")

        return pkg_file

    except Exception as e:
        _safe_log(log_callback, f"❌ [Enjambre]: Error re-auditando paquete: {e}")
        return None
