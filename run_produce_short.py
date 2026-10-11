import sys
from pathlib import Path

# Add project root to path
ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")
sys.path.insert(0, str(ROOT))

from modules.shorts_pro_engine import produce_master_pro_short

topic_title = "Por qué Microsoft está comprando reactores nucleares"
output_dir = ROOT / "LISTOS_PARA_SUBIR" / "ES" / "2026-10-06_short_por-que-microsoft-esta-comprando-re"

# Clear old rendered shots so they re-render with new code and assets
shots_dir = output_dir / "shots_916"
if shots_dir.exists():
    for f in shots_dir.glob("shot_*.mp4"):
        try:
            f.unlink()
        except Exception:
            pass

print("=== INICIANDO RENDERIZADO DEL MASTER SHORT PROFESIONAL ===")
res = produce_master_pro_short(topic_title, output_dir, lang="es", log_callback=lambda m, p=None: print(f"[{p or 0}%] {m}"))
print(f"=== SHORT COMPLETADO: {res} ===")
