from pathlib import Path

p = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero\LISTOS_PARA_SUBIR\ES\2026-10-04_estrangulamiento-de-la-luz-monopolio-asml\production_shots")
bad = [f for f in p.glob("shot_*.mp4") if f.stat().st_size < 50000]
for f in bad:
    f.unlink()

good = list(p.glob("shot_*.mp4"))
print(f"Eliminados {len(bad)} planos negros dummy (<50KB). Quedan {len(good)} planos buenos en cache.")
