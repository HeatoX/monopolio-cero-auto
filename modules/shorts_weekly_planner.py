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
import re
import json
import time
import sqlite3
import threading
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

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
    "real", "imperio", "detras", "negocio", "cartel", "quiere", "millones"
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
    words = [w for w in norm.split() if len(w) >= 4 and w not in ("group", "cartel", "foundation", "entertainment", "technologies", "corporation")]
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

    # 3. Directorios físicos en LISTOS_PARA_SUBIR (ES y EN)
    for lang in ["ES", "EN"]:
        target_dir = ROOT / "LISTOS_PARA_SUBIR" / lang
        if target_dir.exists():
            for folder in target_dir.glob("*"):
                if folder.is_dir():
                    norm_name = _normalize_text(folder.name)
                    used["slugs"].add(norm_name)
                    # Extraer palabras del nombre de la carpeta como tokens
                    folder_words = [w for w in norm_name.split() if len(w) >= 4 and w not in ("2026", "short", "monopolio")]
                    for fw in folder_words:
                        if fw in ("wirecard", "luxottica", "theranos", "beers", "tsmc", "ticketmaster", "inbev", 
                                  "cerveza", "rolex", "tinder", "glencore", "cobalto", "nvidia", "bet365", 
                                  "insys", "fentanilo", "submarino", "subcom", "asml", "givaudan", "vitol", "kazatomprom"):
                            used["entity_tokens"].add(fw)
                    # Revisar si hay ficha de YouTube para extraer título y entidad exactos
                    meta_file = folder / "SUBIR_A_YOUTUBE.md"
                    if meta_file.exists():
                        try:
                            lines = meta_file.read_text(encoding="utf-8").splitlines()[:5]
                            for line in lines:
                                if line.startswith("#"):
                                    norm_header = _normalize_text(line)
                                    used["titles"].add(norm_header)
                        except Exception:
                            pass

    # 4. Carpeta work/
    work_dir = ROOT / "work"
    if work_dir.exists():
        for f in work_dir.glob("*"):
            if f.is_dir() and not f.name.startswith("_"):
                used["slugs"].add(_normalize_text(f.name))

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
    if ent_norm in used["entities"] or tit_norm in used["titles"]:
        return True

    # 2. Coincidencia de tokens corporativos
    cand_tokens = _extract_entity_tokens(ent_raw)
    for ct in cand_tokens:
        if ct in used["entity_tokens"]:
            return True
        # Verificar si el token es subcadena de alguna entidad ya usada o viceversa
        for ue in used["entities"]:
            if ct in ue or ue in ct:
                return True
        # Verificar si aparece en los slugs de carpetas generadas
        for us in used["slugs"]:
            if ct in us:
                return True

    # 3. Verificar si algún token ya usado está contenido en el título candidato
    for ut in used["entity_tokens"]:
        if len(ut) >= 4 and ut in tit_norm:
            return True

    # 4. Coincidencia de palabras clave del título (>40% de solapamiento distintivo)
    cand_words = set(w for w in tit_norm.split() if len(w) >= 4 and w not in _STOP_WORDS_TITLES)
    if cand_words:
        for past_tit in used["titles"]:
            past_words = set(w for w in past_tit.split() if len(w) >= 4 and w not in _STOP_WORDS_TITLES)
            intersection = cand_words.intersection(past_words)
            if len(intersection) >= 2 and (len(intersection) / len(cand_words)) >= 0.4:
                return True

    return False



def register_completed_short(item_data: dict):
    """Guarda un short completado en el cerebro para que nunca se repita."""
    BRAIN_DIR.mkdir(parents=True, exist_ok=True)
    history = []
    if HISTORY_FILE.exists():
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                history = json.load(f)
        except Exception:
            history = []

    history.append({
        "topic_es": item_data.get("title_es", ""),
        "topic_en": item_data.get("title_en", ""),
        "entity": item_data.get("entity", ""),
        "category": item_data.get("branch", item_data.get("category", "")),
        "slug": item_data.get("slug", ""),
        "day": item_data.get("day", ""),
        "completed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })

    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    # Registrar también en brain.db
    if DB_PATH.exists():
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            t_es = item_data.get("title_es", "")
            t_en = item_data.get("title_en", "")
            slug = item_data.get("slug", "") or _normalize_text(t_es).replace(" ", "-")[:40]
            ent = item_data.get("entity", "")
            cat = item_data.get("branch", "Shorts")
            c.execute("""
                INSERT OR IGNORE INTO topics (title_es, title_en, slug, category, entity, status, completed_at)
                VALUES (?, ?, ?, ?, ?, 'completed', CURRENT_TIMESTAMP)
            """, (t_es, t_en, slug, cat, ent))
            conn.commit()
            conn.close()
        except Exception:
            pass


DAYS_METADATA = [
    {
        "day": "Lunes",
        "branch": "Monopolios Cotidianos & Titanes del Consumo",
        "desc": "Lo que tocas y compras a diario: gafas, cerveza, entradas, ropa, comida rápida",
        "pref_categories": ["Monopolios Cotidianos", "Titanes & Innovación"],
        "pref_entities": ["Luxottica", "AB InBev", "Ticketmaster", "Cártel Phoebus", "McDonald's", "Zara", "Coca-Cola"]
    },
    {
        "day": "Martes",
        "branch": "True Crime, Fraudes & Caídas Históricas",
        "desc": "Escándalos criminales de cuello blanco, estafas y el colapso de gigantes corporativos",
        "pref_categories": ["True Crime & Fraudes", "Ascenso y Caída de Gigantes"],
        "pref_entities": ["Theranos", "WeWork", "Blockbuster", "Nokia", "Enron", "Purdue Pharma", "Wirecard", "BlackBerry"]
    },
    {
        "day": "Miércoles",
        "branch": "Guerras Empresariales & Poder en la Sombra",
        "desc": "Rivalidades de miles de millones y corporaciones invisibles que controlan el mundo",
        "pref_categories": ["Guerras Empresariales", "Poder en la Sombra & Dinastías"],
        "pref_entities": ["Nike vs Adidas", "Nvidia vs AMD", "Apple vs Microsoft", "De Beers", "BlackRock", "Glencore", "Vitol"]
    },
    {
        "day": "Jueves",
        "branch": "Guerra Psicológica, Redes & Adicción",
        "desc": "La ciencia de la dopamina, algoritmos y captura de atención masiva",
        "pref_categories": ["Guerra Psicológica & Adicción", "Titanes & Innovación"],
        "pref_entities": ["TikTok", "Match Group / Tinder", "Casinos Online", "Meta", "Philip Morris"]
    },
    {
        "day": "Viernes",
        "branch": "Geopolítica, Microchips & Cuellos de Botella",
        "desc": "Chokepoints físicos mundiales: estrechos marítimos, minas críticas y tecnología soberana",
        "pref_categories": ["Geopolítica & Cuellos de Botella", "Titanes & Innovación"],
        "pref_entities": ["TSMC", "ASML", "Canal de Suez / Malaca", "Cobalto en el Congo", "Tierras Raras", "Bitcoin"]
    },
    {
        "day": "Sábado",
        "branch": "Inteligencia Artificial & Titanes Tech",
        "desc": "La concentración del monopolio computacional y la carrera por dominar el futuro",
        "pref_categories": ["Inteligencia Artificial & Big Tech", "Titanes & Innovación"],
        "pref_entities": ["OpenAI", "Tesla", "Nvidia", "Google DeepMind", "Amazon Cloud"]
    },
    {
        "day": "Domingo",
        "branch": "Misterios Corporativos, Lujo & Dinastías",
        "desc": "Secretos de alta gama, lujo fabricado y las historias de éxito más audaces",
        "pref_categories": ["Misterios Corporativos & Obsolescencia", "Titanes & Innovación", "Poder en la Sombra & Dinastías"],
        "pref_entities": ["Ferrari", "Rolex", "Samsung", "Airbnb", "Grandes Fortunas", "Cartier / Richemont", "Bayer"]
    }
]


def _viralize_b2c_short_title(title: str, entity: str, lang: str = "es", use_ai: bool = True) -> str:
    """Transforma CUALQUIER título en un gancho B2C ultra-viral de alto CTR usando Gemini.
    
    Fórmulas virales (estilo MrBeast/MagnatesMedia):
    - CIFRA + MARCA + REVELACIÓN: "Red Bull Gana $10.000M Sin Fabricar NADA 🤯"
    - PREGUNTA PROHIBIDA: "¿Por Qué NADIE Puede Comprar un Rolex? 🚫"
    - SECRETO EXPUESTO: "El Secreto de Nike Que NADIE Te Cuenta 💀"
    - TRAMPA/ESTAFA: "La Trampa de Tinder Que Te Cobra Sin Saberlo 💔"
    """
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
            ("rolex", "El Secreto de Rolex: La Empresa de $10.000M Que No Tiene Dueño ⌚"),
            ("ferrari", "¿Por Qué Tener Millones NO Alcanza Para Comprar un Ferrari? 🏎️"),
            ("ticketmaster", "La Mafia de los Conciertos: Por Qué Tus Entradas Cuestan el DOBLE 🎟️"),
            ("sysco", "Por Qué TODOS los Restaurantes Saben Igual: El Monopolio de Tu Comida 🍔"),
            ("mckinsey", "Los Asesores SECRETOS Que Controlan Gobiernos Sin Ser Elegidos 🕴️"),
        ],
        "en": [
            ("match group", "The Dating App Lie: 1 Company Owns Tinder, Hinge & OkCupid 💔"),
            ("ab inbev", "The Beer Illusion: 1 Mega-Cartel Secretly Owns EVERY Brand 🍺"),
            ("luxottica", "Your $300 Glasses Cost $15 to Make: The Eyewear Monopoly 🕶️"),
            ("de beers", "The Biggest Lie in History: Diamonds Aren't Actually Rare 💎"),
            ("rolex", "The $10B Luxury Empire With ZERO Owners: Rolex's Secret ⌚"),
            ("ferrari", "Why Millions of Dollars STILL Can't Buy You a New Ferrari 🏎️"),
            ("ticketmaster", "The Concert Ticket Mafia: Why Your Tickets Cost DOUBLE 🎟️"),
            ("sysco", "Why Every Restaurant Tastes the Same: The Hidden Food Monopoly 🍔"),
            ("mckinsey", "The SECRET Advisors Controlling Governments Without Being Elected 🕴️"),
        ]
    }
    for k, v in _manual.get(lang, _manual["es"]):
        if k in low:
            return v

    # 2. Gemini: generar título viral para CUALQUIER tema
    if not use_ai:
        return t
    try:
        from modules.script import generate_gemini_content
        entity_name = str(entity or "").strip() or t
        if lang == "es":
            prompt = f"""Genera UN título viral para YouTube Short sobre: "{entity_name}"
Título original: "{t}"

REGLAS:
- Máximo 54 caracteres + 1 emoji al final
- Usa la marca/empresa FAMOSA que la gente conoce (no el holding corporativo)
- Capitaliza Cada Palabra Importante
- Usa MAYÚSCULAS en 1-2 palabras clave (NADIE, NADA, TODO, NUNCA, SECRETO)
- Incluye cifra o dato impactante si es posible

FÓRMULAS (elige la mejor):
- CIFRA + MARCA + REVELACIÓN: "Red Bull Gana $10.000M Sin Fabricar NADA 🤯"
- PREGUNTA PROHIBIDA: "¿Por Qué NADIE Puede Comprar un Rolex? 🚫"
- SECRETO EXPUESTO: "El Secreto de $65.000M Que Wall Street NO Vio 💰"

Responde SOLO el título, nada más."""
        else:
            prompt = f"""Generate ONE viral YouTube Short title about: "{entity_name}"
Original title: "{t}"

RULES:
- Maximum 55 characters + 1 emoji at the end
- Use the FAMOUS brand/company name people know (not the corporate holding)
- Capitalize Each Important Word
- Use ALL CAPS for 1-2 keywords (NOBODY, NOTHING, EVERY, NEVER, SECRET)
- Include a shocking number or stat if possible

FORMULAS (pick best):
- NUMBER + BRAND + REVEAL: "Red Bull Makes $10B Without Making ANYTHING 🤯"
- FORBIDDEN QUESTION: "Why NOBODY Can Buy a Rolex? 🚫"
- SECRET EXPOSED: "Nike's $65B Secret Wall Street MISSED 💰"

Respond ONLY with the title, nothing else."""

        result = generate_gemini_content(prompt, temperature=0.9)
        result = result if isinstance(result, str) else getattr(result, "text", None)
        if result:
            viral_title = result.strip().strip('"').strip("'").strip()
            # Validar que no sea basura
            if 10 < len(viral_title) < 80 and not viral_title.startswith("{"):
                return viral_title
    except Exception:
        pass

    # 3. Fallback: reescritura por patrones si Gemini falla
    entity_clean = str(entity or "").split("/")[0].split("(")[0].strip()
    if not entity_clean:
        return t
    if lang == "es":
        import random
        patterns = [
            f"El SECRETO de {entity_clean} Que NADIE Te Cuenta 🤫",
            f"¿Por Qué {entity_clean} Controla TODO Sin Que Lo Sepas? 😱",
            f"La Verdad OCULTA Detrás de {entity_clean} 💀",
        ]
        return random.choice(patterns)
    else:
        import random
        patterns = [
            f"{entity_clean}'s SECRET Nobody Talks About 🤫",
            f"Why {entity_clean} Controls EVERYTHING You Buy 😱",
            f"The HIDDEN Truth Behind {entity_clean} 💀",
        ]
        return random.choice(patterns)


def _get_trending_catalog_matches(available_catalog: list) -> list:
    """Detecta qué temas del catálogo coinciden con tendencias actuales (Google Trends + Gemini).
    
    Estrategia:
    1. Consulta Google Trends RSS (gratis, sin API key) para las tendencias del día
    2. Cruza keywords trending con las entidades del catálogo disponible
    3. Si Gemini está disponible, le pide que identifique los temas más virales HOY
    
    Returns: Lista ordenada de items del catálogo que son trending (puede ser vacía).
    """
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
                        # También buscar en noticias asociadas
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
        # Un tema coincide si alguna palabra significativa de su entidad está trending
        overlap = entity_words & trending_keywords
        if overlap:
            matches.append((len(overlap), item))

    # Ordenar por cantidad de coincidencias (más coincidencias = más trending)
    matches.sort(key=lambda x: -x[0])
    return [item for _, item in matches[:5]]  # Máximo 5 trending


VIRALITY_CACHE = BRAIN_DIR / "virality_scores.json"


def _rank_topics_by_virality(available_catalog: list) -> list:
    """Ordena los temas disponibles por potencial viral (1-10) evaluado por Gemini.

    Criterios: marca famosa que todo el mundo conoce, escándalo/conflicto, cifra impactante,
    conexión con el bolsillo o la vida del espectador. Los puntajes se cachean en
    brain/virality_scores.json para no volver a evaluar los mismos temas.
    """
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

    pending = [it for it in available_catalog if _key(it) and _key(it) not in cache]

    if pending:
        try:
            from modules.script import generate_gemini_content
            lines = "\n".join(f"- {it.get('entity', '')} :: {it.get('title_es', '')}" for it in pending[:150])
            prompt = f"""Eres el estratega de crecimiento de un canal de YouTube Shorts sobre monopolios y escándalos corporativos (público latino y angloparlante).

Puntúa del 1 al 10 el POTENCIAL VIRAL de cada tema para un Short de 45 segundos:
- 10 = marca que TODO el mundo usa/conoce + escándalo o secreto impactante + cifra brutal (ej: Red Bull, Tinder, McDonald's, Boeing 737 MAX, Enron)
- 5 = tema interesante pero marca poco conocida para el público general
- 1 = tema técnico/B2B que nadie busca (consultoras, holdings, empresas industriales desconocidas)

Temas:
{lines}

Responde SOLO un JSON: {{"entidad exacta": puntaje, ...}}"""
            raw = generate_gemini_content(prompt, json_mode=True, temperature=0.2)
            raw = raw if isinstance(raw, str) else getattr(raw, "text", raw)
            parsed = raw
            if isinstance(raw, str):
                txt = raw.strip().strip("`")
                if txt.lower().startswith("json"):
                    txt = txt[4:]
                parsed = json.loads(txt)
            got = 0
            items = []
            if isinstance(parsed, dict):
                inner = parsed.get("scores") or parsed.get("temas") if isinstance(parsed.get("scores") or parsed.get("temas"), (dict, list)) else None
                parsed = inner if inner is not None else parsed
            if isinstance(parsed, dict):
                items = list(parsed.items())
            elif isinstance(parsed, list):
                for obj in parsed:
                    if isinstance(obj, dict):
                        ent = obj.get("entidad") or obj.get("entity") or obj.get("tema") or obj.get("name")
                        sc = obj.get("puntaje") or obj.get("score") or obj.get("puntuacion")
                        if ent is not None:
                            items.append((ent, sc))
            for ent, sc in items:
                try:
                    cache[_normalize_text(ent)] = float(sc)
                    got += 1
                except (TypeError, ValueError):
                    continue
            if got:
                BRAIN_DIR.mkdir(parents=True, exist_ok=True)
                VIRALITY_CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
                print(f"[planner] 🎯 Ranking viral: {got} temas puntuados por Gemini")
            else:
                print(f"[planner] ⚠️ Ranking viral: Gemini no devolvió puntajes válidos ({str(raw)[:120]})")
        except Exception as e:
            print(f"[planner] ⚠️ Ranking viral no disponible (se usa orden del catálogo): {e}")

    ranked = sorted(
        (dict(it, _viral_score=cache.get(_key(it), 5.0)) for it in available_catalog),
        key=lambda it: it["_viral_score"], reverse=True
    )
    top = [f"{it.get('entity', '?')} ({it['_viral_score']:.0f})" for it in ranked[:7]]
    print(f"[planner] 🏆 Top viral: {', '.join(top)}")
    return ranked


def generate_weekly_shorts_plan(custom_prefs: dict = None) -> list[dict]:
    """Genera un plan de 7 Shorts (Lunes a Domingo) garantizando 100% no repetición con el cerebro."""
    from modules.topic_catalog import CATALOG_TOPICS, refresh_catalog
    used = get_all_used_topics_and_entities()

    # AUTO-REFRESH: Si quedan pocos temas sin usar, generar más automáticamente
    used_entities = set(used.get("entities", set()))
    available_count = sum(1 for t in CATALOG_TOPICS
                         if _normalize_text(t.get("entity", "")) not in used_entities)
    if available_count < 50:
        try:
            new_count = refresh_catalog(max_new=10)
            if new_count > 0:
                # Reimportar el catálogo actualizado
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

    # VIRALITY RANKING: Gemini puntúa cada tema disponible para elegir "lo mejor de lo mejor"
    available_catalog = _rank_topics_by_virality(available_catalog)

    # TRENDING BOOST: Priorizar temas del catálogo que coincidan con tendencias actuales
    trending_topics = _get_trending_catalog_matches(available_catalog)
    if trending_topics:
        print(f"[planner] 🔥 {len(trending_topics)} temas del catálogo coinciden con tendencias actuales")
        # Mover trending al inicio para que se seleccionen primero
        non_trending = [t for t in available_catalog if t not in trending_topics]
        available_catalog = trending_topics + non_trending

    plan = []
    base_date = datetime.now()

    for idx, day_info in enumerate(DAYS_METADATA):
        target_date = (base_date + timedelta(days=idx+1)).strftime("%Y-%m-%d")
        day_name = day_info["day"]
        branch_name = day_info["branch"]

        chosen_topic = None

        # 0. Si hay trending y es el primer slot sin tema, priorizarlo
        if idx == 0 and trending_topics:
            for tr_item in trending_topics:
                if not is_topic_already_used(tr_item, used_copy) and tr_item in available_catalog:
                    chosen_topic = tr_item
                    available_catalog.remove(tr_item)
                    print(f"[planner] 🔥 Lunes TRENDING: {tr_item.get('entity', '?')}")
                    break

        # 1. Buscar en available_catalog un tema que coincida con la rama del día y que no esté usado
        pref_cats = [c.lower() for c in day_info.get("pref_categories", [])]
        for cat_item in (list(available_catalog) if not chosen_topic else []):
            if is_topic_already_used(cat_item, used_copy):
                available_catalog.remove(cat_item)
                continue

            branch_match = (
                cat_item.get("category", "").lower() in branch_name.lower() or
                cat_item.get("pillar", "").lower() in branch_name.lower() or
                any(c in cat_item.get("category", "").lower() for c in pref_cats) or
                any(_normalize_text(p) in _normalize_text(cat_item.get("entity", "")) for p in day_info.get("pref_entities", []))
            )

            if branch_match and cat_item.get("_viral_score", 5.0) >= 7:
                chosen_topic = cat_item
                available_catalog.remove(cat_item)
                break

        # 2. Si no hubo coincidencia exacta en esa rama, buscar cualquier tema disponible que sea virgen
        if not chosen_topic:
            for cat_item in list(available_catalog):
                if not is_topic_already_used(cat_item, used_copy):
                    chosen_topic = cat_item
                    available_catalog.remove(cat_item)
                    break

        # 3. Fallback a prueba de balas: lista de reserva con verificación estricta de no repetición
        if not chosen_topic:
            SAFE_RESERVE = [
                {"entity": "Nike vs Adidas", "branch": "Guerras Empresariales", "title_es": "Nike vs Adidas: La Guerra de Dos Hermanos Que Se Odiaban a Muerte 👟", "title_en": "Nike vs Adidas: The Billion-Dollar Blood Feud 👟", "short_punchline": "Dos hermanos alemanes que se odiaban crearon la industria del calzado deportivo."},
                {"entity": "Blockbuster", "branch": "Ascenso y Caída de Gigantes", "title_es": "Se Rieron de Netflix en su Cara: El Error de $50 Millones de Blockbuster 📉", "title_en": "They Laughed at Netflix: Blockbuster's $50M Mistake 📉", "short_punchline": "Se rieron de Netflix y terminaron borrados del mapa."},
                {"entity": "WeWork", "branch": "Ascenso y Caída de Gigantes", "title_es": "Cómo Quemar $47.000 Millones Vendiendo Escritorios: La Estafa WeWork 💥", "title_en": "How WeWork Burned $47 Billion Renting Office Desks 💥", "short_punchline": "Cómo alquilar escritorios compartidos casi quiebra a SoftBank."},
                {"entity": "OpenAI", "branch": "Titanes & Innovación", "title_es": "La Traición de ChatGPT: De ONG Sin Fines de Lucro a Imperio de $150B 🤖", "title_en": "The OpenAI Betrayal: From Non-Profit to $150B AI Monopoly 🤖", "short_punchline": "De laboratorio benéfico a la corporación más codiciada de la Tierra."},
                {"entity": "Tesla", "branch": "Titanes & Innovación", "title_es": "A 72 Horas de la Quiebra: La Noche en que Elon Musk Salvó a Tesla ⚡", "title_en": "72 Hours From Bankruptcy: How Tesla Survived Christmas 2008 ⚡", "short_punchline": "A 72 horas de la bancarrota antes de cambiar la industria automotriz."},
                {"entity": "McDonald's", "branch": "Titanes & Innovación", "title_es": "McDonald's No Vende Hamburguesas: Su Verdadero Negocio Secreto 🍔", "title_en": "McDonald's Doesn't Sell Burgers: Their Secret Real Estate Empire 🍔", "short_punchline": "No venden hamburguesas: son los mayores terratenientes del planeta."},
                {"entity": "Sysco", "branch": "Monopolios Cotidianos", "title_es": "Por Qué Todos los Restaurantes Saben Igual: El Monopolio de Tu Comida 🍽️", "title_en": "Why Every Restaurant Tastes the Same: The Hidden Food Monopoly 🍽️", "short_punchline": "Dos empresas privadas controlan el menú de todo el continente."},
                {"entity": "Tetra Pak", "branch": "Monopolios Cotidianos", "title_es": "Cobran Centavos Por Cada Caja de Leche del Planeta: El Imperio Tetra Pak 🥛", "title_en": "They Tax Almost Every Milk Carton on Earth: The Tetra Pak Monopoly 🥛", "short_punchline": "No venden leche: venden la patente obligatoria para que no se pudra."},
                {"entity": "Bernie Madoff", "branch": "True Crime & Fraudes Corporativos", "title_es": "El Robo de $65.000 Millones: Cómo Madoff Engañó a Wall Street Por 30 Años 💰", "title_en": "The $65 Billion Lie: How Bernie Madoff Fooled Wall Street 💰", "short_punchline": "La estafa financiera más grande de la historia."},
                {"entity": "Parmalat", "branch": "True Crime & Fraudes Corporativos", "title_es": "Falsificaron $14.000 Millones Con Una Tijera y un Escáner: El Caso Parmalat 🚨", "title_en": "They Faked $14 Billion With a Scanner: The Parmalat Fraud 🚨", "short_punchline": "El fraude de 14.000 millones de euros hecho con fotocopiadora."},
                {"entity": "Standard Oil", "branch": "Poder en la Sombra & Dinastías", "title_es": "El Hombre Que Compró el 90% del Petróleo de EE.UU.: Rockefeller 🛢️", "title_en": "How Rockefeller Secretly Bought 90% of America's Oil 🛢️", "short_punchline": "El hombre más rico de todos los tiempos inventó la palabra monopolio."},
                {"entity": "Trafigura", "branch": "Poder en la Sombra & Dinastías", "title_es": "Envenenaron una Ciudad Entera Para Ahorrarse $500.000: El Barco Negro ☣️", "title_en": "They Poisoned a Whole City to Save $500,000: The Trafigura Scandal ☣️", "short_punchline": "Descargaron veneno en África para ahorrarse medio millón de dólares."},
                {"entity": "Philip Morris", "branch": "Guerra Psicológica & Adicción", "title_es": "El Químico Secreto Que Hizo a Marlboro 10 Veces Más Adictivo 🚬", "title_en": "The Secret Chemical That Made Marlboro Unstoppable 🚬", "short_punchline": "Siete segundos exactos entre la inhalación y el secuestro de tus neuronas."},
                {"entity": "DuPont", "branch": "Guerra Psicológica & Adicción", "title_es": "El Veneno Eterno en Tu Sartén de Teflón Que Ocultaron Por 40 Años ⚠️", "title_en": "The Forever Poison in Your Non-Stick Pan Hidden for 40 Years ⚠️", "short_punchline": "Ocultaron los estudios de toxicidad durante 40 años."},
                {"entity": "Boeing", "branch": "Geopolítica & Cuellos de Botella", "title_es": "Cuando Wall Street Tomó el Control de Boeing: La Tragedia del 737 MAX ✈️", "title_en": "When Wall Street Took Over Boeing: The 737 MAX Betrayal ✈️", "short_punchline": "346 vidas perdidas porque Wall Street exigió recortar costos."},
                {"entity": "Tierras Raras de China", "branch": "Geopolítica & Cuellos de Botella", "title_es": "El Mineral Secreto Con el Que China Tiene de Rehén al Pentágono 🪨", "title_en": "The Secret Mineral Holding the Pentagon Hostage 🪨", "short_punchline": "Pekín tiene la llave maestra de la tecnología militar."},
                {"entity": "Amazon Diapers", "branch": "Inteligencia Artificial & Big Tech", "title_es": "Perder $200 Millones a Propósito Para Destruir a Tu Rival: La Táctica Amazon 📦", "title_en": "Losing $200M on Purpose to Crush a Rival: Amazon's Ruthless Playbook 📦", "short_punchline": "La técnica del precio depredador explicada en el caso de los pañales."},
                {"entity": "Apple App Store", "branch": "Inteligencia Artificial & Big Tech", "title_es": "El Impuesto Invisible del 30% Que Apple Cobra Por Cada App en Tu iPhone 📱", "title_en": "Apple's Secret 30% Tax on Almost Everything in Your iPhone 📱", "short_punchline": "El jardín amurallado de Cupertino genera 80 billones en comisiones."}
            ]
            for res_item in SAFE_RESERVE:
                if not is_topic_already_used(res_item, used_copy):
                    chosen_topic = res_item
                    break

        if not chosen_topic:
            fallback_ent = f"Monopolio Caso {idx+1}"
            chosen_topic = {
                "title_es": f"El Monopolio Secreto del Día {idx+1}: La Verdad Oculta",
                "title_en": f"The Secret Monopoly of Day {idx+1}: The Hidden Truth",
                "entity": fallback_ent,
                "branch": branch_name,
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
            "branch": branch_name,
            "entity": chosen_topic.get("entity", "Corporación"),
            "title_es": tit_str,
            "title_en": tit_en_str,
            "punchline": chosen_topic.get("short_punchline", chosen_topic.get("summary", "")[:90]),
            "badge": chosen_topic.get("badge", "CASO REAL"),
            "status": "pending",  # pending, running, completed, error
            "progress": 0,
            "result_folders": {}
        })

    _batch_viralize_plan_titles(plan)
    return plan


def _batch_viralize_plan_titles(plan: list) -> None:
    """Genera los 14 títulos virales (ES + EN) del plan en UNA sola llamada a Gemini."""
    if not plan:
        return
    try:
        from modules.script import generate_gemini_content
        lines = "\n".join(
            f'{i}. Tema: "{d["entity"]}" | Título actual ES: "{d["title_es"]}" | EN: "{d["title_en"]}" | Dato: "{d.get("punchline", "")}"'
            for i, d in enumerate(plan, 1)
        )
        prompt = f"""Eres el mejor escritor de títulos de YouTube Shorts del mundo (estilo MrBeast / MagnatesMedia).
Canal ES: MONOPOLIO CERO. Canal EN: MONOPOLY ZERO. Tema: monopolios, escándalos y secretos corporativos.

Reescribe el título de cada tema para MÁXIMO CTR, en español Y en inglés:
- Máximo 55 caracteres + 1 emoji al final
- Usa la MARCA famosa que la gente conoce (Instagram, no "Meta Platforms"; TikTok, no "ByteDance")
- Capitaliza Cada Palabra Importante y pon 1-2 palabras clave en MAYÚSCULAS (NADIE, TODO, SECRETO / NOBODY, EVERY, SECRET)
- Incluye una cifra brutal si el tema la tiene
- Fórmulas: CIFRA + MARCA + REVELACIÓN · PREGUNTA PROHIBIDA · SECRETO EXPUESTO · TRAMPA/ESTAFA
- El título EN debe ser nativo (no traducción literal)

Temas:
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
            if 10 < len(es) < 85:
                plan[i]["title_es"] = es
                updated += 1
            if 10 < len(en) < 85:
                plan[i]["title_en"] = en
        print(f"[planner] ✨ Títulos virales generados por IA para {updated}/{len(plan)} días")
    except Exception as e:
        print(f"[planner] ⚠️ Títulos IA no disponibles (se usan los del catálogo): {e}")


def get_alternative_topic_for_day(day_index: int, exclude_entities: list[str] = None) -> dict:
    """Busca un tema alternativo para un día específico evitando entidades excluidas y ya usadas."""
    from modules.topic_catalog import CATALOG_TOPICS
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
            used_copy["entities"].add(_normalize_text(e))
            used_copy["entity_tokens"].update(_extract_entity_tokens(e))

    day_idx = max(0, min(6, day_index - 1))
    day_info = DAYS_METADATA[day_idx]
    branch_name = day_info["branch"]

    # 1. Buscar coincidencia en la misma rama que no esté usada
    for cat_item in CATALOG_TOPICS:
        if is_topic_already_used(cat_item, used_copy):
            continue

        branch_match = (
            cat_item.get("category", "").lower() in branch_name.lower() or
            cat_item.get("pillar", "").lower() in branch_name.lower() or
            any(_normalize_text(p) in _normalize_text(cat_item.get("entity", "")) for p in day_info["pref_entities"])
        )
        if branch_match:
            return {
                "day_index": day_index,
                "day": day_info["day"],
                "branch": branch_name,
                "entity": cat_item.get("entity", "Corporación"),
                "title_es": cat_item.get("title_es", ""),
                "title_en": cat_item.get("title_en", ""),
                "punchline": cat_item.get("short_punchline", cat_item.get("summary", "")[:90]),
                "badge": cat_item.get("badge", "CASO REAL"),
                "status": "pending",
                "progress": 0,
                "result_folders": {}
            }

    # 2. Si no hay match en la misma rama, cualquier tema libre no usado
    for cat_item in CATALOG_TOPICS:
        if not is_topic_already_used(cat_item, used_copy):
            return {
                "day_index": day_index,
                "day": day_info["day"],
                "branch": cat_item.get("category", branch_name),
                "entity": cat_item.get("entity", "Corporación"),
                "title_es": cat_item.get("title_es", ""),
                "title_en": cat_item.get("title_en", ""),
                "punchline": cat_item.get("short_punchline", cat_item.get("summary", "")[:90]),
                "badge": cat_item.get("badge", "CASO REAL"),
                "status": "pending",
                "progress": 0,
                "result_folders": {}
            }

    return None


# =============================================================================
# COLA DE PRODUCCIÓN SECUENCIAL (1 A 1)
# =============================================================================

class WeeklyShortsQueueManager:
    """Administrador de la cola semanal de producción de Shorts con cerrojo reentrante (RLock) anti-bloqueos."""

    def __init__(self):
        self.lock = threading.RLock()
        self.is_running = False
        self.is_cancelled = False
        self.current_index = -1  # 0 to 6
        self.plan = []
        self.idioma = "ambos"
        self.logs = []
        self.start_time = None
        self.thread = None

    def get_status(self) -> dict:
        with self.lock:
            completed_count = sum(1 for item in self.plan if item.get("status") == "completed")
            total = len(self.plan)
            global_pct = int((completed_count / total * 100)) if total > 0 else 0
            if self.is_running and 0 <= self.current_index < total:
                curr_item = self.plan[self.current_index]
                sub_pct = curr_item.get("progress", 0)
                global_pct = int(((completed_count + (sub_pct / 100.0)) / total) * 100)

            return {
                "is_running": self.is_running,
                "is_cancelled": self.is_cancelled,
                "current_index": self.current_index,
                "total": total,
                "completed_count": completed_count,
                "global_progress": min(100, global_pct),
                "plan": list(self.plan),
                "recent_logs": self.logs[-25:],
                "elapsed_sec": int(time.time() - self.start_time) if self.start_time and self.is_running else 0
            }

    def add_log(self, msg: str, pct: int = None):
        with self.lock:
            self.logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")
            if self.is_running and 0 <= self.current_index < len(self.plan):
                if pct is not None:
                    self.plan[self.current_index]["progress"] = pct

    def start_weekly_production(self, plan_items: list[dict], idioma: str = "ambos") -> bool:
        with self.lock:
            if self.is_running:
                return False
            self.is_running = True
            self.is_cancelled = False
            self.current_index = 0
            self.plan = plan_items
            self.idioma = idioma
            self.logs = []
            self.start_time = time.time()

        self.thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.thread.start()
        return True

    def cancel(self):
        with self.lock:
            self.is_cancelled = True
        self.add_log("🛑 Cancelación de cola semanal solicitada por el usuario...")

    def reset(self):
        with self.lock:
            self.is_running = False
            self.is_cancelled = False
            self.current_index = -1
            self.plan = []
            self.logs = []
            self.start_time = None

    def _worker_loop(self):
        """Ejecuta los 7 shorts estrictamente de 1 en 1 con protección total anti-bloqueo."""
        from modules.shorts_pro_engine import produce_dual_pro_shorts, produce_master_pro_short

        self.add_log(f"🚀 Iniciando Cola Semanal de 7 Shorts (Modo: {self.idioma.upper()}) — Procesamiento 1 a 1...")

        try:
            for idx, item in enumerate(self.plan):
                with self.lock:
                    if self.is_cancelled:
                        break
                    self.current_index = idx
                    item["status"] = "running"
                    item["progress"] = 5

                if self.is_cancelled:
                    self.add_log("⏹️ Producción semanal detenida.")
                    break

                day_name = item.get("day", f"Día {idx+1}")
                topic_es = item.get("title_es", "")
                self.add_log(f"🎬 [{day_name.upper()} - {idx+1}/7]: Comenzando producción de '{topic_es}'...", 10)

                try:
                    if self.idioma in ("ambos", "both", "all"):
                        results = produce_dual_pro_shorts(
                            topic_title=topic_es,
                            log_callback=lambda m, p=None: self.add_log(f"[{day_name}] {m}", p)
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
                            log_callback=lambda m, p=None: self.add_log(f"[{day_name}] {m}", p)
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
                    self.add_log(f"❌ Error en [{day_name}]: {str(e)[:150]}. Continuando con el siguiente día...")

                # Pequeña pausa de 2 segundos para liberar descriptores de archivos de FFmpeg
                time.sleep(2)

            self.add_log("🎉 ¡LOTE SEMANAL DE SHORTS COMPLETADO AL 100%! Todos los videos están en LISTOS_PARA_SUBIR.")
        finally:
            with self.lock:
                self.is_running = False


# Instancia singleton del gestor
WEEKLY_MANAGER = WeeklyShortsQueueManager()
