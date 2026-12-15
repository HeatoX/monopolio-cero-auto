"""Herramienta de Actualización y Auditoría de Miniaturas Master-Grade 16:9 para Videos Largos Documentales.
Escanea carpetas de documentales largos en LISTOS_PARA_SUBIR/ (ES y EN) y genera miniaturas
al nuevo estándar cinematográfico 16:9 (1920x1080) específico de la historia (CERO siluetas genéricas):
- Concepto A: Sujeto/máquina/conflicto central en su máxima tensión dramática.
- Concepto B: Evidencia forense clave / macro del mecanismo o plano arquitectónico.
- Concepto C: Escala monumental / imperio / boveda de dinero o mapa del impacto global.
- Tipografía 3D colosal con cinta de impacto de alta visibilidad en tercio inferior.
- Pastilla superior glassmorphic de contexto con indicador de estado luminiscente.
"""

import sys
import json
import argparse
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.thumbnail import generate_thumbnail_pack


def upgrade_long_video_thumbnails_folder(folder_path: Path, lang: str = "es", force: bool = True) -> bool:
    folder_path = Path(folder_path)
    if not folder_path.exists():
        print(f"❌ La carpeta no existe: {folder_path}")
        return False

    # Determinar título del documental
    topic_title = folder_path.name
    paquete_json = folder_path / "PAQUETE_DOCUMENTAL.json"
    if paquete_json.exists():
        try:
            with open(paquete_json, "r", encoding="utf-8") as f:
                d = json.load(f)
                t_obj = d.get("topic") or {}
                if isinstance(t_obj, dict):
                    topic_title = t_obj.get(f"title_{lang}") or t_obj.get("title_es") or folder_path.name
        except Exception as e:
            print(f"  Advertencia leyendo PAQUETE_DOCUMENTAL.json: {e}")

    # Fallback a FICHA_YOUTUBE_COPIAR.txt si existe
    ficha_txt = folder_path / "FICHA_YOUTUBE_COPIAR.txt"
    if ficha_txt.exists() and topic_title == folder_path.name:
        try:
            lines = ficha_txt.read_text(encoding="utf-8").splitlines()
            for l in lines:
                if l.startswith("TITULO:") or l.startswith("TÍTULO:"):
                    topic_title = l.split(":", 1)[1].strip()
                    break
        except Exception:
            pass

    print(f"\n🎨 [LONG THUMB UPGRADE] [{lang.upper()}] '{topic_title}'")
    print(f"   Carpeta: {folder_path.name}")

    # Generar paquete master-grade 16:9 (A, B, C)
    res = generate_thumbnail_pack(
        bg_image_path=None,
        output_dir=folder_path,
        topic_title=topic_title,
        lang=lang,
        force_regenerate=force
    )

    # Si existe subcarpeta 2_IMAGENES, sincronizar allí también
    img_dir = folder_path / "2_IMAGENES"
    if img_dir.exists():
        for fname in ("MINIATURA_A.jpg", "MINIATURA_B.jpg", "MINIATURA_C.jpg", "thumb_base.jpg"):
            src_f = folder_path / fname
            if src_f.exists():
                try:
                    import shutil
                    shutil.copy2(src_f, img_dir / fname)
                except Exception:
                    pass

    print(f"  ✅ Miniaturas 16:9 Master-Grade generadas:")
    for v in ["A", "B", "C"]:
        vf = folder_path / f"MINIATURA_{v}.jpg"
        if vf.exists():
            print(f"     Variante {v}: {vf.name} ({vf.stat().st_size / 1024:.1f} KB)")

    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Actualizar miniaturas de videos largos a 16:9 cinematográfico.")
    parser.add_argument("--folder", type=str, required=True, help="Ruta de la carpeta del video largo documental.")
    parser.add_argument("--lang", type=str, default="es", help="Idioma (es o en).")
    parser.add_argument("--no-force", action="store_true", help="No forzar regeneración si el póster ya existe.")
    args = parser.parse_args()

    upgrade_long_video_thumbnails_folder(Path(args.folder), lang=args.lang, force=(not args.no_force))
