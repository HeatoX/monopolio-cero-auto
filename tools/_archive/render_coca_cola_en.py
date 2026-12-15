"""Render master script for Coca-Cola documentary in ENGLISH with verified assets."""
import sys
import json
from pathlib import Path

# Activar buffer inmediato para visibilidad total de logs
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True, write_through=True)

from modules.production import produce_master_documentary

work_dir = Path("work/coca-cola-monopolio-sed")
doc_pkg = json.loads((work_dir / "doc_package.json").read_text(encoding="utf-8"))

scenes = doc_pkg["scenes"]
voice_path = work_dir / "voice_en.mp3"
output_video_path = Path("LISTOS_PARA_SUBIR/EN/2026-10-12_coca-cola-monopolio-sed/VIDEO.mp4")
image_paths = sorted(list((work_dir / "images").glob("scene_*_a.jpg")))
subtitles_srt = work_dir / "SUBTITULOS_EN.srt"

print(f"🎬 [Iniciando Master Documental EN]: Coca-Cola...")
print(f"   Escenas: {len(scenes)}")
print(f"   Audio: {voice_path} (existe={voice_path.exists()})")
print(f"   Destino: {output_video_path}")
print(f"   Imágenes base: {len(image_paths)}")

res = produce_master_documentary(
    scenes=scenes,
    voice_path=voice_path,
    output_video_path=output_video_path,
    image_paths=image_paths,
    topic_title="Coca-Cola: The Monopoly of Thirst",
    lang="en",
    subtitles_srt=subtitles_srt,
    force_rebuild=True,
    log_callback=lambda m, *args: print(m, flush=True)
)

print(f"\n✅ Master documental EN terminado con éxito: {res}", flush=True)
