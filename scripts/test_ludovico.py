import os
import sys
from pathlib import Path
import requests
from dotenv import load_dotenv

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / "config" / ".env")

from modules.voice import master_voice_audio

api_key = os.getenv("ELEVENLABS_API_KEY")
voice_id = "GTY55jD77hLBRrnQOhNk"  # Ludovico - Deep Narrator

out_dir = ROOT / "work" / "_voice_samples" / "ludovico"
out_dir.mkdir(parents=True, exist_ok=True)

samples = {
    "ludovico_hook.mp3": "En este preciso momento, el 92% de los microchips más avanzados del planeta dependen de una sola máquina: un coloso de 180 toneladas que controla la inteligencia artificial, la defensa militar y la economía global. Si esta máquina se detiene hoy, Apple, Nvidia y el Pentágono quedan obsoletos mañana. No hay Plan B. Es el cuello de botella más peligroso del planeta.",
    "ludovico_title.mp3": "Monopolio Cero: El Estrangulamiento de la Luz.",
    "ludovico_act1.mp3": "Para entender cómo una modesta empresa en los Países Bajos llegó a controlar el destino tecnológico de la humanidad, debemos retroceder a 1984."
}

url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
headers = {"xi-api-key": api_key, "Content-Type": "application/json"}

for filename, text in samples.items():
    print(f"Generando {filename} con Ludovico...")
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {
            "stability": 0.40,
            "similarity_boost": 0.85,
            "speed": 1.08,
            "style": 0.0
        }
    }
    r = requests.post(url, json=payload, headers=headers, timeout=60)
    if r.status_code == 200:
        raw_p = out_dir / ("raw_" + filename)
        raw_p.write_bytes(r.content)
        mastered_p = out_dir / filename
        master_voice_audio(raw_p, mastered_p)
        print(f"OK: {mastered_p} ({mastered_p.stat().st_size} bytes)")
    else:
        print(f"Error {r.status_code}: {r.text[:200]}")

print("Todos los audios de Ludovico completados!")
