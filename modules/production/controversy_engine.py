"""Motor de Controversias y Sombras (Controversy & Shadows Engine).

Especializado en los Actos III y IV (Demandas, Escándalos, Secretos y Crisis):
- Recortes de periódicos de época y titulares de prensa con subrayado dinámico.
- Expedientes confidenciales y fotografías de tribunales / auditorías.
- Multi-ángulo de alta tensión: Plano General y Plano Detalle IA, Archivo real y Slam Text.
- Pacing acelerado de investigación (cortes de 2.5s a 3.2s).
"""

import os
import subprocess
from pathlib import Path
from modules.graphics_pack import render_graphic
from modules.cinematic import render_shot
from modules.broll_smart import find_stock_clip, find_archive_image, find_entity_visual
from modules.production.vfx_engine import render_explosive_kinetic_shot
from modules.production.press_collage_engine import (
    render_press_collage_shot,
    render_video_split_collage,
    render_forensic_dossier_shot,
    render_breaking_news_digital_shot,
    get_contextual_clippings_for_scene
)
from modules.visual_fallback import is_safe_visual_asset, get_safe_fallback_asset
from modules.production.story_engine import (
    _extract_magnates_callout_data,
    _extract_magnates_financial_data,
    _extract_magnates_network_nodes
)

ROOT = Path(__file__).resolve().parents[2]
W, H = 1920, 1080
FPS = 24

_USED_CONTROV_HEROES = set()
_USED_CONTROV_DOCS = set()

def reset_controversy_engine_state():
    """Reinicia el registro de clips de controversia para una nueva producción."""
    global _USED_CONTROV_HEROES, _USED_CONTROV_DOCS
    _USED_CONTROV_HEROES.clear()
    _USED_CONTROV_DOCS.clear()


def build_controversy_sequence(scenes: list[dict],
                               image_paths: list[Path],
                               work_dir: Path,
                               topic_title: str = "",
                               asset_pool: dict = None,
                               log_callback=print) -> list[dict]:
    """Genera la secuencia multi-ángulo para el bloque de controversias, demandas y escándalos."""
    n_epilogue = 3 if len(scenes) >= 22 else 2
    epilogue_ids = {sc.get("id", idx+1) for idx, sc in enumerate(scenes[-n_epilogue:])}
    controversy_scenes = [sc for sc in scenes if sc.get("id", 1) not in epilogue_ids and sc.get("id", 1) > 4 and (sc.get("act", 1) == 3 or sc.get("id", 1) > 12)]
    if not controversy_scenes:
        mid_idx = 4 + int((len(scenes) - 4 - n_epilogue) * 0.55)
        controversy_scenes = [sc for sc in scenes[mid_idx:] if sc.get("id", 1) not in epilogue_ids]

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

    # Rotación periódica de evidencias documentales forenses
    evidence_cycle_idx = 0
    controv_evidence_formats = [
        "magnates_callout",
        "forensic_dossier",
        "money_counter",
        "press_collage",
        "network_tree",
        "compare",
        "breaking_news_digital",
        "newspaper_headline",
        "slam_text"
    ]

    topic_subject = topic_title.split(":")[0].strip() if ":" in topic_title else topic_title.strip()

    controv_evidence_formats = [
        "forensic_dossier",
        "press_collage",
        "breaking_news_digital",
        "newspaper_headline",
        "money_counter",
        "court_archive",
        "network_tree",
        "magnates_callout",
        "slam_text"
    ]
    controv_rot_idx = 0

    for sc_idx, sc in enumerate(controversy_scenes):
        sc_id = sc.get("id", 1)
        sc_text = str(sc.get("narration_es") or sc.get("narration") or sc.get("narration_cue") or sc.get("text") or "").strip()
        words_count = len(sc_text.split()) if sc_text else 0
        sc_dur = float(sc.get("duration", 0.0)) or (max(14.0, min(65.0, words_count / 2.3)) if words_count else 30.0)

        vis_desc = sc.get("visual_description", "")
        text_overlay = sc.get("text_overlay")
        entity = sc.get("archive_entity") or topic_subject
        entity_type = sc.get("entity_type", "company")
        broll_queries = sc.get("broll_queries", [])

        # Extraer datos de la narración para gráficos de investigación
        callout_txt, hl_words = _extract_magnates_callout_data(sc_text, topic_subject)
        fin_data = _extract_magnates_financial_data(sc_text, text_overlay, topic_subject)
        net_nodes = _extract_magnates_network_nodes(sc_text, topic_subject, work_dir=work_dir)

        img_a = img_dir / f"scene_{sc_id:03d}_a.jpg"
        if not img_a.exists():
            img_a = img_dir / f"scene_{sc_id:03d}.jpg"
        img_b = img_dir / f"scene_{sc_id:03d}_b.jpg"
        if not img_b.exists():
            img_b = img_a
        from modules.production.variants import scene_variants as _sv, pick_pair as _pp
        _variants = _sv(img_dir, sc_id)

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

        # RITMO MAGNATESMEDIA / COLDFUSION DE INVESTIGACIÓN: Cadencia rápida de alta tensión (~3.5s promedio)
        target_shot_dur = 3.2
        n_needed_shots = max(4, min(13, int(round(sc_dur / target_shot_dur))))

        # =====================================================================
        # PLAN VISUAL DE ALTA TENSIÓN: 90% VIDEO REAL Y 10% EVIDENCIA FORENSE
        # =====================================================================
        scene_visual_plan = []
        used_assets_in_scene = set()

        def _get_vid_shot(desc_str="investigation"):
            if not available_vids:
                return None
            v_item = available_vids.pop(0)
            if isinstance(v_item, dict):
                vf = v_item["video_file"]
                off = v_item.get("start_offset", 0.0)
                d_str = v_item.get("desc", desc_str)
            else:
                vf = v_item
                off = 0.0
                d_str = desc_str
            used_assets_in_scene.add(f"{vf}_{off}")
            return {
                "type": "real_video",
                "video_file": vf,
                "start_offset": off,
                "desc": d_str
            }

        # 1. Apertura de la Escena — SIEMPRE VIDEO REAL (100% de las veces)
        if has_doc_clip:
            scene_visual_plan.append({
                "type": "doc_archive_clip",
                "video_file": doc_clip_path
            })
        elif available_vids:
            v_sh = _get_vid_shot(vis_desc[:120] if vis_desc else f"{topic_subject} investigation")
            if v_sh:
                scene_visual_plan.append(v_sh)
            else:
                scene_visual_plan.append({"type": "flux_wide", "img": img_a, "motion": "push_in"})
        else:
            used_assets_in_scene.add(str(img_a))
            scene_visual_plan.append({
                "type": "flux_wide",
                "img": img_a,
                "motion": "push_in"
            })

        # 2. EVIDENCIA FORENSE (Solo 1 de cada 3 escenas) O VIDEO REAL DE INVESTIGACIÓN
        candidate_ev = controv_evidence_formats[controv_rot_idx % len(controv_evidence_formats)]
        controv_rot_idx += 1

        real_news_item = None
        if asset_pool and asset_pool.get("news"):
            news_list = asset_pool["news"]
            real_news_item = news_list[(sc_id - 1) % len(news_list)]

        ev_title = real_news_item.get("headline") if real_news_item else (
            str(text_overlay) if (text_overlay and str(text_overlay).lower() not in ("null", "none"))
            else f"EXPEDIENTE CLASIFICADO: {str(entity or topic_subject).upper()}"
        )
        ev_real_photo = available_photos.pop(0) if available_photos else None
        bg_evidence = img_b if (img_b and str(img_b) not in used_assets_in_scene and img_b != img_a) else img_a

        if sc_idx % 3 == 1:
            scene_visual_plan.append({
                "type": candidate_ev,
                "headline": ev_title,
                "overlay_text": ev_title,
                "callout_text": callout_txt,
                "highlight_words": hl_words,
                "money_data": fin_data,
                "network_nodes": net_nodes,
                "entity": entity,
                "scene_obj": sc,
                "img": bg_evidence,
                "real_photo": ev_real_photo,
                "real_news": asset_pool.get("news") if asset_pool else None,
                "work_dir": work_dir,
                "summary": real_news_item.get("summary") if real_news_item else None,
                "docket": real_news_item.get("docket") if real_news_item else None
            })
        elif available_vids:
            v_sh2 = _get_vid_shot(f"{topic_subject} courtroom and crisis")
            if v_sh2:
                scene_visual_plan.append(v_sh2)
        elif available_photos:
            archive_cand = available_photos.pop(0)
            scene_visual_plan.append({"type": "archive_real", "arch_file": archive_cand, "entity": entity, "motion": "push_in"})

        # 3. SIEMPRE VIDEO REAL DE ACCIÓN / IMPACTO AMBIENTAL O JUDICIAL
        if available_vids:
            v_sh3 = _get_vid_shot(f"{topic_subject} environmental and legal evidence")
            if v_sh3:
                scene_visual_plan.append(v_sh3)
        elif available_photos:
            archive_cand = available_photos.pop(0)
            scene_visual_plan.append({"type": "archive_real", "arch_file": archive_cand, "entity": entity, "motion": "pan_right"})

        # 4. VIDEO REAL O CLÍMAX REGULATORIO
        if available_vids:
            v_sh4 = _get_vid_shot(f"{topic_subject} corporate operations and conflict")
            if v_sh4:
                scene_visual_plan.append(v_sh4)
        else:
            scene_visual_plan.append({
                "type": "slam_text",
                "overlay_text": str(text_overlay or f"SUPERVISIÓN REGULATORIA · {topic_subject.upper()}"),
                "entity": entity,
                "img": img_a
            })

        # 5. Cobertura adicional multicapa sin truncar antes de n_needed_shots
        extra_motions = ["macro_push", "pan_left", "pull_out", "pan_right", "tilt_up", "push_in"]
        extra_iter = 0
        while len(scene_visual_plan) < n_needed_shots and extra_iter < 12:
            extra_iter += 1
            if available_vids:
                v_cov = _get_vid_shot(f"{topic_subject} investigation dynamic")
                if v_cov:
                    scene_visual_plan.append(v_cov)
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
            alt_img = img_b if (len(scene_visual_plan) % 2 == 1 and img_b) else img_a
            alt_type = "flux_detail" if (len(scene_visual_plan) % 2 == 1) else "flux_wide"
            scene_visual_plan.append({
                "type": alt_type,
                "img": alt_img,
                "motion": extra_motions[len(scene_visual_plan) % len(extra_motions)]
            })

        # CADENCIA DE TENSIÓN FORENSE (alternancia de cortes rápidos 2.5s y planos de evidencia 4.2s)
        cadence_weights = [0.72, 1.15, 0.68, 1.20, 0.82, 1.10, 0.75, 1.18, 0.80, 1.12]
        n_shots_scene = max(1, len(scene_visual_plan))
        raw_weights = [cadence_weights[i % len(cadence_weights)] for i in range(n_shots_scene)]
        weight_sum = sum(raw_weights) or 1.0
        shot_durations = [max(2.3, round(sc_dur * (w / weight_sum), 2)) for w in raw_weights]
        if len(shot_durations) > 1:
            diff_sc = round(sc_dur - sum(shot_durations[:-1]), 2)
            if diff_sc >= 2.0:
                shot_durations[-1] = diff_sc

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
                "headline": sp.get("headline", str(text_overlay or "")),
                "overlay_text": sp.get("overlay_text", str(text_overlay or "")),
                "callout_text": sp.get("callout_text", callout_txt),
                "highlight_words": sp.get("highlight_words", hl_words),
                "money_data": sp.get("money_data", fin_data),
                "network_nodes": sp.get("network_nodes", net_nodes),
                "entity": entity,
                "entity_type": entity_type,
                "desc": vis_desc[:120],
                "query": sp.get("query", f"{entity} investigation"),
                "img": sp.get("img", _pp(_variants, s_idx, img_a, img_b)[0]),
                "img_a": _pp(_variants, s_idx, img_a, img_b)[0],
                "img_b": _pp(_variants, s_idx, img_a, img_b)[1],
                "arch_file": sp.get("arch_file"),
                "video_file": sp.get("video_file"),
                "scene_obj": sp.get("scene_obj", sc),
                "duration": round(this_dur, 2),
                "start": round(start, 2),
                "end": round(end, 2),
                "motion": sp.get("motion", default_motions[(sc_idx + s_idx) % len(default_motions)])
            })
            shots.append(shot_item)
            current_time = end

    if log_callback:
        log_callback(f"⚖️ [Controversy Engine]: {len(shots)} cortes estructurados con cadencia de alta tensión y evidencia continua.")

    return shots


def render_controversy_shot(sh: dict, out_file: Path, work_dir: Path, force_rebuild: bool = False) -> Path | None:
    """Renderiza un plano del bloque de controversias."""
    if not force_rebuild and out_file.exists() and out_file.stat().st_size > 5000:
        return out_file

    stype = sh.get("type")
    dur = sh.get("duration", 4.5)
    img_a = sh.get("img_a") or sh.get("img")
    img_b = sh.get("img_b") or img_a
    base_img = sh.get("img") or img_a
    entity = sh.get("entity")
    entity_type = sh.get("entity_type", "company")
    topic_subject = sh.get("topic_subject") or entity or ""
    headline = sh.get("headline", "")

    sc_id = sh.get("scene_id", 0)

    # 0a. Prioridad 1: Clip Documental Real Pre-Descargado (yt-dlp) - Verificado Semánticamente
    doc_clip = work_dir / "clips" / f"doc_archive_{sc_id:03d}.mp4"
    from modules.historical_archive import _verify_documentary_visual_asset
    if (
        doc_clip.exists()
        and doc_clip.stat().st_size > 10000
        and sc_id not in _USED_CONTROV_DOCS
        and _verify_documentary_visual_asset(doc_clip, topic_subject or "Investigación", headline)
    ):
        try:
            from modules.animate import _fit_duration
            if _fit_duration(doc_clip, out_file, dur):
                _USED_CONTROV_DOCS.add(sc_id)
                return out_file
        except Exception as _e:
            print(f"[controversy] Error: {_e}")

    # 0b. Prioridad Máxima: Clip de Runway Héroe ESTRICTAMENTE EXCLUSIVO para flux_wide (1 sola vez por escena)
    if stype == "flux_wide" and sc_id not in _USED_CONTROV_HEROES:
        hero_clip = work_dir / "clips" / f"runway_hero_{sc_id:03d}.mp4"
        if hero_clip.exists() and hero_clip.stat().st_size > 10000:
            try:
                from modules.animate import _fit_duration
                if _fit_duration(hero_clip, out_file, dur):
                    _USED_CONTROV_HEROES.add(sc_id)
                    return out_file
            except Exception as _e:
                print(f"[controversy] Error: {_e}")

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
                print(f"[controversy] Error: {_e}")
        clip_stk = find_stock_clip(sh.get("desc", ""), sh.get("query", f"{entity} investigation controversy"), out_file, duration=dur, log=None)
        if clip_stk and clip_stk.exists():
            return clip_stk

    # 1. Gráficos de historia e investigación estilo MagnatesMedia
    if stype in ("character_card", "person"):
        arch_portrait = sh.get("arch_file")
        p_path = str(arch_portrait) if arch_portrait and Path(arch_portrait).exists() and Path(arch_portrait).stat().st_size > 5000 else (str(img_a) if img_a and Path(img_a).exists() else None)

        from modules.topic_profiler import get_or_create_topic_profile
        profile = get_or_create_topic_profile(str(entity), work_dir=work_dir)

        ent_name = profile.entity.upper() if profile and profile.entity else str(entity).upper()
        sector_name = profile.sector.upper() if profile and profile.sector else "PODER CORPORATIVO"

        # Nombre de la persona o figura clave
        p_name = str(sh.get("name") or "").strip()
        if not p_name or p_name.upper() in (ent_name, "LIDERAZGO", "EMPRESA", "INVESTIGACIÓN"):
            if profile and profile.key_figures:
                p_name = profile.key_figures[0]
            else:
                p_name = ent_name

        p_role = str(sh.get("role") or "").strip()
        if not p_role or p_role.upper() in ("EXPEDIENTE JUDICIAL Y DEMANDAS", "LIDERAZGO BAJO INVESTIGACIÓN"):
            if any(w in p_name.lower() for w in ("fundador", "founder")):
                p_role = "FUNDADOR & IMPUTADO PRINCIPAL"
            elif any(w in p_name.lower() for w in ("ceo", "director")):
                p_role = "DIRECTOR EJECUTIVO (CEO)"
            else:
                p_role = "ALTA DIRECCIÓN BAJO INVESTIGACIÓN"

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
            meta_lines.append(f"HITO JUDICIAL: {milestone_txt}")
        else:
            meta_lines.append("EXPEDIENTE: LITIGIO Y SANCIONES")

        meta_lines.append("ESTATUS: INVESTIGACIÓN REGULATORIA OFICIAL")

        spec = {
            "graphic": {
                "kind": "character_card",
                "name": p_name.upper(),
                "role": p_role.upper(),
                "sub": ent_name,
                "badge": f"CASO #{sh.get('scene_id', 1):02d} · CONFIDENCIAL",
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
                "text": sh.get("callout_text") or headline or f"DEMANDAS Y CRISIS EN TORNO A {str(entity).upper()}",
                "highlight": sh.get("highlight_words") or "",
                "sub": f"EXPEDIENTE FORENSE · {str(entity).upper()}"
            }
        }
        res = render_graphic(spec, out_file, duration=dur, bg_image=img_a)
        if res and res.exists():
            return res

    elif stype in ("network_tree", "hierarchy"):
        from modules.production.story_engine import _extract_magnates_network_nodes
        from modules.topic_profiler import get_or_create_topic_profile
        profile = get_or_create_topic_profile(str(entity), work_dir=work_dir)
        nodes = sh.get("network_nodes") or _extract_magnates_network_nodes(sh.get("desc", ""), str(entity), work_dir=work_dir)

        ent_display = profile.entity.upper() if profile and profile.entity else str(entity).upper()
        sector_display = profile.sector.upper() if profile and profile.sector else "RED DE INFLUENCIA"

        spec = {
            "graphic": {
                "kind": "network_tree",
                "entity": f"EXPEDIENTE DE PODER · {ent_display}",
                "sub": f"ESTRUCTURA DE DOMINIO · {sector_display}",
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
                "label": "MULTAS Y VOLUMEN BAJO SOSPECHA",
                "sub": "SANCIÓN HISTÓRICA POR PRÁCTICAS MONOPÓLICAS",
                "daily": "+$485 MILLONES AL DÍA"
            }
        }
        res = render_graphic(spec, out_file, duration=dur, bg_image=img_a)
        if res and res.exists():
            return res

    elif stype in ("compare", "versus"):
        spec = {
            "graphic": {
                "kind": "compare",
                "title": "DESPROPORCIÓN Y CONTROL DE MERCADO",
                "label_a": f"{str(entity).upper()} (IMPERIO)",
                "val_a": "88%",
                "pct_a": 0.88,
                "label_b": "MERCADO RESTANTE",
                "val_b": "12%",
                "pct_b": 0.32,
                "sub": "MONOPOLIO INASALTABLE Y BARRERA DE ENTRADA"
            }
        }
        res = render_graphic(spec, out_file, duration=dur, bg_image=img_a)
        if res and res.exists():
            return res

    # 1b. Muro de Prensa Real, Expediente Forense o Alerta Digital (CERO periódico único)
    elif stype in ("press_collage", "newspaper_headline"):
        sc_obj = sh.get("scene_obj") or {}
        clippings = get_contextual_clippings_for_scene(str(entity or "INVESTIGACIÓN"), sc_obj, sh.get("scene_id", 1))
        spec = {
            "clippings": clippings,
            "entity": str(entity or "INVESTIGACIÓN"),
            "real_news": sh.get("real_news"),
            "real_photo": sh.get("real_photo"),
            "work_dir": sh.get("work_dir")
        }
        bg = img_a if img_a and Path(img_a).exists() else None
        res = render_press_collage_shot(spec, out_file, duration=dur, bg_image=bg)
        if res and res.exists():
            return res

    elif stype == "forensic_dossier":
        spec = {
            "entity": str(entity or "CASO JUDICIAL").upper(),
            "headline": headline or f"EXPEDIENTE CLASIFICADO: {str(entity or 'CASO CONFIDENCIAL').upper()}",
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
            "entity": str(entity or "INVESTIGACIÓN").upper(),
            "headline": headline or f"ALERTA FEDERAL: DEMANDAS Y PROCEDIMIENTO JUDICIAL CONTRA {str(entity or 'EMPRESA').upper()}",
            "ticker": f"{str(entity or 'CASO').upper()} // {sh.get('summary', 'EXPEDIENTE JUDICIAL EN CURSO')} // AUDITORÍAS EN PROCESO",
            "summary": sh.get("summary") or "SUBASTA JUDICIAL Y ADQUISICIÓN DE ACTIVOS",
            "date": sh.get("date") or "ARCHIVO HISTÓRICO",
            "real_photo": sh.get("real_photo") or sh.get("arch_file") or sh.get("img") or img_a or img_b
        }
        bg = img_a if img_a and Path(img_a).exists() else img_b
        res = render_breaking_news_digital_shot(spec, out_file, duration=dur, bg_image=bg)
        if res and res.exists():
            return res

    # 2. Tipografía cinética Slam con la cifra del escándalo
    elif stype == "slam_text" and headline:
        bg = img_b if img_b and Path(img_b).exists() else img_a
        if bg and Path(bg).exists():
            try:
                sub_badge = f"CASO: {str(entity).upper()}" if entity and str(entity).lower() not in ("null", "none") else "EXPEDIENTE OFICIAL"
                res = render_explosive_kinetic_shot(
                    bg_video_or_image=Path(bg),
                    text=headline,
                    sub_text=sub_badge,
                    out_mp4=out_file,
                    duration=dur,
                    accent_color=(220, 60, 50)  # Rojo dramático de alerta
                )
                if res and res.exists():
                    return res
            except Exception as e:
                print(f"[controversy_engine] Error en slam text: {e}")

    # 3. Microvideos de IA para momentos de crisis y tensión (Image-to-Video)
    elif stype == "video_ai":
        i2v_src = img_b if img_b and Path(img_b).exists() else img_a
        if i2v_src and Path(i2v_src).exists():
            try:
                from modules.hf_video import generate_i2v
                prompt_i2v = f"Dramatic documentary shot, {sh.get('desc', 'confidential investigation')}, moody dark shadows, 35mm film"
                clip_i2v = generate_i2v(Path(i2v_src), prompt_i2v, out_file, duration=dur, log=None)
                if clip_i2v and clip_i2v.exists() and clip_i2v.stat().st_size > 10000:
                    return clip_i2v
            except Exception as _e:
                print(f"[controversy] Error: {_e}")
        # Fallback de video_ai: renderizar callout narrativo
        spec = {"graphic": {"kind": "callout", "text": headline or f"DEMANDAS CONTRA {str(entity).upper()}", "highlight": sh.get("highlight_words", ""), "sub": "INVESTIGACIÓN JUDICIAL"}}
        res_fb = render_graphic(spec, out_file, duration=dur, bg_image=img_a)
        if res_fb and res_fb.exists():
            return res_fb

    # 4. Videos de Stock HD contextualmente relevantes (CERO REPETICIÓN O METRAJE DESCONECTADO)
    if stype in ("court_stock", "stock_smart", "video_ai"):
        stock_queries = [
            sh.get("query", ""),
            sh.get("desc", "")[:60] if sh.get("desc") else ""
        ]
        for sq in stock_queries:
            if not sq or not sq.strip():
                continue
            clip_res = find_stock_clip(sh.get("desc", ""), sq.strip(), out_file, duration=dur, log=None)
            if clip_res and clip_res.exists() and clip_res.stat().st_size > 10000:
                return clip_res

        # Si no hubo clip temático real, NUNCA usar stock genérico: renderizar callout o expediente forense
        spec = {
            "graphic": {
                "kind": "callout",
                "text": sh.get("callout_text") or headline or f"EXPEDIENTE CLASIFICADO DE {str(entity).upper()}",
                "highlight": sh.get("highlight_words", ""),
                "sub": f"AUDITORÍA FEDERAL · {str(entity).upper()}"
            }
        }
        res_call = render_graphic(spec, out_file, duration=dur, bg_image=img_b or img_a)
        if res_call and res_call.exists():
            return res_call

    # 5. Fotografía Real de Archivo (Tribunales, Directivos o Sede)
    if stype in ("archive_real", "court_archive"):
        arch_p = sh.get("arch_file") or sh.get("archive_img") or sh.get("real_photo")
        if arch_p and Path(arch_p).exists() and Path(arch_p).stat().st_size > 5000:
            render_shot(Path(arch_p), out_file, duration=dur, motion=sh.get("motion", "push_in"), use_layers=True)
            if out_file.exists() and out_file.stat().st_size > 5000:
                return out_file
        # Fallback a video real si arch_p no existe
        src_v = sh.get("video_file")
        if src_v and Path(src_v).exists():
            from modules.animate import _fit_duration
            if _fit_duration(Path(src_v), out_file, dur):
                return out_file
        render_shot(Path(sh.get("img") or img_a), out_file, duration=dur, motion="macro_push", use_layers=False)
        return out_file

    # 6. Plano General Wide (Flux Ángulo A con Guardia Anti-Negro)
    elif stype == "flux_wide":
        wide_src = sh.get("img") or img_a if img_a and Path(img_a).exists() else base_img
        if wide_src and Path(wide_src).exists() and is_safe_visual_asset(wide_src):
            render_shot(Path(wide_src), out_file, duration=dur, motion=sh.get("motion", "push_in"), use_layers=True)
            return out_file
        # Rescate con foto real de archivo segura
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
            render_shot(Path(detail_src), out_file, duration=dur, motion=sh.get("motion", "pan_right"), use_layers=True)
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
            render_shot(Path(macro_src), out_file, duration=dur, motion=sh.get("motion", "macro_push"), use_layers=False)
            return out_file
        safe_arch = get_safe_fallback_asset(work_dir, sh.get("scene_id", 1) + 2) if work_dir else None
        if safe_arch and Path(safe_arch).exists():
            render_shot(Path(safe_arch), out_file, duration=dur, motion=sh.get("motion", "macro_push"), use_layers=False)
            return out_file

    # 8. Tarjeta de Cita de Controversia (Quote Card)
    elif stype == "quote_card":
        spec = {
            "graphic": {
                "kind": "quote",
                "text": sh.get("quote_text") or sh.get("headline", "EL VEREDICTO DE LA HISTORIA"),
                "sub": "EXPEDIENTE CONFIDENCIAL",
                "entity": entity or topic_subject
            },
            "entity": entity or topic_subject,
            "topic_subject": topic_subject,
            "desc": sh.get("desc", ""),
            "scene_obj": sh.get("scene_obj", {})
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
            "text": f"EXPEDIENTE FORENSE: {str(entity or 'CASO CONFIDENCIAL').upper()[:35]}",
            "sub": "AUDITORÍA JUDICIAL Y PRUEBAS DOCUMENTALES"
        }
    }
    return render_graphic(spec, out_file, duration=dur)
