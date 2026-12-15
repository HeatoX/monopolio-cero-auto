import os
import sys
import json
import shutil
import subprocess
from pathlib import Path
from datetime import datetime

# Configurar codificación utf-8
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parent
work_dir = ROOT / "work" / "maersk-cartel-contenedores"
out_final_dir = ROOT / "LISTOS_PARA_SUBIR" / "ES" / "2026-10-08_maersk-cartel-contenedores"
out_final_dir.mkdir(parents=True, exist_ok=True)

print("=" * 70)
print("🚀 INICIANDO RENDERIZADO MASTER CINEMATOGRÁFICO DE MONOPOLIO CERO")
print(f"📁 Proyecto: {work_dir.name}")
print("=" * 70)

# 1. Cargar doc_package.json
pkg_file = work_dir / "doc_package.json"
with open(pkg_file, "r", encoding="utf-8") as f:
    doc_pkg = json.load(f)

topic_title = doc_pkg.get("topic", {}).get("title_es", "La Llave de los Océanos: Maersk y el Cártel Secreto de los Contenedores")
scenes = doc_pkg.get("scenes", [])
voice_path = work_dir / "voice_es.mp3"
subtitles_srt = work_dir / "SUBTITULOS_ES.srt"

image_paths = sorted(list((work_dir / "images").glob("scene_*_a.jpg")))
if not image_paths:
    image_paths = sorted(list((work_dir / "images").glob("scene_*.jpg")))

print(f"🎬 Tema: {topic_title}")
print(f"🎬 Escenas del Guion: {len(scenes)}")
print(f"🎙️ Locución Master: {voice_path.name} ({voice_path.stat().st_size / 1024 / 1024:.2f} MB)")
print(f"📝 Subtítulos: {subtitles_srt.name}")
print(f"🖼️ Imágenes Disponibles: {len(image_paths)}")

# 2. Asegurar directorio production_shots (reutilizando planos válidos ya procesados)
shots_dir = out_final_dir / "production_shots"
shots_dir.mkdir(parents=True, exist_ok=True)
print(f"🎬 Planos existentes en caché: {len(list(shots_dir.glob('*.mp4')))}")

# 3. Invocar al Director Maestro para ensamblar y renderizar el documental
from modules.production.master_director import produce_master_documentary

output_video_path = out_final_dir / "VIDEO.mp4"

print("\n🎬 Ejecutando produce_master_documentary...")
produce_master_documentary(
    scenes=scenes,
    voice_path=voice_path,
    output_video_path=output_video_path,
    image_paths=image_paths,
    topic_title=topic_title,
    lang="es",
    subtitles_srt=subtitles_srt,
    log_callback=print
)

# 4. Validar el video resultante con FFprobe
print("\n" + "=" * 70)
print("🔍 AUDITORÍA TÉCNICA DEL MASTER FINAL")
print("=" * 70)

if not output_video_path.exists() or output_video_path.stat().st_size < 1000000:
    print("❌ ERROR: El video master no se generó correctamente o está corrupto.")
    sys.exit(1)

probe_cmd = [
    "ffprobe", "-v", "error",
    "-show_entries", "format=duration,size,bit_rate",
    "-show_entries", "stream=codec_name,width,height,r_frame_rate",
    "-of", "json",
    str(output_video_path)
]
res_probe = subprocess.run(probe_cmd, capture_output=True, text=True)
print(res_probe.stdout)

# 5. Exportar el kit de producción completo
print("\n📦 Actualizando Kit de Producción en LISTOS_PARA_SUBIR...")
from modules.export_pack import export_full_production_kit
export_full_production_kit(
    work_dir=work_dir,
    out_final_dir=out_final_dir,
    doc_pkg=doc_pkg,
    lang="es",
    topic_title=topic_title,
    log_callback=print
)

# 6. Extraer fotogramas clave para verificación visual
print("\n📸 Extrayendo fotogramas clave de verificación...")
artifacts_dir = Path(r"C:\Users\PABLO\.gemini\antigravity\brain\f4f43955-49c8-40ee-9ff4-ce322685e02f")
artifacts_dir.mkdir(parents=True, exist_ok=True)

# Extraer fotogramas en momentos estratégicos
dur_cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(output_video_path)]
total_dur = float(subprocess.run(dur_cmd, capture_output=True, text=True).stdout.strip() or 730.0)

sample_points = [
    ("final_frame_01_cold_open.jpg", 15.0),
    ("final_frame_02_title_card.jpg", 28.0),
    ("final_frame_03_story_archive.jpg", 120.0),
    ("final_frame_04_controversy_press.jpg", 420.0),
    ("final_frame_05_climax_lesson.jpg", max(10.0, total_dur - 45.0)),
    ("final_frame_06_open_loop_card.jpg", max(10.0, total_dur - 20.0)),
    ("final_frame_07_monopolio_cta.jpg", max(10.0, total_dur - 10.0)),
    ("final_frame_08_brand_outro.jpg", max(1.0, total_dur - 2.5)),
]

for frame_name, t_sec in sample_points:
    out_jpg = artifacts_dir / frame_name
    cmd_frame = [
        "ffmpeg", "-y", "-ss", f"{t_sec:.2f}",
        "-i", str(output_video_path),
        "-vframes", "1",
        "-q:v", "2",
        str(out_jpg)
    ]
    subprocess.run(cmd_frame, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if out_jpg.exists():
        print(f"✅ Fotograma guardado en: {frame_name} (t={t_sec:.1f}s)")

print("\n🎉 ¡PRODUCCIÓN Y RENDERIZADO COMPLETADOS AL 100%!")
