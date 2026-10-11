"""Expansión y Purga del Banco Musical de Monopolio Cero.
Descarga pistas cinematográficas de alta tensión, misterio, drama corporativo y crimen desde Mixkit.
Elimina automáticamente cualquier pista de trap, deportes, autoayuda o ritmos alegres.
"""

import json
import os
import re
import ssl
import sys
import time
import urllib.request
from pathlib import Path

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parents[1]
LIB_DIR = ROOT / "assets" / "music_library"
CATALOG_FILE = LIB_DIR / "catalog.json"
MIXKIT_BASE = "https://mixkit.co"
SSL_CTX = ssl._create_unverified_context()
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

# Categorías cinematográficas auténticas de Monopolio Cero
NOIR_CATEGORIES = {
    "tension_suspense": {
        "pages": [
            "/free-stock-music/mood/dark/",
            "/free-stock-music/mood/suspenseful/",
            "/free-stock-music/mood/ominous/",
            "/free-stock-music/mood/tension/",
            "/free-stock-music/mood/menacing/",
            "/free-stock-music/tag/thriller/",
        ],
        "allow_genres": {"film score", "atmospheres", "ambient", "sound elements", "classical", "minimalism", "drone music"},
        "deny_keywords": ["happy", "dance", "upbeat", "trap", "game", "sport", "fun", "party", "cheerful", "uplifting", "hip hop"],
        "max_tracks": 15
    },
    "investigation_mystery": {
        "pages": [
            "/free-stock-music/tag/mystery/",
            "/free-stock-music/tag/investigation/",
            "/free-stock-music/tag/crime/",
            "/free-stock-music/tag/underwater/",
            "/free-stock-music/atmospheres/",
        ],
        "allow_genres": {"film score", "atmospheres", "ambient", "minimalism", "classical", "electronica", "downtempo"},
        "deny_keywords": ["pop", "trap", "party", "fun", "sports", "cheerful", "dance", "reggae", "fest"],
        "max_tracks": 15
    },
    "climax_crisis_fall": {
        "pages": [
            "/free-stock-music/percussion-trailer/",
            "/free-stock-music/trailer-music/",
            "/free-stock-music/tag/trailer/",
            "/free-stock-music/mood/aggressive/",
            "/free-stock-music/mood/propulsive/",
        ],
        "allow_genres": {"percussion trailer", "trailer music", "film score", "orchestral hybrid", "march & military"},
        "deny_keywords": ["party", "dance", "funky", "trap", "game", "kids", "happy", "summer", "groove"],
        "max_tracks": 12
    },
    "tech_cyber_power": {
        "pages": [
            "/free-stock-music/mood/futuristic/",
            "/free-stock-music/mood/mechanical/",
            "/free-stock-music/tag/technology/",
            "/free-stock-music/synthwave/",
        ],
        "allow_genres": {"electronica", "synthwave", "ambient", "film score", "atmospheres", "minimalism"},
        "deny_keywords": ["edm", "party", "house", "club", "happy", "trap", "summer", "carnival", "funky"],
        "max_tracks": 12
    }
}

def fetch_page(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, context=SSL_CTX, timeout=15) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def extract_tracks_from_html(html):
    tracks = []
    pattern = r'<script\s+type="application/ld\+json">(.*?)</script>'
    for match in re.finditer(pattern, html, re.DOTALL):
        try:
            data = json.loads(match.group(1))
            graph = data.get("@graph", [data])
            for item in graph:
                if item.get("@type") == "ItemList":
                    for elem in item.get("itemListElement", []):
                        if elem.get("@type") == "MusicRecording" and elem.get("url"):
                            name = elem.get("name", "Unknown")
                            genre = elem.get("genre", "Unknown")
                            url = elem["url"]
                            tracks.append({
                                "name": name,
                                "genre": genre,
                                "url": url
                            })
        except Exception:
            continue
    return tracks

def sanitize_filename(name):
    name = re.sub(r"[^\w\s-]", "", name).strip()
    name = re.sub(r"\s+", "_", name).lower()
    return name[:40]

def main():
    print("=" * 70)
    print("🎵 EXPANSIÓN DE BANCO MUSICAL NOIR PARA MONOPOLIO CERO")
    print("=" * 70)

    # 1. Purga de pistas inapropiadas
    banned_stems = [
        "short_sports_highlights_drive",
        "short_epic_games_trap",
        "short_uplifting_bass_flow",
        "short_power_punch_ley",
        "short_daredevil_climb",
        "sports_highlights",
        "epic_games",
        "uplifting_bass",
        "wedding_music"
    ]
    print("\n🧹 1. Purgando pistas incompatibles con el canal...")
    purged_count = 0
    for mp3_f in LIB_DIR.glob("**/*.mp3"):
        if any(b in mp3_f.name.lower() for b in banned_stems):
            print(f"   🗑️ Eliminando pista fuera de tono: {mp3_f.name}")
            mp3_f.unlink(missing_ok=True)
            purged_count += 1
    print(f"   Total pistas fuera de tono eliminadas: {purged_count}")

    # 2. Descargar pistas nuevas de Mixkit
    print("\n📥 2. Buscando y descargando nuevas pistas cinematográficas oscuras...")
    downloaded_total = 0

    for cat_name, cat_cfg in NOIR_CATEGORIES.items():
        cat_dir = LIB_DIR / cat_name
        cat_dir.mkdir(parents=True, exist_ok=True)
        existing_names = {f.name.lower() for f in cat_dir.glob("*.mp3")}
        allow_g = cat_cfg["allow_genres"]
        deny_kw = cat_cfg["deny_keywords"]
        max_t = cat_cfg["max_tracks"]

        print(f"\n📁 Categoría: [{cat_name}]")
        cat_downloaded = 0

        for page in cat_cfg["pages"]:
            if cat_downloaded >= max_t:
                break
            page_url = MIXKIT_BASE + page
            try:
                html = fetch_page(page_url)
                tracks = extract_tracks_from_html(html)
                for t in tracks:
                    if cat_downloaded >= max_t:
                        break
                    t_name = t["name"]
                    t_genre = t["genre"].lower()
                    t_url = t["url"]

                    # Filtrar por género y palabras prohibidas
                    if t_genre not in allow_g:
                        continue
                    if any(dk in t_name.lower() for dk in deny_kw):
                        continue

                    safe_title = sanitize_filename(t_name)
                    fname = f"{cat_name[:4]}_{safe_title}.mp3"
                    dest_path = cat_dir / fname

                    if dest_path.exists() and dest_path.stat().st_size > 50000:
                        continue

                    # Descargar
                    print(f"   ⬇️ Descargando: {t_name} ({t_genre})...", end="", flush=True)
                    req_dl = urllib.request.Request(t_url, headers=HEADERS)
                    with urllib.request.urlopen(req_dl, context=SSL_CTX, timeout=20) as r:
                        content = r.read()
                        if len(content) > 50000:
                            with open(dest_path, "wb") as out_f:
                                out_f.write(content)
                            print(f" ✅ ({len(content)//1024} KB)")
                            cat_downloaded += 1
                            downloaded_total += 1
                            time.sleep(1.0)
                        else:
                            print(" ⚠️ Muy corto, omitido.")
            except Exception as e:
                print(f"   ⚠️ Error en página {page}: {e}")
                continue

    print(f"\n🎉 Total nuevas pistas cinematográficas añadidas: {downloaded_total}")

if __name__ == "__main__":
    main()
