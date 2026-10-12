"""Configuración centralizada — MONOPOLIO CERO.

Todas las constantes del proyecto en un solo lugar.
Las claves API se cargan desde .env (nunca hardcodeadas en código).
"""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Intentar cargar .env si existe
try:
    from dotenv import load_dotenv
    _env_file = ROOT / ".env"
    if _env_file.exists():
        load_dotenv(_env_file)
except ImportError:
    pass

# ═══════════════════════════════════════════════════════════════
# RUTAS
# ═══════════════════════════════════════════════════════════════
BRAIN_DIR = ROOT / "brain"
WORK_DIR = ROOT / "work"
OUTPUT_DIR = ROOT / "LISTOS_PARA_SUBIR"
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"

# ═══════════════════════════════════════════════════════════════
# VIDEO — SHORTS (Vertical 9:16)
# ═══════════════════════════════════════════════════════════════
W = 1080
H = 1920
FPS = 24
AUDIO_BITRATE = "256k"
LUFS_TARGET = -14

# ═══════════════════════════════════════════════════════════════
# VIDEO — DOCUMENTALES (Horizontal 16:9)
# ═══════════════════════════════════════════════════════════════
W_LAND = 1920
H_LAND = 1080
FPS_LAND = 24
DOC_TARGET_MINUTES = 14
DOC_MIN_SCENES = 18

# ═══════════════════════════════════════════════════════════════
# SHORTS
# ═══════════════════════════════════════════════════════════════
SHORT_MIN_WORDS = 88
SHORT_MAX_WORDS = 105
SHORT_MAX_DURATION = 59.0
CROSSFADE_DURATION = 0.12

# ═══════════════════════════════════════════════════════════════
# VOZ
# ═══════════════════════════════════════════════════════════════
OFFICIAL_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "N2HSRirbsHTZ8DE2WqjB")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")
EDGE_TTS_VOICE_ES = "es-MX-JorgeNeural"
EDGE_TTS_VOICE_EN = "en-US-GuyNeural"

# Parámetros de emoción dinámica para ElevenLabs
VOICE_EMOTION = {
    "hook":   {"stability": 0.35, "similarity_boost": 0.80},  # Expresivo
    "body":   {"stability": 0.50, "similarity_boost": 0.75},  # Informativo
    "closer": {"stability": 0.30, "similarity_boost": 0.85},  # Urgente/emocional
    "default": {"stability": 0.45, "similarity_boost": 0.78},
}

# ═══════════════════════════════════════════════════════════════
# GEMINI
# ═══════════════════════════════════════════════════════════════
_gemini_keys_raw = os.getenv("GEMINI_API_KEYS", os.getenv("GEMINI_API_KEY", ""))
GEMINI_KEYS = [k.strip() for k in _gemini_keys_raw.split(",") if k.strip()]

# ═══════════════════════════════════════════════════════════════
# YOUTUBE API
# ═══════════════════════════════════════════════════════════════
YOUTUBE_CLIENT_SECRETS = ROOT / "client_secrets.json"
YOUTUBE_TOKEN_FILE = BRAIN_DIR / "youtube_token.json"
YOUTUBE_CATEGORY_EDUCATION = "27"
YOUTUBE_CATEGORY_ENTERTAINMENT = "24"

# ═══════════════════════════════════════════════════════════════
# CANALES
# ═══════════════════════════════════════════════════════════════
CHANNEL_ES = "MONOPOLIO CERO"
CHANNEL_EN = "MONOPOLY ZERO"

# ═══════════════════════════════════════════════════════════════
# APIS EXTERNAS
# ═══════════════════════════════════════════════════════════════
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY", "")
FAL_KEY = os.getenv("FAL_KEY", "")
REPLICATE_API_TOKEN = os.getenv("REPLICATE_API_TOKEN", "")
