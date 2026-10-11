"""Regenera el catálogo catalog.json indexando todas las pistas en assets/music_library."""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB_DIR = ROOT / "assets" / "music_library"
CATALOG_FILE = LIB_DIR / "catalog.json"

CATEGORY_DESCRIPTIONS = {
    "tension_suspense": "Tensión psicológica, sub-graves opresivos, peligro inminente y conspiraciones",
    "investigation_mystery": "Investigación forense, pistas ocultas, expedientes judiciales y secretos de Estado",
    "tech_cyber_power": "Poder tecnológico, centros de datos, microchips, silicio y energía fría",
    "climax_crisis_fall": "Caída corporativa, redadas, juicios, quiebra y percusión dramática pesada",
    "power_rise_luxury": "Dinastías empresariales, monopolios implacables, adquisiciones y riqueza extrema",
    "aftermath_reflection": "Consecuencias morales, el costo humano, secuelas y reflexiones éticas",
    "shorts_dynamic": "Impacto cinematográfico condensado y de alta retención para formato vertical"
}

def probe_duration(filepath: Path) -> float:
    try:
        cmd = [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(filepath)
        ]
        res = subprocess.check_output(cmd, text=True).strip()
        return round(float(res), 2)
    except Exception:
        return 0.0

def main():
    catalog = []
    for cat_dir in sorted(LIB_DIR.iterdir()):
        if not cat_dir.is_dir() or cat_dir.name.startswith("."):
            continue
        cat_name = cat_dir.name
        desc_default = CATEGORY_DESCRIPTIONS.get(cat_name, f"Pista instrumental para {cat_name}")

        for mp3_f in sorted(cat_dir.glob("*.mp3")):
            if mp3_f.stat().st_size < 10000:
                continue
            dur = probe_duration(mp3_f)
            mb = round(mp3_f.stat().st_size / (1024 * 1024), 2)
            title = mp3_f.stem.replace("_", " ").title()

            catalog.append({
                "id": mp3_f.stem,
                "filename": mp3_f.name,
                "category": cat_name,
                "title": title,
                "relative_path": f"{cat_name}/{mp3_f.name}",
                "full_path": str(mp3_f),
                "duration_sec": dur,
                "duration_formatted": f"{int(dur // 60)}:{int(dur % 60):02d}",
                "filesize_mb": mb,
                "tags": [cat_name, "cinematic", "documentary"],
                "description": desc_default
            })

    with open(CATALOG_FILE, "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)

    print(f"✅ Catálogo regenerado con éxito: {len(catalog)} pistas cinematográficas activas.")
    from collections import Counter
    counts = Counter(item["category"] for item in catalog)
    for c, n in counts.items():
        print(f"   - {c}: {n} pistas")

if __name__ == "__main__":
    main()
