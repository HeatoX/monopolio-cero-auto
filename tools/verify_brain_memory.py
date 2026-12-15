import json
import sqlite3
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")

# 1. JSON
j_path = ROOT / "brain" / "permanent_history.json"
with open(j_path, "r", encoding="utf-8") as f:
    hist = json.load(f)

print(f"Total en permanent_history.json: {len(hist)}")
for h in hist[-9:]:
    print(f"  [{h.get('video_type')}] {h.get('title_es')} | {h.get('entity')} ({h.get('slug')})")

# 2. SQLite
conn = sqlite3.connect(ROOT / "brain" / "brain.db")
c = conn.cursor()
c.execute("SELECT COUNT(*) FROM completed_productions")
total_db = c.fetchone()[0]
print(f"\nTotal en completed_productions (brain.db): {total_db}")
c.execute("SELECT title_es, entity, video_type, completed_at FROM completed_productions ORDER BY id DESC LIMIT 9")
for row in c.fetchall():
    print(f"  DB: {row[2]} | {row[0]} | {row[1]} ({row[3]})")
conn.close()
