"""Auditoría técnica del archivo final exportado.

No mide calidad narrativa ni sustituye escucha/revisión humana. Solo informa de
integridad del contenedor, pistas, duración, resolución, cadencia y fotogramas negros.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict


def _parse_rate(value: str | None) -> float | None:
    try:
        if not value or value in ("0/0", "N/A"):
            return None
        if "/" in value:
            numerator, denominator = value.split("/", 1)
            denominator_f = float(denominator)
            return float(numerator) / denominator_f if denominator_f else None
        return float(value)
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def _probe(path: Path) -> Dict[str, Any]:
    if not shutil.which("ffprobe"):
        raise RuntimeError("ffprobe no está disponible en PATH")
    cmd = [
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration,format_name:stream=codec_type,codec_name,width,height,avg_frame_rate,r_frame_rate,duration,start_time,sample_rate,channels",
        "-of", "json", str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if res.returncode != 0:
        raise RuntimeError((res.stderr or "ffprobe falló")[-1200:])
    return json.loads(res.stdout or "{}")


def _sample_black_frames(path: Path, fractions=(0.08, 0.25, 0.50, 0.75, 0.92)) -> list[dict[str, Any]]:
    try:
        import cv2
        import numpy as np
    except Exception as exc:
        return [{"status": "UNAVAILABLE", "reason": f"OpenCV no disponible: {exc}"}]

    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        cap.release()
        return [{"status": "FAIL", "reason": "OpenCV no puede abrir el video"}]
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    samples = []
    for frac in fractions:
        position = max(0, min(max(0, frame_count - 1), int(frame_count * frac)))
        cap.set(cv2.CAP_PROP_POS_FRAMES, position)
        ok, frame = cap.read()
        if not ok or frame is None:
            samples.append({"fraction": frac, "status": "UNAVAILABLE", "reason": "No se pudo decodificar el fotograma"})
            continue
        luminance = float(np.mean(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)))
        # Los fotogramas oscuros pueden ser artísticos. Solo se marca revisión, no fallo automático.
        samples.append({
            "fraction": frac,
            "frame": position,
            "mean_luminance": round(luminance, 2),
            "status": "REVIEW" if luminance < 3.0 else "PASS",
        })
    cap.release()
    return samples


def _measure_loudness(path: Path) -> Dict[str, Any]:
    """Mide LUFS integrados y True Peak del audio final con FFmpeg/EBU R128."""
    if not shutil.which("ffmpeg"):
        return {"status": "UNAVAILABLE", "reason": "ffmpeg no está disponible en PATH"}
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-filter_complex", "ebur128=peak=true", "-f", "null", "-"]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    except Exception as exc:
        return {"status": "UNAVAILABLE", "reason": str(exc)}
    output = (res.stderr or "") + "\n" + (res.stdout or "")
    import re
    i_match = re.search(r"Integrated loudness:\s+I:\s+([-\d.]+)\s+LUFS", output)
    tp_match = re.search(r"True peak:\s+Peak:\s+([-\d.]+)\s+dBFS", output)
    if not i_match:
        return {"status": "UNAVAILABLE", "reason": "FFmpeg no produjo una medición LUFS integrada válida"}
    integrated = float(i_match.group(1))
    true_peak = float(tp_match.group(1)) if tp_match else None
    loudness_ok = -16.5 <= integrated <= -12.0
    peak_ok = true_peak is not None and true_peak <= -0.2
    status = "PASS" if loudness_ok and peak_ok else "REVIEW"
    return {
        "status": status,
        "integrated_lufs": round(integrated, 2),
        "true_peak_dbfs": round(true_peak, 2) if true_peak is not None else None,
        "target_lufs": -14.0,
        "loudness_compliant": loudness_ok,
        "true_peak_measured": true_peak is not None,
        "true_peak_compliant": peak_ok,
    }


def audit_final_video(video_path: Path, expected_duration: float | None = None) -> Dict[str, Any]:
    """Analiza metadatos y fotogramas del render final; evita aprobar si faltan datos."""
    path = Path(video_path)
    report: Dict[str, Any] = {
        "schema_version": 1,
        "file": str(path),
        "exists": path.exists(),
        "publication_ready": False,
        "status": "FAIL",
        "checks": [],
        "warnings": [],
        "errors": [],
    }
    if not path.exists() or not path.is_file() or path.stat().st_size < 100_000:
        report["errors"].append("El archivo final no existe o es demasiado pequeño para considerarse un render completo.")
        return report

    try:
        probed = _probe(path)
    except Exception as exc:
        report["errors"].append(f"No se pudo analizar el archivo con ffprobe: {exc}")
        return report

    fmt = probed.get("format") or {}
    try:
        duration = float(fmt.get("duration") or 0.0)
    except (TypeError, ValueError):
        duration = 0.0
    streams = probed.get("streams") or []
    video_streams = [s for s in streams if s.get("codec_type") == "video"]
    audio_streams = [s for s in streams if s.get("codec_type") == "audio"]
    report["metadata"] = {
        "size_bytes": path.stat().st_size,
        "duration_sec": round(duration, 3),
        "container": fmt.get("format_name"),
        "video_streams": len(video_streams),
        "audio_streams": len(audio_streams),
    }

    errors = report["errors"]
    warnings = report["warnings"]
    checks = report["checks"]

    if duration > 0:
        checks.append({"name": "duration", "status": "PASS", "value_sec": round(duration, 3)})
    else:
        errors.append("La duración del video no pudo verificarse.")
        checks.append({"name": "duration", "status": "FAIL"})

    if video_streams:
        v = video_streams[0]
        width = int(v.get("width") or 0)
        height = int(v.get("height") or 0)
        fps = _parse_rate(v.get("avg_frame_rate") or v.get("r_frame_rate"))
        report["metadata"].update({"width": width, "height": height, "fps": fps, "video_codec": v.get("codec_name")})
        if min(width, height) >= 480 and max(width, height) >= 720:
            checks.append({"name": "resolution", "status": "PASS", "value": f"{width}x{height}"})
        else:
            errors.append(f"Resolución insuficiente o no verificable: {width}x{height}.")
            checks.append({"name": "resolution", "status": "FAIL", "value": f"{width}x{height}"})
        if fps is not None and 20.0 <= fps <= 60.5:
            checks.append({"name": "frame_rate", "status": "PASS", "value_fps": round(fps, 3)})
        else:
            warnings.append("La cadencia de fotogramas es desconocida o está fuera del rango esperado (20–60 fps).")
            checks.append({"name": "frame_rate", "status": "REVIEW", "value_fps": fps})
    else:
        errors.append("El render final no contiene una pista de video reconocible.")
        checks.append({"name": "video_stream", "status": "FAIL"})

    if audio_streams:
        a = audio_streams[0]
        report["metadata"].update({"audio_codec": a.get("codec_name"), "sample_rate": a.get("sample_rate"), "channels": a.get("channels")})
        checks.append({"name": "audio_stream", "status": "PASS", "codec": a.get("codec_name")})
        try:
            audio_duration = float(a.get("duration") or 0.0)
        except (TypeError, ValueError):
            audio_duration = 0.0
        if audio_duration > 0 and duration > 0:
            stream_delta = abs(duration - audio_duration)
            report["metadata"]["audio_duration_sec"] = round(audio_duration, 3)
            report["metadata"]["audio_video_duration_delta_sec"] = round(stream_delta, 3)
            if stream_delta > max(1.5, duration * 0.02):
                warnings.append(f"La duración de las pistas difiere {stream_delta:.2f}s; revisar sincronía/cierre.")
                checks.append({"name": "audio_video_duration_match", "status": "REVIEW", "delta_sec": round(stream_delta, 3)})
            else:
                checks.append({"name": "audio_video_duration_match", "status": "PASS", "delta_sec": round(stream_delta, 3)})
    else:
        errors.append("El render final no contiene una pista de audio; revisar si es intencional.")
        checks.append({"name": "audio_stream", "status": "FAIL"})

    if audio_streams:
        loudness = _measure_loudness(path)
        report["audio_loudness"] = loudness
        if loudness.get("status") == "PASS":
            checks.append({"name": "audio_loudness_and_true_peak", "status": "PASS", "integrated_lufs": loudness.get("integrated_lufs"), "true_peak_dbfs": loudness.get("true_peak_dbfs")})
        elif loudness.get("status") == "REVIEW":
            warnings.append("La sonoridad LUFS o el True Peak del render final está fuera del objetivo o no pudo medirse por completo.")
            checks.append({"name": "audio_loudness_and_true_peak", "status": "REVIEW", **loudness})
        else:
            warnings.append("No se pudo medir la sonoridad del audio final; la calidad sonora requiere revisión manual.")
            checks.append({"name": "audio_loudness_and_true_peak", "status": "REVIEW", **loudness})

    if expected_duration is not None and duration > 0:
        # Se tolera la cola/outro y el redondeo del mux; la comprobación es una advertencia de plausibilidad.
        delta = abs(duration - float(expected_duration))
        report["metadata"]["expected_duration_sec"] = round(float(expected_duration), 3)
        report["metadata"]["expected_duration_delta_sec"] = round(delta, 3)
        if delta > max(8.0, float(expected_duration) * 0.08):
            warnings.append(f"La duración final difiere {delta:.1f}s de la duración de referencia; comprobar outro y sincronía.")
            checks.append({"name": "expected_duration", "status": "REVIEW", "delta_sec": round(delta, 3)})
        else:
            checks.append({"name": "expected_duration", "status": "PASS", "delta_sec": round(delta, 3)})

    samples = _sample_black_frames(path) if video_streams else []
    report["sampled_frames"] = samples
    dark_samples = [x for x in samples if x.get("status") == "REVIEW"]
    unavailable_samples = [x for x in samples if x.get("status") == "UNAVAILABLE"]
    if unavailable_samples:
        warnings.append("No fue posible analizar todos los fotogramas de muestra; la detección de pantallas negras es incompleta.")
        checks.append({"name": "sampled_black_frames", "status": "REVIEW", "unavailable": len(unavailable_samples), "dark_samples": len(dark_samples)})
    elif len(dark_samples) >= 2:
        warnings.append(f"{len(dark_samples)} de {len(samples)} fotogramas muestreados son casi negros; confirmar que sea intencional.")
        checks.append({"name": "sampled_black_frames", "status": "REVIEW", "count": len(dark_samples)})
    elif samples:
        checks.append({"name": "sampled_black_frames", "status": "PASS", "dark_samples": len(dark_samples)})

    if errors:
        report["status"] = "FAIL"
    elif warnings or any(c.get("status") == "REVIEW" for c in checks):
        report["status"] = "REVIEW_REQUIRED"
    else:
        report["status"] = "PASS"
        report["publication_ready"] = True
    return report


def write_final_qa_report(report: Dict[str, Any], output_dir: Path) -> tuple[Path, Path]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "REPORT_QA_FINAL.json"
    md_path = output_dir / "REPORT_QA_FINAL.md"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    lines = [
        "# Auditoría técnica del video final",
        "",
        f"**Estado:** `{report.get('status', 'UNKNOWN')}`",
        f"**Listo para publicar:** `{'SÍ' if report.get('publication_ready') else 'NO / REVISIÓN NECESARIA'}`",
        f"**Archivo:** `{report.get('file', '')}`",
        "",
        "## Comprobaciones",
        "",
    ]
    for check in report.get("checks", []):
        lines.append(f"- `{check.get('status')}` — **{check.get('name')}**: {json.dumps(check, ensure_ascii=False)}")
    for heading, key in (("Errores", "errors"), ("Advertencias", "warnings")):
        items = report.get(key, [])
        lines.extend(["", f"## {heading}", ""])
        lines.extend([f"- {item}" for item in items] if items else ["- Ninguno."])
    lines.extend(["", "> Esta auditoría comprueba integridad técnica básica. No prueba pertinencia narrativa, autenticidad histórica, derechos de uso ni retención de audiencia.", ""])
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path, md_path



def build_publication_gate(technical_report: Dict[str, Any], visual_report: Dict[str, Any],
                           editorial_report: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Combina checks independientes y falla de forma conservadora si falta evidencia.

    Un render técnicamente válido no se considera publicable por sí solo. El gate exige
    además revisión visual, licencias/permiso de uso explícitos y una evaluación editorial
    satisfactoria. El estado no sustituye una revisión legal o factual profesional.
    """
    technical_status = str((technical_report or {}).get("status", "UNKNOWN")).upper()
    visual_status = str((visual_report or {}).get("status", "UNKNOWN")).upper()
    editorial_status = str((editorial_report or {}).get("status", "UNKNOWN")).upper()
    visual_items = (visual_report or {}).get("items", [])
    if not isinstance(visual_items, list):
        visual_items = []

    media_items = [item for item in visual_items if isinstance(item, dict) and item.get("visual_source")
                   and item.get("visual_source") not in ("procedural", "unknown_or_original")]
    missing_license = [item.get("shot_index") for item in media_items if item.get("license_verified") is not True]
    missing_identity = [item.get("shot_index") for item in media_items if item.get("identity_verified") is not True]
    missing_claim_support = [item.get("shot_index") for item in media_items if item.get("claim_support_verified") is not True]

    blockers = []
    if technical_status == "FAIL":
        blockers.append("El archivo final falla una o más comprobaciones técnicas bloqueantes.")
    elif technical_status != "PASS":
        blockers.append("La auditoría técnica del render no ha terminado en PASS.")
    if visual_status != "PASS":
        blockers.append("La auditoría de correspondencia visual requiere revisión o no está verificada.")
    if missing_license:
        blockers.append(f"Falta confirmar licencia/derechos de uso en {len(missing_license)} plano(s).")
    if missing_identity:
        blockers.append(f"Falta confirmar la identidad/autenticidad de {len(missing_identity)} recurso(s).")
    if missing_claim_support:
        blockers.append(f"Falta confirmar evidencia para las afirmaciones asociadas a {len(missing_claim_support)} recurso(s).")
    if editorial_status not in ("CERTIFIED_PRO", "APPROVED_HIGH_QUALITY"):
        blockers.append(f"El director editorial no ha certificado el montaje (estado: {editorial_status}).")

    status = "FAIL" if technical_status == "FAIL" else ("PASS" if not blockers else "REVIEW_REQUIRED")
    return {
        "schema_version": 1,
        "status": status,
        "publication_ready": status == "PASS",
        "technical_status": technical_status,
        "visual_status": visual_status,
        "editorial_status": editorial_status,
        "media_item_count": len(media_items),
        "shots_missing_license_verification": missing_license,
        "shots_missing_identity_verification": missing_identity,
        "shots_missing_claim_support_verification": missing_claim_support,
        "blockers": blockers,
        "note": "La puntuación automatizada no demuestra por sí sola autenticidad, derechos, veracidad de afirmaciones ni retención de audiencia.",
    }


def write_publication_gate(report: Dict[str, Any], output_dir: Path) -> tuple[Path, Path]:
    """Escribe informe legible y JSON de decisión editorial de publicación."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "REPORT_PUBLICACION_FINAL.json"
    md_path = output_dir / "REPORT_PUBLICACION_FINAL.md"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    lines = [
        "# Puerta de publicación — MONOPOLIO CERO", "",
        f"**Estado global:** `{report.get('status', 'UNKNOWN')}`",
        f"**Listo para publicar:** `{'SÍ' if report.get('publication_ready') else 'NO — REVISIÓN NECESARIA'}`", "",
        "## Estado por área", "",
        f"- QA técnico: `{report.get('technical_status', 'UNKNOWN')}`",
        f"- Correspondencia visual: `{report.get('visual_status', 'UNKNOWN')}`",
        f"- Dirección editorial: `{report.get('editorial_status', 'UNKNOWN')}`",
        f"- Recursos visuales revisados: `{report.get('media_item_count', 0)}`", "",
        "## Bloqueos pendientes", "",
    ]
    blockers = report.get("blockers", [])
    lines.extend([f"- {item}" for item in blockers] if blockers else ["- Ninguno."])
    lines.extend(["", f"> {report.get('note', '')}", ""])
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path, md_path
