"""Motor de Masterización y Diseño Sonoro Cinematográfico (Sound Master Engine).

Orquesta el audio multicapa completo con estándar broadcast:
- Pista 1: Locución de Sergio (masterizada con EQ y dinámica).
- Pista 2: Foley quirúrgico sincronizado al milisegundo (cortes, transiciones, titulares).
- Pista 3: Ambiente sutil continuo (room tone / lluvia lejana).
- Pista 4: Música dinámica por bloques con compresión sidechain (-8dB ducking bajo la voz).
- Master final: Normalización EBU R128 a -14 LUFS con True Peak -1.0 dB.
"""

import os
import subprocess
from pathlib import Path
from modules.sfx_library import sfx_path

ROOT = Path(__file__).resolve().parents[2]
SFX_DIR = ROOT / "assets" / "sfx"


def build_pro_soundtrack(all_shots: list[dict],
                         voice_path: Path,
                         output_audio_path: Path,
                         total_duration: float,
                         topic_title: str = "",
                         log_callback=print) -> Path:
    """Construye la mezcla final de audio cinematográfico multicapa."""
    output_audio_path.parent.mkdir(parents=True, exist_ok=True)

    # 1. Planificar eventos de SFX
    events = []
    # NOTA: Cero braams o estruendos al inicio (t < 4.0s) para garantizar que la voz del narrador se escuche cristalina desde el segundo 0.

    last_t = -999.0
    for sh in all_shots:
        t_in = sh.get("start", 0.0)
        stype = sh.get("type", "")

        # 1. SFX explícito del plano (máxima prioridad)
        if sh.get("sfx"):
            events.append({"t": t_in + 0.05, "sfx": sh["sfx"], "gain": 0.70})

        # 2. SFX en inicios de escena (whoosh cinematográfico que acompaña al destello de película)
        elif sh.get("is_scene_start") and t_in > 5.0:
            events.append({"t": t_in + 0.02, "sfx": "whoosh", "gain": 0.55})

        # 3. SFX según el motor visual especializado
        elif stype == "slam_text":
            events.append({"t": t_in + 0.05, "sfx": "impact", "gain": 0.80})
        elif stype == "title_card":
            events.append({"t": t_in + 0.10, "sfx": "braam", "gain": 1.00})
        elif stype in ("press_collage", "newspaper_headline"):
            events.append({"t": t_in + 0.05, "sfx": "camera_flash", "gain": 0.55})
            events.append({"t": t_in + 0.20, "sfx": "paper_shuffle", "gain": 0.65})
            events.append({"t": t_in + 1.25, "sfx": "impact", "gain": 0.55}) # Golpe del sello EVIDENCE
        elif stype == "forensic_dossier":
            events.append({"t": t_in + 0.05, "sfx": "camera_flash", "gain": 0.50})
            events.append({"t": t_in + 0.20, "sfx": "paper_tear", "gain": 0.65})
        elif stype == "breaking_news_digital":
            events.append({"t": t_in + 0.05, "sfx": "glitch", "gain": 0.60})
        elif stype in ("court_archive", "court_stock"):
            events.append({"t": t_in + 0.20, "sfx": "gavel", "gain": 0.75})
        elif stype == "graphic_stat":
            events.append({"t": t_in + 0.25, "sfx": "impact", "gain": 0.70})
        elif stype in ("origin_date", "date"):
            events.append({"t": t_in + 0.10, "sfx": "typewriter", "gain": 0.65})
        elif stype in ("stutter_burst", "flux_macro"):
            events.append({"t": t_in + 0.05, "sfx": "camera_flash", "gain": 0.50})
        elif stype == "blackout_tension":
            events.append({"t": t_in + 0.05, "sfx": "sub_drop", "gain": 0.85})
        elif stype == "lesson_card":
            events.append({"t": t_in + 0.10, "sfx": "reveal", "gain": 0.70})
        elif (t_in - last_t) >= 12.0:
            # Puntuación rítmica sutil en cortes largos (whoosh cinematográfico)
            events.append({"t": t_in + 0.05, "sfx": "whoosh_soft", "gain": 0.40})

    # Filtrar densidad: mínimo 1.8s entre SFX y PROHIBIR cualquier SFX invasivo en los primeros 4.0 segundos
    events.sort(key=lambda x: x["t"])
    clean_events = []
    last_t = -999.0
    for ev in events:
        if ev["t"] < 4.0:
            continue  # Primeros 4 segundos 100% limpios para el enganche de voz
        if ev["sfx"] in ("braam", "sub_drop") or (ev["t"] - last_t) >= 1.8:
            clean_events.append(ev)
            last_t = ev["t"]

    if log_callback:
        log_callback(f"🎧 [Sound Master]: {len(clean_events)} puntos de Foley cinematográfico sincronizados (zona t=0..4s protegida para voz cristalina).")

    # 2. Archivo de ambiente continuo
    ambient_file = sfx_path("room_tone")
    if not ambient_file.exists():
        ambient_file = SFX_DIR / "ambient_room.mp3"

    # 3. Construir Banda Sonora Dinámica por Actos (MagnatesMedia Soundtrack Architecture)
    temp_ost = output_audio_path.parent / "temp_master_soundtrack.mp3"
    music_track = None
    try:
        from modules.music_director import get_soundtrack_for_documentary, compile_documentary_suite
        doc_tracks = get_soundtrack_for_documentary(
            topic_title=topic_title,
            total_duration=total_duration,
            video_id=output_audio_path.parent.name
        )
        if doc_tracks:
            music_track = compile_documentary_suite(
                doc_tracks,
                total_duration=total_duration,
                output_path=temp_ost,
                log_callback=log_callback
            )
            if log_callback:
                log_callback(f"[Sound Master] Banda sonora orquestal dinámica ({len(doc_tracks)} actos temáticos sin repetición) compilada.")
    except Exception as e_md:
        if log_callback:
            log_callback(f"[Sound Master] Advertencia Director Musical: {str(e_md)[:100]}")

    if not music_track or not Path(music_track).exists():
        # Fallback de emergencia
        lib = ROOT / "assets" / "music_library"
        fallbacks = list(lib.glob("**/*.mp3"))
        music_track = fallbacks[0] if fallbacks else None

    # 4. Ensamblar inputs para FFmpeg
    inputs = [
        "-i", str(voice_path)   # [0:a] Locución de Sergio
    ]
    cur_in_idx = 0

    has_music = bool(music_track and Path(music_track).exists())
    # Procesamiento broadcast de la voz sin agate (evita recortar sílabas suaves):
    voice_dsp = "highpass=f=80,equalizer=f=180:t=q:w=1.2:g=1.2,alimiter=limit=0.95"
    if has_music:
        filter_parts = [
            f"[0:a]{voice_dsp},asplit=2[avoice][asplit_trigger]"
        ]
    else:
        filter_parts = [
            f"[0:a]{voice_dsp}[avoice]"
        ]
    mix_sources = ["[avoice]"]

    # Agregar música cinematográfica orquestal claramente audible (0.32 base + ducking suave 2.2:1)
    if has_music:
        cur_in_idx += 1
        inputs.extend(["-stream_loop", "-1", "-i", str(music_track)])
        filter_parts.append(f"[{cur_in_idx}:a]afade=t=in:st=0:d=2.5,volume=0.32,equalizer=f=2500:t=q:w=2.0:g=-3.0[amusic_raw]")
        filter_parts.append(f"[amusic_raw][asplit_trigger]sidechaincompress=threshold=0.07:ratio=2.2:attack=30:release=450:makeup=1.15[amusic]")
        mix_sources.append("[amusic]")

    # Agregar ambiente sutil de fondo
    if ambient_file.exists():
        cur_in_idx += 1
        inputs.extend(["-stream_loop", "-1", "-i", str(ambient_file)])
        filter_parts.append(f"[{cur_in_idx}:a]volume=0.04,atrim=0:{total_duration:.2f}[aamb]")
        mix_sources.append("[aamb]")

    # Agregar SFX individuales sincronizados al milisegundo (hasta 75 eventos a lo largo de todo el video)
    sfx_labels = []
    for s_idx, ev in enumerate(clean_events[:75], start=1):
        sp = sfx_path(ev["sfx"])
        if not sp.exists():
            sp = SFX_DIR / f"{ev['sfx']}.mp3"
        if sp.exists():
            cur_in_idx += 1
            inputs.extend(["-i", str(sp)])
            delay_ms = max(0, int(ev["t"] * 1000))
            gain = ev.get("gain", 0.5)
            lbl = f"[sfx_{s_idx}]"
            filter_parts.append(f"[{cur_in_idx}:a]volume={gain:.2f},adelay={delay_ms}|{delay_ms}{lbl}")
            sfx_labels.append(lbl)

    if sfx_labels:
        n_sfx = len(sfx_labels)
        all_sfx_str = "".join(sfx_labels)
        filter_parts.append(f"{all_sfx_str}amix=inputs={n_sfx}:duration=first:dropout_transition=2:normalize=0[afoley]")
        mix_sources.append("[afoley]")

    n_final = len(mix_sources)
    all_final_str = "".join(mix_sources)
    filter_parts.append(
        f"{all_final_str}amix=inputs={n_final}:duration=first:dropout_transition=2:normalize=0,"
        f"loudnorm=I=-14:TP=-1:LRA=7[a_master]"
    )

    cmd = [
        "ffmpeg", "-y",
    ] + inputs + [
        "-filter_complex", ";".join(filter_parts),
        "-map", "[a_master]",
        "-c:a", "libmp3lame", "-b:a", "256k",
        "-t", f"{total_duration:.2f}",
        str(output_audio_path)
    ]

    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        if log_callback:
            log_callback(f"⚠️ [Sound Master]: Fallback a mezcla estéreo simple ({res.stderr[:80]})")
        if has_music:
            cmd_fallback = [
                "ffmpeg", "-y", "-i", str(voice_path), "-stream_loop", "-1", "-i", str(music_track),
                "-filter_complex", "[0:a]volume=1.0[v];[1:a]volume=0.28,afade=t=in:st=0:d=2.5[m];[v][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1[out]",
                "-map", "[out]",
                "-c:a", "libmp3lame", "-b:a", "256k", "-t", f"{total_duration:.2f}", str(output_audio_path)
            ]
        else:
            cmd_fallback = [
                "ffmpeg", "-y", "-i", str(voice_path),
                "-c:a", "libmp3lame", "-b:a", "256k", "-t", f"{total_duration:.2f}", str(output_audio_path)
            ]
        res_fb = subprocess.run(cmd_fallback, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
        if res_fb.returncode != 0 and log_callback:
            log_callback(f"❌ [Sound Master]: Fallback falló: {res_fb.stderr[:200]}")

    return output_audio_path
