import os
import sys
import time
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / "config" / ".env")

from modules.stock_footage import search_pexels_video, search_pixabay_video, download_and_trim

WORK_DIR = ROOT / "work" / "coca-cola-monopolio-sed"
ASSETS_DIR = WORK_DIR / "real_assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

BROLL_QUERIES = [
    "soda bottling plant factory",
    "beverage conveyor belt bottles",
    "water pump extraction well",
    "glass bottle production manufacturing",
    "drinking cold soda ice cubes glass",
    "supermarket drinks soda aisle",
    "corporate executives boardroom meeting",
    "courtroom judge gavel legal trial",
    "environmental pollution protest demonstration",
    "money cash counting dollar bills",
    "cargo freight trucks highway logistics",
    "vending machine drinks street",
    "water flowing river tap drought",
    "corporate skyscraper glass office building",
    "laboratory scientist testing water liquid",
    "industrial pipes valves chemical plant",
    "close up signing legal contract pen",
    "cracked dry earth drought soil",
    "plastic bottles recycling waste",
    "newspaper printing press running machinery",
    "street market beverages drinks",
    "crowd walking city street pedestrians",
    "financial stock market trading screens",
    "water well rural village extraction",
    "cans beverage production line",
    "pour water glass clean drinking",
    "hands holding money dollar bills",
    "business lawsuit antitrust court justice",
    "industrial smoke factory chimney air",
    "truck driving transport delivery"
]

print(f"🎬 [Iniciando Descarga Masiva de B-Roll]: {len(BROLL_QUERIES)} búsquedas...")
downloaded = 0
existing = list(ASSETS_DIR.glob("broll_*.mp4"))
print(f"   Clips existentes en real_assets: {len(existing)}")

for idx, q in enumerate(BROLL_QUERIES):
    dest_mp4 = ASSETS_DIR / f"broll_{idx+1:03d}.mp4"
    if dest_mp4.exists() and dest_mp4.stat().st_size > 100000:
        continue
    
    t0 = time.time()
    # 1. Pexels
    v_info = search_pexels_video(q, min_duration=5, max_duration=45)
    # 2. Pixabay fallback
    if not v_info:
        v_info = search_pixabay_video(q, min_duration=5)
    
    if v_info:
        res = download_and_trim(v_info, dest_mp4, target_duration=12.0)
        if res and dest_mp4.exists() and dest_mp4.stat().st_size > 100000:
            downloaded += 1
            print(f"[{idx+1}/{len(BROLL_QUERIES)}] ✅ '{q}' -> {dest_mp4.name} ({dest_mp4.stat().st_size/1e6:.1f} MB, {time.time()-t0:.1f}s)")
        else:
            print(f"[{idx+1}/{len(BROLL_QUERIES)}] ⚠️ Descarga falló para '{q}'")
    else:
        print(f"[{idx+1}/{len(BROLL_QUERIES)}] ❌ No video para '{q}'")

total_now = list(ASSETS_DIR.glob("*.mp4"))
print(f"\n🎉 Total videos disponibles en real_assets: {len(total_now)} (Nuevos descargados: {downloaded})")
