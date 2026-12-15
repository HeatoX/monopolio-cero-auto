"""Herramienta de Consolidación e Ingesta del Cerebro Permanente de Monopolio Cero.
Escanea:
1. brain.db (tabla topics)
2. brain/shorts_history.json
3. Carpetas físicas en LISTOS_PARA_SUBIR/ES, LISTOS_PARA_SUBIR/EN y work/
4. topic_catalog.py (para resolución canónica de nombres de entidad)
Y genera el registro unificado indestructible en:
- brain.db (tabla completed_productions)
- brain/permanent_history.json
"""
import os
import re
import sys
import json
import sqlite3
import unicodedata
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")
sys.path.insert(0, str(ROOT))

DB_PATH = ROOT / "brain" / "brain.db"
PERMANENT_JSON = ROOT / "brain" / "permanent_history.json"
SHORTS_HISTORY = ROOT / "brain" / "shorts_history.json"

STOPWORDS = {
    "el", "la", "los", "las", "un", "una", "de", "del", "en", "y", "a", "que", "por",
    "con", "para", "como", "sobre", "entre", "sin", "the", "of", "and", "in", "to",
    "monopolio", "short", "documental", "historia", "secreto", "gran", "caso"
}

def normalize_text(text: str) -> str:
    if not text:
        return ""
    t = "".join(c for c in unicodedata.normalize("NFD", str(text)) if unicodedata.category(c) != "Mn")
    t = re.sub(r"[^a-zA-Z0-9\s]", " ", t.lower())
    return " ".join(t.split())

def extract_stems(text: str) -> list[str]:
    norm = normalize_text(text)
    words = [w for w in norm.split() if len(w) >= 4 and w not in STOPWORDS]
    stems = []
    for w in words:
        if len(w) > 4 and w.endswith("es"):
            w = w[:-2]
        elif len(w) > 3 and w.endswith("s"):
            w = w[:-1]
        stems.append(w)
    return sorted(list(set(stems)))

def init_db(conn: sqlite3.Connection):
    with conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS completed_productions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title_es TEXT NOT NULL,
            title_en TEXT,
            entity TEXT NOT NULL,
            category TEXT,
            video_type TEXT NOT NULL, -- 'documentary' o 'short'
            slug TEXT UNIQUE NOT NULL,
            keywords TEXT,            -- Palabras clave y tokens normalizados
            completed_at TEXT,
            status TEXT DEFAULT 'completed',
            notes TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_prod_entity ON completed_productions(entity);
        CREATE INDEX IF NOT EXISTS idx_prod_slug ON completed_productions(slug);
        """)

def main():
    print("🧠 [Cerebro Permanente]: Consolidando historial completo de temas y videos...")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    init_db(conn)

    records = {}  # key: slug or normalized_title -> dict

    # 1. Cargar desde brain.db tabla topics
    try:
        rows = conn.execute("SELECT * FROM topics").fetchall()
        for r in rows:
            t_es = r["title_es"] or ""
            t_en = r["title_en"] or ""
            ent = r["entity"] or ""
            slug = r["slug"] or normalize_text(t_es).replace(" ", "-")[:45]
            cat = r["category"] or "Documental"
            status = r["status"]
            if not t_es and not ent:
                continue
            key = slug if slug else normalize_text(t_es)
            records[key] = {
                "title_es": t_es,
                "title_en": t_en or t_es,
                "entity": ent or (t_es.split(":")[0] if ":" in t_es else t_es[:20]),
                "category": cat,
                "video_type": "short" if "short" in slug.lower() else "documentary",
                "slug": slug,
                "keywords": " ".join(extract_stems(f"{t_es} {ent}")),
                "completed_at": str(r["completed_at"] or r["created_at"] or "2026-10-15 00:00:00"),
                "status": status,
                "source": "brain.db/topics"
            }
        print(f"  ✅ {len(records)} registros leídos de brain.db/topics")
    except Exception as e:
        print(f"  ⚠️ Error leyendo topics: {e}")

    # 2. Cargar desde brain/shorts_history.json
    if SHORTS_HISTORY.exists():
        try:
            sh_data = json.loads(SHORTS_HISTORY.read_text(encoding="utf-8"))
            for item in sh_data:
                t_es = item.get("topic_es") or item.get("title_es") or ""
                t_en = item.get("topic_en") or item.get("title_en") or ""
                ent = item.get("entity") or ""
                cat = item.get("category") or "Shorts"
                slug = item.get("slug") or ("short_" + normalize_text(t_es or ent).replace(" ", "-")[:40])
                if not slug:
                    slug = f"short_{normalize_text(ent or t_es).replace(' ', '-')}"
                key = slug
                if key not in records:
                    records[key] = {
                        "title_es": t_es or ent,
                        "title_en": t_en or t_es or ent,
                        "entity": ent or (t_es.split(":")[0] if ":" in t_es else t_es[:20]),
                        "category": cat,
                        "video_type": "short",
                        "slug": slug,
                        "keywords": " ".join(extract_stems(f"{t_es} {ent}")),
                        "completed_at": item.get("completed_at") or "2026-10-30 00:00:00",
                        "status": "completed",
                        "source": "shorts_history.json"
                    }
                else:
                    if not records[key]["entity"] and ent:
                        records[key]["entity"] = ent
            print(f"  ✅ Consolidado con shorts_history.json (Total acumulado: {len(records)})")
        except Exception as e:
            print(f"  ⚠️ Error leyendo shorts_history: {e}")

    # 3. Escanear carpetas físicas en disco
    scan_dirs = [
        ROOT / "LISTOS_PARA_SUBIR" / "ES",
        ROOT / "LISTOS_PARA_SUBIR" / "EN",
        ROOT / "work"
    ]
    for b_dir in scan_dirs:
        if not b_dir.exists():
            continue
        for folder in b_dir.glob("*"):
            if not folder.is_dir() or folder.name.startswith("_") or folder.name.startswith("."):
                continue
            slug = folder.name
            key = slug
            if key in records:
                continue

            # Buscar metadata
            t_es, t_en, ent, cat = "", "", "", "General"
            sd_file = folder / "short_data.json"
            dp_file = folder / "doc_package.json"
            if sd_file.exists():
                try:
                    sd = json.loads(sd_file.read_text(encoding="utf-8"))
                    t_es = sd.get("title_es") or ""
                    t_en = sd.get("title_en") or ""
                    ent = sd.get("entity") or ""
                    cat = sd.get("category") or "Shorts"
                except Exception:
                    pass
            elif dp_file.exists():
                try:
                    dp = json.loads(dp_file.read_text(encoding="utf-8"))
                    topic = dp.get("topic") or {}
                    t_es = topic.get("title_es") or dp.get("title") or ""
                    t_en = topic.get("title_en") or ""
                    ent = topic.get("entity") or ""
                    cat = topic.get("category") or "Documental"
                except Exception:
                    pass

            if not t_es:
                clean_name = re.sub(r"^\d{4}-\d{2}-\d{2}_(short_)?", "", slug).replace("-", " ").title()
                t_es = clean_name
            if not ent:
                ent = t_es.split(":")[0].strip() if ":" in t_es else t_es

            is_short = ("short" in slug.lower())
            records[key] = {
                "title_es": t_es,
                "title_en": t_en or t_es,
                "entity": ent,
                "category": cat,
                "video_type": "short" if is_short else "documentary",
                "slug": slug,
                "keywords": " ".join(extract_stems(f"{t_es} {ent}")),
                "completed_at": datetime.fromtimestamp(folder.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                "status": "completed",
                "source": "filesystem_scan"
            }

    print(f"  ✅ Consolidado con escaneo de disco (Total definitivo: {len(records)})")

    # 4. Guardar en SQLite (completed_productions)
    with conn:
        for r in records.values():
            conn.execute("""
                INSERT OR REPLACE INTO completed_productions 
                (title_es, title_en, entity, category, video_type, slug, keywords, completed_at, status, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                r["title_es"], r["title_en"], r["entity"], r["category"],
                r["video_type"], r["slug"], r["keywords"], r["completed_at"],
                r["status"], r["source"]
            ))

    # 5. Guardar en JSON permanente
    PERMANENT_JSON.write_text(json.dumps(list(records.values()), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  💾 Guardado permanent_history.json con {len(records)} producciones históricas.")
    print("  🏆 [Cerebro Permanente]: Base de datos y archivo JSON sincronizados al 100%.")

if __name__ == "__main__":
    main()
