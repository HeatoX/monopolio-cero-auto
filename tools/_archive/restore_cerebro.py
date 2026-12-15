"""Script de restauración del cerebro y configuración — MONOPOLIO CERO.

Uso:
    python restore_cerebro.py              # Restaura desde cerebro_latest.zip
    python restore_cerebro.py <archivo.zip> # Restaura desde un snapshot específico
"""

import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKUPS_DIR = ROOT / "backups"

def restore(zip_target: Path):
    if not zip_target.exists():
        print(f"❌ Error: El archivo de backup no existe: {zip_target}")
        sys.exit(1)

    print(f"🔄 Restaurando snapshot desde: {zip_target.name}...")
    with zipfile.ZipFile(zip_target, "r") as zf:
        # Extraer archivos sobreescribiendo en la raíz del proyecto
        for member in zf.namelist():
            zf.extract(member, ROOT)
            print(f"  ✔ Restaurado: {member}")

    print("\n✅ Restauración completada con éxito. El sistema ha vuelto al estado exacto guardado.")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        target = Path(sys.argv[1])
        if not target.is_absolute():
            target = BACKUPS_DIR / target
    else:
        target = BACKUPS_DIR / "cerebro_latest.zip"

    restore(target)
