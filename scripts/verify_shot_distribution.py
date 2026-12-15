import os
import sys
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from modules.production import master_director

work_dir = Path("work/coca-cola-monopolio-sed")
doc_pkg = json.loads((work_dir / "doc_package.json").read_text(encoding="utf-8"))
scenes = doc_pkg["scenes"]
image_paths = sorted(list((work_dir / "images").glob("scene_*_a.jpg")))
topic_title = "Coca-Cola: El Monopolio Invisible de la Sed"

real_asset_pool = master_director.acquire_documentary_real_assets(
    topic_title, scenes, work_dir, lang="es", log_callback=lambda m, *args: print(m)
)

print(f"\n📦 Arsenal de videos adquiridos: {len(real_asset_pool.get('videos', []))}")
print(f"📦 Arsenal de fotos adquiridas: {len(real_asset_pool.get('photos', []))}")

video_segments_pool = []
for vp in real_asset_pool.get("videos", []):
    vp_path = Path(vp)
    if not vp_path.exists():
        continue
    v_dur = master_director._probe_duration(vp_path)
    if v_dur >= 10.0:
        video_segments_pool.append({"video_file": vp_path, "start_offset": 0.5, "desc": vp_path.stem})
        video_segments_pool.append({"video_file": vp_path, "start_offset": round(min(v_dur - 4.5, max(4.0, v_dur * 0.45)), 2), "desc": vp_path.stem})
        if v_dur >= 16.0:
            video_segments_pool.append({"video_file": vp_path, "start_offset": round(min(v_dur - 4.5, max(8.0, v_dur * 0.72)), 2), "desc": vp_path.stem})
    else:
        video_segments_pool.append({"video_file": vp_path, "start_offset": 0.0, "desc": vp_path.stem})

if len(video_segments_pool) < 180 and real_asset_pool.get("videos"):
    raw_vids = list(real_asset_pool.get("videos", []))
    for idx_e, evp in enumerate(raw_vids):
        evp_path = Path(evp)
        v_dur = master_director._probe_duration(evp_path)
        off = round((idx_e * 2.7) % max(1.0, v_dur - 4.2), 2)
        video_segments_pool.append({"video_file": evp_path, "start_offset": off, "desc": evp_path.stem})
        if len(video_segments_pool) >= 220:
            break

print(f"🎞️ Segmentos de video listos para el montaje: {len(video_segments_pool)}")

shared_pool = {
    "videos": list(video_segments_pool),
    "photos": list(real_asset_pool.get("photos", [])),
    "available_photos": list(real_asset_pool.get("photos", [])),
    "portraits": dict(real_asset_pool.get("portraits", {})),
    "news": list(real_asset_pool.get("news", [])),
    "used_assets": set(),
    "format_counts": {}
}

from modules.production.cold_open_engine import build_cold_open_sequence
from modules.production.story_engine import build_story_sequence
from modules.production.controversy_engine import build_controversy_sequence
from modules.production.lessons_engine import build_lessons_sequence

cold_shots = build_cold_open_sequence(scenes, image_paths, work_dir, topic_title=topic_title, asset_pool=shared_pool, log_callback=lambda m, *args: None)
story_shots = build_story_sequence(scenes, image_paths, work_dir, topic_title=topic_title, asset_pool=shared_pool, log_callback=lambda m, *args: None)
controversy_shots = build_controversy_sequence(scenes, image_paths, work_dir, topic_title=topic_title, asset_pool=shared_pool, log_callback=lambda m, *args: None)
lessons_shots = build_lessons_sequence(scenes, image_paths, work_dir, topic_title=topic_title, lang="es", asset_pool=shared_pool, log_callback=lambda m, *args: None)

all_planned = cold_shots + story_shots + controversy_shots + lessons_shots

# Anti-slide audit
static_types = {
    "flux_wide", "flux_detail", "flux_macro", "archive_real", "character_card",
    "magnates_callout", "slam_text", "money_counter", "network_tree", "compare"
}
consecutive_static = 0
available_vids_queue = [dict(v) if isinstance(v, dict) else {"video_file": str(v), "start_offset": 0.0, "desc": Path(v).stem} for v in video_segments_pool]
replaced = 0

for p_i, p_sh in enumerate(all_planned):
    st = p_sh.get("type", "")
    if st in static_types:
        consecutive_static += 1
        if consecutive_static >= 2 and available_vids_queue:
            v_cand = available_vids_queue.pop(0)
            p_sh["type"] = "real_video"
            p_sh["video_file"] = str(v_cand["video_file"])
            p_sh["start_offset"] = v_cand.get("start_offset", 0.0)
            p_sh["desc"] = v_cand.get("desc", "Metraje documental verificado")
            consecutive_static = 0
            replaced += 1
    else:
        consecutive_static = 0

types_count = {}
for sh in all_planned:
    t = sh.get("type", "unknown")
    types_count[t] = types_count.get(t, 0) + 1

vid_count = types_count.get("real_video", 0) + types_count.get("doc_archive_clip", 0) + types_count.get("stock_fast", 0) + types_count.get("stock_smart", 0)
total_shots = len(all_planned)
video_pct = (vid_count / total_shots) * 100

print(f"\n==========================================")
print(f"📊 DISTRIBUCIÓN CINEMATOGRÁFICA DE PLANOS:")
print(f"==========================================")
print(f"Total Planos Montados: {total_shots}")
print(f"Planos de VIDEO REAL:  {vid_count} ({video_pct:.1f}%)")
print(f"Planos de Gráficos/IA: {total_shots - vid_count} ({100 - video_pct:.1f}%)")
print(f"Reemplazos anti-slide: {replaced}")
print(f"\nDesglose por tipo:")
for k, v in sorted(types_count.items(), key=lambda x: -x[1]):
    print(f"  - {k}: {v} ({v/total_shots*100:.1f}%)")
print(f"==========================================")
