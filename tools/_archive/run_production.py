"""Script ejecutor de producción maestra cinematográfica."""
import os
import sys
import json
import time
from pathlib import Path

# Configurar UTF-8
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parent
work_dir = ROOT / "work" / "las-arterias-del-mundo-monopolio-submarino"
doc_pkg = json.loads((work_dir / "doc_package.json").read_text(encoding="utf-8"))
voice_es = work_dir / "voice_es.mp3"
srt_es = work_dir / "SUBTITULOS_ES.srt"

scene_images = sorted(list((work_dir / "images").glob("scene_*_a.jpg")))
if not scene_images:
    scene_images = sorted(list((work_dir / "images").glob("scene_*.jpg")))

topic_title = doc_pkg.get("title") or "Las Arterias del Mundo: El Monopolio Submarino"
out_dir = ROOT / "LISTOS_PARA_SUBIR" / "ES" / "2026-10-05_las-arterias-del-mundo-monopolio-submarino"
out_dir.mkdir(parents=True, exist_ok=True)
final_video = out_dir / "VIDEO.mp4"

print(f"=====================================================================")
print(f"🎬 INICIANDO PRODUCCIÓN CINEMATOGRÁFICA MAESTRA")
print(f"Tema: {topic_title}")
print(f"Locución: {voice_es} ({voice_es.stat().st_size / 1024 / 1024:.1f} MB)")
print(f"Destino: {final_video}")
print(f"=====================================================================")

from modules.production import produce_master_documentary

start_t = time.time()
res = produce_master_documentary(
    scenes=doc_pkg.get("scenes", []),
    voice_path=voice_es,
    output_video_path=final_video,
    image_paths=scene_images,
    topic_title=topic_title,
    lang="es",
    subtitles_srt=srt_es,
    log_callback=print
)

elapsed = time.time() - start_t
print(f"\n=====================================================================")
print(f"🏆 PRODUCCIÓN FINALIZADA EN {elapsed:.1f}s")
print(f"Archivo generado: {res}")
if res.exists():
    print(f"Tamaño final: {res.stat().st_size / 1024 / 1024:.2f} MB")
print(f"=====================================================================")
