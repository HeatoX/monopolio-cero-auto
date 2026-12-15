import sys
import json
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)
from modules.production.master_director import produce_master_documentary

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")
work_dir = ROOT / "work" / "las-arterias-del-mundo-monopolio-submarino"
doc_pkg = json.loads((work_dir / "doc_package.json").read_text(encoding="utf-8"))

scenes = doc_pkg["scenes"]
voice_path = work_dir / "voice_es.mp3"
output_video_path = ROOT / "LISTOS_PARA_SUBIR" / "ES" / "2026-10-05_las-arterias-del-mundo-monopolio-submarino" / "VIDEO.mp4"
image_paths = sorted((work_dir / "images").glob("scene_*_a.jpg"))
topic_title = doc_pkg.get("title", "Las Arterias del Mundo: El Monopolio Submarino")
subtitles_srt = work_dir / "SUBTITULOS_ES.srt"

print(f"🎬 Iniciando producción master para: {topic_title}")
print(f"  Voz: {voice_path} ({voice_path.stat().st_size} bytes)")
print(f"  Subtítulos: {subtitles_srt}")
print(f"  Imágenes cargadas: {len(image_paths)}")
print(f"  Destino: {output_video_path}")

t0 = time.time()
res = produce_master_documentary(
    scenes=scenes,
    voice_path=voice_path,
    output_video_path=output_video_path,
    image_paths=image_paths,
    topic_title=topic_title,
    lang="es",
    subtitles_srt=subtitles_srt,
    log_callback=print
)
t1 = time.time()
print(f"🎉 Master generado en {t1 - t0:.1f}s -> {res} (Tamaño: {res.stat().st_size} bytes)")
