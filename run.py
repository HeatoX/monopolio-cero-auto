"""EJECUTOR MAESTRO — MONOPOLIO CERO / MONOPOLY ZERO.
CLI principal para la fábrica automatizada de documentales cinematográficos.

Uso:
  python run.py ideas                      # Propone temas nuevos sin repetir
  python run.py largo --tema "ASML"        # Genera documental completo + Shorts + Miniaturas
  python run.py largo --tema "ASML" --preview  # Modo prueba ultra-económico (~0.02 USD)
  python run.py creditos                   # Resumen de créditos y saldo usado
  python run.py status                     # Historial de videos producidos
"""

import sys
import argparse
import shutil
from datetime import datetime
from pathlib import Path

import os
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

FFMPEG_BIN = r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]

from brain.brain import (
    check_topic_similarity, register_topic, log_credit_usage,
    get_credit_summary, get_db
)


def cmd_ideas(args):
    print("\n🧠 Consultando al Cerebro de Monopolio Cero...")
    from modules.script import generate_gemini_content, safe_json_loads

    prompt = """Propón 10 temas documentales de máximo impacto para 'MONOPOLIO CERO'.
Enfoque: Imperios invisibles, monopolios silenciosos, guerras tecnológicas modernas y secretos de alta finanza.
Ejemplos de calidad: TSMC, ASML, Cargill, BlackRock, Glencore, la guerra de los cables submarinos, SWIFT.

Responde ÚNICAMENTE en JSON con una lista:
[
  {"title_es": "...", "title_en": "...", "category": "Tecnología / Geopolítica / Finanzas", "summary": "1 línea de sinopsis"}
]"""

    resp = generate_gemini_content(contents=prompt, json_mode=True, temperature=0.7)
    ideas = safe_json_loads(resp.text)

    print("\n=================== IDEAS INÉDITAS PROPUESTAS ===================")
    for i, it in enumerate(ideas, 1):
        is_dup, match, score = check_topic_similarity(it["title_es"])
        status = f"⚠️ [REPETIDO con {match}]" if is_dup else "✅ [INÉDITO Y DISPONIBLE]"
        print(f"{i:2d}. {it['title_es']} ({it['category']}) -> {status}")
        print(f"    EN: {it['title_en']}")
        print(f"    Sinopsis: {it['summary']}\n")


def cmd_creditos(args):
    print("\n📊 ================= CONSUMO DE CRÉDITOS Y COSTOS =================")
    summary = get_credit_summary()
    if not summary:
        print("Aún no hay consumo registrado en el cerebro SQLite.")
    else:
        for s in summary:
            print(f"- {s['service'].upper()}: {s['total_units']:.0f} {s['unit_type']} (~${s['total_usd']:.2f} USD)")
    print("=================================================================\n")


def cmd_status(args):
    conn = get_db()
    rows = conn.execute("SELECT slug, title_es, status, created_at FROM topics ORDER BY id DESC LIMIT 15").fetchall()
    print("\n📂 ================= ESTADO DE DOCUMENTALES =================")
    for r in rows:
        print(f"[{r['status'].upper():10s}] {r['title_es']} ({r['slug']}) - {r['created_at']}")
    print("============================================================\n")


def cmd_largo(args):
    tema = args.tema
    preview = args.preview
    idioma = args.idioma or "ambos"

    print(f"\n🎬 Iniciando producción documental: '{tema}' (Preview: {preview}, Idioma: {idioma})")

    # 1. Chequeo de duplicados en el cerebro
    is_dup, match, score = check_topic_similarity(tema)
    if is_dup and not preview:
        print(f"⚠️ ALERTA: El tema colisiona con un documental existente: '{match}' (Similitud: {score:.2f}).")
        is_headless = os.getenv("FREE_CLOUD_MODE", "").strip() in {"1", "true", "yes"} or not sys.stdin.isatty()
        if is_headless:
            print("☁️ Modo cloud no interactivo: continuando sin pedir confirmación por consola.")
        else:
            confirm = input("¿Deseas continuar de todas formas? (s/N): ").strip().lower()
            if confirm != "s":
                print("Operación cancelada para evitar videos repetidos.")
                return

    # 2. Generación del paquete documental con Gemini Pro
    print("📝 Generando guion cinematográfico, shot list y prompts visuales...")
    from modules.script import generate_documentary_package
    from modules.voice import generate_narration
    from modules.transcribe import transcribe_audio
    from modules.images import generate_scene_images
    from modules.animate import animate_all_scenes
    from modules.assemble import assemble_documentary
    from modules.thumbnail import generate_thumbnail_pack
    from modules.shorts import generate_shorts_pack
    from modules.youtube_block import generate_long_form_block
    doc_pkg = generate_documentary_package(tema, target_minutes=12, preview_only=preview)
    topic_data = doc_pkg["topic"]
    slug = topic_data.get("slug", "doc_" + datetime.now().strftime("%Y%m%d_%H%M"))
    today_str = datetime.now().strftime("%Y-%m-%d")

    # Registrar en base de datos
    register_topic(
        title_es=topic_data["title_es"],
        title_en=topic_data["title_en"],
        slug=slug,
        category=topic_data.get("category", "General"),
        summary=topic_data.get("summary", ""),
        status="preview" if preview else "completed"
    )

    work_dir = ROOT / "work" / slug
    work_dir.mkdir(parents=True, exist_ok=True)

    print(f"✅ Guion completado: {len(doc_pkg['scenes'])} escenas planificadas.")
    print(f"👁️ Gancho inicial (Cold Open): {doc_pkg['scenes'][0].get('narration_cue', '')[:120]}...\n")

    # MODO PREVIEW ECONÓMICO
    if preview:
        print("🔬 Modo PREVIEW activo: Generando 4 imágenes Flux de prueba para calibrar estilo...")
        sample_imgs = generate_scene_images(doc_pkg["scenes"], work_dir, video_id=slug, preview_only=True)
        print(f"✅ Preview listo en: {work_dir}")
        print("Revisa el guion y las 4 imágenes de muestra. Para producir el video final, corre:")
        print(f'  python run.py largo --tema "{tema}"')
        return

    # 3. Locución con ElevenLabs (ES) / Gemini Orus / Edge-TTS (EN)
    print("🎙️ Generando narración de voz...")
    voices = generate_narration(
        script_es=doc_pkg["narration"]["script_es"],
        script_en=doc_pkg["narration"].get("script_en") if idioma in ("en", "ambos") else None,
        work_dir=work_dir,
        video_id=slug,
        presentation=doc_pkg.get("presentation"),
        topic_title=topic_data.get("title_es") or tema
    )

    # 4. Transcripción y subtítulos con Whisper
    print("⏱️ Generando alineación temporal y subtítulos SRT...")
    srt_es = work_dir / "SUBTITULOS_ES.srt"
    transcribe_audio(voices["es"]["path"], output_srt=srt_es, language="es")

    try:
        from modules.production.audio_pacer import auto_inject_documentary_pauses
        auto_inject_documentary_pauses(
            voice_path=voices["es"]["path"],
            srt_path=srt_es,
            topic_title=topic_data.get("title_es") or tema,
            log_callback=print
        )
    except Exception as _e_pacer:
        print(f"⚠️ Pacing Director aviso: {_e_pacer}")

    srt_en = None
    if idioma in ("en", "ambos") and "en" in voices:
        srt_en = work_dir / "SUBTITULOS_EN.srt"
        try:
            transcribe_audio(voices["en"]["path"], output_srt=srt_en, language="en")
        except Exception as e_tr:
            print(f"⚠️ Transcripción EN falló: {e_tr}")
            srt_en = None

    # 5. Generación de imágenes con Replicate Flux
    print("🎨 Generando planos visuales 16:9 con Replicate Flux...")
    scene_images = generate_scene_images(doc_pkg["scenes"], work_dir, video_id=slug)

    # Lista de idiomas a montar
    langs_to_process = ["es"] if idioma == "es" else (["en"] if idioma == "en" else ["es", "en"])

    for lang in langs_to_process:
        lang_upper = lang.upper()
        folder_name = f"{today_str}_{slug}"
        out_final_dir = ROOT / "LISTOS_PARA_SUBIR" / lang_upper / folder_name
        out_final_dir.mkdir(parents=True, exist_ok=True)

        voice_file = voices[lang]["path"]
        final_video_file = out_final_dir / "VIDEO.mp4"
        current_srt = srt_es if lang == "es" else (srt_en if srt_en and srt_en.exists() else None)

        # 6. Montaje MASTER con pipeline cinematográfico moderno
        print(f"\n🎬 [{lang_upper}] Montaje con Suite de Producción Cinematográfica (master_director)...")
        try:
            from modules.production import produce_master_documentary
            cur_title = topic_data.get(f"title_{lang}", tema)
            produce_master_documentary(
                scenes=doc_pkg["scenes"],
                voice_path=Path(voice_file),
                output_video_path=final_video_file,
                image_paths=[Path(p) for p in scene_images] if scene_images else [],
                topic_title=cur_title,
                lang=lang,
                subtitles_srt=current_srt,
                log_callback=print
            )
        except Exception as e_master:
            import traceback
            print(f"⚠️ Suite de Producción falló: {e_master}")
            traceback.print_exc()
            print("⚠️ Intentando pipeline legacy como fallback...")
            try:
                from modules.assemble import get_audio_duration
                dur_voice = get_audio_duration(voice_file)
                scene_clips = animate_all_scenes(
                    doc_pkg["scenes"], scene_images, work_dir,
                    video_id=slug, voice_duration_sec=dur_voice
                )
                assemble_documentary(scene_clips, voice_file, final_video_file, lang=lang)
            except Exception as e_legacy:
                print(f"❌ Pipeline legacy también falló: {e_legacy}")
                traceback.print_exc()
                continue

        # 7. Miniaturas de alto impacto A/B/C
        print(f"🖼️ Creando paquete de 3 miniaturas A/B/C en [{lang_upper}]...")
        bg_for_thumb = scene_images[0] if scene_images else (ROOT / "assets" / "logos" / f"logo_{lang}.png")
        punchlines = doc_pkg.get("youtube_metadata", {}).get(f"thumbnail_punchlines_{lang}")
        generate_thumbnail_pack(bg_for_thumb, out_final_dir, topic_title=topic_data.get(f"title_{lang}", tema), lang=lang, custom_punchlines=punchlines, work_dir=work_dir)

        # 8. Bloque completo de subida a YouTube
        print(f"📋 Generando ficha de subida SUBIR_A_YOUTUBE.md...")
        yt_meta = doc_pkg.get("youtube_metadata", {})
        yt_data = {
            "titles": yt_meta.get(f"titles_{lang}", [tema]),
            "hook": yt_meta.get(f"hook_{lang}", ""),
            "summary": yt_meta.get(f"summary_{lang}", ""),
            "tags": yt_meta.get(f"tags_{lang}", []),
            "pinned_comment": yt_meta.get(f"pinned_comment_{lang}", ""),
            "chapters": yt_meta.get("chapters", [])
        }
        generate_long_form_block(out_final_dir / "SUBIR_A_YOUTUBE.md", yt_data, lang=lang)

        _is_cloud = os.getenv("FREE_CLOUD_MODE", "").strip() in {"1", "true", "yes"}

        # 9. Paquete de YouTube Shorts 9:16 (en modo cloud los Shorts tienen su propio cron dedicado)
        if not _is_cloud:
            print(f"📱 Extrayendo YouTube Shorts verticales en [{lang_upper}]...")
            shorts_dir = out_final_dir / "shorts"
            generate_shorts_pack(
                master_video_path=final_video_file,
                shorts_data=doc_pkg.get("shorts_extracts", []),
                output_dir=shorts_dir,
                related_long_title=yt_meta.get(f"titles_{lang}", [tema])[0] if yt_meta.get(f"titles_{lang}") else tema,
                lang=lang
            )

        # Copiar subtítulos
        src_srt = srt_es if lang == "es" else srt_en
        if src_srt and Path(src_srt).exists():
            shutil.copy2(src_srt, out_final_dir / "SUBTITULOS.srt")

        # 10. Enjambre Autónomo de Control de Calidad (en modo cloud se omite para no exceder timeout de Actions)
        if not _is_cloud:
            try:
                from modules.qa_swarm import run_full_qa_swarm
                print(f"\n🐝 Desplegando Enjambre de Control de Calidad (9 Agentes) para [{lang_upper}]...")
                run_full_qa_swarm(
                    work_dir=work_dir,
                    export_dir=out_final_dir,
                    topic_title=topic_data.get(f"title_{lang}", tema),
                    log_callback=print
                )
            except Exception as e_qa:
                print(f"⚠️ QA Swarm error: {e_qa}")

        print(f"\n🎉 DOCUMENTAL LISTO PARA SUBIR [{lang_upper}]:")
        print(f"👉 Carpeta: {out_final_dir}")

    # Limpieza de temporales
    try:
        shutil.rmtree(work_dir)
        print("🧹 Archivos temporales de render purgados para ahorrar espacio en disco.")
    except Exception:
        pass

    print("\n✅ Producción finalizada exitosamente.")


def cmd_enjambre(args):
    print("\n🐝 Desplegando Enjambre de Agentes Autónomos...")
    from modules.swarm import run_swarm_selection
    res = run_swarm_selection()
    args.tema = res["topic"]["title_es"]
    print(f"\n🎯 Tema ganador consensuado por el enjambre: '{args.tema}'\n")
    cmd_largo(args)


def main():
    parser = argparse.ArgumentParser(description="MONOPOLIO CERO / MONOPOLY ZERO Engine")
    subparsers = parser.add_subparsers(dest="command")

    # Enjambre
    p_enjambre = subparsers.add_parser("enjambre", help="Activa el enjambre de agentes en piloto automático")
    p_enjambre.add_argument("--idioma", type=str, choices=["es", "en", "ambos"], default="es")
    p_enjambre.add_argument("--preview", action="store_true", help="Modo prueba económico")

    # Ideas
    subparsers.add_parser("ideas", help="Propone temas documentales inéditos")

    # Creditos
    subparsers.add_parser("creditos", help="Muestra el saldo y uso de créditos")

    # Status
    subparsers.add_parser("status", help="Muestra el estado de la base de datos")

    # Largo
    p_largo = subparsers.add_parser("largo", help="Genera un documental largo")
    p_largo.add_argument("--tema", type=str, required=True, help="Tema del documental")
    p_largo.add_argument("--idioma", type=str, choices=["es", "en", "ambos"], default="es")
    p_largo.add_argument("--preview", action="store_true", help="Modo prueba económico")

    # Short Rápido Independiente
    p_short = subparsers.add_parser("short_rapido", help="Genera un Short vertical independiente de 45 segundos")
    p_short.add_argument("--tema", type=str, required=True, help="Tema del Short")
    p_short.add_argument("--idioma", type=str, choices=["es", "en"], default="es")

    args = parser.parse_args()

    if args.command == "short_rapido":
        from modules.shorts import generate_independent_short
        from datetime import datetime
        slug = f"short_{datetime.now().strftime('%Y%m%d_%H%M')}"
        out_d = ROOT / "LISTOS_PARA_SUBIR" / args.idioma.upper() / slug
        generate_independent_short(args.tema, out_d, lang=args.idioma)
    elif args.command == "enjambre":
        cmd_enjambre(args)
    elif args.command == "ideas":
        cmd_ideas(args)
    elif args.command == "creditos":
        cmd_creditos(args)
    elif args.command == "status":
        cmd_status(args)
    elif args.command == "largo":
        cmd_largo(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
