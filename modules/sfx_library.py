"""Biblioteca de Efectos de Sonido Cinematográficos REALES (ElevenLabs Sound Effects).

Genera una sola vez (cacheado en assets/sfx/el_*.mp3) un set de foley profesional:
braams, whooshes, risers, papel, flashes de cámara, máquina de escribir, latidos,
reloj, caja fuerte, monedas, trueno, lluvia y room tone.

Si ElevenLabs no está disponible, foley.py usa los SFX sintéticos de respaldo.
"""

import os
import sys
import time
import requests
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
SFX_DIR = ROOT / "assets" / "sfx"
load_dotenv(ROOT / "config" / ".env")

# nombre -> (prompt para ElevenLabs, duración en segundos)
SFX_SPECS = {
    "braam":        ("Massive deep cinematic braam, movie trailer impact, dark brass and sub bass, long tail", 4.0),
    "impact":       ("Heavy cinematic hit impact, punchy low boom with reverb tail, documentary sting", 2.5),
    "sub_drop":     ("Deep sub bass drop, cinematic downer, rumbling low frequency", 3.0),
    "riser":        ("Dark tension riser, reversed reverb swell building up, cinematic suspense", 4.0),
    "whoosh":       ("Fast cinematic whoosh transition, airy swoosh passing by", 1.2),
    "whoosh_soft":  ("Soft subtle air whoosh transition, gentle and smooth", 1.0),
    "reveal":       ("Mysterious cinematic reveal sting, shimmering dark piano hit with reverb", 3.0),
    "paper_tear":   ("Old paper document being torn slowly, close up foley", 1.5),
    "paper_shuffle":("Shuffling stack of paper documents on a desk, foley", 1.5),
    "camera_flash": ("Vintage press camera flash and shutter click, paparazzi", 1.2),
    "typewriter":   ("Old typewriter typing quickly with carriage bell, close foley", 2.5),
    "heartbeat":    ("Slow tense heartbeat thumping, low and muffled, suspense", 4.0),
    "clock_tick":   ("Loud mechanical clock ticking in a silent room, tension", 4.0),
    "safe_click":   ("Heavy bank vault safe dial clicking and lock opening, metallic", 2.0),
    "coin_drop":    ("Gold coins dropping and clinking on a wooden table", 1.5),
    "cash_register":("Old mechanical cash register ching", 1.5),
    "thunder":      ("Distant rolling thunder over a city at night", 5.0),
    "glitch":       ("Digital glitch data corruption burst, electronic", 1.2),
    "gavel":        ("Judge gavel hitting the sound block in a courtroom, reverb", 1.5),
    "phone_ring":   ("Old landline telephone ringing in an empty office", 2.5),
    "rain_bed":     ("Steady rain falling on a window at night, calm ambience, seamless", 20.0),
    "room_tone":    ("Quiet dark office room tone, faint air conditioning hum, ambience", 20.0),
    "city_night":   ("Distant city traffic at night ambience, faint sirens far away", 20.0),
}


def sfx_path(name: str) -> Path:
    return SFX_DIR / f"el_{name}.mp3"


def generate_sfx(name: str, force: bool = False) -> Path | None:
    """Genera un SFX con ElevenLabs (cacheado)."""
    out = sfx_path(name)
    if out.exists() and out.stat().st_size > 2000 and not force:
        return out
    api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not api_key or name not in SFX_SPECS:
        return None
    prompt, dur = SFX_SPECS[name]
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        try:
            r = requests.post(
                "https://api.elevenlabs.io/v1/sound-generation",
                headers={"xi-api-key": api_key},
                json={"text": prompt, "duration_seconds": dur, "prompt_influence": 0.5},
                timeout=120,
            )
            if r.status_code == 200 and len(r.content) > 2000:
                out.write_bytes(r.content)
                return out
            if r.status_code in (401, 403):
                print(f"[sfx] Sin permiso para sound-generation: {r.text[:120]}")
                return None
            print(f"[sfx] {name}: HTTP {r.status_code} {r.text[:120]}")
        except Exception as e:
            print(f"[sfx] {name}: {str(e)[:120]}")
        time.sleep(3 + attempt * 3)
    return None


def ensure_sfx_library(log_callback=None) -> dict:
    """Asegura que toda la biblioteca exista. Retorna {nombre: Path}."""
    result = {}
    missing = [n for n in SFX_SPECS if not (sfx_path(n).exists() and sfx_path(n).stat().st_size > 2000)]
    if missing and log_callback:
        log_callback(f"🔊 ElevenLabs SFX: generando {len(missing)} efectos de sonido cinematográficos (una sola vez)...")
    for name in SFX_SPECS:
        p = generate_sfx(name)
        if p:
            result[name] = p
    return result


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    lib = ensure_sfx_library(log_callback=print)
    print(f"Biblioteca SFX: {len(lib)}/{len(SFX_SPECS)} efectos listos")
    for k, v in lib.items():
        print(f"  {k:14s} {v.stat().st_size/1024:7.1f} KB")
