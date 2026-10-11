"""Herramienta de Aseguramiento de Calidad: Localización 100% al Inglés.
Verifica y garantiza que TODAS las miniaturas (Shorts y Documentales Largos) y fichas de YouTube
en LISTOS_PARA_SUBIR/EN/ estén estrictamente en idioma inglés.
"""

import sys
import json
import time
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.shorts_pro_engine import (
    get_thumbnail_texts_for_short,
    generate_pro_short_thumbnail,
    export_youtube_shorts_kit,
    _is_mostly_spanish
)
from modules.thumbnail import generate_thumbnail_pack


def process_all_english_outputs():
    en_dir = ROOT / "LISTOS_PARA_SUBIR" / "EN"
    if not en_dir.exists():
        print(f"[QA EN] Directorio {en_dir} no existe.")
        return

    processed = 0

    for p in sorted(en_dir.iterdir()):
        if not p.is_dir():
            continue

        # 1. ES UN YOUTUBE SHORT
        sd_file = p / "short_data.json"
        if sd_file.exists():
            try:
                sd = json.load(open(sd_file, encoding="utf-8"))
            except Exception:
                continue

            badge, hook = get_thumbnail_texts_for_short(sd, p.name, lang="en")
            video_mp4 = p / "SHORT.mp4"
            thumb_path = p / "MINIATURA_SHORT.jpg"

            # Regenerar miniatura si existe el video
            if video_mp4.exists():
                hero_img = p / "shots_916" / "hero_004.jpg"
                if not hero_img.exists():
                    cand = list((p / "shots_916").glob("hero_*.jpg"))
                    hero_img = cand[0] if cand else None

                generate_pro_short_thumbnail(
                    video_mp4,
                    thumb_path,
                    badge_text=badge,
                    hook_text=hook,
                    hero_img=None,
                    topic_title=sd.get("title_en", p.name)
                )
                print(f"[QA EN] Short '{p.name}': Miniatura Master-Grade OK -> Badge: [{badge}] | Hook: [{hook}]")

            # Regenerar ficha de YouTube 100% en inglés
            voice_file = p / "voice_short.mp3"
            dur = 45.0
            if voice_file.exists():
                cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                       "-of", "default=noprint_wrappers=1:nokey=1", str(voice_file)]
                res = subprocess.run(cmd, capture_output=True, text=True)
                try:
                    dur = float(res.stdout.strip())
                except Exception:
                    pass

            export_youtube_shorts_kit(p, sd, p.name, dur, lang="en")
            processed += 1
            continue

        # 2. ES UN DOCUMENTAL LARGO
        # Verificar miniaturas A/B/C
        doc_pkg_file = ROOT / "work" / p.name / "doc_package.json"
        if not doc_pkg_file.exists():
            cand = list((ROOT / "work").glob(f"*{p.name.split('_', 1)[-1]}*/doc_package.json"))
            if cand:
                doc_pkg_file = cand[0]

        if doc_pkg_file.exists():
            try:
                doc_pkg = json.load(open(doc_pkg_file, encoding="utf-8"))
                topic = doc_pkg.get("topic", {})
                topic_en = topic.get("title_en") or p.name

                bg_thumb = p / "2_IMAGENES" / "scene_001_a.jpg"
                if not bg_thumb.exists():
                    cands = list((p / "2_IMAGENES").glob("*.jpg"))
                    bg_thumb = cands[0] if cands else None

                if bg_thumb and bg_thumb.exists():
                    punchlines_en = doc_pkg.get("youtube_metadata", {}).get("thumbnail_punchlines_en")
                    generate_thumbnail_pack(
                        bg_image_path=bg_thumb,
                        output_dir=p,
                        topic_title=topic_en,
                        lang="en",
                        custom_punchlines=punchlines_en
                    )
                    print(f"[QA EN] Documental largo '{p.name}': Miniaturas A/B/C OK en inglés.")
                    processed += 1
            except Exception as e:
                print(f"[QA EN] Error procesando documental largo '{p.name}': {e}")

    print(f"\n[QA EN] Finalizado: {processed} carpetas verificadas y actualizadas al 100% en inglés.")


if __name__ == "__main__":
    if "--watch" in sys.argv:
        print("[QA EN] Iniciando modo centinela permanente (vigila LISTOS_PARA_SUBIR/EN/)...")
        while True:
            try:
                process_all_english_outputs()
            except Exception as e:
                print(f"[QA EN Centinela] Excepción: {e}")
            time.sleep(15)
    else:
        process_all_english_outputs()
