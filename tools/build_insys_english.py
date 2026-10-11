"""Script especializado para generar el documental completo en INGLÉS para:
Insys Therapeutics (Dancers, Bribes and Fentanyl: The Insys Crime)
Genera:
1. Guion completo en inglés adaptado con Gemini.
2. Locución broadcast en inglés con Edge-TTS (ChristopherNeural) masterizada.
3. Subtítulos palabra por palabra en inglés (Whisper SRT).
4. Montaje cinematográfico master en 1080p (VIDEO.mp4).
5. Miniaturas A/B/C en inglés y ficha técnica SUBIR_A_YOUTUBE.md.
"""

import sys
import os
import json
import time
import asyncio
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

slug = "insys-therapeutics-fentanilo-crimen"
work_dir = ROOT / "work" / slug
pkg_file = work_dir / "doc_package.json"
out_final_dir = ROOT / "LISTOS_PARA_SUBIR" / "EN" / f"2026-10-06_{slug}"
out_final_dir.mkdir(parents=True, exist_ok=True)


def step1_generate_english_script():
    print("=" * 60)
    print("PASO 1: Generando Guion Completo en Inglés con Gemini...")
    print("=" * 60)
    with open(pkg_file, "r", encoding="utf-8") as f:
        pkg = json.load(f)

    script_es = pkg["narration"]["script_es"]
    topic = pkg.get("topic", {})
    topic_en = topic.get("title_en") or "Dancers, Bribes and Fentanyl: The Insys Crime"

    # Si ya tiene un guion en inglés largo (> 800 palabras), reutilizarlo
    curr_en = pkg["narration"].get("script_en", "")
    if len(curr_en.split()) >= 800:
        print(f"✅ Guion en inglés ya disponible en doc_package.json ({len(curr_en.split())} palabras).")
        return pkg, curr_en

    from modules.script import generate_gemini_content

    prompt = f"""You are the senior investigative documentary scriptwriter for 'MONOPOLY ZERO' (MagnatesMedia style).
Translate and adapt the following complete Spanish documentary narration into gripping, dark, cinematic American English:

DOCUMENTARY TOPIC: {topic_en}

ORIGINAL SPANISH SCRIPT:
{script_es}

CRITICAL RULES:
1. Translate and adapt EVERY SINGLE SCENE and ACT. Do NOT summarize or abbreviate.
2. Maintain the structure:
   - [PRESENTATION - COLD OPEN]
   - [TITLE PROCLAMATION]
   - [ACT 1 - THE ORIGIN]
   - [ACT 2 - THE ASCENT & THE CRACK]
   - [ACT 3 - THE CRASH & CONSEQUENCES]
   - [ACT 4 - POWER LESSONS & EPILOGUE]
3. Keep all sound effect markers [SFX: ...] exactly in place (braam, heartbeat, paper_tear, typewriter, impact, etc.).
4. Style: Gritty, corporate noir, investigative, clinical cynicism, devastating facts.
5. Minimum 1,500 words. Provide ONLY the continuous narration script in English."""

    resp = generate_gemini_content(contents=prompt, preferred_model="gemini-3.8-flash")
    script_en = resp.text.strip()
    words = len(script_en.split())
    print(f"✅ Guion en inglés generado con éxito: {words} palabras.")

    pkg["narration"]["script_en"] = script_en
    with open(pkg_file, "w", encoding="utf-8") as f:
        json.dump(pkg, f, ensure_ascii=False, indent=2)

    return pkg, script_en


def step2_generate_english_voice(script_en: str):
    print("\n" + "=" * 60)
    print("PASO 2: Verificando Locución en Inglés Broadcast...")
    print("=" * 60)
    mastered_voice = work_dir / "voice_en.mp3"
    if mastered_voice.exists() and mastered_voice.stat().st_size > 2000000:
        print(f"✅ Locución en inglés completa ya existente ({mastered_voice.stat().st_size // 1024} KB), reutilizando...")
        return mastered_voice

    from modules.voice import generate_voice_english
    print("🎙️ Sintetizando locución completa en inglés con ChristopherNeural...")
    generate_voice_english(script_en, mastered_voice, log_callback=print)
    print(f"✅ Locución en inglés generada: {mastered_voice} ({mastered_voice.stat().st_size // 1024} KB)")
    return mastered_voice


def step3_transcribe_subtitles(voice_path: Path):
    print("\n" + "=" * 60)
    print("PASO 3: Verificando Subtítulos en Inglés...")
    print("=" * 60)
    srt_en = work_dir / "SUBTITULOS_EN.srt"
    if srt_en.exists() and srt_en.stat().st_size > 2000:
        print(f"✅ Subtítulos sincronizados ya existentes ({srt_en.stat().st_size} bytes), reutilizando...")
        return srt_en

    from modules.transcribe import transcribe_audio
    print("⏱️ Transcribiendo con faster-whisper en inglés...")
    transcribe_audio(voice_path, output_srt=srt_en, language="en")
    print(f"✅ Subtítulos sincronizados: {srt_en} ({srt_en.stat().st_size} bytes)")
    return srt_en


def step4_assemble_documentary(pkg: dict, voice_path: Path, srt_en: Path):
    print("\n" + "=" * 60)
    print("PASO 4: Ensamblando Documental en Inglés (Suite Master)...")
    print("=" * 60)
    from modules.production import produce_master_documentary

    scenes = pkg["scenes"]
    topic = pkg.get("topic", {})
    topic_title = topic.get("title_en") or "Dancers, Bribes and Fentanyl: The Insys Crime"

    # Cargar imágenes de escenas existentes
    scene_images = []
    for sc in scenes:
        idx = sc["id"]
        img = work_dir / "images" / f"scene_{idx:03d}_a.jpg"
        if not img.exists():
            img = work_dir / "images" / f"scene_{idx:03d}.jpg"
        scene_images.append(img)

    final_video = out_final_dir / "VIDEO.mp4"
    t0 = time.time()

    produce_master_documentary(
        scenes=scenes,
        voice_path=voice_path,
        output_video_path=final_video,
        image_paths=scene_images,
        topic_title=topic_title,
        lang="en",
        subtitles_srt=srt_en,
        log_callback=print
    )

    print(f"✅ Video en inglés renderizado en {time.time()-t0:.1f}s: {final_video}")
    return final_video


def step5_metadata_and_thumbnails(pkg: dict):
    print("\n" + "=" * 60)
    print("PASO 5: Generando Miniaturas y Ficha SEO en Inglés...")
    print("=" * 60)
    from modules.thumbnail import generate_thumbnail_pack
    from modules.youtube_block import generate_long_form_block

    topic = pkg.get("topic", {})
    topic_en = topic.get("title_en") or "Dancers, Bribes and Fentanyl: The Insys Crime"

    # Seleccionar la mejor imagen base para miniatura
    bg_thumb = work_dir / "images" / "scene_001_a.jpg"
    if not bg_thumb.exists():
        bg_thumb = work_dir / "images" / "scene_001.jpg"

    punchlines_en = pkg.get("youtube_metadata", {}).get("thumbnail_punchlines_en")
    generate_thumbnail_pack(
        bg_image_path=bg_thumb,
        output_dir=out_final_dir,
        topic_title=topic_en,
        lang="en",
        custom_punchlines=punchlines_en
    )

    yt_meta = pkg.get("youtube_metadata", {})
    titles_list = yt_meta.get("titles_en") or [
        "The Fentanyl Empire: How Dancers and Doctors Built Insys",
        "Inside Insys: The Most Ruthless Pharma Crime in History",
        "Bribes, Strippers and Fentanyl: The Collapse of Insys Therapeutics"
    ]

    yt_data = {
        "titles": titles_list,
        "hook": yt_meta.get("hook_en") or "A legal pill 100 times stronger than morphine built on bribes and striptease.",
        "summary": yt_meta.get("summary_en") or "The investigative breakdown of how Insys Therapeutics bribed doctors and used exotic dancers to push fentanyl onto non-cancer patients, triggering the deadliest corporate crime in American history.",
        "tags": yt_meta.get("tags_en") or ["insys", "fentanyl", "pharma crime", "monopoly zero", "documentary", "john kapoor"],
        "pinned_comment": yt_meta.get("pinned_comment_en") or "Should pharmaceutical executives face life in prison for pushing lethal opioids? Share your thoughts below.",
        "chapters": yt_meta.get("chapters", [])
    }

    generate_long_form_block(out_final_dir / "SUBIR_A_YOUTUBE.md", yt_data, lang="en")

    # Generar FICHA_YOUTUBE_COPIAR.txt en inglés
    ficha_txt = f"""=======================================================
FICHA DE PUBLICACIÓN DIRECTA YOUTUBE — MONOPOLY ZERO
=======================================================
TÍTULO RECOMENDADO:
{titles_list[0]}

DESCRIPCIÓN COMPLETA:
{yt_data['hook']}

{yt_data['summary']}

TIMESTAMPS / CAPÍTULOS:
00:00 - The Closed-Door Secret
01:20 - The Billion Dollar Spray
04:50 - The Stripper Sales Force
08:15 - The FBI & Federal Raids
10:30 - The Historic Conviction

COMENTARIO FIJADO (PINNED COMMENT):
{yt_data['pinned_comment']}

ETIQUETAS / TAGS:
{', '.join(yt_data['tags'])}
"""
    (out_final_dir / "FICHA_YOUTUBE_COPIAR.txt").write_text(ficha_txt, encoding="utf-8")

    # Copiar guion completo en inglés
    script_en = pkg["narration"]["script_en"]
    guion_txt = f"""=======================================================
MONOPOLY ZERO — OFFICIAL CINEMATIC SCRIPT
TOPIC: {topic_en}
=======================================================

{script_en}
"""
    (out_final_dir / "GUION_COMPLETO.txt").write_text(guion_txt, encoding="utf-8")

    # Copiar carpetas organizadas
    for folder_name in ["1_AUDIO", "2_IMAGENES", "4_SUBTITULOS"]:
        (out_final_dir / folder_name).mkdir(exist_ok=True)

    import shutil
    shutil.copy2(work_dir / "voice_en.mp3", out_final_dir / "1_AUDIO" / "LOCUCION_EN_MASTER.mp3")
    shutil.copy2(work_dir / "SUBTITULOS_EN.srt", out_final_dir / "4_SUBTITULOS" / "SUBTITULOS_EN.srt")
    for img_f in (work_dir / "images").glob("*.jpg"):
        shutil.copy2(img_f, out_final_dir / "2_IMAGENES" / img_f.name)

    print("✅ Miniaturas, ficha SEO y documentación en inglés generadas.")


def main():
    print(f"🚀 INICIANDO PRODUCCIÓN DE LA VERSIÓN EN INGLÉS: {slug}")
    pkg, script_en = step1_generate_english_script()
    voice_path = step2_generate_english_voice(script_en)
    srt_en = step3_transcribe_subtitles(voice_path)
    final_video = step4_assemble_documentary(pkg, voice_path, srt_en)
    step5_metadata_and_thumbnails(pkg)
    print("\n" + "=" * 60)
    print(f"🎉 ¡PRODUCCIÓN EN INGLÉS COMPLETADA EXITOSAMENTE!")
    print(f"📁 Destino: {out_final_dir}")
    print("=" * 60)


if __name__ == "__main__":
    main()
