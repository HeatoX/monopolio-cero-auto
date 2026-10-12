"""PANEL DE CONTROL PROFESIONAL — MONOPOLIO CERO / MONOPOLY ZERO.
Servidor web local visual (Flask) para operar todo el canal con un clic.
"""

import os
import sys
import json
_json = json
import re
import time
import unicodedata
import shutil
import threading
import webbrowser
from datetime import datetime
from pathlib import Path

# Asegurar codificación UTF-8 en consola de Windows
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

FFMPEG_BIN = r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]

from flask import Flask, jsonify, request, send_from_directory, render_template_string
from dotenv import load_dotenv, set_key

ROOT = Path(__file__).resolve().parent
ENV_FILE = ROOT / "config" / ".env"
CONFIG_DIR = ROOT / "config"

app = Flask(__name__)

# Estado global de la tarea de producción
CURRENT_TASK = {
    "is_running": False,
    "is_paused": False,
    "auto_pause": True,
    "progress": 0,
    "step": "Inactivo",
    "log": [],
    "error": None,
    "finished": False,
    "start_time": None,
    "elapsed_sec": 0,
    "eta_sec": 0,
    "runway_heroes": [],
    "work_slug": "",
}


def add_log(msg: str, progress: int = None):
    import time as _t
    global CURRENT_TASK
    CURRENT_TASK["log"].append(msg)
    CURRENT_TASK["step"] = msg
    if progress is not None:
        CURRENT_TASK["progress"] = progress
    # Calcular elapsed y ETA
    st = CURRENT_TASK.get("start_time")
    if st:
        elapsed = _t.time() - st
        CURRENT_TASK["elapsed_sec"] = int(elapsed)
        p = CURRENT_TASK["progress"]
        if p > 0 and p < 100:
            CURRENT_TASK["eta_sec"] = int(elapsed * (100 - p) / p)
        elif p >= 100:
            CURRENT_TASK["eta_sec"] = 0


def run_production_thread(tema: str, idioma: str, preview: bool, auto_pause: bool = True, voice_id: str = None, force_new: bool = False):
    import time as _t
    global CURRENT_TASK
    CURRENT_TASK["is_running"] = True
    CURRENT_TASK["is_paused"] = False
    CURRENT_TASK["auto_pause"] = auto_pause
    CURRENT_TASK["progress"] = 3
    CURRENT_TASK["step"] = "Desplegando enjambre de agentes..."
    CURRENT_TASK["log"] = []
    CURRENT_TASK["error"] = None
    CURRENT_TASK["finished"] = False
    CURRENT_TASK["start_time"] = _t.time()
    CURRENT_TASK["elapsed_sec"] = 0
    CURRENT_TASK["eta_sec"] = 0

    try:
        from modules.asset_tracker import tracker
        tracker.reset()
        from brain.brain import check_topic_similarity, register_topic
        from modules.swarm import run_swarm_selection
        from modules.script import generate_documentary_package
        from modules.voice import generate_narration
        from modules.transcribe import transcribe_audio
        from modules.images import generate_scene_images

        # Si el tema es automático o vacío, el enjambre investiga y selecciona el mejor caso
        swarm_entity = None
        if not tema or tema == "AUTO_SWARM":
            add_log("🐝 Activando Enjambre de Agentes (4 Scouts + Jurado Estratega/Crítico + Cerebro)...", 5)
            swarm_res = run_swarm_selection(log_callback=add_log)
            tema = swarm_res["topic"]["title_es"]
            swarm_entity = swarm_res["topic"].get("entity")
            add_log(f"🎯 Tema de consenso aprobado por el Enjambre: '{tema}'", 15)
        from modules.animate import animate_all_scenes
        from modules.assemble import assemble_documentary
        from modules.thumbnail import generate_thumbnail_pack
        from modules.shorts import generate_shorts_pack
        from modules.youtube_block import generate_long_form_block
        from datetime import datetime
        import shutil

        # Modo Short Rápido Independiente (45 segundos en 9:16 nativo)
        if preview is False and CURRENT_TASK.get("mode", "completo") == "short_solo":
            from modules.shorts import generate_independent_short
            slug_topic = "".join(c for c in unicodedata.normalize("NFD", str(tema)) if unicodedata.category(c) != "Mn")
            slug_topic = re.sub(r'[^a-z0-9]+', '-', slug_topic.lower()).strip('-')[:35]
            today_s = datetime.now().strftime("%Y-%m-%d")
            slug = f"{today_s}_short_{slug_topic or 'viral'}"
            
            if idioma in ("ambos", "both", "all"):
                add_log("🌐 Modo DUAL activo: Produciendo Shorts en ESPAÑOL e INGLÉS con los mismos visuales reales...", 10)
                from modules.shorts_pro_engine import produce_dual_pro_shorts
                produce_dual_pro_shorts(tema, log_callback=add_log)
                add_log("🎉 ¡Shorts en Español e Inglés completados y listos para subir!", 100)
            else:
                out_final_dir = ROOT / "LISTOS_PARA_SUBIR" / idioma.upper() / slug
                generate_independent_short(tema, out_final_dir, lang=idioma, log_callback=add_log)
                add_log(f"🎉 ¡Short vertical [{idioma.upper()}] completado y listo para subir!", 100)

            CURRENT_TASK["finished"] = True
            CURRENT_TASK["is_running"] = False
            return

        # 2. Reanudar o Generar Guion de Documental Largo (13-15 minutos)
        existing_pkg = None
        if not force_new:
            for cand_dir in (ROOT / "work").glob("*"):
                if cand_dir.is_dir() and (cand_dir / "doc_package.json").exists():
                    # Si el proyecto ya fue completado previamente (tiene final_documentary_es.mp4), NO reanudar: se preserva intacto y se inicia una producción nueva
                    if (cand_dir / "final_documentary_es.mp4").exists() or (cand_dir / "final_video_es.mp4").exists():
                        continue
                    try:
                        with open(cand_dir / "doc_package.json", "r", encoding="utf-8") as f_cand:
                            cand_data = json.load(f_cand)
                            cand_title = cand_data.get("topic", {}).get("title_es") or cand_data.get("title", "")
                            t_norm = re.sub(r'[^a-z0-9]+', '', (tema or "").lower())
                            c_norm = re.sub(r'[^a-z0-9]+', '', (cand_title or "").lower())
                            d_norm = re.sub(r'[^a-z0-9]+', '', cand_dir.name.lower())
                            if cand_title and t_norm and (c_norm in t_norm or t_norm in c_norm or d_norm in t_norm or t_norm in d_norm):
                                existing_pkg = (cand_data, cand_dir)
                                break
                    except Exception:
                        pass

        if existing_pkg:
            doc_pkg, work_dir = existing_pkg
            slug = work_dir.name
            topic = doc_pkg.get("topic", {})
            add_log(f"🔄 Reanudando proyecto en progreso: '{slug}'...", 25)
        else:
            add_log("📝 Gemini AI: redactando guion cinematográfico (13-15 min, 28 escenas clave)...", 25)
            doc_pkg = generate_documentary_package(tema, target_minutes=14, preview_only=preview)
            topic = doc_pkg["topic"]
            slug = topic.get("slug", "doc_" + datetime.now().strftime("%Y%m%d_%H%M"))
            work_dir = ROOT / "work" / slug
            if work_dir.exists() and ((work_dir / "final_documentary_es.mp4").exists() or (work_dir / "final_video_es.mp4").exists()):
                slug = f"{slug}_{datetime.now().strftime('%Y%m%d_%H%M')}"
                work_dir = ROOT / "work" / slug
            work_dir.mkdir(parents=True, exist_ok=True)
            with open(work_dir / "doc_package.json", "w", encoding="utf-8") as f_pkg:
                json.dump(doc_pkg, f_pkg, ensure_ascii=False, indent=2)

        # 2a. PERFILADO TEMÁTICO Y BIBLIA VISUAL AUTOMÁTICA (Cero Hardcoding Universal)
        from modules.topic_profiler import get_or_create_topic_profile
        topic_title_init = doc_pkg.get("topic", {}).get("title_es") or doc_pkg.get("title", tema)
        topic_profile = get_or_create_topic_profile(topic_title_init, doc_pkg.get("scenes", []), work_dir, log_callback=add_log)

        # 2b. ENJAMBRE DE 1.000 AGENTES: Auditoría Forense y Blindaje Visual
        already_audited = any(sc.get("prompt_flux") for sc in doc_pkg.get("scenes", []))
        try:
            if not already_audited:
                add_log("🐝 Enjambre de 1.000 Agentes: Convocando Asamblea General para auditar fidelidad y vetar clichés...", 30)
                from modules.swarm_director import run_swarm_visual_direction
                doc_pkg["scenes"] = run_swarm_visual_direction(
                    topic_title=doc_pkg.get("topic", {}).get("title_es") or doc_pkg.get("title", tema),
                    synopsis=doc_pkg.get("synopsis", ""),
                    scenes=doc_pkg["scenes"],
                    log_callback=add_log
                )
                with open(work_dir / "doc_package.json", "w", encoding="utf-8") as f_pkg:
                    json.dump(doc_pkg, f_pkg, ensure_ascii=False, indent=2)
                add_log(f"💎 Enjambre: {len(doc_pkg['scenes'])} escenas certificadas con prompts 35mm hiper-específicos.", 38)
            else:
                add_log(f"💎 Enjambre: {len(doc_pkg.get('scenes', []))} escenas ya certificadas previamente en caché.", 38)

            # 2c. DESCARGA ACTIVA DEL ENJAMBRE: Metraje documental real y fotos de archivo
            if not preview:
                try:
                    from modules.swarm_director import swarm_prefetch_authentic_visuals
                    doc_pkg["scenes"] = swarm_prefetch_authentic_visuals(
                        scenes=doc_pkg["scenes"],
                        work_dir=work_dir,
                        log_callback=add_log
                    )
                    with open(work_dir / "doc_package.json", "w", encoding="utf-8") as f_pkg:
                        json.dump(doc_pkg, f_pkg, ensure_ascii=False, indent=2)
                except Exception as e_pref:
                    print(f"[app] WARN prefetch visuales: {e_pref}")
        except Exception as e_swarm:
            add_log(f"⚠️ [Enjambre]: Error no fatal en auditoría ({e_swarm}). Continuando...")


        if preview:
            add_log("🎨 Modo Vista Previa: generando 4 imágenes de prueba con Flux...", 60)
            generate_scene_images(doc_pkg["scenes"], work_dir, video_id=slug, preview_only=True)
            add_log("✅ Vista Previa completada con éxito. Revisa el guion y el estilo.", 100)
            CURRENT_TASK["finished"] = True
            CURRENT_TASK["is_running"] = False
            return

        # 3. Voz y Narración (Español + Inglés — SIEMPRE para ambos canales)
        if True:
            curr_en = doc_pkg["narration"].get("script_en", "")
            if len(curr_en.split()) < 500 or curr_en.strip() in ("...", ""):
                add_log("🌐 Generando adaptación cinematográfica oficial en INGLÉS del guion completo...", 39)
                from modules.script import generate_gemini_content
                prompt_en = f"""You are the master narrator and scriptwriter for 'MONOPOLY ZERO' (Netflix / Discovery Channel documentary style).
Translate and adapt the following complete Spanish documentary narration into gripping, dramatic, natural American English:
TOPIC: {doc_pkg.get("topic", {}).get("title_en", tema)}

ORIGINAL SPANISH SCRIPT:
{doc_pkg['narration']['script_es']}

CRITICAL REQUIREMENTS:
- Netflix / HBO / Discovery Channel continuous investigative documentary style.
- STRICTLY FORBIDDEN to include or speak theatrical act labels like 'ACT 1', 'ACT 2', 'Chapter 1'. The narrative flows seamlessly.
- Match the presentation structure: [PRESENTATION], [TITLE PROCLAMATION], followed by the continuous investigative narrative and final epilogue.
- Keep all sound effect markers [SFX: ...] exactly in place.
- Style: Corporate noir, investigative, clinical cynicism, devastating facts.
- Minimum 1,500 words. Provide ONLY the continuous narration text in English."""
                try:
                    resp_en = generate_gemini_content(contents=prompt_en)
                    if len(resp_en.text.strip().split()) > 500:
                        doc_pkg["narration"]["script_en"] = resp_en.text.strip()
                        with open(work_dir / "doc_package.json", "w", encoding="utf-8") as f_pkg:
                            json.dump(doc_pkg, f_pkg, ensure_ascii=False, indent=2)
                except Exception as e_en:
                    print(f"[app] Error adaptando guion EN: {e_en}")

        add_log("🎙️ ElevenLabs: sintetizando locución documental con Director de Casting Vocal (ES + EN)...", 40)
        voices = generate_narration(
            script_es=doc_pkg["narration"]["script_es"],
            script_en=doc_pkg["narration"].get("script_en"),
            work_dir=work_dir,
            video_id=slug,
            voice_id_es=voice_id,
            log_callback=add_log,
            presentation=doc_pkg.get("presentation"),
            topic_title=doc_pkg.get("topic", {}).get("title_es") or doc_pkg.get("title", tema)
        )

        # 4. Transcripción Whisper
        add_log("⏱️ Whisper: alineando palabras y subtítulos SRT...", 55)
        srt_es = work_dir / "SUBTITULOS_ES.srt"
        transcribe_audio(voices["es"]["path"], output_srt=srt_es, language="es")
        srt_en = None
        if "en" in voices and voices["en"].get("path") and Path(voices["en"]["path"]).exists():
            try:
                srt_en = work_dir / "SUBTITULOS_EN.srt"
                transcribe_audio(voices["en"]["path"], output_srt=srt_en, language="en")
            except Exception as e_srt:
                print(f"[app] WARN Whisper EN: {e_srt}")

        # 4b. Inyección Automática de Pausas Dramáticas y Respiración Cinematográfica (ES + EN)
        try:
            from modules.production.audio_pacer import auto_inject_documentary_pauses
            add_log("🌬️ [Pacing Director]: Calibrando pausas dramáticas de silencio y respiración musical...", 58)
            auto_inject_documentary_pauses(
                voice_path=voices["es"]["path"],
                srt_path=srt_es,
                topic_title=topic.get("title_es", tema),
                log_callback=add_log
            )
            if "en" in voices and voices["en"].get("path") and srt_en and srt_en.exists():
                auto_inject_documentary_pauses(
                    voice_path=voices["en"]["path"],
                    srt_path=srt_en,
                    topic_title=topic.get("title_en", tema),
                    log_callback=add_log
                )
        except Exception as e_pacing:
            print(f"[app] WARN Pacing Director: {e_pacing}")

        # 5. Imágenes Flux
        add_log(f"🎨 Replicate Flux: generando {len(doc_pkg['scenes'])} planos visuales 16:9 Noir...", 70)
        scene_images = generate_scene_images(doc_pkg["scenes"], work_dir, video_id=slug)

        # Guardar info de escenas héroe para upload manual a Runway web
        hero_scenes = [sc for sc in doc_pkg['scenes'] if sc.get('is_hero_runway', False)]
        if not hero_scenes:
            # Si no hay héroes marcados, elegir las 6 más importantes (Cold Open + climax)
            hero_indices = [0, 1, len(doc_pkg['scenes'])//3, len(doc_pkg['scenes'])//2, int(len(doc_pkg['scenes'])*0.7), len(doc_pkg['scenes'])-2]
            hero_scenes = [doc_pkg['scenes'][i] for i in hero_indices if i < len(doc_pkg['scenes'])]
        runway_heroes_data = []
        for sc in hero_scenes[:6]:
            idx = sc['id'] - 1
            img_path = scene_images[idx] if idx < len(scene_images) else None
            runway_heroes_data.append({
                'scene_id': sc['id'],
                'image_path': str(img_path) if img_path else None,
                'image_url': f'/work_files/{slug}/images/scene_{sc["id"]:03d}_a.jpg',
                'prompt': f"Cinematic documentary shot: {sc.get('visual_description', sc.get('prompt_flux', ''))}. Slow dramatic camera movement, moody noir lighting, atmospheric depth of field, film grain.",
                'narration_preview': sc.get('narration_es', '')[:100],
                'duration_hint': '5 seconds'
            })
        heroes_file = work_dir / 'runway_heroes.json'
        with open(heroes_file, 'w', encoding='utf-8') as f:
            json.dump({'slug': slug, 'heroes': runway_heroes_data}, f, ensure_ascii=False, indent=2)
        CURRENT_TASK['runway_heroes'] = runway_heroes_data
        CURRENT_TASK['work_slug'] = slug

        # Si auto_pause está activado, pausar aquí para permitir al usuario subir videos de Runway / Kling / Pavo
        if CURRENT_TASK.get('auto_pause', True) and not preview:
            CURRENT_TASK['is_paused'] = True
            CURRENT_TASK['step'] = "⏸️ EN PAUSA: Esperando clips de video en las tarjetas de abajo..."
            add_log("⏸️ PRODUCCIÓN EN PAUSA: Visuales generados. Sube tus clips de Runway/Kling/Pavo en las tarjetas de abajo. Cuando termines, pulsa '▶ CONTINUAR PRODUCCIÓN'.", 75)
            while CURRENT_TASK.get('is_paused', False) and CURRENT_TASK.get('is_running', False):
                _t.sleep(1)
            add_log("▶ Reanudando montaje con los clips seleccionados...", 76)

        # 6. Montaje Master y Suite de Producción de Élite (SIEMPRE AMBOS CANALES: ES + EN)
        langs_to_process = ["es", "en"] if "en" in voices else ["es"]
        today_str = datetime.now().strftime("%Y-%m-%d")

        for lang in langs_to_process:
            lang_upper = lang.upper()
            folder_name = f"{today_str}_{slug}"
            out_final_dir = ROOT / "LISTOS_PARA_SUBIR" / lang_upper / folder_name
            out_final_dir.mkdir(parents=True, exist_ok=True)

            final_video_file = out_final_dir / "VIDEO.mp4"
            current_srt = srt_es if lang == "es" else (srt_en if srt_en and srt_en.exists() else None)
            try:
                from modules.production import produce_master_documentary
                add_log(f"🎬 [Suite de Producción]: Ensamblando documental dinámico con Enjambre Especializado [{lang_upper}]...", 82)
                cur_title = topic.get(f"title_{lang}") if isinstance(topic, dict) else (doc_pkg.get("title") or tema)
                produce_master_documentary(
                    scenes=doc_pkg["scenes"],
                    voice_path=voices[lang]["path"],
                    output_video_path=final_video_file,
                    image_paths=scene_images,
                    topic_title=cur_title,
                    lang=lang,
                    subtitles_srt=current_srt,
                    log_callback=add_log
                )
            except Exception as e_edit:
                import traceback
                print(f"[app] ERROR en Suite de Producción:")
                traceback.print_exc()
                print(f"[app] Probando editor pro...")
                try:
                    from modules.editor import edit_pro_documentary
                    cur_title = topic.get(f"title_{lang}") if isinstance(topic, dict) else (doc_pkg.get("title") or tema)
                    edit_pro_documentary(
                        scenes=doc_pkg["scenes"],
                        voice_path=voices[lang]["path"],
                        output_video_path=final_video_file,
                        image_paths=scene_images,
                        topic_title=cur_title,
                        lang=lang,
                        subtitles_srt=current_srt,
                        log_callback=add_log
                    )
                except Exception as e_edit2:
                    print(f"[app] Aviso: Montaje pro falló ({str(e_edit2)[:100]}), usando ensamble estándar...")
                    from modules.assemble import get_audio_duration
                    voice_lang_info = voices.get(lang) or voices.get("es", {})
                    voice_lang_path = voice_lang_info.get("path", work_dir / f"voice_{lang}.mp3")
                    dur_voice = get_audio_duration(voice_lang_path)
                    scene_clips = animate_all_scenes(doc_pkg["scenes"], scene_images, work_dir, video_id=slug, voice_duration_sec=dur_voice, log_callback=add_log, voice_path=voice_lang_path)
                    cur_title = topic.get(f"title_{lang}") if isinstance(topic, dict) else (doc_pkg.get("title") or tema)
                    assemble_documentary(scene_clips, voice_lang_path, final_video_file, lang=lang, subtitles_srt=current_srt, scenes=doc_pkg["scenes"], topic_title=cur_title, log_callback=add_log)

            add_log(f"🖼️ Generando pack de 3 miniaturas cinematográficas de alto CTR [{lang_upper}]...", 92)
            from modules.thumbnail import generate_thumbnail_prompts_pack
            from modules.images import generate_flux_image
            raw_thumbs_dir = work_dir / "real_assets"
            raw_thumbs_dir.mkdir(parents=True, exist_ok=True)
            thumb_img_path = raw_thumbs_dir / "thumb_modern_a.jpg"
            cur_topic_title = topic.get(f"title_{lang}") if isinstance(topic, dict) else (doc_pkg.get("title") or tema)
            try:
                t_prompts = generate_thumbnail_prompts_pack(cur_topic_title, lang=lang)
                for r_name, p_key in [("thumb_modern_a.jpg", "prompt_a"), ("thumb_modern_b.jpg", "prompt_b"), ("thumb_modern_c.jpg", "prompt_c")]:
                    r_dest = raw_thumbs_dir / r_name
                    if not r_dest.exists():
                        generate_flux_image(t_prompts[p_key], r_dest, model_name="black-forest-labs/flux-dev")
                bg_for_thumb = thumb_img_path
                add_log(f"🖼️ 3 artes base modernas para miniaturas A/B/C generadas con Flux-dev.", 93)
            except Exception as thumb_err:
                print(f"[app] WARN thumbnail image: {str(thumb_err)[:150]}")
                hero_idx = next((i for i, sc in enumerate(doc_pkg['scenes']) if sc.get('is_hero_runway', False)), 0)
                bg_for_thumb = scene_images[min(hero_idx, len(scene_images)-1)] if scene_images else (ROOT / "assets" / "logos" / f"logo_{lang}.png")
            punchlines = doc_pkg.get("youtube_metadata", {}).get(f"thumbnail_punchlines_{lang}")
            generate_thumbnail_pack(bg_for_thumb, out_final_dir, topic_title=cur_topic_title, lang=lang, custom_punchlines=punchlines, work_dir=work_dir)

            add_log(f"📋 Creando ficha técnica SUBIR_A_YOUTUBE.md con A/B testing y SEO...", 95)
            titles_list = doc_pkg.get("youtube_metadata", {}).get(f"titles_{lang}") or [cur_topic_title]
            yt_data = {
                "titles": titles_list,
                "hook": doc_pkg["youtube_metadata"].get(f"hook_{lang}", ""),
                "summary": doc_pkg["youtube_metadata"].get(f"summary_{lang}", ""),
                "tags": doc_pkg["youtube_metadata"].get(f"tags_{lang}", ["monopolio", "finanzas", "documental"]),
                "pinned_comment": doc_pkg["youtube_metadata"].get(f"pinned_comment_{lang}", ""),
                "chapters": doc_pkg["youtube_metadata"].get("chapters", [])
            }
            generate_long_form_block(out_final_dir / "SUBIR_A_YOUTUBE.md", yt_data, lang=lang)

            # Exportar Guion Completo formateado para lectura y locución (GUION_COMPLETO.txt)
            try:
                guion_text = (
                    f"=======================================================\n"
                    f"MONOPOLIO CERO — GUION CINEMATOGRÁFICO OFICIAL\n"
                    f"TEMA: {topic[f'title_{lang}']}\n"
                    f"DURACIÓN: ~14 MINUTOS (18 ESCENAS)\n"
                    f"NARRADOR: LUDOVICO (ELEVENLABS)\n"
                    f"=======================================================\n\n"
                    f"--- NARRACIÓN CONTINUA COMPLETA ---\n\n"
                    f"{doc_pkg['narration'].get(f'script_{lang}', '')}\n\n"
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
                        f"Locución:\n\"{sc.get(f'narration_cue', sc.get('narration_es', ''))}\"\n\n"
                        f"-------------------------------------------------------\n"
                    )
                (out_final_dir / "GUION_COMPLETO.txt").write_text(guion_text, encoding="utf-8")
                # Copiar json íntegro de respaldo
                with open(out_final_dir / "PAQUETE_DOCUMENTAL.json", "w", encoding="utf-8") as _jf:
                    json.dump(doc_pkg, _jf, ensure_ascii=False, indent=2)
            except Exception as _ge:
                print(f"[app] WARN guardando guion completo: {_ge}")

            add_log(f"📱 Extrayendo 3 YouTube Shorts verticales en [{lang_upper}]...", 97)
            generate_shorts_pack(
                master_video_path=final_video_file,
                shorts_data=doc_pkg.get("shorts_extracts", []),
                output_dir=out_final_dir / "shorts",
                related_long_title=titles_list[0],
                lang=lang
            )
            shutil.copy2(srt_es, out_final_dir / "SUBTITULOS.srt")

            # 7. KIT DE PRODUCCIÓN COMPLETO: Clasificar y asegurar el 100% del material para edición manual
            add_log(f"📦 [Kit de Producción]: Clasificando y asegurando el 100% de audios, imágenes, videos y textos en '{out_final_dir.name}'...", 99)
            try:
                from modules.export_pack import export_full_production_kit
                export_full_production_kit(
                    work_dir=work_dir,
                    out_final_dir=out_final_dir,
                    doc_pkg=doc_pkg,
                    lang=lang,
                    topic_title=topic.get(f"title_{lang}", ""),
                    log_callback=add_log
                )
            except Exception as e_kit:
                print(f"[app] WARN kit export: {e_kit}")

            # 8. ENJAMBRE DE CONTROL DE CALIDAD Y BENCHMARKING COMPETITIVO (9 AGENTES VS YOUTUBE)
            try:
                from modules.qa_swarm import run_full_qa_swarm
                qa_rep = run_full_qa_swarm(
                    work_dir=work_dir,
                    export_dir=out_final_dir,
                    topic_title=cur_topic_title,
                    log_callback=add_log
                )
                CURRENT_TASK["qa_report"] = qa_rep
            except Exception as e_qa:
                print(f"[app] WARN QA Swarm: {e_qa}")

        # Limpieza ligera de archivos temporales pesados de render intermedio (preservando clips e imágenes para re-ensamblado)
        try:
            for temp_f in work_dir.glob("*.raw_stock.mp4"):
                temp_f.unlink(missing_ok=True)
            for temp_f in work_dir.glob("*.veo_raw.mp4"):
                temp_f.unlink(missing_ok=True)
        except Exception:
            pass

        register_topic(
            title_es=topic["title_es"],
            title_en=topic["title_en"],
            slug=slug,
            category=topic.get("category", "General"),
            summary=topic.get("summary", ""),
            status="completed",
            entity=swarm_entity or topic.get("entity")
        )

        add_log("🎉 ¡DOCUMENTAL COMPLETADO Y LISTO PARA SUBIR A YOUTUBE!", 100)
        CURRENT_TASK["finished"] = True

    except Exception as e:
        CURRENT_TASK["error"] = str(e)
        add_log(f"❌ Error durante la producción: {str(e)}")
        # RESCATE TOTAL DE ACTIVOS: Si la producción automatizada de video falla, asegurar el 100% del material
        try:
            cur_work_dir = locals().get('work_dir')
            if cur_work_dir and cur_work_dir.exists():
                dest_dir = locals().get('out_final_dir')
                if not dest_dir:
                    today_s = datetime.now().strftime("%Y-%m-%d")
                    cur_slug = locals().get('slug') or f"rescate_{today_s}"
                    dest_dir = ROOT / "LISTOS_PARA_SUBIR" / "ES" / f"{today_s}_{cur_slug}"
                from modules.export_pack import export_full_production_kit
                export_full_production_kit(
                    work_dir=cur_work_dir,
                    out_final_dir=dest_dir,
                    doc_pkg=locals().get('doc_pkg'),
                    topic_title=str(locals().get('tema', '')),
                    log_callback=add_log
                )
                add_log(f"📦 [Rescate de Activos]: Todo el material generado (imágenes, voz, música, clips) fue asegurado en '{dest_dir.name}' para tu edición manual.")
        except Exception as e_rescue:
            print(f"[app] Error en rescate: {e_rescue}")
    finally:
        CURRENT_TASK["is_running"] = False


# ===================== RUTAS API =====================

@app.route("/api/config", methods=["GET", "POST"])
def handle_config():
    if not ENV_FILE.exists():
        ENV_FILE.touch()

    if request.method == "POST":
        data = request.json or {}
        for k, v in data.items():
            if v and not v.startswith("***"):
                set_key(str(ENV_FILE), k, v)
        load_dotenv(ENV_FILE, override=True)
        return jsonify({"status": "ok", "message": "Claves guardadas exitosamente"})

    load_dotenv(ENV_FILE, override=True)
    keys = ["GEMINI_API_KEY", "ELEVENLABS_API_KEY", "ELEVENLABS_VOICE_ES", "REPLICATE_API_TOKEN", "RUNWAY_API_KEY", "UDIO_API_KEY"]
    masked = {}
    for k in keys:
        val = os.getenv(k, "")
        if val and len(val) > 8:
            masked[k] = val[:4] + "***" + val[-4:]
        elif val:
            masked[k] = "***"
        else:
            masked[k] = ""
    return jsonify(masked)


@app.route("/api/ideas", methods=["GET"])
def get_ideas():
    try:
        from brain.brain import check_topic_similarity
        import importlib
        import modules.topic_catalog
        importlib.reload(modules.topic_catalog)
        from modules.topic_catalog import get_all_catalog_topics
        category = request.args.get("category", "").strip()
        force_ai = request.args.get("force_ai", "false").lower() == "true"

        ideas = []
        if not force_ai:
            ideas = get_all_catalog_topics(category)

        # Si el usuario pide generar más en vivo o la categoría tiene pocos temas
        if force_ai or len(ideas) < 4:
            from modules.script import generate_gemini_content, safe_json_loads
            cat_hint = f" Enfócate específicamente en la rama temática: {category}." if category and category != "Todos" else " Incluye temas de las ramas de MONOPOLIO CERO: Monopolios Cotidianos, True Crime Corporativo, Poder en la Sombra & Dinastías, Adicción y Guerra Psicológica, Geopolítica & Cuellos de Botella, Inteligencia Artificial & Big Tech, Guerras Empresariales (Nike vs Adidas, Apple vs MS), Ascenso y Caída de Gigantes (Blockbuster, WeWork, Nokia), y Titanes & Innovación (Tesla, McDonald's, OpenAI, Ferrari, Zara, Bitcoin)."
            prompt = f"""Genera 8 temas documentales de máximo impacto viral para 'MONOPOLIO CERO' (estilo MagnatesMedia / ColdFusion / James Jani / Jake Tran).
{cat_hint}
Responde ÚNICAMENTE en JSON:
[
  {{"title_es": "...", "title_en": "...", "entity": "...", "category": "...", "summary": "1-2 líneas con el conflicto o monopolio oculto", "hook": "Dato o frase impactante para los primeros 10 segundos del documental", "short_hook": "Gancho fulminante de 1 frase para Short (9:16)"}}
]"""
            resp = generate_gemini_content(contents=prompt, json_mode=True, temperature=0.7)
            ai_ideas = safe_json_loads(resp.text)
            if isinstance(ai_ideas, list):
                ideas = ai_ideas if force_ai else (ideas + ai_ideas)

        # Eliminar de la lista TODO tema ya usado (Shorts o documentales) para que nunca vuelva a salir
        from modules.shorts_weekly_planner import get_all_used_topics_and_entities, is_topic_already_used
        used_mem = get_all_used_topics_and_entities()
        fresh = []
        removed = 0
        for it in ideas:
            is_dup, match, score = check_topic_similarity(it.get("title_es", ""), entity=it.get("entity"))
            if is_dup or is_topic_already_used(it, used_mem):
                removed += 1
                continue
            it["is_duplicate"] = False
            it["match_title"] = None
            fresh.append(it)
        ideas = fresh

        return jsonify({
            "status": "ok",
            "categories": [
                "Todos",
                "Monopolios Cotidianos",
                "True Crime & Fraudes",
                "Poder en la Sombra & Dinastías",
                "Guerra Psicológica & Adicción",
                "Geopolítica & Cuellos de Botella",
                "Inteligencia Artificial & Big Tech",
                "Guerras Empresariales",
                "Ascenso y Caída de Gigantes",
                "Titanes & Innovación"
            ],
            "ideas": ideas,
            "removed_used": removed
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/filter_used", methods=["POST"])
def api_filter_used():
    """Indica cuáles de los títulos recibidos ya fueron usados (para ocultarlos en el panel)."""
    try:
        from modules.shorts_weekly_planner import get_all_used_topics_and_entities, is_topic_already_used
        titles = (request.get_json(silent=True) or {}).get("titles", [])
        used_mem = get_all_used_topics_and_entities()
        used_titles = [t for t in titles if is_topic_already_used({"title_es": t, "entity": t.split(":")[0]}, used_mem)]
        return jsonify({"status": "ok", "used": used_titles})
    except Exception as e:
        return jsonify({"status": "error", "used": [], "message": str(e)})


@app.route("/api/refresh_catalog", methods=["POST"])
def api_refresh_catalog():
    """Genera automáticamente nuevos temas basados en noticias actuales usando Gemini."""
    try:
        import importlib
        import modules.topic_catalog
        importlib.reload(modules.topic_catalog)
        from modules.topic_catalog import refresh_catalog, CATALOG_TOPICS
        max_new = request.json.get("max_new", 10) if request.is_json else 10
        added = refresh_catalog(max_new=max_new)
        # Recargar para obtener el conteo actualizado
        importlib.reload(modules.topic_catalog)
        from modules.topic_catalog import CATALOG_TOPICS as fresh
        return jsonify({
            "status": "ok",
            "added": added,
            "total_catalog": len(fresh),
            "message": f"✅ {added} temas nuevos generados" if added > 0 else "ℹ️ No se encontraron temas nuevos únicos"
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/ideas_shorts", methods=["GET"])
def get_ideas_shorts():
    try:
        import importlib
        import modules.topic_catalog
        importlib.reload(modules.topic_catalog)
        from modules.topic_catalog import CATALOG_TOPICS, get_all_catalog_topics
        import random
        cat = request.args.get("category", "").strip()

        if cat and cat.lower() not in ("todos", "all", ""):
            pool = get_all_catalog_topics(cat)
            if not pool:
                pool = CATALOG_TOPICS
        else:
            pool = CATALOG_TOPICS

        new_pillars = {"guerras_empresariales", "ascenso_caida", "titanes_innovacion"}

        if not cat or cat.lower() in ("todos", "all", ""):
            new_pool = [t for t in pool if t.get("pillar") in new_pillars]
            classic_pool = [t for t in pool if t.get("pillar") not in new_pillars]
            chosen_new = random.sample(new_pool, min(6, len(new_pool)))
            chosen_classic = random.sample(classic_pool, min(6, len(classic_pool)))
            sample_topics = chosen_new + chosen_classic
            random.shuffle(sample_topics)
        else:
            sample_topics = random.sample(pool, min(15, len(pool)))

        short_ideas = []
        for t in sample_topics:
            is_new = t.get("pillar") in new_pillars
            short_ideas.append({
                "title": t["title_es"],
                "punchline": t.get("short_punchline", t.get("summary", "")[:80]),
                "hook": t.get("short_hook", t.get("hook", "")),
                "category": t.get("category", "General"),
                "pillar": t.get("pillar", ""),
                "is_new": is_new
            })
        return jsonify({"status": "ok", "ideas": short_ideas})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/weekly_plan", methods=["GET"])
def get_weekly_plan():
    try:
        from modules.shorts_weekly_planner import generate_weekly_shorts_plan
        plan = generate_weekly_shorts_plan()
        return jsonify({"status": "ok", "plan": plan})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/weekly_plan/alternative", methods=["POST"])
def get_weekly_alternative():
    try:
        from modules.shorts_weekly_planner import get_alternative_topic_for_day
        data = request.json or {}
        day_index = int(data.get("day_index", 1))
        exclude = data.get("exclude_entities", [])
        alt = get_alternative_topic_for_day(day_index, exclude)
        if alt:
            return jsonify({"status": "ok", "topic": alt})
        return jsonify({"status": "error", "message": "No se encontraron más alternativas para este día"}), 404
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/weekly_produce", methods=["POST"])
def start_weekly_produce():
    try:
        from modules.shorts_weekly_planner import WEEKLY_MANAGER
        if WEEKLY_MANAGER.is_running:
            return jsonify({"status": "error", "message": "Ya hay una cola semanal ejecutándose"}), 400

        data = request.json or {}
        plan = data.get("plan", [])
        idioma = data.get("idioma", "ambos")

        if not plan:
            return jsonify({"status": "error", "message": "El plan semanal está vacío"}), 400

        success = WEEKLY_MANAGER.start_weekly_production(plan, idioma=idioma)
        if success:
            return jsonify({"status": "ok", "message": "Cola semanal de 7 Shorts iniciada (procesando 1 a 1)"})
        else:
            return jsonify({"status": "error", "message": "No se pudo iniciar la cola semanal"}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/weekly_status", methods=["GET"])
def get_weekly_status():
    try:
        from modules.shorts_weekly_planner import WEEKLY_MANAGER
        return jsonify({"status": "ok", "data": WEEKLY_MANAGER.get_status()})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/weekly_cancel", methods=["POST"])
def cancel_weekly_queue():
    try:
        from modules.shorts_weekly_planner import WEEKLY_MANAGER
        WEEKLY_MANAGER.cancel()
        return jsonify({"status": "ok", "message": "Cancelación solicitada"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/weekly_reset", methods=["POST"])
def reset_weekly_queue():
    try:
        from modules.shorts_weekly_planner import WEEKLY_MANAGER
        WEEKLY_MANAGER.reset()
        return jsonify({"status": "ok", "message": "Cola semanal reseteada correctamente"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500



def run_reassemble_thread(slug: str, idioma: str = "es"):
    import time as _t
    global CURRENT_TASK
    CURRENT_TASK["is_running"] = True
    CURRENT_TASK["is_paused"] = False
    CURRENT_TASK["progress"] = 75
    CURRENT_TASK["step"] = "🔄 Re-ensamblando video con clips actualizados..."
    CURRENT_TASK["log"] = [f"🔄 Iniciando re-ensamblado para '{slug}'..."]
    CURRENT_TASK["error"] = None
    CURRENT_TASK["finished"] = False
    CURRENT_TASK["start_time"] = _t.time()
    CURRENT_TASK["elapsed_sec"] = 0
    CURRENT_TASK["eta_sec"] = 0
    CURRENT_TASK["work_slug"] = slug

    try:
        from modules.assemble import assemble_documentary, get_audio_duration
        from modules.animate import animate_all_scenes

        work_dir = ROOT / "work" / slug
        if not work_dir.exists():
            raise FileNotFoundError(f"No existe el directorio de trabajo: {work_dir}")

        doc_pkg_file = work_dir / "doc_package.json"
        doc_pkg = None
        if doc_pkg_file.exists():
            try:
                with open(doc_pkg_file, "r", encoding="utf-8") as f:
                    doc_pkg = json.load(f)
            except Exception:
                pass

        if not doc_pkg:
            timeline_file = work_dir / "timeline.json"
            scenes = []
            if timeline_file.exists():
                with open(timeline_file, "r", encoding="utf-8") as f:
                    tl = json.load(f)
                    scenes = tl.get("scenes", [])
            doc_pkg = {
                "scenes": scenes,
                "topic": {"slug": slug, "title_es": slug, "title_en": slug}
            }

        voice_es = work_dir / "voice_es.mp3"
        voices = {"es": {"path": voice_es}}
        voice_en = work_dir / "voice_en.mp3"
        if voice_en.exists():
            voices["en"] = {"path": voice_en}

        scene_images = sorted(list((work_dir / "images").glob("scene_*_a.jpg")))
        if not scene_images:
            scene_images = sorted(list((work_dir / "images").glob("scene_*.jpg")))

        dur_voice = get_audio_duration(voice_es) if voice_es.exists() else 600.0
        add_log(f"🎥 Actualizando clips y sincronizando con locución ({int(dur_voice)}s)...", 80)
        scene_clips = animate_all_scenes(
            doc_pkg.get("scenes", []),
            scene_images,
            work_dir,
            video_id=slug,
            voice_duration_sec=dur_voice,
            log_callback=add_log,
            voice_path=voice_es
        )

        langs_to_process = ["es", "en"] if idioma in ("ambos", "both", "all", "es") and "en" in voices else (["es"] if idioma == "es" else (["en"] if idioma == "en" else ["es", "en"]))
        from datetime import datetime
        today_str = datetime.now().strftime("%Y-%m-%d")
        srt_es = work_dir / "SUBTITULOS_ES.srt"

        for lang in langs_to_process:
            lang_upper = lang.upper()
            folder_name = f"{today_str}_{slug}"
            out_final_dir = ROOT / "LISTOS_PARA_SUBIR" / lang_upper / folder_name
            out_final_dir.mkdir(parents=True, exist_ok=True)
            final_video_file = out_final_dir / "VIDEO.mp4"
            current_srt = srt_es if lang == "es" else (work_dir / "SUBTITULOS_EN.srt")

            try:
                from modules.production import produce_master_documentary
                add_log(f"🎬 [Suite de Producción]: Re-ensamblando documental modular [{lang_upper}]...", 88)
                topic_title = doc_pkg.get("topic", {}).get(f"title_{lang}", slug)
                produce_master_documentary(
                    scenes=doc_pkg.get("scenes", []),
                    voice_path=voices[lang]["path"],
                    output_video_path=final_video_file,
                    image_paths=scene_images,
                    topic_title=topic_title,
                    lang=lang,
                    subtitles_srt=current_srt,
                    log_callback=add_log
                )
            except Exception as e_edit:
                print(f"[app] Re-ensamble modular falló ({e_edit}), probando montaje pro...")
                try:
                    from modules.editor import edit_pro_documentary
                    edit_pro_documentary(
                        scenes=doc_pkg.get("scenes", []),
                        voice_path=voices[lang]["path"],
                        output_video_path=final_video_file,
                        image_paths=scene_images,
                        topic_title=topic_title,
                        lang=lang,
                        subtitles_srt=current_srt,
                        log_callback=add_log
                    )
                except Exception as e_edit2:
                    print(f"[app] Re-ensamble pro falló ({e_edit2}), usando ensamble estándar...")
                    assemble_documentary(scene_clips, voices[lang]["path"], final_video_file, lang=lang, subtitles_srt=current_srt, scenes=doc_pkg.get("scenes", []), topic_title=doc_pkg.get("topic", {}).get(f"title_{lang}", slug), log_callback=add_log)

            try:
                from modules.thumbnail import generate_thumbnail_pack
                punchlines = doc_pkg.get("youtube_metadata", {}).get(f"thumbnail_punchlines_{lang}")
                bg_cand = (work_dir / "real_assets" / "thumb_modern_a.jpg") if (work_dir / "real_assets" / "thumb_modern_a.jpg").exists() else (scene_images[0] if scene_images else None)
                generate_thumbnail_pack(bg_cand, out_final_dir, topic_title=doc_pkg.get("topic", {}).get(f"title_{lang}", slug), lang=lang, custom_punchlines=punchlines, work_dir=work_dir)
            except Exception as e_th:
                print(f"[app] WARN thumbnails en re-ensamble [{lang_upper}]: {e_th}")

            try:
                from modules.export_pack import export_full_production_kit
                export_full_production_kit(
                    work_dir=work_dir,
                    out_final_dir=out_final_dir,
                    doc_pkg=doc_pkg,
                    lang=lang,
                    topic_title=doc_pkg.get("topic", {}).get(f"title_{lang}", slug),
                    log_callback=add_log
                )
            except Exception as e_pack:
                print(f"[app] WARN empaquetando kit en re-ensamble: {e_pack}")

        add_log("🎉 ¡Re-ensamblado completado exitosamente en AMBOS canales (ES + EN)!", 100)
        CURRENT_TASK["finished"] = True
    except Exception as e:
        import traceback
        traceback.print_exc()
        add_log(f"❌ Error durante re-ensamble: {str(e)}", 100)
        CURRENT_TASK["error"] = str(e)
    finally:
        CURRENT_TASK["is_running"] = False
        CURRENT_TASK["is_paused"] = False


_produce_lock = threading.Lock()


@app.route("/api/produce", methods=["POST"])
def produce():
    global CURRENT_TASK
    with _produce_lock:
        if CURRENT_TASK["is_running"]:
            return jsonify({"status": "error", "message": "Ya hay una producción en curso"}), 400
        CURRENT_TASK["is_running"] = True

    data = request.json or {}
    tema = data.get("tema", "").strip()
    idioma = data.get("idioma", "ambos") or "ambos"
    modo = data.get("modo", "completo")
    preview = (modo == "preview") or data.get("preview", False)
    auto_pause = data.get("auto_pause", True)
    voice_id = data.get("voice_id", "auto")  # Auto (Director de Casting Inteligente por defecto)
    force_new = data.get("force_new", False)

    if not tema:
        return jsonify({"status": "error", "message": "El tema no puede estar vacío"}), 400

    CURRENT_TASK["mode"] = modo
    CURRENT_TASK["auto_pause"] = auto_pause
    CURRENT_TASK["error"] = None
    CURRENT_TASK["progress"] = 1
    CURRENT_TASK["step"] = "Iniciando producción..."
    CURRENT_TASK["log"] = []
    CURRENT_TASK["finished"] = False
    thread = threading.Thread(target=run_production_thread, args=(tema, idioma, preview, auto_pause, voice_id, force_new))
    thread.daemon = True
    thread.start()

    return jsonify({"status": "ok", "message": "Producción iniciada"})


@app.route("/api/pause", methods=["POST"])
def pause_task():
    global CURRENT_TASK
    CURRENT_TASK["is_paused"] = True
    CURRENT_TASK["step"] = "⏸️ Producción en pausa por el usuario"
    add_log("⏸️ Producción pausada por el usuario.")
    return jsonify({"status": "ok", "message": "Producción en pausa"})


@app.route("/api/resume", methods=["POST"])
def resume_task():
    global CURRENT_TASK
    CURRENT_TASK["is_paused"] = False
    CURRENT_TASK["step"] = "▶ Reanudando producción..."
    add_log("▶ Continuando producción...")
    return jsonify({"status": "ok", "message": "Producción reanudada"})


@app.route("/api/reassemble", methods=["POST"])
def trigger_reassemble():
    global CURRENT_TASK
    if CURRENT_TASK["is_running"]:
        return jsonify({"status": "error", "message": "Ya hay una tarea en ejecución"}), 400
    data = request.json or {}
    slug = data.get("slug", CURRENT_TASK.get("work_slug", "")).strip()
    idioma = data.get("idioma", "ambos") or "ambos"
    if not slug:
        return jsonify({"status": "error", "message": "Falta el slug del proyecto para re-ensamblar"}), 400
    thread = threading.Thread(target=run_reassemble_thread, args=(slug, idioma))
    thread.daemon = True
    thread.start()
    return jsonify({"status": "ok", "message": f"Re-ensamblado iniciado para {slug}"})


@app.route("/api/runway_heroes", methods=["GET"])
def get_runway_heroes():
    """Devuelve las escenas héroe pendientes de upload manual a Runway web."""
    heroes = CURRENT_TASK.get('runway_heroes', [])
    slug = CURRENT_TASK.get('work_slug', '')
    # Check which ones already have uploaded clips
    work_dir = ROOT / 'work' / slug if slug else None
    for h in heroes:
        clip_name = f"runway_hero_{h['scene_id']:03d}.mp4"
        if work_dir and (work_dir / 'clips' / clip_name).exists():
            h['uploaded'] = True
        else:
            h['uploaded'] = False
    return jsonify({'slug': slug, 'heroes': heroes})


@app.route("/api/upload_runway_clip", methods=["POST"])
def upload_runway_clip():
    """Recibe un clip .mp4 generado manualmente en Runway web."""
    from pathlib import Path
    slug = request.form.get('slug', CURRENT_TASK.get('work_slug', ''))
    scene_id = request.form.get('scene_id', '')
    if not slug or not scene_id:
        return jsonify({'status': 'error', 'message': 'Falta slug o scene_id'}), 400
    if 'file' not in request.files:
        return jsonify({'status': 'error', 'message': 'No se envió archivo'}), 400
    
    file = request.files['file']
    work_dir = ROOT / 'work' / slug / 'clips'
    work_dir.mkdir(parents=True, exist_ok=True)
    
    # Guardar como runway_hero_XXX.mp4
    dest = work_dir / f"runway_hero_{int(scene_id):03d}.mp4"
    file.save(str(dest))
    
    # También reemplazar el clip original si existe
    original_clip = work_dir / f"clip_{int(scene_id):03d}.mp4"
    if original_clip.exists():
        original_clip.rename(original_clip.with_suffix('.parallax_backup.mp4'))
    
    # Copiar el runway clip como el clip principal
    import shutil
    shutil.copy2(str(dest), str(original_clip))
    
    return jsonify({'status': 'ok', 'message': f'Clip héroe escena {scene_id} subido correctamente', 'path': str(dest)})


@app.route("/work_files/<path:filepath>")
def serve_work_files(filepath):
    """Sirve archivos del directorio work/ (imágenes de escenas para referencia)."""
    return send_from_directory(str(ROOT / "work"), filepath)


@app.route("/api/director_report", methods=["GET"])
def get_director_report():
    """Devuelve el informe de auditoría del Director de Edición del proyecto actual o más reciente."""
    slug = request.args.get("slug") or CURRENT_TASK.get("work_slug")
    target_report = None
    
    if slug:
        p = ROOT / "work" / slug / "editorial_director_report.json"
        if p.exists():
            target_report = p
    
    if not target_report or not target_report.exists():
        candidates = list((ROOT / "work").glob("*/editorial_director_report.json"))
        if candidates:
            target_report = max(candidates, key=lambda f: f.stat().st_mtime)
    
    if target_report and target_report.exists():
        try:
            with open(target_report, "r", encoding="utf-8") as f:
                data = json.load(f)
            data["project_slug"] = target_report.parent.name
            
            dest_dir = ROOT / "LISTOS_PARA_SUBIR" / "ES"
            if dest_dir.exists():
                for d in dest_dir.iterdir():
                    if d.is_dir() and target_report.parent.name in d.name and (d / "VIDEO.mp4").exists():
                        data["video_url"] = f"/files/ES/{d.name}/VIDEO.mp4"
                        break
            return jsonify({"status": "ok", "report": data})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500

    return jsonify({"status": "empty", "message": "No hay reportes de auditoría disponibles."})


@app.route("/api/status", methods=["GET"])
def get_status():
    from brain.brain import get_credit_summary
    return jsonify({
        "task": CURRENT_TASK,
        "credits": get_credit_summary()
    })


@app.route("/api/library", methods=["GET"])
def get_library():
    library = []
    base_dir = ROOT / "LISTOS_PARA_SUBIR"
    for lang in ["ES", "EN"]:
        lang_dir = base_dir / lang
        if not lang_dir.exists():
            continue
        for video_dir in sorted(lang_dir.iterdir(), reverse=True):
            if not video_dir.is_dir():
                continue

            yt_file = video_dir / "SUBIR_A_YOUTUBE.md"
            yt_content = yt_file.read_text(encoding="utf-8") if yt_file.exists() else ""

            ficha_file = video_dir / "FICHA_YOUTUBE_COPIAR.txt"
            ficha_content = ficha_file.read_text(encoding="utf-8") if ficha_file.exists() else yt_content

            guion_file = video_dir / "GUION_COMPLETO.txt"
            guion_content = guion_file.read_text(encoding="utf-8") if guion_file.exists() else ""
            if not guion_content and (video_dir / "GUION_SHORT.txt").exists():
                guion_content = (video_dir / "GUION_SHORT.txt").read_text(encoding="utf-8")

            thumbs = [f"/files/{lang}/{video_dir.name}/{t.name}" for t in sorted(video_dir.glob("MINIATURA_*.jpg"))]
            if (video_dir / "VIDEO.mp4").exists():
                video_url = f"/files/{lang}/{video_dir.name}/VIDEO.mp4"
            elif (video_dir / "SHORT.mp4").exists():
                video_url = f"/files/{lang}/{video_dir.name}/SHORT.mp4"
            else:
                video_url = None

            # Shorts
            shorts_dir = video_dir / "shorts"
            shorts_list = []
            if shorts_dir.exists():
                for s in sorted(shorts_dir.glob("short_*.mp4")):
                    md_file = shorts_dir / f"{s.stem}_SUBIR.md"
                    md_text = md_file.read_text(encoding="utf-8") if md_file.exists() else ""
                    txt_file = shorts_dir / f"{s.stem}_COPIAR.txt"
                    txt_text = txt_file.read_text(encoding="utf-8") if txt_file.exists() else md_text
                    shorts_list.append({
                        "name": s.name,
                        "url": f"/files/{lang}/{video_dir.name}/shorts/{s.name}",
                        "meta": md_text,
                        "copiar": txt_text
                    })

            library.append({
                "lang": lang,
                "folder": video_dir.name,
                "title": video_dir.name.replace("_", " "),
                "video_url": video_url,
                "is_short": (video_dir / "SHORT.mp4").exists(),
                "thumbs": thumbs,
                "youtube_block": yt_content,
                "ficha_copiar": ficha_content,
                "guion_completo": guion_content,
                "shorts": shorts_list
            })
    return jsonify(library)


@app.route("/files/<path:filepath>")
def serve_files(filepath):
    return send_from_directory(str(ROOT / "LISTOS_PARA_SUBIR"), filepath)


@app.route("/api/open_folder", methods=["POST"])
def open_folder():
    data = request.json or {}
    lang = data.get("lang", "ES")
    folder_name = data.get("folder", "")
    target = ROOT / "LISTOS_PARA_SUBIR" / lang / folder_name
    if target.exists():
        import subprocess
        subprocess.Popen(f'explorer "{target}"')
        return jsonify({"status": "ok"})
    return jsonify({"status": "error", "message": "Carpeta no encontrada"}), 404


@app.route("/api/music_catalog", methods=["GET"])
def get_music_catalog_api():
    """Devuelve el catálogo maestro de música con metadatos y rotación de pistas."""
    from modules.music_director import load_catalog, _load_history
    catalog = load_catalog()
    history = _load_history()
    from collections import Counter
    counts = Counter(item.get("category", "") for item in catalog)
    total_dur_sec = sum(item.get("duration_sec", 0.0) for item in catalog)
    return jsonify({
        "status": "ok",
        "catalog": catalog,
        "counts": dict(counts),
        "total_tracks": len(catalog),
        "total_duration_sec": total_dur_sec,
        "total_hours": round(total_dur_sec / 3600, 1),
        "history": history[-20:]
    })


@app.route("/music_files/<path:filepath>")
def serve_music_files(filepath):
    """Sirve archivos de audio directamente de assets/music_library/ para preescucha web."""
    music_dir = ROOT / "assets" / "music_library"
    return send_from_directory(str(music_dir), filepath)


# ===================== VISTA FRONTEND (HTML/CSS/JS) =====================

INDEX_HTML = """<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <title>MONOPOLIO CERO — Panel de Control</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700;900&family=Montserrat:wght@300;400;500;600;700&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg: #090c10;
      --card-bg: #11161f;
      --card-border: #1e2633;
      --gold: #d4af37;
      --gold-light: #f5d77f;
      --silver: #c5cbd3;
      --text: #e6edf3;
      --text-muted: #8b949e;
      --accent-red: #e63946;
      --accent-green: #2ea043;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background-color: var(--bg);
      color: var(--text);
      font-family: 'Montserrat', sans-serif;
      min-height: 100vh;
      display: flex;
    }
    /* SIDEBAR */
    .sidebar {
      width: 280px;
      background: #0d1117;
      border-right: 1px solid var(--card-border);
      padding: 30px 20px;
      display: flex;
      flex-direction: column;
      flex-shrink: 0;
    }
    .brand {
      text-align: center;
      margin-bottom: 35px;
    }
    .brand-title {
      font-family: 'Cinzel', serif;
      font-size: 20px;
      font-weight: 900;
      letter-spacing: 2px;
      background: linear-gradient(135deg, #fff 0%, var(--gold) 100%);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }
    .brand-sub {
      font-size: 11px;
      color: var(--gold);
      letter-spacing: 3px;
      margin-top: 4px;
      text-transform: uppercase;
    }
    .nav-btn {
      display: flex;
      align-items: center;
      gap: 12px;
      background: transparent;
      border: none;
      color: var(--text-muted);
      padding: 14px 16px;
      border-radius: 8px;
      font-size: 14px;
      font-weight: 500;
      cursor: pointer;
      text-align: left;
      width: 100%;
      margin-bottom: 8px;
      transition: all 0.2s;
    }
    .nav-btn:hover { background: #161b22; color: var(--text); }
    .nav-btn.active { background: #1c2128; color: var(--gold); border-left: 3px solid var(--gold); }
    
    /* MAIN CONTENT */
    .main {
      flex: 1;
      padding: 35px 45px;
      overflow-y: auto;
      height: 100vh;
    }
    .tab-content { display: none; }
    .tab-content.active { display: block; }
    .section-header { margin-bottom: 25px; }
    .section-title { font-family: 'Cinzel', serif; font-size: 26px; color: var(--text); }
    .section-desc { font-size: 14px; color: var(--text-muted); margin-top: 6px; }

    /* CARDS */
    .card {
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 12px;
      padding: 24px;
      margin-bottom: 20px;
    }
    .form-group { margin-bottom: 18px; }
    label { display: block; font-size: 13px; font-weight: 600; color: var(--silver); margin-bottom: 8px; }
    input[type="text"], input[type="password"], select {
      width: 100%;
      background: #090c10;
      border: 1px solid var(--card-border);
      color: var(--text);
      padding: 12px 16px;
      border-radius: 8px;
      font-size: 14px;
      outline: none;
      transition: border 0.2s;
    }
    input:focus, select:focus { border-color: var(--gold); }
    
    .btn {
      background: linear-gradient(135deg, var(--gold) 0%, #a88420 100%);
      color: #000;
      font-weight: 700;
      border: none;
      padding: 14px 24px;
      border-radius: 8px;
      cursor: pointer;
      font-size: 14px;
      letter-spacing: 1px;
      text-transform: uppercase;
      display: inline-flex;
      align-items: center;
      gap: 8px;
      transition: opacity 0.2s;
    }
    .btn:hover { opacity: 0.9; }
    .btn-secondary {
      background: #21262d;
      color: var(--text);
      border: 1px solid var(--card-border);
    }
    .btn-secondary:hover { background: #30363d; }
    .pill-btn {
      background: #131822;
      border: 1px solid var(--card-border);
      color: var(--silver);
      font-size: 11px;
      padding: 6px 12px;
      border-radius: 16px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: all 0.2s;
    }
    .pill-btn:hover {
      background: #1c2433;
      border-color: var(--gold);
      color: #fff;
    }
    .pill-btn.active-pill {
      background: #2b2207;
      border-color: var(--gold);
      color: var(--gold);
      font-weight: 700;
    }

    /* PROGRESS CONSOLE */
    .console-box {
      background: #05070a;
      border: 1px solid #1a202c;
      border-radius: 8px;
      padding: 16px;
      font-family: monospace;
      font-size: 13px;
      color: #7ee787;
      height: 220px;
      overflow-y: auto;
      margin-top: 15px;
    }
    .progress-bar {
      height: 18px;
      background: #21262d;
      border-radius: 9px;
      overflow: hidden;
      margin-top: 15px;
      position: relative;
    }
    .progress-fill {
      height: 100%;
      background: linear-gradient(90deg, var(--gold), #ffdf79, var(--gold));
      background-size: 200% 100%;
      animation: shimmer 2s ease-in-out infinite;
      width: 0%;
      transition: width 0.5s ease;
      border-radius: 9px;
    }
    @keyframes shimmer {
      0% { background-position: 200% 0; }
      100% { background-position: -200% 0; }
    }

    /* IDEAS GRID */
    .idea-card {
      background: #131822;
      border: 1px solid var(--card-border);
      border-radius: 10px;
      padding: 18px;
      margin-bottom: 12px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .idea-title { font-size: 15px; font-weight: 600; color: #fff; }
    .idea-sub { font-size: 13px; color: var(--text-muted); margin-top: 4px; }
    .badge {
      display: inline-block;
      padding: 4px 8px;
      border-radius: 4px;
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      margin-bottom: 6px;
    }
    .badge-green { background: #13331b; color: #3fb950; }
    .badge-yellow { background: #3c3210; color: #d29922; }

    /* LIBRARY ITEMS */
    .lib-item {
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 12px;
      padding: 24px;
      margin-bottom: 24px;
    }
    .thumbs-grid {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 15px;
      margin: 15px 0;
    }
    .thumb-preview {
      width: 100%;
      border-radius: 8px;
      border: 1px solid var(--card-border);
    }
    .copy-block {
      background: #090c10;
      padding: 14px;
      border-radius: 6px;
      border: 1px solid #1c2128;
      font-size: 13px;
      white-space: pre-wrap;
      max-height: 200px;
      overflow-y: auto;
      margin-top: 10px;
    }
  </style>
</head>
<body>

  <!-- SIDEBAR -->
  <div class="sidebar">
    <div class="brand">
      <div class="brand-title">MONOPOLIO CERO</div>
      <div class="brand-sub">STUDIO SUITE</div>
    </div>
    <button class="nav-btn active" onclick="switchTab('crear')">🎬 Crear Documental</button>
    <button class="nav-btn" onclick="switchTab('director')">👑 Director de Edición</button>
    <button class="nav-btn" onclick="switchTab('shorts')">📱 Crear Short Rápido</button>
    <button class="nav-btn" onclick="switchTab('musica')">🎵 Banco Musical & OST</button>
    <button class="nav-btn" onclick="switchTab('ideas')">🧠 Radar de Ideas</button>
    <button class="nav-btn" onclick="switchTab('libreria')">📂 Listos para Subir</button>
    <button class="nav-btn" onclick="switchTab('calendario')">📅 Horarios & Publicación</button>
    <button class="nav-btn" onclick="switchTab('creditos')">📊 Consumo de Saldo</button>
    <button class="nav-btn" onclick="switchTab('youtube')">🚀 YouTube & Redes</button>
    <button class="nav-btn" onclick="switchTab('claves')">🔑 Claves API & Tokens</button>
  </div>

  <!-- MAIN -->
  <div class="main">

    <!-- TAB 1: CREAR DOCUMENTAL -->
    <div id="tab-crear" class="tab-content active">
      <div class="section-header">
        <h1 class="section-title">Generador de Documentales</h1>
        <p class="section-desc">Crea mini-películas cinemáticas de 10-14 minutos, Shorts 9:16 y miniaturas A/B/C en minutos.</p>
      </div>

      <!-- ENJAMBRE AUTÓNOMO -->
      <div class="card" style="border: 1px solid var(--gold); background: linear-gradient(180deg, #161c28 0%, #0d121b 100%);">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 15px;">
          <div>
            <span class="badge" style="background:#5a3e10; color:var(--gold-light);">🤖 PILOTO AUTOMÁTICO 100% AUTÓNOMO</span>
            <h2 style="font-family:'Cinzel', serif; font-size: 20px; color: var(--gold); margin-top: 6px;">Enjambre de Agentes de Investigación</h2>
            <p style="font-size: 13px; color: var(--text-muted); margin-top: 4px;">
              Los agentes (Scout, Estratega de YouTube y Crítico) rastrean cables y monopolios, debaten el tema más viral y ejecutan toda la producción sin que escribas nada.
            </p>
          </div>
          <button class="btn" onclick="startSwarm()" style="box-shadow: 0 0 15px rgba(212, 175, 55, 0.35);">
            🐝 Activar Enjambre Autónomo
          </button>
        </div>
      </div>

      <div class="card">
        <div style="font-size: 14px; font-weight: 700; color: var(--silver); margin-bottom: 12px; text-transform: uppercase; letter-spacing: 1px;">
          O Elige un Tema Manualmente:
        </div>
        <div class="form-group">
          <label>Tema del Documental o Caso Investigativo</label>
          <input type="text" id="input-tema" placeholder="Ej: ASML: La única máquina que apaga el mundo">
        </div>

        <!-- Píldoras de Acceso Rápido a las 9 Ramas Estratégicas -->
        <div style="margin-top:-8px; margin-bottom:18px;">
          <div style="font-size:11px; color:var(--gold); font-weight:bold; margin-bottom:8px; display:flex; justify-content:space-between; align-items:center;">
            <span>🔥 Casos Destacados por Rama (Haz clic para cargar el tema):</span>
            <a href="javascript:void(0)" onclick="switchTab('ideas')" style="color:var(--gold); font-size:11px; text-decoration:none; font-weight:bold;">📚 Ver Catálogo Completo (153+ Temas · Auto-Actualizable) →</a>
          </div>

          <div style="margin-bottom:8px; display:flex; flex-wrap:wrap; align-items:center; gap:6px;">
            <span style="font-size:10px; color:#f59e0b; font-weight:bold; width:130px;">⚔️ GUERRAS DE TITANES:</span>
            <button type="button" class="pill-btn" style="border-color:var(--gold); color:var(--gold-light);" onclick="setQuickTopic('Ferrari vs Lamborghini: El Insulto que Creó a una Leyenda')">🏎️ Ferrari vs Lamborghini</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('Ford vs Ferrari: La Venganza de Le Mans 1966')">🏁 Ford vs Ferrari</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('Nike vs Adidas: La Guerra de Zapatillas y la Traición Fraternal')">👟 Nike vs Adidas</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('Adidas vs Puma: La Guerra a Muerte de los Hermanos Dassler')">👟 Adidas vs Puma</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('Coca-Cola vs Pepsi: La Guerra de los Refrescos que Llegó a la Guerra Fría')">🥤 Coca-Cola vs Pepsi</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('Apple vs Microsoft: La Traición del Sistema Operativo')">🍏 Apple vs Microsoft</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('Nvidia vs AMD: El Cártel de los Microchips de Inteligencia Artificial')">⚡ Nvidia vs AMD</button>
          </div>

          <div style="margin-bottom:8px; display:flex; flex-wrap:wrap; align-items:center; gap:6px;">
            <span style="font-size:10px; color:#4ade80; font-weight:bold; width:130px;">🚀 BIOGRAFÍAS & TITANES:</span>
            <button type="button" class="pill-btn" style="border-color:#4ade80;" onclick="setQuickTopic('La Oscura Biografía de Coca-Cola: Del Elixir con Cocaína al Monopolio del Agua')">🥤 Biografía Coca-Cola</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('Nike y Phil Knight: El Maletero que Conquistó el Deporte Mundial')">👟 Biografía Nike</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('Red Bull: La Empresa que No Fabrica Bebidas')">🪂 Red Bull</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('Nintendo: De la Yakuza a Super Mario (El Secreto de 1889)')">🎮 Nintendo 1889</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('Lego: El Carpintero que Sobrevivió a 3 Incendios para Dominar el Planeta')">🧱 Lego</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('McDonald\'s: El Negocio Inmobiliario Disfrazado de Hamburguesas')">🍔 McDonald's Real Estate</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('Zara e Inditex: El Secreto Español que Creó al Hombre Más Rico del Mundo')">👗 Zara / Inditex</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('Tesla: La Apuesta Suicida que Convirtió a Elon Musk en Titán')">🔋 Tesla & Musk</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('OpenAI: La Guerra Secreta de la Inteligencia Artificial')">🤖 OpenAI</button>
          </div>

          <div style="margin-bottom:8px; display:flex; flex-wrap:wrap; align-items:center; gap:6px;">
            <span style="font-size:10px; color:#60a5fa; font-weight:bold; width:130px;">📉 CAÍDA DE GIGANTES:</span>
            <button type="button" class="pill-btn" onclick="setQuickTopic('Blockbuster: El Imperio de 8.000 Millones que Netflix Borró del Mapa')">📼 Blockbuster</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('WeWork: La Ilusión de 47.000 Millones que Colapsó en Días')">🏢 WeWork ($47B)</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('Nokia: El Monstruo de los Teléfonos que Olvidó el Futuro')">📱 Nokia</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('BlackBerry: El Teléfono de Presidentes que Steve Jobs Asesinó')">⌨️ BlackBerry</button>
          </div>

          <div style="display:flex; flex-wrap:wrap; align-items:center; gap:6px;">
            <span style="font-size:10px; color:#fbbf24; font-weight:bold; width:130px;">👑 MONOPOLIOS CLÁSICOS:</span>
            <button type="button" class="pill-btn" onclick="setQuickTopic('El Cártel de la Cerveza: El Conglomerado que Controla lo que Bebes')">🍺 Cártel de Cerveza</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('Ticketmaster y Live Nation: La Mafia Legal de la Música en Vivo')">🎟️ Ticketmaster</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('Theranos y Elizabeth Holmes: La Mayor Estafa de Silicon Valley')">🩸 Theranos</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('De Beers y la Gran Mentira de los Diamantes')">💎 De Beers</button>
            <button type="button" class="pill-btn" onclick="setQuickTopic('Rolex: El Huérfano que Inventó el Lujo y la Fundación Secreta de Ginebra')">⌚ Rolex</button>
          </div>
        </div>

        <div style="display: flex; gap: 20px;">
          <div class="form-group" style="flex: 1;">
            <label>Idioma de Destino</label>
            <select id="select-idioma">
              <option value="es">Español (MONOPOLIO CERO)</option>
              <option value="en">Inglés (MONOPOLY ZERO)</option>
              <option value="ambos" selected>Ambos Canales (ES + EN con mismos visuales)</option>
            </select>
          </div>
          <div class="form-group" style="flex: 1;">
            <label>Modo de Ejecución</label>
            <select id="select-modo">
              <option value="completo" selected>🚀 Documental Largo (11 min + 3 Shorts + Miniaturas)</option>
              <option value="short_solo">📱 Short Rápido Independiente (45s en 9:16 nativo)</option>
              <option value="preview">🔬 Vista Previa Económica (~$0.02 USD)</option>
            </select>
          </div>
        </div>

        <div class="form-group" style="margin-top: 14px;">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <label style="margin-bottom:0;">🎙️ Voz del Narrador (Español)</label>
            <span style="font-size:11px; color:var(--gold);">Fluidez y dicción rápida (140-155 pal/min) · Sin asma ni fatiga</span>
          </div>
          <select id="select-voz" onchange="updateVoicePreview()" style="font-weight:600;">
            <option value="ziigB5Dny14v5lDIHo0x" selected>🎙️ Voz Masculina Predeterminada Oficial (ziigB5Dny14v5lDIHo0x)</option>
            <option value="ymzRMT3KhmGqv6KLkAFb">💎 Voz Femenina Oficial (ymzRMT3KhmGqv6KLkAFb · Documental & Elegancia)</option>
          </select>
        </div>

        <!-- Reproductor de Muestra en Vivo -->
        <div style="background:#090d14; border:1px solid #1a2233; border-radius:8px; padding:12px 16px; margin-bottom:16px;">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <span style="font-size:12px; color:var(--silver); font-weight:600;">🎧 Muestra de audio de la voz seleccionada:</span>
            <span id="voice-sample-tag" style="font-size:11px; color:var(--gold); font-family:monospace;">🎙️ Voz Masculina Predeterminada Oficial</span>
          </div>
          <audio id="audio-voice-preview" controls style="width:100%; height:36px;" src="/work_files/_voice_samples/sergio_mastered.mp3"></audio>
          <div style="display:flex; flex-wrap:wrap; gap:12px; margin-top:8px; font-size:11px; color:var(--text-muted);">
            <span style="color:#8b949e;">Voces oficiales del canal:</span>
            <a href="javascript:void(0)" onclick="selectAndPlayVoice('ziigB5Dny14v5lDIHo0x')" style="color:var(--gold); text-decoration:none; font-weight:bold;">🎙️ Probar Voz Masculina Predeterminada</a>
            <a href="javascript:void(0)" onclick="selectAndPlayVoice('ymzRMT3KhmGqv6KLkAFb')" style="color:#ec4899; text-decoration:none; font-weight:bold;">💎 Probar Voz Femenina Oficial</a>
          </div>
        </div>

        <div style="margin-top: 14px; margin-bottom: 18px; background:#0d1117; border:1px solid #1f293d; border-radius:8px; padding:12px 16px;">
          <label style="display:inline-flex; align-items:center; gap:10px; cursor:pointer; font-size:13px; color:var(--gold-light); margin-bottom:0;">
            <input type="checkbox" id="chk-auto-pause" checked style="width:18px; height:18px; accent-color:var(--gold); cursor:pointer;">
            <span>⏸️ <strong>Pausar automáticamente tras generar imágenes</strong> para subir videos manuales (Runway / Kling / Pavo / Hailuo)</span>
          </label>
          <div style="font-size:11px; color:var(--text-muted); margin-left:28px; margin-top:3px;">
            El programa esperará en las tarjetas de abajo a que generes y subas tus clips antes de armar el montaje final.
          </div>
        </div>

        <button class="btn" onclick="startProduction()">▶ Generar Documental</button>
      </div>

      <!-- Consola de Progreso en Vivo -->
      <div class="card" id="box-progreso" style="display:none;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; flex-wrap:wrap; gap:10px;">
          <h3 style="font-size: 16px;">Progreso de Producción: <span id="status-step" style="color:var(--gold);">Iniciando...</span></h3>
          <div style="display:flex; gap:8px;">
            <button id="btn-pause-toggle" class="btn btn-secondary" onclick="togglePause()" style="display:none; font-size:12px; padding:6px 14px;">
              ⏸️ Pausar
            </button>
            <button id="btn-reassemble" class="btn btn-secondary" onclick="triggerReassemble()" style="display:none; font-size:12px; padding:6px 14px; border-color:var(--gold); color:var(--gold);">
              🔄 Re-ensamblar Video con Nuevos Clips
            </button>
          </div>
        </div>
        <div class="progress-bar">
          <div class="progress-fill" id="progress-fill"></div>
        </div>
        <div id="progress-stats" style="display:flex; justify-content:space-between; align-items:center; margin-top:8px; font-size:13px; font-family:monospace;">
          <span id="progress-pct" style="color:var(--gold); font-weight:bold;">0%</span>
          <span id="progress-elapsed" style="color:var(--text-muted);">⏱ 00:00</span>
          <span id="progress-eta" style="color:#58a6ff;">⏳ ETA: calculando...</span>
        </div>

        <!-- Banner de Pausa Activa con Botón Destacado -->
        <div id="pause-banner" style="display:none; background: linear-gradient(135deg, #2b1f00 0%, #151003 100%); border: 2px solid var(--gold); border-radius: 10px; padding: 18px; margin: 16px 0; text-align: center; box-shadow: 0 0 25px rgba(212,175,55,0.3);">
          <div style="font-size: 16px; font-weight: 800; color: var(--gold); margin-bottom: 6px; letter-spacing: 0.5px;">
            ⏸️ PRODUCCIÓN EN PAUSA — ESPERANDO TUS VIDEOS
          </div>
          <p style="font-size: 13px; color: var(--silver); margin-bottom: 14px; max-width: 650px; margin-left: auto; margin-right: auto; line-height: 1.4;">
            Las imágenes y prompts de las 6 escenas clave están listos abajo. Copia los prompts, genera los videos en tu IA (Runway Gen-4, Kling, Hailuo, Pavo) y sube los archivos .mp4. Cuando estés listo, haz clic en el botón dorado para continuar con el montaje.
          </p>
          <button class="btn" onclick="resumeProduction()" style="background: linear-gradient(135deg, var(--gold) 0%, #ffdf79 100%); color:#000; font-weight:900; font-size:14px; padding:12px 28px; box-shadow: 0 0 20px rgba(212,175,55,0.6); cursor:pointer;">
            ▶ CONTINUAR PRODUCCIÓN AHORA
          </button>
        </div>

        <div class="console-box" id="console-logs"></div>
        <!-- Panel de Escenas Héroe para Runway Manual -->
        <div id="runway-heroes-panel" style="display:none; margin-top:20px; border-top: 1px solid var(--card-border); padding-top:15px;">
          <h3 style="font-size:15px; color:var(--gold); margin-bottom:10px;">🎬 Escenas Héroe — Sube clips de Runway Web (Opcional)</h3>
          <p style="font-size:12px; color:var(--text-muted); margin-bottom:12px;">Genera estos clips en <a href="https://app.runwayml.com" target="_blank" style="color:#58a6ff;">app.runwayml.com</a> usando tus créditos web. Sube la imagen + copia el prompt. Luego arrastra el .mp4 aquí.</p>
          <div id="heroes-grid" style="display:grid; grid-template-columns:repeat(auto-fill, minmax(280px, 1fr)); gap:12px;"></div>
        </div>
      </div>
    </div>

    <!-- TAB SHORTS: SHORTS INDEPENDIENTES & LOTE SEMANAL -->
    <div id="tab-shorts" class="tab-content">
      <div class="section-header">
        <h1 class="section-title">Fábrica de Shorts & Lote Semanal (9:16)</h1>
        <p class="section-desc">Píldoras virales de 45 segundos con visuales nativos verticales, narración y música noir. Produce los 7 Shorts de la semana de un clic con el Cerebro o genera casos individuales.</p>
      </div>

      <!-- PANEL PRINCIPAL: LOTE SEMANAL (7 SHORTS CON CEREBRO) -->
      <div class="card" style="border: 1px solid rgba(212, 175, 55, 0.4); background: linear-gradient(180deg, rgba(20,24,33,0.95) 0%, rgba(13,17,23,0.98) 100%); margin-bottom: 25px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; flex-wrap:wrap; gap:12px;">
          <div>
            <div style="display:flex; align-items:center; gap:8px;">
              <span style="font-size:22px;">📅</span>
              <h2 style="font-size:17px; font-weight:700; color:var(--gold); margin:0;">Semana de Shorts (7 Videos de un Clic)</h2>
              <span style="background:rgba(212,175,55,0.15); color:var(--gold); font-size:10px; font-weight:700; padding:3px 8px; border-radius:4px; border:1px solid rgba(212,175,55,0.3);">🧠 CEREBRO ANTI-REPETICIÓN</span>
              <span style="background:rgba(56,189,248,0.15); color:#38bdf8; font-size:10px; font-weight:700; padding:3px 8px; border-radius:4px; border:1px solid rgba(56,189,248,0.3);">⚙️ COLA 1 A 1</span>
            </div>
            <p style="font-size:12px; color:var(--text-muted); margin:4px 0 0 0;">Genera automáticamente los 7 shorts de Lunes a Domingo cubriendo las 6 ramas editoriales. El Cerebro descarta todo lo ya producido y los renderiza uno por uno sin saturar el sistema.</p>
          </div>
          <div style="display:flex; gap:10px; align-items:center; flex-wrap:wrap;">
            <select id="select-weekly-idioma" style="padding:7px 12px; font-size:12px; background:#161b22; color:#fff; border:1px solid var(--card-border); border-radius:6px;">
              <option value="ambos" selected>🌐 Ambos Canales (ES + EN / 14 Masters)</option>
              <option value="es">🇪🇸 Solo Español (MONOPOLIO CERO)</option>
              <option value="en">🇺🇸 Solo Inglés (MONOPOLY ZERO)</option>
            </select>
            <button class="btn btn-secondary" onclick="generateWeeklyPlan()" style="padding:8px 14px; font-size:12px;">🧠 Generar Plan Semanal</button>
            <button id="btn-start-weekly" class="btn" onclick="startWeeklyProduction()" style="padding:8px 16px; font-size:12px; display:none; box-shadow: 0 0 12px rgba(212,175,55,0.4);">🚀 Producir Semana Completa (7 en Cola)</button>
          </div>
        </div>

        <!-- MONITOR DE COLA SEMANAL ACTIVA -->
        <div id="weekly-queue-box" style="display:none; background:#0d1117; border:1px solid rgba(56,189,248,0.35); border-radius:8px; padding:16px; margin-bottom:18px;">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; flex-wrap:wrap; gap:10px;">
            <div style="display:flex; align-items:center; gap:8px;">
              <span id="weekly-queue-spinner" style="font-size:16px; animation:spin 1s linear infinite; display:inline-block;">⚙️</span>
              <span id="weekly-queue-header" style="font-size:13px; font-weight:700; color:#38bdf8;">Procesando Cola Semanal (Short 1 de 7)...</span>
            </div>
            <div style="display:flex; gap:8px; align-items:center;">
              <span id="weekly-queue-timer" style="font-size:12px; color:var(--text-muted); font-family:monospace;">00:00</span>
              <button class="btn btn-secondary" onclick="cancelWeeklyQueue()" style="padding:4px 10px; font-size:11px; color:#f85149; border-color:#f85149;">⏹️ Detener Cola</button>
              <button class="btn btn-secondary" onclick="resetWeeklyQueue()" style="padding:4px 10px; font-size:11px; color:#8b949e;" title="Forzar reinicio del estado de la cola">🔄 Reset</button>
            </div>
          </div>
          <!-- Barra de Progreso Global -->
          <div style="width:100%; height:8px; background:#21262d; border-radius:4px; overflow:hidden; margin-bottom:10px;">
            <div id="weekly-progress-bar" style="width:0%; height:100%; background:linear-gradient(90deg, #38bdf8, #eab308); transition:width 0.4s ease;"></div>
          </div>
          <div id="weekly-queue-log" style="font-size:11px; font-family:monospace; color:#8b949e; background:#05070a; padding:8px 12px; border-radius:6px; max-height:85px; overflow-y:auto; line-height:1.4;">Iniciando cola...</div>
          <div id="weekly-finished-actions" style="display:none; margin-top:12px; padding-top:10px; border-top:1px solid #21262d; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
            <div style="font-size:11px; color:#3fb950; font-weight:600;">✨ ¡Lote archivado en el Cerebro! Todos los videos listos para subir.</div>
            <div style="display:flex; gap:8px;">
              <button type="button" class="btn btn-secondary" onclick="openFolder('ES', '')" style="padding:4px 10px; font-size:11px;">📁 Ver en LISTOS_PARA_SUBIR/ES</button>
              <button type="button" class="btn btn-secondary" onclick="openFolder('EN', '')" style="padding:4px 10px; font-size:11px;">📁 Ver en LISTOS_PARA_SUBIR/EN</button>
              <button type="button" class="btn" onclick="resetWeeklyQueue(); generateWeeklyPlan();" style="padding:4px 12px; font-size:11px; box-shadow:0 0 8px rgba(212,175,55,0.4);">✨ Planificar Siguiente Semana</button>
            </div>
          </div>
        </div>

        <!-- CONTENEDOR DEL PLAN DE 7 DÍAS -->
        <div id="weekly-plan-container">
          <div style="text-align:center; padding:28px 20px; color:var(--text-muted); background:rgba(13,17,23,0.5); border-radius:8px; border:1px dashed var(--card-border);">
            <div style="font-size:26px; margin-bottom:8px;">🗓️</div>
            <div style="font-size:14px; color:#c9d1d9; font-weight:600; margin-bottom:4px;">Tu semana aún no está planificada</div>
            <div style="font-size:12px; margin-bottom:14px;">Haz clic en <strong>"Generar Plan Semanal"</strong> para que el Cerebro seleccione 7 investigaciones exclusivas sin repetir ningún tema anterior.</div>
            <button class="btn" onclick="generateWeeklyPlan()" style="padding:8px 18px; font-size:12px;">✨ Generar Plan de la Semana Ahora</button>
          </div>
        </div>
      </div>

      <!-- PANEL SECUNDARIO: PRODUCCIÓN INDIVIDUAL (1 A 1) -->
      <div class="card" style="opacity: 0.95;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; flex-wrap:wrap; gap:10px;">
          <div>
            <h3 style="font-size:14px; font-weight:700; color:#c9d1d9; margin:0;">O Produce un Short Individual Específico</h3>
            <p style="font-size:11px; color:var(--text-muted); margin:2px 0 0 0;">Si solo necesitas crear un caso puntual fuera del lote semanal.</p>
          </div>
          <button class="btn btn-secondary" onclick="loadShortIdeas()" style="padding:6px 12px; font-size:11px;">💡 Sugerir Micro-Temas</button>
        </div>

        <div class="form-group">
          <label style="font-size:11px;">Tema o Curiosidad del Short Individual</label>
          <input type="text" id="input-short-tema" placeholder="Ej: Por qué Rolex destruye sus propios relojes sin vender">
        </div>

        <div style="margin-bottom:16px;">
          <div style="font-size:11px; color:var(--text-muted); margin-bottom:8px; text-transform:uppercase; letter-spacing:0.5px;">⚡ O elige un caso viral de las 9 ramas:</div>
          
          <div style="margin-bottom:8px; display:flex; flex-wrap:wrap; align-items:center; gap:6px;">
            <span style="font-size:10px; color:#f59e0b; font-weight:bold; width:130px;">⚔️ GUERRAS:</span>
            <button type="button" class="pill-btn" onclick="setShortTopic('Nike vs Adidas: La Guerra de Zapatillas y la Traición Fraternal')">👟 Nike vs Adidas</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('Coca-Cola vs Pepsi: La Guerra de los Refrescos que Llegó a la Guerra Fría')">🥤 Coca-Cola vs Pepsi</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('Apple vs Microsoft: La Traición del Sistema Operativo')">🍏 Apple vs Microsoft</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('Nvidia vs AMD: El Cártel de los Microchips de Inteligencia Artificial')">⚡ Nvidia vs AMD</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('Guerra del Streaming: La Trampa de los 100 Mil Millones de Dólares')">📺 Streaming Wars</button>
          </div>

          <div style="margin-bottom:8px; display:flex; flex-wrap:wrap; align-items:center; gap:6px;">
            <span style="font-size:10px; color:#60a5fa; font-weight:bold; width:130px;">📉 CAÍDA DE GIGANTES:</span>
            <button type="button" class="pill-btn" onclick="setShortTopic('Blockbuster: El Imperio de 8.000 Millones que Netflix Borró del Mapa')">📼 Blockbuster</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('WeWork: La Ilusión de 47.000 Millones que Colapsó en Días')">🏢 WeWork ($47B)</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('Nokia: El Monstruo de los Teléfonos que Olvidó el Futuro')">📱 Nokia</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('BlackBerry: El Teléfono de Presidentes que Steve Jobs Asesinó')">⌨️ BlackBerry</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('Kodak: La Empresa que Inventó la Cámara Digital y la Enterró')">📷 Kodak</button>
          </div>

          <div style="margin-bottom:8px; display:flex; flex-wrap:wrap; align-items:center; gap:6px;">
            <span style="font-size:10px; color:#4ade80; font-weight:bold; width:130px;">🚀 TITANES & DINERO:</span>
            <button type="button" class="pill-btn" onclick="setShortTopic('McDonald\'s: El Negocio Inmobiliario Disfrazado de Hamburguesas')">🍔 McDonald's Real Estate</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('OpenAI: La Guerra Secreta de la Inteligencia Artificial')">🤖 OpenAI / ChatGPT</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('Tesla: La Apuesta Suicida que Convirtió a Elon Musk en Titán')">🔋 Tesla & Musk</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('Zara e Inditex: El Secreto Español que Creó al Hombre Más Rico del Mundo')">👗 Zara / Inditex</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('Bitcoin: La Rebelión Financiera y los Nuevos Reyes Ocultos')">🪙 Bitcoin</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('Samsung y la República de Corea: La Dinastía Intocable')">📱 Samsung</button>
          </div>

          <div style="display:flex; flex-wrap:wrap; align-items:center; gap:6px;">
            <span style="font-size:10px; color:#fbbf24; font-weight:bold; width:130px;">👑 MONOPOLIOS CLÁSICOS:</span>
            <button type="button" class="pill-btn" onclick="setShortTopic('El Cártel de la Cerveza: El Conglomerado que Controla lo que Bebes')">🍺 Cártel de la Cerveza</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('Ticketmaster y Live Nation: La Mafia Legal de la Música en Vivo')">🎟️ Ticketmaster</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('Theranos y Elizabeth Holmes: La Mayor Estafa de Silicon Valley')">🩸 Theranos</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('De Beers y la Gran Mentira de los Diamantes')">💎 De Beers</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('TSMC: La Isla de Silicio que Puede Detener la Civilización')">🔬 TSMC</button>
            <button type="button" class="pill-btn" onclick="setShortTopic('Por Qué Rolex Destruye sus Relojes sin Vender')">⌚ Rolex</button>
          </div>
        </div>

        <div id="short-suggestions-filter" style="display:none; margin-bottom:10px; gap:6px; flex-wrap:wrap; padding:8px 10px; background:#0d1117; border:1px solid var(--card-border); border-radius:6px;">
          <span style="font-size:11px; color:var(--gold); align-self:center; font-weight:bold; margin-right:4px;">Filtrar Sugerencias:</span>
          <button type="button" class="pill-btn active-pill" onclick="loadShortIdeas('Todos')">✨ Todos Variados</button>
          <button type="button" class="pill-btn" onclick="loadShortIdeas('guerras_empresariales')">⚔️ Guerras Empresariales</button>
          <button type="button" class="pill-btn" onclick="loadShortIdeas('ascenso_caida')">📉 Caída de Gigantes</button>
          <button type="button" class="pill-btn" onclick="loadShortIdeas('titanes_innovacion')">🚀 Titanes & Innovación</button>
          <button type="button" class="pill-btn" onclick="loadShortIdeas('cotidianos')">🛒 Monopolios Cotidianos</button>
          <button type="button" class="pill-btn" onclick="loadShortIdeas('true_crime')">🕵️ True Crime</button>
        </div>

        <div id="short-suggestions" style="margin-bottom:15px; display:none;"></div>

        <div class="form-group">
          <label>Canal de Destino</label>
          <select id="select-short-idioma">
            <option value="ambos" selected>Ambos Canales (ES + EN con mismos visuales)</option>
            <option value="es">Español (MONOPOLIO CERO)</option>
            <option value="en">Inglés (MONOPOLY ZERO)</option>
          </select>
        </div>

        <button class="btn" onclick="startIndependentShort()">⚡ Generar Short Individual en 9:16</button>
      </div>
    </div>

    <!-- TAB 2: RADAR DE IDEAS -->
    <div id="tab-ideas" class="tab-content">
      <div class="section-header" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
        <div>
          <h1 class="section-title">Catálogo Maestro & Radar de Ideas</h1>
          <p class="section-desc">Selecciona investigaciones de alto impacto en Inteligencia Artificial, Big Tech y Monopolios, o genera nuevas con IA.</p>
        </div>
        <div style="display:flex; gap:8px;">
          <button class="btn btn-secondary" onclick="loadIdeas(window._currentCategory, false)">📚 Catálogo Maestro</button>
          <button class="btn" onclick="loadIdeas(window._currentCategory, true)" style="box-shadow: 0 0 10px rgba(212,175,55,0.4);">✨ Generar Nuevas con IA</button>
        </div>
      </div>

      <!-- Filtros por Categoría de las 9 Ramas -->
      <div id="idea-category-pills" style="display:flex; gap:8px; margin-bottom:18px; flex-wrap:wrap;">
        <button class="pill-btn active-pill" onclick="filterIdeasCategory('Todos')">🌐 Todos (104)</button>
        <button class="pill-btn" onclick="filterIdeasCategory('Guerras Empresariales')">⚔️ Guerras Empresariales</button>
        <button class="pill-btn" onclick="filterIdeasCategory('Ascenso y Caída de Gigantes')">📉 Ascenso y Caída de Gigantes</button>
        <button class="pill-btn" onclick="filterIdeasCategory('Titanes & Innovación')">🚀 Titanes & Innovación</button>
        <button class="pill-btn" onclick="filterIdeasCategory('Monopolios Cotidianos')">🛒 Monopolios Cotidianos</button>
        <button class="pill-btn" onclick="filterIdeasCategory('True Crime & Fraudes')">🕵️ True Crime & Fraudes</button>
        <button class="pill-btn" onclick="filterIdeasCategory('Poder en la Sombra & Dinastías')">👑 Poder & Dinastías</button>
        <button class="pill-btn" onclick="filterIdeasCategory('Guerra Psicológica & Adicción')">🧠 Adicción & Guerra Psicológica</button>
        <button class="pill-btn" onclick="filterIdeasCategory('Geopolítica & Cuellos de Botella')">🚢 Geopolítica & Puntos de Asfixia</button>
        <button class="pill-btn" onclick="filterIdeasCategory('Inteligencia Artificial & Big Tech')">🤖 IA & Big Tech</button>
      </div>

      <div id="ideas-container">Cargando catálogo maestro...</div>
    </div>

    <!-- TAB 3: LISTOS PARA SUBIR -->
    <div id="tab-libreria" class="tab-content">
      <div class="section-header">
        <h1 class="section-title">Videos Listos para Subir</h1>
        <p class="section-desc">Copia títulos, descripción, tags y descarga miniaturas con un clic para YouTube Studio.</p>
      </div>
      <div id="library-container">Cargando videos listos...</div>
    </div>

    <!-- TAB: DIRECTOR DE EDICIÓN -->
    <div id="tab-director" class="tab-content">
      <div class="section-header">
        <h1 class="section-title">🎬 Director Autónomo de Edición</h1>
        <p class="section-desc">Auditoría, supervisión y certificación de calidad cinematográfica (Cero bucles, Sincronía Whisper, Pacing y Sonido EBU R128).</p>
      </div>
      <div id="director-report-container">Cargando reporte de dirección...</div>
    </div>

    <!-- TAB 4: CONSUMO DE SALDO -->
    <div id="tab-creditos" class="tab-content">
      <div class="section-header">
        <h1 class="section-title">Control de Créditos y Presupuesto</h1>
        <p class="section-desc">Monitoreo del gasto exacto en cada plataforma para evitar cobros sorpresa.</p>
      </div>
      <div class="card" id="credits-summary-container">Cargando métricas...</div>
    </div>

    <!-- TAB: YOUTUBE & REDES SOCIALES -->
    <div id="tab-youtube" class="tab-content">
      <div class="section-header">
        <h1 class="section-title">YouTube & Redes Sociales</h1>
        <p class="section-sub">Sube videos automáticamente y gestiona tu presencia en todas las plataformas</p>
      </div>

      <!-- AUTO-UPLOAD -->
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:20px; margin-bottom:24px;">
        <div style="background:rgba(255,255,255,0.04); border:1px solid rgba(255,255,255,0.08); border-radius:12px; padding:20px;">
          <h3 style="color:#FFD700; margin-bottom:12px;">📤 Subir a YouTube</h3>
          <p style="font-size:13px; color:#aaa; margin-bottom:14px;">Selecciona una carpeta de LISTOS_PARA_SUBIR y sube automáticamente con título, descripción, tags y miniatura.</p>
          <select id="yt-upload-folder" style="width:100%; padding:8px; background:#1a1a2e; color:#fff; border:1px solid #333; border-radius:6px; margin-bottom:10px;">
            <option value="">Cargando carpetas...</option>
          </select>
          <div style="display:flex; gap:10px;">
            <button class="btn" onclick="youtubeUpload()" style="padding:8px 16px; font-size:13px; background:#c00; border:none; color:#fff; border-radius:6px; cursor:pointer;">🚀 Subir a YouTube</button>
            <button class="btn btn-secondary" onclick="loadUploadFolders()" style="padding:8px 16px; font-size:13px; border-radius:6px; cursor:pointer;">🔄 Refrescar</button>
          </div>
          <div id="yt-upload-status" style="margin-top:10px; font-size:12px; color:#aaa;"></div>
        </div>

        <div style="background:rgba(255,255,255,0.04); border:1px solid rgba(255,255,255,0.08); border-radius:12px; padding:20px;">
          <h3 style="color:#00BFFF; margin-bottom:12px;">🧠 Auto-Generar Temas Nuevos</h3>
          <p style="font-size:13px; color:#aaa; margin-bottom:14px;">Gemini analiza noticias actuales y genera temas virales nuevos automáticamente. Se añaden al catálogo sin borrar los existentes.</p>
          <div style="display:flex; gap:10px; align-items:center;">
            <input type="number" id="refresh-count" value="10" min="1" max="20" style="width:60px; padding:8px; background:#1a1a2e; color:#fff; border:1px solid #333; border-radius:6px;">
            <button class="btn" onclick="refreshCatalog()" style="padding:8px 16px; font-size:13px; background:#2563eb; border:none; color:#fff; border-radius:6px; cursor:pointer;">🔄 Generar Temas</button>
          </div>
          <div id="refresh-status" style="margin-top:10px; font-size:12px; color:#aaa;"></div>
        </div>
      </div>

      <!-- MULTI-PLATAFORMA INFO -->
      <div style="background:rgba(255,255,255,0.04); border:1px solid rgba(255,255,255,0.08); border-radius:12px; padding:20px; margin-bottom:24px;">
        <h3 style="color:#FF6B6B; margin-bottom:12px;">📱 Multi-Plataforma (TikTok + Instagram)</h3>
        <p style="font-size:13px; color:#ccc; margin-bottom:8px;">Cada Short que produces ahora genera automáticamente 3 fichas de publicación:</p>
        <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:12px; margin-top:12px;">
          <div style="background:rgba(255,0,0,0.1); border:1px solid rgba(255,0,0,0.2); border-radius:8px; padding:12px; text-align:center;">
            <div style="font-size:24px;">▶️</div>
            <div style="font-weight:600; margin:4px 0;">YouTube</div>
            <div style="font-size:11px; color:#aaa;">FICHA_YOUTUBE_COPIAR.txt</div>
            <div style="font-size:11px; color:#aaa;">25+ tags SEO · Desc optimizada</div>
          </div>
          <div style="background:rgba(0,200,255,0.1); border:1px solid rgba(0,200,255,0.2); border-radius:8px; padding:12px; text-align:center;">
            <div style="font-size:24px;">🎵</div>
            <div style="font-weight:600; margin:4px 0;">TikTok</div>
            <div style="font-size:11px; color:#aaa;">FICHA_TIKTOK.txt</div>
            <div style="font-size:11px; color:#aaa;">Caption corta · #fyp #viral</div>
          </div>
          <div style="background:rgba(200,0,255,0.1); border:1px solid rgba(200,0,255,0.2); border-radius:8px; padding:12px; text-align:center;">
            <div style="font-size:24px;">📸</div>
            <div style="font-weight:600; margin:4px 0;">Instagram Reels</div>
            <div style="font-size:11px; color:#aaa;">FICHA_INSTAGRAM.txt</div>
            <div style="font-size:11px; color:#aaa;">Caption larga · 30 hashtags</div>
          </div>
        </div>
      </div>

      <!-- HISTORIAL DE SUBIDAS -->
      <div style="background:rgba(255,255,255,0.04); border:1px solid rgba(255,255,255,0.08); border-radius:12px; padding:20px;">
        <h3 style="color:#50fa7b; margin-bottom:12px;">📋 Historial de Subidas</h3>
        <div id="upload-history" style="font-size:13px; color:#aaa;">Cargando historial...</div>
      </div>
    </div>

    <!-- TAB 5: CLAVES API -->
    <div id="tab-claves" class="tab-content">
      <div class="section-header">
        <h1 class="section-title">Configuración de Claves API</h1>
        <p class="section-desc">Pega tus claves de forma segura y se guardarán en tu archivo local privado.</p>
      </div>

      <div class="card">
        <div class="form-group">
          <label>Google Gemini API Key (Guion, Investigación, Cerebro)</label>
          <input type="password" id="key-gemini" placeholder="AIzaSy...">
        </div>
        <div class="form-group">
          <label>ElevenLabs API Key (Voz Narrador Documental)</label>
          <input type="password" id="key-elevenlabs" placeholder="sk_...">
        </div>
        <div class="form-group">
          <label>ElevenLabs Voice ID (Voz en Español)</label>
          <input type="text" id="key-voice" placeholder="pNInz6obpgDQGcFmaJgB">
        </div>
        <div class="form-group">
          <label>Replicate API Token (Planos Visuales Flux)</label>
          <input type="password" id="key-replicate" placeholder="r8_...">
        </div>
        <div class="form-group">
          <label>Runway API Key (Opcional — Planos Héroe)</label>
          <input type="password" id="key-runway" placeholder="key_...">
        </div>
        <div class="form-group">
          <label>Udio API Key / Token de Sesión (Música Cinemática original — 2400 créditos)</label>
          <input type="password" id="key-udio" placeholder="Token o clave de tu cuenta HeatoX en udio.com">
        </div>

        <button class="btn" onclick="saveKeys()">💾 Guardar Todas las Claves</button>
      </div>
    </div>

    <!-- TAB 6: HORARIOS Y ESTRATEGIA DE PUBLICACIÓN -->
    <div id="tab-calendario" class="tab-content">
      <div class="section-header">
        <h1 class="section-title">Cronograma y Horarios de Publicación</h1>
        <p class="section-desc">Horarios estratégicos para maximizar impresiones, CTR y retención en la audiencia hispana e internacional.</p>
      </div>

      <!-- TARJETAS DE RESUMEN DE RITMO -->
      <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap: 15px; margin-bottom: 20px;">
        <div class="card" style="border-top: 3px solid var(--gold); margin-bottom:0;">
          <div style="font-size:12px; color:var(--gold); font-weight:700; text-transform:uppercase;">Documentales Largos</div>
          <div style="font-size:22px; font-weight:700; margin:6px 0;">2 por Semana</div>
          <div style="font-size:13px; color:var(--text-muted);">Jueves 7:00 PM & Domingos 6:30 PM (Hora VE/Miami)</div>
        </div>
        <div class="card" style="border-top: 3px solid #3fb950; margin-bottom:0;">
          <div style="font-size:12px; color:#3fb950; font-weight:700; text-transform:uppercase;">YouTube Shorts</div>
          <div style="font-size:22px; font-weight:700; margin:6px 0;">2 Diarios (14/sem)</div>
          <div style="font-size:13px; color:var(--text-muted);">12:30 PM (Almuerzo) y 8:00 PM (Prime Time)</div>
        </div>
        <div class="card" style="border-top: 3px solid #58a6ff; margin-bottom:0;">
          <div style="font-size:12px; color:#58a6ff; font-weight:700; text-transform:uppercase;">Regla del Algoritmo</div>
          <div style="font-size:22px; font-weight:700; margin:6px 0;">8 Horas Mínimo</div>
          <div style="font-size:13px; color:var(--text-muted);">Separación obligatoria entre Shorts para no canibalizar tráfico</div>
        </div>
      </div>

      <!-- CRONOGRAMA SEMANAL -->
      <div class="card">
        <h3 style="font-family:'Cinzel', serif; font-size:18px; margin-bottom:15px;">Calendario Semanal Maestro</h3>
        <table style="width:100%; border-collapse:collapse; font-size:13px; text-align:left;">
          <thead>
            <tr style="border-bottom:1px solid var(--card-border); color:var(--gold);">
              <th style="padding:10px 12px;">Día</th>
              <th style="padding:10px 12px;">12:30 PM (Short Almuerzo)</th>
              <th style="padding:10px 12px;">7:00 PM - 8:00 PM (Prime Time Noche)</th>
            </tr>
          </thead>
          <tbody>
            <tr style="border-bottom:1px solid #1c2128;">
              <td style="padding:12px; font-weight:700;">Lunes</td>
              <td style="padding:12px;"><span class="badge badge-green">Short</span> Gancho del video del domingo</td>
              <td style="padding:12px;"><span class="badge badge-yellow">Short</span> Curiosidad viral independiente</td>
            </tr>
            <tr style="border-bottom:1px solid #1c2128;">
              <td style="padding:12px; font-weight:700;">Martes</td>
              <td style="padding:12px;"><span class="badge badge-green">Short</span> Dato de shock del video largo</td>
              <td style="padding:12px;"><span class="badge badge-yellow">Short</span> Curiosidad viral independiente</td>
            </tr>
            <tr style="border-bottom:1px solid #1c2128;">
              <td style="padding:12px; font-weight:700;">Miércoles</td>
              <td style="padding:12px;"><span class="badge badge-green">Short</span> Momento de tensión / traición</td>
              <td style="padding:12px;"><span class="badge badge-yellow">Short</span> Curiosidad viral independiente</td>
            </tr>
            <tr style="border-bottom:1px solid #1c2128; background:rgba(212, 175, 55, 0.04);">
              <td style="padding:12px; font-weight:700; color:var(--gold);">Jueves</td>
              <td style="padding:12px;"><span class="badge badge-green">Short</span> Teaser del nuevo documental</td>
              <td style="padding:12px;"><strong>🎬 DOCUMENTAL LARGO #1 (7:00 PM)</strong> + Short Noche</td>
            </tr>
            <tr style="border-bottom:1px solid #1c2128;">
              <td style="padding:12px; font-weight:700;">Viernes</td>
              <td style="padding:12px;"><span class="badge badge-green">Short</span> Gancho del documental del jueves</td>
              <td style="padding:12px;"><span class="badge badge-yellow">Short</span> Curiosidad viral independiente</td>
            </tr>
            <tr style="border-bottom:1px solid #1c2128;">
              <td style="padding:12px; font-weight:700;">Sábado</td>
              <td style="padding:12px;"><span class="badge badge-green">Short</span> Dato oculto o escándalo</td>
              <td style="padding:12px;"><span class="badge badge-yellow">Short</span> Curiosidad viral independiente</td>
            </tr>
            <tr style="border-bottom:1px solid #1c2128; background:rgba(212, 175, 55, 0.04);">
              <td style="padding:12px; font-weight:700; color:var(--gold);">Domingo</td>
              <td style="padding:12px;"><span class="badge badge-green">Short</span> Teaser del nuevo documental</td>
              <td style="padding:12px;"><strong>🎬 DOCUMENTAL LARGO #2 (6:30 PM)</strong> + Short Noche</td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- PROTOCOLO DE PUBLICACIÓN -->
      <div class="card" style="border-left: 3px solid var(--gold);">
        <h3 style="font-family:'Cinzel', serif; font-size:16px; color:var(--gold); margin-bottom:8px;">⚡ Protocolo de los Primeros 30 Minutos de Publicación</h3>
        <ul style="font-size:13px; line-height:1.7; color:var(--text); padding-left:20px;">
          <li><strong>Pega el comentario fijado al instante:</strong> Formula la pregunta polémica que viene en tu ficha <code>SUBIR_A_YOUTUBE.md</code>.</li>
          <li><strong>Responde a los primeros 5 a 10 comentarios:</strong> Dales "Corazón" y contesta con una repregunta para duplicar el ratio de comentarios en el primer cuarto de hora.</li>
          <li><strong>Enlaza el video largo en cada Short:</strong> Usa siempre la opción <em>"Video Relacionado"</em> de YouTube Studio para que el Short le inyecte tráfico directo al documental.</li>
        </ul>
      </div>
    </div>

    <!-- TAB 7: BANCO EXTENSO DE MÚSICA & DIRECTOR MUSICAL -->
    <div id="tab-musica" class="tab-content">
      <div class="section-header">
        <h1 class="section-title">🎵 Gran Catálogo Musical & Director de Banda Sonora</h1>
        <p class="section-desc">Más de 75 pistas instrumentales de alta calidad sin copyright clasificadas por actos dramáticos, estado de ánimo y rotación anti-repetición automática para Documentales y Shorts.</p>
      </div>

      <!-- TARJETAS DE ESTADÍSTICAS -->
      <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 20px;">
        <div class="card" style="border-top: 3px solid var(--gold); margin-bottom:0;">
          <div style="font-size:11px; color:var(--gold); font-weight:700; text-transform:uppercase;">Catálogo Total</div>
          <div style="font-size:24px; font-weight:700; margin:6px 0;" id="music-total-tracks">78 Pistas</div>
          <div style="font-size:12px; color:var(--text-muted);" id="music-total-time">~3.8 Horas de Audio</div>
        </div>
        <div class="card" style="border-top: 3px solid #3fb950; margin-bottom:0;">
          <div style="font-size:11px; color:#3fb950; font-weight:700; text-transform:uppercase;">Rotación Dinámica</div>
          <div style="font-size:24px; font-weight:700; margin:6px 0; color:#3fb950;">Anti-Repetición</div>
          <div style="font-size:12px; color:var(--text-muted);">Memoria de últimos 10 videos</div>
        </div>
        <div class="card" style="border-top: 3px solid #58a6ff; margin-bottom:0;">
          <div style="font-size:11px; color:#58a6ff; font-weight:700; text-transform:uppercase;">Estructura Documental</div>
          <div style="font-size:24px; font-weight:700; margin:6px 0; color:#58a6ff;">4 Actos Magnates</div>
          <div style="font-size:12px; color:var(--text-muted);">Tensión → Ascenso → Clímax → Epílogo</div>
        </div>
        <div class="card" style="border-top: 3px solid #f0883e; margin-bottom:0;">
          <div style="font-size:11px; color:#f0883e; font-weight:700; text-transform:uppercase;">Shorts Verticales</div>
          <div style="font-size:24px; font-weight:700; margin:6px 0; color:#f0883e;">Ducking -18 dB</div>
          <div style="font-size:12px; color:var(--text-muted);">Ritmo rápido y alta retención</div>
        </div>
      </div>

      <!-- FILTROS POR CATEGORÍA Y BUSCADOR -->
      <div class="card" style="padding:16px 20px;">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
          <div style="display:flex; flex-wrap:wrap; gap:8px;" id="music-category-pills">
            <button type="button" class="pill-btn active-pill" onclick="filterMusicCategory('Todos')">🎧 Todas (78)</button>
            <button type="button" class="pill-btn" onclick="filterMusicCategory('tension_suspense')">⚡ Tensión & Suspenso</button>
            <button type="button" class="pill-btn" onclick="filterMusicCategory('investigation_mystery')">🔍 Investigación & Misterio</button>
            <button type="button" class="pill-btn" onclick="filterMusicCategory('tech_cyber_power')">💻 Big Tech & Silicio</button>
            <button type="button" class="pill-btn" onclick="filterMusicCategory('power_rise_luxury')">👑 Poder & Imperios</button>
            <button type="button" class="pill-btn" onclick="filterMusicCategory('climax_crisis_fall')">💥 Clímax & Caída</button>
            <button type="button" class="pill-btn" onclick="filterMusicCategory('aftermath_reflection')">🌅 Reflexión & Epílogo</button>
            <button type="button" class="pill-btn" onclick="filterMusicCategory('shorts_dynamic')">📱 Shorts Dinámicos</button>
          </div>
          <div style="min-width:240px;">
            <input type="text" id="music-search" placeholder="🔍 Buscar pista o tag..." oninput="filterMusicSearch()" style="padding:8px 12px; font-size:13px; width:100%; border-radius:6px; background:#0d1117; border:1px solid var(--card-border); color:#fff;">
          </div>
        </div>
      </div>

      <!-- GRILLA DE PISTAS -->
      <div id="music-grid-container" style="display:grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 15px; margin-top: 15px;">
        <div class="card" style="color:var(--gold);">Cargando catálogo musical...</div>
      </div>
    </div>

  </div>

  <script>
    function switchTab(tabId) {
      document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
      document.querySelectorAll('.nav-btn').forEach(el => el.classList.remove('active'));
      document.getElementById('tab-' + tabId).classList.add('active');
      event.target.classList.add('active');

      if (tabId === 'ideas') loadIdeas();
      if (tabId === 'libreria') loadLibrary();
      if (tabId === 'director') loadDirectorReport();
      if (tabId === 'claves') loadKeys();
      if (tabId === 'creditos') loadStatus();
      if (tabId === 'musica') loadMusicCatalog();
      if (tabId === 'shorts') checkWeeklyStatusOnTab();
      if (tabId === 'youtube') { loadUploadFolders(); loadUploadHistory(); }
    }

    let _allMusicTracks = [];
    let _activeMusicCategory = 'Todos';

    async function loadMusicCatalog() {
      const container = document.getElementById('music-grid-container');
      try {
        const res = await fetch('/api/music_catalog');
        const data = await res.json();
        if (data.status === 'ok') {
          _allMusicTracks = data.catalog || [];
          const trackCountEl = document.getElementById('music-total-tracks');
          const timeCountEl = document.getElementById('music-total-time');
          if (trackCountEl) trackCountEl.innerText = `${data.total_tracks} Pistas`;
          if (timeCountEl) timeCountEl.innerText = `~${data.total_hours} Horas de Audio`;
          renderMusicTracks();
        }
      } catch (err) {
        container.innerHTML = '<div class="card" style="color:var(--accent-red);">Error al cargar el catálogo musical.</div>';
      }
    }

    function filterMusicCategory(cat) {
      _activeMusicCategory = cat;
      const pills = document.querySelectorAll('#music-category-pills .pill-btn');
      pills.forEach(p => {
        if (p.getAttribute('onclick') && p.getAttribute('onclick').includes("'" + cat + "'")) {
          p.classList.add('active-pill');
          p.style.borderColor = 'var(--gold)';
          p.style.color = 'var(--gold)';
        } else {
          p.classList.remove('active-pill');
          p.style.borderColor = 'var(--card-border)';
          p.style.color = 'var(--silver)';
        }
      });
      renderMusicTracks();
    }

    function filterMusicSearch() {
      renderMusicTracks();
    }

    function renderMusicTracks() {
      const container = document.getElementById('music-grid-container');
      if (!container) return;
      const searchInput = document.getElementById('music-search');
      const query = (searchInput ? searchInput.value : '').toLowerCase().trim();

      const catBadges = {
        'tension_suspense': { label: '⚡ Tensión / Suspenso', color: '#f85149', bg: 'rgba(248,81,73,0.1)' },
        'investigation_mystery': { label: '🔍 Investigación / Misterio', color: '#58a6ff', bg: 'rgba(88,166,255,0.1)' },
        'tech_cyber_power': { label: '💻 Big Tech / Silicio', color: '#bc8cff', bg: 'rgba(188,140,255,0.1)' },
        'power_rise_luxury': { label: '👑 Poder / Riqueza', color: '#d29922', bg: 'rgba(210,153,34,0.1)' },
        'climax_crisis_fall': { label: '💥 Clímax / Caída', color: '#ff7b72', bg: 'rgba(255,123,114,0.1)' },
        'aftermath_reflection': { label: '🌅 Reflexión / Epílogo', color: '#3fb950', bg: 'rgba(63,185,80,0.1)' },
        'shorts_dynamic': { label: '📱 Short Dinámico', color: '#f0883e', bg: 'rgba(240,136,62,0.1)' }
      };

      let filtered = _allMusicTracks;
      if (_activeMusicCategory !== 'Todos') {
        filtered = filtered.filter(t => t.category === _activeMusicCategory);
      }
      if (query) {
        filtered = filtered.filter(t => 
          (t.title && t.title.toLowerCase().includes(query)) ||
          (t.description && t.description.toLowerCase().includes(query)) ||
          (t.tags && t.tags.some(tag => tag.toLowerCase().includes(query)))
        );
      }

      if (filtered.length === 0) {
        container.innerHTML = '<div class="card" style="color:var(--text-muted); grid-column: 1 / -1;">No se encontraron pistas para los filtros seleccionados.</div>';
        return;
      }

      container.innerHTML = filtered.map(t => {
        const badge = catBadges[t.category] || { label: t.category, color: 'var(--gold)', bg: 'rgba(212,175,55,0.1)' };
        const tagsHtml = (t.tags || []).map(tag => `<span style="font-size:10px; background:#161b22; color:#8b949e; padding:2px 6px; border-radius:4px; margin-right:4px;">#${tag}</span>`).join('');
        return `
          <div class="card" style="border: 1px solid var(--card-border); background:#0d1117; padding:15px; display:flex; flex-direction:column; justify-content:space-between; margin-bottom:0;">
            <div>
              <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:8px; gap:8px;">
                <span style="font-size:10px; font-weight:700; color:${badge.color}; background:${badge.bg}; padding:3px 8px; border-radius:12px; border:1px solid ${badge.color};">${badge.label}</span>
                <span style="font-size:11px; color:#8b949e; font-weight:600;">⏱️ ${t.duration_formatted} · ${t.filesize_mb} MB</span>
              </div>
              <div style="font-size:14px; font-weight:700; color:#fff; margin-bottom:6px;">${t.title}</div>
              <div style="font-size:12px; color:#8b949e; line-height:1.4; margin-bottom:10px; min-height:34px;">${t.description}</div>
              <div style="margin-bottom:12px;">${tagsHtml}</div>
            </div>
            <div>
              <audio controls preload="none" style="width:100%; height:32px; border-radius:4px;" src="/music_files/${t.relative_path}"></audio>
            </div>
          </div>
        `;
      }).join('');
    }

    async function loadDirectorReport() {
      const container = document.getElementById('director-report-container');
      container.innerHTML = '<div class="card" style="color:var(--gold);">🎬 Consultando reporte del Director de Edición...</div>';
      try {
        const res = await fetch('/api/director_report');
        const data = await res.json();
        if (data.status === 'ok' && data.report) {
          const r = data.report;
          const audits = r.audits || {};
          const antiRep = audits.anti_repetition || {};
          const titleSync = audits.title_sync || {};
          const pacing = audits.pacing || {};
          const sound = audits.sound_master || {};
          const isCertified = (r.status === 'CERTIFIED_PRO' || r.score >= 90);

          container.innerHTML = `
            <div class="card" style="background:linear-gradient(135deg, #131b26 0%, #0d1117 100%); border:2px solid ${isCertified ? '#2ea043' : 'var(--gold)'}; border-radius:12px; padding:24px; margin-bottom:20px;">
              <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:15px;">
                <div>
                  <div style="font-size:11px; color:var(--text-muted); text-transform:uppercase; letter-spacing:2px; font-weight:700;">AUDITORÍA DE DIRECCIÓN CINEMATOGRÁFICA</div>
                  <h2 style="font-family:'Cinzel', serif; font-size:22px; color:#fff; margin-top:4px;">Proyecto: <span style="color:var(--gold);">${r.project_slug || 'Documental Maestro'}</span></h2>
                </div>
                <div style="text-align:right;">
                  <div style="font-size:38px; font-weight:900; color:${isCertified ? '#2ea043' : 'var(--gold)'}; font-family:'Cinzel', serif; line-height:1;">
                    ${r.score}/100
                  </div>
                  <span class="badge ${isCertified ? 'badge-green' : 'badge-yellow'}" style="font-size:12px; padding:4px 12px; margin-top:6px; display:inline-block;">
                    ${isCertified ? '🏆 CERTIFIED PRO' : '⚠️ APROBADO CON OBSERVACIONES'}
                  </span>
                </div>
              </div>

              ${r.video_url ? `
                <div style="margin-top:20px; border-top:1px solid var(--card-border); padding-top:16px;">
                  <strong style="color:var(--gold); font-size:13px; display:block; margin-bottom:10px;">🎥 Master Final Verificado por Dirección:</strong>
                  <div style="max-width:720px;">
                    <video controls style="width:100%; border-radius:8px; border:1px solid var(--card-border); background:#000;" src="${r.video_url}"></video>
                  </div>
                </div>
              ` : ''}
            </div>

            <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:16px; margin-bottom:20px;">
              
              <!-- 1. ANTI-REPETICIÓN -->
              <div class="card" style="border-left:4px solid ${antiRep.status === 'PASS' ? '#2ea043' : '#e63946'}; margin-bottom:0;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                  <h3 style="font-size:14px; color:#fff;">🛡️ Cero Repetición / Bucles</h3>
                  <span class="badge ${antiRep.status === 'PASS' ? 'badge-green' : 'badge-red'}">${antiRep.status}</span>
                </div>
                <div style="font-size:24px; font-weight:bold; color:${antiRep.status === 'PASS' ? '#2ea043' : '#e63946'};">
                  ${antiRep.repetition_free_pct || 100}% Único
                </div>
                <p style="font-size:12px; color:var(--text-muted); margin-top:6px;">
                  ${antiRep.total_shots || 0} cortes analizados por hash MD5. Cero clips en bucle detectados.
                </p>
              </div>

              <!-- 2. SINCRONÍA TÍTULO WHISPER -->
              <div class="card" style="border-left:4px solid ${titleSync.status === 'PASS' ? '#2ea043' : '#e63946'}; margin-bottom:0;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                  <h3 style="font-size:14px; color:#fff;">⏱️ Sincronía Título (Whisper)</h3>
                  <span class="badge ${titleSync.status === 'PASS' ? 'badge-green' : 'badge-yellow'}">${titleSync.status}</span>
                </div>
                <div style="font-size:24px; font-weight:bold; color:#58a6ff;">
                  Delta: ${titleSync.delta_sec !== undefined ? titleSync.delta_sec + 's' : '0.0s'}
                </div>
                <p style="font-size:12px; color:var(--text-muted); margin-top:6px;">
                  Locución: t=${titleSync.spoken_time || 0}s | Título visual: t=${titleSync.title_card_start || 0}s (Duración: ${titleSync.duration || 0}s).
                </p>
              </div>

              <!-- 3. RITMO Y PACING -->
              <div class="card" style="border-left:4px solid ${pacing.status === 'PASS' ? '#2ea043' : '#e63946'}; margin-bottom:0;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                  <h3 style="font-size:14px; color:#fff;">⚡ Ritmo Cinematográfico</h3>
                  <span class="badge ${pacing.status === 'PASS' ? 'badge-green' : 'badge-yellow'}">${pacing.status}</span>
                </div>
                <div style="font-size:24px; font-weight:bold; color:var(--gold);">
                  ${pacing.average_duration || 0}s / corte
                </div>
                <p style="font-size:12px; color:var(--text-muted); margin-top:6px;">
                  Mín ${pacing.min_duration || 0}s · Máx ${pacing.max_duration || 0}s. Cortes estáticos largos: ${pacing.long_shots_count || 0}.
                </p>
              </div>

              <!-- 4. MASTER DE AUDIO BROADCAST -->
              <div class="card" style="border-left:4px solid ${sound.status === 'PASS' ? '#2ea043' : '#e63946'}; margin-bottom:0;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                  <h3 style="font-size:14px; color:#fff;">🔊 Audio EBU R128</h3>
                  <span class="badge ${sound.status === 'PASS' ? 'badge-green' : 'badge-yellow'}">${sound.status}</span>
                </div>
                <div style="font-size:24px; font-weight:bold; color:#7ee787;">
                  ${sound.integrated_lufs || -14} LUFS
                </div>
                <p style="font-size:12px; color:var(--text-muted); margin-top:6px;">
                  True Peak: ${sound.true_peak_db || -1} dBFS (Estándar YouTube: -14.0 LUFS). Ducking y Foley activos.
                </p>
              </div>

            </div>
          `;
        } else {
          container.innerHTML = '<div class="card"><p style="color:var(--text-muted);">No se encontraron auditorías completadas aún.</p></div>';
        }
      } catch (err) {
        container.innerHTML = '<div class="card" style="color:var(--accent-red);">Error al conectar con el Director de Edición.</div>';
      }
    }

    async function loadKeys() {
      const res = await fetch('/api/config');
      const data = await res.json();
      document.getElementById('key-gemini').value = data.GEMINI_API_KEY || '';
      document.getElementById('key-elevenlabs').value = data.ELEVENLABS_API_KEY || '';
      document.getElementById('key-voice').value = data.ELEVENLABS_VOICE_ES || '';
      document.getElementById('key-replicate').value = data.REPLICATE_API_TOKEN || '';
      document.getElementById('key-runway').value = data.RUNWAY_API_KEY || '';
      document.getElementById('key-udio').value = data.UDIO_API_KEY || '';
    }

    async function saveKeys() {
      const payload = {
        GEMINI_API_KEY: document.getElementById('key-gemini').value,
        ELEVENLABS_API_KEY: document.getElementById('key-elevenlabs').value,
        ELEVENLABS_VOICE_ES: document.getElementById('key-voice').value,
        REPLICATE_API_TOKEN: document.getElementById('key-replicate').value,
        RUNWAY_API_KEY: document.getElementById('key-runway').value,
        UDIO_API_KEY: document.getElementById('key-udio').value
      };
      const res = await fetch('/api/config', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      alert(data.message);
    }

    window._currentCategory = 'Todos';

    function setQuickTopic(title) {
      const inp = document.getElementById('input-tema');
      if (inp) {
        inp.value = title;
        inp.focus();
      }
    }

    function filterIdeasCategory(cat) {
      window._currentCategory = cat;
      const pills = document.querySelectorAll('#idea-category-pills .pill-btn');
      pills.forEach(p => {
        if (p.innerText.includes(cat) || (cat === 'Todos' && p.innerText.includes('Todos'))) {
          p.classList.add('active-pill');
          p.style.borderColor = 'var(--gold)';
          p.style.color = 'var(--gold)';
        } else {
          p.classList.remove('active-pill');
          p.style.borderColor = 'var(--card-border)';
          p.style.color = 'var(--silver)';
        }
      });
      loadIdeas(cat, false);
    }

    async function loadIdeas(category = 'Todos', forceAi = false) {
      const container = document.getElementById('ideas-container');
      const catName = category || window._currentCategory || 'Todos';
      container.innerHTML = `<div class="card" style="color:var(--gold);">${forceAi ? '🧠 Gemini está investigando casos inéditos de alto impacto en [' + catName + ']...' : '📚 Cargando catálogo maestro de [' + catName + ']...'}</div>`;
      try {
        const url = `/api/ideas?category=${encodeURIComponent(catName)}&force_ai=${forceAi}`;
        const res = await fetch(url);
        const data = await res.json();
        if (data.status === 'ok') {
          if (!data.ideas || data.ideas.length === 0) {
            container.innerHTML = '<div class="card" style="color:var(--text-muted);">No se encontraron temas para esta categoría. Haz clic en "✨ Generar Nuevas con IA".</div>';
            return;
          }
          container.innerHTML = data.ideas.map(it => `
            <div class="idea-card">
              <div style="flex:1; padding-right:15px;">
                <div style="display:flex; align-items:center; gap:8px; margin-bottom:6px; flex-wrap:wrap;">
                  <span class="badge ${it.is_duplicate ? 'badge-yellow' : 'badge-green'}">
                    ${it.is_duplicate ? '⚠️ Ya Realizado (' + (it.match_title || '') + ')' : '✅ Inédito / Listo'}
                  </span>
                  <span style="font-size:12px; color:var(--gold); font-weight:700;">${it.category}</span>
                  ${it.entity ? `<span style="font-size:11px; background:#1c2128; color:#8b949e; padding:2px 8px; border-radius:10px;">Entidad: ${it.entity}</span>` : ''}
                </div>
                <div class="idea-title" style="font-size:16px; margin-bottom:6px;">${it.title_es}</div>
                <div class="idea-sub" style="line-height:1.4;">${it.summary}</div>
                ${it.hook ? `<div style="font-size:12px; color:#58a6ff; margin-top:6px; font-style:italic;">🎬 Gancho Doc (15 min): "${it.hook}"</div>` : ''}
                ${it.short_hook ? `<div style="font-size:12px; color:#f0883e; margin-top:3px; font-style:italic;">⚡ Gancho Short (9:16): "${it.short_hook}"</div>` : ''}
              </div>
              <div style="display:flex; flex-direction:column; gap:8px; align-self:center; min-width:170px;">
                <button class="btn btn-secondary" onclick="useIdeaForDoc('${it.title_es.replace(/'/g, "\\'")}')" style="white-space:nowrap; padding:6px 12px; font-size:11px;">
                  🎬 Crear Documental
                </button>
                <button class="btn" onclick="useIdeaForShort('${it.title_es.replace(/'/g, "\\'")}')" style="white-space:nowrap; padding:6px 12px; font-size:11px; box-shadow:0 0 8px rgba(212,175,55,0.3);">
                  ⚡ Crear Short (9:16)
                </button>
              </div>
            </div>
          `).join('');
        }
      } catch (err) {
        container.innerHTML = '<div class="card" style="color:var(--accent-red);">Error cargando ideas. Verifica tu conexión y configuración.</div>';
      }
    }

    function useIdeaForDoc(title) {
      document.getElementById('input-tema').value = title;
      switchTab('crear');
      const el = document.getElementById('input-tema');
      if (el) el.scrollIntoView({ behavior: 'smooth' });
    }

    function useIdeaForShort(title) {
      document.getElementById('input-short-tema').value = title;
      switchTab('shorts');
      const el = document.getElementById('input-short-tema');
      if (el) el.scrollIntoView({ behavior: 'smooth' });
    }

    function useIdea(title) {
      useIdeaForDoc(title);
    }

    async function loadShortIdeas(cat = 'Todos') {
      const filterBox = document.getElementById('short-suggestions-filter');
      if (filterBox) filterBox.style.display = 'flex';
      const box = document.getElementById('short-suggestions');
      box.style.display = 'block';
      box.innerHTML = `<div style="color:var(--text-muted); font-size:13px;">💡 Cargando sugerencias para [${cat}]...</div>`;
      
      if (filterBox) {
        filterBox.querySelectorAll('.pill-btn').forEach(btn => {
          const btnTxt = btn.innerText.toLowerCase();
          const target = cat.toLowerCase().replace('_', ' ');
          if (btnTxt.includes(target) || (cat === 'Todos' && btnTxt.includes('todos'))) {
            btn.classList.add('active-pill');
            btn.style.borderColor = 'var(--gold)';
            btn.style.color = 'var(--gold)';
          } else {
            btn.classList.remove('active-pill');
            btn.style.borderColor = 'var(--card-border)';
            btn.style.color = 'var(--silver)';
          }
        });
      }

      try {
        const res = await fetch('/api/ideas_shorts?category=' + encodeURIComponent(cat));
        const data = await res.json();
        if (data.status === 'ok') {
          box.innerHTML = data.ideas.map(it => `
            <div style="background:#090c10; border:1px solid ${it.is_new ? '#b45309' : 'var(--card-border)'}; padding:10px 14px; border-radius:6px; margin-bottom:8px; display:flex; justify-content:space-between; align-items:center;">
              <div style="flex:1; padding-right:12px;">
                <div style="display:flex; align-items:center; gap:6px; margin-bottom:4px; flex-wrap:wrap;">
                  ${it.is_new ? '<span style="background:#b91c1c; color:#fff; font-size:10px; font-weight:bold; padding:2px 7px; border-radius:4px;">✨ NUEVO ESTILO</span>' : ''}
                  <span style="font-size:11px; color:var(--gold); font-weight:700;">${it.category}</span>
                </div>
                <strong style="color:#fff; font-size:13px; display:block; margin-bottom:3px;">${it.title}</strong>
                <div style="font-size:12px; color:#8b949e;">${it.punchline}</div>
              </div>
              <button class="btn btn-secondary" style="padding:5px 12px; font-size:11px; white-space:nowrap;" onclick="document.getElementById('input-short-tema').value = '${it.title.replace(/'/g, "\\'")}'; document.getElementById('input-short-tema').scrollIntoView({behavior:'smooth'});">Usar</button>
            </div>
          `).join('');
        }
      } catch (err) {
        box.innerHTML = '<div style="color:var(--accent-red); font-size:12px;">Error al obtener sugerencias.</div>';
      }
    }

    function setShortTopic(txt) {
      document.getElementById('input-short-tema').value = txt;
    }

    async function startIndependentShort() {
      const tema = document.getElementById('input-short-tema').value.trim();
      const idioma = document.getElementById('select-short-idioma').value;
      if (!tema) { alert('Ingresa un tema para el Short'); return; }

      switchTab('crear');
      document.getElementById('box-progreso').style.display = 'block';
      const res = await fetch('/api/produce', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ tema, idioma, modo: 'short_solo' })
      });
      const data = await res.json();
      if (data.status !== 'ok') { alert(data.message); }
      pollStatus();
    }

    // =========================================================================
    // PLANIFICADOR SEMANAL DE SHORTS (7 VIDEOS CON CEREBRO ANTI-REPETICIÓN)
    // =========================================================================
    let _weeklyPlan = [];
    let _weeklyPolling = false;

    async function generateWeeklyPlan() {
      const container = document.getElementById('weekly-plan-container');
      const startBtn = document.getElementById('btn-start-weekly');
      if (startBtn) startBtn.style.display = 'none';

      container.innerHTML = `
        <div style="text-align:center; padding:35px 20px; color:var(--text-muted); background:rgba(13,17,23,0.7); border-radius:8px; border:1px dashed var(--gold);">
          <div style="font-size:32px; margin-bottom:12px; animation:spin 2s linear infinite; display:inline-block;">🧠</div>
          <div style="font-size:15px; color:var(--gold); font-weight:700; margin-bottom:6px;">El Cerebro está diseñando tu semana...</div>
          <div style="font-size:12px; color:#8b949e; max-width:500px; margin:0 auto;">
            Escaneando <code>brain.db</code>, historial de Shorts y carpetas en <code>LISTOS_PARA_SUBIR</code> para descartar cualquier caso repetido y balancear las 6 ramas editoriales.
          </div>
        </div>
      `;

      try {
        const res = await fetch('/api/weekly_plan');
        const data = await res.json();
        if (data.status === 'ok' && data.plan && data.plan.length > 0) {
          _weeklyPlan = data.plan;
          renderWeeklyPlanGrid(_weeklyPlan);
          if (startBtn) startBtn.style.display = 'inline-block';
        } else {
          container.innerHTML = `
            <div style="text-align:center; padding:25px; color:#f85149; background:rgba(248,81,73,0.1); border-radius:8px; border:1px solid #f85149;">
              <p style="margin:0 0 10px 0; font-weight:600;">Error al generar el plan semanal: ${data.message || 'Error desconocido'}</p>
              <button class="btn btn-secondary" onclick="generateWeeklyPlan()">Reintentar</button>
            </div>
          `;
        }
      } catch (e) {
        container.innerHTML = `
          <div style="text-align:center; padding:25px; color:#f85149; background:rgba(248,81,73,0.1); border-radius:8px;">
            <p style="margin:0 0 10px 0;">Error de conexión con el servidor: ${e.message}</p>
            <button class="btn btn-secondary" onclick="generateWeeklyPlan()">Reintentar</button>
          </div>
        `;
      }
    }

    function renderWeeklyPlanGrid(plan) {
      const container = document.getElementById('weekly-plan-container');
      if (!container) return;

      const dayEmojis = {
        'Lunes': '🍺',
        'Martes': '🩸',
        'Miércoles': '🏦',
        'Jueves': '📱',
        'Viernes': '🌍',
        'Sábado': '🤖',
        'Domingo': '💎'
      };

      const html = `
        <div style="margin-bottom:12px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
          <div style="font-size:12px; color:var(--text-muted);">
            ✨ <strong>7 Shorts planificados para la semana</strong>. Puedes personalizar el título en español de cualquier día o hacer clic en <strong>"🎲 Cambiar"</strong> para rotar el tema sin repetir:
          </div>
          <button class="btn btn-secondary" onclick="generateWeeklyPlan()" style="padding:4px 10px; font-size:11px;">🔄 Regenerar Toda la Semana</button>
        </div>
        <div style="display:grid; grid-template-columns:repeat(auto-fill, minmax(290px, 1fr)); gap:12px;">
          ${plan.map((item, idx) => {
            const emoji = dayEmojis[item.day] || '📅';
            const status = item.status || 'pending';
            let statusBadge = '<span style="color:#8b949e; font-size:10px; background:#161b22; padding:2px 6px; border-radius:4px; border:1px solid #30363d;">⏳ Pendiente</span>';
            let cardBorder = 'border:1px solid var(--card-border);';
            
            if (status === 'running') {
              statusBadge = `<span style="color:#38bdf8; font-size:10px; background:rgba(56,189,248,0.15); padding:2px 6px; border-radius:4px; border:1px solid #38bdf8; font-weight:700;">⚙️ Renderizando (${item.progress || 0}%)</span>`;
              cardBorder = 'border:1px solid #38bdf8; box-shadow:0 0 10px rgba(56,189,248,0.25);';
            } else if (status === 'completed') {
              statusBadge = '<span style="color:#3fb950; font-size:10px; background:rgba(63,185,80,0.15); padding:2px 6px; border-radius:4px; border:1px solid #3fb950; font-weight:700;">✅ Listo</span>';
              cardBorder = 'border:1px solid #238636;';
            } else if (status === 'error') {
              statusBadge = '<span style="color:#f85149; font-size:10px; background:rgba(248,81,73,0.15); padding:2px 6px; border-radius:4px; border:1px solid #f85149;">❌ Error</span>';
            }

            return `
              <div id="weekly-card-${idx}" style="background:#0d1117; border-radius:8px; padding:12px; display:flex; flex-direction:column; justify-content:space-between; ${cardBorder} transition:all 0.3s ease;">
                <div>
                  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                    <div style="display:flex; align-items:center; gap:6px;">
                      <span style="font-size:16px;">${emoji}</span>
                      <strong style="font-size:12px; color:var(--gold); text-transform:uppercase; letter-spacing:0.5px;">${item.day}</strong>
                      <span style="font-size:10px; color:#8b949e;">(${item.date || ''})</span>
                    </div>
                    ${statusBadge}
                  </div>

                  <div style="display:flex; gap:6px; margin-bottom:8px; flex-wrap:wrap;">
                    <span style="background:rgba(212,175,55,0.12); color:var(--gold); font-size:10px; padding:2px 6px; border-radius:3px; font-weight:600;">${item.entity || ''}</span>
                    <span style="background:#21262d; color:#8b949e; font-size:10px; padding:2px 6px; border-radius:3px;">${item.branch || ''}</span>
                  </div>

                  <div style="margin-bottom:8px;">
                    <label style="font-size:10px; color:#8b949e; text-transform:uppercase; letter-spacing:0.4px;">Título ES (Editable):</label>
                    <input type="text" id="weekly-title-${idx}" value="${(item.title_es || '').replace(/"/g, '&quot;')}" 
                      onchange="_weeklyPlan[${idx}].title_es = this.value"
                      style="width:100%; font-size:11px; padding:5px 8px; background:#161b22; color:#fff; border:1px solid #30363d; border-radius:4px; margin-top:2px;">
                  </div>

                  ${item.title_en ? `
                    <div style="font-size:10px; color:#6e7681; margin-bottom:6px; font-style:italic; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${item.title_en}">
                      🇺🇸 EN: ${item.title_en}
                    </div>
                  ` : ''}

                  <div style="font-size:11px; color:#8b949e; line-height:1.35; margin-bottom:8px; background:rgba(22,27,34,0.6); padding:6px; border-radius:4px; border-left:2px solid var(--gold);">
                    "${item.punchline || ''}"
                  </div>
                </div>

                <div style="display:flex; justify-content:space-between; align-items:center; margin-top:6px; pt:6px; border-top:1px solid #21262d;">
                  <button type="button" class="btn btn-secondary" onclick="changeDayTopic(${item.day_index || idx + 1})" 
                    ${status === 'running' ? 'disabled style="opacity:0.5; cursor:not-allowed;"' : 'style="padding:3px 8px; font-size:10px;"'}>
                    🎲 Cambiar
                  </button>
                  ${item.result_folders && Object.keys(item.result_folders).length > 0 ? `
                    <span style="font-size:10px; color:#3fb950; font-weight:600;">📁 En disco</span>
                  ` : `
                    <span style="font-size:10px; color:#8b949e;">#${idx + 1} en cola</span>
                  `}
                </div>
              </div>
            `;
          }).join('')}
        </div>
      `;

      container.innerHTML = html;
    }

    async function changeDayTopic(dayIndex) {
      if (!_weeklyPlan || _weeklyPlan.length === 0) return;
      const idx = dayIndex - 1;
      const card = document.getElementById('weekly-card-' + idx);
      if (card) {
        card.style.opacity = '0.5';
      }

      const currentEntities = _weeklyPlan.map(p => p.entity).filter(Boolean);

      try {
        const res = await fetch('/api/weekly_plan/alternative', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({
            day_index: dayIndex,
            exclude_entities: currentEntities
          })
        });
        const data = await res.json();
        if (data.status === 'ok' && data.topic) {
          _weeklyPlan[idx] = data.topic;
          renderWeeklyPlanGrid(_weeklyPlan);
        } else {
          alert('No se encontraron más temas alternativos disponibles para este día en el Cerebro.');
          if (card) card.style.opacity = '1';
        }
      } catch (e) {
        alert('Error al buscar alternativa: ' + e.message);
        if (card) card.style.opacity = '1';
      }
    }

    async function startWeeklyProduction() {
      if (!_weeklyPlan || _weeklyPlan.length === 0) {
        alert('Primero genera el Plan Semanal.');
        return;
      }

      for (let i = 0; i < _weeklyPlan.length; i++) {
        const input = document.getElementById('weekly-title-' + i);
        if (input && input.value.trim()) {
          _weeklyPlan[i].title_es = input.value.trim();
        }
      }

      const idioma = document.getElementById('select-weekly-idioma').value;
      const idiomaLabel = idioma === 'ambos' ? 'Ambos Canales (ES + EN)' : (idioma === 'es' ? 'Solo Español' : 'Solo Inglés');

      if (!confirm(`¿Iniciar la producción de los 7 Shorts de la semana?\\n\\nCanal: ${idiomaLabel}\\nModo: Procesamiento secuencial 1 a 1 para no sobrecargar el sistema.\\n\\n¿Deseas continuar?`)) {
        return;
      }

      try {
        const res = await fetch('/api/weekly_produce', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ plan: _weeklyPlan, idioma: idioma })
        });
        const data = await res.json();
        if (data.status === 'ok') {
          const qBox = document.getElementById('weekly-queue-box');
          if (qBox) qBox.style.display = 'block';
          const startBtn = document.getElementById('btn-start-weekly');
          if (startBtn) startBtn.style.display = 'none';
          pollWeeklyStatus();
        } else {
          alert('Error: ' + data.message);
        }
      } catch (e) {
        alert('Error de conexión: ' + e.message);
      }
    }

    async function cancelWeeklyQueue() {
      if (!confirm('¿Deseas detener la cola de producción semanal?\\nEl Short actual terminará su proceso y luego la cola se detendrá.')) {
        return;
      }

      try {
        const res = await fetch('/api/weekly_cancel', { method: 'POST' });
        const data = await res.json();
        alert(data.message || 'Cancelación solicitada.');
        pollWeeklyStatus();
      } catch (e) {
        alert('Error: ' + e.message);
      }
    }

    async function resetWeeklyQueue() {
      try {
        const res = await fetch('/api/weekly_reset', { method: 'POST' });
        const data = await res.json();
        const qBox = document.getElementById('weekly-queue-box');
        if (qBox) qBox.style.display = 'none';
        const startBtn = document.getElementById('btn-start-weekly');
        if (startBtn) startBtn.style.display = 'none';
        _weeklyPlan = [];
        const container = document.getElementById('weekly-plan-container');
        if (container) {
          container.innerHTML = `
            <div style="text-align:center; padding:28px 20px; color:var(--text-muted); background:rgba(13,17,23,0.5); border-radius:8px; border:1px dashed var(--card-border);">
              <div style="font-size:26px; margin-bottom:8px;">🗓️</div>
              <div style="font-size:14px; color:#c9d1d9; font-weight:600; margin-bottom:4px;">Cola reseteada correctamente</div>
              <div style="font-size:12px; margin-bottom:14px;">Haz clic en <strong>"Generar Plan Semanal"</strong> para que el Cerebro seleccione 7 temas completamente nuevos y vírgenes.</div>
              <button class="btn" onclick="generateWeeklyPlan()" style="padding:8px 18px; font-size:12px;">✨ Generar Plan de la Semana Ahora</button>
            </div>
          `;
        }
        alert(data.message || 'Cola reseteada con éxito.');
      } catch (e) {
        alert('Error: ' + e.message);
      }
    }

    async function pollWeeklyStatus() {
      try {
        // Timeout amplio de 12 segundos para evitar abortar durante picos intensos de CPU/FFmpeg
        const res = await fetch('/api/weekly_status', { signal: AbortSignal.timeout(12000) });
        const data = await res.json();
        if (data.status !== 'ok') {
          setTimeout(pollWeeklyStatus, 3000);
          return;
        }

        const s = data.data;
        const qBox = document.getElementById('weekly-queue-box');
        const spinner = document.getElementById('weekly-queue-spinner');
        const header = document.getElementById('weekly-queue-header');
        const bar = document.getElementById('weekly-progress-bar');
        const timer = document.getElementById('weekly-queue-timer');
        const logBox = document.getElementById('weekly-queue-log');
        const startBtn = document.getElementById('btn-start-weekly');

        if (s.is_running) {
          if (qBox) qBox.style.display = 'block';
          if (spinner) spinner.style.animation = 'spin 1s linear infinite';
          if (startBtn) startBtn.style.display = 'none';

          const currentNum = (s.current_index || 0) + 1;
          const currTitle = (s.plan && s.plan[s.current_index]) ? s.plan[s.current_index].title_es : '';
          if (header) {
            header.innerText = `⚙️ Procesando Cola Semanal (Short ${currentNum} de ${s.total}): ${currTitle}`;
          }

          if (bar) {
            bar.style.width = `${s.global_progress || 0}%`;
          }

          if (timer && s.elapsed_sec) {
            const m = String(Math.floor(s.elapsed_sec / 60)).padStart(2, '0');
            const sec = String(s.elapsed_sec % 60).padStart(2, '0');
            timer.innerText = `${m}:${sec}`;
          }

          if (logBox && s.recent_logs && s.recent_logs.length > 0) {
            logBox.innerHTML = s.recent_logs.map(l => `<div>${l}</div>`).join('');
            logBox.scrollTop = logBox.scrollHeight;
          }

          if (s.plan && s.plan.length > 0) {
            _weeklyPlan = s.plan;
            s.plan.forEach((item, idx) => {
              const card = document.getElementById('weekly-card-' + idx);
              if (card) {
                if (item.status === 'running') {
                  card.style.border = '1px solid #38bdf8';
                  card.style.boxShadow = '0 0 10px rgba(56,189,248,0.25)';
                } else if (item.status === 'completed') {
                  card.style.border = '1px solid #238636';
                  card.style.boxShadow = 'none';
                }
              }
            });
          }

          const finActions = document.getElementById('weekly-finished-actions');
          if (finActions) finActions.style.display = 'none';

          setTimeout(pollWeeklyStatus, 2500);
        } else {
          // =========================================================
          // COLA FINALIZADA, CANCELADA O INACTIVA
          // =========================================================
          if (spinner) spinner.style.animation = 'none';

          if (s.total > 0) {
            if (qBox) qBox.style.display = 'block';
            const pct = Math.min(100, Math.round(((s.completed_count || 0) / s.total) * 100));
            if (bar) bar.style.width = `${pct}%`;

            if (logBox && s.recent_logs && s.recent_logs.length > 0) {
              logBox.innerHTML = s.recent_logs.map(l => `<div>${l}</div>`).join('');
              logBox.scrollTop = logBox.scrollHeight;
            }

            const finActions = document.getElementById('weekly-finished-actions');

            if (s.completed_count === s.total) {
              if (header) {
                header.innerHTML = `🎉 <strong style="color:#3fb950;">¡Semana Completa Producida con Éxito!</strong> (${s.completed_count} de ${s.total} Shorts Listos)`;
              }
              if (bar) bar.style.width = '100%';
              if (finActions) finActions.style.display = 'flex';
            } else if (s.is_cancelled) {
              if (header) {
                header.innerHTML = `⏹️ <strong style="color:#f85149;">Cola Semanal Detenida</strong> (${s.completed_count} de ${s.total} completados)`;
              }
              if (finActions) finActions.style.display = 'none';
            } else {
              if (header) {
                header.innerHTML = `🏁 <strong style="color:var(--gold);">Lote Finalizado</strong> (${s.completed_count} de ${s.total} completados)`;
              }
              if (finActions) finActions.style.display = 'flex';
            }

            // Renderizar el grid para que las tarjetas actualicen sus badges ("✅ Listo", "📁 En disco")
            if (s.plan && s.plan.length > 0) {
              _weeklyPlan = s.plan;
              renderWeeklyPlanGrid(_weeklyPlan);
            }

            if (startBtn) startBtn.style.display = 'none';
          }
        }
      } catch (e) {
        console.error('Error polling weekly status:', e);
        // Garantizar que el bucle de polling reintente siempre ante interrupciones de red o render
        setTimeout(pollWeeklyStatus, 4000);
      }
    }

    function checkWeeklyStatusOnTab() {
      pollWeeklyStatus();
    }

    const VOICE_SAMPLES = {
      'ziigB5Dny14v5lDIHo0x': { url: '/work_files/_voice_samples/sergio_mastered.mp3', tag: '🎙️ Voz Masculina Predeterminada Oficial' },
      'ymzRMT3KhmGqv6KLkAFb': { url: '/work_files/_voice_samples/femenina_ymz.mp3', tag: '💎 Voz Femenina Oficial (ymzRMT3KhmGqv6KLkAFb) · Elegante & Natural' },
      'auto': { url: '/work_files/_voice_samples/sergio_mastered.mp3', tag: '🎙️ Voz Masculina Predeterminada Oficial' }
    };

    function selectAndPlayVoice(id) {
      const sel = document.getElementById('select-voz');
      if (sel) {
        sel.value = id;
        updateVoicePreview();
      }
    }

    function updateVoicePreview() {
      const vid = document.getElementById('select-voz').value;
      const info = VOICE_SAMPLES[vid] || VOICE_SAMPLES['ziigB5Dny14v5lDIHo0x'];
      playSample(info.url, info.tag);
    }

    function playSample(url, tag) {
      const audio = document.getElementById('audio-voice-preview');
      if (audio) {
        audio.src = url;
        audio.play().catch(() => {});
      }
      const tagEl = document.getElementById('voice-sample-tag');
      if (tagEl) tagEl.innerText = tag;
    }

    async function startSwarm() {
      const idioma = document.getElementById('select-idioma').value;
      const preview = document.getElementById('select-modo').value === 'preview';
      const chkPause = document.getElementById('chk-auto-pause');
      const auto_pause = chkPause ? chkPause.checked : true;
      const voice_id = document.getElementById('select-voz') ? document.getElementById('select-voz').value : 'auto';
      const box = document.getElementById('box-progreso');
      if (box) {
        box.style.display = 'block';
        box.scrollIntoView({ behavior: 'smooth' });
      }
      const res = await fetch('/api/produce', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ tema: 'AUTO_SWARM', idioma, preview, auto_pause, voice_id })
      });
      const data = await res.json();
      if (data.status !== 'ok') { alert(data.message); }
      pollStatus();
    }

    async function startProduction() {
      const tema = document.getElementById('input-tema').value.trim();
      const idioma = document.getElementById('select-idioma').value;
      const modo = document.getElementById('select-modo').value;
      const chkPause = document.getElementById('chk-auto-pause');
      const auto_pause = chkPause ? chkPause.checked : true;
      const voice_id = document.getElementById('select-voz') ? document.getElementById('select-voz').value : 'auto';

      if (!tema) { alert('Por favor, selecciona o escribe un tema para comenzar.'); return; }

      const box = document.getElementById('box-progreso');
      if (box) {
        box.style.display = 'block';
        box.scrollIntoView({ behavior: 'smooth' });
      }
      const res = await fetch('/api/produce', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ tema, idioma, modo, auto_pause, voice_id })
      });
      const data = await res.json();
      if (data.status !== 'ok') { alert(data.message); }
      pollStatus();
    }

    async function resumeProduction() {
      const res = await fetch('/api/resume', { method: 'POST' });
      const data = await res.json();
      pollStatus();
    }

    async function pauseProduction() {
      const res = await fetch('/api/pause', { method: 'POST' });
      const data = await res.json();
      pollStatus();
    }

    async function togglePause() {
      const btn = document.getElementById('btn-pause-toggle');
      if (btn.innerText.includes('Pausar')) {
        await pauseProduction();
      } else {
        await resumeProduction();
      }
    }

    async function triggerReassemble() {
      const slug = window._currentSlug || '';
      if (!slug) { alert('No hay un proyecto activo para re-ensamblar'); return; }
      if (!confirm(`¿Deseas volver a ensamblar el video de "${slug}" incorporando los nuevos clips subidos? (Esto NO consumirá créditos de narración ni guion)`)) return;
      document.getElementById('box-progreso').style.display = 'block';
      const idioma = document.getElementById('select-idioma') ? document.getElementById('select-idioma').value : 'es';
      const res = await fetch('/api/reassemble', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ slug, idioma })
      });
      const data = await res.json();
      alert(data.message);
      pollStatus();
    }

    function fmtTime(sec) {
      if (!sec || sec <= 0) return '--:--';
      const h = Math.floor(sec / 3600);
      const m = Math.floor((sec % 3600) / 60);
      const s = sec % 60;
      if (h > 0) return `${h}h ${String(m).padStart(2,'0')}m`;
      return `${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`;
    }

    function copyPrompt(sceneId) {
      const txt = document.getElementById('prompt-' + sceneId);
      navigator.clipboard.writeText(txt.value).then(() => {
        alert('Prompt copiado! Pégalo en tu generador de video favorito (Runway, Kling, Hailuo, Pavo)');
      });
    }

    async function uploadRunwayClip(sceneId, file) {
      if (!file) return;
      const slug = window._currentSlug || '';
      const fd = new FormData();
      fd.append('file', file);
      fd.append('scene_id', sceneId);
      fd.append('slug', slug);
      const res = await fetch('/api/upload_runway_clip', { method: 'POST', body: fd });
      const data = await res.json();
      if (data.status === 'ok') {
        alert('✅ ' + data.message);
        pollStatus();
      } else {
        alert('❌ Error: ' + data.message);
      }
    }

    async function pollStatus() {
      const res = await fetch('/api/status');
      const data = await res.json();
      const task = data.task;
      if (task.work_slug) window._currentSlug = task.work_slug;

      const pct = task.progress || 0;
      document.getElementById('progress-fill').style.width = pct + '%';
      document.getElementById('status-step').innerText = task.step;

      // Porcentaje grande
      document.getElementById('progress-pct').innerText = pct + '%';

      // Tiempo transcurrido
      const elapsed = task.elapsed_sec || 0;
      document.getElementById('progress-elapsed').innerText = '⏱ ' + fmtTime(elapsed);

      // ETA
      const eta = task.eta_sec || 0;
      const progFill = document.getElementById('progress-fill');
      if (pct >= 100) {
        document.getElementById('progress-eta').innerText = '✅ ¡Completado!';
        document.getElementById('progress-eta').style.color = '#7ee787';
        if (progFill) progFill.style.background = '#238636';
      } else if (task.error) {
        document.getElementById('progress-eta').innerText = '❌ Error';
        document.getElementById('progress-eta').style.color = '#f85149';
        if (progFill) progFill.style.background = '#da3633';
      } else if (pct > 5 && eta > 0) {
        document.getElementById('progress-eta').innerText = '⏳ ETA: ~' + fmtTime(eta);
        document.getElementById('progress-eta').style.color = '#58a6ff';
        if (progFill) progFill.style.background = 'linear-gradient(90deg, var(--gold-dark), var(--gold))';
      } else {
        document.getElementById('progress-eta').innerText = '⏳ ETA: calculando...';
        document.getElementById('progress-eta').style.color = '#8b949e';
        if (progFill) progFill.style.background = 'linear-gradient(90deg, var(--gold-dark), var(--gold))';
      }

      const consoleBox = document.getElementById('console-logs');
      consoleBox.innerHTML = task.log.map(l => `<div>> ${l}</div>`).join('');
      consoleBox.scrollTop = consoleBox.scrollHeight;

      // Control de Estado de Pausa y Botones
      const pauseBanner = document.getElementById('pause-banner');
      const btnPause = document.getElementById('btn-pause-toggle');
      const btnReassemble = document.getElementById('btn-reassemble');

      if (task.is_paused) {
        if (pauseBanner) pauseBanner.style.display = 'block';
        if (btnPause) {
          btnPause.style.display = 'inline-flex';
          btnPause.innerText = '▶ Reanudar Producción';
          btnPause.style.borderColor = 'var(--gold)';
          btnPause.style.color = 'var(--gold)';
        }
      } else {
        if (pauseBanner) pauseBanner.style.display = 'none';
        if (btnPause) {
          if (task.is_running) {
            btnPause.style.display = 'inline-flex';
            btnPause.innerText = '⏸️ Pausar';
            btnPause.style.borderColor = 'var(--card-border)';
            btnPause.style.color = 'var(--text)';
          } else {
            btnPause.style.display = 'none';
          }
        }
      }

      if (btnReassemble) {
        if (task.work_slug && !task.is_running) {
          btnReassemble.style.display = 'inline-flex';
        } else {
          btnReassemble.style.display = 'none';
        }
      }

      // Show Runway heroes panel if heroes data is available
      if (task.runway_heroes && task.runway_heroes.length > 0) {
        const panel = document.getElementById('runway-heroes-panel');
        panel.style.display = 'block';
        const grid = document.getElementById('heroes-grid');
        grid.innerHTML = task.runway_heroes.map(h => `
          <div style="background:#0d1117; border:1px solid ${h.uploaded ? '#238636' : 'var(--card-border)'}; border-radius:8px; padding:12px; position:relative;">
            <img src="${h.image_url}" style="width:100%; border-radius:6px; margin-bottom:8px; aspect-ratio:16/9; object-fit:cover;" alt="Scene ${h.scene_id}">
            <div style="font-size:11px; color:var(--text-muted); margin-bottom:6px;">Escena #${h.scene_id}</div>
            <div style="font-size:10px; color:#8b949e; margin-bottom:8px; max-height:40px; overflow:hidden;">${h.narration_preview}...</div>
            <button onclick="copyPrompt(${h.scene_id})" style="background:#21262d; border:1px solid var(--card-border); color:var(--gold); padding:4px 10px; border-radius:4px; font-size:11px; cursor:pointer; margin-right:6px;">📋 Copiar Prompt</button>
            <textarea id="prompt-${h.scene_id}" style="display:none;">${h.prompt}</textarea>
            ${h.uploaded 
              ? '<span style="color:#238636; font-size:12px; font-weight:bold;">✅ Subido</span>'
              : `<label style="background:var(--gold); color:#000; padding:4px 10px; border-radius:4px; font-size:11px; cursor:pointer; font-weight:bold;">
                  📤 Subir .mp4
                  <input type="file" accept=".mp4" style="display:none;" onchange="uploadRunwayClip(${h.scene_id}, this.files[0])">
                </label>`
            }
          </div>
        `).join('');
      }

      if (task.is_running || task.is_paused) {
        setTimeout(pollStatus, 2000);
      }
    }

    async function loadStatus() {
      const res = await fetch('/api/status');
      const data = await res.json();
      const container = document.getElementById('credits-summary-container');
      if (!data.credits || data.credits.length === 0) {
        container.innerHTML = '<p style="color:var(--text-muted);">Sin consumos registrados aún en la base de datos.</p>';
        return;
      }
      container.innerHTML = data.credits.map(c => `
        <div style="display:flex; justify-content:space-between; padding:12px 0; border-bottom:1px solid var(--card-border);">
          <strong style="text-transform:uppercase;">${c.service}</strong>
          <span>${Math.round(c.total_units)} ${c.unit_type} (~$${c.total_usd.toFixed(2)} USD)</span>
        </div>
      `).join('');
    }

    window._libraryData = [];

    async function loadLibrary() {
      const container = document.getElementById('library-container');
      const res = await fetch('/api/library');
      const data = await res.json();
      window._libraryData = data || [];
      if (!data || data.length === 0) {
        container.innerHTML = '<div class="card"><p style="color:var(--text-muted);">Aún no tienes videos en LISTOS_PARA_SUBIR.</p></div>';
        return;
      }
      container.innerHTML = data.map((item, idx) => `
        <div class="lib-item">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <h3 style="font-family:'Cinzel', serif; font-size:18px;">[${item.lang}] ${item.title}</h3>
            <span class="badge badge-green">Listo para YouTube Studio</span>
          </div>

          <div class="thumbs-grid">
            ${item.thumbs.map(t => `<img src="${t}" class="thumb-preview" alt="Miniatura">`).join('')}
          </div>

          <div style="margin-top:15px; display:flex; gap:10px; flex-wrap:wrap;">
            <button class="btn btn-primary" onclick="copyFicha(${idx})">
              📋 Copiar Ficha YouTube Studio (Texto Plano)
            </button>
            <button class="btn btn-secondary" onclick="toggleGuion(${idx})">
              📜 Ver / Ocultar Guion Completo
            </button>
            <button class="btn btn-secondary" onclick="copyGuion(${idx})">
              📋 Copiar Guion
            </button>
            <button class="btn btn-secondary" onclick="openFolder('${item.lang}', '${item.folder}')">
              📂 Abrir Carpeta en Windows
            </button>
            ${item.video_url ? `
              <button class="btn btn-primary" onclick="togglePlayer('${item.folder}')">
                ▶️ Reproducir Video Master
              </button>
              <button class="btn btn-primary" style="background:linear-gradient(135deg,#c9a227,#8f6b00);color:#000;font-weight:800;" onclick="runQaSwarm('${item.lang}', '${item.folder}', '${idx}')">
                🐝 Auditar vs YouTube (9 Agentes QA)
              </button>
            ` : ''}
          </div>

          <div id="qa-panel-${idx}" style="display:none; margin-top:15px; background:#090d14; border:1px solid var(--gold); padding:15px; border-radius:8px; font-size:13px; color:#e6edf3;"></div>

          ${item.video_url ? `
            <div id="player-${item.folder}" style="display:none; margin-top:15px; max-width:720px;">
              <video controls style="width:100%; border-radius:8px; border:1px solid var(--card-border); background:#000;" src="${item.video_url}"></video>
            </div>
          ` : ''}

          <div id="guion-block-${idx}" style="display:none; margin-top:15px; max-height:280px; overflow-y:auto; background:#0d1117; border:1px solid var(--card-border); padding:12px; border-radius:6px; font-size:12px; white-space:pre-wrap; color:#c9d1d9;">${item.guion_completo || 'Guion no disponible en esta carpeta antigua.'}</div>

          ${item.shorts && item.shorts.length > 0 ? `
            <div style="margin-top:18px; border-top:1px solid var(--card-border); padding-top:12px;">
              <strong style="font-size:13px; color:var(--gold);">⚡ Shorts Virales (9:16) Disponibles:</strong>
              <div style="display:grid; grid-template-columns:repeat(auto-fill, minmax(260px, 1fr)); gap:10px; margin-top:10px;">
                ${item.shorts.map((s, s_idx) => `
                  <div style="background:#090c10; border:1px solid var(--card-border); border-radius:6px; padding:10px;">
                    <div style="font-size:12px; font-weight:bold; color:#fff; margin-bottom:6px;">${s.name}</div>
                    <button class="btn btn-secondary" style="padding:4px 8px; font-size:11px;" onclick="copyShortFicha(${idx}, ${s_idx})">
                      📋 Copiar Título & Tags Short
                    </button>
                  </div>
                `).join('')}
              </div>
            </div>
          ` : ''}

          <div style="margin-top:15px;">
            <strong style="font-size:13px; color:var(--gold);">Estrategia Viral & Ficha Técnica:</strong>
            <div class="copy-block" id="yt-text-${item.folder}">${item.youtube_block}</div>
          </div>
        </div>
      `).join('');
    }

    async function runQaSwarm(lang, folder, idx) {
      const panel = document.getElementById('qa-panel-' + idx);
      if (!panel) return;
      panel.style.display = 'block';
      panel.innerHTML = '⏳ <strong>Ejecutando Enjambre de 9 Agentes QA + Benchmarking YouTube...</strong> Analizando cortes, dHash, movimiento óptico, fluidez vocal y competidores...';
      try {
        const res = await fetch('/api/qa_swarm', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ lang, folder })
        });
        const rep = await res.json();
        if (rep.error) {
          panel.innerHTML = '<span style="color:#ff6b6b;">❌ Error: ' + rep.error + '</span>';
          return;
        }
        const fixesHtml = (rep.priority_fixes || []).length === 0
          ? '<li style="color:#3fb950;">✅ Cero defectos críticos detectados frente al benchmark.</li>'
          : rep.priority_fixes.map(f => `<li style="margin-bottom:6px;"><strong>[${f.agent}] (-${f.points_lost} pts):</strong> ${f.issue}</li>`).join('');
        const comp = rep.benchmark_comparison || {};
        panel.innerHTML = `
          <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #30363d;padding-bottom:8px;margin-bottom:10px;">
            <strong style="font-size:16px;color:var(--gold);">🐝 Scorecard Competitivo (9 Agentes vs YouTube): ${rep.overall_score_pct}% [${rep.verdict}]</strong>
          </div>
          <div style="margin-bottom:10px;font-size:12px;color:#8b949e;">
            Ritmo Cuerpo: <strong>${comp.body_shot_duration_sec?.ours}s</strong> (Meta YT: ${comp.body_shot_duration_sec?.youtube_leaders}s) |
            Movimiento Video Real: <strong>${comp.true_video_motion_pct?.ours}%</strong> |
            Duplicados: <strong>${comp.visual_duplicates?.ours}</strong> |
            Pausas/Jadeos por min: <strong>${comp.voice_choppy_pauses_per_min?.ours}</strong> |
            WPM: <strong>${comp.narration_wpm?.ours}</strong> |
            LUFS: <strong>${comp.audio_lufs?.ours}</strong>
          </div>
          <strong style="color:#f0883e;">🛠️ Diagnóstico y Correcciones Recomendadas:</strong>
          <ul style="margin-top:6px;padding-left:18px;">${fixesHtml}</ul>
        `;
      } catch (e) {
        panel.innerHTML = '<span style="color:#ff6b6b;">❌ Error de conexión: ' + e + '</span>';
      }
    }

    function copyFicha(idx) {
      const item = window._libraryData[idx];
      if (!item) return;
      const textToCopy = item.ficha_copiar || item.youtube_block;
      navigator.clipboard.writeText(textToCopy).then(() => {
        alert('✅ ¡Ficha YouTube Studio copiada al portapapeles!\\n\\nIncluye Títulos Virales, Descripción con Capítulos y Tags optimizados.');
      });
    }

    function toggleGuion(idx) {
      const el = document.getElementById('guion-block-' + idx);
      if (el) el.style.display = (el.style.display === 'none') ? 'block' : 'none';
    }

    function copyGuion(idx) {
      const item = window._libraryData[idx];
      if (!item || !item.guion_completo) {
        alert('Guion no disponible en esta carpeta.');
        return;
      }
      navigator.clipboard.writeText(item.guion_completo).then(() => {
        alert('📜 ¡Guion completo copiado al portapapeles!');
      });
    }

    function copyShortFicha(itemIdx, shortIdx) {
      const item = window._libraryData[itemIdx];
      if (!item || !item.shorts || !item.shorts[shortIdx]) return;
      const sh = item.shorts[shortIdx];
      const textToCopy = sh.copiar || sh.meta;
      navigator.clipboard.writeText(textToCopy).then(() => {
        alert(`⚡ Ficha de ${sh.name} copiada al portapapeles!`);
      });
    }

    function togglePlayer(folder) {
      const p = document.getElementById('player-' + folder);
      if (p) p.style.display = (p.style.display === 'none' || p.style.display === '') ? 'block' : 'none';
    }

    async function openFolder(lang, folder) {
      await fetch('/api/open_folder', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ lang, folder })
      });
    }

    // Inicialización automática de monitor de cola semanal
    pollWeeklyStatus();

    // Ocultar botones rápidos de temas que ya se usaron (nunca vuelven a salir)
    async function hideUsedQuickTopics() {
      const btns = Array.from(document.querySelectorAll('.pill-btn[onclick*="setQuickTopic"]'));
      const map = new Map();
      btns.forEach(b => {
        const oc = b.getAttribute('onclick') || '';
        const a = oc.indexOf("setQuickTopic('"), z = oc.lastIndexOf("')");
        if (a >= 0 && z > a) map.set(oc.substring(a + 15, z), b);
      });
      if (!map.size) return;
      try {
        const res = await fetch('/api/filter_used', {
          method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({titles: Array.from(map.keys())})
        });
        const data = await res.json();
        (data.used || []).forEach(t => { const b = map.get(t); if (b) b.style.display = 'none'; });
      } catch(e) { console.warn('filter_used', e); }
    }
    hideUsedQuickTopics();

    // ===== YOUTUBE & REDES =====
    async function loadUploadFolders() {
      try {
        const res = await fetch('/api/library');
        const data = await res.json();
        const sel = document.getElementById('yt-upload-folder');
        sel.innerHTML = '<option value="">-- Selecciona un video para subir --</option>';
        if (data.videos) {
          data.videos.forEach(v => {
            const opt = document.createElement('option');
            opt.value = v.path || v.folder || '';
            opt.textContent = (v.title || v.folder || 'Sin título').substring(0, 60) + ' [' + (v.lang || '?') + ']';
            sel.appendChild(opt);
          });
        }
      } catch(e) {
        document.getElementById('yt-upload-folder').innerHTML = '<option>Error cargando carpetas</option>';
      }
    }

    async function youtubeUpload() {
      const folder = document.getElementById('yt-upload-folder').value;
      if (!folder) { alert('Selecciona una carpeta primero'); return; }
      const st = document.getElementById('yt-upload-status');
      st.innerHTML = '⏳ Subiendo a YouTube... esto puede tardar unos minutos.';
      st.style.color = '#FFD700';
      try {
        const res = await fetch('/api/youtube_upload', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({folder_path: folder})
        });
        const data = await res.json();
        if (data.status === 'ok') {
          st.innerHTML = '✅ ' + (data.message || 'Video subido exitosamente!');
          st.style.color = '#50fa7b';
          loadUploadHistory();
        } else {
          st.innerHTML = '❌ ' + (data.message || 'Error al subir');
          st.style.color = '#ff5555';
        }
      } catch(e) {
        st.innerHTML = '❌ Error de conexión: ' + e.message;
        st.style.color = '#ff5555';
      }
    }

    async function refreshCatalog() {
      const n = document.getElementById('refresh-count').value || 10;
      const st = document.getElementById('refresh-status');
      st.innerHTML = '⏳ Generando temas con Gemini... puede tardar 15-30 segundos.';
      st.style.color = '#00BFFF';
      try {
        const res = await fetch('/api/refresh_catalog', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({max_new: parseInt(n)})
        });
        const data = await res.json();
        st.innerHTML = (data.message || 'Listo') + ' — Total catálogo: ' + (data.total_catalog || '?') + ' temas';
        st.style.color = data.added > 0 ? '#50fa7b' : '#aaa';
      } catch(e) {
        st.innerHTML = '❌ Error: ' + e.message;
        st.style.color = '#ff5555';
      }
    }

    async function loadUploadHistory() {
      try {
        const res = await fetch('/api/youtube_history');
        const data = await res.json();
        const div = document.getElementById('upload-history');
        if (!data.history || data.history.length === 0) {
          div.innerHTML = 'No hay videos subidos todavía. Usa el botón "Subir a YouTube" para empezar.';
          return;
        }
        let html = '<table style="width:100%; border-collapse:collapse;">';
        html += '<tr style="border-bottom:1px solid #333;"><th style="text-align:left; padding:6px;">Título</th><th>Idioma</th><th>Tipo</th><th>Fecha</th><th>Link</th></tr>';
        data.history.slice(-10).reverse().forEach(h => {
          const date = h.uploaded_at ? h.uploaded_at.split('T')[0] : '?';
          const link = h.video_id ? '<a href="https://youtube.com/watch?v=' + h.video_id + '" target="_blank" style="color:#00BFFF;">Ver ↗</a>' : '-';
          html += '<tr style="border-bottom:1px solid #222;"><td style="padding:6px;">' + (h.title || '').substring(0, 50) + '</td><td style="text-align:center;">' + (h.lang || '?').toUpperCase() + '</td><td style="text-align:center;">' + (h.type || '?') + '</td><td style="text-align:center;">' + date + '</td><td style="text-align:center;">' + link + '</td></tr>';
        });
        html += '</table>';
        div.innerHTML = html;
      } catch(e) {
        document.getElementById('upload-history').innerHTML = 'Sin historial disponible.';
      }
    }
  </script>
</body>
</html>
"""

@app.route("/api/qa_swarm", methods=["POST"])
def api_qa_swarm():
    try:
        data = request.get_json(force=True) or {}
        lang = (data.get("lang") or "ES").upper()
        folder = data.get("folder") or ""
        export_dir = ROOT / "LISTOS_PARA_SUBIR" / lang / folder
        slug = re.sub(r"^\d{4}-\d{2}-\d{2}_", "", folder)
        work_dir = ROOT / "work" / slug
        if not work_dir.exists():
            work_dir = export_dir
        from modules.qa_swarm import run_full_qa_swarm
        rep = run_full_qa_swarm(work_dir=work_dir, export_dir=export_dir)
        return jsonify(rep)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/youtube_upload", methods=["POST"])
def api_youtube_upload():
    try:
        data = request.get_json(force=True) or {}
        folder_path = data.get("folder_path")

        # Si se especifica lang y folder relativo a LISTOS_PARA_SUBIR
        if not folder_path and data.get("folder"):
            lang = (data.get("lang") or "ES").upper()
            folder_path = ROOT / "LISTOS_PARA_SUBIR" / lang / data.get("folder")

        from modules.youtube_uploader import auto_publish_from_folder, upload_short, upload_documentary

        if folder_path:
            res = auto_publish_from_folder(folder_path)
            return jsonify(res)

        # Si se envían parámetros directos de video
        video_path = data.get("video_path")
        if not video_path:
            return jsonify({"error": "Parámetro folder_path o video_path requerido"}), 400

        title = data.get("title", "Video Monopolio Cero")
        description = data.get("description", "")
        tags = data.get("tags")
        thumbnail = data.get("thumbnail_path")
        lang = data.get("lang", "es")
        video_type = data.get("type", "short").lower()

        if video_type == "short":
            vid = upload_short(video_path, title, description, tags=tags, thumbnail_path=thumbnail, lang=lang)
        else:
            chapters = data.get("chapters")
            vid = upload_documentary(video_path, title, description, tags=tags, thumbnail_path=thumbnail, lang=lang, chapters=chapters)

        if vid:
            return jsonify({"status": "ok", "video_id": vid, "url": f"https://youtu.be/{vid}"})
        else:
            return jsonify({"status": "error", "error": "No se pudo subir el video a YouTube. Verifica credenciales y logs."}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/youtube_history", methods=["GET"])
def api_youtube_history():
    """Retorna el historial de videos subidos a YouTube."""
    try:
        from modules.youtube_uploader import get_upload_history
        return jsonify({"status": "ok", "history": get_upload_history()})
    except Exception as e:
        return jsonify({"status": "ok", "history": []})


@app.route("/")
def index():
    return render_template_string(INDEX_HTML)


if __name__ == "__main__":
    import threading
    import webbrowser
    import time

    port = 7860
    url = f"http://127.0.0.1:{port}"
    print("\n=======================================================")
    print(f">> INICIANDO PANEL DE CONTROL: {url}")
    print("=======================================================\n")
    
    def _open_browser():
        time.sleep(1.2)
        try:
            webbrowser.open(url)
        except Exception as e:
            print(f"[app] No se pudo abrir el navegador automáticamente: {e}")

    threading.Thread(target=_open_browser, daemon=True).start()
    try:
        app.run(host="127.0.0.1", port=port, debug=False, threaded=True)
    except Exception as e:
        import traceback
        print(f"[app] Error fatal en servidor Flask: {e}")
        traceback.print_exc()
