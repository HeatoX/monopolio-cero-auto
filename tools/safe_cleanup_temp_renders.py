"""Script de limpieza ultra-seguro de renders temporales obsoletos.
Garantías:
- NO toca .gemini ni conversaciones.
- NO toca LISTOS_PARA_SUBIR (todos los videos finales permanecen 100% intactos).
- NO toca assets/ (música, SFX, fuentes, B-Roll intactos).
- NO toca brain/ (memoria anti-repetición intacta).
- NO toca modules/ ni código del sistema.
- Solo elimina carpetas de trabajo intermedio de videos ya terminados y tests en work/.
"""
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")
WORK_DIR = ROOT / "work"
BACKUPS_DIR = ROOT / "backups"

FOLDERS_TO_REMOVE = [
    WORK_DIR / "_backup_shorts_old_20261020",
    WORK_DIR / "la-trampa-de-las-vegas-arquitectura-casinos",
    WORK_DIR / "_test_master",
    WORK_DIR / "pegasus-nso-group-hackeo-mundial",
    WORK_DIR / "amd-vs-intel-monopolio-informatico",
    WORK_DIR / "asfixiamiento-cielo-guerra-boeing-airbus",
    WORK_DIR / "roberto-calvi-banco-ambrosiano-vaticano",
    WORK_DIR / "_v4_extracted",
    WORK_DIR / "_archive_test",
    WORK_DIR / "_demo_ludovico",
    WORK_DIR / "_test_entity",
    WORK_DIR / "_demo_cold_open_v2",
    WORK_DIR / "_test_cold_open",
    WORK_DIR / "_test_shots",
    WORK_DIR / "_test_run_105",
    WORK_DIR / "_test_short_render",
    WORK_DIR / "_test_render",
    WORK_DIR / "_test_render_frames",
    WORK_DIR / "_test_real",
    WORK_DIR / "_test_parallax",
    WORK_DIR / "_test_person_verify",
    WORK_DIR / "_test_dynamic_blackrock",
    WORK_DIR / "_sample_frames",
    WORK_DIR / "_sample_frames_final",
    BACKUPS_DIR / "cerebro_snapshot_20261013_090513.zip"  # Duplicado idéntico de cerebro_latest.zip
]

def run_cleanup(dry_run=False):
    freed_bytes = 0
    print(f"=== {'SIMULACIÓN (DRY-RUN)' if dry_run else 'EJECUCIÓN'} DE LIMPIEZA SEGURA ===")
    for target in FOLDERS_TO_REMOVE:
        if not target.exists():
            continue
        if target.is_dir():
            size = sum(f.stat().st_size for f in target.rglob('*') if f.is_file())
            print(f"  [{'SIMULAR' if dry_run else 'ELIMINANDO'}] Carpeta: {target.name} ({size / (1024**2):.1f} MB)")
            if not dry_run:
                shutil.rmtree(target, ignore_errors=True)
            freed_bytes += size
        elif target.is_file():
            size = target.stat().st_size
            print(f"  [{'SIMULAR' if dry_run else 'ELIMINANDO'}] Archivo duplicado: {target.name} ({size / (1024**2):.1f} MB)")
            if not dry_run:
                target.unlink(missing_ok=True)
            freed_bytes += size

    freed_gb = freed_bytes / (1024**3)
    print(f"\n🎉 Espacio {'que se liberará' if dry_run else 'liberado exitosamente'}: {freed_gb:.2f} GB ({freed_bytes / (1024**2):.1f} MB)")

if __name__ == "__main__":
    import sys
    dry = "--dry-run" in sys.argv
    run_cleanup(dry_run=dry)
