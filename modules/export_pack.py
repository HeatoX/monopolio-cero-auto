"""Módulo de Exportación y Empaquetado de Activos (Production Kit Packager).

Garantiza que el 100% del material documental generado quede impecablemente
organizado en la carpeta final de producción:
- 1_AUDIO: Voz limpia del narrador, banda sonora / música, efectos Foley y mezcla master.
- 2_IMAGENES: Todas las imágenes de cada escena generadas por IA y fotos históricas de archivo.
- 3_VIDEOS_Y_CORTES: Todos los clips de video de stock HD, clips de IA y cortes ordenados cronológicamente.
- 4_SUBTITULOS: Archivos .SRT sincronizados en español e inglés.
- 5_GUION_Y_DOCUMENTACION: Guion con acotaciones de director, metadatos y guía para edición manual en Premiere/DaVinci/CapCut.
"""

import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def export_full_production_kit(work_dir: Path,
                               out_final_dir: Path,
                               doc_pkg: dict = None,
                               lang: str = "es",
                               topic_title: str = "",
                               log_callback=print) -> Path:
    """Empaqueta y organiza todo el material disponible en subcarpetas temáticas limpias."""
    out_final_dir.mkdir(parents=True, exist_ok=True)

    def _log(msg):
        if log_callback:
            try:
                log_callback(msg)
            except Exception:
                pass

    _log("📦 [Kit de Producción]: Organizando todo el material en carpetas independientes...")

    # Sincronizar cualquier actualización en caliente de doc_package.json, miniaturas y metadatos Ad-Safe
    try:
        import json
        import importlib
        import modules.thumbnail
        import modules.youtube_block
        importlib.reload(modules.thumbnail)
        importlib.reload(modules.youtube_block)
        disk_pkg_file = work_dir / "doc_package.json"
        if disk_pkg_file.exists():
            fresh_pkg = json.loads(disk_pkg_file.read_text(encoding="utf-8"))
            if isinstance(fresh_pkg, dict):
                doc_pkg = fresh_pkg
                with open(out_final_dir / "PAQUETE_DOCUMENTAL.json", "w", encoding="utf-8") as _jf:
                    json.dump(doc_pkg, _jf, ensure_ascii=False, indent=2)
        if isinstance(doc_pkg, dict):
            yt_meta = doc_pkg.get("youtube_metadata") or {}
            t_dict = doc_pkg.get("topic") or {}
            cur_title = t_dict.get(f"title_{lang}") or topic_title
            titles_list = yt_meta.get(f"titles_{lang}") or [cur_title]
            yt_data = {
                "titles": titles_list,
                "hook": yt_meta.get(f"hook_{lang}", ""),
                "summary": yt_meta.get(f"summary_{lang}", ""),
                "tags": yt_meta.get(f"tags_{lang}", ["monopolio", "finanzas", "documental"]),
                "pinned_comment": yt_meta.get(f"pinned_comment_{lang}", ""),
                "chapters": yt_meta.get("chapters", [])
            }
            modules.youtube_block.generate_long_form_block(out_final_dir / "SUBIR_A_YOUTUBE.md", yt_data, lang=lang)
            punchlines = yt_meta.get(f"thumbnail_punchlines_{lang}")
            bg_cand = (work_dir / "real_assets" / "thumb_modern_a.jpg")
            if not bg_cand.exists():
                imgs = sorted((work_dir / "images").glob("*.jpg")) if (work_dir / "images").exists() else []
                bg_cand = imgs[0] if imgs else None
            if bg_cand and bg_cand.exists():
                modules.thumbnail.generate_thumbnail_pack(
                    bg_cand, out_final_dir, topic_title=cur_title, lang=lang,
                    custom_punchlines=punchlines, work_dir=work_dir
                )
    except Exception as e_sync:
        print(f"[export_pack] WARN sincronizando metadatos/miniaturas Ad-Safe: {e_sync}")

    # Crear estructura de carpetas profesionales
    audio_dir = out_final_dir / "1_AUDIO"
    images_dir = out_final_dir / "2_IMAGENES"
    archive_dir = images_dir / "ARCHIVO_HISTORICO"
    videos_dir = out_final_dir / "3_VIDEOS_Y_CORTES"
    shots_dir = videos_dir / "CORTES_CRONOLOGICOS"
    stock_dir = videos_dir / "STOCK_HD_DESCARGADOS"
    ai_clips_dir = videos_dir / "CLIPS_HEROE_IA"
    subs_dir = out_final_dir / "4_SUBTITULOS"
    docs_dir = out_final_dir / "5_GUION_Y_DOCUMENTACION"

    for d in (audio_dir, images_dir, archive_dir, videos_dir, shots_dir, stock_dir, ai_clips_dir, subs_dir, docs_dir):
        d.mkdir(parents=True, exist_ok=True)

    # =========================================================================
    # 1. AUDIO: Locución, Música, Foley y Master
    # =========================================================================
    # A. Voz
    for vf in [work_dir / "voice_es.mp3", work_dir / "voice_en.mp3", work_dir / f"voice_{lang}.mp3"]:
        if vf.exists():
            dest_name = f"01_VOZ_LOCUCION_{vf.stem.replace('voice_', '').upper()}.mp3"
            shutil.copy2(str(vf), str(audio_dir / dest_name))

    # B. Música de fondo (Banda sonora orquestal dinámica del documental)
    music_src = None
    for ost_cand in [work_dir / "temp_master_soundtrack.mp3", out_final_dir / "temp_master_soundtrack.mp3"]:
        if ost_cand.exists() and ost_cand.stat().st_size > 50000:
            music_src = ost_cand
            break
    if not music_src:
        # Fallback a biblioteca musical seleccionada con volumen normalizado
        for ost_fb in [
            ROOT / "assets" / "music_library" / "climax_volatile_reaction.mp3",
            ROOT / "assets" / "music_library" / "tension_ossuary_resolve.mp3",
            ROOT / "assets" / "music_library" / "deep_haze.mp3"
        ]:
            if ost_fb.exists():
                music_src = ost_fb
                break
    if music_src and music_src.exists():
        shutil.copy2(str(music_src), str(audio_dir / "02_BANDA_SONORA_MUSICA.mp3"))

    # C. Pista Foley / SFX si existe
    for foley_cand in [out_final_dir / "foley_track_pro.mp3", work_dir / "foley_track_pro.mp3"]:
        if foley_cand.exists():
            shutil.copy2(str(foley_cand), str(audio_dir / "03_PISTA_EFECTOS_FOLEY.mp3"))
            break
    else:
        # Si no existe pista foley renderizada, copiar los SFX clave más usados
        sfx_src = ROOT / "assets" / "sfx"
        if sfx_src.exists():
            sfx_kit_dir = audio_dir / "EFECTOS_SFX_INDIVIDUALES"
            sfx_kit_dir.mkdir(exist_ok=True)
            for sfx_file in sfx_src.glob("*.mp3"):
                shutil.copy2(str(sfx_file), str(sfx_kit_dir / sfx_file.name))

    # D. Mezcla completa masterizada broadcast
    for master_cand in [
        work_dir / f"master_audio_track_{lang}.mp3",
        work_dir / "master_audio_track.mp3",
        out_final_dir / f"master_audio_track_{lang}.mp3"
    ]:
        if master_cand.exists() and master_cand.stat().st_size > 50000:
            shutil.copy2(str(master_cand), str(audio_dir / "04_MEZCLA_AUDIO_MASTER.mp3"))
            break

    # =========================================================================
    # 2. IMÁGENES: Todas las escenas y fotografías de archivo
    # =========================================================================
    # Buscar imágenes en work_dir/images
    src_img_dir = work_dir / "images"
    if src_img_dir.exists():
        for img_f in src_img_dir.glob("*.jpg"):
            shutil.copy2(str(img_f), str(images_dir / img_f.name))
        for img_f in src_img_dir.glob("*.png"):
            shutil.copy2(str(img_f), str(images_dir / img_f.name))

    # Archivo real histórico de Wikimedia
    src_arch_dir = work_dir / "archive"
    if src_arch_dir.exists():
        for arch_f in src_arch_dir.glob("*.*"):
            if arch_f.suffix.lower() in (".jpg", ".jpeg", ".png"):
                shutil.copy2(str(arch_f), str(archive_dir / arch_f.name))

    # Fondos y miniaturas
    for thumb_f in out_final_dir.glob("MINIATURA_*.jpg"):
        shutil.copy2(str(thumb_f), str(images_dir / thumb_f.name))
    if (out_final_dir / "thumb_base.jpg").exists():
        shutil.copy2(str(out_final_dir / "thumb_base.jpg"), str(images_dir / "thumb_base.jpg"))

    # =========================================================================
    # 3. VIDEOS Y CORTES: Cortes cronológicos, Stock y Clips IA
    # =========================================================================
    # A. Cortes cronológicos de producción (shot_0001.mp4, shot_0002.mp4...)
    # Buscar en out_final_dir/production_shots o work_dir/production_shots o work_dir/_test_master
    prod_shots_src = None
    for cand in [
        out_final_dir / "production_shots",
        work_dir / "production_shots",
        work_dir / "_test_master" / "production_shots"
    ]:
        if cand.exists() and any(cand.glob("shot_*.mp4")):
            prod_shots_src = cand
            break

    if prod_shots_src:
        for shot_f in sorted(prod_shots_src.glob("shot_*.mp4")):
            if shot_f.stat().st_size > 10000:
                shutil.copy2(str(shot_f), str(shots_dir / shot_f.name))

    # B. Clips de stock descargados (assets/stock_cache)
    stock_cache = ROOT / "assets" / "stock_cache"
    if stock_cache.exists():
        for st_f in stock_cache.glob("*.mp4"):
            shutil.copy2(str(st_f), str(stock_dir / st_f.name))

    # C. Metraje Documental Real Auténtico (assets/historical_cache y work_dir/clips/doc_archive_*)
    hist_pack_dir = videos_dir / "METRAJE_HISTORICO_REAL"
    hist_pack_dir.mkdir(parents=True, exist_ok=True)
    hist_cache = ROOT / "assets" / "historical_cache"
    if hist_cache.exists():
        for h_f in hist_cache.glob("*.mp4"):
            shutil.copy2(str(h_f), str(hist_pack_dir / h_f.name))

    # D. Clips héroe de IA y clips de escenas (work_dir/clips)
    src_clips_dir = work_dir / "clips"
    if src_clips_dir.exists():
        for cl_f in src_clips_dir.glob("*.mp4"):
            if "doc_archive" in cl_f.name.lower():
                shutil.copy2(str(cl_f), str(hist_pack_dir / cl_f.name))
            elif "hero" in cl_f.name.lower() or "runway" in cl_f.name.lower() or "veo" in cl_f.name.lower():
                shutil.copy2(str(cl_f), str(ai_clips_dir / cl_f.name))
            else:
                shutil.copy2(str(cl_f), str(videos_dir / cl_f.name))

    # =========================================================================
    # 4. SUBTÍTULOS: .SRT
    # =========================================================================
    for srt_cand in [
        out_final_dir / "SUBTITULOS.srt",
        work_dir / "SUBTITULOS_ES.srt",
        work_dir / "SUBTITULOS_EN.srt",
        work_dir / "subtitles_es.srt",
        work_dir / "subtitles_en.srt"
    ]:
        if srt_cand.exists():
            shutil.copy2(str(srt_cand), str(subs_dir / srt_cand.name.upper()))

    # =========================================================================
    # 5. GUION Y DOCUMENTACIÓN: Guion, JSON y Guía de Edición Manual
    # =========================================================================
    for doc_f in ["GUION_COMPLETO.txt", "PAQUETE_DOCUMENTAL.json", "SUBIR_A_YOUTUBE.md", "FICHA_YOUTUBE_COPIAR.txt"]:
        src_f = out_final_dir / doc_f
        if src_f.exists():
            shutil.copy2(str(src_f), str(docs_dir / doc_f))

    # Crear Guía Paso a Paso para Edición Manual
    guide_path = out_final_dir / "LEEME_GUIA_EDICION_MANUAL.txt"
    guide_content = (
        f"=======================================================================\n"
        f"MONOPOLIO CERO — KIT DE PRODUCCIÓN Y EDICIÓN MANUAL COMPLETO\n"
        f"TEMA: {topic_title or out_final_dir.name}\n"
        f"=======================================================================\n\n"
        f"Si deseas editar, personalizar o montar este documental por tu cuenta en\n"
        f"Premiere Pro, DaVinci Resolve, Final Cut o CapCut, todo el material está\n"
        f"100% clasificado e independiente:\n\n"
        f"📁 1_AUDIO/\n"
        f"   - 01_VOZ_LOCUCION_ES.mp3: Pista de voz limpia sin música ni efectos.\n"
        f"   - 02_BANDA_SONORA_MUSICA.mp3: Música de tensión y misterio de fondo.\n"
        f"   - 03_PISTA_EFECTOS_FOLEY.mp3: Pista de efectos de sonido (braams, impactos).\n"
        f"   - 04_MEZCLA_AUDIO_MASTER.mp3: Mezcla completa lista y calibrada.\n\n"
        f"📁 2_IMAGENES/\n"
        f"   - Todas las imágenes generadas por IA escena por escena (1920x1080).\n"
        f"   - ARCHIVO_HISTORICO/: Fotografías reales de sedes, fábricas y personajes.\n"
        f"   - MINIATURAS y thumb_base para tus portadas de YouTube.\n\n"
        f"📁 3_VIDEOS_Y_CORTES/\n"
        f"   - CORTES_CRONOLOGICOS/: Todos los cortes numerados (shot_0001.mp4, shot_0002.mp4...)\n"
        f"     Arrastra todos estos cortes a tu línea de tiempo en orden y encajarán\n"
        f"     con la locución automáticamente.\n"
        f"   - STOCK_HD_DESCARGADOS/: Videos reales de stock en alta definición.\n"
        f"   - CLIPS_HEROE_IA/: Videos animados con inteligencia artificial.\n\n"
        f"📁 4_SUBTITULOS/\n"
        f"   - Archivos .SRT sincronizados con cada segundo de la locución.\n\n"
        f"📁 5_GUION_Y_DOCUMENTACION/\n"
        f"   - GUION_COMPLETO.txt: Guion íntegro con acotaciones visuales y pausas.\n"
        f"   - PAQUETE_DOCUMENTAL.json: Estructura técnica y prompts de cada escena.\n"
        f"   - SUBIR_A_YOUTUBE.md: Títulos SEO, descripción, etiquetas y capítulos.\n\n"
        f"=======================================================================\n"
    )
    guide_path.write_text(guide_content, encoding="utf-8")
    shutil.copy2(str(guide_path), str(docs_dir / "LEEME_GUIA_EDICION_MANUAL.txt"))

    _log(f"💎 [Kit de Producción]: Todo el material organizado con éxito en '{out_final_dir.name}'.")
    try:
        from modules.config import AUTO_CLEANUP_WORK
        if AUTO_CLEANUP_WORK and work_dir:
            from modules.cleanup import cleanup_work_artifacts
            final_vid_cand = out_final_dir / 'VIDEO.mp4'
            if final_vid_cand.exists():
                cleanup_work_artifacts(Path(work_dir), final_vid_cand)
    except Exception:
        pass
    return out_final_dir
