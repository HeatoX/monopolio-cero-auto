"""Módulo de Shotlist Cinemático (Director de Montaje).

Divide el documental largo (15-20 min) en una secuencia de ~150 a 250 planos de 2 a 5 segundos,
siguiendo la gramática de montaje de MagnatesMedia / Netflix:
- Un plano cada 2.5 a 4.5 segundos.
- Alternancia de tipos de material:
  * ai_video: planos héroe y momentos clave (HF ZeroGPU / Runway)
  * stock: B-roll verificado de tecnología, geopolítica, fábricas
  * archive: fotografías históricas reales de las personas y lugares
  * graphic: cifras gigantes (stats), titulares de prensa, fechas, citas
  * image: planos de Flux animados con Parallax 2.5D y punch-ins
- Sincronización con las pausas y marcas de tiempo del narrador.
"""

import os
import re
import sys
import json
from pathlib import Path
from modules.script import generate_gemini_content, safe_json_loads

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parents[1]


def safe_log(cb, msg: str):
    """Llama al log callback de forma segura protegiendo contra errores de codificación en Windows."""
    if not cb:
        return
    try:
        cb(msg)
    except UnicodeEncodeError:
        try:
            cb(msg.encode("ascii", "replace").decode("ascii"))
        except Exception:
            pass
    except Exception:
        pass


def extract_smart_broll_query(vis_desc: str, topic_title: str = "") -> str:
    """Extrae una consulta en inglés ultra-específica para B-roll a partir del prompt y contexto."""
    if not vis_desc:
        return topic_title[:30] if topic_title else "documentary archive"

    # Eliminar palabras de estilo artístico de Flux para no ensuciar el buscador de stock
    clean = re.sub(
        r'\b(cinematic|noir|chiaroscuro|photorealistic|35mm|depth of field|low-key|dark ambient|volumetric lighting|8k|4k|hyperrealistic|anamorphic|moody|film grain|shot|camera|view|scene|lighting)\b',
        '',
        vis_desc,
        flags=re.IGNORECASE
    )
    # Extraer palabras clave sustantivas
    words = [w.strip().lower() for w in re.findall(r'[a-zA-Z]{4,}', clean)]
    stop_words = {
        "with", "from", "that", "this", "into", "over", "under", "extreme", "slow", "movement",
        "dramatic", "intense", "high", "dark", "gold", "golden", "black", "shadow", "focus",
        "detailed", "wide", "medium", "angle", "front", "back", "side", "ambient", "toned"
    }
    meaningful = [w for w in words if w not in stop_words]

    if len(meaningful) >= 3:
        return f"{meaningful[0]} {meaningful[1]} {meaningful[2]}"
    elif len(meaningful) >= 1:
        return " ".join(meaningful)
    return "cinematic documentary archive"


def generate_shotlist(scenes: list[dict], total_duration: float,
                      words_timing: list[dict] = None,
                      topic_title: str = "",
                      log_callback=print) -> list[dict]:
    """Genera la lista completa de planos con sincronización temporal exacta."""
    safe_log(log_callback, "🎬 [Director de Montaje]: Planificando desglose de planos a ritmo rápido (cortes cada 2-5s)...")

    # Si hay marcas de tiempo por palabra, utilizarlas para calcular duraciones naturales
    n_scenes = len(scenes)
    shots = []
    current_time = 0.0

    # Determinar cortes para cada escena
    for sc_idx, sc in enumerate(scenes):
        sc_id = sc.get("id", sc_idx + 1)
        sc_text = sc.get("narration_es", "")
        # Duración estimada de esta escena
        words_count = len(sc_text.split())
        # Promedio: 2.5 palabras por segundo
        sc_dur = max(12.0, min(65.0, words_count / 2.3))

        # Cuántos planos necesita esta escena (duración media: 3.5 segundos)
        n_shots_scene = max(3, int(sc_dur / 3.8))
        shot_dur = sc_dur / n_shots_scene

        # Contexto de la escena
        vis_desc = sc.get("visual_description", "") or sc.get("prompt_flux", "")
        text_overlay = sc.get("text_overlay", "")
        entity = sc.get("archive_entity") or sc.get("entity") or ""

        # Consultas de B-roll específicas para este tema y escena
        broll_queries = sc.get("broll_queries", [])
        primary_query = broll_queries[0] if broll_queries else extract_smart_broll_query(vis_desc, topic_title)

        for s_idx in range(n_shots_scene):
            shot_start = current_time
            shot_end = current_time + shot_dur

            # Asignar tipo de plano inteligentemente
            if s_idx == 0:
                # El primer plano de la escena muestra el arte conceptual de Flux (Parallax) o Video IA
                shot_type = "ai_video" if sc.get("is_hero_runway") else "image"
            elif s_idx == 1 and text_overlay and str(text_overlay).lower() not in ("null", "none"):
                # Si hay texto o cifra, poner tarjeta gráfica animada
                shot_type = "graphic"
            elif s_idx % 2 == 1:
                # Stock footage con query temática precisa
                shot_type = "stock"
            elif entity and s_idx == n_shots_scene - 1:
                # Archivo real al final de la escena para asentar veracidad
                shot_type = "archive"
            else:
                shot_type = "image"

            # Gráfico spec o Slam Text según el tipo de dato
            graphic_spec = None
            headline_count = getattr(generate_shotlist, "_hl_count", 0)
            if shot_type == "graphic":
                txt_str = str(text_overlay).strip()
                is_num = any(c.isdigit() for c in txt_str)
                is_pct = "%" in txt_str or "$" in txt_str
                is_year = is_num and len(txt_str) == 4 and (txt_str.startswith("19") or txt_str.startswith("20"))
                
                if is_year:
                    graphic_spec = {
                        "kind": "date",
                        "text": txt_str,
                        "sub": topic_title[:35]
                    }
                elif is_pct or (is_num and len(txt_str) <= 10):
                    graphic_spec = {
                        "kind": "stat",
                        "text": txt_str,
                        "sub": topic_title[:35],
                        "value": txt_str
                    }
                elif any(w in txt_str.lower() for w in ("noticia", "diario", "investigaci", "escandalo", "tribunal", "prensa")) and headline_count < 2:
                    generate_shotlist._hl_count = headline_count + 1
                    from modules.editorial_integrity import HOUSE_MASTHEAD
                    graphic_spec = {
                        "kind": "headline",
                        "text": txt_str,
                        "sub": HOUSE_MASTHEAD.get("es", "EXPEDIENTE MONOPOLIO CERO")
                    }
                else:
                    # En lugar de tarjeta de periódico plana, usar tipografía cinética Slam sobre video
                    shot_type = "slam_text"
                    graphic_spec = None

            # Rotación de query si hay varias
            curr_query = broll_queries[min(s_idx, len(broll_queries)-1)] if broll_queries else primary_query

            shot = {
                "i": len(shots) + 1,
                "start": round(shot_start, 2),
                "end": round(shot_end, 2),
                "duration": round(shot_dur, 2),
                "scene_id": sc_id,
                "type": shot_type,
                "desc": vis_desc[:120],
                "query": curr_query,
                "entity": entity,
                "text": str(text_overlay) if text_overlay else "",
                "sub": topic_title[:35],
                "graphic": graphic_spec,
                "motion": "push_in" if s_idx % 2 == 0 else "pan_left",
                "transition_in": "whip" if s_idx == 1 else "cut",
                "emphasis": (s_idx == 0)
            }
            shots.append(shot)
            current_time = shot_end

    safe_log(log_callback, f"🎬 [Director de Montaje]: Secuencia armada con {len(shots)} planos (ritmo medio: {total_duration/max(1, len(shots)):.1f}s por plano).")

    return shots
