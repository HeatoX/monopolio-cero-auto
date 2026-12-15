"""Dirección narrativa audiovisual determinista para MONOPOLIO CERO.

Convierte segmentos de guion en planes de montaje explicables. No requiere API externa;
puede usarse como capa de planificación antes de renderizar. Las puntuaciones son heurísticas,
no una garantía de calidad ni una evaluación factual de imágenes.
"""
from __future__ import annotations
import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List

EMOTION_LEXICON = {
    "mystery": ("nadie sabía", "en secreto", "oculto", "misterio", "desaparec", "la pregunta", "nadie imaginaba", "secreto"),
    "discovery": ("descubr", "revel", "document", "la prueba", "por primera vez", "resultó que", "evidencia", "salió a la luz"),
    "conflict": ("batalla", "conflicto", "denunci", "acus", "demanda", "enfrent", "prohib", "juicio", "investigación judicial"),
    "rise": ("creci", "conquist", "domin", "expansión", "fortuna", "ascenso", "récord", "multiplic", "se convirtió en líder"),
    "loss": ("colaps", "quiebra", "perdi", "crisis", "desastre", "murió", "desplom", "bancarrota", "cayó"),
    "reflection": ("hoy", "consecuencia", "significa", "lección", "en la actualidad", "por eso", "aprend", "el legado"),
}

EMOTION_PROFILES = {
    "mystery": {"shot_min": 3.0, "shot_max": 6.5, "movement": "slow_push_or_locked", "transition": "clean_cut_or_short_dissolve", "music": "low_tension_sparse", "text_density": "low"},
    "discovery": {"shot_min": 2.0, "shot_max": 4.5, "movement": "detail_reveal", "transition": "motivated_cut", "music": "build_then_space", "text_density": "selective_emphasis"},
    "conflict": {"shot_min": 1.8, "shot_max": 4.0, "movement": "alternating_scale_controlled_handheld", "transition": "hard_cut_on_beat", "music": "rhythmic_tension", "text_density": "medium"},
    "rise": {"shot_min": 2.5, "shot_max": 5.0, "movement": "progressive_widen_or_tracking", "transition": "match_cut", "music": "forward_momentum", "text_density": "selective_stats"},
    "loss": {"shot_min": 2.5, "shot_max": 6.0, "movement": "slow_pullback_or_static", "transition": "hard_cut_then_breath", "music": "drop_then_sparse", "text_density": "low"},
    "reflection": {"shot_min": 4.0, "shot_max": 8.0, "movement": "slow_stable", "transition": "dissolve_if_time_shift", "music": "resolve_and_decompress", "text_density": "minimal"},
    "neutral": {"shot_min": 2.5, "shot_max": 5.5, "movement": "alternate_wide_medium_detail", "transition": "clean_cut", "music": "supporting_bed", "text_density": "low"},
}


def _normalize(text: str) -> str:
    import unicodedata
    folded = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(ch for ch in folded if not unicodedata.combining(ch)).lower()


def classify_emotion(text: str) -> str:
    """Clasificación heurística y explicable; no se presenta como comprensión profunda."""
    low = re.sub(r"\s+", " ", _normalize(text)).strip()
    scores = {emotion: sum(1 for phrase in phrases if _normalize(phrase) in low) for emotion, phrases in EMOTION_LEXICON.items()}
    # En empates se elige una clase de mayor intención dramática, pero solo si existe señal léxica.
    priority = {"discovery": 6, "conflict": 5, "loss": 4, "mystery": 3, "rise": 2, "reflection": 1}
    best = max(scores, key=lambda emotion: (scores[emotion], priority.get(emotion, 0))) if scores else "neutral"
    return best if scores.get(best, 0) > 0 else "neutral"


def plan_scene(text: str, start: float = 0.0, end: float | None = None, assets: Iterable[Dict[str, Any]] | None = None) -> Dict[str, Any]:
    """Produce plan editorial y controles verificables para un segmento de narración."""
    text = (text or "").strip()
    words = re.findall(r"\b[\wáéíóúüñÁÉÍÓÚÜÑ'-]+\b", text)
    duration = max(0.5, float(end) - float(start)) if end is not None else max(2.0, len(words) / 2.6)
    emotion = classify_emotion(text)
    profile = dict(EMOTION_PROFILES[emotion])
    # Una frase larga no debe convertirse automáticamente en un único plano.
    target_shot = (profile["shot_min"] + profile["shot_max"]) / 2
    shot_count = max(1, min(12, int(round(duration / target_shot))))
    asset_list = list(assets or [])
    asset_ids = [str(a.get("path") or a.get("id") or "") for a in asset_list]
    asset_ids = [x for x in asset_ids if x]
    duplicate_assets = sorted({x for x in asset_ids if asset_ids.count(x) > 1})
    verified_assets = [a for a in asset_list if a.get("relevance_verified") is True or float(a.get("relevance_score", 0.0) or 0.0) >= 0.60]
    checks = {
        "asset_relevance_review_required": not bool(verified_assets),
        "source_and_license_required": True,
        "historical_identity_verification_required": any(w in text.lower() for w in ("en 19", "en 18", "presidente", "fundador", "documento", "tribunal")),
        "subtitle_safe_area_check": True,
        "audio_sync_check": True,
        "duplicate_assets_detected": duplicate_assets,
    }
    return {
        "schema_version": 1,
        "start": round(float(start), 3),
        "end": round(float(start) + duration, 3),
        "narration": text,
        "narrative_emotion": emotion,
        "narrative_purpose": "reveal" if emotion == "discovery" else ("tension" if emotion in ("mystery", "conflict") else "explain"),
        "estimated_word_count": len(words),
        "target_shot_count": shot_count,
        "target_shot_duration_sec": round(duration / shot_count, 2),
        "visual_direction": profile,
        "asset_candidates": asset_list,
        "quality_gates": checks,
        "requires_human_review": bool(duplicate_assets) or not bool(verified_assets),
        "notes": ["Los perfiles son sugerencias editoriales; priorizar sentido, claridad y evidencia sobre reglas rígidas.",
                  "No presentar recreaciones generadas como metraje histórico auténtico."],
    }


def build_edit_plan(segments: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Planifica segmentos con timestamps y resume alertas sin declarar aprobado el render."""
    scenes = []
    cursor = 0.0
    for seg in segments:
        start = float(seg.get("start", cursor))
        end = seg.get("end")
        scene = plan_scene(str(seg.get("text", "")), start, float(end) if end is not None else None, seg.get("assets", []))
        scenes.append(scene)
        cursor = scene["end"]
    review_count = sum(1 for s in scenes if s["requires_human_review"])
    return {"schema_version": 1, "scene_count": len(scenes), "duration_sec": round(cursor, 3),
            "review_required_count": review_count, "publication_ready": False,
            "reason": "La planificación no sustituye la revisión del render final, las licencias ni la verificación factual.",
            "scenes": scenes}



_PREFERRED_SHOT_DURATION = {
    "mystery": 5.7,
    "discovery": 4.2,
    "conflict": 3.9,
    "rise": 4.6,
    "loss": 5.4,
    "reflection": 6.0,
    "neutral": 5.0,
}


def rebalance_shot_durations(shots: List[Dict[str, Any]], fixed_shot_indices: set[int] | None = None,
                             min_seconds: float = 3.8, max_seconds: float = 6.5) -> Dict[str, Any]:
    """Redistribuye la duración de planos adaptables por emoción sin cambiar el tiempo total.

    Mantiene inalterados los planos marcados como fijos (por ejemplo, el cold open y title cards).
    Usa una búsqueda de escala acotada para respetar mínimos/máximos y corrige el redondeo al final.
    """
    fixed = fixed_shot_indices or set()
    adaptable = [i for i, shot in enumerate(shots) if i not in fixed]
    before_total = sum(max(0.0, float(s.get("duration", 0.0) or 0.0)) for s in shots)
    if not adaptable:
        return {"changed": False, "total_before": round(before_total, 3), "total_after": round(before_total, 3), "adjusted_count": 0}

    durations = [max(0.0, float(shots[i].get("duration", 0.0) or 0.0)) for i in adaptable]
    target = sum(durations)
    if target <= 0 or target < len(adaptable) * min_seconds - 0.01 or target > len(adaptable) * max_seconds + 0.01:
        return {"changed": False, "total_before": round(before_total, 3), "total_after": round(before_total, 3), "adjusted_count": 0, "reason": "La duración total actual no cabe en los límites configurados; se conserva el timing original."}

    preferences = []
    for i in adaptable:
        emotion = str(shots[i].get("narrative_emotion", "neutral"))
        preferences.append(min(max_seconds, max(min_seconds, _PREFERRED_SHOT_DURATION.get(emotion, 5.0))))

    low, high = 0.0, max(10.0, max_seconds / max(0.01, min(preferences)))
    for _ in range(70):
        scale = (low + high) / 2.0
        current = sum(min(max_seconds, max(min_seconds, pref * scale)) for pref in preferences)
        if current < target:
            low = scale
        else:
            high = scale
    scale = (low + high) / 2.0
    allocations = [round(min(max_seconds, max(min_seconds, pref * scale)), 2) for pref in preferences]

    # Corregir el residuo de redondeo sin cruzar los límites.
    residual = round(target - sum(allocations), 2)
    for pos in range(len(allocations)):
        if abs(residual) < 0.005:
            break
        if residual > 0:
            room = round(max_seconds - allocations[pos], 2)
            delta = min(residual, room)
        else:
            room = round(allocations[pos] - min_seconds, 2)
            delta = -min(abs(residual), room)
        allocations[pos] = round(allocations[pos] + delta, 2)
        residual = round(residual - delta, 2)

    adjusted_count = 0
    for i, new_duration in zip(adaptable, allocations):
        old_duration = round(float(shots[i].get("duration", 0.0) or 0.0), 2)
        if abs(old_duration - new_duration) >= 0.01:
            adjusted_count += 1
        shots[i]["duration"] = new_duration

    after_total = sum(max(0.0, float(s.get("duration", 0.0) or 0.0)) for s in shots)
    return {
        "changed": adjusted_count > 0,
        "total_before": round(before_total, 3),
        "total_after": round(after_total, 3),
        "adjusted_count": adjusted_count,
        "fixed_count": len(fixed),
        "min_seconds": min_seconds,
        "max_seconds": max_seconds,
    }


_STILL_SHOT_TYPES = {
    "flux_wide", "flux_detail", "flux_macro", "flux_dark", "archive_real", "court_archive",
    "trailer_photo", "character_card", "origin_date", "approved_demo_shot", "stock_photo",
}

_MOTION_VARIANTS = {
    "mystery": ["macro_push", "drift", "pull_out", "pan_left"],
    "discovery": ["macro_push", "push_in", "tilt_up", "pan_right"],
    "conflict": ["pan_left", "pan_right", "push_in", "pull_out"],
    "rise": ["push_in", "pan_right", "tilt_up", "orbit"],
    "loss": ["pull_out", "drift", "tilt_down", "macro_drift"],
    "reflection": ["drift", "pull_out", "pan_right", "push_in"],
    "neutral": ["push_in", "pan_left", "drift", "pull_out"],
}


def direct_shots(shots: List[Dict[str, Any]], source_scenes: List[Dict[str, Any]],
                 narration_lookup=None) -> Dict[str, Any]:
    """Integra la dirección narrativa en los planos que consume el renderizador real.

    `narration_lookup(start, end)` debe devolver el texto SRT de esa ventana cuando exista.
    La clasificación es heurística; el módulo nunca marca el plan listo para publicar.
    """
    scenes_by_id = {}
    for idx, source_scene in enumerate(source_scenes or []):
        sid = source_scene.get("id", idx + 1)
        scenes_by_id[str(sid)] = source_scene

    previous_effect_time = -999.0
    previous_sfx_time = -999.0
    scene_shot_index: Dict[str, int] = {}
    report_segments = []

    for shot_index, shot in enumerate(shots):
        start = float(shot.get("start", 0.0) or 0.0)
        end = float(shot.get("end", start + float(shot.get("duration", 4.0) or 4.0)) or start + 4.0)
        spoken = ""
        if callable(narration_lookup):
            try:
                spoken = str(narration_lookup(start, end) or "").strip()
            except Exception:
                spoken = ""
        sid = str(shot.get("scene_id", ""))
        source_scene = scenes_by_id.get(sid, {})
        scene_text = str(source_scene.get("narration_es") or source_scene.get("narration") or source_scene.get("text") or "").strip()
        text = spoken or scene_text or str(shot.get("desc") or shot.get("query") or shot.get("overlay_text") or "").strip()
        emotion = classify_emotion(text)
        profile = dict(EMOTION_PROFILES[emotion])
        scene_shot_index[sid] = scene_shot_index.get(sid, 0) + 1
        variant_index = scene_shot_index[sid] - 1

        source_path = shot.get("video_file") or shot.get("arch_file") or shot.get("archive_img") or shot.get("img")
        source_path_s = str(source_path) if source_path else ""
        # El hecho de tener archivo no valida su pertinencia: solo marca que puede auditarse.
        candidates = [{"path": source_path_s, "relevance_verified": False}] if source_path_s else []
        plan = plan_scene(text, start=start, end=max(start + 0.5, end), assets=candidates)
        shot["narrative_emotion"] = emotion
        shot["narrative_purpose"] = plan["narrative_purpose"]
        shot["narrative_direction"] = {
            "movement_profile": profile["movement"],
            "transition_profile": profile["transition"],
            "music_profile": profile["music"],
            "text_density": profile["text_density"],
            "review_required": plan["requires_human_review"],
        }

        stype = str(shot.get("type", ""))
        if stype in _STILL_SHOT_TYPES:
            variants = _MOTION_VARIANTS.get(emotion, _MOTION_VARIANTS["neutral"])
            shot["motion"] = variants[(variant_index + shot_index) % len(variants)]

        # Añadir acentos solo cuando exista una señal narrativa y se respete una cadencia mínima.
        norm_text = _normalize(text)
        is_discovery_moment = any(cue in norm_text for cue in ("revelo", "revelaron", "descubrio", "descubrieron", "la prueba", "por primera vez", "salio a la luz"))
        is_conflict_moment = any(cue in norm_text for cue in ("demanda", "acus", "denuncia", "prohib", "juicio", "enfrent"))
        is_loss_moment = any(cue in norm_text for cue in ("colaps", "quiebra", "crisis", "desplom", "bancarrota"))

        # No sobreescribir transiciones específicas ya fijadas por motores de título/efectos.
        if not shot.get("transition") and not shot.get("editorial_transition") and start - previous_effect_time >= 9.0:
            effect = None
            if is_discovery_moment and stype not in ("title_card", "slam_text", "stutter_burst"):
                effect = "camera_flash"
            elif is_conflict_moment and not shot.get("is_scene_start"):
                effect = "whip_blur"
            elif is_loss_moment and shot.get("is_scene_start"):
                effect = "smooth_head"
            if effect:
                shot["editorial_transition"] = effect
                shot["_narrative_generated_transition"] = True
                previous_effect_time = start

        if not shot.get("sfx") and start >= 4.0 and start - previous_sfx_time >= 6.0:
            if is_discovery_moment:
                shot["sfx"] = "reveal"
                shot["_narrative_generated_sfx"] = True
                previous_sfx_time = start
            elif is_conflict_moment:
                shot["sfx"] = "impact"
                shot["_narrative_generated_sfx"] = True
                previous_sfx_time = start
            elif is_loss_moment:
                shot["sfx"] = "sub_drop"
                shot["_narrative_generated_sfx"] = True
                previous_sfx_time = start

        report_segments.append({
            "shot_index": shot_index + 1,
            "scene_id": shot.get("scene_id"),
            "start": round(start, 3),
            "end": round(end, 3),
            "type": stype,
            "narration": text[:500],
            "emotion": emotion,
            "purpose": plan["narrative_purpose"],
            "motion": shot.get("motion"),
            "editorial_transition": shot.get("editorial_transition"),
            "sfx": shot.get("sfx"),
            "review_required": plan["requires_human_review"],
            "quality_gates": plan["quality_gates"],
        })

    review_count = sum(1 for item in report_segments if item["review_required"])
    return {
        "schema_version": 2,
        "shot_count": len(shots),
        "review_required_count": review_count,
        "review_ratio": round(review_count / max(1, len(shots)), 3),
        "publication_ready": False,
        "classification_method": "deterministic_lexical_heuristic",
        "reason": "La dirección narrativa selecciona perfiles, no verifica por sí sola imágenes, hechos, licencias ni calidad del render final.",
        "shots": report_segments,
    }


def write_edit_plan(plan: Dict[str, Any], output_path: Path) -> Path:
    """Guarda el plan explicable sin exigir que las rutas de recursos sean serializables."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return output_path
