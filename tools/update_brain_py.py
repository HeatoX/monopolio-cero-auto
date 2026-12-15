"""Script para actualizar brain/brain.py con el Cerebro Central Permanente indestructible."""
from pathlib import Path

brain_path = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero\brain\brain.py")

code = '''"""Cerebro Central Permanente de MONOPOLIO CERO.
Gestiona:
1. Memoria Permanente Indestructible (SQLite + JSON): guarda temas y videos producidos para siempre
   (incluso si el usuario borra las carpetas de LISTOS_PARA_SUBIR tras subirlos a YouTube).
2. Detección Estricta de Duplicados (entidad, tokens corporativos, similitud semántica y léxica).
3. Registro de créditos y costos (ElevenLabs, Replicate, Runway, Gemini).
"""

import os
import re
import sqlite3
import json
import math
import unicodedata
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "brain" / "brain.db"
PERMANENT_HISTORY_FILE = ROOT / "brain" / "permanent_history.json"


def get_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    init_schema(conn)
    return conn


def init_schema(conn):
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
            id TEXT PRIMARY KEY,
            topic_id INTEGER REFERENCES topics(id),
            lang TEXT NOT NULL,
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
            service TEXT NOT NULL,
            units_used REAL NOT NULL,
            unit_type TEXT NOT NULL,
            cost_usd_est REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)
    try:
        with conn:
            conn.execute("ALTER TABLE topics ADD COLUMN entity TEXT")
    except sqlite3.OperationalError:
        pass


def _norm_entity(e):
    if not e:
        return ""
    e_str = "".join(c for c in unicodedata.normalize("NFD", str(e)) if unicodedata.category(c) != "Mn")
    return "".join(ch for ch in e_str.lower() if ch.isalnum() or ch.isspace()).strip()


def _norm_tokens(text):
    if not text:
        return []
    stops = {"el", "la", "los", "las", "un", "una", "de", "en", "y", "a", "que", "por", "del", "con", "the", "of", "and", "in", "to", "vs", "contra", "monopolio", "short"}
    t_clean = "".join(c for c in unicodedata.normalize("NFD", str(text)) if unicodedata.category(c) != "Mn")
    words = re.findall(r"\\w+", t_clean.lower())
    return [w for w in words if len(w) >= 4 and w not in stops]


def record_completed_production(title_es: str, entity: str = "", slug: str = "", video_type: str = "documentary",
                                category: str = "General", title_en: str = "", notes: str = "", keywords: str = None) -> None:
    """Registra de forma indestructible una producción completada en SQLite y en JSON permanente.
    Incluso si el usuario borra la carpeta en el futuro, el Cerebro recordará este video para siempre.
    """
    if not title_es and not entity:
        return

    t_clean = str(title_es or entity).strip()
    ent_clean = str(entity or (title_es.split(":")[0] if ":" in title_es else title_es[:25])).strip()
    slug_clean = str(slug or "").strip()
    if not slug_clean:
        slug_norm = "".join(c for c in unicodedata.normalize("NFD", t_clean) if unicodedata.category(c) != "Mn")
        slug_clean = re.sub(r"[^a-zA-Z0-9]+", "-", slug_norm.lower()).strip("-")[:50]

    # Palabras clave
    if not keywords:
        tokens = _norm_tokens(f"{t_clean} {ent_clean}")
        keywords = " ".join(sorted(list(set(tokens))))

    completed_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 1. Guardar en SQLite (completed_productions)
    conn = get_db()
    with conn:
        conn.execute("""
            INSERT OR REPLACE INTO completed_productions
            (title_es, title_en, entity, category, video_type, slug, keywords, completed_at, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'completed', ?)
        """, (t_clean, title_en or t_clean, ent_clean, category, video_type, slug_clean, keywords, completed_time, notes))
        conn.execute("""
            INSERT OR REPLACE INTO topics (title_es, title_en, slug, category, summary, status, entity, completed_at)
            VALUES (?, ?, ?, ?, ?, 'completed', ?, CURRENT_TIMESTAMP)
        """, (t_clean, title_en or t_clean, slug_clean, category, notes, ent_clean))

    # 2. Guardar en brain/permanent_history.json
    try:
        PERMANENT_HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        history = []
        if PERMANENT_HISTORY_FILE.exists():
            try:
                history = json.loads(PERMANENT_HISTORY_FILE.read_text(encoding="utf-8"))
            except Exception:
                history = []

        exists_idx = -1
        for idx, h in enumerate(history):
            if h.get("slug") == slug_clean or _norm_entity(h.get("title_es")) == _norm_entity(t_clean):
                exists_idx = idx
                break

        entry = {
            "title_es": t_clean,
            "title_en": title_en or t_clean,
            "entity": ent_clean,
            "category": category,
            "video_type": video_type,
            "slug": slug_clean,
            "keywords": keywords,
            "completed_at": completed_time,
            "status": "completed",
            "notes": notes
        }
        if exists_idx >= 0:
            history[exists_idx].update(entry)
        else:
            history.append(entry)

        PERMANENT_HISTORY_FILE.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as e:
        print(f"[brain] Advertencia guardando en permanent_history.json: {e}")

    # 3. Compatibilidad con shorts_history.json si es un short
    if video_type == "short":
        try:
            sh_path = ROOT / "brain" / "shorts_history.json"
            sh_data = []
            if sh_path.exists():
                try:
                    sh_data = json.loads(sh_path.read_text(encoding="utf-8"))
                except Exception:
                    sh_data = []
            if not any(_norm_entity(s.get("topic_es") or s.get("title_es")) == _norm_entity(t_clean) for s in sh_data):
                sh_data.append({
                    "topic_es": t_clean,
                    "topic_en": title_en or t_clean,
                    "entity": ent_clean,
                    "category": category,
                    "slug": slug_clean,
                    "day": "Individual",
                    "completed_at": completed_time
                })
                sh_path.write_text(json.dumps(sh_data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass


def get_permanent_memory() -> dict:
    """Devuelve la memoria histórica consolidada y permanente del canal (independiente del disco).
    Funciona incluso si el usuario borra todas las carpetas físicas de videos en LISTOS_PARA_SUBIR.
    """
    mem = {
        "entities": set(),
        "entity_tokens": set(),
        "titles": set(),
        "slugs": set(),
        "keywords": set(),
        "records": []
    }
    
    # 1. Leer permanent_history.json
    if PERMANENT_HISTORY_FILE.exists():
        try:
            p_data = json.loads(PERMANENT_HISTORY_FILE.read_text(encoding="utf-8"))
            for r in p_data:
                mem["records"].append(r)
                ent = _norm_entity(r.get("entity"))
                if ent:
                    mem["entities"].add(ent)
                    for tok in ent.split():
                        if len(tok) >= 4:
                            mem["entity_tokens"].add(tok)
                tit = _norm_entity(r.get("title_es"))
                if tit:
                    mem["titles"].add(tit)
                slug = _norm_entity(r.get("slug"))
                if slug:
                    mem["slugs"].add(slug)
                for kw in (r.get("keywords") or "").split():
                    if len(kw) >= 4:
                        mem["keywords"].add(kw.lower())
        except Exception as e:
            print(f"[brain] Error leyendo permanent_history.json: {e}")

    # 2. Leer SQLite completed_productions
    try:
        conn = get_db()
        rows = conn.execute("SELECT title_es, entity, slug, keywords FROM completed_productions").fetchall()
        for r in rows:
            ent = _norm_entity(r["entity"])
            if ent:
                mem["entities"].add(ent)
                for tok in ent.split():
                    if len(tok) >= 4:
                        mem["entity_tokens"].add(tok)
            tit = _norm_entity(r["title_es"])
            if tit:
                mem["titles"].add(tit)
            slug = _norm_entity(r["slug"])
            if slug:
                mem["slugs"].add(slug)
            for kw in (r["keywords"] or "").split():
                if len(kw) >= 4:
                    mem["keywords"].add(kw.lower())
    except Exception:
        pass

    return mem


def check_topic_duplicate(new_title: str, entity: str = None) -> tuple[bool, str, str]:
    """Verificación definitiva contra la memoria permanente del canal.
    Retorna (is_duplicate: bool, matched_title: str, reason: str).
    Garantiza que ningún tema, empresa o caso ya producido se vuelva a repetir.
    """
    if not new_title and not entity:
        return False, "", ""

    mem = get_permanent_memory()
    ne = _norm_entity(entity) if entity else ""
    nt = _norm_entity(new_title) if new_title else ""
    t_tokens = [tok for tok in nt.split() if len(tok) >= 4]

    for rec in mem["records"]:
        r_ent = _norm_entity(rec.get("entity"))
        r_tit = _norm_entity(rec.get("title_es"))

        # 1. Coincidencia directa de entidad principal
        if ne and r_ent:
            if ne == r_ent or (len(ne) >= 4 and len(r_ent) >= 4 and (ne in r_ent or r_ent in ne)):
                return True, rec.get("title_es"), f"La entidad '{rec.get('entity')}' ya fue cubierta en un video anterior ({rec.get('video_type', 'video')})."

        # 2. La entidad ya cubierta está nombrada dentro del título propuesto
        if r_ent and len(r_ent) >= 4 and r_ent in nt:
            return True, rec.get("title_es"), f"El tema menciona '{rec.get('entity')}', entidad que ya fue producida."

        # 3. Coincidencia exacta o casi idéntica de título
        if nt and r_tit:
            if nt == r_tit or (len(nt) >= 15 and len(r_tit) >= 15 and (nt in r_tit or r_tit in nt)):
                return True, rec.get("title_es"), "El título propuesto coincide con un video ya existente en el catálogo."

        # 4. Coincidencia léxica alta (> 45% de palabras clave)
        r_kw = set((rec.get("keywords") or "").split())
        if t_tokens and r_kw:
            overlap = len(set(t_tokens) & r_kw)
            if overlap >= max(2, int(len(t_tokens) * 0.45)):
                return True, rec.get("title_es"), f"Alta coincidencia temática con '{rec.get('title_es')}'."

    return False, "", ""


def check_topic_similarity(new_title, new_embedding=None, threshold=0.82, entity=None):
    """Verifica si el tema propuesto colisiona con algún video ya hecho o en progreso."""
    is_dup, matched_title, reason = check_topic_duplicate(new_title, entity=entity)
    if is_dup:
        return True, matched_title, 1.0

    conn = get_db()
    rows = conn.execute("SELECT id, title_es, title_en, embedding, entity FROM topics "
                        "WHERE status NOT IN ('rejected', 'backlog')").fetchall()

    if new_embedding:
        for r in rows:
            if r["embedding"]:
                emb = json.loads(r["embedding"])
                sim = cosine_similarity(new_embedding, emb)
                if sim >= threshold:
                    return True, r["title_es"], sim

    return False, None, 0.0


def cosine_similarity(v1, v2):
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(a * b for a, b in zip(v1, v2))
    n1 = math.sqrt(sum(a * a for a in v1))
    n2 = math.sqrt(sum(b * b for b in v2))
    return dot / (n1 * n2) if (n1 and n2) else 0.0


def register_topic(title_es, title_en, slug, category, summary, embedding=None, status="approved", entity=None):
    conn = get_db()
    emb_json = json.dumps(embedding) if embedding else None
    with conn:
        cur = conn.execute("""
            INSERT OR REPLACE INTO topics (title_es, title_en, slug, category, summary, embedding, status, entity)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (title_es, title_en, slug, category, summary, emb_json, status, entity))
        row_id = cur.lastrowid

    # Auto-registrar en memoria permanente si status es completed o in_progress
    if status in ("completed", "approved", "in_progress"):
        record_completed_production(
            title_es=title_es,
            entity=entity or "",
            slug=slug,
            category=category,
            title_en=title_en,
            notes=summary or ""
        )
    return row_id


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
        is_dup, _, _ = check_topic_duplicate(r["title_es"], entity=r["entity"])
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
    slug = "backlog-" + re.sub(r"[^a-z0-9]+", "-", (c.get("entity") or c.get("title_es", "")).lower()).strip("-")[:60]
    extra = json.dumps({"core_conflict": c.get("core_conflict", ""), "angle": c.get("angle", "")}, ensure_ascii=False)
    conn = get_db()
    with conn:
        conn.execute("INSERT OR IGNORE INTO topics (title_es, title_en, slug, category, summary, status, entity) "
                     "VALUES (?, ?, ?, ?, ?, 'backlog', ?)",
                     (c.get("title_es", ""), c.get("title_en", ""), slug, c.get("category", ""), extra, c.get("entity")))


def reserve_topic(c: dict):
    """Marca el tema elegido como 'in_progress' YA, para que aunque la producción falle no se repita."""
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
'''

brain_path.write_text(code, encoding="utf-8")
print("brain/brain.py successfully updated with permanent memory architecture.")
