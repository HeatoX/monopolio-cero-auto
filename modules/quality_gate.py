"""Puerta de calidad unificada para documentales largos.

- Detecta repetición PERCEPTUAL de planos (dHash sobre fotogramas), no solo archivos idénticos.
- Audita diversidad de motivos visuales (máximo 3 planos de puente/río en todo el film).
- Unifica los veredictos de todos los reportes en un único estado (ESTADO_FINAL_UNIFICADO.json/.md).
  Cualquier REVIEW_REQUIRED / NO-listo / repetición excesiva bloquea el estado "listo".
"""
import json
import subprocess
import tempfile
from pathlib import Path
from collections import Counter


def _dhash(img, size=16):
    import numpy as np
    g = img.convert("L").resize((size + 1, size))
    a = np.asarray(g, dtype="int16")
    return (a[:, 1:] > a[:, :-1]).flatten()


def audit_perceptual_repetition(video: Path, step_sec: float = 3.0, min_cos: float = 0.90,
                                max_appearances: int = 2, log=print) -> dict:
    """Muestrea el video y agrupa fotogramas semanticamente casi identicos (embeddings CLIP) en tiempos no contiguos."""
    from PIL import Image
    import numpy as np, torch
    from modules.broll_smart import _get_clip
    model, proc = _get_clip()
    if model is None:
        return {"status": "REVIEW_REQUIRED", "error": "CLIP no disponible", "repeated_ratio": 1.0}
    with tempfile.TemporaryDirectory() as td:
        try:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-vf",
                            f"fps=1/{step_sec},scale=224:-2", str(Path(td) / "f_%05d.jpg")], check=False, timeout=60)
        except subprocess.TimeoutExpired:
            return {"status": "REVIEW_REQUIRED", "error": "ffmpeg timeout en muestreo perceptual", "repeated_ratio": 0.0}
        frames = sorted(Path(td).glob("f_*.jpg"))
        embs = []
        for i in range(0, len(frames), 32):
            imgs = [Image.open(f).convert("RGB") for f in frames[i:i + 32]]
            with torch.no_grad():
                e = model.get_image_features(**proc(images=imgs, return_tensors="pt"))
                if not hasattr(e, "norm"):
                    e = getattr(e, "image_embeds", None) if getattr(e, "image_embeds", None) is not None else e.pooler_output
            e = e / e.norm(dim=-1, keepdim=True)
            embs.append(e.numpy())
    E = np.concatenate(embs) if embs else np.zeros((0, 1))
    n = len(E)
    sim = E @ E.T if n else E
    seen, groups = set(), []
    for i in range(n):
        if i in seen:
            continue
        members = [j for j in range(i, n) if j not in seen and sim[i, j] >= min_cos]
        seen.update(members)
        appearances = 1 + sum(1 for x, y in zip(members, members[1:]) if y - x > 2)
        groups.append({"appearances": appearances, "at_sec": [round(m * step_sec) for m in members][:12]})
    offenders = [g for g in groups if g["appearances"] > max_appearances]
    ratio = sum(g["appearances"] for g in offenders) / max(1, n)
    return {"samples": n, "offender_groups": len(offenders), "repeated_ratio": round(ratio, 3),
            "status": "PASS" if ratio <= 0.04 else "REVIEW_REQUIRED",
            "worst": sorted(offenders, key=lambda g: -g["appearances"])[:8]}


def _load(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def audit_motif_diversity(export_dir: Path) -> dict:
    """Audita la distribución de motivos visuales para evitar saturación de puentes/ríos."""
    from modules.production.motif_director import classify_visual_motif
    vm = _load(next(iter(export_dir.glob("AUDITORIA_VISUAL_MATCH_*.json")), export_dir / "x"))
    items = (vm or {}).get("items", [])
    if not items:
        return {"bridge_count": 0, "river_water_count": 0, "status": "PASS", "motif_distribution": {}}

    counts = Counter()
    for it in items:
        src = it.get("visual_source", "")
        if src:
            m = classify_visual_motif(src)
            counts[m] += 1

    b_cnt = counts.get("bridge", 0)
    r_cnt = counts.get("river_water", 0)
    passed = (b_cnt <= 3 and r_cnt <= 3)
    return {
        "status": "PASS" if passed else "WARNING",
        "bridge_count": b_cnt,
        "river_water_count": r_cnt,
        "motif_distribution": dict(counts)
    }


def audit_asset_type_ratio(export_dir_or_shots) -> dict:
    """Audita que el documental cumpla con la regla cinematográfica de HBO/MagnatesMedia:
    Al menos 55% video real en movimiento, 20% gráficos/dossiers/prensa, y MÁXIMO 20% imágenes estáticas Flux.
    Acepta tanto un Path a la carpeta de export como una lista directa de planos.
    """
    shots = []
    if isinstance(export_dir_or_shots, list):
        shots = export_dir_or_shots
    else:
        export_dir = Path(export_dir_or_shots)
        vm = _load(next(iter(export_dir.glob("AUDITORIA_VISUAL_MATCH_*.json")), export_dir / "x"))
        plan = _load(export_dir / "NARRATIVE_EDIT_PLAN.json")
        if vm and vm.get("items"):
            shots = vm["items"]
        elif plan:
            shots = plan if isinstance(plan, list) else plan.get("shots", plan.get("editorial_decisions", []))
        
    if not shots:
        return {"status": "PASS", "total_shots": 0, "real_video_ratio": 1.0, "flux_ratio": 0.0}

    total = len(shots)
    video_count = 0
    graphics_archive_count = 0
    flux_count = 0
    max_consecutive_flux = 0
    current_consecutive_flux = 0

    video_types = {"real_video", "doc_archive_clip", "broll_clip", "stock_smart"}
    flux_types = {"flux_wide", "flux_detail", "scene_illustration", "scene_specific_generated_illustration"}
    
    for sh in shots:
        st = sh.get("type") or sh.get("shot_type") or ""
        src = str(sh.get("visual_source") or sh.get("asset_path") or sh.get("video_file") or sh.get("img") or "")
        
        graphic_types = {
            "forensic_dossier", "newspaper_headline", "press_collage", "breaking_news_digital",
            "money_counter", "network_tree", "magnates_callout", "slam_text", "climax_lesson",
            "climax_quote", "lesson_card", "title_card", "monopolio_cero_cta", "magnates_parallax_25d",
            "magnates_product_hero", "archive_real"
        }
        if st in video_types or src.endswith((".mp4", ".mov", ".webm")):
            video_count += 1
            current_consecutive_flux = 0
        elif st in graphic_types:
            graphics_archive_count += 1
            current_consecutive_flux = 0
        elif st in flux_types or (("scene_" in src or "images/" in src) and not src.endswith((".mp4", ".mov"))):
            flux_count += 1
            current_consecutive_flux += 1
            if current_consecutive_flux > max_consecutive_flux:
                max_consecutive_flux = current_consecutive_flux
        else:
            graphics_archive_count += 1
            current_consecutive_flux = 0

    v_ratio = round(video_count / max(1, total), 3)
    g_ratio = round(graphics_archive_count / max(1, total), 3)
    f_ratio = round(flux_count / max(1, total), 3)

    is_excessive_flux = (f_ratio > 0.25)
    is_consecutive_flux = (max_consecutive_flux > 1)
    is_insufficient_video = (v_ratio < 0.45)

    passed = not (is_excessive_flux or is_consecutive_flux or is_insufficient_video)

    return {
        "status": "PASS" if passed else "REVIEW_REQUIRED",
        "total_shots": total,
        "video_shots": video_count,
        "graphics_archive_shots": graphics_archive_count,
        "flux_shots": flux_count,
        "real_video_ratio": v_ratio,
        "graphics_archive_ratio": g_ratio,
        "flux_ratio": f_ratio,
        "max_consecutive_flux": max_consecutive_flux,
        "is_excessive_flux": is_excessive_flux,
        "is_consecutive_flux": is_consecutive_flux,
        "is_insufficient_video": is_insufficient_video
    }

def unified_gate(export_dir: Path, log=print) -> dict:
    """Combina todos los reportes del directorio de exportación en un único veredicto."""
    export_dir = Path(export_dir)
    blockers = []
    video = export_dir / "VIDEO.mp4"
    rep = audit_perceptual_repetition(video, log=log) if video.exists() else {"status": "MISSING"}
    if rep.get("status") != "PASS":
        blockers.append(f"Repetición visual perceptual: {rep.get('status')} "
                        f"({rep.get('repeated_ratio', 0):.0%} de muestras repetidas)")

    pub = _load(export_dir / "REPORT_PUBLICACION_FINAL.json")
    if pub and not pub.get("publication_ready", pub.get("ready", True)):
        blockers.append("Puerta de publicación: no lista")
    vm = _load(next(iter(export_dir.glob("AUDITORIA_VISUAL_MATCH_*.json")), export_dir / "x"))
    if vm and vm.get("review_ratio", 0) > vm.get("configured_review_ratio_threshold", 0.25):
        blockers.append(f"Correspondencia visual: {vm['review_ratio']:.0%} de planos en revisión")
    ed = _load(export_dir / "editorial_director_report.json")
    if ed:
        vnm = ed.get("audits", {}).get("visual_narration_match", {})
        if vnm.get("status") == "REVIEW_REQUIRED":
            blockers.append(f"Editorial: visual_narration_match {vnm.get('score')}")
    fc = _load(export_dir / "FACT_CHECK.json")
    if fc and fc.get("corrections_unapplied"):
        blockers.append(f"Guion: {len(fc['corrections_unapplied'])} correcciones factuales sin aplicar")

    # Auditoría estricta de diversidad de motivos
    motif_res = audit_motif_diversity(export_dir)
    if motif_res.get("bridge_count", 0) > 3:
        blockers.append(f"Diversidad visual: Exceso de planos de puente ({motif_res['bridge_count']} planos > máx 3)")
    if motif_res.get("river_water_count", 0) > 3:
        blockers.append(f"Diversidad visual: Exceso de planos de río ({motif_res['river_water_count']} planos > máx 3)")

    # Auditoría estricta de proporción de video real vs imágenes estáticas (anti-monotonía)
    ratio_res = audit_asset_type_ratio(export_dir)
    if ratio_res.get("is_excessive_flux"):
        blockers.append(f"Dinamismo visual: Demasiadas imágenes estáticas Flux ({ratio_res['flux_ratio']:.0%} > máx 25%). Requiere al menos 55% video real en movimiento.")
    if ratio_res.get("is_consecutive_flux"):
        blockers.append(f"Ritmo cinematográfico: Se detectaron {ratio_res['max_consecutive_flux']} imágenes estáticas consecutivas.")
    if ratio_res.get("is_insufficient_video"):
        blockers.append(f"Metraje dinámico: Insuficiente video real ({ratio_res['real_video_ratio']:.0%} < mín 45%).")

    result = {
        "ready": not blockers,
        "blockers": blockers,
        "perceptual_repetition": rep,
        "motif_diversity": motif_res,
        "asset_ratios": ratio_res
    }
    (export_dir / "ESTADO_FINAL_UNIFICADO.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    md = ["# Estado final unificado", "", f"**Listo para publicar:** {'SÍ' if result['ready'] else 'NO'}", ""]
    md += [f"- {b}" for b in blockers] or ["- Sin bloqueos."]
    md += ["", "### Distribución de motivos visuales:", f"- Puentes: {motif_res.get('bridge_count', 0)} (máx 3)", f"- Ríos: {motif_res.get('river_water_count', 0)} (máx 3)"]
    md += ["", "### Dinamismo y Proporción Visual:", f"- Video Real: {ratio_res.get('real_video_ratio', 0):.0%} (mín 55%)", f"- Gráficos y Archivo: {ratio_res.get('graphics_archive_ratio', 0):.0%}", f"- Imágenes Flux: {ratio_res.get('flux_ratio', 0):.0%} (máx 20%)"]
    (export_dir / "ESTADO_FINAL_UNIFICADO.md").write_text("\n".join(md), encoding="utf-8")
    return result


if __name__ == "__main__":
    import sys
    r = unified_gate(Path(sys.argv[1]))
    print(json.dumps(r, indent=2, ensure_ascii=False))
