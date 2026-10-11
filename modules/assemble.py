"""Módulo de Montaje y Masterización Cinemática en FFmpeg.
Aplica el estándar visual y sonoro estilo Netflix:
- Crossfade entre escenas (0.4s de fundido cruzado, no corte duro).
- Letterbox anamórfico 2.39:1 + grano de película 35mm + color noir.
- Subtítulos quemados en pantalla (SRT → ASS con estilo cinematográfico).
- Foley inteligente: asigna SFX REALES (ElevenLabs) a cada escena según su foley_cues.
- Text overlays: cifras, nombres y fechas animados en pantalla.
- Mezcla de audio con Sidechain Ducking y normalización broadcast a −14 LUFS.
- Outro oficial de marca al final.
"""

import subprocess
import os
import json
import unicodedata
from pathlib import Path
from modules.outro import generate_outro_clip

FFMPEG_BIN = os.getenv("FFMPEG_BIN", r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin")
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]

ROOT = Path(__file__).resolve().parents[1]
MUSIC_DIR = ROOT / "assets" / "music_library"
SFX_DIR = ROOT / "assets" / "sfx"
FONTS_DIR = ROOT / "assets" / "fonts"


# -------------------------------------------------------------------
# Utilidades de audio
# -------------------------------------------------------------------

def get_audio_duration(audio_path: Path) -> float:
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
           "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return float(res.stdout.strip())
    except Exception:
        return 600.0


def get_music_track(act: int = 1, topic_title: str = None, log_callback=None) -> Path:
    """Obtiene la pista musical inteligente adaptada al tema con rotación sin repetición."""
    if topic_title:
        try:
            from modules.music_director import detect_topic_primary_mood, select_best_track
            mood = detect_topic_primary_mood(topic_title)
            track = select_best_track(mood)
            if track and track.exists():
                return track
        except Exception as e:
            print(f"[assemble] Music director error: {str(e)[:100]}")
    if MUSIC_DIR.exists():
        mp3s = list(MUSIC_DIR.glob("**/*.mp3"))
        if mp3s:
            for m in mp3s:
                if any(k in m.name.lower() for k in ("tension", "climax", "misterio")):
                    return m
            return mp3s[0]
    return None


# -------------------------------------------------------------------
# Foley: construir la pista de efectos de sonido por escena
# -------------------------------------------------------------------

_SFX_ALIAS = {
    "braam": "braam", "impact": "impact", "sub_drop": "sub_drop", "sub-bass": "braam",
    "riser": "riser", "whoosh": "whoosh", "reveal": "reveal", "paper_tear": "paper_tear",
    "paper": "paper_shuffle", "camera_flash": "camera_flash", "camera": "camera_flash",
    "typewriter": "typewriter", "heartbeat": "heartbeat", "clock_tick": "clock_tick",
    "clock": "clock_tick", "safe_click": "safe_click", "coin": "coin_drop",
    "coin_drop": "coin_drop", "cash": "cash_register", "thunder": "thunder",
    "glitch": "glitch", "gavel": "gavel", "phone": "phone_ring", "phone_ring": "phone_ring",
    "rain": "rain_bed", "room": "room_tone", "city": "city_night",
    "golpe": "impact", "papel": "paper_tear", "reloj": "clock_tick", "lluvia": "rain_bed",
    "moneda": "coin_drop", "trueno": "thunder", "latido": "heartbeat", "flash": "camera_flash",
    "silencio": None, "silence": None,
}


def _resolve_sfx(name: str) -> Path | None:
    """Resuelve un nombre de SFX a un archivo real (ElevenLabs primero, FFmpeg sintético como respaldo)."""
    key = _SFX_ALIAS.get(name.lower().strip(), name.lower().strip())
    if key is None:
        return None
    el_path = SFX_DIR / f"el_{key}.mp3"
    if el_path.exists() and el_path.stat().st_size > 2000:
        return el_path
    syn_path = SFX_DIR / f"{key}.mp3"
    if syn_path.exists() and syn_path.stat().st_size > 500:
        return syn_path
    return None


def build_foley_track(scenes: list[dict], total_duration: float, output_path: Path,
                      starts: list[float] = None, cold_open: int = 0,
                      title_start: float = None, slam_impact: float = 0.55) -> Path | None:
    """Construye la pista de SFX con cada efecto en su instante exacto.

    `starts` = inicio real de cada escena en el video final (de timeline.py).
    Si no se da, se reparte uniforme (comportamiento antiguo).
    """
    if not scenes:
        return None
    if not starts:
        dps = total_duration / len(scenes)
        starts = [i * dps for i in range(len(scenes))]
    entries = []  # [(offset_sec, sfx_path, volumen)]
    for i, sc in enumerate(scenes):
        if i >= len(starts):
            break
        cues = sc.get("foley_cues", [])
        if isinstance(cues, str):
            cues = [c.strip() for c in cues.split(",") if c.strip()]
        # A lo sumo 1 efecto sutil por escena que tenga justificación narrativa
        if cues:
            cue = cues[0]
            if cue.lower() not in ("whoosh", "none", "null"):
                p = _resolve_sfx(cue)
                if p:
                    entries.append((starts[i] + 0.4, p, 0.30))

    braam = _resolve_sfx("braam")
    whoosh = _resolve_sfx("whoosh")
    riser = _resolve_sfx("riser")
    impact = _resolve_sfx("impact")
    # Cold open: sin braam en t=0 para que la primera frase del locutor sea 100% inteligible
    for i in range(min(cold_open, len(starts))):
        if i > 0 and whoosh:
            entries.append((max(0.0, starts[i] - 0.20), whoosh, 0.22))
        txt = scenes[i].get("text_overlay")
        if impact and txt and str(txt).lower() not in ("null", "none"):
            entries.append((starts[i] + slam_impact, impact, 0.45))
    # Title card: riser antes + impacto en el título
    if title_start is not None:
        if riser:
            entries.append((max(0.0, title_start - 2.0), riser, 0.35))
        if braam:
            entries.append((title_start + 0.2, braam, 0.60))
    # Clímax (~70%)
    if braam:
        entries.append((total_duration * 0.70, braam, 0.45))

    entries = sorted(entries, key=lambda e: e[0])[:16]
    if not entries:
        return None
    output_path.parent.mkdir(parents=True, exist_ok=True)
    inputs, filter_parts = [], []
    for idx, (offset, sfx, vol) in enumerate(entries):
        inputs.extend(["-i", str(sfx)])
        ms = int(offset * 1000)
        filter_parts.append(f"[{idx}:a]volume={vol},adelay={ms}|{ms},apad=whole_dur={total_duration}[s{idx}]")
    n = len(entries)
    mix_inputs = "".join(f"[s{i}]" for i in range(n))
    # normalize=0 evita que amix baje el volumen de cada efecto al dividir entre n entradas
    filter_parts.append(f"{mix_inputs}amix=inputs={n}:duration=first:dropout_transition=0:normalize=0,"
                        f"alimiter=limit=0.9[fout]")
    cmd = ["ffmpeg", "-y"] + inputs + [
        "-filter_complex", ";".join(filter_parts),
        "-map", "[fout]", "-t", f"{total_duration:.3f}", "-codec:a", "libmp3lame", "-b:a", "256k",
        str(output_path)
    ]
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        print(f"[assemble] Foley build error: {res.stderr[-300:]}")
        return None
    return output_path


# -------------------------------------------------------------------
# Text Overlays con FFmpeg drawtext
# -------------------------------------------------------------------

def _build_overlay_filter(scenes: list[dict], total_duration: float,
                          starts: list[float] = None, durations: list[float] = None,
                          skip_first: int = 0) -> str:
    """Etiquetas doradas arriba a la izquierda (nombre, fecha, lugar, cifra).
    Las escenas del cold open (`skip_first`) se omiten porque llevan el text slam gigante."""
    if not starts:
        dps = total_duration / max(1, len(scenes))
        starts = [i * dps for i in range(len(scenes))]
        durations = [dps] * len(scenes)
    font_file = FONTS_DIR / "BebasNeue.ttf"
    if not font_file.exists():
        font_file = FONTS_DIR / "Montserrat.ttf"
    font_escaped = str(font_file.resolve()).replace("\\", "/").replace(":", "\\:")
    parts = []
    for i, sc in enumerate(scenes):
        if i < skip_first or i >= len(starts):
            continue
        txt = sc.get("text_overlay")
        if not txt or str(txt).lower() in ("null", "none"):
            continue
        clean_no_accents = "".join(c for c in unicodedata.normalize("NFD", str(txt)) if unicodedata.category(c) != "Mn")
        txt_clean = clean_no_accents.upper().replace("\\", "").replace("'", "").replace(":", "\\:").replace("%", "\\%").replace(",", "\\,")
        ts = starts[i] + 0.6
        te = ts + min(6.0, max(2.5, durations[i] - 1.2))
        en = f"enable='between(t,{ts:.2f},{te:.2f})'"
        parts.append(f"drawbox=x=iw*0.065:y=ih*0.135:w=6:h=58:color=0xD4A017@0.95:t=fill:{en}")
        parts.append(
            f"drawtext=fontfile='{font_escaped}':text='{txt_clean}':"
            f"fontsize=58:fontcolor=0xF2E6C8:shadowcolor=black@0.8:shadowx=3:shadowy=3:"
            f"x=w*0.065+22:y=h*0.135:{en}"
        )
    return ",".join(parts) if parts else ""


# -------------------------------------------------------------------
# Montaje principal
# -------------------------------------------------------------------

def assemble_documentary(clip_paths: list[Path],
                         voice_path: Path,
                         output_video_path: Path,
                         lang: str = "es",
                         subtitles_srt: Path = None,
                         scenes: list[dict] = None,
                         topic_title: str = None,
                         log_callback=None) -> Path:
    """Ensambla el video completo con etalonaje cinematográfico y audio masterizado.

    Novedades:
    - Crossfade entre clips (0.4s fade in/out en cada uno).
    - Subtítulos quemados (busca SUBTITULOS_ES.srt, subtitles_es.srt, etc.).
    - Foley inteligente: SFX reales posicionados por escena.
    - Text overlays: cifras/nombres en pantalla.
    """
    work_dir = output_video_path.parent
    work_dir.mkdir(parents=True, exist_ok=True)

    # --- PASO -1: Línea de tiempo maestra (generada en animate.py) ---
    from modules.timeline import (load_timeline, find_pause_near, insert_silence,
                                  shift_srt, scene_starts, audio_duration)
    clips_root = clip_paths[0].parent.parent if clip_paths else work_dir
    tl = load_timeline(clips_root)
    COLD_OPEN_SCENES = tl["cold_open_scenes"] if tl else 4
    title_sec = tl["title_sec"] if tl and tl.get("title_at") is not None else 0.0

    # --- PASO 0: Text slam en el cold open + flash cuts / crossfade ---
    from modules.motion_graphics import apply_text_slam, render_title_card
    fade_clips = []
    for i, clip in enumerate(clip_paths):
        faded = work_dir / f"faded_{i:03d}.mp4"
        if faded.exists() and faded.stat().st_size > 1000:
            fade_clips.append(faded)
            continue
        src = clip
        if i < COLD_OPEN_SCENES and scenes and i < len(scenes):
            txt = scenes[i].get("text_overlay")
            if txt and str(txt).lower() not in ("null", "none"):
                slam_path = work_dir / f"slam_{i:03d}.mp4"
                if slam_path.exists() and slam_path.stat().st_size > 50000:
                    src = slam_path
                else:
                    if log_callback and i == 0:
                        log_callback("[SLAM] Motion graphics: estampando cifras impactantes en el cold open...")
                    slam = apply_text_slam(clip, slam_path, str(txt))
                    if slam:
                        src = slam
        clip_dur = audio_duration(src) or 5.0
        if i < COLD_OPEN_SCENES:
            fade_d = 0.15
            vf = (f"fade=t=in:st=0:d={fade_d}:color=white,"
                  f"fade=t=out:st={max(0.0, clip_dur - fade_d)}:d={fade_d}")
        else:
            fade_d = 0.4
            vf = f"fade=t=in:st=0:d={fade_d},fade=t=out:st={max(0.0, clip_dur - fade_d)}:d={fade_d}"
        subprocess.run(["ffmpeg", "-y", "-i", str(src), "-vf", vf, "-r", "24",
                        "-c:v", "libx264", "-preset", "faster", "-crf", "20", "-pix_fmt", "yuv420p",
                        "-an", str(faded)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        fade_clips.append(faded)

    # --- PASO 0.5: TITLE CARD dorado animado (motion_graphics) ---
    title_card_clip = None
    if title_sec > 0:
        if log_callback:
            log_callback("[TITLE CARD] Motion graphics: renderizando TITLE CARD dorado animado...")
        bg_img = clips_root / "images" / f"scene_{COLD_OPEN_SCENES + 1:03d}.jpg"
        brand = "MONOPOLIO CERO" if lang == "es" else "MONOPOLY ZERO"
        title_card_clip = render_title_card(topic_title or brand, work_dir / "title_card.mp4",
                                            duration=title_sec, brand=brand,
                                            bg_image=bg_img if bg_img.exists() else None)
        if not title_card_clip:
            title_sec = 0.0

    # --- PASO 1: Lista de concatenación (title card tras el cold open) ---
    concat_txt = work_dir / "concat_list.txt"
    with open(concat_txt, "w", encoding="utf-8") as f:
        for idx, clip in enumerate(fade_clips):
            f.write(f"file '{clip.resolve().as_posix()}'\n")
            if title_card_clip and idx == COLD_OPEN_SCENES - 1:
                f.write(f"file '{title_card_clip.resolve().as_posix()}'\n")

    # --- PASO 1.5: Sincronizar la voz de ESTE idioma con el video ---
    # El video está construido sobre la voz principal (ES). Para cada idioma:
    #   - se busca una pausa real cerca del final del cold open y se inserta el silencio del title card;
    #   - si la voz dura distinto (EN), se re-temporiza el video en 2 tramos (cold open / historia).
    raw_dur = get_audio_duration(voice_path)
    vpre = ""          # prefijo de filtro de video (retiming)
    starts = None
    durs_lang = None
    title_start = None
    if tl and title_sec > 0:
        T, ta = tl["voice_total"], tl["title_at"]
        is_primary = abs(raw_dur - T) < 0.6
        pause = ta if is_primary else find_pause_near(voice_path, ta * raw_dur / max(1.0, T))
        padded = insert_silence(voice_path, pause, title_sec, work_dir / f"voice_{lang}_padded.mp3")
        if padded != voice_path:
            voice_path = padded
        k1 = pause / max(0.1, ta)
        k2 = (raw_dur - pause) / max(0.1, T - ta)
        if not is_primary:
            v_title_end = ta + title_sec
            vpre = (f"[0:v]split=3[va][vb][vc];"
                    f"[va]trim=0:{ta:.3f},setpts=(PTS-STARTPTS)*{k1:.5f}[v1];"
                    f"[vb]trim={ta:.3f}:{v_title_end:.3f},setpts=PTS-STARTPTS[v2];"
                    f"[vc]trim=start={v_title_end:.3f},setpts=(PTS-STARTPTS)*{k2:.5f}[v3];"
                    f"[v1][v2][v3]concat=n=3:v=1:a=0,fps=24[vsync];")
        n_c = tl["cold_open_scenes"]
        durs_lang = [d * k1 for d in tl["durations"][:n_c]] + [d * k2 for d in tl["durations"][n_c:]]
        tl_lang = dict(tl, durations=durs_lang, title_at=pause)
        starts = scene_starts(tl_lang)
        title_start = pause
        raw_dur = raw_dur + title_sec
        # Subtítulos: desplazar los que caen después del title card
        if subtitles_srt and Path(subtitles_srt).exists():
            subtitles_srt = shift_srt(Path(subtitles_srt), pause, title_sec,
                                      work_dir / f"SUBTITULOS_{lang.upper()}_sync.srt")

    # --- PASO 2: Construir cadena de filtros de video ---
    vf_chain = (
        "eq=contrast=1.15:brightness=-0.03:saturation=0.85,"
        "curves=preset=darker,"
        "noise=alls=5:allf=t+u,"
        "drawbox=y=0:h=ih*0.1:color=black:t=fill,"
        "drawbox=y=ih*0.9:h=ih*0.1:color=black:t=fill"
    )

    # Subtítulos: solo los del idioma correcto (no quemar subtítulos ES en el video EN)
    srt_path = subtitles_srt
    if not srt_path or not Path(srt_path).exists():
        srt_path = None
        for c in [work_dir / f"SUBTITULOS_{lang.upper()}.srt", work_dir.parent / f"SUBTITULOS_{lang.upper()}.srt"]:
            if c.exists():
                srt_path = c
                break

    if srt_path and Path(srt_path).exists():
        srt_escaped = str(Path(srt_path).resolve()).replace("\\", "/").replace(":", "\\:")
        fonts_escaped = str(FONTS_DIR.resolve()).replace("\\", "/").replace(":", "\\:")
        # FontSize/MarginV en unidades ASS (PlayResY=288): 13 ≈ 49 px y 18 ≈ 68 px a 1080p
        # → el texto queda dentro de la franja negra inferior, sin tapar la imagen.
        vf_chain += (
            f",subtitles='{srt_escaped}':fontsdir='{fonts_escaped}':force_style='"
            "FontName=Montserrat,FontSize=13,PrimaryColour=&H00F2F2F2,"
            "OutlineColour=&H00000000,BackColour=&H00000000,"
            "Outline=1,Shadow=0,MarginV=12,Bold=1,Spacing=0.3'"
        )
        print(f"[assemble] Subtítulos: {Path(srt_path).name}")
    else:
        print(f"[assemble] Sin subtítulos para [{lang.upper()}].")

    # Text overlays (nombres, cifras, fechas) — el cold open ya lleva el slam
    if scenes:
        overlay_filter = _build_overlay_filter(scenes, raw_dur, starts=starts, durations=durs_lang,
                                               skip_first=COLD_OPEN_SCENES if tl else 0)
        if overlay_filter:
            vf_chain += "," + overlay_filter

    # --- PASO 3: Construir pista de foley ---
    foley_path = None
    if scenes:
        foley_path = build_foley_track(scenes, raw_dur, work_dir / "foley_track.mp3",
                                       starts=starts, cold_open=COLD_OPEN_SCENES if tl else 0,
                                       title_start=title_start)

    # Ambient real (ElevenLabs room_tone o city_night)
    ambient = _resolve_sfx("room_tone") or _resolve_sfx("city_night")

    # --- PASO 4: Obtener música ---
    music_track = get_music_track(act=1, topic_title=topic_title, log_callback=log_callback)

    # --- PASO 5: Master FFmpeg (video + audio) ---
    # La lista de concatenación entra directa al master (sin re-codificación intermedia).
    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-i", str(voice_path)]
    input_idx = 2

    if ambient:
        cmd.extend(["-stream_loop", "-1", "-i", str(ambient)])
        amb_idx = input_idx; input_idx += 1
    else:
        amb_idx = None

    if foley_path and foley_path.exists():
        cmd.extend(["-i", str(foley_path)])
        foley_idx = input_idx; input_idx += 1
    else:
        foley_idx = None

    if music_track:
        cmd.extend(["-stream_loop", "-1", "-i", str(music_track)])
        music_idx = input_idx; input_idx += 1
    else:
        music_idx = None

    # Construir filtro de mezcla de audio
    audio_parts = []
    mix_labels = []

    # Voz (siempre input 1): si hay música, dividirla para ducking sidechain sin error de enlace
    if music_idx is not None:
        audio_parts.append("[1:a]asplit=2[avoice_in][asc_trigger]")
        audio_parts.append("[avoice_in]volume=1.0[avoice]")
    else:
        audio_parts.append("[1:a]volume=1.0[avoice]")
    mix_labels.append("[avoice]")

    if amb_idx is not None:
        audio_parts.append(f"[{amb_idx}:a]volume=0.12[aamb]")
        mix_labels.append("[aamb]")

    if foley_idx is not None:
        audio_parts.append(f"[{foley_idx}:a]volume=0.55[afoley]")
        mix_labels.append("[afoley]")

    if music_idx is not None:
        audio_parts.append(f"[{music_idx}:a]volume=0.30[amusic_raw]")
        audio_parts.append(f"[amusic_raw][asc_trigger]sidechaincompress=threshold=0.03:ratio=8:attack=80:release=700[amusic]")
        mix_labels.append("[amusic]")

    n_mix = len(mix_labels)
    mix_str = "".join(mix_labels)
    audio_parts.append(f"{mix_str}amix=inputs={n_mix}:duration=first:dropout_transition=2,loudnorm=I=-14:TP=-1:LRA=7[aout]")

    if vpre:
        filter_complex = f"{vpre}[vsync]{vf_chain}[vmain];" + ";".join(audio_parts)
    else:
        filter_complex = f"[0:v]{vf_chain}[vmain];" + ";".join(audio_parts)

    cmd.extend(["-filter_complex", filter_complex, "-map", "[vmain]", "-map", "[aout]"])

    temp_main = work_dir / "temp_main_with_audio.mp4"
    cmd.extend([
        "-c:v", "libx264", "-preset", "faster", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "256k",
        "-t", f"{raw_dur + 0.5:.2f}",
        str(temp_main)
    ])
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        print(f"[assemble] WARN master (tail): {res.stderr[-1500:]}")

    # --- PASO 6: Pegar outro al final ---
    outro_path = generate_outro_clip(lang=lang)
    final_concat_txt = work_dir / "final_concat.txt"
    with open(final_concat_txt, "w", encoding="utf-8") as f:
        f.write(f"file '{temp_main.resolve().as_posix()}'\n")
        f.write(f"file '{outro_path.resolve().as_posix()}'\n")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(final_concat_txt),
                    "-c", "copy", str(output_video_path)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")

    # Mantener clips en caché para acelerar re-ensamblajes futuros
    return output_video_path
