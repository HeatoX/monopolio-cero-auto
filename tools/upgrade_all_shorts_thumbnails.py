"""Herramienta de Actualización y Auditoría de Miniaturas Master-Grade para YouTube Shorts.
Escanea todas las carpetas en LISTOS_PARA_SUBIR/ (ES y EN) y genera/actualiza miniaturas
al estándar 100% profesional Hollywood / @MagnatesMedia:
- Base cinematográfica ultra-conceptual (Flux 9:16 o mejor plano hero 35mm).
- Gradación Chiaroscuro de alto contraste con grano analógico de 35mm.
- Foco volumétrico ámbar/carmesí (back-spotlight) detrás del texto.
- Pastilla Status Badge de cristal ahumado (glassmorphism) con borde metálico y punto indicador con halo.
- Titular gigante con 16 capas de extrusión 3D escalonada y brillo especular.
"""

import sys
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.shorts_pro_engine import (
    get_thumbnail_texts_for_short,
    generate_pro_short_thumbnail,
    export_youtube_shorts_kit
)


def upgrade_all_shorts_thumbnails():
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

            sd_file = p / "short_data.json"
            video_file = p / "SHORT.mp4"
            if not (sd_file.exists() or video_file.exists()):
                continue

            print(f"\n[THUMB UPGRADE] Procesando [{lang}] '{p.name}'...")
            short_data = {}
            if sd_file.exists():
                try:
                    with open(sd_file, "r", encoding="utf-8") as f:
                        short_data = json.load(f)
                except Exception as e:
                    print(f"  Advertencia: Error leyendo short_data.json ({e})")

            topic_title = short_data.get("title_es" if lang.lower() == "es" else "title_en", p.name)
            badge_txt, hook_txt = get_thumbnail_texts_for_short(short_data, topic_title, lang=lang.lower())
            thumb_path = p / "MINIATURA_SHORT.jpg"

            out = generate_pro_short_thumbnail(
                video_path=video_file if video_file.exists() else None,
                output_thumb=thumb_path,
                badge_text=badge_txt,
                hook_text=hook_txt,
                topic_title=topic_title
            )
            print(f"  -> Miniatura Master-Grade generada: {out.name} ({out.stat().st_size / 1024:.1f} KB)")
            print(f"     Badge: [{badge_txt}] | Hook: [{hook_txt}]")
            count += 1

    print(f"\n[THUMB UPGRADE] Proceso finalizado. Total de miniaturas actualizadas: {count}")


if __name__ == "__main__":
    upgrade_all_shorts_thumbnails()
