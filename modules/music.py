# DEPRECATED: Reemplazado por music_director.py
"""Módulo de Generación de Música Original para Documentales.
Motor principal: Google Lyria 3.5 (GRATIS con Gemini API key).
Fallbacks: Udio (si tiene token) → MusicGen (Replicate) → MP3 pregenerado.

Genera bandas sonoras ÚNICAS por documental en vez de repetir un solo MP3.
"""

import os
import time
import base64
import subprocess
import requests
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
MUSIC_DIR = ROOT / "assets" / "music_library"
load_dotenv(CONFIG_DIR / ".env")

FFMPEG_BIN = r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]

# Prompts cinematográficos por estado emocional (estilo Trent Reznor / Hildur Guðnadóttir)
MOOD_PROMPTS = {
    "tension": (
        "Instrumental, cinematic thriller score, minimal dark synth pulses, "
        "ticking clock sub-bass, atmospheric low drone, tension, "
        "investigative journalism, David Fincher style, dark noir, 70 bpm, "
        "no drums, eerie strings, no vocals"
    ),
    "climax": (
        "Instrumental, massive cinematic braam, rising chaotic strings, "
        "heart-thumping sub-bass drop, catastrophic climax, Sicario soundtrack, "
        "Hildur Guonadottir, dread, no vocals"
    ),
    "misterio": (
        "Instrumental, dark documentary soundtrack, ambient cello lament, "
        "haunting piano notes, tape hiss, subterranean bass, "
        "Trent Reznor style, corporate secrets, no vocals"
    ),
    "revelation": (
        "Instrumental, building orchestral tension, deep cello tremolo, "
        "rising strings, dramatic brass stabs, electronic pulses, "
        "Hans Zimmer meets Hildur Guonadottir, unveiling hidden truth, no vocals"
    ),
}


def generate_documentary_soundtrack(topic_title: str, mood: str = "tension",
                                     output_path: Path = None,
                                     log_callback=None) -> Path:
    """Genera una banda sonora original para el documental.
    
    Cadena de prioridad:
    1. Google Lyria 3.5 (GRATIS)
    2. Udio (si hay token)
    3. MusicGen via Replicate (si hay token)
    4. MP3 pregenerado de la biblioteca local
    """
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)

    if not output_path:
        safe_name = "".join(c if c.isalnum() or c == "_" else "_" for c in topic_title[:35]).lower()
        output_path = MUSIC_DIR / f"ost_{safe_name}_{mood}.mp3"

    # Cache: si ya existe, no regenerar
    if output_path.exists() and output_path.stat().st_size > 50000:
        print(f"[music] Pista en caché: {output_path.name}")
        return output_path

    prompt_text = MOOD_PROMPTS.get(mood, MOOD_PROMPTS["tension"])
    full_prompt = f"{prompt_text}. Documentary about: {topic_title}"

    # ═══ INTENTO 1: Google Lyria 3.5 (GRATIS) ═══
    result = _try_lyria(full_prompt, output_path, log_callback)
    if result:
        return result

    # ═══ INTENTO 2: Udio (si hay token) ═══
    result = _try_udio(prompt_text, output_path, log_callback)
    if result:
        return result

    # ═══ INTENTO 3: MusicGen vía Replicate ═══
    result = _try_musicgen(prompt_text, output_path, log_callback)
    if result:
        return result

    # ═══ FALLBACK FINAL: MP3 pregenerado ═══
    if log_callback:
        log_callback("⚠️ Usando música pregenerada de respaldo.")
    return _get_fallback_track()


def _try_lyria(prompt: str, output_path: Path, log_callback=None) -> Path:
    """Intenta generar música con Google Lyria 3.5 (GRATIS)."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None

    try:
        from google import genai

        if log_callback:
            log_callback("🎵 Lyria 3.5: componiendo banda sonora original (GRATIS)...")

        client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta", "timeout": 45_000})

        # Intentar modelos en orden de preferencia
        for model_name in ["lyria-3.5", "lyria-3-clip-preview", "lyria-3-pro-preview"]:
            try:
                print(f"[music] Intentando {model_name}...")
                interaction = client.interactions.create(
                    model=model_name,
                    input=prompt,
                )

                if interaction.output_audio and interaction.output_audio.data:
                    audio_data = base64.b64decode(interaction.output_audio.data)
                    if len(audio_data) < 10000:
                        print(f"[music] {model_name}: audio demasiado corto ({len(audio_data)} bytes)")
                        continue

                    # Guardar y normalizar
                    output_path.parent.mkdir(parents=True, exist_ok=True)
                    temp_raw = output_path.with_suffix(".lyria_raw")
                    with open(temp_raw, "wb") as f:
                        f.write(audio_data)

                    # Normalizar a -20 LUFS (más bajo que voz para ducking natural)
                    cmd = [
                        "ffmpeg", "-y", "-i", str(temp_raw),
                        "-codec:a", "libmp3lame", "-b:a", "192k",
                        "-af", "loudnorm=I=-20:TP=-2:LRA=11",
                        str(output_path)
                    ]
                    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
                    if res.returncode != 0:
                        import shutil
                        shutil.move(str(temp_raw), str(output_path))
                    else:
                        temp_raw.unlink(missing_ok=True)

                    size_kb = output_path.stat().st_size / 1024
                    print(f"[music] ✅ Lyria 3.5: pista generada ({size_kb:.0f} KB)")
                    if log_callback:
                        log_callback(f"🎵 ✅ Banda sonora original generada con Lyria 3.5 ({size_kb:.0f} KB)")
                    return output_path

            except Exception as e:
                print(f"[music] {model_name}: {str(e)[:120]}")
                continue

    except ImportError:
        print("[music] SDK 'google-genai' no instalado. pip install google-genai")
    except Exception as e:
        print(f"[music] Lyria error: {str(e)[:150]}")

    return None


def _try_udio(prompt: str, output_path: Path, log_callback=None) -> Path:
    """Intenta generar música con Udio (requiere token de sesión)."""
    token = os.getenv("UDIO_API_KEY", "").strip()
    if not token:
        return None

    try:
        if log_callback:
            log_callback("🎵 Udio: generando banda sonora...")

        headers = {
            "Authorization": f"Bearer {token}",
            "Cookie": f"__Secure-next-auth.session-token={token}",
            "Content-Type": "application/json"
        }
        payload = {
            "prompt": prompt,
            "is_instrumental": True,
            "model": "udio-32k"
        }

        api_url = os.getenv("UDIO_API_URL", "https://www.udio.com/api/generate-proxy")
        res = requests.post(api_url, json=payload, headers=headers, timeout=60)

        if res.status_code == 200:
            data = res.json()
            track_url = data.get("track_url") or data.get("audio_url")
            if track_url:
                r_audio = requests.get(track_url, timeout=60)
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_bytes(r_audio.content)
                print(f"[music] ✅ Udio: pista generada")
                return output_path
    except Exception as e:
        print(f"[music] Udio error: {str(e)[:100]}")

    return None


def _try_musicgen(prompt: str, output_path: Path, log_callback=None) -> Path:
    """Intenta generar música con MusicGen via Replicate (~$0.02)."""
    rep_token = os.getenv("REPLICATE_API_TOKEN", "").strip()
    if not rep_token:
        return None

    try:
        import replicate

        if log_callback:
            log_callback("🎵 MusicGen: generando banda sonora via Replicate...")

        output = replicate.run(
            "meta/musicgen:671ac645ce5e552cc63a54a2bbff63fcf798043055d2dac5fc9e36a837eedcfb",
            input={
                "prompt": prompt,
                "duration": 30,
                "model_version": "stereo-large",
                "output_format": "mp3"
            }
        )
        if output:
            audio_url = str(output)
            r = requests.get(audio_url, timeout=60)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(r.content)
            print(f"[music] ✅ MusicGen: pista generada")
            return output_path
    except Exception as e:
        print(f"[music] MusicGen error: {str(e)[:100]}")

    return None


def _get_fallback_track() -> Path:
    """Retorna una pista pregenerada de la biblioteca local como último recurso."""
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)
    mp3s = list(MUSIC_DIR.glob("*.mp3"))
    if mp3s:
        for m in mp3s:
            if "tension" in m.name.lower() or "noir" in m.name.lower():
                return m
        return mp3s[0]
    return None
