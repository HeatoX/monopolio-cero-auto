"""Script secuencial para generar los 4 Shorts restantes de la semana (Jueves a Domingo)."""
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")
sys.path.insert(0, str(ROOT))

from modules.shorts_weekly_planner import (
    get_all_used_topics_and_entities,
    is_topic_already_used,
    DAYS_METADATA
)
from modules.topic_catalog import CATALOG_TOPICS
from modules.shorts_pro_engine import produce_dual_pro_shorts
from brain.brain import check_topic_duplicate, record_completed_production

def select_remaining_topics():
    used = get_all_used_topics_and_entities()
    remaining_days = DAYS_METADATA[3:7]  # Jueves, Viernes, Sábado, Domingo
    selected = []

    for day_meta in remaining_days:
        day_name = day_meta["day"]
        pref_cats = day_meta.get("pref_categories", [])
        pref_ents = [e.lower() for e in day_meta.get("pref_entities", [])]

        candidates = []
        for ct in CATALOG_TOPICS:
            if is_topic_already_used(ct, used):
                continue
            is_dup, _, _ = check_topic_duplicate(ct.get("title_es", ""), entity=ct.get("entity"))
            if is_dup:
                continue

            ent = (ct.get("entity") or "").lower()
            cat = ct.get("category") or ""
            score = 0
            if any(pe in ent for pe in pref_ents):
                score += 15
            if any(pc.lower() in cat.lower() for pc in pref_cats):
                score += 8
            candidates.append((score, ct))

        candidates.sort(key=lambda x: x[0], reverse=True)
        if candidates:
            chosen = candidates[0][1]
            selected.append({
                "day": day_name,
                "title_es": chosen["title_es"],
                "entity": chosen.get("entity", ""),
                "category": chosen.get("category", "")
            })
            used["entities"].add(chosen.get("entity", "").lower())
            used["titles"].add(chosen["title_es"].lower())

    return selected

def main():
    print("=" * 70)
    print("🚀 INICIANDO PRODUCCIÓN DE LOS 4 SHORTS RESTANTES (Jueves a Domingo)")
    print("=" * 70)

    topics_to_produce = select_remaining_topics()
    for idx, t in enumerate(topics_to_produce):
        print(f"[{idx+1}/4] {t['day'].upper()}: {t['entity']} — '{t['title_es']}'")

    print("=" * 70)

    for idx, t in enumerate(topics_to_produce):
        day_label = t["day"]
        title = t["title_es"]
        entity = t["entity"]
        cat = t["category"]

        print(f"\n🎬 >>> [{idx+1}/4] PRODUCIENDO SHORT DE {day_label.upper()}: '{title}' <<<")
        start_t = time.time()
        try:
            results = produce_dual_pro_shorts(
                topic_title=title,
                langs=["es"],
                log_callback=lambda m, p=None: print(f"[{day_label}] [{p if p is not None else ''}%] {m}", flush=True)
            )
            elapsed = time.time() - start_t
            folder = results.get("es")
            print(f"✅ [{day_label}] Short completado en {elapsed:.1f}s -> {folder}")

            # Asegurar registro en el Cerebro permanente
            slug = folder.name if folder else title
            record_completed_production(
                title_es=title,
                entity=entity,
                slug=slug,
                video_type="short",
                category=cat,
                notes=f"Lote Semanal: {day_label}"
            )
        except Exception as e:
            print(f"❌ Error produciendo short de {day_label}: {e}")

    print("\n" + "=" * 70)
    print("🎉 ¡LOS 4 SHORTS DE LA SEMANA HAN SIDO COMPLETADOS CON ÉXITO!")
    print("=" * 70)

if __name__ == "__main__":
    main()
