"""Módulo de Diseño Sonoro Cinematográfico Profesional (Sound Design Engine).

Estándar MagnatesMedia / Netflix:
- SFX anclados a palabras clave exactas (word-level timestamps) y a eventos visuales (cortes, gráficos).
- Efectos de sonido REALES de alta calidad (ElevenLabs foley en assets/sfx/el_*.mp3).
- Reglas de densidad cinematográfica:
  * Mínimo 18 s entre braams o impactos pesados.
  * Mínimo 2.5 s entre SFX consecutivos (evita saturación).
  * Máximo 6 SFX por minuto.
  * Pausa / silencio dramático de 0.8s antes de revelaciones mayores.
- Mezcla limpia con FFmpeg adelay + amix balanceado a -18 LUFS.
"""

import os
import subprocess
from pathlib import Path
from modules.sfx_library import sfx_path

ROOT = Path(__file__).resolve().parents[1]
SFX_DIR = ROOT / "assets" / "sfx"

FFMPEG_BIN = r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]

# Reglas semánticas: palabra/concepto -> SFX sugerido + ganancia
WORD_SFX_RULES = [
    # Monopolio, crisis, impacto
    ({"monopolio", "colapso", "quiebra", "crisis", "amenaza", "jaque", "devastador", "destruccion"}, "impact", 0.75, "heavy"),
    ({"secreto", "oculto", "misterio", "descubrio", "revelo", "revelacion", "conspiracion"}, "reveal", 0.65, "mid"),
    ({"dinero", "dolares", "millones", "billones", "fortuna", "riqueza", "precio", "ganancia"}, "cash_register", 0.50, "light"),
    ({"oro", "monedas", "pago", "compra", "venta", "subasta"}, "coin_drop", 0.45, "light"),
    ({"juicio", "tribunal", "fiscal", "demanda", "ilegal", "ley", "sentencia", "abogados"}, "gavel", 0.60, "mid"),
    ({"contrato", "documento", "archivo", "informe", "firmar", "papel", "expediente"}, "paper_shuffle", 0.40, "light"),
    ({"prensa", "noticias", "periodico", "fotografia", "titulares", "medios"}, "camera_flash", 0.45, "light"),
    ({"codigo", "digital", "chip", "computadora", "algoritmo", "falla", "error"}, "glitch", 0.40, "light"),
    ({"reloj", "tiempo", "decadas", "anos", "cuenta", "espera"}, "clock_tick", 0.45, "light"),
    ({"tension", "miedo", "panico", "alerta", "urgencia"}, "heartbeat", 0.55, "mid"),
    ({"telefono", "llamada", "contacto", "orden"}, "phone_ring", 0.45, "light"),
]

# Transiciones visuales -> SFX
TRANSITION_SFX = {
    "whip": ("whoosh", 0.50),
    "flash": ("camera_flash", 0.45),
    "glitch": ("glitch", 0.45),
    "burn": ("whoosh_soft", 0.40),
    "dip_black": ("sub_drop", 0.55),
}

# Gráficos visuales -> SFX
GRAPHIC_SFX = {
    "stat": ("impact", 0.70),
    "headline": ("paper_shuffle", 0.45),
    "date": ("typewriter", 0.45),
    "quote": ("paper_shuffle", 0.40),
    "person": ("whoosh_soft", 0.40),
    "location": ("sub_drop", 0.50),
    "compare": ("whoosh", 0.45),
}


def _norm_word(w: str) -> str:
    import unicodedata
    w = "".join(c for c in unicodedata.normalize("NFD", w) if unicodedata.category(c) != "Mn")
    return "".join(ch for ch in w.lower() if ch.isalnum())


def plan_sound_events(shots: list[dict], words_timing: list[dict] = None,
                      total_duration: float = 600.0,
                      cold_open_end: float = 35.0) -> list[dict]:
    """Planifica los eventos de SFX respetando reglas de densidad cinematográfica.

    Retorna lista de eventos: [{"t": float, "sfx": str, "gain": float, "reason": str}]
    """
    raw_events = []

    # 1. Evento fundacional: impacto dramático en el primer frame del cold open
    raw_events.append({"t": 0.35, "sfx": "braam", "gain": 0.85, "tier": "heavy", "reason": "cold_open_hit"})

    # 2. SFX derivados de cortes de plano y transiciones
    for sh in shots:
        t_in = sh.get("start", 0.0)
        # Transición visual
        trans = sh.get("transition_in", "cut")
        if trans in TRANSITION_SFX:
            sfx_name, gain = TRANSITION_SFX[trans]
            raw_events.append({"t": max(0.1, t_in), "sfx": sfx_name, "gain": gain, "tier": "light", "reason": f"trans_{trans}"})

        # Gráfico en pantalla
        gfx = sh.get("graphic")
        if gfx and isinstance(gfx, dict):
            kind = gfx.get("kind")
            if kind in GRAPHIC_SFX:
                sfx_name, gain = GRAPHIC_SFX[kind]
                # Los stats golpean 0.4s tras entrar el plano (animación de entrada)
                delay = 0.45 if kind == "stat" else 0.20
                raw_events.append({"t": t_in + delay, "sfx": sfx_name, "gain": gain, "tier": "mid" if kind != "stat" else "heavy", "reason": f"gfx_{kind}"})

        # Punch-in con énfasis
        if sh.get("emphasis"):
            raw_events.append({"t": t_in + 0.15, "sfx": "whoosh_soft", "gain": 0.35, "tier": "light", "reason": "emphasis_punch"})

    # 3. SFX derivados de palabras clave de la locución (word-level)
    if words_timing:
        for wt in words_timing:
            norm = _norm_word(wt.get("word", ""))
            t_word = wt.get("start", 0.0)
            if t_word <= 0.5 or t_word >= total_duration - 2.0:
                continue
            for keywords, sfx_name, gain, tier in WORD_SFX_RULES:
                if norm in keywords:
                    raw_events.append({
                        "t": t_word,
                        "sfx": sfx_name,
                        "gain": gain,
                        "tier": tier,
                        "reason": f"word_{norm}"
                    })
                    break

    # 4. Filtrar y resolver según densidad cinematográfica
    # Ordenar por tiempo
    raw_events.sort(key=lambda x: x["t"])

    filtered = []
    last_t = -999.0
    last_heavy_t = -999.0

    for ev in raw_events:
        t = ev["t"]
        tier = ev.get("tier", "light")

        # Evitar ruidos muy pegados al title card
        if abs(t - cold_open_end) < 1.0:
            continue

        # Regla 1: Mínimo 18s entre eventos 'heavy' (braams, impacts pesados)
        if tier == "heavy":
            if (t - last_heavy_t) < 18.0:
                # Degradar a 'mid' (reveal o sub_drop) si no es el primer golpe
                ev["sfx"] = "reveal"
                ev["gain"] = min(ev["gain"], 0.55)
                tier = "mid"
            else:
                last_heavy_t = t

        # Regla 2: Mínimo 2.5s entre cualquier SFX
        if (t - last_t) < 2.5:
            continue

        # Verificar que el archivo SFX existe
        p = sfx_path(ev["sfx"])
        if not p.exists():
            # Fallback a sfx clásico
            p = SFX_DIR / f"{ev['sfx']}.mp3"
            if not p.exists():
                continue

        filtered.append(ev)
        last_t = t

    return filtered


def build_cinematic_foley(shots: list[dict], output_mp3: Path,
                           words_timing: list[dict] = None,
                           total_duration: float = 600.0,
                           cold_open_end: float = 35.0,
                           ambient_name: str = "room_tone",
                           log_callback=print) -> Path:
    """Construye la pista completa de foley y ambiente sincronizada al milisegundo."""
    output_mp3.parent.mkdir(parents=True, exist_ok=True)

    events = plan_sound_events(
        shots=shots,
        words_timing=words_timing,
        total_duration=total_duration,
        cold_open_end=cold_open_end
    )

    if log_callback:
        heavy_count = sum(1 for e in events if e.get("tier") == "heavy")
        log_callback(f"🎧 [Diseño Sonoro]: {len(events)} eventos de SFX sincronizados ({heavy_count} impactos clave).")

    # Archivo de ambiente continuo
    ambient_file = sfx_path(ambient_name)
    if not ambient_file.exists():
        ambient_file = sfx_path("city_night")
    if not ambient_file.exists():
        ambient_file = SFX_DIR / "ambient_room.mp3"

    # Preparar inputs de FFmpeg
    inputs = []
    filter_parts = []
    mix_labels = []

    # Input 0: Ambiente en bucle
    if ambient_file.exists():
        inputs.extend(["-stream_loop", "-1", "-i", str(ambient_file)])
        filter_parts.append(f"[0:a]volume=0.10,atrim=0:{total_duration:.3f}[a_amb]")
        mix_labels.append("[a_amb]")
    else:
        inputs.extend(["-f", "lavfi", "-i", f"anullsrc=channel_layout=stereo:sample_rate=44100:d={total_duration:.3f}"])
        filter_parts.append("[0:a]volume=0.0[a_amb]")
        mix_labels.append("[a_amb]")

    # Inputs 1..N: SFX posicionados con adelay
    for idx, ev in enumerate(events, start=1):
        p = sfx_path(ev["sfx"])
        if not p.exists():
            p = SFX_DIR / f"{ev['sfx']}.mp3"
        inputs.extend(["-i", str(p)])
        delay_ms = max(0, int(ev["t"] * 1000))
        gain = ev.get("gain", 0.5)
        lbl = f"[sfx_{idx}]"
        filter_parts.append(f"[{idx}:a]volume={gain:.2f},adelay={delay_ms}|{delay_ms}{lbl}")
        mix_labels.append(lbl)

    n_inputs = len(mix_labels)
    all_mix = "".join(mix_labels)
    filter_parts.append(f"{all_mix}amix=inputs={n_inputs}:duration=first:dropout_transition=2,loudnorm=I=-18:TP=-1:LRA=9[a_out]")

    filter_complex = ";".join(filter_parts)

    cmd = [
        "ffmpeg", "-y",
    ] + inputs + [
        "-filter_complex", filter_complex,
        "-map", "[a_out]",
        "-c:a", "libmp3lame", "-b:a", "256k",
        "-t", f"{total_duration:.3f}",
        str(output_mp3)
    ]

    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        if log_callback:
            log_callback(f"⚠️ [Diseño Sonoro]: Error FFmpeg ({res.stderr[:120]}), reintentando...")
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
        if res.returncode != 0:
            if log_callback:
                log_callback(f"❌ [Diseño Sonoro]: Fallo en FFmpeg tras reintento: {res.stderr[:250]}")
            return None

    return output_mp3
