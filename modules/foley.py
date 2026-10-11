# DEPRECATED: Reemplazado por sound_design.py
"""Módulo de Diseño de Sonido Cinematográfico (Foley + SFX).
Añade capas de sonido inmersivo al documental:
- Braams de sub-grave en giros dramáticos
- Whoosh de transición entre actos
- Ambiente de sala/oficina oscura como capa constante
- Reveal stings en momentos de revelación
- Clock ticks para tensión

Los SFX se mezclan con la pista de audio principal en assemble.py.
"""

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SFX_DIR = ROOT / "assets" / "sfx"

FFMPEG_BIN = r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]

# Mapeo de cues de foley a archivos SFX
SFX_MAP = {
    "braam": SFX_DIR / "braam.mp3",
    "whoosh": SFX_DIR / "whoosh.mp3",
    "reveal": SFX_DIR / "reveal_sting.mp3",
    "clock_tick": SFX_DIR / "clock_tick.mp3",
    "ambient": SFX_DIR / "ambient_room.mp3",
    # Aliases
    "paper_tear": SFX_DIR / "whoosh.mp3",
    "safe_click": SFX_DIR / "clock_tick.mp3",
    "camera_flash": SFX_DIR / "whoosh.mp3",
    "coin_drop": SFX_DIR / "clock_tick.mp3",
    "thunder": SFX_DIR / "braam.mp3",
    "heartbeat": SFX_DIR / "clock_tick.mp3",
    "rain": SFX_DIR / "ambient_room.mp3",
}


def get_sfx_path(cue_name: str) -> Path:
    """Retorna la ruta al archivo SFX para un cue dado."""
    cue = cue_name.lower().strip()
    return SFX_MAP.get(cue, SFX_DIR / "braam.mp3")


def build_foley_track(scene_timings: list[dict], total_duration: float,
                      output_path: Path) -> Path:
    """Construye una pista de foley completa con SFX posicionados en el tiempo.
    
    Args:
        scene_timings: Lista de dicts con {offset_sec, foley_cues: [str], duration}
        total_duration: Duración total del video en segundos
        output_path: Donde guardar la pista de foley final
    
    Returns:
        Path a la pista de foley MP3
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 1. Empezar con la pista de ambiente como base
    ambient_path = SFX_MAP.get("ambient")
    if not ambient_path or not ambient_path.exists():
        # Generar silencio como base
        cmd = [
            "ffmpeg", "-y", "-f", "lavfi", "-i",
            f"anullsrc=channel_layout=stereo:sample_rate=44100",
            "-t", str(total_duration),
            "-codec:a", "libmp3lame", "-b:a", "96k",
            str(output_path)
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        return output_path

    # Loop ambient to cover full duration
    ambient_looped = output_path.with_suffix(".ambient.mp3")
    cmd = [
        "ffmpeg", "-y",
        "-stream_loop", "-1", "-i", str(ambient_path),
        "-t", str(total_duration),
        "-codec:a", "libmp3lame", "-b:a", "96k",
        str(ambient_looped)
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    # 2. Añadir braams y stings en momentos clave
    # Siempre poner un braam al inicio (cold open impact)
    key_sfx_events = [
        {"offset": 0.5, "sfx": "braam"},      # Cold open
    ]
    
    # Añadir SFX basados en los scene_timings
    for st in scene_timings:
        offset = st.get("offset_sec", 0)
        cues = st.get("foley_cues", [])
        for cue in cues:
            if cue and cue.lower() in SFX_MAP:
                key_sfx_events.append({"offset": offset, "sfx": cue.lower()})

    # Añadir braam automático a ~30% y ~70% del video (transiciones de acto)
    key_sfx_events.append({"offset": total_duration * 0.30, "sfx": "reveal"})
    key_sfx_events.append({"offset": total_duration * 0.70, "sfx": "braam"})

    if not key_sfx_events:
        # Solo devolver el ambient
        ambient_looped.rename(output_path)
        return output_path

    # 3. Mezclar todos los SFX sobre el ambient
    # Construir filter_complex para mezclar SFX en los offsets correctos
    inputs = ["-i", str(ambient_looped)]
    filter_parts = []
    
    valid_events = []
    for evt in key_sfx_events:
        sfx_path = get_sfx_path(evt["sfx"])
        if sfx_path.exists():
            valid_events.append(evt)
            inputs.extend(["-i", str(sfx_path)])

    if not valid_events:
        ambient_looped.rename(output_path)
        return output_path

    # Build adelay filter for each SFX
    mix_inputs = ["[0:a]"]  # ambient is input 0
    for i, evt in enumerate(valid_events):
        input_idx = i + 1
        delay_ms = int(evt["offset"] * 1000)
        filter_parts.append(
            f"[{input_idx}:a]adelay={delay_ms}|{delay_ms},volume=0.7[sfx{i}]"
        )
        mix_inputs.append(f"[sfx{i}]")

    # Mix all together
    n_inputs = len(mix_inputs)
    mix_str = "".join(mix_inputs)
    filter_parts.append(f"{mix_str}amix=inputs={n_inputs}:duration=first:dropout_transition=2[out]")
    
    filter_complex = ";".join(filter_parts)

    cmd = ["ffmpeg", "-y"] + inputs + [
        "-filter_complex", filter_complex,
        "-map", "[out]",
        "-codec:a", "libmp3lame", "-b:a", "192k",
        "-t", str(total_duration),
        str(output_path)
    ]
    
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        print(f"[foley] WARN: FFmpeg foley mix failed: {res.stderr[:200]}")
        # Fallback: just use ambient
        if ambient_looped.exists():
            import shutil
            shutil.copy2(str(ambient_looped), str(output_path))

    # Cleanup temp
    try:
        ambient_looped.unlink(missing_ok=True)
    except Exception:
        pass

    print(f"[foley] Pista de foley generada con {len(valid_events)} SFX events")
    return output_path
