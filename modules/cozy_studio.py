"""Cozy Studio — Motor independiente de Cuadros Vivos 4K/1080p de Navidad & Relax (1h / En Vivo).

Totalmente desacoplado del pipeline y cerebro de Monopolio Cero / Sapiens 360:
- Cerebro Cozy propio (work/cozy_studio/cozy_brain.json) para garantizar variedad real:
  nunca repite el mismo escenario, ángulo ni la misma secuencia de pistas musicales.
- Escudo de Coherencia Lógica (validate_cozy_coherence): impide cruces absurdos como
  cuadro de playa con música de Navidad o nieve con olas tropicales.
- Progresión temporal en 4 actos (Atardecer -> Crepúsculo -> Noche -> Calma) con
  variación de encuadre arquitectónico y partículas periódicas sin saltos.
- Mezclador multicapa (Música real MusicGen/propia + Chimenea + Lluvia + Olas del Mar).
- Soporte de Lote Automático Inteligente (1 a 3 videos variados) y Emisión RTMP En Vivo.
"""

from __future__ import annotations

import json
import math
import os
import random
import re
import shutil
import subprocess
import time
from datetime import datetime
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from PIL import Image, ImageEnhance

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / "config" / ".env")

COZY_MUSIC_DIR = ROOT / "assets" / "cozy_music"
COZY_WORK_DIR = ROOT / "work" / "cozy_studio"
COZY_BRAIN_FILE = COZY_WORK_DIR / "cozy_brain.json"
LISTOS_ES_DIR = ROOT / "LISTOS_PARA_SUBIR" / "ES"
SFX_DIR = ROOT / "assets" / "sfx"

FFMPEG_BIN = r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]


MUSIC_CATEGORIES = {
    "christmas_jazz": "🎄 Jazz & Piano Navideño",
    "relax_piano": "🎹 Piano Suave / Sueño & Lago",
    "lofi_fireplace": "☕ Lo-Fi Nocturno & Lluvia",
    "winter_orchestral": "🎻 Acústico & Cuerdas Otoño/Bosque",
    "ocean_zen": "🌊 Chill Acústico Costero / Playa",
    "cosmic_ambient": "🌌 Ambient Cósmico / Auroras",
}

COZY_THEMES = {
    "christmas_cabin": {
        "name": "🎄 Cabaña Navideña Frente al Lago",
        "biome": "christmas_winter",
        "music_cat": "christmas_jazz",
        "weather": "snow",
        "default_fire": True,
        "default_rain": False,
        "default_ocean": False,
        "scene_base": (
            "Expansive luxury timber mountain cabin interior decorated for Christmas with panoramic floor-to-ceiling windows "
            "overlooking a frozen pine-rimmed alpine lake and heavy falling winter snow outside, warm stone hearth fireplace with "
            "blazing logs on the right, red knitted Christmas stockings hanging on the mantlepiece alongside lush pine garlands with red winter berries, "
            "tall richly decorated Christmas tree glowing with warm golden fairy lights and ornaments with wrapped presents underneath, "
            "plush sofas, woven wool blankets, glowing candles and steaming mug on oak coffee table"
        ),
        "music_prompt": "Warm nostalgic Christmas smooth jazz piano and soft acoustic upright bass, cozy fireside holiday ambience, slow soothing tempo, gentle vinyl warmth, instrumental only, no vocals",
        "title_hints_en": ["Snowy Alpine Christmas Cabin ❄️ Warm Fireplace, Gentle Christmas Jazz & Falling Snow"],
        "title_hints_es": ["Cabaña Navideña Frente al Lago Nevado 🎄 Chimenea Viva y Jazz Suave para Descansar"],
    },
    "christmas_cafe": {
        "name": "☕ Cafetería Navideña Retro con Nieve",
        "biome": "christmas_winter",
        "music_cat": "christmas_jazz",
        "weather": "snow",
        "default_fire": True,
        "default_rain": False,
        "default_ocean": False,
        "scene_base": (
            "Cozy vintage Parisian-style timber corner café decorated for Christmas, steaming porcelain mug on wooden table, "
            "frosted paned windows looking out onto cobblestone street with snowy lamps and steady winter snowfall, "
            "glowing brick hearth fireplace with lush evergreen pine garlands, warm red ribbons, berries, and glowing Christmas tree inside"
        ),
        "music_prompt": "Intimate vintage cozy café smooth Christmas jazz, brushed drums, warm Rhodes piano and soft muted trumpet, slow evening tempo, instrumental, no vocals",
        "title_hints_en": ["Vintage Christmas Café on a Snowy Evening ☕ Soft Jazz Piano & Warm Fireplace Ambience"],
        "title_hints_es": ["Cafetería Navideña Bajo la Nieve ☕ Jazz Suave y Chimenea para Leer o Trabajar"],
    },
    "alpine_porch": {
        "name": "🏔️ Porche Alpino Frente al Lago (Relax)",
        "biome": "winter_calm",
        "music_cat": "relax_piano",
        "weather": "snow",
        "default_fire": True,
        "default_rain": False,
        "default_ocean": False,
        "scene_base": (
            "Open architectural cedar porch deck cabin framed by snow-dusted pine branches overlooking a serene mirror alpine lake, "
            "white upholstered deep lounge sofas with chunky knit throws, glowing pillar candles on low timber table, "
            "cast-iron wood stove fireplace glowing warmly in the corner, tranquil Nordic atmospheric depth"
        ),
        "music_prompt": "Deeply peaceful minimalist solo felt piano melody, slow breathing tempo, warm analog tape resonance, healing ambient sleep music, instrumental only",
        "title_hints_en": ["Peaceful Alpine Porch by the Winter Lake ❄️ Soft Felt Piano & Crackling Hearth for Deep Sleep"],
        "title_hints_es": ["Refugio Alpino Junto al Lago Helado ❄️ Piano Suave y Chimenea para Dormir Profundo"],
    },
    "rainy_library": {
        "name": "📚 Biblioteca Antigua con Chimenea y Lluvia",
        "biome": "cozy_rain_indoor",
        "music_cat": "lofi_fireplace",
        "weather": "rain",
        "default_fire": True,
        "default_rain": True,
        "default_ocean": False,
        "scene_base": (
            "Grand mahogany library study with floor-to-ceiling arched bookshelves filled with leather volumes, "
            "tall leaded glass bay windows streaked with steady rain droplets looking onto dark misty trees, "
            "ornate carved marble fireplace blazing softly with warm amber light, worn Chesterfield leather armchair, glowing brass banker lamp"
        ),
        "music_prompt": "Quiet nocturnal ambient classical felt piano and gentle warm cello drones, moody rainy library study music, soothing meditative chords, instrumental",
        "title_hints_en": ["Midnight Old Library Study 🌧️ Steady Rain on Window, Crackling Fireplace & Soft Piano"],
        "title_hints_es": ["Biblioteca Antigua Bajo la Lluvia 📚 Fuego de Chimenea y Piano Nocturno para Concentrarse"],
    },
    "city_rain_window": {
        "name": "🌧️ Ventanal Nocturno Urbano con Lluvia",
        "biome": "cozy_rain_indoor",
        "music_cat": "lofi_fireplace",
        "weather": "rain",
        "default_fire": False,
        "default_rain": True,
        "default_ocean": False,
        "scene_base": (
            "High-rise warm minimalist loft window seat with soft cushions and steaming ceramic mug overlooking blurred neon bokeh rain-soaked city skyline below, "
            "heavy rain droplets glistening on floor-to-ceiling glass, subtle warm tungsten floor lamp, tranquil late night solitude"
        ),
        "music_prompt": "Mellow late-night lo-fi chillhop Rhodes keys, warm soft pad textures, ultra slow calming beat with soft vinyl warmth, instrumental study sleep",
        "title_hints_en": ["2 AM Rainy Loft Overlooking the City Lights 🌧️ Warm Ambient Piano & Steady Night Rain"],
        "title_hints_es": ["Ventanal Nocturno Bajo la Lluvia 🌧️ Piano Lo-Fi Suave y Lluvia Constante para Relajarse"],
    },
    "golden_fireplace": {
        "name": "🔥 Gran Chimenea Clásica Navideña",
        "biome": "christmas_winter",
        "music_cat": "christmas_jazz",
        "weather": "embers",
        "default_fire": True,
        "default_rain": False,
        "default_ocean": False,
        "scene_base": (
            "Warm European stone manor hearth with blazing oak logs in wrought-iron grate, "
            "evergreen pine boughs with subtle warm micro-lights, woven armchair beside a tall frosted window showing moonlit snow outside, "
            "soft glowing beeswax candles, cinematic realistic textures, no cartoon elements"
        ),
        "music_prompt": "Gentle fireside acoustic guitar and warm felt Christmas piano duet, slow peaceful holiday warmth, soothing intimate room ambience, instrumental",
        "title_hints_en": ["Classic Stone Manor Hearth & Christmas Pine 🔥 Warm Jazz Piano & Real Crackling Fire"],
        "title_hints_es": ["Chimenea Clásica de Navidad 🔥 Leña Crepitando con Piano Navideño Cálido"],
    },
    "autumn_cabin": {
        "name": "🍁 Cabaña en Bosque Otoñal (Golden Hour)",
        "biome": "autumn_forest",
        "music_cat": "winter_orchestral",
        "weather": "golden_dust",
        "default_fire": True,
        "default_rain": False,
        "default_ocean": False,
        "scene_base": (
            "Warm rustic timber cabin living room with wide open veranda overlooking golden amber birch forest and calm misty lake in autumn, "
            "plaid wool throws, glowing stone hearth fireplace, warm candlelit wooden table, serene nostalgic atmosphere"
        ),
        "music_prompt": "Nostalgic warm fingerpicked acoustic guitar with gentle felt piano and airy string pad, peaceful autumn cabin ambience, slow healing melody, instrumental",
        "title_hints_en": ["Golden Autumn Forest Cabin Escape 🍁 Soft Piano, Acoustic Warmth & Crackling Fire"],
        "title_hints_es": ["Cabaña en Bosque de Otoño 🍁 Piano Acústico y Chimenea para Calma Total"],
    },
    "beach_sunset": {
        "name": "🏖️ Terraza Frente al Mar al Atardecer",
        "biome": "beach_ocean_zen",
        "music_cat": "ocean_zen",
        "weather": "golden_dust",
        "default_fire": False,
        "default_rain": False,
        "default_ocean": True,
        "scene_base": (
            "Serene luxury beachfront open bamboo and teak wooden villa terrace facing calm turquoise ocean waves rolling gently onto white sand, "
            "warm linen curtains swaying slightly, soft amber lanterns glowing beside low lounge cushions, golden sunset over the sea horizon"
        ),
        "music_prompt": "Gentle coastal acoustic nylon guitar, soft warm harp arpeggios and ambient sea breeze pads, peaceful sunset beach relaxation, no drums, instrumental",
        "title_hints_en": ["Peaceful Oceanfront Terrace at Golden Sunset 🌊 Calm Sea Waves & Acoustic Chill Ambience"],
        "title_hints_es": ["Terraza Frente al Mar al Atardecer 🌊 Olas Suaves y Guitarra Relajante para Desconectar"],
    },
    "aurora_glass_igloo": {
        "name": "🌌 Cúpula de Cristal Bajo Auroras Boreales",
        "biome": "cosmic_sleep",
        "music_cat": "cosmic_ambient",
        "weather": "snow",
        "default_fire": True,
        "default_rain": False,
        "default_ocean": False,
        "scene_base": (
            "Cozy Nordic glass-domed cedar retreat bedroom set in snowy Arctic wilderness under shimmering emerald aurora borealis and deep starry night sky, "
            "soft warm wool bedding, gentle glowing Scandinavian wood stove in corner, lantern light against frosted glass"
        ),
        "music_prompt": "Ethereal deep space sleep ambient synth pads mixed with ultra-soft distant felt piano notes, aurora borealis cosmic meditation, instrumental, no beat",
        "title_hints_en": ["Arctic Glass Sanctuary Under Northern Lights 🌌 Deep Sleep Ambient & Soft Glowing Stove"],
        "title_hints_es": ["Refugio de Cristal Bajo la Aurora Boreal 🌌 Ambient Profundo para Dormir Toda la Noche"],
    },
    "custom": {
        "name": "✨ Cuadro Personalizado (Prompt Libre)",
        "biome": "custom",
        "music_cat": "relax_piano",
        "weather": "embers",
        "default_fire": True,
        "default_rain": False,
        "default_ocean": False,
        "scene_base": "Serene sanctuary interior with panoramic glass window facing breathtaking nature and warm glowing hearth fire",
        "music_prompt": "Gentle ambient felt piano and soft atmospheric pads, calming meditative music for relaxation and sleep, instrumental",
        "title_hints_en": ["Peaceful Cozy Sanctuary Ambience 🕯️ Soothing Instrumental & Fireplace"],
        "title_hints_es": ["Cuadro Ambiental de Relajación 🕯️ Música Instrumental y Chimenea"],
    },
}

# Reglas de coherencia por bioma: garantizan combinaciones lógicas 100% compatibles
COZY_BIOME_RULES = {
    "christmas_winter": {
        "allowed_music": ["christmas_jazz", "relax_piano", "winter_orchestral"],
        "allowed_weather": ["snow", "embers"],
        "allow_fire": True, "allow_rain": False, "allow_ocean": False,
    },
    "winter_calm": {
        "allowed_music": ["relax_piano", "winter_orchestral", "lofi_fireplace"],
        "allowed_weather": ["snow", "embers", "golden_dust"],
        "allow_fire": True, "allow_rain": False, "allow_ocean": False,
    },
    "cozy_rain_indoor": {
        "allowed_music": ["lofi_fireplace", "relax_piano", "winter_orchestral"],
        "allowed_weather": ["rain", "embers"],
        "allow_fire": True, "allow_rain": True, "allow_ocean": False,
    },
    "autumn_forest": {
        "allowed_music": ["winter_orchestral", "relax_piano", "lofi_fireplace"],
        "allowed_weather": ["golden_dust", "rain", "embers"],
        "allow_fire": True, "allow_rain": True, "allow_ocean": False,
    },
    "beach_ocean_zen": {
        "allowed_music": ["ocean_zen", "relax_piano", "lofi_fireplace"],
        "allowed_weather": ["golden_dust"],
        "allow_fire": False, "allow_rain": False, "allow_ocean": True,
    },
    "cosmic_sleep": {
        "allowed_music": ["cosmic_ambient", "relax_piano"],
        "allowed_weather": ["snow", "golden_dust"],
        "allow_fire": True, "allow_rain": False, "allow_ocean": False,
    },
}

_ACT_LIGHTING = [
    ("Atardecer Dorado", "wide architectural establishing composition, warm golden hour sunset light streaming softly across the scene, serene dusk glow"),
    ("Crepúsculo Cálido", "slightly closer inviting camera perspective toward the main window and glowing lamps, deep twilight blue hour contrasting warm candles"),
    ("Noche Profunda", "rich intimate evening composition highlighting warm interior sanctuary glow against tranquil night backdrop outside"),
    ("Calma de Medianoche", "serene nocturnal sanctuary perspective, soft reflections and deep peaceful midnight stillness"),
]


def ensure_cozy_dirs():
    COZY_MUSIC_DIR.mkdir(parents=True, exist_ok=True)
    COZY_WORK_DIR.mkdir(parents=True, exist_ok=True)
    for cat in MUSIC_CATEGORIES:
        (COZY_MUSIC_DIR / cat).mkdir(parents=True, exist_ok=True)
    (COZY_MUSIC_DIR / "ambience").mkdir(parents=True, exist_ok=True)


def _load_cozy_brain() -> dict:
    ensure_cozy_dirs()
    try:
        if COZY_BRAIN_FILE.exists():
            data = json.loads(COZY_BRAIN_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("history", [])
                data.setdefault("track_usage", {})
                return data
    except Exception:
        pass
    return {"history": [], "track_usage": {}}


def _save_cozy_brain(data: dict):
    ensure_cozy_dirs()
    try:
        COZY_BRAIN_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as e:
        print(f"[cozy-brain] Warning saving brain: {e}")


def _infer_biome_from_text(text: str, default_biome: str = "winter_calm") -> str:
    """Infiere el bioma real del escenario aunque el usuario escriba un prompt libre."""
    t = str(text or "").lower()
    if any(k in t for k in ("playa", "beach", "mar", "ocean", "sea", "trop", "island", "isla", "coast", "sunset villa", "waves", "olas", "palmera")):
        return "beach_ocean_zen"
    if any(k in t for k in ("navidad", "christmas", "xmas", "santa", "papá noel", "villanc", "arbolito", "árbol navide")):
        return "christmas_winter"
    if any(k in t for k in ("aurora", "galaxia", "galaxy", "milky way", "observatory", "observatorio", "estrellas", "space", "iglú", "igloo", "cosmic")):
        return "cosmic_sleep"
    if any(k in t for k in ("lluvia", "rain", "tormenta", "storm", "library", "biblioteca", "tokyo", "loft", "subway", "tren nocturno", "café nocturno")):
        return "cozy_rain_indoor"
    if any(k in t for k in ("otoño", "autumn", "fall", "hojas", "bosque", "forest", "golden hour")):
        return "autumn_forest"
    if any(k in t for k in ("nieve", "snow", "alpine", "alpino", "frozen", "helado", "winter", "invierno", "cabaña", "cabin")):
        return "winter_calm"
    return default_biome if default_biome in COZY_BIOME_RULES else "winter_calm"


def validate_cozy_coherence(
    theme_key: str,
    scene_text: str,
    music_cat: str,
    weather: str,
    use_fire: bool,
    use_rain: bool,
    use_ocean: bool,
    log_callback=None,
) -> dict:
    """Escudo Lógico de Coherencia: jamás permite playa + música de Navidad ni nieve en verano."""
    th = COZY_THEMES.get(theme_key, COZY_THEMES["custom"])
    base_biome = th.get("biome", "custom")
    eff_biome = _infer_biome_from_text(scene_text, default_biome="winter_calm" if base_biome == "custom" else base_biome)
    if base_biome in COZY_BIOME_RULES and theme_key != "custom":
        # Respetar bioma explícito de plantilla salvo contradicción flagrante en texto custom
        eff_biome = base_biome

    rules = COZY_BIOME_RULES[eff_biome]
    adjustments = []

    if music_cat not in rules["allowed_music"]:
        new_mus = rules["allowed_music"][0]
        adjustments.append(f"Música ajustada '{music_cat}' -> '{new_mus}' por coherencia con {eff_biome}")
        music_cat = new_mus

    if weather not in rules["allowed_weather"]:
        new_w = rules["allowed_weather"][0]
        adjustments.append(f"Clima ajustado '{weather}' -> '{new_w}' por coherencia con {eff_biome}")
        weather = new_w

    if use_ocean and not rules["allow_ocean"]:
        use_ocean = False
        adjustments.append("Olas de mar desactivadas (escenario no costero)")
    if not use_ocean and rules["allow_ocean"]:
        use_ocean = True
        adjustments.append("Olas de mar activadas automáticamente por ser escenario de playa/costa")

    if use_rain and not rules["allow_rain"]:
        use_rain = False
        adjustments.append("Lluvia desactivada por coherencia climática del escenario")

    if use_fire and not rules["allow_fire"]:
        use_fire = False
        adjustments.append("Chimenea interior desactivada (escenario abierto de playa/mar)")

    if adjustments and log_callback:
        log_callback("🧠 [Coherencia Lógica]: " + " | ".join(adjustments))

    return {
        "biome": eff_biome,
        "music_cat": music_cat,
        "weather": weather,
        "use_fire": bool(use_fire),
        "use_rain": bool(use_rain),
        "use_ocean": bool(use_ocean),
        "adjustments": adjustments,
    }


def generate_auto_coherent_concept(prefer_biome: str = "", log_callback=None) -> dict:
    """Genera un concepto visual INÉDITO, coherente y distinto a los videos anteriores registrados en cozy_brain.json."""
    brain = _load_cozy_brain()
    recent = brain.get("history", [])[-12:]
    recent_biomes = [h.get("biome") for h in recent[-3:]]
    recent_scenes = [h.get("label", "") for h in recent]

    all_biomes = list(COZY_BIOME_RULES.keys())
    candidate_biomes = [b for b in all_biomes if b not in recent_biomes[-2:]] or all_biomes
    if prefer_biome and prefer_biome in COZY_BIOME_RULES:
        chosen_biome = prefer_biome
    else:
        chosen_biome = random.choice(candidate_biomes)

    rules = COZY_BIOME_RULES[chosen_biome]
    chosen_music = random.choice(rules["allowed_music"])
    chosen_weather = random.choice(rules["allowed_weather"])
    use_fire = rules["allow_fire"] and (chosen_biome != "cozy_rain_indoor" or random.random() > 0.35)
    use_rain = rules["allow_rain"] and (chosen_weather == "rain")
    use_ocean = rules["allow_ocean"]

    if log_callback:
        log_callback(f"🎲 [Auto-Piloto Cozy]: Explorando bioma '{chosen_biome}' | Música '{chosen_music}' | Clima '{chosen_weather}'...")

    # Usar Gemini Flash-Lite para inventar un escenario arquitectónico nunca repetido
    try:
        from modules.script import generate_gemini_content, safe_json_loads
        avoid_txt = "; ".join(recent_scenes[-8:]) if recent_scenes else "Ninguno todavía"
        biome_guide = {
            "christmas_winter": "Escenario navideño/invernal con nieve o decoración cálida (cabaña nórdica, pastelería europea nevada, salón victoriano navideño, tren nocturno navideño, refugio alpino con árbol y chimenea). Prohibido verano o playa.",
            "winter_calm": "Escenario invernal minimalista no navideño (cabaña de cedro, onsen japonés nevado con vista a montañas, refugio escandinavo frente a fiordo helado). Prohibido playa.",
            "cozy_rain_indoor": "Escenario acogedor interior viendo caer lluvia intensa (librería de Londres, loft de Tokio de madrugada, vagón de tren vintage bajo lluvia, cafetería parisina, invernadero de cristal con lluvia). Prohibido nieve o playa.",
            "autumn_forest": "Escenario otoñal rodeado de árboles dorados y neblina (porche de madera en Canadá, casa del lago en Vermont, cabaña entre secuoyas doradas). Prohibido nieve navideña o playa.",
            "beach_ocean_zen": "Escenario sereno frente al océano/playa (villa abierta de teca frente al mar al atardecer, faro costero mediterráneo en calma, bungalow sobre agua tranquila de noche, terraza griega). Prohibido nieve, chimenea navideña o decoración de Navidad.",
            "cosmic_sleep": "Escenario nocturno astronómico de ensueño (observatorio de madera y cristal bajo auroras boreales, domo desértico mirando la Vía Láctea, terraza alpina sobre mar de nubes estrellado). Prohibido Navidad o playa tropical.",
        }[chosen_biome]

        prompt = f"""Eres Director de Arte 4K de escenarios relajantes estilo Vintage Keys (fotorrealistas, arquitectónicos, con ventana amplia al entorno).
Crea UN concepto visual 100% NUEVO para el bioma: '{chosen_biome}'.
Guía obligatoria de bioma: {biome_guide}
Clima elegido: {chosen_weather} | Fuego visible: {'SÍ' if use_fire else 'NO'} | Lluvia visible: {'SÍ' if use_rain else 'NO'} | Mar/Olas: {'SÍ' if use_ocean else 'NO'}.
PROHIBIDO repetir o parecerse a estos últimos videos ya producidos: [{avoid_txt}].

Responde SOLO JSON válido:
{{
  "label_es": "Nombre corto atractivo en español (3-6 palabras)",
  "scene_prompt": "Detailed 45-65 word English architectural interior + exterior view prompt for Flux AI photorealistic 16:9 image, rich depth, no people, no text, matching exact climate and biome rules",
  "music_prompt": "20-30 word English prompt describing the exact instrumental music vibe matching '{chosen_music}' (instrumental only, no vocals)"
}}"""
        resp = generate_gemini_content(
            contents=prompt, json_mode=True, temperature=0.85,
            preferred_model="gemini-3.5-flash-lite", timeout=22.0
        )
        d = safe_json_loads(resp.text)
        if isinstance(d, dict) and d.get("scene_prompt"):
            coh = validate_cozy_coherence(
                "custom", d["scene_prompt"], chosen_music, chosen_weather,
                use_fire, use_rain, use_ocean, log_callback=log_callback
            )
            return {
                "theme_key": "custom",
                "label": d.get("label_es") or f"Cuadro {chosen_biome}",
                "custom_scene": d["scene_prompt"],
                "music_prompt": d.get("music_prompt") or "",
                **coh,
            }
    except Exception as e_g:
        print(f"[cozy-auto] Fallback selección de tema curado: {e_g}")

    # Fallback determinístico entre plantillas curadas del bioma elegido evitando repetir el último
    cands = [k for k, v in COZY_THEMES.items() if v.get("biome") == chosen_biome and v.get("name") not in recent_scenes]
    if not cands:
        cands = [k for k, v in COZY_THEMES.items() if k != "custom"]
    pick_key = random.choice(cands)
    pick_th = COZY_THEMES[pick_key]
    return {
        "theme_key": pick_key,
        "label": pick_th["name"],
        "custom_scene": "",
        "music_prompt": pick_th["music_prompt"],
        "biome": pick_th["biome"],
        "music_cat": pick_th["music_cat"],
        "weather": pick_th["weather"],
        "use_fire": pick_th["default_fire"],
        "use_rain": pick_th["default_rain"],
        "use_ocean": pick_th["default_ocean"],
    }


def list_cozy_music_inventory() -> dict:
    """Lista las pistas MP3/WAV disponibles en cada categoría y los audios de ambiente."""
    ensure_cozy_dirs()
    inv = {}
    for cat in MUSIC_CATEGORIES:
        folder = COZY_MUSIC_DIR / cat
        files = sorted(
            [f.name for f in folder.iterdir() if f.is_file() and f.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg")]
        )
        inv[cat] = files
    amb_folder = COZY_MUSIC_DIR / "ambience"
    amb_files = sorted([f.name for f in amb_folder.iterdir() if f.is_file() and f.suffix.lower() in (".mp3", ".wav", ".m4a")])
    inv["ambience"] = amb_files
    inv["has_sfx_rain"] = (SFX_DIR / "el_rain_bed.mp3").exists()
    return inv


def _ffprobe_duration(path: Path) -> float:
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            capture_output=True, text=True, timeout=15
        )
        return max(0.0, float((r.stdout or "0").strip()))
    except Exception:
        return 0.0


def ensure_fireplace_ambience(log_callback=None) -> Path:
    """Garantiza un lecho sonoro continuo de chimenea crepitando."""
    ensure_cozy_dirs()
    out_mp3 = COZY_MUSIC_DIR / "ambience" / "fireplace_crackle.mp3"
    if out_mp3.exists() and out_mp3.stat().st_size > 25000:
        return out_mp3

    el_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if el_key:
        try:
            import requests
            if log_callback:
                log_callback("🔥 Generando sonido realista de leña crepitando (ElevenLabs SFX)...")
            r = requests.post(
                "https://api.elevenlabs.io/v1/sound-generation",
                headers={"xi-api-key": el_key, "Content-Type": "application/json"},
                json={
                    "text": "Warm cozy wood fireplace crackling steadily indoors, gentle burning oak embers and soft pops, intimate calm room tone, no voices, no music",
                    "duration_seconds": 22.0,
                    "prompt_influence": 0.45,
                },
                timeout=45,
            )
            if r.status_code == 200 and len(r.content) > 15000:
                raw_path = COZY_MUSIC_DIR / "ambience" / "_fire_raw.mp3"
                raw_path.write_bytes(r.content)
                dur_r = max(6.0, _ffprobe_duration(raw_path) or 22.0)
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-i", str(raw_path),
                        "-af", f"afade=t=in:st=0:d=1.2,afade=t=out:st={dur_r-2.2:.2f}:d=2.0,loudnorm=I=-24:TP=-2:LRA=7",
                        "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)
                    ],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30
                )
                raw_path.unlink(missing_ok=True)
                if out_mp3.exists() and out_mp3.stat().st_size > 20000:
                    return out_mp3
        except Exception as e_el:
            print(f"[cozy] Aviso ElevenLabs fireplace SFX: {e_el}")

    if log_callback:
        log_callback("🔥 Sintetizando ambiente cálido de chimenea en estudio local...")
    try:
        sr = 44100
        dur = 20.0
        n = int(sr * dur)
        rng = np.random.default_rng(42)
        white = rng.normal(0.0, 1.0, n).astype(np.float32)
        brown = np.cumsum(white * 0.02).astype(np.float32)
        brown -= np.mean(brown)
        brown /= (np.max(np.abs(brown)) + 1e-6)
        rumble = brown * 0.22

        crackles = np.zeros(n, dtype=np.float32)
        for _ in range(190):
            pos = int(rng.integers(200, n - 4000))
            pop_len = int(rng.integers(120, 700))
            amp = float(rng.uniform(0.08, 0.38))
            env = np.exp(-np.linspace(0, 7.5, pop_len, dtype=np.float32))
            burst = rng.normal(0.0, 1.0, pop_len).astype(np.float32) * env * amp
            crackles[pos:pos + pop_len] += burst

        mix = np.clip(rumble + crackles, -0.92, 0.92)
        fade_len = int(sr * 1.5)
        mix[:fade_len] *= np.linspace(0.0, 1.0, fade_len, dtype=np.float32)
        mix[-fade_len:] *= np.linspace(1.0, 0.0, fade_len, dtype=np.float32)
        pcm = (mix * 32767.0).astype(np.int16)

        import wave
        tmp_wav = out_mp3.with_suffix(".wav")
        with wave.open(str(tmp_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(pcm.tobytes())
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(tmp_wav), "-af", "lowpass=f=4800,highpass=f=65", "-ac", "2", "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30
        )
        tmp_wav.unlink(missing_ok=True)
    except Exception as e_proc:
        print(f"[cozy] Error sintetizando fuego procedural: {e_proc}")
    return out_mp3


def ensure_ocean_ambience(log_callback=None) -> Path:
    """Garantiza sonido realista de olas del mar suaves para escenarios costeros/playa."""
    ensure_cozy_dirs()
    out_mp3 = COZY_MUSIC_DIR / "ambience" / "ocean_waves.mp3"
    if out_mp3.exists() and out_mp3.stat().st_size > 25000:
        return out_mp3

    el_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if el_key:
        try:
            import requests
            if log_callback:
                log_callback("🌊 Generando sonido suave de olas del mar (ElevenLabs SFX)...")
            r = requests.post(
                "https://api.elevenlabs.io/v1/sound-generation",
                headers={"xi-api-key": el_key, "Content-Type": "application/json"},
                json={
                    "text": "Gentle calm tropical ocean waves washing onto quiet sandy beach at sunset, peaceful steady surf ambience, no voices, no seagulls",
                    "duration_seconds": 22.0,
                    "prompt_influence": 0.45,
                },
                timeout=45,
            )
            if r.status_code == 200 and len(r.content) > 15000:
                raw_path = COZY_MUSIC_DIR / "ambience" / "_ocean_raw.mp3"
                raw_path.write_bytes(r.content)
                dur_r = max(6.0, _ffprobe_duration(raw_path) or 22.0)
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-i", str(raw_path),
                        "-af", f"afade=t=in:st=0:d=1.5,afade=t=out:st={dur_r-2.5:.2f}:d=2.2,loudnorm=I=-22:TP=-2:LRA=8",
                        "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)
                    ],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30
                )
                raw_path.unlink(missing_ok=True)
                if out_mp3.exists() and out_mp3.stat().st_size > 20000:
                    return out_mp3
        except Exception as e_el:
            print(f"[cozy] Aviso ElevenLabs ocean SFX: {e_el}")

    if log_callback:
        log_callback("🌊 Sintetizando olas suaves del océano en estudio local...")
    try:
        sr = 44100
        dur = 24.0
        n = int(sr * dur)
        t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
        rng = np.random.default_rng(88)
        noise = rng.normal(0.0, 1.0, n).astype(np.float32)
        # Envolvente de oleaje lento cada ~6 segundos (4 ciclos enteros en 24s)
        swell = 0.25 + 0.75 * (0.5 - 0.5 * np.cos(2.0 * np.pi * (t / 6.0))) ** 1.6
        surf = noise * swell * 0.28
        pcm = (np.clip(surf, -0.9, 0.9) * 32767.0).astype(np.int16)

        import wave
        tmp_wav = out_mp3.with_suffix(".wav")
        with wave.open(str(tmp_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(pcm.tobytes())
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(tmp_wav), "-af", "lowpass=f=1800,highpass=f=70,aecho=0.6:0.7:120:0.25", "-ac", "2", "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30
        )
        tmp_wav.unlink(missing_ok=True)
    except Exception as e_proc:
        print(f"[cozy] Error sintetizando océano local: {e_proc}")
    return out_mp3


def _synthesize_ambient_chord_track(out_mp3: Path, music_cat: str, seed_idx: int = 0) -> Path:
    """Fallback instrumental variado (progresión, duración y timbre distintos según music_cat y seed_idx)."""
    import wave
    sr = 44100
    rng = random.Random(200 + seed_idx * 37 + sum(ord(c) for c in music_cat))
    dur = float(rng.choice([34.0, 40.0, 46.0, 52.0]))
    n = int(sr * dur)

    scales = {
        "christmas_jazz": [
            [261.63, 329.63, 392.00, 493.88, 587.33],
            [220.00, 261.63, 329.63, 392.00, 493.88],
            [174.61, 220.00, 261.63, 329.63, 392.00],
            [196.00, 246.94, 293.66, 349.23, 440.00],
        ],
        "ocean_zen": [
            [293.66, 369.99, 440.00, 587.33],
            [246.94, 329.63, 392.00, 493.88],
            [196.00, 293.66, 369.99, 440.00],
            [220.00, 293.66, 329.63, 440.00],
        ],
        "cosmic_ambient": [
            [130.81, 196.00, 293.66, 392.00],
            [146.83, 220.00, 329.63, 440.00],
            [110.00, 164.81, 261.63, 329.63],
            [123.47, 196.00, 293.66, 369.99],
        ],
    }
    chords = list(scales.get(music_cat, [
        [220.00, 261.63, 329.63, 392.00],
        [174.61, 220.00, 261.63, 349.23],
        [130.81, 196.00, 261.63, 329.63],
        [196.00, 246.94, 293.66, 392.00],
    ]))
    rng.shuffle(chords)

    n_bars = rng.choice([8, 10, 12])
    sig = np.zeros(n, dtype=np.float32)
    step = dur / n_bars
    transpose = rng.choice([0.9438, 1.0, 1.0594])
    for i in range(n_bars):
        ch = [f * transpose for f in chords[i % len(chords)]]
        s0 = int(i * step * sr)
        s1 = min(n, int((i + 1) * step * sr + int(sr * 1.4)))
        seg_t = np.linspace(0.0, (s1 - s0) / sr, s1 - s0, endpoint=False, dtype=np.float32)
        env = np.minimum(seg_t / 0.14, 1.0) * np.exp(-seg_t * (0.40 + 0.05 * (seed_idx % 4)))
        chord_wave = np.zeros_like(seg_t)
        for k, f in enumerate(ch):
            delay_k = int(k * rng.uniform(0.07, 0.14) * sr)
            if delay_k < len(seg_t):
                sub_t = seg_t[delay_k:] - (delay_k / sr)
                w = (0.72 * np.sin(2 * np.pi * f * sub_t) + 0.16 * np.sin(2 * np.pi * f * 2 * sub_t)) * np.exp(-sub_t * 0.48) * np.minimum(sub_t / 0.05, 1.0)
                chord_wave[delay_k:] += w
        sig[s0:s1] += chord_wave * 0.16 * env

    sig = np.tanh(sig * 0.9) * 0.55
    fade = int(sr * 2.0)
    sig[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
    sig[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    pcm = (sig * 32767.0).astype(np.int16)

    tmp_wav = out_mp3.with_suffix(".wav")
    with wave.open(str(tmp_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(tmp_wav), "-af", "aecho=0.8:0.88:55:0.35,lowpass=f=3600", "-ac", "2", "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30
    )
    tmp_wav.unlink(missing_ok=True)
    return out_mp3


def generate_cozy_music_tracks(music_cat: str, custom_prompt: str = "", count: int = 4, log_callback=None) -> list[Path]:
    """Genera pistas musicales de calidad estudio 48kHz en assets/cozy_music/<music_cat> con Google Lyria 2 (fallback MusicGen)."""
    ensure_cozy_dirs()
    cat_dir = COZY_MUSIC_DIR / music_cat
    cat_dir.mkdir(parents=True, exist_ok=True)

    rep_token = os.getenv("REPLICATE_API_TOKEN", "").strip()
    base_prompt = (custom_prompt or "").strip()
    if not base_prompt:
        for th in COZY_THEMES.values():
            if th["music_cat"] == music_cat:
                base_prompt = th["music_prompt"]
                break
        if not base_prompt:
            base_prompt = "Warm soothing instrumental acoustic piano music for deep relaxation, slow expressive phrasing, studio recording"

    cat_styles = {
        "christmas_jazz": [
            f"{base_prompt}, warm grand piano trio, gentle walking upright bass, soft brushed snare rhythm, expressive festive jazz chords",
            f"{base_prompt}, intimate late night fireplace solo acoustic piano with subtle warm cello harmony, slow nostalgic Christmas swing",
            f"{base_prompt}, cozy vintage café Rhodes piano and muted tenor jazz guitar, subtle sleigh bell shimmer, steady gentle groove",
            f"{base_prompt}, gentle acoustic fingerstyle jazz guitar and warm felt piano duet, peaceful holiday evening melody",
            f"{base_prompt}, soft lush orchestral strings and warm jazzy piano ballad, comforting fireplace tempo",
        ],
        "relax_piano": [
            f"{base_prompt}, solo Steinway felt piano recorded close mic, warm wooden room acoustics, gentle melodic phrasing, 68 BPM",
            f"{base_prompt}, delicate neoclassical piano arpeggios with subtle warm cello sustained notes, peaceful sleep tempo",
            f"{base_prompt}, slow contemplative piano nocturne in major key, soft hammer felt tone, zero harshness",
            f"{base_prompt}, calm intimate piano lullaby with spacious warm reverb, soothing steady rhythm",
        ],
        "ocean_zen": [
            f"{base_prompt}, warm nylon string acoustic guitar fingerpicking with soft concert harp arpeggios, tranquil sunset breeze mood",
            f"{base_prompt}, peaceful coastal ambient guitar and gentle Rhodes electric piano chords, calm 70 BPM tide rhythm",
            f"{base_prompt}, serene Hawaiian-style slack-key acoustic guitar and warm soft pad harmonies, sunset serenity",
            f"{base_prompt}, minimalist calm acoustic piano and soft marimba overtones, peaceful coastal sunset",
        ],
        "lofi_fireplace": [
            f"{base_prompt}, mellow dusty Rhodes piano chords, gentle muted jazz guitar licks, warm slow boom-bap brushed groove 72 BPM",
            f"{base_prompt}, cozy late-night rainy study lo-fi felt piano and warm bassline, subtle soft snare groove",
            f"{base_prompt}, moody nocturnal ambient jazz-hop piano with soft cello harmony, calming steady tempo",
            f"{base_prompt}, intimate rainy café acoustic piano & warm vinyl lo-fi beat, slow relaxing progression",
        ],
    }
    variations = list(cat_styles.get(music_cat, [
        f"{base_prompt}, expressive warm acoustic piano lead and gentle subtle bass groove",
        f"{base_prompt}, intimate acoustic fingerpicked guitar with warm ambient cello textures",
        f"{base_prompt}, serene nocturnal minimalist piano chords, steady calming tempo",
        f"{base_prompt}, soft comforting studio chamber strings and felt piano duet",
    ]))
    random.shuffle(variations)
    created = []

    for i in range(max(1, min(6, int(count)))):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_p = cat_dir / f"cozy_lyria_{music_cat}_{ts}_{i+1:02d}.mp3"
        prompt_v = variations[i % len(variations)]
        ok = False
        if rep_token:
            import replicate
            import requests
            cli = replicate.Client(api_token=rep_token, timeout=150.0)
            # 1. Google Lyria 2 (Audio estudio 48kHz con ritmo, melodía y timbre real)
            for attempt in range(2):
                try:
                    if log_callback:
                        log_callback(f"🎼 Google Lyria 2 ({i+1}/{count}): componiendo pista de estudio '{music_cat}'...")
                    out = cli.run(
                        "google/lyria-2",
                        input={
                            "prompt": prompt_v,
                            "negative_prompt": "vocals, singing, lyrics, speech, harsh distortion, heavy metal, EDM, fast techno, jarring noise, out of tune",
                            "seed": random.randint(1, 999999),
                        },
                    )
                    audio_url = str(out[0] if isinstance(out, (list, tuple)) else out)
                    resp = requests.get(audio_url, timeout=90)
                    if resp.status_code == 200 and len(resp.content) > 50000:
                        raw_dl = out_p.with_suffix(".raw.audio")
                        raw_dl.write_bytes(resp.content)
                        d_actual = max(8.0, _ffprobe_duration(raw_dl) or 32.0)
                        fade_out = max(2.0, d_actual - 2.5)
                        subprocess.run(
                            [
                                "ffmpeg", "-y", "-i", str(raw_dl),
                                "-af", f"afade=t=in:st=0:d=1.6,afade=t=out:st={fade_out:.2f}:d=2.4,loudnorm=I=-16:TP=-1.5:LRA=8",
                                "-c:a", "libmp3lame", "-b:a", "224k", str(out_p)
                            ],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45
                        )
                        raw_dl.unlink(missing_ok=True)
                        ok = out_p.exists() and out_p.stat().st_size > 50000
                        if ok:
                            break
                except Exception as e_ly:
                    print(f"[cozy-lyria] Aviso intento {attempt+1} pista {i+1}: {e_ly}")
                    time.sleep(2.0)

            # 2. Fallback secundario: MusicGen Stereo Large
            if not ok:
                try:
                    if log_callback:
                        log_callback(f"🎹 Fallback MusicGen Stereo ({i+1}/{count}) para '{music_cat}'...")
                    out = cli.run(
                        "meta/musicgen:671ac645ce5e552cc63a54a2bbff63fcf798043055d2dac5fc9e36a837eedcfb",
                        input={"prompt": prompt_v, "output_format": "mp3", "duration": 30},
                    )
                    audio_url = str(out[0] if isinstance(out, (list, tuple)) else out)
                    resp = requests.get(audio_url, timeout=90)
                    if resp.status_code == 200 and len(resp.content) > 20000:
                        raw_dl = out_p.with_suffix(".raw.mp3")
                        raw_dl.write_bytes(resp.content)
                        d_actual = max(6.0, _ffprobe_duration(raw_dl) or 30.0)
                        fade_out = max(1.0, d_actual - 2.2)
                        subprocess.run(
                            ["ffmpeg", "-y", "-i", str(raw_dl), "-af", f"afade=t=in:st=0:d=1.5,afade=t=out:st={fade_out:.2f}:d=2.0", "-c:a", "libmp3lame", "-b:a", "192k", str(out_p)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45
                        )
                        raw_dl.unlink(missing_ok=True)
                        ok = out_p.exists() and out_p.stat().st_size > 20000
                except Exception as e_mg:
                    print(f"[cozy] Aviso MusicGen track {i+1}: {e_mg}")

        if not ok:
            if log_callback:
                log_callback(f"🎹 Componiendo respaldo armónico local ({i+1}/{count}) para '{music_cat}'...")
            _synthesize_ambient_chord_track(out_p, music_cat, seed_idx=int(time.time()) % 50 + i)
        if out_p.exists():
            created.append(out_p)
    return created


def build_cozy_audio_master(
    output_mp3: Path,
    duration_sec: int,
    music_cat: str,
    use_fire: bool = True,
    use_rain: bool = False,
    use_ocean: bool = False,
    music_vol: float = 0.72,
    fire_vol: float = 0.42,
    rain_vol: float = 0.28,
    ocean_vol: float = 0.34,
    custom_music_prompt: str = "",
    prefer_fresh_music: bool = False,
    warm_eq: bool = True,
    cancel_check=None,
    log_callback=None,
) -> tuple[Path, list[str]]:
    """Construye la mezcla de audio priorizando las pistas menos repetidas en cozy_brain.json."""
    ensure_cozy_dirs()
    cat_dir = COZY_MUSIC_DIR / music_cat
    tracks = sorted([f for f in cat_dir.iterdir() if f.is_file() and f.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg")])

    # Si está en auto/variedad y hay pocas pistas (<4) o ninguna, genera nuevas pistas inéditas con MusicGen
    if not tracks or (prefer_fresh_music and len(tracks) < 5):
        to_gen = 3 if not tracks else 2
        if log_callback:
            log_callback(f"🎵 Ampliando variedad musical en '{music_cat}' (+{to_gen} pistas únicas)...")
        new_tr = generate_cozy_music_tracks(music_cat, custom_prompt=custom_music_prompt, count=to_gen, log_callback=log_callback)
        tracks = sorted([f for f in cat_dir.iterdir() if f.is_file() and f.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg")]) or new_tr

    # Rotar pistas priorizando las menos usadas en videos previos (Variedad Real)
    brain = _load_cozy_brain()
    usage = brain.get("track_usage", {})
    rng = random.Random()

    def _track_priority(p: Path):
        return (int(usage.get(f"{music_cat}/{p.name}", 0)), rng.random())

    ordered_pool = sorted(tracks, key=_track_priority)
    used_names = []
    seq_tracks = []
    acc_dur = 0.0
    while acc_dur < duration_sec + 25.0:
        for tr in ordered_pool:
            d = _ffprobe_duration(tr)
            if d < 5.0:
                continue
            seq_tracks.append((tr, d))
            key_n = f"{music_cat}/{tr.name}"
            if key_n not in used_names:
                used_names.append(key_n)
            acc_dur += max(4.0, d - 3.0)
            if acc_dur >= duration_sec + 25.0:
                break
        rng.shuffle(ordered_pool)
        if not seq_tracks:
            break

    music_bed = output_mp3.with_name("_music_bed.m4a")
    if len(seq_tracks) == 1:
        tr, _ = seq_tracks[0]
        subprocess.run(
            ["ffmpeg", "-y", "-stream_loop", "-1", "-i", str(tr), "-t", f"{duration_sec}", "-c:a", "aac", "-b:a", "192k", str(music_bed)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120
        )
    else:
        norm_clips = []
        cache_norm = {}
        tmp_dir = output_mp3.parent / "_audio_tmp"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        for tr, d in seq_tracks:
            key = str(tr)
            if key not in cache_norm:
                n_out = tmp_dir / f"norm_{len(cache_norm):02d}.m4a"
                fade_out_st = max(1.0, d - 2.5)
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-i", str(tr),
                        "-af", f"afade=t=in:st=0:d=2.2,afade=t=out:st={fade_out_st:.2f}:d=2.5,loudnorm=I=-18:TP=-2:LRA=9",
                        "-ar", "44100", "-ac", "2", "-c:a", "aac", "-b:a", "192k", str(n_out)
                    ],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60
                )
                cache_norm[key] = n_out
            if cache_norm[key].exists():
                norm_clips.append(cache_norm[key])

        concat_txt = tmp_dir / "music_concat.txt"
        concat_txt.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in norm_clips), encoding="utf-8")
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-t", f"{duration_sec}", "-c:a", "copy", str(music_bed)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120
        )
        shutil.rmtree(tmp_dir, ignore_errors=True)

    inputs = ["-i", str(music_bed)]
    mus_fx = (
        f"[0:a]volume={music_vol:.2f},lowpass=f=6800,equalizer=f=220:t=q:w=1.2:g=1.5,acompressor=threshold=-18dB:ratio=2.2[mus]"
        if warm_eq else
        f"[0:a]volume={music_vol:.2f}[mus]"
    )
    filter_parts = [mus_fx]
    mix_labels = ["[mus]"]
    inp_idx = 1

    if use_fire:
        fire_p = ensure_fireplace_ambience(log_callback=log_callback)
        if fire_p.exists():
            inputs.extend(["-stream_loop", "-1", "-i", str(fire_p)])
            filter_parts.append(f"[{inp_idx}:a]atrim=0:{duration_sec},asetpts=PTS-STARTPTS,lowpass=f=5200,volume={fire_vol:.2f}[fire]")
            mix_labels.append("[fire]")
            inp_idx += 1

    if use_rain:
        rain_cand = COZY_MUSIC_DIR / "ambience" / "rain_window.mp3"
        if not rain_cand.exists():
            rain_cand = SFX_DIR / "el_rain_bed.mp3"
        if rain_cand.exists():
            inputs.extend(["-stream_loop", "-1", "-i", str(rain_cand)])
            filter_parts.append(f"[{inp_idx}:a]atrim=0:{duration_sec},asetpts=PTS-STARTPTS,volume={rain_vol:.2f}[rain]")
            mix_labels.append("[rain]")
            inp_idx += 1

    if use_ocean:
        ocean_p = ensure_ocean_ambience(log_callback=log_callback)
        if ocean_p.exists():
            inputs.extend(["-stream_loop", "-1", "-i", str(ocean_p)])
            filter_parts.append(f"[{inp_idx}:a]atrim=0:{duration_sec},asetpts=PTS-STARTPTS,volume={ocean_vol:.2f}[ocean]")
            mix_labels.append("[ocean]")
            inp_idx += 1

    if cancel_check and cancel_check():
        raise InterruptedError("Producción Cozy cancelada por el usuario.")

    n_mix = len(mix_labels)
    fc = ";".join(filter_parts) + f";{''.join(mix_labels)}amix=inputs={n_mix}:duration=first:normalize=0,afade=t=in:st=0:d=3,afade=t=out:st={max(1, duration_sec - 5)}:d=5[aout]"
    if log_callback:
        log_callback("🎧 Masterizando mezcla de audio continuo (Música + Ambiente)...")
    subprocess.run(
        ["ffmpeg", "-y", *inputs, "-filter_complex", fc, "-map", "[aout]", "-ar", "44100", "-ac", "2", "-c:a", "aac", "-b:a", "192k", str(output_mp3)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=max(120, int(duration_sec * 0.25))
    )
    music_bed.unlink(missing_ok=True)
    return output_mp3, used_names


def _compute_strict_outdoor_window_mask(frame_bgr: np.ndarray) -> np.ndarray:
    """Segmenta en 20ms y sin red ÚNICAMENTE los ventanales/paisaje exterior (cielo, montañas, pinos, lago).
    Usa crecimiento desde cielo/luz fría superior + exclusión de madera cálida y zona inferior de muebles."""
    import cv2
    h, w = frame_bgr.shape[:2]
    f_f = frame_bgr.astype(np.float32)
    b0, g0, r0 = f_f[:, :, 0], f_f[:, :, 1], f_f[:, :, 2]
    lum0 = 0.114 * b0 + 0.587 * g0 + 0.299 * r0
    yy_rel = np.arange(h)[:, None] / float(h)

    # 1. Cualquier madera cálida, ladrillo, pared iluminada o chimenea tiene Rojo dominante -> prohibido fuera de ventana
    is_cool_or_neutral = (b0 >= (r0 - 6.0))
    # 2. Zona exterior permitida: cielo/paisaje frío-neutro en el 63 % superior (evita sofás, mesas y alfombras)
    candidate_ext = (
        is_cool_or_neutral
        & (yy_rel < 0.63)
        & ((lum0 > 48.0) | ((b0 > r0 + 4.0) & (lum0 > 24.0)))
    ).astype(np.uint8)

    # 3. Semillas seguras en el exterior brillante superior (cielo/nieve) o tonos azul noche altos
    seeds = (
        ((lum0 > 118.0) & (b0 >= r0 - 4.0) & (yy_rel < 0.52))
        | ((b0 > r0 + 8.0) & (lum0 > 28.0) & (yy_rel < 0.48))
    ).astype(np.uint8)

    # Conectar solo regiones frías exteriores que tocan el paisaje/cielo (descarta reflejos aislados en sofás)
    num_labels, labels = cv2.connectedComponents(candidate_ext, connectivity=8)
    valid_labels = np.unique(labels[seeds > 0])
    valid_labels = valid_labels[valid_labels > 0]

    if len(valid_labels) > 0:
        ext_mask = np.isin(labels, valid_labels).astype(np.float32)
    else:
        ext_mask = ((lum0 > 125.0) & (b0 >= r0 - 2.0) & (yy_rel < 0.52)).astype(np.float32)

    # Encoger 2px para no sangrar sobre listones de ventana ni troncos interiores, luego borde suave de 3px
    ext_u8 = (ext_mask > 0.5).astype(np.uint8) * 255
    ext_eroded = cv2.erode(ext_u8, np.ones((3, 3), np.uint8), iterations=1).astype(np.float32) / 255.0
    return cv2.GaussianBlur(ext_eroded, (3, 3), 0)[..., None]


def _render_living_act_loop(
    img_path: Path,
    out_mp4: Path,
    loop_sec: float,
    width: int,
    height: int,
    weather: str,
    act_idx: int,
    has_fire: bool,
    fps: int = 24,
):
    """Fallback local realista: mantiene espacio BGR24 exacto (cero fuego azul), anima llamas internas y limita nieve/lluvia a ventanas exteriores."""
    import cv2

    im_rgb = Image.open(img_path).convert("RGB").resize((width, height), Image.Resampling.LANCZOS)
    base_bgr_u8 = cv2.cvtColor(np.array(im_rgb, dtype=np.uint8), cv2.COLOR_RGB2BGR)
    base_bgr = base_bgr_u8.astype(np.float32)

    # Máscara quirúrgica estricta de exterior/ventanas (cero partículas sobre sofás, paredes o techo)
    b_ch, g_ch, r_ch = base_bgr[:, :, 0], base_bgr[:, :, 1], base_bgr[:, :, 2]
    outdoor_mask = _compute_strict_outdoor_window_mask(base_bgr_u8)

    # Detectar núcleo real de llamas cálidas (naranja/dorado brillante dentro de la chimenea/velas)
    flame_raw = ((r_ch > 165.0) & (r_ch > g_ch * 1.12) & (r_ch > b_ch * 1.55)).astype(np.float32)
    flame_mask = cv2.GaussianBlur(flame_raw, (15, 15), 0)

    n_frames = int(loop_sec * fps)
    rng = np.random.default_rng(700 + act_idx * 91 + random.randint(1, 500))

    if weather == "snow":
        n_part = 220
        px = rng.uniform(0.0, 1.0, n_part)
        py = rng.uniform(0.0, 0.75, n_part)
        p_speed = rng.choice([1, 2], size=n_part, p=[0.7, 0.3])
        p_size = rng.integers(max(1, width // 760), max(3, width // 360), n_part)
        p_drift = rng.uniform(-0.03, 0.03, n_part)
    elif weather == "rain":
        n_part = 220
        px = rng.uniform(0.0, 1.0, n_part)
        py = rng.uniform(0.0, 0.80, n_part)
        p_speed = rng.choice([3, 4], size=n_part)
        p_len = rng.integers(max(14, height // 60), max(28, height // 32), n_part)
    else:
        n_part = 55
        px = rng.uniform(0.15, 0.88, n_part)
        py = rng.uniform(0.25, 0.90, n_part)
        p_speed = rng.choice([1, 2], size=n_part)
        p_size = rng.integers(max(1, width // 720), max(3, width // 360), n_part)

    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    fire_ambient_mask = np.exp(-(((xx - width * 0.65) / (width * 0.42)) ** 2 + ((yy - height * 0.68) / (height * 0.35)) ** 2))[..., None]
    has_flame_pixels = bool(np.sum(flame_raw) > 80)

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-an",
        str(out_mp4)
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for f_i in range(n_frames):
        phase = (2.0 * math.pi * f_i) / n_frames
        t_norm = f_i / n_frames

        zoom_amp = 0.010 if (act_idx % 2 == 0) else 0.008
        zoom = 1.0 + zoom_amp * (0.5 - 0.5 * math.cos(phase))
        cw, ch = int(width / zoom), int(height / zoom)
        x0 = (width - cw) // 2
        y0 = (height - ch) // 2
        crop = base_bgr[y0:y0 + ch, x0:x0 + cw]
        frame = cv2.resize(crop, (width, height), interpolation=cv2.INTER_LINEAR)

        # Animar llamas reales dentro de los píxeles de fuego detectados (oscilación vertical de calor y brillo)
        if has_fire and has_flame_pixels:
            dy_shift = np.sin(phase * 4.0 + yy * 0.045) * 2.8 * flame_mask
            dx_shift = np.cos(phase * 3.0 + xx * 0.05) * 1.8 * flame_mask
            map_x = np.clip(xx + dx_shift, 0, width - 1).astype(np.float32)
            map_y = np.clip(yy + dy_shift, 0, height - 1).astype(np.float32)
            frame = cv2.remap(frame, map_x, map_y, interpolation=cv2.INTER_LINEAR)

            glow = 0.06 * (0.6 * math.sin(phase * 4.0) + 0.4 * math.sin(phase * 9.0 + 1.1))
            warm = np.zeros_like(frame)
            warm[:, :, 2] = max(-10.0, glow * 260.0)   # Rojo (BGR)
            warm[:, :, 1] = max(-5.0, glow * 130.0)    # Verde
            frame = np.clip(frame + warm * fire_ambient_mask, 0, 255)

        out_bgr = frame.astype(np.uint8)
        part_layer = np.zeros_like(out_bgr)

        if weather == "snow":
            for k in range(n_part):
                cy = int(((py[k] + t_norm * p_speed[k]) % 1.0) * height)
                cx = int(((px[k] + 0.014 * math.sin(phase + k) + t_norm * p_drift[k]) % 1.0) * width)
                cv2.circle(part_layer, (cx, cy), int(p_size[k]), (245, 248, 255), -1, lineType=cv2.LINE_AA)
            part_soft = cv2.GaussianBlur(part_layer, (5, 5), 0).astype(np.float32)
            # Solo mostrar nieve a través del cristal/exterior (nunca encima de sillones oscuros o alfombra)
            out_bgr = np.clip(out_bgr.astype(np.float32) + part_soft * outdoor_mask * 0.58, 0, 255).astype(np.uint8)
        elif weather == "rain":
            for k in range(n_part):
                cy = int(((py[k] + t_norm * p_speed[k]) % 1.0) * height)
                cx = int(((px[k] + t_norm * 0.20) % 1.0) * width)
                L = int(p_len[k])
                cv2.line(part_layer, (cx, cy), (cx - max(2, L // 6), cy + L), (215, 226, 238), 1, lineType=cv2.LINE_AA)
            out_bgr = np.clip(out_bgr.astype(np.float32) + part_layer.astype(np.float32) * outdoor_mask * 0.42, 0, 255).astype(np.uint8)
        else:
            for k in range(n_part):
                cy = int(((py[k] - t_norm * p_speed[k]) % 1.0) * height)
                cx = int(((px[k] + 0.012 * math.sin(phase * 2 + k)) % 1.0) * width)
                col = (55, 165, 255) if has_fire else (150, 215, 255)  # BGR dorado/naranja
                cv2.circle(part_layer, (cx, cy), int(p_size[k]), col, -1, lineType=cv2.LINE_AA)
            mask_use = (flame_mask[..., None] * 0.9 + 0.15) if has_fire else outdoor_mask
            part_soft = cv2.GaussianBlur(part_layer, (5, 5), 0).astype(np.float32)
            out_bgr = np.clip(out_bgr.astype(np.float32) + part_soft * mask_use * 0.50, 0, 255).astype(np.uint8)

        proc.stdin.write(out_bgr.tobytes())

    proc.stdin.close()
    proc.wait(timeout=180)


def _build_cozy_i2v_motion_prompt(biome: str, weather: str, has_fire: bool, has_ocean: bool, has_rain: bool) -> str:
    """Construye prompt de movimiento realista para Image-to-Video (fuego real, olas, gaviotas, lluvia, nieve exterior)."""
    if has_ocean or biome == "beach_ocean_zen":
        return (
            "Static locked tripod camera, photorealistic real 4K coastal video. "
            "Gentle turquoise ocean waves roll steadily toward the sandy beach and break in soft white foam, "
            "a couple of seagulls glide gracefully across the distant sunset sky, sheer linen curtains sway subtly in sea breeze, "
            "furniture remains completely still, smooth seamless looping motion."
        )
    if has_rain or biome == "cozy_rain_indoor":
        parts = [
            "Static locked tripod camera, photorealistic 4K cinematic interior video.",
            "Realistic raindrops streak and slide down the window panes while distant wet trees and misty lights shimmer outdoors."
        ]
        if has_fire:
            parts.append("Warm orange flames flicker and dance naturally inside the fireplace with rising embers.")
        parts.append("Furniture, books and lamp stay completely stationary.")
        return " ".join(parts)
    if biome == "cosmic_sleep":
        parts = [
            "Static locked tripod camera, photorealistic 4K Arctic night video.",
            "Luminous emerald aurora borealis curtains ripple smoothly across the starry night sky outside the glass dome, light snow drifts outside."
        ]
        if has_fire:
            parts.append("Soft orange flames flicker gently inside the wood stove.")
        parts.append("Interior stays completely still.")
        return " ".join(parts)
    # Navidad / Invierno / Otoño / Cabaña
    parts = ["Locked static tripod camera, zero camera pan or zoom, photorealistic 4K architectural interior video with vivid natural motion."]
    if has_fire:
        parts.append("Bright roaring orange flames dance, lick upwards and flicker vigorously inside the stone fireplace with glowing crackling embers and warm dancing hearth light.")
    if weather == "snow":
        parts.append("Real gentle snowflakes drift softly outdoors ONLY outside through the tall glass windows while pine trees sway slightly.")
    elif weather in ("golden_dust", "embers") or biome == "autumn_forest":
        parts.append("Golden autumn tree branches sway briskly in the outdoor breeze, golden leaves drift past the glass windows, and ripples glisten visibly across the misty lake outside.")
    if has_rain or weather == "rain":
        parts.append("Steady rain creates visible water ripples across the outdoor lake and gentle raindrops trickle down the exterior glass windows.")
    if has_ocean:
        parts.append("Rolling ocean waves move and seagulls glide far outside over the water.")
    parts.append("Indoor armchair, sofa, guitar, rug and wooden beams remain completely rock-solid still.")
    return " ".join(parts)


def _render_ai_video_act_loop(
    img_path: Path,
    out_mp4: Path,
    width: int,
    height: int,
    motion_prompt: str,
    log_callback=None,
) -> bool:
    """Anima la fotografía del acto con Video Real IA (wan-2.2-i2v-fast con 1 reintento, sin last_image fijo para permitir movimiento vivo)."""
    rep_token = os.getenv("REPLICATE_API_TOKEN", "").strip()
    if not rep_token or not img_path.exists():
        return False
    try:
        import replicate
        import requests

        raw_mp4 = out_mp4.with_suffix(".i2v_raw.mp4")
        if log_callback:
            log_callback("🎬 Video Real IA (Wan 2.2 I2V): animando fuego real, olas/clima y movimiento vivo...")

        client = replicate.Client(api_token=rep_token, timeout=180.0)
        mod = client.models.get("wan-video/wan-2.2-i2v-fast")

        for attempt in range(2):
            try:
                with open(img_path, "rb") as f_start:
                    pred = client.predictions.create(
                        version=mod.latest_version,
                        input={
                            "image": f_start,
                            "prompt": motion_prompt,
                            "resolution": "720p",
                            "go_fast": True,
                            "interpolate_output": True,
                            "disable_safety_checker": True,
                        },
                    )
                for poll_i in range(140):
                    if pred.status in ("succeeded", "failed", "canceled"):
                        break
                    if log_callback and poll_i > 0 and poll_i % 12 == 0:
                        log_callback(f"⏳ Wan 2.2 IA en curso ({int(poll_i * 2.5)}s, estado: {pred.status})...")
                    time.sleep(2.5)
                    pred.reload()
                if pred.status != "succeeded" or not pred.output:
                    print(f"[cozy-i2v] Intento {attempt+1}/2 terminó en '{pred.status}': {pred.error}")
                    time.sleep(1.5)
                    continue

                output = pred.output
                vid_url = str(output[0] if isinstance(output, (list, tuple)) else output)
                resp = requests.get(vid_url, timeout=120)
                if resp.status_code != 200 or len(resp.content) < 50000:
                    continue
                raw_mp4.write_bytes(resp.content)

                # Escalar limpiamente a resolución objetivo (1080p/4K) y fps constante; make_seamless_circular_loop cierra el bucle después
                out_mp4.parent.mkdir(parents=True, exist_ok=True)
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-i", str(raw_mp4),
                        "-vf", f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},fps=24",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-an",
                        str(out_mp4)
                    ],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180
                )
                raw_mp4.unlink(missing_ok=True)
                if out_mp4.exists() and out_mp4.stat().st_size > 100000:
                    return True
            except Exception as exc_try:
                print(f"[cozy-i2v] Intento {attempt+1}/2 error ({str(exc_try)[:120]})")
                if log_callback and attempt == 0:
                    log_callback("⚠️ Reintentando Video Real IA Wan 2.2...")
                time.sleep(1.5)
        return False
    except Exception as e_i2v:
        print(f"[cozy-i2v] Fallback a animación física local ({str(e_i2v)[:140]})")
        return False


def _apply_post_fx_to_video_loop(
    video_mp4: Path,
    weather: str,
    biome: str,
    width: int,
    height: int,
):
    """Superpone nevada exterior realista en capas o destellos navideños suaves sobre el video IA (manteniendo llamas vivas intactas)."""
    if not video_mp4.exists() or (weather not in ("snow", "rain", "golden_dust") and biome != "christmas_winter"):
        return
    import cv2

    cap = cv2.VideoCapture(str(video_mp4))
    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok or fr is None:
            break
        frames.append(fr)
    cap.release()
    n_frames = len(frames)
    if n_frames < 8:
        return

    f0 = frames[0].astype(np.float32)
    b0, g0, r0 = f0[:, :, 0], f0[:, :, 1], f0[:, :, 2]
    yy_rel = (np.arange(height)[:, None] / float(height))
    outdoor_mask = _compute_strict_outdoor_window_mask(frames[0])

    # Detectar luces cálidas navideñas fuera de la chimenea (árbol + guirnaldas) para destello tenue
    xx_rel = (np.arange(width)[None, :] / float(width))
    tree_zone = (xx_rel < 0.72) & (yy_rel > 0.18) & (yy_rel < 0.80)
    warm_dots = np.argwhere((r0 > 205) & (g0 > 135) & (b0 < 120) & tree_zone)
    rng = np.random.default_rng(1225 + width)
    star_pts = []
    if biome == "christmas_winter" and len(warm_dots) > 20:
        sample_idx = rng.choice(len(warm_dots), size=min(22, len(warm_dots)), replace=False)
        star_pts = [(int(warm_dots[idx][1]), int(warm_dots[idx][0]), float(rng.uniform(0, 6.28))) for idx in sample_idx]

    # Copos de nieve finos/naturales visibles SOLO detrás del cristal (nunca puntos gigantes ni sobre sofás)
    n_flakes = 260 if weather == "snow" else (240 if weather == "rain" else 70)
    px = rng.uniform(0.0, 1.0, n_flakes)
    py = rng.uniform(0.0, 0.78, n_flakes)
    p_speed = rng.choice([1, 2], size=n_flakes, p=[0.6, 0.4])
    p_size = rng.integers(max(1, width // 760), max(3, width // 360), n_flakes)
    p_drift = rng.uniform(-0.04, 0.04, n_flakes)
    p_len = rng.integers(max(14, height // 55), max(28, height // 30), n_flakes)

    tmp_out = video_mp4.with_suffix(".fx_tmp.mp4")
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{width}x{height}", "-r", f"{fps:.2f}", "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-an",
        str(tmp_out)
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for f_i, fr in enumerate(frames):
        phase = (2.0 * math.pi * f_i) / n_frames
        t_norm = f_i / n_frames
        fx_layer = np.zeros_like(fr)

        if weather == "snow":
            for k in range(n_flakes):
                cy = int(((py[k] + t_norm * p_speed[k]) % 1.0) * height)
                cx = int(((px[k] + 0.016 * math.sin(phase + k) + t_norm * p_drift[k]) % 1.0) * width)
                cv2.circle(fx_layer, (cx, cy), int(p_size[k]), (248, 252, 255), -1, lineType=cv2.LINE_AA)
            fx_soft = cv2.GaussianBlur(fx_layer, (3, 3), 0).astype(np.float32)
            comp = np.clip(fr.astype(np.float32) + fx_soft * outdoor_mask * 0.65, 0, 255)
        elif weather == "rain":
            for k in range(n_flakes):
                cy = int(((py[k] + t_norm * (p_speed[k] + 1)) % 1.0) * height)
                cx = int(((px[k] + t_norm * 0.18) % 1.0) * width)
                L = int(p_len[k])
                cv2.line(fx_layer, (cx, cy), (cx - max(2, L // 6), cy + L), (218, 230, 245), 1, lineType=cv2.LINE_AA)
            comp = np.clip(fr.astype(np.float32) + fx_layer.astype(np.float32) * outdoor_mask * 0.50, 0, 255)
        else:
            for k in range(n_flakes):
                cy = int(((py[k] - t_norm * p_speed[k]) % 1.0) * height)
                cx = int(((px[k] + 0.012 * math.sin(phase * 2 + k)) % 1.0) * width)
                cv2.circle(fx_layer, (cx, cy), max(2, int(p_size[k]) - 1), (165, 225, 255), -1, lineType=cv2.LINE_AA)
            fx_soft = cv2.GaussianBlur(fx_layer, (5, 5), 0).astype(np.float32)
            comp = np.clip(fr.astype(np.float32) + fx_soft * 0.35, 0, 255)

        if star_pts:
            twinkle_layer = np.zeros_like(fr)
            for sx, sy, sp in star_pts:
                pulse = 0.5 + 0.5 * math.sin(phase * 2.0 + sp)
                rad = max(2, int(width // 420 * (0.7 + 0.8 * pulse)))
                cv2.circle(twinkle_layer, (sx, sy), rad, (125, 215, 255), -1, lineType=cv2.LINE_AA)
            tw_soft = cv2.GaussianBlur(twinkle_layer, (9, 9), 0).astype(np.float32)
            comp = np.clip(comp + tw_soft * 0.55, 0, 255)

        proc.stdin.write(comp.astype(np.uint8).tobytes())

    proc.stdin.close()
    proc.wait(timeout=180)
    if tmp_out.exists() and tmp_out.stat().st_size > 50000:
        tmp_out.replace(video_mp4)


def _generate_cozy_metadata(topic_name: str, theme_key: str, duration_min: int, weather: str, music_cat: str) -> dict:
    """Genera títulos SEO únicos sin clichés repetitivos, capítulos y tags adaptados al bioma real."""
    theme = COZY_THEMES.get(theme_key, COZY_THEMES["custom"])
    try:
        from modules.script import generate_gemini_content, safe_json_loads
        prompt = f"""Eres estratega SEO de YouTube para canales 4K de Ambiente, Relax y Música Instrumental (estilo Vintage Keys).
Para un video de {duration_min} minutos sobre el escenario: '{topic_name}' (Música: {MUSIC_CATEGORIES.get(music_cat, music_cat)}, Clima: {weather}).
REGLA ESTRICTA DE COHERENCIA: Título, descripción y tags deben coincidir 100 % con este escenario y esta música (nunca mezcles Navidad si es playa ni mar tropical si es montaña nevada). PROHIBIDO poner '#2', '#3' ni títulos genéricos clonados.
Responde SOLO JSON válido:
{{
  "title_en": "Atmospheric evocative English title <= 75 chars + 1 emoji",
  "title_es": "Título atmosférico evocador en español <= 75 chars + 1 emoji",
  "chapters": [
    "00:00 Warm Golden Arrival / Llegada al Atardecer",
    "{duration_min//4:02d}:00 Twilight Glow / Crepúsculo Cálido",
    "{duration_min//2:02d}:00 Deep Night Sanctuary / Noche Profunda",
    "{(duration_min*3)//4:02d}:00 Midnight Stillness / Calma Nocturna"
  ],
  "description_en": "3 cozy inviting paragraphs in English for reading, sleep & Smart TV background + chapter list + hashtags.",
  "description_es": "3 párrafos cálidos en español ideales para leer, estudiar o dormir + capítulos + hashtags.",
  "pinned_comment": "💬 Mensaje cálido invitando a comentar desde qué ciudad y hora escuchan esta velada.",
  "tags": ["15-20 accurate SEO tags matching this exact biome and music category"]
}}"""
        resp = generate_gemini_content(contents=prompt, json_mode=True, temperature=0.6, preferred_model="gemini-3.5-flash-lite", timeout=25.0)
        d = safe_json_loads(resp.text)
        if isinstance(d, dict) and d.get("title_en"):
            return d
    except Exception:
        pass

    return {
        "title_en": theme["title_hints_en"][0],
        "title_es": theme["title_hints_es"][0],
        "chapters": [
            "00:00 Atardecer Dorado",
            f"{duration_min // 4:02d}:00 Crepúsculo Cálido",
            f"{duration_min // 2:02d}:00 Noche Profunda",
            f"{(duration_min * 3) // 4:02d}:00 Calma Nocturna",
        ],
        "description_en": f"Enjoy a peaceful {duration_min}-minute atmosphere of {topic_name}. Ideal for reading, studying, or deep sleep.",
        "description_es": f"Disfruta {duration_min} minutos continuos de {topic_name} con música instrumental y atmósfera viva.",
        "pinned_comment": "🕯️ ¿Desde qué ciudad y a qué hora nos acompañas hoy? Cuéntanos en los comentarios.",
        "tags": ["cozy ambience", "relaxing instrumental", "sleep music", "study ambience", "4k background"],
    }


def _paint_flux_act_image(scene_desc: str, act_idx: int, act_title: str, act_light: str, out_jpg: Path):
    """Pinta un acto arquitectónico fotorrealista 16:9 con Flux Dev (respaldo Flux Schnell)."""
    from modules.images import generate_flux_image
    p_flux = (
        f"Shot on Hasselblad H6D-100c with 24mm f/4 lens, raw candid architectural photography of {scene_desc}. "
        f"Scene lighting & framing: {act_light}. "
        "Authentic natural wood grain, real woven wool textiles, optical glass reflections, crisp organic detail, "
        "realistic color grading, strictly NO CGI look, NO plastic sheen, NO cartoon, no people, no text, no watermark."
    )
    try:
        generate_flux_image(p_flux, out_jpg, model_name="black-forest-labs/flux-dev", aspect_ratio="16:9", raw_prompt=True)
    except Exception as e_dev:
        print(f"[cozy] Flux Dev fallback a Schnell: {e_dev}")
        generate_flux_image(p_flux, out_jpg, model_name="black-forest-labs/flux-schnell", aspect_ratio="16:9", raw_prompt=True)


def _export_mask_preview_png(bgr_img: np.ndarray, exterior_mask: np.ndarray, out_png: Path):
    """Guarda capa PNG RGBA cyan semitransparente para visualizar qué detectó Depth Anything V2 en el editor web."""
    h, w = exterior_mask.shape[:2]
    m2d = np.clip(exterior_mask[:, :, 0] if exterior_mask.ndim == 3 else exterior_mask, 0.0, 1.0)
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, 0] = 40
    rgba[:, :, 1] = 215
    rgba[:, :, 2] = 255
    rgba[:, :, 3] = (m2d * 135.0).astype(np.uint8)
    Image.fromarray(rgba, mode="RGBA").save(out_png)


def prepare_cozy_draft_preview(
    theme_key: str = "christmas_cabin",
    custom_scene: str = "",
    music_cat: str = "",
    weather: str = "",
    use_fire: bool | None = None,
    use_rain: bool | None = None,
    use_ocean: bool | None = None,
    auto_mode: bool = False,
    log_callback=None,
) -> dict:
    """PASO 1 DEL EDITOR PRO: Pinta los 4 actos y calcula el Mapa de Profundidad IA (Depth Anything V2) para previsualizar antes de renderizar 1h."""
    import cv2
    from modules.cozy_depth_fx import build_depth_and_masks

    ensure_cozy_dirs()
    eff_music_prompt = ""
    if auto_mode:
        concept = generate_auto_coherent_concept(log_callback=log_callback)
        theme_key = concept["theme_key"]
        custom_scene = concept["custom_scene"]
        eff_music_cat = concept["music_cat"]
        eff_weather = concept["weather"]
        eff_fire = concept["use_fire"]
        eff_rain = concept["use_rain"]
        eff_ocean = concept["use_ocean"]
        eff_biome = concept["biome"]
        eff_music_prompt = concept.get("music_prompt") or ""
        label_base = concept["label"]
        th = COZY_THEMES.get(theme_key, COZY_THEMES["custom"])
        scene_desc = (custom_scene or "").strip() or th["scene_base"]
    else:
        th = COZY_THEMES.get(theme_key, COZY_THEMES["custom"])
        scene_desc = (custom_scene or "").strip() or th["scene_base"]
        label_base = (custom_scene[:40] if custom_scene else th["name"])
        eff_music_prompt = th["music_prompt"]
        coh = validate_cozy_coherence(
            theme_key=theme_key,
            scene_text=scene_desc,
            music_cat=music_cat or th["music_cat"],
            weather=weather or th["weather"],
            use_fire=th["default_fire"] if use_fire is None else bool(use_fire),
            use_rain=th["default_rain"] if use_rain is None else bool(use_rain),
            use_ocean=th["default_ocean"] if use_ocean is None else bool(use_ocean),
            log_callback=log_callback,
        )
        eff_music_cat = coh["music_cat"]
        eff_weather = coh["weather"]
        eff_fire = coh["use_fire"]
        eff_rain = coh["use_rain"]
        eff_ocean = coh["use_ocean"]
        eff_biome = coh["biome"]

    slug = re.sub(r"[^a-z0-9]+", "-", f"cozy-{eff_biome[:12]}-{datetime.now().strftime('%H%M%S')}".lower()).strip("-")
    draft_id = f"{datetime.now().strftime('%Y-%m-%d')}_{slug}"
    work_dir = COZY_WORK_DIR / draft_id
    work_dir.mkdir(parents=True, exist_ok=True)

    for idx_act, (act_title, act_light) in enumerate(_ACT_LIGHTING):
        img_p = work_dir / f"act_{idx_act+1}.jpg"
        if not (img_p.exists() and img_p.stat().st_size > 20000):
            if log_callback:
                log_callback(f"📸 Pintando Acto {idx_act+1}/4 ({act_title}) en Flux Dev...", 15 + idx_act * 18)
            _paint_flux_act_image(scene_desc, idx_act, act_title, act_light, img_p)

    if log_callback:
        log_callback("🧠 Analizando profundidad 3D de la escena con Depth Anything V2...", 88)
    act1_bgr = cv2.resize(cv2.imread(str(work_dir / "act_1.jpg")), (1280, 720))
    masks = build_depth_and_masks(act1_bgr)
    mask_png = work_dir / "act_1_depth_overlay.png"
    _export_mask_preview_png(act1_bgr, masks["exterior_mask"], mask_png)

    draft_meta = {
        "draft_id": draft_id,
        "theme_key": theme_key,
        "custom_scene": custom_scene,
        "scene_desc": scene_desc,
        "label_base": label_base,
        "biome": eff_biome,
        "music_cat": eff_music_cat,
        "weather": eff_weather,
        "use_fire": eff_fire,
        "use_rain": eff_rain,
        "use_ocean": eff_ocean,
        "music_prompt": eff_music_prompt,
    }
    (work_dir / "draft_meta.json").write_text(json.dumps(draft_meta, ensure_ascii=False, indent=2), encoding="utf-8")
    if log_callback:
        log_callback("✅ Escena y Mapa de Profundidad listos para ajustar o renderizar.", 100)
    return draft_meta


def render_cozy_preview_clip(
    draft_id: str,
    weather: str = "",
    use_fire: bool | None = None,
    snow_intensity: float = 0.70,
    fire_bounce: float = 0.65,
    mist_strength: float = 0.45,
    parallax_strength: float = 0.35,
    user_paint_b64: str | None = None,
) -> Path:
    """Genera una vista previa instantánea de 5 segundos en 720p con Depth Anything V2 y los pinceles/sliders del Editor."""
    from modules.cozy_depth_fx import render_depth_composite_video

    work_dir = COZY_WORK_DIR / draft_id
    meta_p = work_dir / "draft_meta.json"
    if not meta_p.exists():
        raise FileNotFoundError(f"No existe borrador Cozy '{draft_id}'")
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    if user_paint_b64:
        (work_dir / "user_paint_mask.txt").write_text(user_paint_b64, encoding="utf-8")
    elif (work_dir / "user_paint_mask.txt").exists():
        user_paint_b64 = (work_dir / "user_paint_mask.txt").read_text(encoding="utf-8")

    preview_mp4 = work_dir / "preview_5s.mp4"
    render_depth_composite_video(
        source_path=work_dir / "act_1.jpg",
        out_mp4=preview_mp4,
        width=1280,
        height=720,
        weather=weather or meta.get("weather", "snow"),
        biome=meta.get("biome", "christmas_winter"),
        has_fire=meta.get("use_fire", True) if use_fire is None else bool(use_fire),
        snow_intensity=float(snow_intensity),
        fire_bounce_strength=float(fire_bounce),
        mist_strength=float(mist_strength),
        parallax_strength=float(parallax_strength),
        loop_sec=5.0,
        fps=24,
        user_paint_b64=user_paint_b64,
    )
    return preview_mp4


def produce_cozy_video(
    theme_key: str = "christmas_cabin",
    custom_scene: str = "",
    music_cat: str = "",
    duration_minutes: int = 60,
    resolution: str = "1080p",
    weather: str = "",
    use_fire: bool | None = None,
    use_rain: bool | None = None,
    use_ocean: bool | None = None,
    music_vol: float = 0.72,
    fire_vol: float = 0.42,
    rain_vol: float = 0.28,
    ocean_vol: float = 0.34,
    auto_mode: bool = False,
    use_ai_video: bool = True,
    custom_music_prompt: str = "",
    draft_id: str = "",
    user_paint_b64: str | None = None,
    snow_intensity: float = 0.70,
    fire_bounce: float = 0.65,
    mist_strength: float = 0.45,
    parallax_strength: float = 0.35,
    warm_eq: bool = True,
    cancel_check=None,
    log_callback=print,
) -> Path:
    """Orquesta un Cuadro Vivo Cozy con Depth Anything V2, Pincel manual, Loop SSIM sin saltos y Audio Warm EQ."""
    ensure_cozy_dirs()
    from modules.cozy_depth_fx import make_seamless_circular_loop, render_depth_composite_video

    def _log(msg, pct=None):
        if log_callback:
            try:
                log_callback(msg, pct)
            except TypeError:
                log_callback(msg)

    eff_music_prompt = custom_music_prompt
    reuse_work_dir = None
    if draft_id and (COZY_WORK_DIR / draft_id / "draft_meta.json").exists():
        reuse_work_dir = COZY_WORK_DIR / draft_id
        dm = json.loads((reuse_work_dir / "draft_meta.json").read_text(encoding="utf-8"))
        theme_key = dm.get("theme_key", theme_key)
        custom_scene = dm.get("custom_scene", custom_scene)
        scene_desc = dm.get("scene_desc", "")
        label_base = dm.get("label_base", "Cozy Draft")
        eff_biome = dm.get("biome", "christmas_winter")
        eff_music_cat = music_cat or dm.get("music_cat", "christmas_jazz")
        eff_weather = weather or dm.get("weather", "snow")
        eff_fire = dm.get("use_fire", True) if use_fire is None else bool(use_fire)
        eff_rain = dm.get("use_rain", False) if use_rain is None else bool(use_rain)
        eff_ocean = dm.get("use_ocean", False) if use_ocean is None else bool(use_ocean)
        eff_music_prompt = eff_music_prompt or dm.get("music_prompt", "")
        if not user_paint_b64 and (reuse_work_dir / "user_paint_mask.txt").exists():
            user_paint_b64 = (reuse_work_dir / "user_paint_mask.txt").read_text(encoding="utf-8")
        coh = validate_cozy_coherence(
            theme_key=theme_key, scene_text=scene_desc, music_cat=eff_music_cat,
            weather=eff_weather, use_fire=eff_fire, use_rain=eff_rain, use_ocean=eff_ocean,
            log_callback=lambda m: _log(m, 4),
        )
        eff_music_cat, eff_weather, eff_fire, eff_rain, eff_ocean, eff_biome = (
            coh["music_cat"], coh["weather"], coh["use_fire"], coh["use_rain"], coh["use_ocean"], coh["biome"]
        )
    elif auto_mode:
        concept = generate_auto_coherent_concept(log_callback=lambda m: _log(m, 4))
        theme_key = concept["theme_key"]
        custom_scene = concept["custom_scene"]
        eff_music_cat = concept["music_cat"]
        eff_weather = concept["weather"]
        eff_fire = concept["use_fire"]
        eff_rain = concept["use_rain"]
        eff_ocean = concept["use_ocean"]
        eff_biome = concept["biome"]
        eff_music_prompt = concept.get("music_prompt") or eff_music_prompt
        label_base = concept["label"]
        th = COZY_THEMES.get(theme_key, COZY_THEMES["custom"])
        scene_desc = (custom_scene or "").strip() or th["scene_base"]
    else:
        th = COZY_THEMES.get(theme_key, COZY_THEMES["custom"])
        scene_desc = (custom_scene or "").strip() or th["scene_base"]
        label_base = (custom_scene[:40] if custom_scene else th["name"])
        eff_music_prompt = eff_music_prompt or th["music_prompt"]
        coh = validate_cozy_coherence(
            theme_key=theme_key,
            scene_text=scene_desc,
            music_cat=music_cat or th["music_cat"],
            weather=weather or th["weather"],
            use_fire=th["default_fire"] if use_fire is None else bool(use_fire),
            use_rain=th["default_rain"] if use_rain is None else bool(use_rain),
            use_ocean=th["default_ocean"] if use_ocean is None else bool(use_ocean),
            log_callback=lambda m: _log(m, 4),
        )
        eff_music_cat = coh["music_cat"]
        eff_weather = coh["weather"]
        eff_fire = coh["use_fire"]
        eff_rain = coh["use_rain"]
        eff_ocean = coh["use_ocean"]
        eff_biome = coh["biome"]

    dur_sec = max(60, int(duration_minutes) * 60)
    width, height = (3840, 2160) if str(resolution).lower() == "4k" else (1920, 1080)
    slug = re.sub(r"[^a-z0-9]+", "-", f"cozy-{eff_biome[:12]}-{datetime.now().strftime('%H%M%S')}".lower()).strip("-")
    date_prefix = datetime.now().strftime("%Y-%m-%d")
    out_folder = LISTOS_ES_DIR / f"{date_prefix}_{slug}"
    out_folder.mkdir(parents=True, exist_ok=True)
    work_dir = reuse_work_dir or (COZY_WORK_DIR / f"{date_prefix}_{slug}")
    work_dir.mkdir(parents=True, exist_ok=True)

    _log(f"🕯️ [Cozy Studio Pro]: '{label_base}' ({duration_minutes}m | {resolution.upper()} | Música: {eff_music_cat} | Clima: {eff_weather})", 6)

    # 1. 4 Actos Evolutivos (Flux Dev) + Video Real IA con bucle circular + Depth Anything V2 multicapa
    act_images = []
    act_loops = []
    motion_prompt = _build_cozy_i2v_motion_prompt(eff_biome, eff_weather, eff_fire, eff_ocean, eff_rain)
    for idx_act, (act_title, act_light) in enumerate(_ACT_LIGHTING):
        if cancel_check and cancel_check():
            raise InterruptedError("Producción Cozy cancelada.")
        img_p = work_dir / f"act_{idx_act+1}.jpg"
        if not (img_p.exists() and img_p.stat().st_size > 20000):
            _log(f"📸 Fotografiando Acto {idx_act+1}/4 ({act_title}) en fotorrealismo 8K (Flux Dev)...", 10 + idx_act * 10)
            _paint_flux_act_image(scene_desc, idx_act, act_title, act_light, img_p)
        act_images.append(img_p)

        loop_mp4 = work_dir / f"act_loop_{idx_act+1}.mp4"
        i2v_raw = work_dir / f"act_i2v_{idx_act+1}.mp4"
        i2v_seam = work_dir / f"act_i2v_seam_{idx_act+1}.mp4"
        i2v_ok = False
        if use_ai_video:
            _log(f"🎬 Video Real IA Acto {idx_act+1}/4 (fuego vivo / olas / gaviotas)...", 13 + idx_act * 10)
            i2v_ok = _render_ai_video_act_loop(
                img_p, i2v_raw, width=width, height=height,
                motion_prompt=motion_prompt, log_callback=lambda m: _log(m, 14 + idx_act * 10)
            )
            if i2v_ok:
                seam_src = i2v_seam if make_seamless_circular_loop(i2v_raw, i2v_seam, fade_sec=0.85) else i2v_raw
                _log(f"🧠 Aplicando Depth Anything V2 + clima exterior + rebote fuego al Acto {idx_act+1}/4...", 16 + idx_act * 10)
                render_depth_composite_video(
                    source_path=seam_src,
                    out_mp4=loop_mp4,
                    width=width,
                    height=height,
                    weather=eff_weather,
                    biome=eff_biome,
                    has_fire=eff_fire,
                    snow_intensity=float(snow_intensity),
                    fire_bounce_strength=float(fire_bounce),
                    mist_strength=float(mist_strength),
                    parallax_strength=0.0,
                    user_paint_b64=user_paint_b64,
                )
                i2v_raw.unlink(missing_ok=True)
                i2v_seam.unlink(missing_ok=True)
        if not i2v_ok:
            _log(f"✨ Renderizando Parallax 2.5D Depth Anything V2 + clima del Acto {idx_act+1}/4...", 15 + idx_act * 10)
            render_depth_composite_video(
                source_path=img_p,
                out_mp4=loop_mp4,
                width=width,
                height=height,
                weather=eff_weather,
                biome=eff_biome,
                has_fire=eff_fire,
                snow_intensity=float(snow_intensity),
                fire_bounce_strength=float(fire_bounce),
                mist_strength=float(mist_strength),
                parallax_strength=float(parallax_strength),
                loop_sec=8.0,
                fps=24,
                user_paint_b64=user_paint_b64,
            )
        act_loops.append(loop_mp4)

    if cancel_check and cancel_check():
        raise InterruptedError("Producción Cozy cancelada.")

    # 2. Miniatura limpia 16:9
    thumb_src = act_images[2] if len(act_images) > 2 else act_images[0]
    thumb_out = out_folder / "MINIATURA_A.jpg"
    im_tb = Image.open(thumb_src).convert("RGB").resize((1280, 720), Image.Resampling.LANCZOS)
    im_tb = ImageEnhance.Contrast(im_tb).enhance(1.06)
    im_tb = ImageEnhance.Color(im_tb).enhance(1.08)
    im_tb.save(thumb_out, "JPEG", quality=95)

    # 3. Audio Maestro rotando pistas menos repetidas + Warm Relax EQ
    _log("🎵 Construyendo mezcla musical estudio (Warm EQ + rotación anti-repetición)...", 58)
    audio_master = work_dir / "cozy_audio_master.m4a"
    _, used_tracks = build_cozy_audio_master(
        audio_master, duration_sec=dur_sec, music_cat=eff_music_cat,
        use_fire=eff_fire, use_rain=eff_rain, use_ocean=eff_ocean,
        music_vol=music_vol, fire_vol=fire_vol, rain_vol=rain_vol, ocean_vol=ocean_vol,
        custom_music_prompt=eff_music_prompt, prefer_fresh_music=auto_mode, warm_eq=warm_eq,
        cancel_check=cancel_check, log_callback=lambda m: _log(m, 65)
    )

    if cancel_check and cancel_check():
        raise InterruptedError("Producción Cozy cancelada.")

    # 4. Ensamblaje maestro sin recodificar (-c:v copy) usando duración real medida de cada bucle
    _log(f"🎬 Ensamblando video de {duration_minutes} min ({resolution.upper()})...", 80)
    sec_per_act = dur_sec / max(1, len(act_loops))
    concat_lines = []
    total_base_dur = 0.0
    for lp in act_loops:
        lp_dur = max(1.0, _ffprobe_duration(lp) or 5.0)
        total_base_dur += lp_dur
        reps_this = max(1, int(math.ceil(sec_per_act / lp_dur)))
        lp_abs = lp.resolve().as_posix()
        for _ in range(reps_this):
            concat_lines.append(f"file '{lp_abs}'")
    concat_file = work_dir / "video_concat.txt"
    concat_file.write_text("\n".join(concat_lines), encoding="utf-8")

    live_loop_out = out_folder / "LIVE_LOOP_BASE.mp4"
    base_concat = work_dir / "base_4acts.txt"
    base_concat.write_text("\n".join(f"file '{lp.resolve().as_posix()}'" for lp in act_loops), encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(base_concat), "-i", str(audio_master),
         "-map", "0:v:0", "-map", "1:a:0", "-t", f"{total_base_dur:.2f}", "-c:v", "copy", "-c:a", "copy", "-movflags", "+faststart", str(live_loop_out)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90
    )

    final_video = out_folder / "VIDEO.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-i", str(audio_master),
         "-map", "0:v:0", "-map", "1:a:0", "-t", str(dur_sec), "-c:v", "copy", "-c:a", "copy", "-movflags", "+faststart", str(final_video)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=max(180, int(dur_sec * 0.15))
    )

    # 5. Ficha SEO y registro en Cerebro Cozy propio (sin tocar Monopolio Cero)
    _log("📦 Generando ficha SEO y actualizando memoria de variedad Cozy...", 94)
    meta = _generate_cozy_metadata(label_base, theme_key, duration_minutes, eff_weather, eff_music_cat)
    chap_block = "\n".join(meta.get("chapters", []))
    tags_line = ", ".join(meta.get("tags", []))
    (out_folder / "FICHA_YOUTUBE_COPIAR.txt").write_text(
        f"TÍTULO RECOMENDADO (EN / GLOBAL):\n{meta.get('title_en')}\n\n"
        f"TÍTULO ALTERNATIVO (ES):\n{meta.get('title_es')}\n\n"
        f"CAPÍTULOS:\n{chap_block}\n\n"
        f"DESCRIPCIÓN (EN):\n{meta.get('description_en')}\n\n"
        f"DESCRIPCIÓN (ES):\n{meta.get('description_es')}\n\n"
        f"COMENTARIO FIJADO:\n{meta.get('pinned_comment')}\n\n"
        f"ETIQUETAS / TAGS:\n{tags_line}\n",
        encoding="utf-8"
    )
    (out_folder / "SUBIR_A_YOUTUBE.md").write_text(
        f"# {meta.get('title_en')}\n\n- **Bioma:** `{eff_biome}` | **Música:** `{eff_music_cat}` | **Clima:** `{eff_weather}`\n"
        f"- **Video:** `VIDEO.mp4`\n- **Live Loop:** `LIVE_LOOP_BASE.mp4`\n- **Miniatura:** `MINIATURA_A.jpg`\n\n## Capítulos\n{chap_block}\n",
        encoding="utf-8"
    )
    (out_folder / "GUION_COMPLETO.txt").write_text(f"[COZY STUDIO — {label_base}]\nBioma: {eff_biome} | Música: {eff_music_cat} | Clima: {eff_weather}\n\n{chap_block}\n", encoding="utf-8")
    (out_folder / "cozy_meta.json").write_text(json.dumps({
        "theme_key": theme_key, "biome": eff_biome, "duration_minutes": duration_minutes,
        "resolution": resolution, "weather": eff_weather, "music_cat": eff_music_cat,
        "use_fire": eff_fire, "use_rain": eff_rain, "use_ocean": eff_ocean, **meta
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    # Registrar en cozy_brain.json para garantizar rotación futura de escenarios y canciones
    brain = _load_cozy_brain()
    brain["history"].append({
        "date": datetime.now().isoformat(),
        "folder": out_folder.name,
        "biome": eff_biome,
        "label": label_base,
        "music_cat": eff_music_cat,
        "weather": eff_weather,
        "tracks_used": used_tracks,
    })
    brain["history"] = brain["history"][-60:]
    for tr_k in used_tracks:
        brain["track_usage"][tr_k] = int(brain["track_usage"].get(tr_k, 0)) + 1
    _save_cozy_brain(brain)

    if final_video.exists() and final_video.stat().st_size > 500000:
        for tmp_f in (audio_master, *act_loops):
            try:
                tmp_f.unlink(missing_ok=True)
            except Exception:
                pass

    _log(f"🎉 ¡CUADRO COZY COMPLETADO ({duration_minutes} min)! Carpeta: {out_folder.name}", 100)
    return final_video


def start_youtube_rtmp_stream(video_path: Path, stream_key: str) -> subprocess.Popen:
    """Lanza emisión EN VIVO en bucle infinito hacia YouTube Live (RTMP)."""
    clean_key = (stream_key or "").strip()
    if not clean_key:
        raise ValueError("Debes ingresar tu Clave de Transmisión (Stream Key) de YouTube Live.")
    if not video_path.exists():
        raise FileNotFoundError(f"No existe el archivo de video para transmitir: {video_path}")

    rtmp_url = f"rtmps://a.rtmp.youtube.com/live2/{clean_key}"
    cmd = [
        "ffmpeg", "-re", "-stream_loop", "-1", "-i", str(video_path),
        "-c:v", "libx264", "-preset", "veryfast", "-b:v", "4500k", "-maxrate", "4500k", "-bufsize", "9000k",
        "-pix_fmt", "yuv420p", "-g", "48",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
        "-f", "flv", rtmp_url
    ]
    return subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
