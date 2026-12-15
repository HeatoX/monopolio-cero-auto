"""Herramienta de Actualización y Auditoría de Miniaturas Master-Grade para YouTube Shorts.
Escanea todas las carpetas en LISTOS_PARA_SUBIR/ (ES y EN) y genera/actualiza miniaturas
al nuevo estándar 100% cinematográfico específico de la historia (CERO siluetas genéricas):
- Concepto A: Sujeto/máquina/producto o crisis central en su máxima tensión dramática.
- Concepto B: Evidencia forense clave / macro del arma o mecanismo en primer plano.
- Concepto C: Escala monumental / impacto global / mapa táctico o boveda.
- Paleta dinámica según categoría (Marítimo, Químico, Cripto, Tech, Fraudes).
- Eliminación de falsos círculos "VS" en historias no rivales.
- Incrustación limpia en frame t=0.0s de SHORT.mp4 para visualización instantánea en Windows y YouTube.
"""

import sys
import json
import time
import argparse
import subprocess
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.shorts_pro_engine import (
    get_thumbnail_texts_for_short,
    generate_pro_short_thumbnail,
    W, H
)


def upgrade_folder_thumbnail(p: Path, lang: str = "es", force: bool = True, only_pending: bool = False) -> bool:
    sd_file = p / "short_data.json"
    video_file = p / "SHORT.mp4"
    if not (sd_file.exists() or video_file.exists()):
        return False

    thumb_path = p / "MINIATURA_SHORT.jpg"
    if only_pending and thumb_path.exists():
        age_sec = time.time() - thumb_path.stat().st_mtime
        if age_sec < 1800:
            print(f"  ⏭️ Saltando '{p.name}' (actualizado recientemente)")
            return True

    short_data = {}
    if sd_file.exists():
        try:
            with open(sd_file, "r", encoding="utf-8") as f:
                short_data = json.load(f)
        except Exception as e:
            print(f"  Advertencia: Error leyendo short_data.json ({e})")

    topic_title = short_data.get("title_es" if lang.lower() == "es" else "title_en", p.name)
    t_texts = get_thumbnail_texts_for_short(short_data, topic_title, lang=lang.lower())
    thumb_path = p / "MINIATURA_SHORT.jpg"

    print(f"\n🎨 [THUMB UPGRADE] [{lang.upper()}] '{topic_title}'")
    out = generate_pro_short_thumbnail(
        video_path=video_file if video_file.exists() else None,
        output_thumb=thumb_path,
        badge_text=t_texts.get("badge", "ALERTA FORENSE"),
        hook_text=t_texts.get("hook", "CASO REAL"),
        topic_title=topic_title,
        left_pill=t_texts.get("left_pill", ""),
        right_pill=t_texts.get("right_pill", ""),
        short_data=short_data,
        force_regenerate=force
    )

    print(f"  ✅ Miniatura generada: {out.name} ({out.stat().st_size / 1024:.1f} KB)")
    for v in ["A", "B", "C"]:
        vf = p / f"MINIATURA_{v}.jpg"
        if vf.exists():
            print(f"     Variante {v}: {vf.stat().st_size / 1024:.1f} KB")

    # Re-incrustar MINIATURA_SHORT.jpg en t=0.0s (0.04s) en SHORT.mp4
    if thumb_path.exists() and video_file.exists():
        temp_mp4 = p / "temp_reembedded.mp4"
        cmd = [
            "ffmpeg", "-y",
            "-i", str(video_file),
            "-loop", "1", "-t", "0.05", "-i", str(thumb_path),
            "-filter_complex",
            f"[1:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,format=yuv420p[thumb_v];"
            f"[0:v][thumb_v]overlay=0:0:enable='between(t,0,0.04)'[vfinal]",
            "-map", "[vfinal]", "-map", "0:a",
            "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "copy",
            str(temp_mp4)
        ]
        try:
            res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=90)
            if temp_mp4.exists() and temp_mp4.stat().st_size > 100000:
                temp_mp4.replace(video_file)
                print(f"  🎬 SHORT.mp4 actualizado con frame de miniatura.")
        except Exception as _e:
            print(f"  ⚠️ Error re-incrustando en SHORT.mp4: {_e}")

    return True


def upgrade_all_shorts_thumbnails(target_filter: str = None, force: bool = True, only_pending: bool = False):
    base_dir = ROOT / "LISTOS_PARA_SUBIR"
    if not base_dir.exists():
        print(f"[THUMB UPGRADE] El directorio {base_dir} no existe.")
        return

    count = 0
    for lang in ["ES", "EN"]:
        lang_dir = base_dir / lang
        if not lang_dir.exists():
            continue

        for p in sorted(lang_dir.iterdir()):
            if not p.is_dir():
                continue
            if target_filter and target_filter.lower() not in p.name.lower():
                continue

            ok = upgrade_folder_thumbnail(p, lang=lang, force=force, only_pending=only_pending)
            if ok:
                count += 1

    print(f"\n🎉 [THUMB UPGRADE] Proceso finalizado. Total de shorts actualizados: {count}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Actualizar miniaturas de shorts con arte creativo 9:16 específico.")
    parser.add_argument("--target", type=str, default=None, help="Filtro opcional para actualizar una carpeta específica (ej: estrechos).")
    parser.add_argument("--no-force", action="store_true", help="No forzar regeneración si el póster ya existe.")
    parser.add_argument("--only-pending", action="store_true", help="Saltar carpetas que ya fueron actualizadas recientemente.")
    args = parser.parse_args()

    upgrade_all_shorts_thumbnails(target_filter=args.target, force=(not args.no_force), only_pending=args.only_pending)
