"""Módulo de Autolimpieza Segura de Temporales — MONOPOLIO CERO.

Elimina archivos intermedios pesados (cortes MP4, WAVs temporales, muxes) ÚNICAMENTE después
de verificar que el archivo final (VIDEO.mp4 o SHORT.mp4) existe y supera el tamaño mínimo válido.
Conserva los pósters de miniatura (thumb_poster_*) y metadatos JSON para permitir futuras ediciones.
"""
import shutil
from pathlib import Path


def cleanup_work_artifacts(work_dir: Path, final_video: Path, min_size_mb: float = 8.0) -> float:
    """Limpia archivos pesados en work/<slug>/ tras verificar el VIDEO.mp4 final. Devuelve MB liberados."""
    if not work_dir or not final_video:
        return 0.0
    work_dir = Path(work_dir)
    final_video = Path(final_video)
    if not work_dir.exists() or not final_video.exists():
        return 0.0
    if final_video.stat().st_size < int(min_size_mb * 1024 * 1024):
        return 0.0

    freed = 0
    # 1. Eliminar subcarpetas de cortes temporales pesados
    for sub_name in ("production_shots", "temp_clips", "temp_audio", "temp_tts", "temp_frames"):
        sub_p = work_dir / sub_name
        if sub_p.exists() and sub_p.is_dir():
            freed += sum(f.stat().st_size for f in sub_p.rglob("*") if f.is_file())
            shutil.rmtree(sub_p, ignore_errors=True)

    # 2. Eliminar archivos temporales pesados sueltos en work_dir
    for p in list(work_dir.glob("*.mp4")) + list(work_dir.glob("*.wav")) + list(work_dir.glob("temp_*")):
        if p.resolve() == final_video.resolve():
            continue
        try:
            if p.is_file():
                freed += p.stat().st_size
                p.unlink(missing_ok=True)
            elif p.is_dir():
                freed += sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
                shutil.rmtree(p, ignore_errors=True)
        except Exception:
            pass

    return round(freed / (1024 * 1024), 2)


def cleanup_short_intermediates(output_dir: Path, final_short: Path, min_size_mb: float = 2.0) -> float:
    """Limpia temporales pesados de un Short tras verificar SHORT.mp4. Conserva thumb_poster y short_data.json."""
    if not output_dir or not final_short:
        return 0.0
    output_dir = Path(output_dir)
    final_short = Path(final_short)
    if not output_dir.exists() or not final_short.exists():
        return 0.0
    if final_short.stat().st_size < int(min_size_mb * 1024 * 1024):
        return 0.0

    freed = 0
    for tmp_dir_name in ("temp_gemini_short_tts", "temp_tts"):
        td = output_dir / tmp_dir_name
        if td.exists() and td.is_dir():
            freed += sum(f.stat().st_size for f in td.rglob("*") if f.is_file())
            shutil.rmtree(td, ignore_errors=True)

    shots_dir = output_dir / "shots_916"
    if shots_dir.exists() and shots_dir.is_dir():
        for mp4 in shots_dir.glob("shot_*.mp4"):
            try:
                freed += mp4.stat().st_size
                mp4.unlink(missing_ok=True)
            except Exception:
                pass

    return round(freed / (1024 * 1024), 2)
