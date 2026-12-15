"""Script completo para reanudar y finalizar la producción documental de AMD vs Intel."""
import os
import sys
import json
import time
import shutil
import subprocess
from pathlib import Path

# Configurar UTF-8 para Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parent
work_dir = ROOT / "work" / "amd-vs-intel-monopolio-informatico"
doc_pkg_path = work_dir / "doc_package.json"

if not doc_pkg_path.exists():
    print(f"ERROR: No se encontró {doc_pkg_path}")
    sys.exit(1)

with open(doc_pkg_path, "r", encoding="utf-8") as f:
    doc_pkg = json.load(f)

topic = doc_pkg.get("topic") or {}
slug = topic.get("slug") or "amd-vs-intel-monopolio-informatico"
topic_title_es = topic.get("title_es") or "AMD vs Intel: El Desplome del Monopolio que Gobernaba la Informática"
topic_title_en = topic.get("title_en") or "AMD vs Intel: The Fall of the Monopoly That Ruled Computing"
summary = topic.get("summary") or ""
category = topic.get("category") or "Tecnología / Negocios / Leyes"

print("=" * 70)
print(f"🎬 REANUDANDO PRODUCCIÓN MAESTRA: {topic_title_es}")
print(f"📁 Directorio de trabajo: {work_dir}")
print("=" * 70)

from modules.voice import generate_narration
from modules.transcribe import transcribe_audio
from modules.production.audio_pacer import auto_inject_documentary_pauses
from modules.images import generate_scene_images
from modules.production import produce_master_documentary
from modules.thumbnail import generate_thumbnail_prompts_pack, generate_thumbnail_pack
from modules.youtube_block import generate_long_form_block
from modules.shorts import generate_shorts_pack
from modules.export_pack import export_full_production_kit
from brain.brain import register_topic

def log(msg, pct=None):
    pct_str = f" [{pct}%]" if pct is not None else ""
    print(f"{time.strftime('%H:%M:%S')}{pct_str} {msg}", flush=True)

# 1. GENERACIÓN DE VOZ (ES + EN)
log("🎙️ Paso 1/8: Generando locución oficial de estudio documental (ES + EN)...", 42)
(work_dir / "voice_es.mp3").unlink(missing_ok=True)
(work_dir / "voice_es.raw_unpaced.mp3").unlink(missing_ok=True)
(work_dir / "SUBTITULOS_ES.srt").unlink(missing_ok=True)
(work_dir / "SUBTITULOS_ES.raw_unpaced.srt").unlink(missing_ok=True)
script_es = doc_pkg["narration"]["script_es"]
script_en = doc_pkg["narration"].get("script_en")

voices = generate_narration(
    script_es=script_es,
    script_en=script_en,
    work_dir=work_dir,
    video_id=slug,
    log_callback=log,
    presentation=doc_pkg.get("presentation"),
    topic_title=topic_title_es
)

voice_es_path = voices["es"]["path"]
log(f"✅ Locución ES generada: {voice_es_path.name} ({voice_es_path.stat().st_size / 1024 / 1024:.2f} MB)", 52)

if "en" in voices and voices["en"].get("path") and Path(voices["en"]["path"]).exists():
    voice_en_path = Path(voices["en"]["path"])
    log(f"✅ Locución EN generada: {voice_en_path.name} ({voice_en_path.stat().st_size / 1024 / 1024:.2f} MB)", 54)
else:
    voice_en_path = None

# 2. SUBTÍTULOS WHISPER (ES + EN)
log("📝 Paso 2/8: Whisper alineando subtítulos SRT...", 55)
srt_es = work_dir / "SUBTITULOS_ES.srt"
if not srt_es.exists() or srt_es.stat().st_size < 100:
    transcribe_audio(voice_es_path, output_srt=srt_es, language="es")
log(f"✅ Subtítulos ES generados: {srt_es.name} ({srt_es.stat().st_size} bytes)", 57)

srt_en = None
if voice_en_path:
    srt_en = work_dir / "SUBTITULOS_EN.srt"
    if not srt_en.exists() or srt_en.stat().st_size < 100:
        try:
            transcribe_audio(voice_en_path, output_srt=srt_en, language="en")
            log(f"✅ Subtítulos EN generados: {srt_en.name} ({srt_en.stat().st_size} bytes)", 58)
        except Exception as e_srten:
            log(f"⚠️ Whisper EN advertencia: {e_srten}", 58)

# 3. PACING DIRECTOR (PAUSAS SOLEMNES)
log("⏱️ Paso 3/8: Calibrando respiración cinematográfica y pausas...", 59)
try:
    auto_inject_documentary_pauses(
        voice_path=voice_es_path,
        srt_path=srt_es,
        topic_title=topic_title_es,
        log_callback=log
    )
    log("✅ Pacing ES calibrado con éxito.", 62)
except Exception as e_pacing:
    log(f"⚠️ Pacing advertencia: {e_pacing}", 62)

if voice_en_path and srt_en and srt_en.exists():
    try:
        auto_inject_documentary_pauses(
            voice_path=voice_en_path,
            srt_path=srt_en,
            topic_title=topic_title_en,
            log_callback=log
        )
        log("✅ Pacing EN calibrado con éxito.", 64)
    except Exception as e_pacing_en:
        log(f"⚠️ Pacing EN advertencia: {e_pacing_en}", 64)

# 4. GENERACIÓN DE PLANOS VISUALES (20 ESCENAS)
log("🎨 Paso 4/8: Generando planos visuales 16:9 Noir para 20 escenas...", 65)
scene_images = generate_scene_images(doc_pkg["scenes"], work_dir, video_id=slug)
log(f"✅ {len(scene_images)} imágenes visuales aseguradas.", 72)

# 5. MONTAJE MASTER Y EMPAQUETADO COMPLETO (ESPAÑOL)
folder_name = "2026-11-05_amd-vs-intel-monopolio-informatico"
out_final_dir_es = ROOT / "LISTOS_PARA_SUBIR" / "ES" / folder_name
out_final_dir_es.mkdir(parents=True, exist_ok=True)
final_video_file_es = out_final_dir_es / "VIDEO.mp4"

log(f"🎥 Paso 5/8: Ensamblando documental dinámico master (ES)...", 75)
produce_master_documentary(
    scenes=doc_pkg["scenes"],
    voice_path=voice_es_path,
    output_video_path=final_video_file_es,
    image_paths=scene_images,
    topic_title=topic_title_es,
    lang="es",
    subtitles_srt=srt_es,
    force_rebuild=True,
    log_callback=log
)
log(f"✅ Master documental ES completado: {final_video_file_es.stat().st_size / 1024 / 1024:.2f} MB", 88)

# 6. MINIATURAS MASTER-GRADE 16:9 (A/B/C)
log("🖼️ Paso 6/8: Generando pack de 3 miniaturas cinematográficas 16:9 (ES)...", 90)
punchlines_es = doc_pkg.get("youtube_metadata", {}).get("thumbnail_punchlines_es")

generate_thumbnail_pack(
    bg_image_path=scene_images[0] if scene_images else None,
    output_dir=out_final_dir_es,
    topic_title=topic_title_es,
    lang="es",
    custom_punchlines=punchlines_es,
    work_dir=work_dir,
    force_regenerate=True
)
log("✅ Pack de 3 miniaturas (MINIATURA_A, B, C) generado con éxito en ES.", 92)

# 7. FICHA DE YOUTUBE, GUION Y SUBTÍTULOS (ES)
log("📄 Paso 7/8: Redactando metadatos de YouTube y documentación completa...", 94)
yt_meta = doc_pkg.get("youtube_metadata") or {}
titles_list_es = yt_meta.get("titles_es") or [topic_title_es]
yt_data_es = {
    "titles": titles_list_es,
    "hook": yt_meta.get("hook_es", ""),
    "summary": yt_meta.get("summary_es", ""),
    "tags": yt_meta.get("tags_es", ["amd", "intel", "monopolio", "tecnologia", "documental"]),
    "pinned_comment": yt_meta.get("pinned_comment_es", ""),
    "chapters": yt_meta.get("chapters", [])
}
generate_long_form_block(out_final_dir_es / "SUBIR_A_YOUTUBE.md", yt_data_es, lang="es")

# Exportar Guion Completo formateado
guion_text = (
    f"=======================================================\n"
    f"MONOPOLIO CERO — GUION CINEMATOGRÁFICO OFICIAL\n"
    f"TEMA: {topic_title_es}\n"
    f"DURACIÓN: 12-13 MINUTOS (20 ESCENAS)\n"
    f"NARRADOR: VOZ OFICIAL MONOPOLIO CERO (ESTUDIO BROADCAST)\n"
    f"=======================================================\n\n"
    f"--- NARRACIÓN CONTINUA COMPLETA ---\n\n"
    f"{script_es}\n\n"
    f"=======================================================\n"
    f"--- DESGLOSE ESCENA POR ESCENA CON ACOTACIONES ---\n"
    f"=======================================================\n\n"
)
for sc in doc_pkg.get("scenes", []):
    guion_text += (
        f"ESCENA #{sc.get('id', 0)} [Acto {sc.get('act', 1)}] — ({sc.get('camera_motion', 'slow push')})\n"
        f"Visual: {sc.get('visual_description', '')}\n"
        f"Texto en pantalla: {sc.get('text_overlay', 'None')}\n"
        f"Efectos Foley: {', '.join(sc.get('foley_cues', []))}\n"
        f"Locución:\n\"{sc.get('narration_cue', sc.get('narration_es', ''))}\"\n\n"
        f"-------------------------------------------------------\n"
    )
(out_final_dir_es / "GUION_COMPLETO.txt").write_text(guion_text, encoding="utf-8")
with open(out_final_dir_es / "PAQUETE_DOCUMENTAL.json", "w", encoding="utf-8") as _jf:
    json.dump(doc_pkg, _jf, ensure_ascii=False, indent=2)

if srt_es.exists():
    shutil.copy2(srt_es, out_final_dir_es / "SUBTITULOS.srt")

# Extracción de Shorts
log("📱 Extrayendo 3 YouTube Shorts verticales...", 96)
try:
    generate_shorts_pack(
        master_video_path=final_video_file_es,
        shorts_data=doc_pkg.get("shorts_extracts", []),
        output_dir=out_final_dir_es / "shorts",
        related_long_title=titles_list_es[0],
        lang="es"
    )
    log("✅ Shorts verticales extraídos.", 97)
except Exception as e_sh:
    log(f"⚠️ Shorts advertencia: {e_sh}", 97)

# Kit de Producción Completo
log("📦 Paso 8/8: Clasificando y asegurando el kit de producción completo...", 98)
try:
    export_full_production_kit(
        work_dir=work_dir,
        out_final_dir=out_final_dir_es,
        doc_pkg=doc_pkg,
        lang="es",
        topic_title=topic_title_es,
        log_callback=log
    )
    log("✅ Kit de producción organizado.", 99)
except Exception as e_kit:
    log(f"⚠️ Kit de producción advertencia: {e_kit}", 99)

# Registrar tema en el cerebro
try:
    register_topic(
        title_es=topic_title_es,
        title_en=topic_title_en,
        slug=slug,
        category=category,
        summary=summary,
        entity="Intel"
    )
    log("🧠 Tema registrado en el Cerebro.", 100)
except Exception as e_brain:
    log(f"⚠️ Registro en cerebro: {e_brain}", 100)

print("\n" + "=" * 70)
print(f"🎉 ¡PRODUCCIÓN ES COMPLETADA CON ÉXITO!")
print(f"📁 Destino: {out_final_dir_es}")
print(f"📹 Video: {final_video_file_es} ({final_video_file_es.stat().st_size / 1024 / 1024:.2f} MB)")
print("=" * 70)

# 8. OPCIONAL: RENDER EN INGLÉS SI ESTÁ DISPONIBLE
if False and voice_en_path and srt_en and srt_en.exists():
    log("🎬 Iniciando versión en INGLÉS (Monopoly Zero)...", 100)
    out_final_dir_en = ROOT / "LISTOS_PARA_SUBIR" / "EN" / folder_name
    out_final_dir_en.mkdir(parents=True, exist_ok=True)
    final_video_file_en = out_final_dir_en / "VIDEO.mp4"
    try:
        produce_master_documentary(
            scenes=doc_pkg["scenes"],
            voice_path=voice_en_path,
            output_video_path=final_video_file_en,
            image_paths=scene_images,
            topic_title=topic_title_en,
            lang="en",
            subtitles_srt=srt_en,
            force_rebuild=True,
            log_callback=log
        )
        punchlines_en = doc_pkg.get("youtube_metadata", {}).get("thumbnail_punchlines_en")
        generate_thumbnail_pack(
            bg_image_path=scene_images[0] if scene_images else None,
            output_dir=out_final_dir_en,
            topic_title=topic_title_en,
            lang="en",
            custom_punchlines=punchlines_en,
            work_dir=work_dir,
            force_regenerate=True
        )
        titles_list_en = yt_meta.get("titles_en") or [topic_title_en]
        yt_data_en = {
            "titles": titles_list_en,
            "hook": yt_meta.get("hook_en", ""),
            "summary": yt_meta.get("summary_en", ""),
            "tags": yt_meta.get("tags_en", ["amd", "intel", "monopoly", "technology", "documentary"]),
            "pinned_comment": yt_meta.get("pinned_comment_en", ""),
            "chapters": yt_meta.get("chapters", [])
        }
        generate_long_form_block(out_final_dir_en / "SUBIR_A_YOUTUBE.md", yt_data_en, lang="en")
        shutil.copy2(srt_en, out_final_dir_en / "SUBTITULOS.srt")
        export_full_production_kit(
            work_dir=work_dir,
            out_final_dir=out_final_dir_en,
            doc_pkg=doc_pkg,
            lang="en",
            topic_title=topic_title_en,
            log_callback=log
        )
        log("🎉 Versión en INGLÉS completada con éxito.", 100)
    except Exception as e_en_prod:
        log(f"⚠️ Versión EN advertencia: {e_en_prod}")

print("🏁 TODAS LAS TAREAS FINALIZADAS.")
