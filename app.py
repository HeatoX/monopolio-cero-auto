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





def run_production_thread(tema: str, idioma: str, preview: bool, auto_pause: bool = True, voice_id: str = None, force_new: bool = False, style: str = "monopolio"):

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

        else:
            # Validar contra el Cerebro Permanente si el tema fue manual
            from brain.brain import check_topic_duplicate
            is_dup, matched_name, reason = check_topic_duplicate(tema)
            if is_dup:
                add_log(f"🛑 [Cerebro Permanente]: El tema '{tema}' colisiona con '{matched_name}' ({reason}). Operación detenida.", 0)
                CURRENT_TASK['error'] = f"Tema duplicado: Ya existe un video sobre '{matched_name}' en el historial permanente del canal."
                CURRENT_TASK['is_running'] = False
                return


        from modules.animate import animate_all_scenes

        from modules.assemble import assemble_documentary

        from modules.thumbnail import generate_thumbnail_pack

        from modules.shorts import generate_shorts_pack

        from modules.youtube_block import generate_long_form_block

        from datetime import datetime

        import shutil



        # Resolver entidad del catálogo desde el inicio y reservar en el Cerebro para que no vuelva a aparecer

        matched_cat_item = {}

        try:

            from modules.topic_catalog import CATALOG_TOPICS as _MON_CAT
            from modules.topic_catalog_sapiens import SAPIENS_CATALOG_TOPICS as _SAP_CAT
            CATALOG_TOPICS = _SAP_CAT if str(style).lower() == "sapiens" else _MON_CAT

            t_clean = re.sub(r'[^a-z0-9]+', ' ', str(tema or '').lower()).strip()

            for ct in CATALOG_TOPICS:

                ct_t = re.sub(r'[^a-z0-9]+', ' ', str(ct.get('title_es', '')).lower()).strip()

                if t_clean and ct_t and (t_clean == ct_t or t_clean in ct_t or ct_t in t_clean):

                    matched_cat_item = ct

                    if not swarm_entity:

                        swarm_entity = ct.get("entity")

                    break

            slug_reserve = re.sub(r'[^a-z0-9]+', '-', str(swarm_entity or tema or 'tema').lower()).strip('-')[:45]

            if not preview and slug_reserve:

                register_topic(

                    title_es=matched_cat_item.get("title_es", tema),

                    title_en=matched_cat_item.get("title_en", tema),

                    slug=slug_reserve,

                    category=matched_cat_item.get("category", "General"),

                    summary=matched_cat_item.get("summary", ""),

                    status="in_progress",

                    entity=swarm_entity

                )

        except Exception as _e_res:

            print(f"[app] WARN reservando tema en cerebro: {_e_res}")



        # Modo Short Rápido Independiente (45 segundos en 9:16 nativo)

        if preview is False and CURRENT_TASK.get("mode", "completo") == "short_solo":

            from modules.shorts import generate_independent_short

            from modules.shorts_weekly_planner import register_completed_short

            slug_topic = "".join(c for c in unicodedata.normalize("NFD", str(tema)) if unicodedata.category(c) != "Mn")

            slug_topic = re.sub(r'[^a-z0-9]+', '-', slug_topic.lower()).strip('-')[:35]

            today_s = datetime.now().strftime("%Y-%m-%d")

            slug = f"{today_s}_short_{slug_topic or 'viral'}"

            

            from modules.shorts_pro_engine import produce_dual_pro_shorts
            from modules.channel_profiles import normalize_style
            _st = normalize_style(style)
            _dur_msg = "65-75s (Estilo Sapiens 360° Pro)" if _st == "sapiens" else "35-42s (Estilo Monopolio Cero)"
            add_log(f"🎬 Produciendo Short Pro 9:16 [{_dur_msg}] en Español...", 10)
            produce_dual_pro_shorts(tema, langs=["es"], log_callback=add_log, style=_st)
            add_log("🎉 ¡Short vertical [ES] completado y archivado en el Cerebro!", 100)



            register_completed_short({

                "title_es": matched_cat_item.get("title_es", tema),

                "title_en": matched_cat_item.get("title_en", tema),

                "entity": swarm_entity or matched_cat_item.get("entity", ""),

                "category": matched_cat_item.get("category", "Shorts"),

                "slug": slug,

                "day": "Individual"

            })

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

                            has_valid_script = len(cand_data.get("narration", {}).get("script_es", "").split()) >= 800

                            if has_valid_script and cand_title and t_norm and (c_norm in t_norm or t_norm in c_norm or d_norm in t_norm or t_norm in d_norm):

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

            import importlib

            import modules.script

            importlib.reload(modules.script)

            from modules.script import generate_documentary_package

            add_log("📝 Gemini AI: redactando guion cinematográfico (12-13 min, 20 escenas clave)...", 25)

            doc_pkg = generate_documentary_package(tema, target_minutes=12, preview_only=preview, log_callback=add_log, style=style)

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

        topic_profile = get_or_create_topic_profile(topic_title_init, doc_pkg.get("scenes", []), work_dir, log_callback=add_log, style=style)



        # 2b. ENJAMBRE DE 1.000 AGENTES: Auditoría Forense y Blindaje Visual

        already_audited = any(sc.get("forbidden_terms") for sc in doc_pkg.get("scenes", []))

        try:

            if not already_audited:

                add_log("🐝 Enjambre de 1.000 Agentes: Convocando Asamblea General para auditar fidelidad y vetar clichés...", 30)

                from modules.swarm_director import run_swarm_visual_direction

                doc_pkg["scenes"] = run_swarm_visual_direction(

                    topic_title=doc_pkg.get("topic", {}).get("title_es") or doc_pkg.get("title", tema),

                    synopsis=doc_pkg.get("synopsis", ""),

                    scenes=doc_pkg["scenes"],

                    log_callback=add_log,

                    style=style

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

            generate_scene_images(doc_pkg["scenes"], work_dir, video_id=slug, preview_only=True, style=doc_pkg.get("style", style))

            add_log("✅ Vista Previa completada con éxito. Revisa el guion y el estilo.", 100)

            CURRENT_TASK["finished"] = True

            CURRENT_TASK["is_running"] = False

            return



        # 3. Voz y Narración (Exclusivo Español salvo que ENABLE_ENGLISH=True)

        from modules.config import ENABLE_ENGLISH

        if ENABLE_ENGLISH:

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

        scene_images = generate_scene_images(doc_pkg["scenes"], work_dir, video_id=slug, style=doc_pkg.get("style", style))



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

                'narration_preview': (sc.get('narration_es') or sc.get('narration_cue', ''))[:100],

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

        langs_to_process = ["es"]  # Exclusivo Español

        today_str = datetime.now().strftime("%Y-%m-%d")



        for lang in langs_to_process:

            lang_upper = lang.upper()

            folder_name = f"{today_str}_{slug}"

            out_final_dir = ROOT / "LISTOS_PARA_SUBIR" / lang_upper / folder_name

            out_final_dir.mkdir(parents=True, exist_ok=True)



            final_video_file = out_final_dir / "VIDEO.mp4"

            current_srt = srt_es if lang == "es" else (srt_en if srt_en and srt_en.exists() else None)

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

            yt_meta = doc_pkg.get("youtube_metadata") or {}

            titles_list = yt_meta.get(f"titles_{lang}") or [cur_topic_title]

            yt_data = {

                "titles": titles_list,

                "hook": yt_meta.get(f"hook_{lang}", ""),

                "summary": yt_meta.get(f"summary_{lang}", ""),

                "tags": yt_meta.get(f"tags_{lang}", ["monopolio", "finanzas", "documental"]),

                "pinned_comment": yt_meta.get(f"pinned_comment_{lang}", ""),

                "chapters": yt_meta.get("chapters", [])

            }

            generate_long_form_block(out_final_dir / "SUBIR_A_YOUTUBE.md", yt_data, lang=lang)



            # Exportar Guion Completo formateado para lectura y locución (GUION_COMPLETO.txt)

            try:

                guion_text = (

                    f"=======================================================\n"

                    f"MONOPOLIO CERO — GUION CINEMATOGRÁFICO OFICIAL\n"

                    f"TEMA: {topic.get(f'title_{lang}', cur_topic_title)}\n"

                    f"DURACIÓN: 12-13 MINUTOS (20 ESCENAS)\n"

                    f"NARRADOR: VOZ OFICIAL MONOPOLIO CERO (ELEVENLABS / GEMINI ORUS)\n"

                    f"=======================================================\n\n"

                    f"--- NARRACIÓN CONTINUA COMPLETA ---\n\n"

                    f"{doc_pkg.get('narration', {}).get(f'script_{lang}', '')}\n\n"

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

            if current_srt and Path(current_srt).exists():

                shutil.copy2(current_srt, out_final_dir / "SUBTITULOS.srt")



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



        final_entity = swarm_entity or topic.get("entity") or matched_cat_item.get("entity")

        register_topic(

            title_es=topic.get("title_es", tema),

            title_en=topic.get("title_en", tema),

            slug=slug,

            category=topic.get("category", "General"),

            summary=topic.get("summary", ""),

            status="completed",

            entity=final_entity

        )

        try:

            from modules.shorts_weekly_planner import register_completed_short

            register_completed_short({

                "title_es": topic.get("title_es", tema),

                "title_en": topic.get("title_en", tema),

                "entity": final_entity or "",

                "category": topic.get("category", "Documental"),

                "slug": slug,

                "day": "Documental"

            })

        except Exception:

            pass



        add_log("🎉 ¡DOCUMENTAL COMPLETADO Y LISTO PARA SUBIR A YOUTUBE!", 100)

        CURRENT_TASK["finished"] = True



    except Exception as e:

        import traceback

        traceback.print_exc()

        err_detail = f"{type(e).__name__}: {str(e)}" if str(e) else f"{type(e).__name__} (sin mensaje adicional)"

        CURRENT_TASK["error"] = err_detail

        add_log(f"❌ Error durante la producción: {err_detail}")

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

        from modules.channel_profiles import normalize_style

        style = normalize_style(request.args.get("style", "monopolio"))

        category = request.args.get("category", "").strip()

        force_ai = request.args.get("force_ai", "false").lower() == "true"



        ideas = []

        if not force_ai:

            if style == "sapiens":

                from modules.topic_catalog_sapiens import get_sapiens_catalog_topics

                ideas = get_sapiens_catalog_topics(category)

            else:

                ideas = get_all_catalog_topics(category)



        # Si el usuario pide generar más en vivo o la categoría tiene pocos temas

        if force_ai or len(ideas) < 4:

            from modules.script import generate_gemini_content, safe_json_loads

            if style == "sapiens":

                cat_hint = f" Enfócate en la rama: {category}." if category and category != "Todos" else " Ramas: IA & Robótica Extrema, Espacio & Astrofísica Imposible, Nanotecnología & Física Cuántica, Bioingeniería & Medicina, Naturaleza Extrema, Misterios Científicos e Ingeniería Imposible."

                prompt = f"""Genera 8 temas reales de ciencia extrema, IA, espacio o fenómenos que parecen imposibles estilo Sapiens 360° / Veritasium para MONOPOLIO CERO.{cat_hint} Responde SOLO JSON: [{{"title_es": "Afirmación de asombro + emoji", "title_en": "...", "entity": "...", "category": "...", "summary": "1-2 líneas reales", "hook": "Gancho 0-2s", "short_hook": "Gancho Short 65-75s"}}]"""

            else:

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

            "categories": ([
                "Todos", "IA & Robótica Extrema", "Espacio & Astrofísica Imposible",
                "Nanotecnología, Chips & Física Cuántica", "Bioingeniería & Medicina Futurista",
                "Naturaleza Extrema & Tierra Oculta", "Misterios Científicos & Archivos Desclasificados",
                "Ingeniería Imposible & Megaestructuras"
            ] if style == "sapiens" else [
                "Todos", "Monopolios Cotidianos", "True Crime & Fraudes",
                "Poder en la Sombra & Dinastías", "Guerra Psicológica & Adicción",
                "Geopolítica & Cuellos de Botella", "Inteligencia Artificial & Big Tech",
                "Guerras Empresariales", "Ascenso y Caída de Gigantes", "Titanes & Innovación"
            ]),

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

        req_j = request.get_json(silent=True) or {}

        max_new = req_j.get("max_new", 10)

        from modules.channel_profiles import normalize_style

        style = normalize_style(req_j.get("style", "monopolio"))

        if style == "sapiens":

            from modules.script import generate_gemini_content, safe_json_loads

            from modules.topic_catalog_sapiens import SAPIENS_CATALOG_TOPICS

            from modules.shorts_weekly_planner import get_all_used_topics_and_entities, is_topic_already_used

            used_m = get_all_used_topics_and_entities()

            existing_ents = ", ".join(t["entity"] for t in SAPIENS_CATALOG_TOPICS[-15:])

            p_sap = f"""Eres el radar científico de Sapiens 360° / Veritasium. Propón {min(8, int(max_new))} descubrimientos, inventos de IA, robots, fenómenos cósmicos o anomalías reales recientes que parezcan ciencia ficción (PROHIBIDO repetir: {existing_ents}).
Devuelve SOLO JSON lista: [{{"entity":"...", "category":"IA & Robótica Extrema|Espacio & Astrofísica Imposible|Nanotecnología, Chips & Física Cuántica|Bioingeniería & Medicina Futurista|Naturaleza Extrema & Tierra Oculta|Misterios Científicos & Archivos Desclasificados|Ingeniería Imposible & Megaestructuras", "pillar":"sapiens_ia_robotica", "tier":"S_TIER_VIRAL", "title_es":"Afirmación de asombro + emoji", "title_en":"...", "short_hook":"...", "short_punchline":"...", "summary":"..."}}]"""

            r_sap = generate_gemini_content(contents=p_sap, json_mode=True, temperature=0.8)

            new_items = safe_json_loads(r_sap.text)

            added_s = 0

            if isinstance(new_items, list):

                for ni in new_items:

                    if isinstance(ni, dict) and ni.get("title_es") and not is_topic_already_used(ni, used_m):

                        SAPIENS_CATALOG_TOPICS.insert(0, ni)

                        added_s += 1

            return jsonify({"status": "ok", "added": added_s, "total_catalog": len(SAPIENS_CATALOG_TOPICS), "message": f"✅ {added_s} temas científicos nuevos agregados"})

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





@app.route("/api/search_topics", methods=["POST"])

def api_search_topics():

    """Buscador inteligente con IA: busca en el catálogo o crea temas nuevos en vivo si no existen."""

    try:

        import importlib

        import modules.topic_catalog

        importlib.reload(modules.topic_catalog)

        from modules.topic_catalog import search_and_generate_topics

        from modules.shorts_weekly_planner import get_all_used_topics_and_entities, is_topic_already_used

        data = request.get_json(silent=True) or {}

        query = data.get("query", "").strip()

        auto_ai = data.get("auto_ai", True)

        from modules.channel_profiles import normalize_style
        style = normalize_style(data.get("style", "monopolio"))
        if style == "sapiens":
            from modules.topic_catalog_sapiens import SAPIENS_CATALOG_TOPICS
            ql = query.lower()
            results = [t for t in SAPIENS_CATALOG_TOPICS if ql in str(t.get("title_es","")).lower() or ql in str(t.get("entity","")).lower() or ql in str(t.get("summary","")).lower()]
            if not results and auto_ai:
                from modules.script import generate_gemini_content, safe_json_loads
                resp_s = generate_gemini_content(contents=f"""Genera 3 temas científicos/IA/espacio/misterio reales estilo Sapiens 360° sobre: '{query}'. Responde SOLO JSON lista: [{{"title_es": "...", "entity": "...", "category": "Ciencia & Misterio", "summary": "...", "short_hook": "..."}}]""", json_mode=True, temperature=0.5)
                parsed_s = safe_json_loads(resp_s.text)
                if isinstance(parsed_s, list): results = parsed_s
        else:
            results = search_and_generate_topics(query, auto_create_if_missing=auto_ai)

        used_mem = get_all_used_topics_and_entities()

        # Marcar cuáles ya fueron usados

        annotated = []

        for r in results:

            r_copy = dict(r)

            r_copy["is_used"] = is_topic_already_used(r_copy, used_mem)

            annotated.append(r_copy)

        return jsonify({"status": "ok", "results": annotated, "count": len(annotated)})

    except Exception as e:

        return jsonify({"status": "error", "message": str(e)}), 500







@app.route("/api/ideas_shorts", methods=["GET"])

def get_ideas_shorts():

    try:

        import importlib

        import modules.topic_catalog

        importlib.reload(modules.topic_catalog)

        from modules.topic_catalog import (

            CATALOG_TOPICS,

            get_all_catalog_topics,

        )

        from modules.shorts_weekly_planner import (

            get_all_used_topics_and_entities,

            is_topic_already_used,

        )

        import random

        from modules.channel_profiles import normalize_style

        style = normalize_style(request.args.get("style", "monopolio"))

        cat = request.args.get("category", "").strip()

        if style == "sapiens":

            from modules.topic_catalog_sapiens import SAPIENS_CATALOG_TOPICS, get_sapiens_catalog_topics

            pool = get_sapiens_catalog_topics(cat) if (cat and cat.lower() not in ("todos", "all", "")) else list(SAPIENS_CATALOG_TOPICS)

            if not pool:

                pool = list(SAPIENS_CATALOG_TOPICS)

        elif cat and cat.lower() not in ("todos", "all", ""):

            pool = get_all_catalog_topics(cat)

            if not pool:

                pool = CATALOG_TOPICS

        else:

            pool = CATALOG_TOPICS



        used_mem = get_all_used_topics_and_entities()

        unused_pool = [t for t in pool if not is_topic_already_used(t, used_mem)]

        if unused_pool:

            pool = unused_pool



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

        from modules.channel_profiles import normalize_style
        style = normalize_style(request.args.get("style", "monopolio"))
        plan = generate_weekly_shorts_plan(style=style)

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

        any_branch = bool(data.get("any_branch", False))

        from modules.channel_profiles import normalize_style
        style = normalize_style(data.get("style", "monopolio"))
        alt = get_alternative_topic_for_day(day_index, exclude, any_branch=any_branch, style=style)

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

            return jsonify({"status": "error", "message": "Ya hay una producción de Short ejecutándose en este momento"}), 400



        data = request.json or {}

        plan = data.get("plan", [])

        idioma = data.get("idioma", "ambos")

        target_day_index = data.get("target_day_index", None)

        from modules.channel_profiles import normalize_style

        style = normalize_style(data.get("style", "monopolio"))



        if not plan:

            return jsonify({"status": "error", "message": "El plan semanal está vacío"}), 400



        success = WEEKLY_MANAGER.start_weekly_production(plan, idioma=idioma, target_day_index=target_day_index, style=style)

        if success:

            if target_day_index is not None:

                return jsonify({"status": "ok", "message": "Producción de 1 solo Short iniciada"})

            return jsonify({"status": "ok", "message": "Cola semanal de 7 Shorts iniciada (procesando 1 a 1)"})

        else:

            return jsonify({"status": "error", "message": "No se pudo iniciar la producción"}), 400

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

        add_log(f"🎥 Preparando re-ensamblaje y sincronizando con locución ({int(dur_voice)}s)...", 80)



        langs_to_process = ["es"]  # Exclusivo Español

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

    auto_pause = data.get("auto_pause", False)

    voice_id = data.get("voice_id", "auto")  # Auto (Director de Casting Inteligente por defecto)

    force_new = data.get("force_new", False)

    from modules.channel_profiles import normalize_style

    style = normalize_style(data.get("style", "monopolio"))



    if not tema:

        return jsonify({"status": "error", "message": "El tema no puede estar vacío"}), 400



    CURRENT_TASK["mode"] = modo

    CURRENT_TASK["auto_pause"] = auto_pause

    CURRENT_TASK["error"] = None

    CURRENT_TASK["progress"] = 1

    CURRENT_TASK["step"] = "Iniciando producción..."

    CURRENT_TASK["log"] = []

    CURRENT_TASK["finished"] = False

    thread = threading.Thread(target=run_production_thread, args=(tema, idioma, preview, auto_pause, voice_id, force_new, style))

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

    """Devuelve el informe de auditoría del Director de Edición y la Hoja de Contacto V3."""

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

    

    data = {}

    if target_report and target_report.exists():

        try:

            with open(target_report, "r", encoding="utf-8") as f:

                data = json.load(f)

            data["project_slug"] = target_report.parent.name

        except Exception:

            pass



    # Buscar en LISTOS_PARA_SUBIR (ES y EN) la hoja de contacto y QA cinematográfico

    for lang in ("ES", "EN"):

        dest_dir = ROOT / "LISTOS_PARA_SUBIR" / lang

        if dest_dir.exists():

            for d in sorted(dest_dir.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):

                if d.is_dir() and (d / "VIDEO.mp4").exists():

                    if "video_url" not in data:

                        data["video_url"] = f"/files/{lang}/{d.name}/VIDEO.mp4"

                    if (d / "CONTACT_SHEET_GRID.jpg").exists():

                        data["contact_sheet_url"] = f"/files/{lang}/{d.name}/CONTACT_SHEET_GRID.jpg"

                    if (d / "CINEMATIC_POST_RENDER_QA.json").exists():

                        try:

                            data["cinematic_qa"] = json.loads((d / "CINEMATIC_POST_RENDER_QA.json").read_text(encoding="utf-8"))

                        except Exception:

                            pass

                    if "contact_sheet_url" in data:

                        break

        if "contact_sheet_url" in data:

            break



    if data:

        return jsonify({"status": "ok", "report": data})



    return jsonify({"status": "empty", "message": "No hay reportes de auditoría disponibles."})





@app.route("/api/cinematic_qa", methods=["GET"])

def api_cinematic_qa():

    """Devuelve los datos de la auditoría cinematográfica V3 y la hoja de contacto."""

    for lang in ("EN", "ES"):

        dest_dir = ROOT / "LISTOS_PARA_SUBIR" / lang

        if dest_dir.exists():

            for d in sorted(dest_dir.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):

                qa_file = d / "CINEMATIC_POST_RENDER_QA.json"

                if qa_file.exists():

                    try:

                        res = json.loads(qa_file.read_text(encoding="utf-8"))

                        if (d / "CONTACT_SHEET_GRID.jpg").exists():

                            res["contact_sheet_url"] = f"/files/{lang}/{d.name}/CONTACT_SHEET_GRID.jpg"

                        return jsonify({"status": "ok", "data": res})

                    except Exception as e:

                        return jsonify({"error": str(e)}), 500

    return jsonify({"status": "empty", "message": "Aún no se ha generado ninguna auditoría post-render."})





@app.route("/api/status", methods=["GET"])

def get_status():

    import time as _t

    from brain.brain import get_credit_summary

    if CURRENT_TASK.get("is_running") and CURRENT_TASK.get("start_time"):

        elapsed = max(1, int(_t.time() - CURRENT_TASK["start_time"]))

        CURRENT_TASK["elapsed_sec"] = elapsed

        p = CURRENT_TASK.get("progress", 0)

        if 0 < p < 100:

            CURRENT_TASK["eta_sec"] = int(elapsed * (100 - p) / p)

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

                "path": f"LISTOS_PARA_SUBIR/{lang}/{video_dir.name}",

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



def _load_index_html() -> str:
    return (ROOT / "templates" / "index.html").read_text(encoding="utf-8")



@app.route("/api/ais_report", methods=["GET"])

def api_ais_report():

    """Retorna el informe del Centro de Inteligencia Audiovisual (AIS Swarm)."""

    try:

        ais_reg = ROOT / "work" / "ais_intelligence" / "AIS_INTELLIGENCE_REGISTRY.json"

        if ais_reg.exists():

            return jsonify(json.loads(ais_reg.read_text(encoding="utf-8")))

        return jsonify({"status": "no_data", "message": "No hay registro activo del AIS Swarm aún."})

    except Exception as e:

        return jsonify({"error": str(e)}), 500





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





@app.route("/api/winning_hooks", methods=["GET"])

def api_winning_hooks():

    """Retorna la memoria de ganchos de alta retención aprendidos en brain/winning_hooks.json."""

    try:

        from modules.analytics_learner import load_winning_hooks

        return jsonify({"status": "ok", "data": load_winning_hooks()})

    except Exception as e:

        return jsonify({"status": "error", "message": str(e)}), 500





@app.route("/api/analytics_learn", methods=["POST"])

def api_analytics_learn():

    """Sincroniza métricas con YouTube Analytics o registra rendimiento manual de un video."""

    try:

        from modules.analytics_learner import record_video_performance, sync_and_learn_from_youtube

        data = request.get_json(force=True) or {}

        if data.get("video_id") and "retention_pct" in data:

            res = record_video_performance(

                video_id=data["video_id"],

                title=data.get("title", data["video_id"]),

                hook_text=data.get("hook_text", ""),

                retention_pct=float(data.get("retention_pct", 0.0)),

                views=int(data.get("views", 0)),

                swiped_stay_pct=float(data.get("swiped_stay_pct", 0.0)),

                lang=data.get("lang", "es"),

            )

            return jsonify({"status": "ok", "result": res})

        entries = data.get("videos", [])

        return jsonify(sync_and_learn_from_youtube(entries))

    except Exception as e:

        return jsonify({"status": "error", "message": str(e)}), 500






@app.route("/api/schedule_weekly_upload", methods=["POST"])
def api_schedule_weekly_upload():
    """Programa los Shorts listos en LISTOS_PARA_SUBIR/ES a razón de 1 cada 24h."""
    try:
        from modules.youtube_uploader import schedule_weekly_shorts_batch
        data = request.json or {}
        res = schedule_weekly_shorts_batch(
            folders=data.get("folders"),
            start_hour_local=int(data.get("start_hour", 19)),
            interval_hours=int(data.get("interval_hours", 24)),
            dry_run=bool(data.get("dry_run", True)),
        )
        return jsonify({"status": "ok", "scheduled": res})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/doc_bridge_shorts", methods=["POST"])
def api_doc_bridge_shorts():
    """Genera 2 Shorts puente vinculados a un documental largo terminado."""
    try:
        from modules.shorts_pro_engine import generate_bridge_shorts_for_documentary
        data = request.json or {}
        doc_folder = data.get("doc_folder", "")
        count = int(data.get("count", 2))
        if not doc_folder:
            return jsonify({"status": "error", "message": "Falta doc_folder"}), 400
        created = generate_bridge_shorts_for_documentary(Path(doc_folder), count=count)
        return jsonify({"status": "ok", "created": [str(p) for p in created]})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# ═════════════════════════════════════════════════════════════════════════════
# MÓDULO INDEPENDIENTE: COZY STUDIO (Cuadros Vivos 4K/1080p Navidad & Relax + En Vivo)
# Totalmente aislado de CURRENT_TASK, WEEKLY_SHORT_TASK y del Cerebro Monopolio Cero.
# ═════════════════════════════════════════════════════════════════════════════
COZY_TASK = {
    "is_running": False,
    "finished": False,
    "cancel": False,
    "progress": 0,
    "status": "Listo",
    "logs": [],
    "output_folder": None,
    "error": None,
}
COZY_LIVE_PROC = {"proc": None, "folder": None, "started_at": None}


@app.route("/api/cozy/state", methods=["GET"])
def api_cozy_state():
    from modules.cozy_studio import (
        COZY_THEMES, MUSIC_CATEGORIES, list_cozy_music_inventory, LISTOS_ES_DIR
    )
    cozy_folders = []
    if LISTOS_ES_DIR.exists():
        for d in sorted(LISTOS_ES_DIR.iterdir(), reverse=True):
            if d.is_dir() and "_cozy-" in d.name:
                has_v = (d / "VIDEO.mp4").exists()
                has_live = (d / "LIVE_LOOP_BASE.mp4").exists()
                if has_v or has_live:
                    meta_p = d / "cozy_meta.json"
                    title_lbl = d.name
                    if meta_p.exists():
                        try:
                            m = json.loads(meta_p.read_text(encoding="utf-8"))
                            title_lbl = m.get("title_en") or m.get("title_es") or d.name
                        except Exception:
                            pass
                    cozy_folders.append({
                        "folder": d.name,
                        "title": title_lbl,
                        "has_video": has_v,
                        "has_live_loop": has_live,
                    })

    proc = COZY_LIVE_PROC.get("proc")
    is_live = bool(proc is not None and proc.poll() is None)
    if not is_live and proc is not None:
        COZY_LIVE_PROC["proc"] = None
        COZY_LIVE_PROC["folder"] = None

    return jsonify({
        "themes": {k: {k2: v2 for k2, v2 in v.items() if k2 != "scene_base"} for k, v in COZY_THEMES.items()},
        "music_categories": MUSIC_CATEGORIES,
        "inventory": list_cozy_music_inventory(),
        "produced": cozy_folders,
        "task": COZY_TASK,
        "live": {
            "is_live": is_live,
            "folder": COZY_LIVE_PROC.get("folder"),
            "started_at": COZY_LIVE_PROC.get("started_at"),
        },
        "brain_count": len(__import__("modules.cozy_studio", fromlist=["_load_cozy_brain"])._load_cozy_brain().get("history", [])),
    })


@app.route("/api/cozy/auto_suggest", methods=["POST"])
def api_cozy_auto_suggest():
    from modules.cozy_studio import generate_auto_coherent_concept
    data = request.json or {}
    prefer_biome = str(data.get("biome") or "")
    concept = generate_auto_coherent_concept(prefer_biome=prefer_biome)
    return jsonify({"status": "ok", "concept": concept})


@app.route("/api/cozy/upload_music", methods=["POST"])
def api_cozy_upload_music():
    from werkzeug.utils import secure_filename
    from modules.cozy_studio import COZY_MUSIC_DIR, MUSIC_CATEGORIES, ensure_cozy_dirs

    ensure_cozy_dirs()
    cat = request.form.get("music_cat", "christmas_jazz")
    if cat not in MUSIC_CATEGORIES and cat != "ambience":
        return jsonify({"status": "error", "message": "Categoría inválida"}), 400
    files = request.files.getlist("files")
    if not files:
        return jsonify({"status": "error", "message": "No se recibieron archivos"}), 400

    saved = []
    dest_dir = COZY_MUSIC_DIR / cat
    dest_dir.mkdir(parents=True, exist_ok=True)
    for f in files:
        fname = secure_filename(f.filename or "")
        if not fname or Path(fname).suffix.lower() not in (".mp3", ".wav", ".m4a", ".ogg"):
            continue
        out_p = dest_dir / fname
        f.save(str(out_p))
        saved.append(fname)
    return jsonify({"status": "ok", "saved": saved})


@app.route("/api/cozy/generate_music", methods=["POST"])
def api_cozy_generate_music():
    from modules.cozy_studio import generate_cozy_music_tracks, ensure_fireplace_ambience, MUSIC_CATEGORIES
    if COZY_TASK["is_running"]:
        return jsonify({"status": "error", "message": "Ya hay una tarea de Cozy Studio en progreso"}), 400
    data = request.json or {}
    cat = data.get("music_cat", "christmas_jazz")
    if cat not in MUSIC_CATEGORIES:
        return jsonify({"status": "error", "message": "Categoría inválida"}), 400
    count = int(data.get("count", 3) or 3)
    custom_prompt = str(data.get("custom_prompt", "") or "")

    def _run_gen():
        COZY_TASK.update({"is_running": True, "finished": False, "cancel": False, "progress": 10, "status": f"Generando pistas ({cat})...", "logs": [], "error": None})
        try:
            def _lg(msg):
                COZY_TASK["logs"].append(str(msg))
                COZY_TASK["status"] = str(msg)
            ensure_fireplace_ambience(log_callback=_lg)
            created = generate_cozy_music_tracks(cat, custom_prompt=custom_prompt, count=count, log_callback=_lg)
            COZY_TASK.update({"progress": 100, "finished": True, "status": f"✅ Listo: {len(created)} pistas generadas en '{cat}'."})
        except Exception as e:
            COZY_TASK["error"] = str(e)
            COZY_TASK["status"] = f"❌ Error: {e}"
        finally:
            COZY_TASK["is_running"] = False

    threading.Thread(target=_run_gen, daemon=True).start()
    return jsonify({"status": "started"})


@app.route("/api/cozy/produce", methods=["POST"])
def api_cozy_produce():
    from modules.cozy_studio import produce_cozy_video
    if COZY_TASK["is_running"]:
        return jsonify({"status": "error", "message": "Cozy Studio ya está renderizando un cuadro."}), 400
    data = request.json or {}

    def _run_cozy():
        auto_mode = bool(data.get("auto_mode", False))
        batch_count = max(1, min(3, int(data.get("batch_count", 1) or 1)))
        if not auto_mode:
            batch_count = 1
        COZY_TASK.update({
            "is_running": True, "finished": False, "cancel": False,
            "progress": 2, "status": "Iniciando Cozy Studio...", "logs": [], "output_folder": None, "error": None
        })
        try:
            last_out = None
            for b_idx in range(batch_count):
                if COZY_TASK["cancel"]:
                    raise InterruptedError("Producción Cozy cancelada.")
                if batch_count > 1:
                    COZY_TASK["logs"].append(f"═══ LOTE AUTOMÁTICO COZY {b_idx+1}/{batch_count} ═══")

                def _lg(msg, pct=None):
                    COZY_TASK["logs"].append(str(msg))
                    COZY_TASK["status"] = f"[{b_idx+1}/{batch_count}] {msg}" if batch_count > 1 else str(msg)
                    if pct is not None:
                        base_p = int((b_idx / batch_count) * 100)
                        span_p = int(100 / batch_count)
                        COZY_TASK["progress"] = min(99, base_p + int((pct / 100.0) * span_p))

                out_mp4 = produce_cozy_video(
                    theme_key=str(data.get("theme_key") or "christmas_cabin"),
                    custom_scene=str(data.get("custom_scene") or ""),
                    music_cat=str(data.get("music_cat") or ""),
                    duration_minutes=int(data.get("duration_minutes") or 60),
                    resolution=str(data.get("resolution") or "1080p"),
                    weather=str(data.get("weather") or ""),
                    use_fire=bool(data.get("use_fire", True)),
                    use_rain=bool(data.get("use_rain", False)),
                    use_ocean=bool(data.get("use_ocean", False)),
                    music_vol=float(data.get("music_vol", 0.72)),
                    fire_vol=float(data.get("fire_vol", 0.42)),
                    rain_vol=float(data.get("rain_vol", 0.28)),
                    ocean_vol=float(data.get("ocean_vol", 0.34)),
                    auto_mode=auto_mode,
                    use_ai_video=bool(data.get("use_ai_video", True)),
                    draft_id=str(data.get("draft_id") or ""),
                    user_paint_b64=data.get("user_paint_b64"),
                    snow_intensity=float(data.get("snow_intensity", 0.70)),
                    fire_bounce=float(data.get("fire_bounce", 0.65)),
                    mist_strength=float(data.get("mist_strength", 0.45)),
                    parallax_strength=float(data.get("parallax_strength", 0.35)),
                    warm_eq=bool(data.get("warm_eq", True)),
                    cancel_check=lambda: COZY_TASK["cancel"],
                    log_callback=_lg,
                )
                last_out = out_mp4
            COZY_TASK["output_folder"] = last_out.parent.name if last_out else None
            COZY_TASK["finished"] = True
            COZY_TASK["progress"] = 100
        except Exception as e:
            COZY_TASK["error"] = str(e)
            COZY_TASK["logs"].append(f"❌ {e}")
            COZY_TASK["status"] = f"❌ Error: {e}"
        finally:
            COZY_TASK["is_running"] = False

    threading.Thread(target=_run_cozy, daemon=True).start()
    return jsonify({"status": "started"})


@app.route("/api/cozy/draft/prepare", methods=["POST"])
def api_cozy_draft_prepare():
    from modules.cozy_studio import prepare_cozy_draft_preview
    if COZY_TASK["is_running"]:
        return jsonify({"status": "error", "message": "Cozy Studio ya está procesando."}), 400
    data = request.json or {}

    def _run_prep():
        COZY_TASK.update({
            "is_running": True, "finished": False, "cancel": False,
            "progress": 5, "status": "Generando escena y mapa Depth Anything V2...", "logs": [], "error": None, "draft": None
        })
        try:
            def _lg(msg, pct=None):
                COZY_TASK["logs"].append(str(msg))
                COZY_TASK["status"] = str(msg)
                if pct is not None:
                    COZY_TASK["progress"] = int(pct)

            dm = prepare_cozy_draft_preview(
                theme_key=str(data.get("theme_key") or "christmas_cabin"),
                custom_scene=str(data.get("custom_scene") or ""),
                music_cat=str(data.get("music_cat") or ""),
                weather=str(data.get("weather") or ""),
                use_fire=bool(data.get("use_fire", True)),
                use_rain=bool(data.get("use_rain", False)),
                use_ocean=bool(data.get("use_ocean", False)),
                auto_mode=bool(data.get("auto_mode", False)),
                log_callback=_lg,
            )
            COZY_TASK["draft"] = dm
            COZY_TASK["finished"] = True
            COZY_TASK["progress"] = 100
        except Exception as e:
            COZY_TASK["error"] = str(e)
            COZY_TASK["logs"].append(f"❌ {e}")
            COZY_TASK["status"] = f"❌ Error: {e}"
        finally:
            COZY_TASK["is_running"] = False

    threading.Thread(target=_run_prep, daemon=True).start()
    return jsonify({"status": "started"})


@app.route("/api/cozy/draft/preview", methods=["POST"])
def api_cozy_draft_preview():
    from modules.cozy_studio import render_cozy_preview_clip
    data = request.json or {}
    draft_id = str(data.get("draft_id") or "").strip()
    if not draft_id:
        return jsonify({"status": "error", "message": "Falta draft_id"}), 400
    try:
        out_p = render_cozy_preview_clip(
            draft_id=draft_id,
            weather=str(data.get("weather") or ""),
            use_fire=bool(data.get("use_fire", True)),
            snow_intensity=float(data.get("snow_intensity", 0.70)),
            fire_bounce=float(data.get("fire_bounce", 0.65)),
            mist_strength=float(data.get("mist_strength", 0.45)),
            parallax_strength=float(data.get("parallax_strength", 0.35)),
            user_paint_b64=data.get("user_paint_b64"),
        )
        return jsonify({"status": "ok", "preview_url": f"/work_files/cozy_studio/{draft_id}/{out_p.name}?t={int(time.time())}"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/cozy/cancel", methods=["POST"])
def api_cozy_cancel():
    COZY_TASK["cancel"] = True
    COZY_TASK["status"] = "Cancelando producción Cozy..."
    return jsonify({"status": "ok"})


@app.route("/api/cozy/live/start", methods=["POST"])
def api_cozy_live_start():
    from modules.cozy_studio import start_youtube_rtmp_stream, LISTOS_ES_DIR
    proc = COZY_LIVE_PROC.get("proc")
    if proc is not None and proc.poll() is None:
        return jsonify({"status": "error", "message": "Ya hay una transmisión EN VIVO activa. Detenla primero."}), 400

    data = request.json or {}
    folder = str(data.get("folder") or "").strip()
    stream_key = str(data.get("stream_key") or "").strip()
    if not folder or not stream_key:
        return jsonify({"status": "error", "message": "Selecciona un cuadro producido e ingresa tu Stream Key de YouTube."}), 400

    fdir = LISTOS_ES_DIR / folder
    vid = fdir / "VIDEO.mp4"
    if not vid.exists():
        vid = fdir / "LIVE_LOOP_BASE.mp4"
    try:
        p = start_youtube_rtmp_stream(vid, stream_key)
        COZY_LIVE_PROC["proc"] = p
        COZY_LIVE_PROC["folder"] = folder
        COZY_LIVE_PROC["started_at"] = datetime.now().strftime("%H:%M:%S")
        return jsonify({"status": "ok", "message": f"Emitiendo EN VIVO: {folder}"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/cozy/live/stop", methods=["POST"])
def api_cozy_live_stop():
    proc = COZY_LIVE_PROC.get("proc")
    if proc is not None and proc.poll() is None:
        try:
            proc.terminate()
            proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
    COZY_LIVE_PROC["proc"] = None
    COZY_LIVE_PROC["folder"] = None
    COZY_LIVE_PROC["started_at"] = None
    return jsonify({"status": "ok"})


@app.route("/")

def index():

    from flask import make_response

    resp = make_response(render_template_string(_load_index_html()))

    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"

    resp.headers["Pragma"] = "no-cache"

    return resp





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

        if os.getenv("NO_BROWSER") == "1":

            return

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

