import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app
from modules.channel_profiles import get_style_profile
from modules.shorts_pro_engine import sanitize_shorts_plan

print("1. Perfiles:", get_style_profile("monopolio")["short_target_sec"], "vs", get_style_profile("sapiens")["short_target_sec"])

c = app.app.test_client()
home = c.get("/")
print("2. GET / -> HTTP", home.status_code, "| selector OK:", b"setEditorialStyle" in home.data)

r_ideas_sap = c.get("/api/ideas?style=sapiens").get_json()
print("3. /api/ideas?style=sapiens -> count:", len(r_ideas_sap.get("ideas", [])), "| cats:", r_ideas_sap.get("categories", [])[:3])

r_ideas_mon = c.get("/api/ideas?style=monopolio").get_json()
print("4. /api/ideas?style=monopolio -> count:", len(r_ideas_mon.get("ideas", [])), "| cats:", r_ideas_mon.get("categories", [])[:3])

r_wp_sap = c.get("/api/weekly_plan?style=sapiens").get_json()
plan_sap = r_wp_sap.get("plan", [])
print("5. /api/weekly_plan?style=sapiens ->", len(plan_sap), "días:")
for p in plan_sap:
    print("  ", p["day"], "|", p.get("duration_hint"), "|", p["entity"], "->", p["title_es"])

r_wp_mon = c.get("/api/weekly_plan?style=monopolio").get_json()
plan_mon = r_wp_mon.get("plan", [])
print("6. /api/weekly_plan?style=monopolio ->", len(plan_mon), "días | hint:", plan_mon[0].get("duration_hint") if plan_mon else "N/A")

shots_sap = sanitize_shorts_plan([], topic_title="El Motor de Cohete Alienígena", style="sapiens")
shots_mon = sanitize_shorts_plan([], topic_title="Apple App Store", style="monopolio")
print("7. Cadencia planos -> Sapiens:", len(shots_sap), "planos | Monopolio:", len(shots_mon), "planos")
