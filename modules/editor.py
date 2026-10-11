"""Módulo Editor Maestro Pro (Master Director & Multi-Track Assembly Engine).

Orquesta la producción cinematográfica completa estilo MagnatesMedia:
1. Divide las escenas en cientos de planos rápidos (2-5s) con `shotlist.py`.
2. Genera o selecciona el mejor recurso visual para cada plano:
   - Video IA gratuito (Wan 2.2 / LTX en HF ZeroGPU con pool de 11 tokens).
   - B-Roll verificado semánticamente (Pexels / Pixabay).
   - Archivo histórico real (Wikimedia Commons).
   - Gráficos animados procedurales (cifras, periódicos, fechas).
   - Planos Flux con Parallax 2.5D y cámara virtual.
3. Aplica diseño sonoro quirúrgico por palabra con `sound_design.py`.
4. Ensambla y masteriza a estándar broadcast -14 LUFS con sidechain ducking.
"""

import os
import subprocess
from pathlib import Path
from modules.shotlist import generate_shotlist
from modules.sound_design import build_cinematic_foley
from modules.broll_smart import find_stock_clip, find_archive_image
from modules.graphics_pack import render_graphic
from modules.hf_video import generate_i2v
from modules.cinematic import render_shot, render_still_card
from modules.outro import generate_outro_clip
from modules.motion_graphics import render_title_card

ROOT = Path(__file__).resolve().parents[1]
FFMPEG_BIN = r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]


def edit_pro_documentary(scenes: list[dict],
                         voice_path: Path,
                         output_video_path: Path,
                         image_paths: list[Path],
                         topic_title: str = "",
                         lang: str = "es",
                         subtitles_srt: Path = None,
                         log_callback=print) -> Path:
    """Monta el documental con edición cinematográfica profesional multicapa."""
    work_dir = output_video_path.parent
    work_dir.mkdir(parents=True, exist_ok=True)
    shots_dir = work_dir / "shots"
    shots_dir.mkdir(parents=True, exist_ok=True)

    # 1. Obtener duración de la locución
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
           "-of", "default=noprint_wrappers=1:nokey=1", str(voice_path)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    total_voice_dur = float(res.stdout.strip()) if res.returncode == 0 and res.stdout.strip() else 600.0

    # 2. Generar Shotlist (cientos de planos rápidos)
    shots = generate_shotlist(
        scenes=scenes,
        total_duration=total_voice_dur,
        topic_title=topic_title,
        log_callback=log_callback
    )

    # 3. Renderizar cada plano de la secuencia
    shot_clips = []
    used_stock_ids = set()
    img_map = {sc.get("id", idx+1): img_paths for idx, (sc, img_paths) in enumerate(zip(scenes, image_paths))} if image_paths else {}

    if log_callback:
        log_callback(f"🎬 [Montaje Pro]: Renderizando {len(shots)} planos individuales...")

    for sh in shots:
        idx = sh["i"]
        dur = sh["duration"]
        stype = sh["type"]
        sc_id = sh["scene_id"]
        base_img = img_map.get(sc_id)
        out_shot = shots_dir / f"shot_{idx:04d}.mp4"

        # Caché: si ya existe, reutilizar
        if out_shot.exists() and out_shot.stat().st_size > 5000:
            shot_clips.append(out_shot)
            continue

        clip_rendered = None

        # TIER 1: Gráfico animado (stat, headline, date, quote)
        if stype == "graphic" and sh.get("graphic"):
            clip_rendered = render_graphic(sh, out_shot, duration=dur, bg_image=base_img)

        # TIER 1.5: Tipografía cinética Slam Text de alto impacto
        elif stype == "slam_text" and sh.get("text"):
            from modules.production.vfx_engine import render_explosive_kinetic_shot
            clip_rendered = render_explosive_kinetic_shot(base_img, text=sh["text"], sub_text=sh.get("sub", ""), out_mp4=out_shot, duration=dur)

        # TIER 2: Video IA por HF ZeroGPU (para planos héroe)
        elif stype == "ai_video" and base_img:
            # Revisar si hay un clip manual de Runway primero
            runway_manual = work_dir / "clips" / f"runway_hero_{sc_id:03d}.mp4"
            if runway_manual.exists() and runway_manual.stat().st_size > 5000:
                from modules.animate import _fit_duration
                _fit_duration(runway_manual, out_shot, dur)
                clip_rendered = out_shot
            else:
                clip_rendered = generate_i2v(base_img, sh["desc"], out_shot, duration=dur, log=None)

        # TIER 3: Archivo histórico real (Wikimedia Commons)
        elif stype == "archive" and sh.get("entity"):
            arch_jpg = work_dir / "archive" / f"arch_{sc_id:03d}.jpg"
            arch_img = find_archive_image(sh["entity"], sh["query"], arch_jpg, log=None)
            if arch_img:
                clip_rendered = render_shot(arch_img, out_shot, duration=dur, motion="push_in")

        # TIER 4: B-Roll verificado de stock (Pexels / Pixabay)
        elif stype == "stock":
            clip_rendered = find_stock_clip(sh["desc"], sh["query"], out_shot, duration=dur, used=used_stock_ids, log=None)

        # TIER 5 (Fallback seguro): Parallax 2.5D con encuadre dinámico
        if not clip_rendered or not out_shot.exists() or out_shot.stat().st_size < 1000:
            if base_img and base_img.exists():
                render_shot(base_img, out_shot, duration=dur, motion=sh.get("motion", "push_in"))
                clip_rendered = out_shot
            else:
                # Fondo noir de emergencia
                cmd_blank = [
                    "ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=black:s=1920x1080",
                    "-t", f"{dur:.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24", "-an", str(out_shot)
                ]
                subprocess.run(cmd_blank, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                clip_rendered = out_shot

        shot_clips.append(out_shot)

    # 4. Concatenar la secuencia completa de planos
    concat_list = work_dir / "shots_concat.txt"
    with open(concat_list, "w", encoding="utf-8") as f:
        for sc in shot_clips:
            f.write(f"file '{sc.resolve().as_posix()}'\n")

    if log_callback:
        log_callback(f"🎬 [Montaje Pro]: Ensamblando secuencia continua ({len(shot_clips)} cortes)...")

    # 5. Generar pista de diseño sonoro sincronizado
    foley_track = work_dir / "foley_track_pro.mp3"
    build_cinematic_foley(
        shots=shots,
        output_mp3=foley_track,
        total_duration=total_voice_dur,
        log_callback=log_callback
    )

    # 6. Música de fondo
    from modules.assemble import get_music_track
    music_track = get_music_track(act=1, topic_title=topic_title, log_callback=log_callback)

    # 7. Subtítulos
    vf_sub = ""
    if subtitles_srt and subtitles_srt.exists():
        srt_escaped = str(subtitles_srt.resolve()).replace("\\", "/").replace(":", "\\:")
        fonts_escaped = str((ROOT / "assets" / "fonts").resolve()).replace("\\", "/").replace(":", "\\:")
        vf_sub = (
            f",subtitles='{srt_escaped}':fontsdir='{fonts_escaped}':force_style='"
            "FontName=Montserrat,FontSize=13,PrimaryColour=&H00F2F2F2,"
            "OutlineColour=&H00000000,BackColour=&H00000000,"
            "Outline=1,Shadow=0,MarginV=12,Bold=1,Spacing=0.3'"
        )

    # 8. Grano fílmico + etalonaje + letterbox
    vf_master = (
        "eq=contrast=1.15:brightness=-0.03:saturation=0.85,"
        "curves=preset=darker,"
        "noise=alls=4:allf=t+u,"
        "drawbox=y=0:h=ih*0.1:color=black:t=fill,"
        "drawbox=y=ih*0.9:h=ih*0.1:color=black:t=fill"
        f"{vf_sub}"
    )

    # 9. Mezcla de audio con ducking profesional
    temp_main = work_dir / "temp_master_pro.mp4"
    cmd_master = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-i", str(voice_path),
        "-i", str(foley_track),
    ]

    audio_parts = [
        "[1:a]asplit=2[avoice_in][asc_trigger]",
        "[avoice_in]volume=1.0[avoice]",
        "[2:a]volume=0.60[afoley]"
    ]
    mix_ins = ["[avoice]", "[afoley]"]

    if music_track and music_track.exists():
        cmd_master.extend(["-stream_loop", "-1", "-i", str(music_track)])
        audio_parts.append("[3:a]volume=0.32[amusic_raw]")
        audio_parts.append("[amusic_raw][asc_trigger]sidechaincompress=threshold=0.03:ratio=8:attack=80:release=700[amusic]")
        mix_ins.append("[amusic]")

    n_mix = len(mix_ins)
    all_ins = "".join(mix_ins)
    audio_parts.append(f"{all_ins}amix=inputs={n_mix}:duration=first:dropout_transition=2,loudnorm=I=-14:TP=-1:LRA=7[aout]")

    cmd_master.extend([
        "-filter_complex", f"[0:v]{vf_master}[vmain];" + ";".join(audio_parts),
        "-map", "[vmain]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "faster", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest",
        str(temp_main)
    ])

    res = subprocess.run(cmd_master, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")

    # 10. Pegar Outro oficial de marca
    outro_path = generate_outro_clip(lang=lang)
    final_concat = work_dir / "final_concat_pro.txt"
    with open(final_concat, "w", encoding="utf-8") as f:
        f.write(f"file '{temp_main.resolve().as_posix()}'\n")
        f.write(f"file '{outro_path.resolve().as_posix()}'\n")

    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(final_concat),
        "-c", "copy", str(output_video_path)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if log_callback:
        log_callback(f"🎉 [Montaje Pro]: Video final cinematográfico completado con éxito.")

    return output_video_path
