"""Script de Producción Cinematográfica Master: ASML Monopolio.
Re-produce el documental completo con la Suite Modular Especializada:
- 260+ cortes dinámicos (2.8s a 3.5s por plano, ritmo MagnatesMedia).
- Material de archivo real de ASML (Veldhoven, Peter Wennink, máquinas EUV, salas limpias).
- Gráficos procedurales de comparación y coordenadas cartográficas.
- Masterización de audio -14 LUFS con compresión sidechain ducking.
- Color grading con 3D LUT Fincher Noir 35mm.
"""

import sys
import io
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
if sys.stderr:
    sys.stderr.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.production.master_director import produce_master_documentary
from modules.broll_smart import find_entity_visual

def main():
    slug = "estrangulamiento-de-la-luz-monopolio-asml"
    work_dir = ROOT / "work" / slug
    scenes_file = work_dir / "scenes.json"
    voice_file = work_dir / "voice_es.mp3"
    subtitles_file = work_dir / "SUBTITULOS_ES.srt"
    
    out_dir = ROOT / "LISTOS_PARA_SUBIR" / "ES" / "2026-10-04_estrangulamiento-de-la-luz-monopolio-asml"
    out_dir.mkdir(parents=True, exist_ok=True)
    final_video = out_dir / "VIDEO.mp4"

    print("=" * 60)
    print("🎬 MONOPOLIO CERO — PRODUCCIÓN MASTER DE ÉLITE")
    print(f"Documental: ASML — El Monopolio Absoluto de la Luz")
    print(f"Directorio de Trabajo: {work_dir}")
    print(f"Destino Master: {final_video}")
    print("=" * 60)

    # 1. Cargar escenas
    with open(scenes_file, "r", encoding="utf-8") as f:
        scenes = json.load(f)

    # 2. Localizar imágenes base
    img_dir = work_dir / "images"
    image_paths = [img_dir / f"scene_{sc['id']:03d}.jpg" for sc in scenes]

    # 3. Pre-descargar archivo real de Wikimedia para cada entidad
    archive_dir = work_dir / "archive"
    archive_dir.mkdir(parents=True, exist_ok=True)
    print("\n📦 Verificando y descargando fotografías reales de archivo...")
    for sc in scenes:
        ent = sc.get("archive_entity")
        ent_type = sc.get("entity_type", "company")
        if ent and str(ent).lower() not in ("null", "none"):
            arch_jpg = archive_dir / f"entity_{sc['id']:03d}.jpg"
            if not (arch_jpg.exists() and arch_jpg.stat().st_size > 5000):
                print(f"  - Descargando archivo real para Escena {sc['id']}: {ent} ({ent_type})...")
                find_entity_visual(ent, entity_type=ent_type, out_jpg=arch_jpg, log=None)
            else:
                print(f"  - Escena {sc['id']} ya tiene archivo real en caché: {arch_jpg.name}")

    # 4. Lanzar Director Maestro de Producción
    print("\n🚀 Iniciando orquestación con la Suite Modular Especializada...")
    produce_master_documentary(
        scenes=scenes,
        voice_path=voice_file,
        output_video_path=final_video,
        image_paths=image_paths,
        topic_title="El Estrangulamiento de la Luz: El Monopolio Absoluto de ASML",
        lang="es",
        subtitles_srt=subtitles_file if subtitles_file.exists() else None,
        log_callback=print
    )

    print("\n" + "=" * 60)
    if final_video.exists() and final_video.stat().st_size > 1000000:
        size_mb = final_video.stat().st_size / (1024 * 1024)
        print(f"✅ ¡PRODUCCIÓN MASTER COMPLETADA CON ÉXITO!")
        print(f"Video Final: {final_video} ({size_mb:.1f} MB)")
    else:
        print("❌ Error: No se generó el video final.")
    print("=" * 60)

if __name__ == "__main__":
    main()
