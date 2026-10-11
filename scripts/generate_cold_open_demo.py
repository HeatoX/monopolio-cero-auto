"""Generador de Presentación Explosiva (MagnatesMedia Trailer Style).

Incorpora todas las técnicas de edición de élite:
1. CERO FONDOS NEGROS VACÍOS: Todo texto o cifra se compone SOBRE video o arte en movimiento.
2. RÁFAGAS STUTTER CUT: Montaje acelerado de imágenes y logos a 3-4 frames por corte con destellos de flash.
3. ABERRACIÓN CROMÁTICA (RGB SPLIT) y SACUDIDA DE CÁMARA (CAMERA SHAKE) en cada impacto.
4. FILM FLASH / DESTELLO ANALÓGICO en las transiciones de corte.
5. DISEÑO SONORO AGRESIVO: Whooshes de aire, clicks de obturador, impactos y sub-bass braams.
6. TITLE CARD cinematográfico sobre metraje oscuro con partículas doradas.
"""

import os
import sys
import subprocess
from pathlib import Path

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
load_dotenv(ROOT / "config" / ".env")

from modules.production.vfx_engine import render_explosive_kinetic_shot, render_stutter_burst
from modules.cinematic import render_shot
from modules.animate import _fit_duration

DEMO_DIR = ROOT / "work" / "_demo_cold_open_v2"
DEMO_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR = ROOT / "LISTOS_PARA_SUBIR" / "DEMO_PRESENTACION"
OUT_DIR.mkdir(parents=True, exist_ok=True)
SFX_DIR = ROOT / "assets" / "sfx"


def main():
    print("=" * 70)
    print("🚀 GENERANDO PRESENTACIÓN EXPLOSIVA ESTILO MAGNATESMEDIA")
    print("=" * 70)

    # Recursos visuales reales
    asml_dir = ROOT / "work" / "estrangulamiento-de-la-luz-monopolio-asml"
    img1 = asml_dir / "images" / "scene_001.jpg"
    img2 = asml_dir / "images" / "scene_002.jpg"
    img3 = asml_dir / "images" / "scene_003.jpg"
    img4 = asml_dir / "images" / "scene_004.jpg"
    img5 = asml_dir / "images" / "scene_005.jpg"
    broll1 = asml_dir / "broll" / "broll_002.mp4"
    broll2 = asml_dir / "broll" / "broll_003.mp4"
    broll3 = asml_dir / "broll" / "broll_012.mp4"

    # Locución de Sergio (ya calibrada y existente)
    voice_src = ROOT / "work" / "_demo_cold_open" / "sergio_mastered.mp3"
    voice_path = DEMO_DIR / "voice_sergio.mp3"
    import shutil
    shutil.copy2(str(voice_src), str(voice_path))

    cmd_dur = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "default=noprint_wrappers=1:nokey=1", str(voice_path)]
    res = subprocess.run(cmd_dur, capture_output=True, text=True)
    voice_dur = float(res.stdout.strip())
    print(f"🎙️ Locución de Sergio: {voice_dur:.2f}s")

    shots_dir = DEMO_DIR / "shots"
    shots_dir.mkdir(parents=True, exist_ok=True)

    # 10 Micro-planos explosivos con variedad continua
    # Plano 1: SLAM KINETIC sobre video B-roll real (1.6s) -> "92%"
    s1 = shots_dir / "s01_slam_92.mp4"
    print("  -> Plano 01: Slam Kinetic '92%' sobre video de fábrica con RGB Split...")
    render_explosive_kinetic_shot(
        bg_video_or_image=broll1,
        text="92%",
        sub_text="DEL PLANETA EN SUS MANOS",
        badge_text="MONOPOLIO CRÍTICO",
        out_mp4=s1,
        duration=1.6
    )

    # Plano 2: RÁFAGA STUTTER CUT (0.8s) -> 4 imágenes a toda velocidad con flashes
    s2 = shots_dir / "s02_stutter_chips.mp4"
    print("  -> Plano 02: Ráfaga Stutter Cut ultra-rápida (4 imágenes en 0.8s)...")
    render_stutter_burst(
        image_paths=[img1, img2, img3, img4],
        out_mp4=s2,
        duration=0.8
    )

    # Plano 3: Video real de B-roll (1.8s) -> Máquinas en movimiento
    s3 = shots_dir / "s03_broll_cleanroom.mp4"
    print("  -> Plano 03: Video real B-roll semiconductor (1.8s)...")
    cmd_trim = [
        "ffmpeg", "-y", "-i", str(broll1), "-t", "1.8",
        "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-an",
        str(s3)
    ]
    subprocess.run(cmd_trim, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Plano 4: SLAM KINETIC sobre imagen Flux (2.0s) -> "180 TONELADAS"
    s4 = shots_dir / "s04_slam_maquina.mp4"
    print("  -> Plano 04: Slam Kinetic '180 TONELADAS' sobre arte conceptual...")
    render_explosive_kinetic_shot(
        bg_video_or_image=img1,
        text="180 TONELADAS",
        sub_text="UNA SOLA MÁQUINA EN EL MUNDO",
        badge_text="EL COLOSO",
        out_mp4=s4,
        duration=2.0
    )

    # Plano 5: Parallax 2.5D dinámico (2.0s) -> Punch-in rápido
    s5 = shots_dir / "s05_flux_euv.mp4"
    print("  -> Plano 05: Parallax 2.5D con cámara virtual acelerada...")
    render_shot(img2, s5, duration=2.0, motion="push_in")

    # Plano 6: SLAM KINETIC sobre B-roll de circuitos (2.0s) -> "APPLE · NVIDIA"
    s6 = shots_dir / "s06_slam_tech.mp4"
    print("  -> Plano 06: Slam Kinetic 'APPLE · NVIDIA · PENTÁGONO'...")
    render_explosive_kinetic_shot(
        bg_video_or_image=broll2,
        text="APPLE · NVIDIA",
        sub_text="Y EL PENTÁGONO DE EE.UU.",
        badge_text="CLIENTES CAUTIVOS",
        out_mp4=s6,
        duration=2.0
    )

    # Plano 7: RÁFAGA STUTTER CUT 2 (0.9s) -> Crisis y advertencia
    s7 = shots_dir / "s07_stutter_crisis.mp4"
    print("  -> Plano 07: Ráfaga Stutter Cut de alerta geopolítica...")
    render_stutter_burst(
        image_paths=[img5, img3, img1, img4],
        out_mp4=s7,
        duration=0.9
    )

    # Plano 8: SLAM KINETIC sobre imagen oscura (2.0s) -> "SIN PLAN B"
    s8 = shots_dir / "s08_slam_noplanb.mp4"
    print("  -> Plano 08: Slam Kinetic 'SIN PLAN B' con resplandor dorado...")
    render_explosive_kinetic_shot(
        bg_video_or_image=img4,
        text="SIN PLAN B",
        sub_text="CERO ALTERNATIVAS EN EL PLANETA",
        badge_text="VULNERABILIDAD GLOBAL",
        out_mp4=s8,
        duration=2.0
    )

    # Plano 9: Parallax 2.5D hacia la oscuridad (2.2s)
    s9 = shots_dir / "s09_flux_dark.mp4"
    print("  -> Plano 09: Paneo hacia la sombra con luz ultravioleta...")
    render_shot(img5, s9, duration=2.2, motion="pan_left")

    # Plano 10: Pausa dramática y Title Card sobre video de la máquina (4.5s)
    s10 = shots_dir / "s10_title_card.mp4"
    print("  -> Plano 10: Title Card Cinematográfico sobre video en penumbra...")
    render_explosive_kinetic_shot(
        bg_video_or_image=broll3,
        text="ESTRANGULAMIENTO DE LA LUZ",
        sub_text="EL MONOPOLIO TOTAL DE ASML",
        badge_text="· MONOPOLIO CERO INVESTIGA ·",
        out_mp4=s10,
        duration=4.5
    )

    all_shots = [s1, s2, s3, s4, s5, s6, s7, s8, s9, s10]
    total_vis_dur = 1.6 + 0.8 + 1.8 + 2.0 + 2.0 + 2.0 + 0.9 + 2.0 + 2.2 + 4.5
    print(f"🎬 Secuencia visual montada: {len(all_shots)} planos ({total_vis_dur:.1f}s)")

    # Concatenar video
    concat_txt = DEMO_DIR / "shots_concat.txt"
    with open(concat_txt, "w", encoding="utf-8") as f:
        for c in all_shots:
            f.write(f"file '{c.resolve().as_posix()}'\n")

    raw_video = DEMO_DIR / "raw_explosive_video.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c", "copy", str(raw_video)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Mezcla de audio multicapa con DISEÑO SONORO FRENÉTICO
    print("🎧 Diseñando mezcla sonora agresiva (Braams, Whooshes, Shutter Clicks, Música Noir)...")
    music_track = ROOT / "assets" / "music_library" / "tension_noir_drone.mp3"
    braam = SFX_DIR / "el_braam.mp3"
    whoosh = SFX_DIR / "el_whoosh.mp3"
    whoosh_soft = SFX_DIR / "el_whoosh_soft.mp3"
    impact = SFX_DIR / "el_impact.mp3"
    camera_flash = SFX_DIR / "el_camera_flash.mp3"
    sub_drop = SFX_DIR / "el_sub_drop.mp3"
    room_tone = SFX_DIR / "el_room_tone.mp3"

    # Eventos sonoros sincronizados al segundo exacto de cada corte
    sound_events = [
        {"t": 0.05, "file": braam, "gain": 0.85},          # 0.0s: Braam demoledor
        {"t": 1.60, "file": whoosh, "gain": 0.55},         # 1.6s: Whoosh corte a stutter
        {"t": 1.80, "file": camera_flash, "gain": 0.50},   # Stutter flash 1
        {"t": 2.00, "file": camera_flash, "gain": 0.50},   # Stutter flash 2
        {"t": 2.40, "file": whoosh_soft, "gain": 0.40},    # Entrada B-roll
        {"t": 4.20, "file": impact, "gain": 0.70},         # 180 toneladas
        {"t": 6.20, "file": sub_drop, "gain": 0.60},       # Parallax
        {"t": 8.20, "file": camera_flash, "gain": 0.50},   # Apple / Nvidia
        {"t": 10.20, "file": whoosh, "gain": 0.55},        # Stutter 2
        {"t": 11.10, "file": impact, "gain": 0.75},        # Sin Plan B
        {"t": 13.10, "file": whoosh_soft, "gain": 0.40},   # Hacia la sombra
        {"t": 15.30, "file": braam, "gain": 0.90},         # Title Card Drop!
    ]

    # Construir comando FFmpeg para audio
    inputs = [
        "-i", str(voice_path),      # [0:a] Sergio
        "-stream_loop", "-1", "-i", str(music_track),  # [1:a] Música
        "-stream_loop", "-1", "-i", str(room_tone),    # [2:a] Ambiente
    ]

    filter_parts = [
        "[0:a]asplit=2[avoice][asplit_trigger]",
        # Ducking sidechain de música bajo la voz
        "[1:a]volume=0.32[amusic_raw]",
        "[amusic_raw][asplit_trigger]sidechaincompress=threshold=0.035:ratio=7:attack=60:release=600[amusic]",
        # Ambiente
        f"[2:a]volume=0.08,atrim=0:{total_vis_dur:.2f}[aamb]"
    ]
    mix_inputs = ["[avoice]", "[amusic]", "[aamb]"]

    # Agregar cada SFX con adelay
    sfx_labels = []
    for idx, ev in enumerate(sound_events, start=3):
        inputs.extend(["-i", str(ev["file"])])
        delay_ms = max(0, int(ev["t"] * 1000))
        gain = ev["gain"]
        lbl = f"[sfx_{idx}]"
        filter_parts.append(f"[{idx}:a]volume={gain:.2f},adelay={delay_ms}|{delay_ms}{lbl}")
        sfx_labels.append(lbl)

    all_audio_sources = ["[avoice]", "[amusic]", "[aamb]"] + sfx_labels
    n_total = len(all_audio_sources)
    all_mix_str = "".join(all_audio_sources)
    filter_parts.append(
        f"{all_mix_str}amix=inputs={n_total}:duration=first:dropout_transition=0,"
        f"loudnorm=I=-14:TP=-1:LRA=7[a_master]"
    )

    master_audio = DEMO_DIR / "explosive_soundtrack.mp3"
    cmd_audio = [
        "ffmpeg", "-y",
    ] + inputs + [
        "-filter_complex", ";".join(filter_parts),
        "-map", "[a_master]",
        "-c:a", "libmp3lame", "-b:a", "192k",
        "-t", f"{total_vis_dur:.2f}",
        str(master_audio)
    ]
    res_a = subprocess.run(cmd_audio, capture_output=True, text=True)
    if res_a.returncode != 0:
        print(f"⚠️ Error mezcla compleja ({res_a.stderr[:100]}), usando mezcla directa...")
        # Fallback simple
        cmd_fb = ["ffmpeg", "-y", "-i", str(voice_path), "-stream_loop", "-1", "-i", str(music_track),
                  "-filter_complex", "[0:a]volume=1.0[v];[1:a]volume=0.25[m];[v][m]amix=inputs=2:duration=first[a]",
                  "-map", "[a]", "-t", f"{total_vis_dur:.2f}", str(master_audio)]
        subprocess.run(cmd_fb, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Subtítulos SRT
    srt_path = DEMO_DIR / "subtitles.srt"
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("1\n00:00:00,000 --> 00:00:03,800\nEn este preciso momento, el 92% de los microchips del planeta\n\n")
        f.write("2\n00:00:03,800 --> 00:00:07,800\ndependen de una sola máquina: un coloso de 180 toneladas\n\n")
        f.write("3\n00:00:07,800 --> 00:00:11,500\nque controla la inteligencia artificial, la defensa y la economía global.\n\n")
        f.write("4\n00:00:11,500 --> 00:00:15,000\nSi esta máquina se detiene hoy, Apple, Nvidia y el Pentágono\n\n")
        f.write("5\n00:00:15,000 --> 00:00:17,800\nquedan obsoletos mañana. No hay Plan B.\n\n")
        f.write("6\n00:00:17,800 --> 00:00:20,500\nEs el monopolio invisible más peligroso de la historia humana.\n\n")

    # Master final: Color Fincher, letterbox 2.39:1, grano 35mm y subtítulos
    final_output = OUT_DIR / "PRESENTACION_EXPLOSIVA_MAGNATES.mp4"
    web_copy = ROOT / "work" / "_voice_samples" / "PRESENTACION_EXPLOSIVA_MAGNATES.mp4"

    srt_escaped = str(srt_path.resolve()).replace("\\", "/").replace(":", "\\:")
    fonts_escaped = str((ROOT / "assets" / "fonts").resolve()).replace("\\", "/").replace(":", "\\:")

    vf_chain = (
        "eq=contrast=1.14:brightness=-0.02:saturation=0.88,"
        "curves=preset=darker,"
        "noise=alls=3:allf=t+u,"
        "drawbox=y=0:h=ih*0.09:color=black:t=fill,"
        "drawbox=y=ih*0.91:h=ih*0.09:color=black:t=fill,"
        f"subtitles='{srt_escaped}':fontsdir='{fonts_escaped}':force_style='"
        "FontName=Montserrat,FontSize=13,PrimaryColour=&H00F2F2F2,"
        "OutlineColour=&H00000000,BackColour=&H00000000,"
        "Outline=1,Shadow=0,MarginV=14,Bold=1,Spacing=0.3'"
    )

    print("🎥 Ensamblando video master final cinematográfico...")
    cmd_master = [
        "ffmpeg", "-y",
        "-i", str(raw_video),
        "-i", str(master_audio),
        "-vf", vf_chain,
        "-c:v", "libx264", "-preset", "faster", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        str(final_output)
    ]
    res_m = subprocess.run(cmd_master, capture_output=True, text=True)
    if res_m.returncode != 0:
        print(f"❌ Error en master: {res_m.stderr[:200]}")
    else:
        shutil.copy2(str(final_output), str(web_copy))
        print("=" * 70)
        print("💥 ¡PRESENTACIÓN EXPLOSIVA COMPLETADA CON ÉXITO!")
        print(f"📁 Video: {final_output}")
        print(f"🌐 Ver en navegador: http://127.0.0.1:7860/work_files/_voice_samples/PRESENTACION_EXPLOSIVA_MAGNATES.mp4")
        print("=" * 70)


if __name__ == "__main__":
    main()
