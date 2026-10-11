"""Generador de Presentación Cinematográfica con la voz de Ludovico (GTY55jD77hLBRrnQOhNk).

- Voces: Ludovico (Deep Narrator)
- Tipografía: Sin cajas transparentes, trazo sólido nítido (stroke) y sombra profunda.
- Estructura:
  1. Gancho de presentación puro (31.2s).
  2. Silencio / Braam -> Cae el Title Card y Ludovico proclama el título (4.8s).
  3. Transición e inicio formal de la narración del tema / Acto 1 (12.0s).
"""

import os
import sys
import shutil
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

from modules.production.vfx_engine import (
    render_explosive_kinetic_shot,
    render_cinematic_title_card,
    render_stutter_burst
)
from modules.cinematic import render_shot
from modules.graphics_pack import render_graphic

DEMO_DIR = ROOT / "work" / "_demo_ludovico"
DEMO_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR = ROOT / "LISTOS_PARA_SUBIR" / "DEMO_LUDOVICO"
OUT_DIR.mkdir(parents=True, exist_ok=True)
SFX_DIR = ROOT / "assets" / "sfx"

def main():
    print("=" * 70)
    print("🚀 GENERANDO PRESENTACIÓN CON VOZ LUDOVICO (GTY55jD77hLBRrnQOhNk)")
    print("=" * 70)

    asml_dir = ROOT / "work" / "estrangulamiento-de-la-luz-monopolio-asml"
    img1 = asml_dir / "images" / "scene_001.jpg"
    img2 = asml_dir / "images" / "scene_002.jpg"
    img3 = asml_dir / "images" / "scene_003.jpg"
    img4 = asml_dir / "images" / "scene_004.jpg"
    img5 = asml_dir / "images" / "scene_005.jpg"
    img6 = asml_dir / "images" / "scene_006.jpg"
    img7 = asml_dir / "images" / "scene_007.jpg"

    broll1 = asml_dir / "broll" / "broll_002.mp4"
    broll2 = asml_dir / "broll" / "broll_003.mp4"
    broll3 = asml_dir / "broll" / "broll_012.mp4"

    # Archivos de audio generados con Ludovico
    v_dir = ROOT / "work" / "_voice_samples" / "ludovico"
    hook_v = v_dir / "ludovico_hook.mp3"
    title_v = v_dir / "ludovico_title.mp3"
    act1_v = v_dir / "ludovico_act1.mp3"

    shots_dir = DEMO_DIR / "shots"
    shots_dir.mkdir(parents=True, exist_ok=True)

    print("1. Renderizando micro-planos visuales...")

    # FASE 1: HOOK (31.2s)
    s01 = shots_dir / "s01_slam_92.mp4"
    render_explosive_kinetic_shot(broll2, "92%", "DEL PLANETA EN SUS MANOS", s01, duration=2.2, badge_text="MONOPOLIO CRÍTICO")

    s02 = shots_dir / "s02_stutter_1.mp4"
    render_stutter_burst([img1, img2, img3, img4], s02, duration=1.0)

    s03 = shots_dir / "s03_broll_cleanroom.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-i", str(broll1), "-t", "3.0",
        "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-an", str(s03)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    s04 = shots_dir / "s04_slam_coloso.mp4"
    render_explosive_kinetic_shot(img1, "180 TONELADAS", "UNA SOLA MÁQUINA EN EL MUNDO", s04, duration=2.6, badge_text="EL COLOSO")

    s05 = shots_dir / "s05_flux_euv.mp4"
    render_shot(img2, s05, duration=3.0, motion="push_in")

    s06 = shots_dir / "s06_broll_servers.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-i", str(broll3), "-t", "2.6",
        "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-an", str(s06)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    s07 = shots_dir / "s07_slam_apple_nvidia.mp4"
    render_explosive_kinetic_shot(broll2, "APPLE · NVIDIA", "Y EL PENTÁGONO DE EE.UU.", s07, duration=2.8, badge_text="CLIENTES CAUTIVOS")

    s08 = shots_dir / "s08_flux_chips.mp4"
    render_shot(img4, s08, duration=2.8, motion="pan_left")

    s09 = shots_dir / "s09_stutter_crisis.mp4"
    render_stutter_burst([img5, img3, img1, img4], s09, duration=1.0)

    s10 = shots_dir / "s10_slam_planb.mp4"
    render_explosive_kinetic_shot(img5, "SIN PLAN B", "CERO ALTERNATIVAS EN EL PLANETA", s10, duration=2.8, badge_text="VULNERABILIDAD GLOBAL")

    s11 = shots_dir / "s11_broll_shadow.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-i", str(broll1), "-t", "3.2",
        "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-an", str(s11)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    s12 = shots_dir / "s12_dark_pause.mp4"
    render_shot(img3, s12, duration=4.2, motion="zoom_out")

    # FASE 2: TITLE CARD (4.8s)
    s13 = shots_dir / "s13_title_card.mp4"
    render_cinematic_title_card(
        bg_video_or_image=broll3,
        title="ESTRANGULAMIENTO DE LA LUZ",
        sub_title="EL MONOPOLIO TOTAL DE ASML",
        channel_badge="· MONOPOLIO CERO INVESTIGA ·",
        out_mp4=s13,
        duration=4.8
    )

    # FASE 3: INICIO DEL TEMA / ACTO 1 (12.0s)
    s14 = shots_dir / "s14_date_1984.mp4"
    render_graphic(
        spec={"graphic": {"kind": "date", "text": "1984 · VELDHOVEN", "sub": "PAÍSES BAJOS · SEDE ORIGINAL"}},
        out_mp4=s14,
        duration=6.0,
        bg_image=img6
    )

    s15 = shots_dir / "s15_origins_philips.mp4"
    render_shot(img7, s15, duration=6.0, motion="push_in")

    all_shots = [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14, s15]
    total_vis_dur = sum([
        2.2, 1.0, 3.0, 2.6, 3.0, 2.6, 2.8, 2.8, 1.0, 2.8, 3.2, 4.2,  # Hook = 31.2s
        4.8,                                                          # Title = 4.8s
        6.0, 6.0                                                      # Act 1 = 12.0s
    ])
    print(f"Secuencia visual completada: {len(all_shots)} planos ({total_vis_dur:.1f}s)")

    # Concatenar video
    concat_txt = DEMO_DIR / "shots_concat.txt"
    with open(concat_txt, "w", encoding="utf-8") as f:
        for c in all_shots:
            f.write(f"file '{c.resolve().as_posix()}'\n")

    raw_video = DEMO_DIR / "raw_video_ludovico.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c", "copy", str(raw_video)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # MEZCLA DE AUDIO MULTICAPA
    print("2. Diseñando mezcla sonora cinematográfica con Ludovico...")
    music_track = ROOT / "assets" / "music_library" / "tension_noir_drone.mp3"
    braam = SFX_DIR / "el_braam.mp3"
    whoosh = SFX_DIR / "el_whoosh.mp3"
    whoosh_soft = SFX_DIR / "el_whoosh_soft.mp3"
    impact = SFX_DIR / "el_impact.mp3"
    camera_flash = SFX_DIR / "el_camera_flash.mp3"
    sub_drop = SFX_DIR / "el_sub_drop.mp3"
    room_tone = SFX_DIR / "el_room_tone.mp3"

    # Ensamblar las 3 partes de voz de Ludovico en una sola pista alineada
    # Hook: 0.0s -> 31.2s
    # Title: 31.6s -> 35.3s (proclama el título tras el braam de 31.2s)
    # Acto 1: 36.2s -> 48.2s
    voice_track = DEMO_DIR / "full_voice_ludovico.mp3"
    cmd_v_mix = [
        "ffmpeg", "-y",
        "-i", str(hook_v),
        "-i", str(title_v),
        "-i", str(act1_v),
        "-filter_complex",
        "[0:a]volume=1.0[v0];"
        "[1:a]adelay=31600|31600,volume=1.0[v1];"
        "[2:a]adelay=36200|36200,volume=1.0[v2];"
        "[v0][v1][v2]amix=inputs=3:duration=longest:dropout_transition=0[v_out]",
        "-map", "[v_out]",
        "-c:a", "libmp3lame", "-b:a", "192k",
        str(voice_track)
    ]
    subprocess.run(cmd_v_mix, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Eventos SFX sincronizados
    sound_events = [
        {"t": 0.05, "file": braam, "gain": 0.85},          # 0.0s: Braam inicial
        {"t": 2.20, "file": whoosh, "gain": 0.55},         # Whoosh corte stutter
        {"t": 2.45, "file": camera_flash, "gain": 0.50},   # Flash
        {"t": 3.20, "file": whoosh_soft, "gain": 0.40},    # B-roll cleanroom
        {"t": 6.20, "file": impact, "gain": 0.70},         # 180 toneladas
        {"t": 8.80, "file": sub_drop, "gain": 0.60},       # EUV laser
        {"t": 11.80, "file": whoosh_soft, "gain": 0.40},   # Servidores
        {"t": 14.40, "file": impact, "gain": 0.70},        # Apple Nvidia
        {"t": 17.20, "file": camera_flash, "gain": 0.45},  # Chips
        {"t": 20.00, "file": whoosh, "gain": 0.55},        # Stutter 2
        {"t": 21.00, "file": impact, "gain": 0.75},        # Sin Plan B
        {"t": 23.80, "file": whoosh_soft, "gain": 0.40},   # B-roll shadow
        {"t": 27.00, "file": whoosh_soft, "gain": 0.35},   # Dark pause
        {"t": 31.20, "file": braam, "gain": 0.95},         # TITLE DROP IMPACT!
        {"t": 36.00, "file": whoosh_soft, "gain": 0.45},   # Transición a 1984
    ]

    inputs = [
        "-i", str(voice_track),
        "-stream_loop", "-1", "-i", str(music_track),
        "-stream_loop", "-1", "-i", str(room_tone),
    ]

    filter_parts = [
        "[0:a]asplit=2[avoice][asplit_trigger]",
        "[1:a]volume=0.30[amusic_raw]",
        "[amusic_raw][asplit_trigger]sidechaincompress=threshold=0.035:ratio=7:attack=60:release=600[amusic]",
        f"[2:a]volume=0.08,atrim=0:{total_vis_dur:.2f}[aamb]"
    ]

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

    master_audio = DEMO_DIR / "ludovico_soundtrack.mp3"
    cmd_audio = [
        "ffmpeg", "-y",
    ] + inputs + [
        "-filter_complex", ";".join(filter_parts),
        "-map", "[a_master]",
        "-c:a", "libmp3lame", "-b:a", "192k",
        "-t", f"{total_vis_dur:.2f}",
        str(master_audio)
    ]
    subprocess.run(cmd_audio, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Subtítulos SRT
    srt_path = DEMO_DIR / "subtitles_ludovico.srt"
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("1\n00:00:00,000 --> 00:00:05,500\nEn este preciso momento, el 92% de los microchips más avanzados del planeta\n\n")
        f.write("2\n00:00:05,500 --> 00:00:10,800\ndependen de una sola máquina: un coloso de 180 toneladas\n\n")
        f.write("3\n00:00:10,800 --> 00:00:16,500\nque controla la inteligencia artificial, la defensa militar y la economía global.\n\n")
        f.write("4\n00:00:16,500 --> 00:00:22,000\nSi esta máquina se detiene hoy, Apple, Nvidia y el Pentágono quedan obsoletos mañana.\n\n")
        f.write("5\n00:00:22,000 --> 00:00:26,000\nNo hay Plan B.\n\n")
        f.write("6\n00:00:26,000 --> 00:00:30,800\nEs el cuello de botella más peligroso del planeta.\n\n")
        f.write("7\n00:00:31,600 --> 00:00:35,500\nMonopolio Cero: El Estrangulamiento de la Luz.\n\n")
        f.write("8\n00:00:36,200 --> 00:00:43,000\nPara entender cómo una modesta empresa en los Países Bajos\n\n")
        f.write("9\n00:00:43,000 --> 00:00:47,800\nllegó a controlar el destino tecnológico de la humanidad, debemos retroceder a 1984.\n\n")

    # Master final con grado Fincher, letterbox 2.39:1, grano 35mm y subtítulos
    final_output = OUT_DIR / "PRESENTACION_LUDOVICO_MAGNATES.mp4"
    web_copy = ROOT / "work" / "_voice_samples" / "PRESENTACION_LUDOVICO_MAGNATES.mp4"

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

    print("3. Ensamblando video master final cinematográfico...")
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
        print(f"Error master: {res_m.stderr[:200]}")
    else:
        shutil.copy2(str(final_output), str(web_copy))
        print("=" * 70)
        print("💥 ¡PRESENTACIÓN CON VOZ LUDOVICO GENERADA CON ÉXITO!")
        print(f"📁 Video: {final_output}")
        print(f"🌐 Ver en navegador: http://127.0.0.1:7860/work_files/_voice_samples/PRESENTACION_LUDOVICO_MAGNATES.mp4")
        print("=" * 70)

if __name__ == "__main__":
    main()
