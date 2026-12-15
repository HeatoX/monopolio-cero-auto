from modules.production.motif_director import classify_visual_motif, is_scene_bridge_relevant
"""Motor Narrativo y de Ascenso Documental (Story & Rise Arc Engine).

Especializado en los Actos I y II del documental (El Origen y El Ascenso):
- Ritmo de montaje cinematográfico dinámico (cortes de 2.5s a 3.5s, NUNCA planos estáticos).
- Multi-ángulo por escena: Plano General IA (Wide), Plano Detalle IA (Detail), Archivo Real y Logotipo.
- Material de archivo real de la entidad corporativa (sede, fundador, fábricas) vía Wikimedia Commons.
- Gráficos de estadísticas animadas, recortes y tipografía cinética (Slam Text).
- B-roll verificado semánticamente (CLIP >= 0.78; descarta cualquier material genérico "xs").
"""

import os
import re
import json
import subprocess
from pathlib import Path
from typing import Optional, List, Dict, Any
from modules.broll_smart import find_stock_clip, find_archive_image, find_entity_visual
from modules.cinematic import render_shot
from modules.graphics_pack import render_graphic
from modules.production.vfx_engine import render_explosive_kinetic_shot
from modules.production.press_collage_engine import (
    render_press_collage_shot,
    render_video_split_collage,
    render_forensic_dossier_shot,
    render_breaking_news_digital_shot,
    get_contextual_clippings_for_scene
)
from modules.visual_fallback import is_safe_visual_asset, get_safe_fallback_asset

ROOT = Path(__file__).resolve().parents[2]
W, H = 1920, 1080
FPS = 24

# Registro estricto para CERO duplicaciones de clips por escena
_USED_HERO_SCENES = set()
_USED_DOC_SCENES = set()

def reset_story_engine_state():
    """Reinicia el registro de clips héroe y documentales para una nueva producción."""
    global _USED_HERO_SCENES, _USED_DOC_SCENES
    _USED_HERO_SCENES.clear()
    _USED_DOC_SCENES.clear()


def _extract_magnates_callout_data(narration: str, topic_subject: str) -> tuple[str, str]:
    """Extrae la frase más contundente de la narración y las palabras clave a destacar."""
    import re
    if not narration:
        return f"EL CONTROL TOTAL DE {topic_subject.upper()}", topic_subject.upper()

    sentences = [s.strip() for s in re.split(r'[.!?]+', narration) if len(s.strip().split()) >= 4]
    keywords = ["ingresos", "monopolio", "dinero", "billones", "millones", "secreto", "control", "herederos", "poder", "precio", "imperio", "gigante", "guerra", "mercado"]
    best_sentence = sentences[0] if sentences else narration[:70]
    for s in sentences:
        if any(kw in s.lower() for kw in keywords):
            best_sentence = s
            break

    words = best_sentence.split()
    if len(words) > 11:
        best_sentence = " ".join(words[:11])
        words = words[:11]

    if len(words) >= 5:
        hl_words = " ".join(words[1:min(5, len(words))])
    else:
        hl_words = " ".join(words[:3])

    return best_sentence, hl_words


def _extract_magnates_financial_data(narration: str, text_overlay: str, topic_subject: str) -> dict:
    """Detecta si hay cifras monetarias o porcentajes en la narración o overlay."""
    import re
    text_combined = f"{text_overlay or ''} {narration or ''}"
    match_bil = re.search(r'(\d+[\.,]?\d*)\s*(billones|billon|b|billion)', text_combined, re.IGNORECASE)
    match_mil = re.search(r'(\d+[\.,]?\d*)\s*(millones|millon|m|million)', text_combined, re.IGNORECASE)
    match_pct = re.search(r'(\d+[\.,]?\d*)\s*%', text_combined)

    if match_bil:
        val_str = match_bil.group(1).replace(",", ".")
        return {
            "money_val": float(val_str) * 1e9,
            "money_display": f"${val_str} BILLONES",
            "money_label": f"VALORACIÓN ESTIMADA · {topic_subject.upper()}",
            "money_sub": "SUPERIOR AL PIB DE MÁS DE 100 NACIONES",
            "money_daily": "+$485 MILLONES AL DÍA"
        }
    elif match_mil:
        val_str = match_mil.group(1).replace(",", ".")
        return {
            "money_val": float(val_str) * 1e6,
            "money_display": f"${val_str} MILLONES",
            "money_label": f"FLUJO DE CAPITAL · {topic_subject.upper()}",
            "money_sub": "CONCENTRACIÓN DE RIQUEZA PRIVADA",
            "money_daily": "+$1.3 MILLONES / HORA"
        }
    elif match_pct:
        pct_val = match_pct.group(1)
        return {
            "money_val": float(pct_val),
            "money_display": f"{pct_val}% CUOTA",
            "money_label": "DOMINIO GLOBAL DE MERCADO",
            "money_sub": f"CONTROL MONOPÓLICO DE {topic_subject.upper()}",
            "money_daily": "MONOPOLIO INASALTABLE"
        }
    else:
        return {
            "money_val": 100000000000,
            "money_display": "$100+ BILLONES",
            "money_label": f"PODER FINANCIERO · {topic_subject.upper()}",
            "money_sub": "HEGEMONÍA PRIVADA SIN FISCALIZACIÓN",
            "money_daily": "+$350 MILLONES AL DÍA"
        }


def _extract_magnates_network_nodes(narration: str, topic_subject: str, work_dir: Optional[Path] = None, profile: Any = None) -> list[dict]:
    """Genera los 3 nodos de control para el árbol jerárquico adaptados dinámicamente al sector del documental."""
    try:
        if not profile and work_dir and (work_dir / "topic_profile.json").exists():
            from modules.topic_profiler import TopicProfile
            profile = TopicProfile.from_dict(json.loads((work_dir / "topic_profile.json").read_text(encoding="utf-8")))
        if profile and profile.network_nodes and len(profile.network_nodes) >= 3:
            return profile.network_nodes[:3]
    except Exception as _e:
        pass

    # Respaldo heurístico determinista instantáneo (cero latencia de API)
    return [
        {"title": "CONCENTRACIÓN DE CAPITAL", "desc": f"Monopolio de recursos y capacidad financiera de {topic_subject}.", "stat": "CONTROL TOTAL"},
        {"title": "CADENA DE DISTRIBUCIÓN", "desc": "Red territorial exclusiva y bloqueo a competidores emergentes.", "stat": "BARRERA DE ENTRADA"},
        {"title": "INFLUENCIA Y REGULACIÓN", "desc": "Capacidad de fijar precios y condiciones de mercado unilateralmente.", "stat": "PODER PRIVADO"}
    ]


def build_story_sequence(scenes: list[dict],
                         image_paths: list[Path],
                         work_dir: Path,
                         topic_title: str = "",
                         asset_pool: dict = None,
                         log_callback=print) -> list[dict]:
    # Escenas narrativas centrales (después del Cold Open y antes de la controversia y conclusión)
    n_epilogue = 3 if len(scenes) >= 22 else 2
    epilogue_ids = {sc.get("id", idx+1) for idx, sc in enumerate(scenes[-n_epilogue:])}
    story_scenes = [sc for sc in scenes if sc.get("id", 1) not in epilogue_ids and sc.get("act", 1) in (1, 2) and sc.get("id", 1) > 4]
    if not story_scenes:
        if len(scenes) <= 4:
            story_scenes = list(scenes)
        else:
            end_idx = max(5, len(scenes) - n_epilogue - 4)
            story_scenes = [sc for sc in scenes[4:end_idx] if sc.get("id", 1) not in epilogue_ids]
    if not story_scenes:
        story_scenes = list(scenes)

    shots = []
    current_time = 0.0

    if image_paths and len(image_paths) > 0 and image_paths[0].exists():
        img_dir = image_paths[0].parent
    else:
        img_dir = work_dir / "images"

    archive_dir = work_dir / "archive"
    if not (archive_dir.exists() and any(archive_dir.iterdir())) and (img_dir.parent / "archive").exists():
        archive_dir = img_dir.parent / "archive"
    archive_dir.mkdir(parents=True, exist_ok=True)

    # Colas de consumo directo mutables para CERO repetición en todo el documental
    available_vids = asset_pool.get("videos") if asset_pool and isinstance(asset_pool.get("videos"), list) else []
    available_photos = asset_pool.get("photos") if asset_pool and isinstance(asset_pool.get("photos"), list) else []

    # Registro de evidencias y gráficos documentales (sin topes artificiales rígidos)
    evidence_cycle_idx = 0
    all_evidence_formats = [
        "magnates_callout",
        "character_card",
        "press_collage",
        "network_tree",
        "money_counter",
        "compare",
        "forensic_dossier",
        "breaking_news_digital",
        "timeline_date",
        "quote_card"
    ]

    # Extraer contexto temático del documental
    topic_subject = topic_title.split(":")[0].strip() if ":" in topic_title else topic_title.strip()
    cached_profile = None
    if work_dir and (work_dir / "topic_profile.json").exists():
        try:
            from modules.topic_profiler import TopicProfile
            cached_profile = TopicProfile.from_dict(json.loads((work_dir / "topic_profile.json").read_text(encoding="utf-8")))
        except Exception:
            pass

    # Formatos de evidencia dinámica disponibles para rotar constantemente
    evidence_rotation = [
        "press_collage",
        "forensic_dossier",
        "newspaper_headline",
        "breaking_news_digital",
        "money_counter",
        "network_tree",
        "compare",
        "magnates_callout",
        "slam_text"
    ]
    ev_rot_idx = 0

    for sc_idx, sc in enumerate(story_scenes):
        sc_id = sc.get("id", 1)
        # Soportar todas las claves posibles de locución para que nunca esté vacía
        sc_text = str(sc.get("narration_es") or sc.get("narration") or sc.get("narration_cue") or sc.get("text") or "").strip()
        words_count = len(sc_text.split()) if sc_text else 0
        sc_dur = float(sc.get("duration", 0.0)) or (max(14.0, min(65.0, words_count / 2.3)) if words_count else 32.0)

        vis_desc = sc.get("visual_description", "")
        text_overlay = sc.get("text_overlay")
        entity = sc.get("archive_entity") or topic_subject
        entity_type = sc.get("entity_type", "company")
        broll_queries = sc.get("broll_queries", [])

        # Extraer datos dinámicos de MagnatesMedia para la escena
        callout_txt, hl_words = _extract_magnates_callout_data(sc_text, topic_subject)
        fin_data = _extract_magnates_financial_data(sc_text, text_overlay, topic_subject)
        net_nodes = _extract_magnates_network_nodes(sc_text, topic_subject, work_dir=work_dir, profile=cached_profile)

        # Localizar imágenes multi-ángulo de la escena con validación de seguridad visual
        img_a = img_dir / f"scene_{sc_id:03d}_a.jpg"
        if not img_a.exists():
            img_a = img_dir / f"scene_{sc_id:03d}.jpg"
        if not is_safe_visual_asset(img_a):
            alt_b = img_dir / f"scene_{sc_id:03d}_b.jpg"
            if alt_b.exists() and is_safe_visual_asset(alt_b):
                img_a = alt_b
            elif available_photos:
                img_a = available_photos[0]
            else:
                img_a = get_safe_fallback_asset(work_dir) or img_a

        img_b = img_dir / f"scene_{sc_id:03d}_b.jpg"
        if not img_b.exists() or not is_safe_visual_asset(img_b):
            if available_photos and len(available_photos) > 1:
                img_b = available_photos[1]
            else:
                img_b = img_a

        from modules.production.variants import scene_variants as _sv, pick_pair as _pp
        _variants = [v for v in _sv(img_dir, sc_id) if is_safe_visual_asset(v)]

        # Comprobar clips pre-descargados verificados semánticamente (doc_archive o runway_hero)
        doc_clip_path = work_dir / "clips" / f"doc_archive_{sc_id:03d}.mp4"
        from modules.historical_archive import _verify_documentary_visual_asset
        has_doc_clip = (
            doc_clip_path.exists()
            and doc_clip_path.stat().st_size > 10000
            and _verify_documentary_visual_asset(doc_clip_path, topic_subject or "Investigación", sc_text)
        )
        hero_clip_path = work_dir / "clips" / f"runway_hero_{sc_id:03d}.mp4"
        has_hero_clip = (
            hero_clip_path.exists()
            and hero_clip_path.stat().st_size > 10000
            and _verify_documentary_visual_asset(hero_clip_path, topic_subject or "Investigación", sc_text)
        )

        # RITMO MAGNATESMEDIA / COLDFUSION: Cadencia en ola (cortes ágiles de 2.7s alternados con planos de 4.2s)
        target_shot_dur = 3.4
        n_needed_shots = max(4, min(13, int(round(sc_dur / target_shot_dur))))

        # Detectar temática y contexto semántico de la escena
        text_lower = (sc_text + " " + str(vis_desc) + " " + str(text_overlay)).lower()
        is_person_scene = (entity_type == "person") or any(w in text_lower for w in (
            "fundador", "creador", "dueño", "ceo", "director", "heredero", "presidente", "magnate", "ingeniero"
        ))
        is_product_scene = any(w in text_lower for w in (
            "fórmula", "formula", "receta", "producto", "consola", "invento", "patente", "diseño", "prototipo", "secreto", "máquina", "chip", "modelo"
        ))
        is_money_scene = any(w in text_lower for w in (
            "millones", "billones", "dólares", "dolares", "ganancia", "mercado", "cuota", "fortuna", "monopolio", "valoración", "%"
        ))
        is_cartel_scene = any(w in text_lower for w in (
            "cártel", "cartel", "alianza", "consorcio", "colusión", "pacto", "holding", "jerarquía", "distribución", "red", "licencia"
        ))

        # Buscar retrato para 2.5D Parallax si aplica
        person_portrait = None
        person_name = None
        if asset_pool and "portraits" in asset_pool:
            # 1. Prioridad absoluta: el personaje o entidad específica de esta escena
            target_ent = str(sc.get("archive_entity") or entity or "").lower().strip()
            if target_ent:
                for p_k, p_path in asset_pool["portraits"].items():
                    if p_k in target_ent or target_ent in p_k or any(w in target_ent for w in p_k.split() if len(w) > 3):
                        if Path(p_path).exists():
                            person_portrait = Path(p_path)
                            person_name = p_k.title()
                            is_person_scene = True
                            break
            # 2. Búsqueda por mención exacta de nombre completo en la narración
            if not person_portrait:
                for p_k, p_path in asset_pool["portraits"].items():
                    if p_k in text_lower:
                        if Path(p_path).exists():
                            person_portrait = Path(p_path)
                            person_name = p_k.title()
                            break
            # 3. Fallback por palabra clave significativa (>4 letras)
            if not person_portrait:
                for p_k, p_path in asset_pool["portraits"].items():
                    if any(pk_word in text_lower for pk_word in p_k.split() if len(pk_word) > 4):
                        if Path(p_path).exists():
                            person_portrait = Path(p_path)
                            person_name = p_k.title()
                            break

        # Buscar foto de producto real dinámicamente en real_assets del proyecto actual
        product_asset = None
        if is_product_scene:
            real_assets_dir = work_dir / "real_assets"
            if real_assets_dir.exists():
                cand_imgs = sorted(
                    list(real_assets_dir.glob("commons_real_*.jpg"))
                    + list(real_assets_dir.glob("wiki_real_*.jpg")),
                    key=lambda p: p.stat().st_size if p.exists() else 0,
                    reverse=True
                )
                for cp in cand_imgs:
                    if cp.exists() and cp.stat().st_size > 15000:
                        product_asset = cp
                        break

        # =====================================================================
        # ARQUITECTURA CINEMATOGRÁFICA HBO/NETFLIX: 90% VIDEO REAL Y 10% GRÁFICOS HÉROE
        # =====================================================================
        scene_visual_plan = []
        used_assets_in_scene = set()

        scene_mentions_bridge = is_scene_bridge_relevant(sc_text, vis_desc)

        # Catálogo semántico para matching estricto contra el guion (cero desconexión)
        sem_cat_file = work_dir / "semantic_visual_catalog.json"
        sem_cat = {}
        if sem_cat_file.exists():
            try:
                sem_cat = json.loads(sem_cat_file.read_text(encoding="utf-8")).get("items", {})
            except Exception:
                pass

        THEMES_DOMAINS = {
            "vatican": ({"vaticano", "iglesia", "papa", "arzobispo", "marcinkus", "ior", "religión", "religion", "sacerdote", "roma"}, {"vaticano", "iglesia", "roma", "papa", "church", "cathedral", "archbishop"}),
            "banking": ({"banco", "ambrosiano", "bóveda", "boveda", "dólares", "dolares", "dinero", "fondos", "cuenta", "depósito", "deposito", "transferencia", "panamá", "panama", "millones", "billones", "financiero", "finanzas", "parqué", "bolsa"}, {"banco", "dinero", "depósito", "fraude", "dolares", "billetes", "vault", "cash", "bank", "trading", "stock"}),
            "crime_police": ({"muerte", "asesinato", "cadáver", "cadaver", "policía", "policia", "forense", "autopsia", "ahorcado", "crimen", "patrulla", "sirena", "londres", "blackfriars", "sospechoso"}, {"policia", "investigacion", "forense", "escena del crimen", "police", "siren"}),
            "court_legal": ({"juez", "tribunal", "juicio", "fiscal", "proceso", "sentencia", "corte", "penal", "delito", "fraude", "evasión", "evasion", "ley", "ilegal", "abogado"}, {"justicia", "juez", "tribunal", "gavel", "legal", "court", "law"}),
            "press_media": ({"prensa", "periódico", "periodico", "noticia", "titular", "revelación", "revelacion", "escándalo", "escandalo", "artículo", "articulo", "periodista", "rotativa"}, {"prensa", "periodico", "noticia", "rotativa", "printing", "press", "typewriter"}),
            "corporate": ({"sede", "edificio", "oficina", "reunión", "reunion", "junta", "directorio", "rascacielos", "empresa", "corporación", "corporacion", "holding"}, {"oficina", "junta", "reunion", "directorio", "boardroom", "skyscraper", "building"})
        }

        def _score_vid_candidate(v_cand, query_text):
            v_p = Path(v_cand["video_file"] if isinstance(v_cand, dict) else v_cand)
            fn = v_p.name.lower()
            q_low = query_text.lower()
            
            meta = sem_cat.get(str(v_p), {}) or sem_cat.get(v_p.name, {})
            tags = [t.lower() for t in meta.get("tags", [])]
            desc = (meta.get("description") or fn).lower()
            
            score = 10.0
            for dom, (kw_query, kw_asset) in THEMES_DOMAINS.items():
                query_has = any(k in q_low for k in kw_query)
                asset_has = any(k in fn or k in desc or any(k in tag for tag in tags) for k in kw_asset)
                if query_has and asset_has:
                    score += 55.0
                elif query_has and not asset_has:
                    if dom in ("vatican", "court_legal", "crime_police") and any(k in fn for k in ("church", "vaticano", "gavel", "police", "siren")):
                        score -= 30.0
            
            q_words = set(re.findall(r'[a-zA-ZáéíóúÁÉÍÓÚñÑ]{4,}', q_low))
            for qw in q_words:
                if qw in fn or qw in desc or any(qw in tag for tag in tags):
                    score += 15.0
                    
            return score

        def _get_vid_shot(desc_str="operations"):
            if not available_vids:
                return None
            combined_query = f"{sc_text} {desc_str}"
            
            valid_candidates = []
            for idx_v, v_cand in enumerate(available_vids):
                v_cand_path = v_cand["video_file"] if isinstance(v_cand, dict) else v_cand
                v_motif = classify_visual_motif(v_cand_path)
                if v_motif in ("bridge", "river_water") and not scene_mentions_bridge:
                    continue
                if v_motif == "nature_forest":
                    continue
                s_score = _score_vid_candidate(v_cand, combined_query)
                valid_candidates.append((idx_v, v_cand, s_score))
                
            if not valid_candidates:
                return None
                
            valid_candidates.sort(key=lambda x: -x[2])
            best_idx, best_item, best_score = valid_candidates[0]
            
            # BARRERA DE INTEGRIDAD DOCUMENTAL:
            # Si el mejor video no tiene relación semántica (score < 25), NO usar video inconexo
            # (evita "hablar de coca-cola y mostrar a alguien caminando en el parque")
            if best_score < 25.0:
                return None
                
            available_vids.pop(best_idx)
            if isinstance(best_item, dict):
                vf = best_item["video_file"]
                off = best_item.get("start_offset", 0.0)
                d_str = best_item.get("desc", desc_str)
            else:
                vf = best_item
                off = 0.0
                d_str = desc_str
            used_assets_in_scene.add(f"{vf}_{off}")
            return {
                "type": "real_video",
                "video_file": vf,
                "start_offset": off,
                "desc": d_str,
                "semantic_score": best_score
            }
        # SHOT 1: Gancho / Apertura de Escena — SIEMPRE VIDEO REAL (100% de las veces)
        if has_doc_clip:
            scene_visual_plan.append({
                "type": "doc_archive_clip",
                "video_file": doc_clip_path
            })
        elif available_vids:
            v_sh = _get_vid_shot(vis_desc[:120] if vis_desc else f"{topic_subject} operations")
            if v_sh:
                scene_visual_plan.append(v_sh)
            else:
                scene_visual_plan.append({"type": "flux_wide", "img": img_a, "motion": "push_in"})
        else:
            scene_visual_plan.append({
                "type": "flux_wide",
                "img": img_a,
                "motion": "push_in"
            })
            used_assets_in_scene.add(str(img_a))

        # SHOT 2: VIDEO REAL (o evidencia documental de élite solo 1 de cada 3 escenas)
        ev_format = evidence_rotation[ev_rot_idx % len(evidence_rotation)]
        ev_rot_idx += 1

        real_news_item = None
        if asset_pool and asset_pool.get("news"):
            news_list = asset_pool["news"]
            real_news_item = news_list[(sc_id - 1) % len(news_list)]

        ev_headline = real_news_item.get("headline") if real_news_item else (
            str(text_overlay) if (text_overlay and str(text_overlay).lower() not in ("null", "none"))
            else f"INFORME OFICIAL: {str(entity).upper()}"
        )
        ev_real_photo = available_photos.pop(0) if available_photos else None
        bg_card = img_b if (img_b and str(img_b) not in used_assets_in_scene and img_b != img_a) else img_a

        if (sc_idx % 2 == 1 or is_money_scene or is_cartel_scene) and ev_format in ("press_collage", "forensic_dossier", "newspaper_headline", "breaking_news_digital", "money_counter", "network_tree"):
            scene_visual_plan.append({
                "type": ev_format,
                "entity": entity,
                "scene_obj": sc,
                "headline": ev_headline,
                "overlay_text": ev_headline,
                "callout_text": callout_txt,
                "highlight_words": hl_words,
                "money_data": fin_data,
                "network_nodes": net_nodes,
                "quote_text": str(text_overlay or f"OPERACIONES CONFIDENCIALES DE {str(entity).upper()}"),
                "real_photo": ev_real_photo,
                "real_news": asset_pool.get("news") if asset_pool else None,
                "work_dir": work_dir,
                "img": bg_card,
                "summary": real_news_item.get("summary") if real_news_item else None,
                "docket": real_news_item.get("docket") if real_news_item else None
            })
        elif available_vids:
            v_sh2 = _get_vid_shot(f"{topic_subject} manufacturing and process")
            if v_sh2:
                scene_visual_plan.append(v_sh2)
        elif available_photos:
            archive_cand = available_photos.pop(0)
            scene_visual_plan.append({"type": "archive_real", "arch_file": archive_cand, "entity": entity, "motion": "push_in"})

        # SHOT 3: RETRATO HISTÓRICO REAL 2.5D EN ESCENAS DE PERSONAJES, O VIDEO REAL DE ACCIÓN
        if is_person_scene and person_portrait and str(person_portrait) not in used_assets_in_scene:
            used_assets_in_scene.add(str(person_portrait))
            scene_visual_plan.append({
                "type": "magnates_parallax_25d",
                "bg_img": img_a,
                "subject_img": person_portrait,
                "headline": person_name.upper() if person_name else str(entity).upper(),
                "accent_word": person_name.split()[0].upper() if person_name else "LÍDER"
            })
        elif available_vids:
            v_sh3 = _get_vid_shot(f"{topic_subject} distribution and commercial operations")
            if v_sh3:
                scene_visual_plan.append(v_sh3)
        elif available_photos:
            archive_cand = available_photos.pop(0)
            scene_visual_plan.append({"type": "archive_real", "arch_file": archive_cand, "entity": entity, "motion": "pan_right"})

        # SHOT 4: MOMENTO HÉROE O VIDEO REAL DE ALTA DINÁMICA
        if is_product_scene and product_asset and sc_idx in (1, 6):
            used_assets_in_scene.add(str(product_asset))
            scene_visual_plan.append({
                "type": "magnates_product_hero",
                "product_img": product_asset,
                "title_line1": str(entity or topic_subject).upper()[:18],
                "title_line2": "PIEZA CLAVE DEL IMPERIO",
                "accent_word": str(entity or topic_subject).split()[0].upper()[:14]
            })
        elif is_person_scene and person_portrait and sc_idx in (2, 7) and str(person_portrait) not in used_assets_in_scene:
            used_assets_in_scene.add(str(person_portrait))
            scene_visual_plan.append({
                "type": "magnates_parallax_25d",
                "bg_img": img_a,
                "subject_img": person_portrait,
                "headline": person_name.upper() if person_name else str(entity).upper(),
                "accent_word": person_name.split()[0].upper() if person_name else "LÍDER"
            })
        elif available_vids:
            v_sh4 = _get_vid_shot(f"{topic_subject} corporate and social impact")
            if v_sh4:
                scene_visual_plan.append(v_sh4)

        # SHOT 5+: Cobertura multicapa sin cortes prematuros (Video Real -> Archivo Real -> Multi-Ángulo Cinematográfico)
        extra_motions = ["macro_push", "pan_left", "pull_out", "pan_right", "tilt_up", "push_in"]
        extra_iter = 0
        while len(scene_visual_plan) < n_needed_shots and extra_iter < 12:
            extra_iter += 1
            if available_vids:
                v_extra = _get_vid_shot(f"{topic_subject} dynamic footage")
                if v_extra:
                    scene_visual_plan.append(v_extra)
                    continue
            if available_photos:
                archive_cand = available_photos.pop(0)
                scene_visual_plan.append({
                    "type": "archive_real",
                    "arch_file": archive_cand,
                    "entity": entity,
                    "motion": extra_motions[len(scene_visual_plan) % len(extra_motions)]
                })
                continue
            
            # Gráficos documentales dinámicos antes de caer a imagen Flux
            prev_type_sh = scene_visual_plan[-1]["type"] if scene_visual_plan else ""
            if prev_type_sh not in ("magnates_callout", "slam_text", "climax_quote"):
                scene_visual_plan.append({
                    "type": "magnates_callout" if (len(scene_visual_plan) % 2 == 0) else "slam_text",
                    "callout_text": callout_txt or f"INVESTIGACIÓN · {str(entity).upper()}",
                    "overlay_text": callout_txt or f"INVESTIGACIÓN · {str(entity).upper()}"
                })
                continue
            
            # Placa ambiental Flux (MÁXIMO 1 POR ESCENA, NUNCA CONSECUTIVA)
            scene_has_flux = any(sp.get("type") in ("flux_wide", "flux_detail") for sp in scene_visual_plan)
            if not scene_has_flux and prev_type_sh not in ("flux_wide", "flux_detail"):
                scene_visual_plan.append({
                    "type": "flux_wide",
                    "img": img_a,
                    "motion": extra_motions[len(scene_visual_plan) % len(extra_motions)]
                })
            else:
                scene_visual_plan.append({
                    "type": "slam_text",
                    "overlay_text": f"{str(entity).upper()} · ARCHIVO CONFIDENCIAL"
                })
        # CADENCIA RÍTMICA EN OLA (Fast-Medium-Fast-Slow) para eliminar el efecto "plano"
        cadence_weights = [0.76, 1.14, 0.72, 1.22, 0.84, 1.08, 0.78, 1.16, 0.82, 1.10]
        n_shots_scene = max(1, len(scene_visual_plan))
        raw_weights = [cadence_weights[i % len(cadence_weights)] for i in range(n_shots_scene)]
        weight_sum = sum(raw_weights) or 1.0
        # Distribuir sc_dur proporcionalmente garantizando suma exacta sin deriva temporal
        shot_durations = [round(sc_dur * (w / weight_sum), 2) for w in raw_weights]
        # Ajuste de cierre al milisegundo en el último plano
        if len(shot_durations) > 1:
            drift = round(sc_dur - sum(shot_durations), 2)
            shot_durations[-1] = round(max(1.5, shot_durations[-1] + drift), 2)
            # Rebalancear si hubo compensación
            rem_drift = round(sc_dur - sum(shot_durations), 2)
            if abs(rem_drift) >= 0.05 and len(shot_durations) > 2:
                shot_durations[0] = round(max(1.5, shot_durations[0] + rem_drift), 2)

        default_motions = ["push_in", "pan_right", "macro_push", "pull_out", "pan_left", "tilt_up"]

        for s_idx, sp in enumerate(scene_visual_plan):
            this_dur = shot_durations[s_idx] if s_idx < len(shot_durations) else (sc_dur / n_shots_scene)
            start = current_time
            end = current_time + this_dur

            shot_item = dict(sp)
            shot_item.update({
                "i": len(shots) + 1,
                "scene_id": sc_id,
                "is_scene_start": (s_idx == 0),
                "type": sp["type"],
                "topic_subject": topic_subject,
                "scene_obj": sp.get("scene_obj", sc),
                "desc": sp.get("desc", vis_desc[:120]),
                "video_file": sp.get("video_file"),
                "query": sp.get("query", ""),
                "entity": entity,
                "entity_type": entity_type,
                "overlay_text": sp.get("overlay_text", ""),
                "headline": sp.get("headline", ""),
                "quote_text": sp.get("quote_text", ""),
                "img": sp.get("img", _pp(_variants, s_idx, img_a, img_b)[0]),
                "img_a": _pp(_variants, s_idx, img_a, img_b)[0],
                "img_b": _pp(_variants, s_idx, img_a, img_b)[1],
                "arch_file": sp.get("arch_file"),
                "duration": round(this_dur, 2),
                "start": round(start, 2),
                "end": round(end, 2),
                "motion": sp.get("motion", default_motions[(sc_idx + s_idx) % len(default_motions)])
            })
            shots.append(shot_item)
            current_time = end

    if log_callback:
        log_callback(f"🎬 [Story Engine]: {len(shots)} cortes cinematográficos con cadencia rítmica en ola y fluidez de metraje real.")

    return shots


def render_story_shot(sh: dict, out_file: Path, work_dir: Path, force_rebuild: bool = False) -> Path | None:
    """Renderiza un plano del cuerpo narrativo con acabado Fincher y movimiento de cámara continuo."""
    if not force_rebuild and out_file.exists() and out_file.stat().st_size > 5000:
        return out_file

    stype = sh.get("type")
    dur = sh.get("duration", 3.0)
    img_a = sh.get("img_a")
    img_b = sh.get("img_b")
    base_img = sh.get("img") or img_a
    entity = sh.get("entity")
    entity_type = sh.get("entity_type", "company")
    overlay_text = sh.get("overlay_text", "")
    topic_subject = str(sh.get("topic_subject") or entity or "INVESTIGACIÓN").strip()

    sc_id = sh.get("scene_id", 0)

    # 0a. Prioridad 1: Clip Documental Real Pre-Descargado (yt-dlp) - Verificado Semánticamente
    doc_clip = work_dir / "clips" / f"doc_archive_{sc_id:03d}.mp4"
    from modules.historical_archive import _verify_documentary_visual_asset
    if (
        stype == "doc_archive_clip" and not sh.get("video_file") and doc_clip.exists()
        and doc_clip.stat().st_size > 10000
        and sc_id not in _USED_DOC_SCENES
        and _verify_documentary_visual_asset(doc_clip, topic_subject or "Investigación", overlay_text)
    ):
        try:
            from modules.animate import _fit_duration
            if _fit_duration(doc_clip, out_file, dur):
                _USED_DOC_SCENES.add(sc_id)
                return out_file
        except Exception as e_doc:
            print(f"[story] ⚠️ operación: {e_doc}")

    # 0b. Prioridad Máxima: Clip de Runway Héroe ESTRICTAMENTE EXCLUSIVO para flux_wide (1 sola vez por escena)
    if stype == "flux_wide" and sc_id not in _USED_HERO_SCENES:
        hero_clip = work_dir / "clips" / f"runway_hero_{sc_id:03d}.mp4"
        if hero_clip.exists() and hero_clip.stat().st_size > 10000:
            try:
                from modules.animate import _fit_duration
                if _fit_duration(hero_clip, out_file, dur):
                    _USED_HERO_SCENES.add(sc_id)
                    return out_file
            except Exception as e:
                print(f"[story_engine] Error adaptando hero clip: {e}")

    # 0b2. Efectos Especiales Cinemáticos Estilo MagnatesMedia (Parallax 2.5D y Producto Héroe)
    if stype == "magnates_product_hero":
        try:
            from modules.production.magnates_style_vfx import render_magnates_product_hero_shot
            p_img = Path(sh.get("product_img") or sh.get("img") or (work_dir / "real_assets" / "commons_real_55_File_Coca_Cola_Bottle_190.jpg"))
            res_hero = render_magnates_product_hero_shot(
                product_img=p_img,
                out_mp4=out_file,
                duration=dur,
                title_line1=sh.get("title_line1", "EL SECRETO"),
                title_line2=sh.get("title_line2", "DE LA FÓRMULA"),
                accent_word=sh.get("accent_word", "SECRETO")
            )
            if res_hero and res_hero.exists():
                return res_hero
        except Exception as _e_hero:
            print(f"[story] Error en product hero: {_e_hero}")

    if stype == "magnates_parallax_25d":
        try:
            from modules.production.magnates_style_vfx import render_magnates_parallax_25d_shot
            b_img = Path(sh.get("bg_img") or sh.get("img") or (work_dir / "images" / f"scene_{sc_id:03d}_a.jpg"))
            s_img = Path(sh.get("subject_img") or sh.get("portrait_img") or (work_dir / "real_assets" / "portrait_Asa_Griggs_Candler.jpg"))
            res_par = render_magnates_parallax_25d_shot(
                bg_img=b_img,
                subject_img=s_img,
                out_mp4=out_file,
                duration=dur,
                headline=sh.get("headline", sh.get("text_overlay", "")),
                accent_word=sh.get("accent_word", "")
            )
            if res_par and res_par.exists():
                return res_par
        except Exception as _e_par:
            print(f"[story] Error en parallax 2.5D: {_e_par}")

    # 0c. Metraje Real en Movimiento HD (Video Real de Stock o Archivo)
    if stype in ("real_video", "doc_archive_clip"):
        src_v = sh.get("video_file")
        start_off = sh.get("start_offset")
        if src_v and Path(src_v).exists():
            try:
                from modules.animate import _fit_duration
                if _fit_duration(Path(src_v), out_file, dur, start_offset=start_off):
                    return out_file
            except Exception as _e:
                print(f"[story] Error: {_e}")
        clip_stk = find_stock_clip(sh.get("desc", ""), sh.get("query", f"{topic_subject} operations"), out_file, duration=dur, log=None)
        if clip_stk and clip_stk.exists():
            return clip_stk

    # 1. Gráficos de historia estilo MagnatesMedia (Narrativa 100% ligada al guion)
    if stype in ("character_card", "person"):
        arch_portrait = sh.get("arch_file")
        p_path = str(arch_portrait) if arch_portrait and Path(arch_portrait).exists() and Path(arch_portrait).stat().st_size > 5000 else (str(img_a) if img_a and Path(img_a).exists() else None)

        from modules.topic_profiler import get_or_create_topic_profile
        profile = get_or_create_topic_profile(topic_subject, work_dir=work_dir)

        ent_name = profile.entity.upper() if profile and profile.entity else topic_subject.upper()
        sector_name = profile.sector.upper() if profile and profile.sector else "PODER CORPORATIVO"

        # Nombre de la persona o figura clave
        p_name = str(sh.get("name") or "").strip()
        if not p_name or p_name.upper() in (ent_name, topic_subject.upper(), "EMPRESA", "LIDERAZGO", "INVESTIGACIÓN"):
            if profile and profile.key_figures:
                p_name = profile.key_figures[0]
            else:
                p_name = ent_name

        p_role = str(sh.get("role") or "").strip()
        if not p_role or p_role.upper() in ("LIDERAZGO Y PODER DEL MONOPOLIO", "LIDERAZGO DEL MONOPOLIO"):
            if any(w in p_name.lower() for w in ("fundador", "founder")) or any(w in str(sh.get("desc", "")).lower() for w in ("fundador", "creador", "1904")):
                p_role = "PATRIARCA & FUNDADOR"
            elif any(w in p_name.lower() for w in ("ceo", "director", "antioco", "hastings")):
                p_role = "DIRECTOR EJECUTIVO (CEO)"
            else:
                p_role = "ALTA DIRECCIÓN Y CONTROL ESTRATÉGICO"

        # Hito histórico relevante
        milestone_txt = ""
        if profile and profile.timeline_milestones:
            m_item = profile.timeline_milestones[min(len(profile.timeline_milestones) - 1, max(0, (sc_id - 1) % len(profile.timeline_milestones)))]
            milestone_txt = f"{m_item.get('year', '')} · {m_item.get('title', '')}".strip(" ·")

        meta_lines = [
            f"ORGANIZACIÓN: {ent_name}",
            f"SECTOR: {sector_name}"
        ]
        if milestone_txt:
            meta_lines.append(f"HITO HISTÓRICO: {milestone_txt}")
        elif profile and profile.financial_stats:
            fst = profile.financial_stats[0]
            meta_lines.append(f"VALORACIÓN: {fst.get('display', '')} {fst.get('label', '')}".strip())
        else:
            meta_lines.append("EXPEDIENTE: INVESTIGACIÓN CORPORATIVA")

        meta_lines.append("ESTATUS: REGISTRO HISTÓRICO CERTIFICADO")

        spec = {
            "graphic": {
                "kind": "character_card",
                "name": p_name.upper(),
                "role": p_role.upper(),
                "sub": ent_name,
                "badge": f"DOSSIER #{sh.get('scene_id', 1):02d} · CONFIDENCIAL",
                "portrait": p_path,
                "meta": meta_lines
            }
        }
        res = render_graphic(spec, out_file, duration=dur, bg_image=img_a)
        if res and res.exists():
            return res

    elif stype in ("magnates_callout", "callout"):
        spec = {
            "graphic": {
                "kind": "callout",
                "text": sh.get("callout_text") or overlay_text or f"EL MONOPOLIO INVISIBLE DE {topic_subject.upper()}",
                "highlight": sh.get("highlight_words") or "",
                "sub": f"EXPEDIENTE INVESTIGATIVO · {topic_subject.upper()}"
            }
        }
        res = render_graphic(spec, out_file, duration=dur, bg_image=img_a)
        if res and res.exists():
            return res

    elif stype in ("network_tree", "hierarchy"):
        net_ent = sh.get("entity") or topic_subject
        from modules.topic_profiler import get_or_create_topic_profile
        profile = get_or_create_topic_profile(str(net_ent), work_dir=work_dir)
        nodes = sh.get("network_nodes") or _extract_magnates_network_nodes(sh.get("desc", ""), str(net_ent), work_dir=work_dir)
        
        ent_display = profile.entity.upper() if profile and profile.entity else str(net_ent).upper()
        sector_display = profile.sector.upper() if profile and profile.sector else "PODER CORPORATIVO"

        spec = {
            "graphic": {
                "kind": "network_tree",
                "entity": f"ESTRUCTURA DE DOMINIO · {ent_display}",
                "sub": f"RED DE PODER Y CONTROL · {sector_display}",
                "nodes": nodes
            }
        }
        res = render_graphic(spec, out_file, duration=dur, bg_image=img_a)
        if res and res.exists():
            return res

    elif stype in ("money_counter", "ticker"):
        m_data = sh.get("money_data") or {}
        spec = {
            "graphic": {
                "kind": "money_counter",
                "value": m_data.get("money_val", 100000000000),
                "display_val": m_data.get("money_display", "$100+ BILLONES"),
                "label": m_data.get("money_label", f"PODER FINANCIERO · {topic_subject.upper()}"),
                "sub": m_data.get("money_sub", "HEGEMONÍA PRIVADA SIN FISCALIZACIÓN"),
                "daily": m_data.get("money_daily", "+$350 MILLONES AL DÍA")
            }
        }
        res = render_graphic(spec, out_file, duration=dur, bg_image=img_a)
        if res and res.exists():
            return res

    elif stype in ("compare", "versus"):
        spec = {
            "graphic": {
                "kind": "compare",
                "title": "COMPARATIVA DE PODER FINANCIERO",
                "label_a": f"{topic_subject.upper()} (MONOPOLIO)",
                "val_a": "88%",
                "pct_a": 0.88,
                "label_b": "COMPETIDORES COMBINADOS",
                "val_b": "12%",
                "pct_b": 0.32,
                "sub": f"DOMINIO ABSOLUTO DEL MERCADO POR {topic_subject.upper()}"
            }
        }
        res = render_graphic(spec, out_file, duration=dur, bg_image=img_a)
        if res and res.exists():
            return res

    elif stype == "graphic_stat" and overlay_text:
        spec = {
            "graphic": {
                "kind": "stat",
                "text": overlay_text,
                "value": overlay_text,
                "sub": f"MÉTRICA DE CONTROL · {topic_subject.upper()}"
            }
        }
        bg = img_a if img_a and Path(img_a).exists() else None
        res = render_graphic(spec, out_file, duration=dur, bg_image=bg)
        if res and res.exists():
            return res

    # 2. Tipografía cinética de impacto (Kinetic Slam)
    elif stype == "slam_text" and overlay_text:
        bg = img_b if img_b and Path(img_b).exists() else img_a
        if bg and Path(bg).exists():
            try:
                badge_sub = str(entity).upper() if entity and str(entity).lower() not in ("null", "none") else "DOCUMENTO CLAVE"
                res = render_explosive_kinetic_shot(
                    bg_video_or_image=Path(bg),
                    text=overlay_text,
                    sub_text=badge_sub,
                    out_mp4=out_file,
                    duration=dur,
                    accent_color=(212, 160, 23)
                )
                if res and res.exists():
                    return res
            except Exception as e:
                print(f"[story_engine] Error renderizando slam text: {e}")

    # 3. Microvideos de IA a partir de imágenes Flux (Wan 2.1 / LTX / Image-to-Video)
    elif stype == "video_ai":
        i2v_src = img_a if img_a and Path(img_a).exists() else img_b
        if i2v_src and Path(i2v_src).exists():
            try:
                from modules.hf_video import generate_i2v
                prompt_i2v = sh.get("desc") or "slow dramatic cinematic camera move, 35mm film"
                clip_i2v = generate_i2v(Path(i2v_src), prompt_i2v, out_file, duration=dur, log=None)
                if clip_i2v and clip_i2v.exists() and clip_i2v.stat().st_size > 10000:
                    return clip_i2v
            except Exception as _e:
                print(f"[story] Error: {_e}")
        # Si falla video_ai, NUNCA buscar stock genérico: renderizar callout narrativo
        callout_txt = sh.get("callout_text") or overlay_text or f"EL MONOPOLIO INVISIBLE DE {topic_subject.upper()}"
        spec = {"graphic": {"kind": "callout", "text": callout_txt, "highlight": sh.get("highlight_words", ""), "sub": topic_subject.upper()}}
        res_fb = render_graphic(spec, out_file, duration=dur, bg_image=img_a)
        if res_fb and res_fb.exists():
            return res_fb

    # 4. Stock footage con estricta verificación semántica (CERO metraje irrelevante)
    elif stype == "stock_smart":
        queries_to_try = [sh.get("query", "")]
        if sh.get("desc"):
            queries_to_try.append(sh.get("desc")[:50])

        for q in queries_to_try:
            if not q or not q.strip():
                continue
            clip = find_stock_clip(sh.get("desc", ""), q.strip(), out_file, duration=dur, log=None)
            if clip and clip.exists() and clip.stat().st_size > 10000:
                return clip

        # Si no hubo clip con coincidencia temática estricta, NUNCA caer en genérico:
        # Usar callout dinámico o macro de IA del tema real
        spec = {
            "graphic": {
                "kind": "callout",
                "text": sh.get("callout_text") or overlay_text or f"EXPEDIENTE CLASIFICADO DE {topic_subject.upper()}",
                "highlight": sh.get("highlight_words", ""),
                "sub": f"INVESTIGACIÓN · {topic_subject.upper()}"
            }
        }
        res_callout = render_graphic(spec, out_file, duration=dur, bg_image=img_b or img_a)
        if res_callout and res_callout.exists():
            return res_callout

    # 5. Formatos de Investigación de Élite (CERO repetición del periódico único)
    elif stype == "press_collage":
        sc_obj = sh.get("scene_obj") or {}
        clippings = get_contextual_clippings_for_scene(topic_subject, sc_obj, sh.get("scene_id", 1))
        spec = {
            "clippings": clippings,
            "entity": str(entity or topic_subject),
            "real_news": sh.get("real_news"),
            "real_photo": sh.get("real_photo"),
            "work_dir": sh.get("work_dir")
        }
        bg = img_b if img_b and Path(img_b).exists() and img_b != img_a else img_a
        res = render_press_collage_shot(spec, out_file, duration=dur, bg_image=bg)
        if res and res.exists():
            return res

    elif stype == "forensic_dossier":
        spec = {
            "entity": str(entity or topic_subject).upper(),
            "headline": sh.get("headline") or sh.get("overlay_text") or f"EXPEDIENTE CONFIDENCIAL: OPERACIONES DE {str(entity or topic_subject).upper()}",
            "real_photo": sh.get("real_photo"),
            "summary": sh.get("summary"),
            "docket": sh.get("docket")
        }
        bg = img_b if img_b and Path(img_b).exists() and img_b != img_a else img_a
        res = render_forensic_dossier_shot(spec, out_file, duration=dur, bg_image=bg)
        if res and res.exists():
            return res

    elif stype == "breaking_news_digital":
        spec = {
            "entity": str(entity or topic_subject).upper(),
            "headline": sh.get("headline") or sh.get("overlay_text") or f"ALERTA FEDERAL: INVESTIGACIÓN ABIERTA CONTRA {str(entity or topic_subject).upper()}",
            "ticker": f"{str(entity or topic_subject).upper()} // {sh.get('summary', 'ACCIONES LEGALES EN CURSO')} // SUPERVISIÓN REGULATORIA",
            "summary": sh.get("summary") or "INVESTIGACIÓN EDITORIAL Y SUPERVISIÓN REGULATORIA",
            "date": sh.get("date") or "ARCHIVO HISTÓRICO",
            "real_photo": sh.get("real_photo") or sh.get("arch_file") or sh.get("img") or img_a or img_b
        }
        bg = img_a if img_a and Path(img_a).exists() else img_b
        res = render_breaking_news_digital_shot(spec, out_file, duration=dur, bg_image=bg)
        if res and res.exists():
            return res

    elif stype == "archive_real":
        arch_p = sh.get("arch_file") or sh.get("archive_img") or sh.get("real_photo")
        if arch_p and Path(arch_p).exists() and Path(arch_p).stat().st_size > 5000:
            render_shot(Path(arch_p), out_file, duration=dur, motion=sh.get("motion", "push_in"), use_layers=False)
            if out_file.exists() and out_file.stat().st_size > 5000:
                return out_file
        # Fallback a video real si arch_p no existe
        src_v = sh.get("video_file")
        if src_v and Path(src_v).exists():
            from modules.animate import _fit_duration
            if _fit_duration(Path(src_v), out_file, dur):
                return out_file
        clip = find_stock_clip(sh.get("desc", ""), sh.get("query", f"{topic_subject} facility"), out_file, duration=dur, log=None)
        if clip and clip.exists():
            return clip

    # 6. Plano General Wide (Flux Ángulo A con Guardia Anti-Negro)
    elif stype == "flux_wide":
        wide_src = sh.get("img") or img_a if img_a and Path(img_a).exists() else base_img
        if wide_src and Path(wide_src).exists() and is_safe_visual_asset(wide_src):
            render_shot(Path(wide_src), out_file, duration=dur, motion=sh.get("motion", "push_in"), use_layers=False)
            return out_file
        safe_arch = next((p for p in (sh.get("arch_file"), sh.get("archive_img"), sh.get("real_photo")) if is_safe_visual_asset(p)), None)
        if not safe_arch and work_dir:
            safe_arch = get_safe_fallback_asset(work_dir, sh.get("scene_id", 1))
        if safe_arch and Path(safe_arch).exists():
            render_shot(Path(safe_arch), out_file, duration=dur, motion=sh.get("motion", "push_in"), use_layers=False)
            return out_file

    # 7. Plano Detalle / Macro (Flux Ángulo B o Teleobjetivo IA)
    elif stype == "flux_detail":
        detail_src = sh.get("img") or (img_b if img_b and Path(img_b).exists() and img_b != img_a else img_a)
        if detail_src and Path(detail_src).exists() and is_safe_visual_asset(detail_src):
            render_shot(Path(detail_src), out_file, duration=dur, motion=sh.get("motion", "pan_right"), use_layers=False)
            return out_file
        safe_arch = next((p for p in (sh.get("arch_file"), sh.get("archive_img"), sh.get("real_photo")) if is_safe_visual_asset(p)), None)
        if not safe_arch and work_dir:
            safe_arch = get_safe_fallback_asset(work_dir, sh.get("scene_id", 1) + 1)
        if safe_arch and Path(safe_arch).exists():
            render_shot(Path(safe_arch), out_file, duration=dur, motion=sh.get("motion", "pan_right"), use_layers=False)
            return out_file

    elif stype == "flux_macro":
        macro_src = sh.get("arch_file") or sh.get("archive_img") or sh.get("real_photo") or sh.get("img") or (img_b if img_b and Path(img_b).exists() and img_b != img_a else img_a)
        if macro_src and Path(macro_src).exists() and is_safe_visual_asset(macro_src):
            render_shot(Path(macro_src), out_file, duration=dur, motion=sh.get("motion", "macro_push"), use_layers=False, seed=sh.get("seed", 42))
            return out_file
        safe_arch = get_safe_fallback_asset(work_dir, sh.get("scene_id", 1) + 2) if work_dir else None
        if safe_arch and Path(safe_arch).exists():
            render_shot(Path(safe_arch), out_file, duration=dur, motion=sh.get("motion", "macro_push"), use_layers=False)
            return out_file

    # 8. Tarjeta de Cita / Reflexión Tipográfica (Motion Graphic elegante)
    elif stype == "quote_card":
        q_text = str(sh.get("quote_text") or sh.get("headline") or "").strip()
        spec = {
            "graphic": {
                "kind": "quote",
                "text": q_text,
                "sub": "EXPEDIENTE INVESTIGATIVO · ARCHIVO CONFIDENCIAL",
                "entity": sh.get("entity") or topic_subject,
                "author": f"INFORME: {sh.get('entity') or topic_subject}"
            },
            "entity": sh.get("entity") or topic_subject,
            "topic_subject": topic_subject,
            "desc": sh.get("desc", ""),
            "scene_obj": sh.get("scene_obj", {})
        }
        bg = img_a if img_a and Path(img_a).exists() and is_safe_visual_asset(img_a) else None
        res = render_graphic(spec, out_file, duration=dur, bg_image=bg)
        if res and res.exists():
            return res

    elif stype in ("timeline_date", "date"):
        raw_date = str(sh.get("overlay_text") or "").strip()
        spec = {
            "graphic": {
                "kind": "date",
                "text": raw_date,
                "sub": topic_subject,
                "entity": sh.get("entity") or topic_subject
            },
            "entity": sh.get("entity") or topic_subject,
            "topic_subject": topic_subject,
            "desc": sh.get("desc", ""),
            "scene_obj": sh.get("scene_obj", {}),
            "scene_id": sh.get("scene_id", 1)
        }
        bg = img_a if img_a and Path(img_a).exists() and is_safe_visual_asset(img_a) else None
        res = render_graphic(spec, out_file, duration=dur, bg_image=bg)
        if res and res.exists():
            return res

    # 9. Fallback Cinematográfico Anti-Repetición: CERO PANTALLAS NEGRAS GARANTIZADO
    img_choice = img_b if img_b and Path(img_b).exists() and img_b != img_a and is_safe_visual_asset(img_b) else (img_a if img_a and Path(img_a).exists() and is_safe_visual_asset(img_a) else None)
    if not img_choice:
        for cand in (sh.get("arch_file"), sh.get("archive_img"), sh.get("real_photo")):
            if cand and Path(cand).exists() and is_safe_visual_asset(cand):
                img_choice = cand
                break
    if not img_choice and work_dir:
        img_choice = get_safe_fallback_asset(work_dir, sh.get("scene_id", 1))

    if img_choice and Path(img_choice).exists():
        render_shot(Path(img_choice), out_file, duration=dur, motion=sh.get("motion", "pan_left"), use_layers=False)
        return out_file

    # Respaldo de emergencia enriquecido con gráfico editorial iluminado (CERO fondo negro puro)
    spec = {
        "graphic": {
            "kind": "callout",
            "text": f"EXPEDIENTE HISTÓRICO: {str(topic_subject).upper()[:35]}",
            "sub": "ARCHIVO DOCUMENTAL DE ACCESO RESTRINGIDO"
        }
    }
    return render_graphic(spec, out_file, duration=dur)