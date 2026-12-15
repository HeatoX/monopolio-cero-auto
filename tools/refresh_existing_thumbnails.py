"""Regenera las miniaturas A/B/C y MINIATURA_SHORT de todos los Shorts en LISTOS_PARA_SUBIR/ES
reutilizando EXACTAMENTE las mismas imágenes de fondo (thumb_poster_916_*.jpg),
pero aplicando el nuevo motor de textos virales coherentes y sin palabras cortadas.
"""
import json
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")
sys.path.insert(0, str(ROOT))

from modules.shorts_pro_engine import generate_pro_short_thumbnail
from modules.thumbnail import _derive_story_hooks


def main():
    es_dir = ROOT / "LISTOS_PARA_SUBIR" / "ES"
    folders = sorted([p for p in es_dir.iterdir() if p.is_dir() and (p / "short_data.json").exists()])
    print(f"=== REGENERANDO MINIATURAS DE {len(folders)} SHORTS (MISMO FONDO, TEXTOS NUEVOS) ===\n", flush=True)

    for folder in folders:
        sd_path = folder / "short_data.json"
        short_data = json.loads(sd_path.read_text(encoding="utf-8"))
        title_es = short_data.get("title_es") or folder.name
        script_es = short_data.get("script_es") or ""

        # Pre-calcular hooks con IA usando título + guion real (y queda en caché para generate_pro_short_thumbnail)
        hooks = _derive_story_hooks(title_es, is_es=True, script_context=script_es, use_ai=True)
        print(f"📁 {folder.name}", flush=True)
        print(f"   Título: {title_es}", flush=True)
        print(f"   [A] Top: {hooks.get('top_pill_a')} | Badge: {hooks.get('badge_a')} | Líneas: {hooks.get('var_a')}", flush=True)
        print(f"   [B] Top: {hooks.get('forensic_callout')} | Badge: {hooks.get('badge_b')} | Líneas: {hooks.get('var_b')}", flush=True)
        print(f"   [C] Top: {hooks.get('hud_metric')} · {hooks.get('hud_sub')} | Badge: {hooks.get('badge_c')} | Líneas: {hooks.get('var_c')}", flush=True)

        # Regenerar MINIATURA_SHORT.jpg, MINIATURA_A.jpg, MINIATURA_B.jpg, MINIATURA_C.jpg
        # force_regenerate=False garantiza que se reutilicen exactamente los posters de fondo existentes
        video_path = folder / "SHORT.mp4"
        out_thumb = folder / "MINIATURA_SHORT.jpg"
        generate_pro_short_thumbnail(
            video_path=video_path,
            output_thumb=out_thumb,
            topic_title=title_es,
            short_data=short_data,
            force_regenerate=False,
        )
        print("   ✅ MINIATURA_A, B, C y MINIATURA_SHORT actualizadas.\n", flush=True)

    print("🎉 ¡Todas las miniaturas fueron regeneradas con éxito!", flush=True)


if __name__ == "__main__":
    main()
