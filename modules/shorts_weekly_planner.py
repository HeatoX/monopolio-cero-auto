"""Planificador y Gestor de Producción Semanal de YouTube Shorts — MONOPOLIO CERO.

Arquitectura:
1. Memoria Anti-Repetición (Cerebro):
   - Escanea brain.db, LISTOS_PARA_SUBIR/ (ES y EN), work/ y brain/shorts_history.json.
   - Impide terminantemente repetir empresas, cárteles o temas ya cubiertos.
2. Planificador Semanal (7 Días):
   - Genera 7 temas equilibrados entre las 6 ramas editoriales (Lunes a Domingo).
3. Cola de Producción Secuencial (1 a 1):
   - Procesa cada Short de forma individual para proteger rendimiento de CPU/GPU/RAM.
   - Cada día produce versión en Español y versión en Inglés (14 masters listos).
"""

import os
import sys
import re
import json
import time
import sqlite3
import threading
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

# Blindar stdout/stderr en Windows contra UnicodeEncodeError
try:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
BRAIN_DIR = ROOT / "brain"
HISTORY_FILE = BRAIN_DIR / "shorts_history.json"
DB_PATH = BRAIN_DIR / "brain.db"


def _normalize_text(s: str) -> str:
    """Normaliza texto para comparación semántica básica sin acentos."""
    s = "".join(c for c in unicodedata.normalize("NFD", str(s or "")) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


_STOP_WORDS_TITLES = {
    "monopolio", "secreto", "secreta", "gran", "mundo", "historia", "por", "que", 
    "como", "para", "sobre", "controla", "mentira", "verdad", "oculta", "caso",
    "real", "imperio", "detras", "negocio", "cartel", "quiere", "millones", "billones", "empresa",
    "privada", "robo", "banco", "boveda", "sistema", "pacto", "guerra", "sombra", "poder", "hombre",
    "planeta", "tierra", "mundial", "ciudad", "ciudades", "estados", "unidos", "silencio", "reserva",
    "federal", "diamantes", "fortuna", "archivos", "operacion", "proyecto", "ciento", "miles", "siglo"
}

_GENERIC_ENTITY_STOPWORDS = _STOP_WORDS_TITLES | {
    "group", "cartel", "foundation", "entertainment", "technologies", "corporation", "company",
    "international", "national", "general", "motors", "bank", "robbery", "heist", "diamond",
    "airlines", "flight", "spyware", "project", "conspiracy", "streetcar", "sugar", "research",
    "credit", "commerce", "affair", "espionage", "room", "family", "brothers", "foods", "brands",
    "global", "world", "system", "systems", "labs", "laboratory", "network", "networks", "energy"

}


def _extract_entity_tokens(ent_str: str) -> set[str]:
    """Extrae tokens y nombres corporativos clave de una entidad (limpiando subsidiarias y paréntesis)."""
    norm = _normalize_text(ent_str)
    if not norm:
        return set()
    tokens = {norm}
    # Dividir por conectores habituales
    parts = re.split(r"[\/\(\)\,\-\&]+", str(ent_str or "").lower())
    for p in parts:
        p_norm = _normalize_text(p)
        if len(p_norm) >= 3:
            tokens.add(p_norm)
    # Extraer palabras individuales significativas (>=4 caracteres)
    words = [w for w in norm.split() if len(w) >= 5 and w not in _GENERIC_ENTITY_STOPWORDS]
    for w in words:
        tokens.add(w)
    return tokens


def get_all_used_topics_and_entities() -> dict:
    """Recopila todo el historial de temas y entidades ya producidos o registrados (memoria profunda)."""
    used = {
        "entities": set(),
        "entity_tokens": set(),
        "titles": set(),
        "title_words": set(),
        "slugs": set(),
        "records": []
    }

    # 0. Memoria Permanente Indestructible (brain.db + permanent_history.json)
    try:
        from brain.brain import get_permanent_memory
        p_mem = get_permanent_memory()
        used["entities"].update(p_mem["entities"])
        used["entity_tokens"].update(p_mem["entity_tokens"])
        used["titles"].update(p_mem["titles"])
        used["slugs"].update(p_mem["slugs"])
        used["records"].extend(p_mem["records"])
        for kw in p_mem["keywords"]:
            if len(kw) >= 4 and kw not in _STOP_WORDS_TITLES:
                used["title_words"].add(kw)
    except Exception as _e_pmem:
        pass

    # 1. Archivo histórico dedicado de shorts
    if HISTORY_FILE.exists():
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                for item in data:
                    ent = _normalize_text(item.get("entity", ""))
                    tit_es = _normalize_text(item.get("title_es", item.get("topic_es", "")))
                    tit_en = _normalize_text(item.get("title_en", item.get("topic_en", "")))
                    slug = _normalize_text(item.get("slug", ""))
                    if ent:
                        used["entities"].add(ent)
                        used["entity_tokens"].update(_extract_entity_tokens(item.get("entity", "")))
                    if tit_es:
                        used["titles"].add(tit_es)
                        used["title_words"].update([w for w in tit_es.split() if len(w) >= 4 and w not in _STOP_WORDS_TITLES])
                    if tit_en:
                        used["titles"].add(tit_en)
                    if slug:
                        used["slugs"].add(slug)
                    used["records"].append(item)
        except Exception:
            pass

    # 2. Base de datos brain.db
    if DB_PATH.exists():
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            rows = c.execute("SELECT title_es, entity, slug FROM topics WHERE status != 'rejected'").fetchall()
            for r in rows:
                t, e, s = r
                if e:
                    used["entities"].add(_normalize_text(e))
                    used["entity_tokens"].update(_extract_entity_tokens(e))
                if t:
                    norm_t = _normalize_text(t)
                    used["titles"].add(norm_t)
                    used["title_words"].update([w for w in norm_t.split() if len(w) >= 4 and w not in _STOP_WORDS_TITLES])
                if s:
                    used["slugs"].add(_normalize_text(s))
            conn.close()
        except Exception:
            pass

    # 3. Directorios físicos en LISTOS_PARA_SUBIR (ES y EN) y work/
    scan_folders = []
    for lang in ["ES", "EN"]:
        target_dir = ROOT / "LISTOS_PARA_SUBIR" / lang
        if target_dir.exists():
            scan_folders.extend([f for f in target_dir.glob("*") if f.is_dir()])

    work_dir = ROOT / "work"
    if work_dir.exists():
        scan_folders.extend([f for f in work_dir.glob("*") if f.is_dir() and not f.name.startswith("_")])

    alias_map = {
        "bo": "boeing",
        "boeing": "boeing",
        "mc": "mcdonald",
        "mcdonald": "mcdonald",
        "mcdonalds": "mcdonald",
        "purdue": "purdue",
        "apple": "apple",
        "enron": "enron",
        "red bull": "red bull",
        "red-bull": "red bull",
        "tesla": "tesla",
        "tiktok": "tiktok",
        "ferrari": "ferrari",
        "lamborghini": "lamborghini",
    }

    for folder in scan_folders:
        if not list(folder.glob("*.mp4")):
            continue
        norm_name = _normalize_text(folder.name)
        used["slugs"].add(norm_name)

        # Extraer palabras del nombre de la carpeta como tokens
        if not list(folder.glob("*.mp4")):
            continue
        folder_words = [w for w in norm_name.split() if len(w) >= 6 and not w.isdigit() and w not in _GENERIC_ENTITY_STOPWORDS and w not in ("2026", "short", "monopolio", "para", "subir", "work")]
        for fw in folder_words:
            used["entity_tokens"].add(fw)

        # Mapeo de prefijos/sufijos y marcas de carpetas conocidas
        for alias_key, full_brand in alias_map.items():
            norm_alias = _normalize_text(alias_key)
            if (
                norm_alias in norm_name or
                folder.name.lower().endswith(f"-{alias_key}") or
                folder.name.lower().endswith(f"_{alias_key}") or
                folder.name.lower().startswith(f"{alias_key}-")
            ):
                norm_b = _normalize_text(full_brand)
                used["entities"].add(norm_b)
                used["entity_tokens"].add(norm_b)

        # 3.1. short_data.json (Fuente de máxima fidelidad)
        short_data_file = folder / "short_data.json"
        if short_data_file.exists():
            try:
                sdata = json.loads(short_data_file.read_text(encoding="utf-8", errors="ignore"))
                for key_ent in ("left_pill_es", "left_pill_en", "entity"):
                    raw_e = sdata.get(key_ent, "")
                    if raw_e:
                        norm_e = _normalize_text(raw_e)
                        used["entities"].add(norm_e)
                        used["entity_tokens"].update(_extract_entity_tokens(raw_e))
                for key_tit in ("title_es", "title_en"):
                    raw_t = sdata.get(key_tit, "")
                    if raw_t:
                        norm_t = _normalize_text(raw_t)
                        used["titles"].add(norm_t)
                        used["title_words"].update([w for w in norm_t.split() if len(w) >= 4 and w not in _STOP_WORDS_TITLES])
                meta_es = sdata.get("youtube_metadata_es", {})
                meta_en = sdata.get("youtube_metadata_en", {})
                for tag in (meta_es.get("tags", []) + meta_en.get("tags", [])):
                    if isinstance(tag, str) and len(tag) >= 3:
                        norm_tag = _normalize_text(tag)
                        if norm_tag in ("boeing", "mcdonald", "mcdonalds", "apple", "tesla", "tiktok", "red bull", "enron", "purdue", "ferrari"):
                            used["entities"].add(norm_tag)
                            used["entity_tokens"].add(norm_tag)
            except Exception:
                pass

        # 3.2. Fichas de publicación YouTube
        for meta_filename in ("SUBIR_A_YOUTUBE.md", "FICHA_YOUTUBE_COPIAR.txt"):
            meta_file = folder / meta_filename
            if meta_file.exists():
                try:
                    lines = meta_file.read_text(encoding="utf-8", errors="ignore").splitlines()[:15]
                    for line in lines:
                        line_upper = line.upper()
                        if line.startswith("#") or "TÍTULO" in line_upper or "TITULO" in line_upper or "TEMA" in line_upper:
                            clean_l = _normalize_text(line)
                            used["titles"].add(clean_l)
                            used["title_words"].update([w for w in clean_l.split() if len(w) >= 4 and w not in _STOP_WORDS_TITLES])
                            for brand_check in ("boeing", "mcdonald", "apple", "enron", "purdue", "red bull", "tesla", "tiktok", "ferrari"):
                                if brand_check in clean_l:
                                    used["entities"].add(brand_check)
                                    used["entity_tokens"].add(brand_check)
                except Exception:
                    pass

    return used


def is_topic_already_used(topic_item: dict, used: dict) -> bool:
    """Verificación estricta de no repetición: Compara entidad, tokens corporativos y palabras clave de título."""
    ent_raw = topic_item.get("entity", "")
    tit_raw = topic_item.get("title_es", "")
    ent_norm = _normalize_text(ent_raw)
    tit_norm = _normalize_text(tit_raw)

    if not ent_norm and not tit_norm:
        return False

    # 1. Coincidencia exacta de entidad o título
    if ent_norm in used["entities"] or tit_norm in used["titles"] or (len(tit_norm) >= 18 and any(tit_norm[:22].strip() in us for us in used["slugs"])):
        return True

    # 1.1. Coincidencia de subcadena directa (ej. "boeing" en "Boeing 737 MAX", o "mcdonald" en "McDonald's")
    for ue in used["entities"]:
        if len(ue) >= 4:
            if ue in ent_norm or ue in tit_norm:
                return True
            if ent_norm and ent_norm in ue:
                return True

    # 2. Coincidencia de tokens corporativos
    cand_tokens = _extract_entity_tokens(ent_raw)
    for ct in cand_tokens:
        if ct in used["entity_tokens"]:
            return True
        for ue in used["entities"]:
            if len(ct) >= 5 and len(ue) >= 5 and ct not in _GENERIC_ENTITY_STOPWORDS and ue not in _GENERIC_ENTITY_STOPWORDS and (ct == ue or ct in ue.split() or ue in ct.split()):
                return True
        for us in used["slugs"]:
            if len(ct) >= 5 and ct not in _GENERIC_ENTITY_STOPWORDS and ct in us.split():
                return True

    # 3. Verificar si algún token ya usado está contenido en el título candidato
    for ut in used["entity_tokens"]:
        if len(ut) >= 6 and ut not in _GENERIC_ENTITY_STOPWORDS and ut in tit_norm.split():
            return True

    # 4. Coincidencia de palabras clave del título (>35% de solapamiento distintivo)
    cand_words = set(w for w in tit_norm.split() if len(w) >= 4 and w not in _STOP_WORDS_TITLES)
    if cand_words:
        for past_tit in used["titles"]:
            past_words = set(w for w in past_tit.split() if len(w) >= 4 and w not in _STOP_WORDS_TITLES)
            intersection = cand_words.intersection(past_words)
            n_cand = max(1, len(cand_words))
            if len(intersection) >= 3 and (len(intersection) / n_cand) >= 0.50:
                return True

    return False





def check_24h_upload_cooldown(min_hours: float = 18.0) -> dict:
    """Protector de Cadencia Algorítmica Anti-Spam (Fase 5):
    Verifica que hayan pasado al menos 18-24 horas desde el último Short para no canibalizar
    la fase de exploración (Seed Audience) del algoritmo de YouTube Shorts."""
    if not HISTORY_FILE.exists():
        return {"can_publish_now": True, "hours_since_last": 999.0, "recommended_slot": "19:00 hrs"}
    try:
        history = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        if not history:
            return {"can_publish_now": True, "hours_since_last": 999.0, "recommended_slot": "19:00 hrs"}
        last_str = history[-1].get("completed_at", "")
        last_dt = datetime.strptime(last_str, "%Y-%m-%d %H:%M:%S")
        elapsed_h = (datetime.now() - last_dt).total_seconds() / 3600.0
        return {
            "can_publish_now": elapsed_h >= min_hours,
            "hours_since_last": round(elapsed_h, 1),
            "wait_hours": round(max(0.0, min_hours - elapsed_h), 1),
            "recommended_slot": "13:00 - 15:00 hrs o 19:00 - 21:00 hrs (1 Short cada 24h)"
        }
    except Exception:
        return {"can_publish_now": True, "hours_since_last": 999.0, "recommended_slot": "19:00 hrs"}


def register_completed_short(item_data: dict):
    """Guarda un short o documental completado en el cerebro (shorts_history.json + brain.db) para que nunca se repita."""
    BRAIN_DIR.mkdir(parents=True, exist_ok=True)
    raw_title_es = str(item_data.get("title_es") or item_data.get("topic_es") or "").strip()
    raw_title_en = str(item_data.get("title_en") or item_data.get("topic_en") or "").strip()
    raw_entity = str(item_data.get("entity") or "").strip()
    raw_cat = str(item_data.get("branch") or item_data.get("category") or "Shorts").strip()
    raw_slug = str(item_data.get("slug") or "").strip()

    # Resolver entidad canónica desde CATALOG_TOPICS si coincide por título o entidad
    try:
        from modules.topic_catalog import CATALOG_TOPICS
        norm_t = _normalize_text(raw_title_es)
        norm_e = _normalize_text(raw_entity)
        for ct in CATALOG_TOPICS:
            ct_t = _normalize_text(ct.get("title_es", ""))
            ct_e = _normalize_text(ct.get("entity", ""))
            if (norm_t and ct_t and (norm_t == ct_t or norm_t in ct_t or ct_t in norm_t)) or (norm_e and ct_e and norm_e == ct_e):
                if not raw_entity:
                    raw_entity = ct.get("entity", "")
                if not raw_title_en:
                    raw_title_en = ct.get("title_en", "")
                if raw_cat in ("", "Shorts", "General"):
                    raw_cat = ct.get("category", raw_cat)
                break
    except Exception:
        pass

    history = []
    if HISTORY_FILE.exists():
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                history = json.load(f)
        except Exception:
            history = []

    norm_new_t = _normalize_text(raw_title_es)
    norm_new_e = _normalize_text(raw_entity)
    already_in_hist = False
    for h in history:
        ht = _normalize_text(h.get("topic_es") or h.get("title_es") or "")
        he = _normalize_text(h.get("entity") or "")
        if (norm_new_t and ht == norm_new_t) or (norm_new_e and len(norm_new_e) >= 4 and he == norm_new_e):
            already_in_hist = True
            break

    if not already_in_hist and (raw_title_es or raw_entity):
        history.append({
            "topic_es": raw_title_es,
            "topic_en": raw_title_en or raw_title_es,
            "entity": raw_entity,
            "category": raw_cat,
            "slug": raw_slug,
            "day": item_data.get("day", "Individual"),
            "completed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    # Registrar en el Cerebro Central Permanente indestructible
    try:
        from brain.brain import record_completed_production
        record_completed_production(
            title_es=raw_title_es or raw_entity,
            entity=raw_entity,
            slug=raw_slug,
            video_type="short",
            category=raw_cat,
            title_en=raw_title_en,
            notes=item_data.get("day", "Short")
        )
    except Exception as _e_rec:
        pass

    # Registrar también en brain.db (actualizando si estaba en in_progress)
    try:
        from brain.brain import get_db
        conn = get_db()
        slug = raw_slug or _normalize_text(raw_title_es or raw_entity).replace(" ", "-")[:45]
        if slug:
            with conn:
                conn.execute("""
                    INSERT OR REPLACE INTO topics (title_es, title_en, slug, category, entity, status, completed_at)
                    VALUES (?, ?, ?, ?, ?, 'completed', CURRENT_TIMESTAMP)
                """, (raw_title_es or raw_entity, raw_title_en or raw_title_es or raw_entity, slug, raw_cat, raw_entity))
        conn.close()
    except Exception:
        pass


DAYS_METADATA = [
    {
        "day": "Lunes",
        "branch": "Monopolios Cotidianos & Consumo",
        "desc": "Lo que tocas y compras a diario: comida rápida, café, gafas, entradas, supermercados",
        "pref_categories": ["Monopolios Cotidianos"],
        "pref_pillars": ["cotidianos"],
        "pref_entities": ["McDonald's", "Starbucks", "Zara", "Luxottica", "Ticketmaster", "Costco", "Sysco", "Tetra Pak", "AB InBev", "Nestlé"]
    },
    {
        "day": "Martes",
        "branch": "True Crime, Fraudes & Caídas Históricas",
        "desc": "Escándalos criminales de cuello blanco, estafas y el colapso de gigantes corporativos",
        "pref_categories": ["True Crime & Fraudes", "Ascenso y Caída de Gigantes"],
        "pref_pillars": ["true_crime", "ascenso_caida"],
        "pref_entities": ["Blockbuster", "WeWork", "FTX", "Theranos", "Enron", "Nokia", "Kodak", "Lehman Brothers", "Wirecard", "Madoff"]
    },
    {
        "day": "Miércoles",
        "branch": "Guerras Empresariales & Rivalidades",
        "desc": "Duelos de miles de millones, traiciones de fundadores y batallas por el mercado",
        "pref_categories": ["Guerras Empresariales"],
        "pref_pillars": ["guerras_empresariales"],
        "pref_entities": ["Nike vs Adidas", "Coca-Cola vs Pepsi", "PlayStation vs Xbox", "Apple vs Microsoft", "Red Bull", "Monster", "Netflix vs Blockbuster", "Boeing vs Airbus", "Uber vs Lyft"]
    },
    {
        "day": "Jueves",
        "branch": "Guerra Psicológica, Redes & Adicción",
        "desc": "La ciencia de la dopamina, casinos digitales, algoritmos y captura de atención",
        "pref_categories": ["Guerra Psicológica & Adicción"],
        "pref_pillars": ["adiccion"],
        "pref_entities": ["TikTok", "Instagram", "Tinder", "OnlyFans", "Shein", "Temu", "Spotify", "Purdue Pharma", "Philip Morris", "Juul", "Roblox"]
    },
    {
        "day": "Viernes",
        "branch": "Geopolítica, Microchips & Cuellos de Botella",
        "desc": "Poder global, rutas marítimas, energía, litio y fábricas que controlan el mundo",
        "pref_categories": ["Geopolítica & Cuellos de Botella"],
        "pref_pillars": ["geopolitica"],
        "pref_entities": ["TSMC", "ASML", "Canal de Panamá", "Canal de Suez", "OPEP", "Aramco", "Tierras Raras", "Maersk", "Boeing", "SpaceX", " Huawei"]
    },
    {
        "day": "Sábado",
        "branch": "Inteligencia Artificial & Big Tech",
        "desc": "El monopolio computacional, chips de IA, nube y los dueños de internet",
        "pref_categories": ["Inteligencia Artificial & Big Tech"],
        "pref_pillars": ["ia_tech"],
        "pref_entities": ["OpenAI", "Nvidia", "Google", "Amazon", "Microsoft", "Apple", "Meta", "Palantir", "Oracle", "ARM"]
    },
    {
        "day": "Domingo",
        "branch": "Imperios de Lujo, Dinastías & Titanes",
        "desc": "Escasez artificial, familias billonarias, fondos dueños del mundo y jugadas maestras",
        "pref_categories": ["Poder en la Sombra & Dinastías", "Titanes & Innovación"],
        "pref_pillars": ["dinastias", "titanes_innovacion"],
        "pref_entities": ["Rolex", "Ferrari", "Hermès", "LVMH", "BlackRock", "Vanguard", "De Beers", "IKEA", "Nintendo", "Lego", "Porsche"]
    }
]


def _viralize_b2c_short_title(title: str, entity: str, lang: str = "es", use_ai: bool = True) -> str:
    """Transforma CUALQUIER título en un gancho B2C ultra-viral de alto CTR con ángulos variados."""
    t = str(title or "").strip()
    if not t:
        return t

    # 1. Rewrites manuales para marcas específicas (máxima calidad garantizada)
    low = f"{t.lower()} {str(entity or '').lower()}"
    _manual = {
        "es": [
            ("match group", "La Gran Mentira de Tinder: Todas las Apps de Citas Tienen el Mismo Dueño 💔"),
            ("ab inbev", "La Ilusión de la Cerveza: 1 Sola Empresa Es Dueña de TODAS 🍺"),
            ("luxottica", "Tus Gafas Cuestan $300 Pero Fabricarlas Cuesta $15: El Monopolio 🕶️"),
            ("de beers", "La Gran Mentira de los Diamantes: No Son Raros, Están Escondidos 💎"),
            ("rolex", "La Paradoja de Rolex: El Imperio de $10.000M Que NO Tiene Dueño ⌚"),
            ("ferrari", "Ferrari Te Prohíbe Comprar sus Autos Aunque Tengas Millones 🏎️"),
            ("costco", "Costco Amenazó de Muerte por Subir su Hot Dog a $1.50 🌭"),
            ("spotify", "Spotify Gana Millones Pero Paga $0.003 por Canción 🎧"),
            ("spacex", "SpaceX Acaba de Monopolizar el Espacio Exterior 🚀"),
            ("general motors", "General Motors Destruyó los Trenes Eléctricos para Venderte Autos 🚌"),
            ("cia", "La Empresa Suiza que Vendió a 120 Países a la CIA 🕵️"),
            ("dupont", "DuPont Ocultó este Químico en el 99% de los Humanos 🧪"),
            ("palantir", "Palantir: El Software Militar que Conoce Tu Próximo Paso 👁️"),
            ("binance", "El Golpe de $6.400M que Casi Quiebra a Binance en Minutos 💥"),
            ("ikea", "IKEA Te Hace Montar Muebles Gratis y te Convence de que Ahorras 🛋️"),
            ("apple", "Apple Cobra un Diezmo del 30% en Cada App de Tu Teléfono 📱"),
            ("cables submarinos", "Google Controla el 99% del Internet del Mar 🌊"),
            ("philip morris", "Marlboro: La Química Secreta de la Nicotina 🧪"),
            ("lego", "Lego: El Carpintero Que Superó 3 Incendios 🧱"),
            ("ticketmaster", "La Mafia de los Conciertos: Por Qué Tus Entradas Cuestan el DOBLE 🎟️"),
            ("sysco", "Por Qué TODOS los Restaurantes Saben Igual: El Monopolio de Tu Comida 🍔"),
            ("mckinsey", "Los Consultores En La Sombra Que Dirigen Gobiernos Sin Ser Elegidos 🕴️"),
        ],
        "en": [
            ("match group", "The Dating App Lie: 1 Company Owns Tinder, Hinge & OkCupid 💔"),
            ("ab inbev", "The Beer Illusion: 1 Mega-Cartel Secretly Owns EVERY Brand 🍺"),
            ("luxottica", "Your $300 Glasses Cost $15 to Make: The Eyewear Monopoly 🕶️"),
            ("de beers", "The Biggest Lie in History: Diamonds Aren't Actually Rare 💎"),
            ("rolex", "The $10B Luxury Empire With ZERO Owners: Inside Rolex ⌚"),
            ("ferrari", "Why Millions of Dollars STILL Can't Buy You a New Ferrari 🏎️"),
            ("ticketmaster", "The Concert Ticket Mafia: Why Your Tickets Cost DOUBLE 🎟️"),
            ("sysco", "Why Every Restaurant Tastes the Same: The Hidden Food Monopoly 🍔"),
            ("mckinsey", "The Shadow Advisors Running Governments Without Being Elected 🕴️"),
        ]
    }
    for k, v in _manual.get(lang, _manual["es"]):
        if k in low:
            return v

    # 2. Gemini: generar título viral para CUALQUIER tema sin caer en clichés repetitivos
    if not use_ai:
        return t
    try:
        from modules.script import generate_gemini_content
        entity_name = str(entity or "").strip() or t
        if lang == "es":
            prompt = f"""Genera UN título viral para YouTube Short sobre: "{entity_name}"
Título base: "{t}"

REGLAS ESTRICTAS:
- Máximo 56 caracteres + 1 emoji al final
- PROHIBIDO usar las palabras trilladas "SECRETO" o "NADIE" juntas
- Usa la marca/empresa FAMOSA que la gente conoce
- Incluye cifra, paradoja, traición o pregunta directa que despierte curiosidad inmediata
- Ejemplos de ángulos distintos:
  * "Cobran $300 Por Algo Que Cuesta $12 Fabricar: {entity_name} 🤯"
  * "El Error de $50.000 Millones Que Hundió a {entity_name} 📉"
  * "¿Por Qué Es Imposible Competir Contra {entity_name}? ⚠️"
  * "La Jugada Sucia Con La Que {entity_name} Eliminó a Sus Rivales ♟️"

Responde SOLO el título, nada más."""
        else:
            prompt = f"""Generate ONE viral YouTube Short title about: "{entity_name}"
Original title: "{t}"

STRICT RULES:
- Maximum 56 characters + 1 emoji at the end
- DO NOT overuse generic words like "SECRET" or "NOBODY"
- Use the famous brand name people know
- Focus on a concrete dollar figure, betrayal, paradox, or ruthless business move

Respond ONLY with the title, nothing else."""

        result = generate_gemini_content(prompt, temperature=0.85)
        result = result if isinstance(result, str) else getattr(result, "text", None)
        if result:
            viral_title = result.strip().strip('"').strip("'").strip()
            if 10 < len(viral_title) < 82 and not viral_title.startswith("{"):
                return viral_title
    except Exception:
        pass

    return t


def _get_trending_catalog_matches(available_catalog: list) -> list:
    """Detecta qué temas del catálogo coinciden con tendencias actuales (Google Trends + Gemini)."""
    trending_keywords = set()

    # 1. Google Trends RSS — Daily Trending Searches (EE.UU. y global)
    try:
        import xml.etree.ElementTree as ET
        import urllib.request
        rss_urls = [
            "https://trends.google.com/trends/trendingsearches/daily/rss?geo=US",
            "https://trends.google.com/trends/trendingsearches/daily/rss?geo=",  # global
        ]
        for rss_url in rss_urls:
            try:
                req = urllib.request.Request(rss_url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=5) as resp:
                    tree = ET.parse(resp)
                    for item in tree.findall(".//item"):
                        title = item.findtext("title", "")
                        if title:
                            trending_keywords.update(w.lower() for w in title.split() if len(w) >= 4)
                        for news in item.findall(".//{https://trends.google.com/trends/trendingsearches/daily}news_item"):
                            news_title = news.findtext("{https://trends.google.com/trends/trendingsearches/daily}news_item_title", "")
                            if news_title:
                                trending_keywords.update(w.lower() for w in news_title.split() if len(w) >= 4)
            except Exception:
                continue
    except Exception:
        pass

    # 2. Gemini Intelligence — pedir los temas empresariales más virales del momento
    try:
        from modules.script import generate_gemini_content
        resp = generate_gemini_content(
            contents=(
                "List the top 10 most trending business/corporate/tech company names "
                "in the news TODAY worldwide. Just company names, one per line, nothing else. "
                "Focus on: scandals, lawsuits, stock crashes, product launches, CEO controversies."
            ),
            temperature=0.3
        )
        for line in resp.text.strip().split("\n"):
            clean = line.strip().strip("0123456789.-) ").lower()
            if len(clean) >= 3:
                trending_keywords.update(w for w in clean.split() if len(w) >= 4)
    except Exception:
        pass

    if not trending_keywords:
        return []

    # 3. Cruzar trending keywords con entidades del catálogo
    matches = []
    for item in available_catalog:
        entity_lower = item.get("entity", "").lower()
        entity_words = set(w for w in _normalize_text(entity_lower).split() if len(w) >= 4)
        overlap = entity_words & trending_keywords
        if overlap:
            matches.append((len(overlap), item))

    matches.sort(key=lambda x: -x[0])
    return [item for _, item in matches[:5]]


VIRALITY_CACHE = BRAIN_DIR / "virality_scores.json"


def _rank_topics_by_virality(available_catalog: list) -> list:
    """Ordena los temas disponibles combinando potencial viral + rotación aleatoria amplia.

    Desbloquea el catálogo completo de 250+ temas para evitar que siempre salgan las mismas
    10-15 marcas conocidas.
    """
    import random
    if not available_catalog:
        return available_catalog

    cache = {}
    if VIRALITY_CACHE.exists():
        try:
            cache = json.loads(VIRALITY_CACHE.read_text(encoding="utf-8"))
        except Exception:
            cache = {}

    def _key(item):
        return _normalize_text(item.get("entity", "") or item.get("title_es", ""))

    # Prioridad Máxima: Casos S-Tier (Poder Oscuro, Golpes al Sistema, Cárteles y Misterios Forenses)
    _DARK_POWER_BONUS = {
        "bangladesh bank", "lazarus", "room 39", "habitacion 39", "phoebus", "pegasus", "dupont",
        "antwerp", "amberes", "cooper", "arkhipov", "mh370", "satoshi", "cicada", "blackrock",
        "purdue", "sackler", "fentanilo", "enron", "ftx", "theranos", "boeing", "asml", "tsmc",
        "luxottica", "ticketmaster", "palantir", "openai", "nvidia", "rolex", "ferrari", "de beers"
    }
    # Penalización de temas de "curiosidad amable / marketing escolar" que mostraron bajo CTR en analítica
    _OBSCURE_OR_TRIVIA_DEMOTE = {
        "abcd group", "adm", "bunge", "louis dreyfus", "givaudan", "firmenich", "ykk group",
        "costco", "hot dog", "ikea", "nintendo", "lego", "kodak", "nokia"
    }

    def _calculate_effective_score(it):
        k = _key(it)
        if it.get("tier") == "S_TIER_VIRAL":
            return round(min(10.0, 9.6 + random.uniform(-0.2, 0.4)), 2)
        base = float(cache.get(k, 7.8))
        if any(dem in k for dem in _OBSCURE_OR_TRIVIA_DEMOTE):
            return min(base, 4.8)
        if any(dp in k for dp in _DARK_POWER_BONUS):
            base = max(base, 8.8) + 0.4
        jitter = random.uniform(-0.8, 0.8)
        return round(min(10.0, max(4.5, base + jitter)), 2)

    ranked = sorted(
        (dict(it, _viral_score=_calculate_effective_score(it)) for it in available_catalog),
        key=lambda it: it["_viral_score"], reverse=True
    )
    top = [f"{it.get('entity', '?')} ({it['_viral_score']:.1f})" for it in ranked[:7]]
    try:
        print(f"[planner] 🎲 Pool variado activado ({len(ranked)} temas elegibles). Top muestra: {', '.join(top)}")
    except Exception:
        pass
    return ranked


def generate_weekly_shorts_plan(custom_prefs: dict = None, style: str = "monopolio") -> list[dict]:
    """Genera un plan de 7 Shorts (Lunes a Domingo) garantizando 100% variedad de ramas y cero repetición."""
    import random
    from modules.channel_profiles import normalize_style
    style = normalize_style(style)
    if style == "sapiens":
        from modules.topic_catalog_sapiens import SAPIENS_CATALOG_TOPICS as CATALOG_TOPICS, DAYS_METADATA_SAPIENS as _DAYS_META
        refresh_catalog = None
    else:
        from modules.topic_catalog import CATALOG_TOPICS, refresh_catalog
        _DAYS_META = DAYS_METADATA
    used = get_all_used_topics_and_entities()

    used_entities = set(used.get("entities", set()))
    available_count = sum(1 for t in CATALOG_TOPICS
                         if _normalize_text(t.get("entity", "")) not in used_entities)
    if refresh_catalog and available_count < 50:
        try:
            new_count = refresh_catalog(max_new=10)
            if new_count > 0:
                import importlib
                import modules.topic_catalog
                importlib.reload(modules.topic_catalog)
                from modules.topic_catalog import CATALOG_TOPICS as _fresh
                print(f"[planner] 🔄 Catálogo actualizado: {len(_fresh)} temas totales ({available_count + new_count} disponibles)")
        except Exception as e:
            print(f"[planner] ⚠️ Auto-refresh falló: {e}")

    used_copy = {
        "entities": set(used["entities"]),
        "entity_tokens": set(used["entity_tokens"]),
        "titles": set(used["titles"]),
        "title_words": set(used["title_words"]),
        "slugs": set(used["slugs"]),
        "records": list(used["records"])
    }

    # Descartar previamente todos los temas ya usados
    available_catalog = [item for item in CATALOG_TOPICS if not is_topic_already_used(item, used_copy)]
    available_catalog = _rank_topics_by_virality(available_catalog)

    plan = []
    base_date = datetime.now()

    for idx, day_info in enumerate(_DAYS_META):
        target_date = (base_date + timedelta(days=idx+1)).strftime("%Y-%m-%d")
        day_name = day_info["day"]
        branch_name = day_info["branch"]

        chosen_topic = None

        # 1. Buscar estrictamente en la categoría/pilar que corresponde a ese día de la semana
        pref_cats = [c.lower() for c in day_info.get("pref_categories", [])]
        pref_pillars = [p.lower() for p in day_info.get("pref_pillars", [])]
        strict_branch_candidates = []
        secondary_entity_candidates = []

        for cat_item in list(available_catalog):
            if is_topic_already_used(cat_item, used_copy):
                available_catalog.remove(cat_item)
                continue

            item_cat = cat_item.get("category", "").lower()
            item_pil = cat_item.get("pillar", "").lower()
            item_ent = _normalize_text(cat_item.get("entity", ""))

            is_strict_cat = (
                any(c in item_cat for c in pref_cats) or
                (item_pil and item_pil in pref_pillars)
            )
            if is_strict_cat:
                strict_branch_candidates.append(cat_item)
            elif any(_normalize_text(p) in item_ent for p in day_info.get("pref_entities", [])):
                secondary_entity_candidates.append(cat_item)

        pool_for_day = strict_branch_candidates or secondary_entity_candidates
        if pool_for_day:
            # Elegir aleatoriamente entre TODOS los candidatos válidos de esa rama (no solo el top 1)
            s_tier_in_branch = [c for c in pool_for_day if c.get("tier") == "S_TIER_VIRAL"]
            global_s_tier = [c for c in available_catalog if c.get("tier") == "S_TIER_VIRAL" and not is_topic_already_used(c, used_copy)]
            eligible = s_tier_in_branch or global_s_tier or [c for c in pool_for_day if c.get("_viral_score", 7.0) >= 6.2] or pool_for_day
            chosen_topic = random.choice(eligible)
            if chosen_topic in available_catalog:
                available_catalog.remove(chosen_topic)

        # 2. Si no hubo coincidencia en esa rama, elegir de cualquier tema virgen disponible
        if not chosen_topic and available_catalog:
            fresh_pool = [c for c in available_catalog if not is_topic_already_used(c, used_copy)]
            if fresh_pool:
                chosen_topic = random.choice(fresh_pool[:15])
                available_catalog.remove(chosen_topic)

        # 3. Fallback de reserva si todo el catálogo estuviera agotado
        if not chosen_topic:
            SAFE_RESERVE = [
                {"entity": "Nike vs Adidas", "category": "Guerras Empresariales", "title_es": "Nike vs Adidas: La Guerra de Dos Hermanos Que Se Odiaban a Muerte 👟", "title_en": "Nike vs Adidas: The Billion-Dollar Blood Feud 👟", "short_punchline": "Dos hermanos alemanes que se odiaban crearon la industria del calzado deportivo."},
                {"entity": "Blockbuster", "category": "Ascenso y Caída de Gigantes", "title_es": "Se Rieron de Netflix en su Cara: El Error de $50 Millones de Blockbuster 📉", "title_en": "They Laughed at Netflix: Blockbuster's $50M Mistake 📉", "short_punchline": "Se rieron de Netflix y terminaron borrados del mapa."},
                {"entity": "WeWork", "category": "Ascenso y Caída de Gigantes", "title_es": "Cómo Quemar $47.000 Millones Vendiendo Escritorios: La Estafa WeWork 💥", "title_en": "How WeWork Burned $47 Billion Renting Office Desks 💥", "short_punchline": "Cómo alquilar escritorios compartidos casi quiebra a SoftBank."},
                {"entity": "OpenAI", "category": "Inteligencia Artificial & Big Tech", "title_es": "La Traición de ChatGPT: De ONG Sin Fines de Lucro a Imperio de $150B 🤖", "title_en": "The OpenAI Betrayal: From Non-Profit to $150B AI Monopoly 🤖", "short_punchline": "De laboratorio benéfico a la corporación más codiciada de la Tierra."},
                {"entity": "Coca-Cola vs Pepsi", "category": "Guerras Empresariales", "title_es": "Cuando Pepsi Tuvo la Sexta Flota Militar Más Grande del Mundo 🥤", "title_en": "The Soda War: When Pepsi Owned the 6th Largest Navy on Earth 🥤", "short_punchline": "La guerra de colas llevó a Pepsi a negociar submarinos soviéticos."},
                {"entity": "Costco Hot Dog", "category": "Monopolios Cotidianos", "title_es": "Si Subes el Precio del Hot Dog Te Mato: La Regla de $1.50 de Costco 🌭", "title_en": "If You Raise the Hot Dog Price I Will Kill You: Costco's $1.50 Rule 🌭", "short_punchline": "Por qué el fundador de Costco amenazó a su CEO por un dólar cincuenta."},
                {"entity": "Sysco", "category": "Monopolios Cotidianos", "title_es": "Por Qué Todos los Restaurantes Saben Igual: El Monopolio de Tu Comida 🍽️", "title_en": "Why Every Restaurant Tastes the Same: The Hidden Food Monopoly 🍽️", "short_punchline": "Dos empresas privadas controlan el menú de todo el continente."},
                {"entity": "TSMC", "category": "Geopolítica & Cuellos de Botella", "title_es": "La Única Fábrica en Taiwán Que Puede Apagar la Economía Mundial 🔬", "title_en": "The Single Factory in Taiwan That Could Shut Down the World 🔬", "short_punchline": "Sin esta isla, Apple, Nvidia y el Pentágono se detienen en 24 horas."},
                {"entity": "Purdue Pharma", "category": "Guerra Psicológica & Adicción", "title_es": "La Familia Billonaria Que Creó una Epidemia Con Receta Médica 💊", "title_en": "The Billionaire Dynasty That Engineered a Legal Crisis 💊", "short_punchline": "Cómo los Sackler compraron a la ciencia para vender OxyContin."},
            ]
            random.shuffle(SAFE_RESERVE)
            for res_item in SAFE_RESERVE:
                if not is_topic_already_used(res_item, used_copy):
                    chosen_topic = res_item
                    break

        if not chosen_topic:
            fallback_ent = f"Monopolio Caso {idx+1}"
            chosen_topic = {
                "title_es": f"El Monopolio del Día {idx+1}: La Jugada de Miles de Millones",
                "title_en": f"The Billion-Dollar Playbook of Day {idx+1}",
                "entity": fallback_ent,
                "category": branch_name,
                "short_punchline": "Un caso inédito investigado por Monopolio Cero.",
                "badge": "INÉDITO"
            }

        # Registrar de inmediato en used_copy para que los siguientes días de esta semana no lo repitan
        ent_str = chosen_topic.get("entity", "")
        tit_str = _viralize_b2c_short_title(chosen_topic.get("title_es", ""), ent_str, lang="es", use_ai=False)
        tit_en_str = _viralize_b2c_short_title(chosen_topic.get("title_en", ""), ent_str, lang="en", use_ai=False)
        if ent_str:
            used_copy["entities"].add(_normalize_text(ent_str))
            used_copy["entity_tokens"].update(_extract_entity_tokens(ent_str))
        if tit_str:
            used_copy["titles"].add(_normalize_text(tit_str))
            used_copy["title_words"].update([w for w in _normalize_text(tit_str).split() if len(w) >= 4 and w not in _STOP_WORDS_TITLES])

        plan.append({
            "day_index": idx + 1,
            "day": day_name,
            "date": target_date,
            "branch": chosen_topic.get("category") or branch_name,
            "entity": chosen_topic.get("entity", "Corporación"),
            "title_es": tit_str,
            "title_en": tit_en_str,
            "punchline": chosen_topic.get("short_punchline", chosen_topic.get("summary", "")[:90]),
            "badge": "🔥 S-TIER VIRAL" if chosen_topic.get("tier") == "S_TIER_VIRAL" else chosen_topic.get("badge", "CASO REAL"),
            "style": style,
            "duration_hint": "65-75s" if style == "sapiens" else "35-42s",
            "status": "pending",  # pending, running, completed, error
            "progress": 0,
            "result_folders": {}
        })

    return plan


def _batch_viralize_plan_titles(plan: list) -> None:
    """Genera los 14 títulos virales (ES + EN) del plan en UNA sola llamada a Gemini, prohibiendo repetir fórmulas."""
    if not plan:
        return
    try:
        from modules.script import generate_gemini_content
        archetypes = [
            "Ángulo 1 (Cifra/Margen Absurdo: cuánto cuesta fabricarlo vs cuánto te cobran)",
            "Ángulo 2 (Autopsia/Colapso: el error o fraude exacto de miles de millones)",
            "Ángulo 3 (Guerra Sucia/Traición: cómo intentaron aplastar a su rival)",
            "Ángulo 4 (Ingeniería Psicológica: cómo secuestran tu cerebro o tu dinero)",
            "Ángulo 5 (Cuello de Botella Global: por qué el mundo depende de esta sola empresa)",
            "Ángulo 6 (Jugada Maestra Tech: el movimiento despiadado para dominar el futuro)",
            "Ángulo 7 (Paradoja del Poder/Lujo: la regla absurda que nadie puede romper)"
        ]
        lines = "\n".join(
            f'{i}. [{archetypes[(i-1) % max(1, len(archetypes))]}] Entidad: "{d["entity"]}" | Base ES: "{d["title_es"]}" | Dato: "{d.get("punchline", "")}"'
            for i, d in enumerate(plan, 1)
        )
        prompt = f"""Eres el director creativo de títulos de YouTube Shorts (estilo MagnatesMedia / ColdFusion / MrBeast).
Canal ES: MONOPOLIO CERO. Canal EN: MONOPOLY ZERO.

Reescribe el título de cada uno de los 7 días para MÁXIMO CTR en español y en inglés:
REGLAS DE DIVERSIDAD OBLIGATORIAS:
1. PROHIBIDO repetir las palabras "SECRETO" o "NADIE" en más de 1 título de toda la semana. Si las usas en uno, NO puedes usarlas en ningún otro día.
2. Cada día DEBE usar el ángulo narrativo indicado entre corchetes (Cifra absurda, Autopsia, Guerra sucia, Psicología, Cuello de botella, Jugada Tech, Paradoja).
3. Máximo 56 caracteres + 1 emoji relevante al final.
4. Incluye cifras reales ($10B, $300 vs $12, 90%, etc.) o hechos concretos del caso en lugar de frases genéricas.
5. El título EN debe sonar 100% nativo en inglés.

Temas de la semana:
{lines}

Responde SOLO un JSON: [{{"n": 1, "es": "...", "en": "..."}}, ...]"""
        raw = generate_gemini_content(prompt, json_mode=True, temperature=0.85)
        raw = raw if isinstance(raw, str) else getattr(raw, "text", raw)
        data = json.loads(raw.strip().strip("`").removeprefix("json")) if isinstance(raw, str) else raw
        if isinstance(data, dict):
            data = data.get("titles") or data.get("titulos") or list(data.values())[0]
        updated = 0
        for obj in data or []:
            try:
                i = int(obj.get("n")) - 1
            except (TypeError, ValueError, AttributeError):
                continue
            if not (0 <= i < len(plan)):
                continue
            es, en = str(obj.get("es", "")).strip(), str(obj.get("en", "")).strip()
            if 10 < len(es) < 88:
                plan[i]["title_es"] = es
                updated += 1
            if 10 < len(en) < 88:
                plan[i]["title_en"] = en
        print(f"[planner] ✨ Títulos virales diversificados por IA para {updated}/{len(plan)} días")
    except Exception as e:
        print(f"[planner] ⚠️ Títulos IA no disponibles (se usan los del catálogo): {e}")


def get_alternative_topic_for_day(day_index: int, exclude_entities: list[str] = None, any_branch: bool = False, style: str = "monopolio") -> dict:
    """Busca un tema alternativo dinámico, fresco y no usado para un día específico con rotación real."""
    import random
    from modules.channel_profiles import normalize_style
    style = normalize_style(style)
    if style == "sapiens":
        from modules.topic_catalog_sapiens import SAPIENS_CATALOG_TOPICS as CATALOG_TOPICS, DAYS_METADATA_SAPIENS as _DAYS_META
    else:
        from modules.topic_catalog import CATALOG_TOPICS
        _DAYS_META = DAYS_METADATA
    used = get_all_used_topics_and_entities()

    used_copy = {
        "entities": set(used["entities"]),
        "entity_tokens": set(used["entity_tokens"]),
        "titles": set(used["titles"]),
        "title_words": set(used["title_words"]),
        "slugs": set(used["slugs"]),
        "records": list(used["records"])
    }

    if exclude_entities:
        for e in exclude_entities:
            ne = _normalize_text(e)
            if ne:
                used_copy["entities"].add(ne)
                used_copy["entity_tokens"].update(_extract_entity_tokens(e))

    day_idx = max(0, min(6, day_index - 1))
    day_info = _DAYS_META[day_idx]
    branch_name = day_info["branch"]
    pref_cats = [c.lower() for c in day_info.get("pref_categories", [])]
    pref_pillars = [p.lower() for p in day_info.get("pref_pillars", [])]

    # Filtrar todos los temas libres que no estén usados
    candidates = [it for it in CATALOG_TOPICS if not is_topic_already_used(it, used_copy)]

    branch_matches = []
    if not any_branch:
        for it in candidates:
            cat_lower = it.get("category", "").lower()
            pil_lower = it.get("pillar", "").lower()
            if any(c in cat_lower for c in pref_cats) or (pil_lower and pil_lower in pref_pillars):
                branch_matches.append(it)

    chosen_topic = None
    if branch_matches:
        s_tier_branch = [it for it in branch_matches if it.get("tier") == "S_TIER_VIRAL"]
        s_tier_all = [it for it in candidates if it.get("tier") == "S_TIER_VIRAL"]
        chosen_topic = random.choice(s_tier_branch or s_tier_all or branch_matches)
    elif candidates:
        s_tier_all = [it for it in candidates if it.get("tier") == "S_TIER_VIRAL"]
        chosen_topic = random.choice(s_tier_all or candidates)

    if not chosen_topic:
        return None

    ent_str = chosen_topic.get("entity", "Corporación")
    tit_es = _viralize_b2c_short_title(chosen_topic.get("title_es", ""), ent_str, lang="es", use_ai=False)
    tit_en = _viralize_b2c_short_title(chosen_topic.get("title_en", ""), ent_str, lang="en", use_ai=False)

    return {
        "day_index": day_index,
        "day": day_info["day"],
        "date": (datetime.now() + timedelta(days=day_index)).strftime("%Y-%m-%d"),
        "branch": chosen_topic.get("category", branch_name),
        "entity": ent_str,
        "title_es": tit_es,
        "title_en": tit_en,
        "punchline": chosen_topic.get("short_punchline", chosen_topic.get("summary", "")[:90]),
        "badge": "🔥 S-TIER VIRAL" if chosen_topic.get("tier") == "S_TIER_VIRAL" else chosen_topic.get("badge", "CASO REAL"),
        "style": style,
        "duration_hint": "65-75s" if style == "sapiens" else "35-42s",
        "status": "pending",
        "progress": 0,
        "result_folders": {}
    }


# =============================================================================
# COLA DE PRODUCCIÓN SECUENCIAL (7 DÍAS O 1 DÍA INDIVIDUAL)
# =============================================================================

class WeeklyShortsQueueManager:
    """Administrador de la cola semanal de producción de Shorts (permite producir toda la semana o 1 solo día)."""

    def __init__(self):
        self.lock = threading.RLock()
        self.is_running = False
        self.is_cancelled = False
        self.current_index = -1  # 0 to 6
        self.plan = []
        self.target_indices = []  # Índices a procesar en esta corrida (ej. [0..6] o solo [2])
        self.idioma = "es"
        self.style = "monopolio"
        self.logs = []
        self.start_time = None
        self.thread = None

    def get_status(self) -> dict:
        with self.lock:
            active_indices = self.target_indices if self.target_indices else list(range(len(self.plan)))
            total = len(active_indices)
            completed_count = sum(1 for i in active_indices if 0 <= i < len(self.plan) and self.plan[i].get("status") == "completed")
            global_pct = int((completed_count / total * 100)) if total > 0 else 0
            if self.is_running and 0 <= self.current_index < len(self.plan):
                curr_item = self.plan[self.current_index]
                sub_pct = curr_item.get("progress", 0)
                done_before = sum(1 for i in active_indices if i != self.current_index and 0 <= i < len(self.plan) and self.plan[i].get("status") == "completed")
                global_pct = int(((done_before + (sub_pct / 100.0)) / max(1, total)) * 100)

            return {
                "is_running": self.is_running,
                "is_cancelled": self.is_cancelled,
                "current_index": self.current_index,
                "total": total,
                "completed_count": completed_count,
                "global_progress": min(100, global_pct),
                "plan": list(self.plan),
                "recent_logs": self.logs[-25:],
                "elapsed_sec": int(time.time() - self.start_time) if self.start_time and self.is_running else 0,
                "single_mode": len(active_indices) == 1
            }

    def add_log(self, msg: str, pct: int = None):
        with self.lock:
            self.logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")
            if self.is_running and 0 <= self.current_index < len(self.plan):
                if pct is not None:
                    self.plan[self.current_index]["progress"] = pct

    def start_weekly_production(self, plan_items: list[dict], idioma: str = "es", target_day_index: int = None, style: str = "monopolio") -> bool:
        with self.lock:
            if self.is_running:
                return False
            self.is_running = True
            self.is_cancelled = False
            self.plan = plan_items
            if target_day_index is not None and 0 <= int(target_day_index) < len(plan_items):
                self.target_indices = [int(target_day_index)]
                self.current_index = int(target_day_index)
            else:
                self.target_indices = list(range(len(plan_items)))
                self.current_index = 0
            self.idioma = idioma
            self.style = style
            self.logs = []
            self.start_time = time.time()

        self.thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.thread.start()
        return True

    def cancel(self):
        with self.lock:
            self.is_cancelled = True
        self.add_log("🛑 Cancelación de cola solicitada por el usuario...")

    def reset(self):
        with self.lock:
            self.is_running = False
            self.is_cancelled = False
            self.current_index = -1
            self.plan = []
            self.target_indices = []
            self.logs = []
            self.start_time = None

    def _worker_loop(self):
        """Ejecuta los Shorts seleccionados (los 7 de la semana o 1 individual) de forma segura."""
        from modules.shorts_pro_engine import produce_dual_pro_shorts, produce_master_pro_short

        indices_to_run = list(self.target_indices) if self.target_indices else list(range(len(self.plan)))
        total_run = len(indices_to_run)
        if total_run == 1:
            only_day = self.plan[indices_to_run[0]].get("day", "Seleccionado")
            self.add_log(f"⚡ Iniciando Producción de 1 SOLO Short ({only_day} · Modo: {self.idioma.upper()})...")
        else:
            self.add_log(f"🚀 Iniciando Cola Semanal de {total_run} Shorts (Modo: {self.idioma.upper()}) — Procesamiento 1 a 1...")

        try:
            for step_num, idx in enumerate(indices_to_run, 1):
                if not (0 <= idx < len(self.plan)):
                    continue
                item = self.plan[idx]
                if item.get("status") == "completed":
                    day_name = item.get("day", f"Día {idx+1}")
                    self.add_log(f"⏭️ [{day_name.upper()}]: Ya completado previamente en el lote. Pasando al siguiente...")
                    continue
                with self.lock:
                    if self.is_cancelled:
                        break
                    self.current_index = idx
                    item["status"] = "running"
                    item["progress"] = 5

                if self.is_cancelled:
                    self.add_log("⏹️ Producción detenida.")
                    break

                day_name = item.get("day", f"Día {idx+1}")
                topic_es = item.get("title_es", "")
                item_style = item.get("style") or getattr(self, "style", "monopolio")
                self.add_log(f"🎬 [{day_name.upper()} - {step_num}/{total_run}]: Comenzando producción de '{topic_es}'...", 10)

                try:
                    if self.idioma in ("ambos", "both", "all"):
                        results = produce_dual_pro_shorts(
                            topic_title=topic_es,
                            log_callback=lambda m, p=None: self.add_log(f"[{day_name}] {m}", p),
                            style=item_style
                        )
                        item["result_folders"] = {k: str(v) for k, v in results.items()}
                    else:
                        slug_topic = "".join(c for c in unicodedata.normalize("NFD", str(topic_es)) if unicodedata.category(c) != "Mn")
                        slug_topic = re.sub(r'[^a-z0-9]+', '-', slug_topic.lower()).strip('-')[:35]
                        today_s = datetime.now().strftime("%Y-%m-%d")
                        folder_slug = f"{today_s}_short_{slug_topic or 'viral'}"
                        out_dir = ROOT / "LISTOS_PARA_SUBIR" / self.idioma.upper() / folder_slug
                        res_path = produce_master_pro_short(
                            topic_title=topic_es,
                            output_dir=out_dir,
                            lang=self.idioma,
                            log_callback=lambda m, p=None: self.add_log(f"[{day_name}] {m}", p),
                            style=item_style
                        )
                        item["result_folders"] = {self.idioma: str(res_path)}

                    # Registrar en el Cerebro para evitar repeticiones futuras
                    register_completed_short(item)

                    with self.lock:
                        item["status"] = "completed"
                        item["progress"] = 100
                    self.add_log(f"✅ [{day_name.upper()}]: Short completado al 100% y archivado en el Cerebro.", 100)

                except Exception as e:
                    with self.lock:
                        item["status"] = "error"
                        item["error"] = str(e)
                    self.add_log(f"❌ Error en [{day_name}]: {str(e)[:150]}.")

                if total_run > 1:
                    time.sleep(2)

            if total_run == 1:
                self.add_log("🎉 ¡SHORT INDIVIDUAL COMPLETADO AL 100%! Listo en LISTOS_PARA_SUBIR.")
            else:
                self.add_log("🎉 ¡LOTE SEMANAL DE SHORTS COMPLETADO AL 100%! Todos los videos están en LISTOS_PARA_SUBIR.")
        finally:
            with self.lock:
                self.is_running = False


# Instancia singleton del gestor
WEEKLY_MANAGER = WeeklyShortsQueueManager()
