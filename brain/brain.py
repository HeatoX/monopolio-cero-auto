"""Cerebro de MONOPOLIO CERO / MONOPOLY ZERO.
Gestiona:
1. Base de datos SQLite (videos creados, en proceso, rechazados).
2. Detección de duplicados / similitud semántica (evita repetir temas).
3. Registro de créditos y costos (ElevenLabs, Replicate, Runway, etc.).
"""

import os
import sqlite3
import json
import math
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "brain" / "brain.db"


def get_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    init_schema(conn)
    return conn


def init_schema(conn):
    with conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title_es TEXT NOT NULL,
            title_en TEXT NOT NULL,
            slug TEXT UNIQUE NOT NULL,
            category TEXT,
            summary TEXT,
            embedding TEXT,  -- JSON list of floats
            status TEXT DEFAULT 'idea', -- 'idea', 'approved', 'in_progress', 'completed', 'rejected'
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS videos (
            id TEXT PRIMARY KEY, -- ej: 2026-10-06_asml
            topic_id INTEGER REFERENCES topics(id),
            lang TEXT NOT NULL, -- 'es', 'en', 'ambos'
            duration_seconds REAL,
            word_count INTEGER,
            images_count INTEGER,
            runway_clips_count INTEGER,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP,
            folder_path TEXT
        );

        CREATE TABLE IF NOT EXISTS credits_ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            video_id TEXT,
            service TEXT NOT NULL, -- 'elevenlabs', 'replicate', 'runway', 'gemini'
            units_used REAL NOT NULL, -- ej: caracteres, dolares, créditos
            unit_type TEXT NOT NULL,  -- 'chars', 'usd', 'credits'
            cost_usd_est REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)
    try:
        with conn:
            conn.execute("ALTER TABLE topics ADD COLUMN entity TEXT")
    except sqlite3.OperationalError:
        pass  # columna ya existe


def cosine_similarity(v1, v2):
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(a * b for a, b in zip(v1, v2))
    n1 = math.sqrt(sum(a * a for a in v1))
    n2 = math.sqrt(sum(b * b for b in v2))
    return dot / (n1 * n2) if (n1 and n2) else 0.0


def _norm_entity(e):
    import unicodedata
    e = "".join(c for c in unicodedata.normalize("NFD", str(e or "")) if unicodedata.category(c) != "Mn")
    return "".join(ch for ch in e.lower() if ch.isalnum())


def check_topic_similarity(new_title, new_embedding=None, threshold=0.82, entity=None):
    """Verifica si el tema propuesto colisiona con algún video ya hecho o en progreso.
    Compara: entidad principal (ASML, BlackRock...), embedding y palabras del título.
    Retorna (is_duplicate: bool, matched_title: str, score: float)
    """
    conn = get_db()
    rows = conn.execute("SELECT id, title_es, title_en, embedding, entity FROM topics "
                        "WHERE status NOT IN ('rejected', 'backlog')").fetchall()

    # 1. Misma entidad principal = duplicado (aunque el título sea distinto)
    ne = _norm_entity(entity)
    if ne:
        for r in rows:
            re_ = _norm_entity(r["entity"])
            hay = _norm_entity(r["title_es"] + " " + r["title_en"])
            if (re_ and (ne == re_ or ne in re_ or re_ in ne)) or (len(ne) >= 4 and ne in hay):
                return True, r["title_es"], 1.0

    # 1b. El título nuevo menciona una entidad ya cubierta (ej. "ASML y la guerra...")
    title_tokens = {_norm_entity(w) for w in new_title.replace(":", " ").split()}
    for r in rows:
        re_ = _norm_entity(r["entity"])
        if len(re_) >= 3 and re_ in title_tokens:
            return True, r["title_es"], 1.0

    # 2. Si tenemos embedding, comparar con coseno
    if new_embedding:
        for r in rows:
            if r["embedding"]:
                emb = json.loads(r["embedding"])
                sim = cosine_similarity(new_embedding, emb)
                if sim >= threshold:
                    return True, r["title_es"], sim

    # 3. Comparación léxica de fallback (palabras clave principales con lematización básica)
    stops = {"el", "la", "los", "las", "un", "una", "de", "en", "y", "a", "que", "por", "del", "con", "the", "of", "and", "in", "to"}

    def _stem(w):
        w = w.lower().strip()
        if len(w) > 4 and w.endswith("es"):
            return w[:-2]
        if len(w) > 3 and w.endswith("s"):
            return w[:-1]
        return w

    new_words = {
        _stem(w) for w in new_title.lower().replace(":", " ").replace("-", " ").split()
        if len(w) > 3 and w not in stops
    }

    for r in rows:
        words_es = {
            _stem(w) for w in (r["title_es"] or "").lower().replace(":", " ").replace("-", " ").split()
            if len(w) > 3 and w not in stops
        }
        words_en = {
            _stem(w) for w in (r["title_en"] or "").lower().replace(":", " ").replace("-", " ").split()
            if len(w) > 3 and w not in stops
        }
        max_overlap = 0.0
        if words_es and new_words:
            ov = len(new_words & words_es) / min(len(new_words), len(words_es))
            max_overlap = max(max_overlap, ov)
        if words_en and new_words:
            ov = len(new_words & words_en) / min(len(new_words), len(words_en))
            max_overlap = max(max_overlap, ov)
        if max_overlap >= 0.45:
            return True, r["title_es"], max_overlap

    return False, None, 0.0


def register_topic(title_es, title_en, slug, category, summary, embedding=None, status="approved", entity=None):
    conn = get_db()
    emb_json = json.dumps(embedding) if embedding else None
    with conn:
        cur = conn.execute("""
            INSERT OR REPLACE INTO topics (title_es, title_en, slug, category, summary, embedding, status, entity)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (title_es, title_en, slug, category, summary, emb_json, status, entity))
        return cur.lastrowid


# -------------------------------------------------------------------
# Rotación de temas: historial, backlog de ideas y reserva inmediata
# -------------------------------------------------------------------

def get_topic_history(limit=60):
    """Temas ya producidos o en producción (para prohibirlos al enjambre)."""
    conn = get_db()
    rows = conn.execute("SELECT title_es, entity, category, status, created_at FROM topics "
                        "WHERE status NOT IN ('rejected', 'backlog') ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def pop_backlog_topic():
    """Saca la mejor idea guardada del backlog que siga sin colisionar (0 llamadas a la API)."""
    conn = get_db()
    rows = conn.execute("SELECT id, title_es, title_en, category, summary, entity FROM topics "
                        "WHERE status = 'backlog' ORDER BY id ASC").fetchall()
    for r in rows:
        is_dup, _, _ = check_topic_similarity(r["title_es"], entity=r["entity"])
        with conn:
            if is_dup:
                conn.execute("UPDATE topics SET status='rejected' WHERE id=?", (r["id"],))
                continue
            conn.execute("UPDATE topics SET status='in_progress' WHERE id=?", (r["id"],))
        d = dict(r)
        try:
            extra = json.loads(d.get("summary") or "{}")
        except Exception:
            extra = {}
        d.update({k: v for k, v in extra.items() if k not in d or not d[k]})
        return d
    return None


def add_backlog_topic(c: dict):
    import re
    slug = "backlog-" + re.sub(r"[^a-z0-9]+", "-", (c.get("entity") or c.get("title_es", "")).lower()).strip("-")[:60]
    extra = json.dumps({"core_conflict": c.get("core_conflict", ""), "angle": c.get("angle", "")}, ensure_ascii=False)
    conn = get_db()
    with conn:
        conn.execute("INSERT OR IGNORE INTO topics (title_es, title_en, slug, category, summary, status, entity) "
                     "VALUES (?, ?, ?, ?, ?, 'backlog', ?)",
                     (c.get("title_es", ""), c.get("title_en", ""), slug, c.get("category", ""), extra, c.get("entity")))


def reserve_topic(c: dict):
    """Marca el tema elegido como 'in_progress' YA, para que aunque la producción falle no se repita."""
    import re
    slug = "reserved-" + re.sub(r"[^a-z0-9]+", "-", (c.get("entity") or c.get("title_es", "")).lower()).strip("-")[:60]
    register_topic(c.get("title_es", ""), c.get("title_en", ""), slug, c.get("category", ""),
                   c.get("core_conflict", ""), status="in_progress", entity=c.get("entity"))


def least_used_categories(all_categories: list[str], n=3) -> list[str]:
    """Devuelve las categorías menos usadas recientemente (rotación temática)."""
    hist = get_topic_history(limit=30)
    used = [(h.get("category") or "").lower() for h in hist]
    def score(cat):
        key = cat.lower().split("/")[0].strip()[:8]
        idxs = [i for i, u in enumerate(used) if key in u]
        return (len(idxs), -(min(idxs) if idxs else 999))
    return sorted(all_categories, key=score)[:n]


def log_credit_usage(video_id, service, units_used, unit_type, cost_usd_est=0.0):
    conn = get_db()
    with conn:
        conn.execute("""
            INSERT INTO credits_ledger (video_id, service, units_used, unit_type, cost_usd_est)
            VALUES (?, ?, ?, ?, ?)
        """, (video_id, service, units_used, unit_type, cost_usd_est))


def get_credit_summary():
    """Retorna el gasto acumulado por servicio."""
    conn = get_db()
    rows = conn.execute("""
        SELECT service, unit_type, SUM(units_used) as total_units, SUM(cost_usd_est) as total_usd
        FROM credits_ledger
        GROUP BY service, unit_type
    """).fetchall()
    return [dict(r) for r in rows]
