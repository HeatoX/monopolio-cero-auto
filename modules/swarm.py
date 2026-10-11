"""ENJAMBRE DE AGENTES AUTÓNOMOS — MONOPOLIO CERO.

Arquitectura (optimizada: máximo 2 llamadas a Gemini por selección, 0 si hay backlog):
1. Rotación temática: el Cerebro elige las 3 categorías menos usadas recientemente.
2. Enjambre de 4 Scouts (en UNA llamada), cada uno con su especialidad:
   - Scout Geopolítico, Scout Financiero, Scout True-Crime Corporativo, Scout Industrial/Recursos.
   Cada uno propone 3 casos → 12 candidatos con su ENTIDAD principal.
3. Filtro del Cerebro: descarta todo lo que choque con videos hechos/en curso (por entidad,
   embedding o palabras del título).
4. Jurado (en UNA llamada): Estratega de YouTube + Crítico/Fact-checker puntúan, eliminan
   clichés o casos sin fuentes, eligen ganador y ordenan el resto.
5. El ganador se RESERVA al instante (aunque la producción falle, no se repite) y los
   siguientes mejores se guardan en BACKLOG para los próximos videos sin gastar API.
"""

import json
from pathlib import Path
from modules.script import generate_gemini_content, safe_json_loads
from brain.brain import (check_topic_similarity, get_topic_history, pop_backlog_topic,
                         add_backlog_topic, reserve_topic, least_used_categories)

ROOT = Path(__file__).resolve().parents[1]

CATEGORIES = [
    "Guerras Empresariales (Nike vs Adidas, Apple vs Microsoft, Nvidia vs AMD, Streaming Wars Netflix vs Disney, Coca-Cola vs Pepsi, Boeing vs Airbus)",
    "Ascenso y Caída de Gigantes (Blockbuster, WeWork, Nokia, BlackBerry, Kodak, AOL-Time Warner, Segway, Pan Am)",
    "Titanes, Innovación & Dinero (Tesla Elon Musk, McDonald's Inmobiliario, OpenAI ChatGPT, Zara e Inditex Amancio Ortega, Ferrari, Samsung Chaebol, TikTok, Bitcoin)",
    "Monopolios Cotidianos (Cerveza AB InBev, Boletos Ticketmaster, Cártel de Bombillas Phoebus, Lentes Luxottica, Sabores Givaudan, Comida Cargill)",
    "True Crime Corporativo & Fraudes (Theranos Elizabeth Holmes, Wirecard, Enron, WeWork, Fentanilo Insys, FTX)",
    "Poder en la Sombra & Dinastías (De Beers Diamantes, Purdue Pharma Dinastía Sackler, McKinsey, BlackRock Aladdin, Nestlé Agua, Vitol)",
    "Guerra Psicológica & Monopolio de la Adicción (Match Group Tinder, Algoritmo TikTok ByteDance, Rolex escasez, Casas de apuestas, Azúcar vs Grasa)",
    "Geopolítica & Cuellos de Botella Mundiales (Cobalto en el Congo, TSMC Taiwán, ASML Holanda, 3 Estrechos marítimos, Uranio Kazajistán, Cables submarinos)",
    "Inteligencia Artificial & Big Tech (Nvidia, OpenAI AGI, Datacenters y Energía, Palantir militar, Juicio antimonopolio Google, CrowdStrike)",
]

BACKLOG_KEEP = 6


def _history_block(history: list[dict]) -> str:
    if not history:
        return "(ninguno todavía)"
    return "\n".join(f"- {h['title_es']} [entidad: {h.get('entity') or '?'}]" for h in history[:40])


def run_swarm_selection(log_callback=print) -> dict:
    """Selecciona un tema nuevo, distinto a todos los anteriores, rotando categorías."""

    # FASE 0: BACKLOG (ideas ya auditadas en ejecuciones anteriores → 0 llamadas)
    backlog = pop_backlog_topic()
    if backlog:
        log_callback(f"🧠 [Cerebro]: Usando idea pre-aprobada del backlog: '{backlog['title_es']}' (0 llamadas a la API)")
        return {"topic": backlog, "angle": backlog.get("angle", ""), "score": None}

    history = get_topic_history()
    cats = least_used_categories(CATEGORIES, n=3)
    log_callback(f"🔄 [Rotación]: Categorías prioritarias esta vez: {', '.join(cats)}")

    # Integrar el Catálogo Maestro de Temas Inéditos de Monopolio Cero
    catalog_pool = []
    try:
        from modules.topic_catalog import CATALOG_TOPICS
        for top in CATALOG_TOPICS:
            t_title = top.get("title_es", "")
            t_ent = top.get("entity", "")
            if not t_title:
                continue
            is_dup, _, _ = check_topic_similarity(t_title, entity=t_ent)
            if not is_dup:
                catalog_pool.append({
                    "agent": "Scout Catálogo Élite",
                    "title_es": top.get("title_es"),
                    "title_en": top.get("title_en", top.get("title_es")),
                    "entity": t_ent,
                    "category": top.get("category", "Monopolios Cotidianos"),
                    "core_conflict": top.get("summary", ""),
                    "hook": top.get("hook", ""),
                    "sources": ["Investigación interna Monopolio Cero", "Archivos oficiales / SEC"]
                })
    except Exception as e_cat:
        log_callback(f"⚠️ [Enjambre]: Error cargando catálogo maestro ({str(e_cat)[:60]})")
        catalog_pool = []

    for attempt in range(2):
        # FASE 1: ENJAMBRE DE SCOUTS (1 llamada)
        log_callback("🐝 [Enjambre]: 4 Scouts investigando en paralelo (IA/Tecnológico, Geopolítico, Financiero, Industrial)...")
        scout_prompt = f"""Eres un ENJAMBRE de 4 agentes investigadores del canal de documentales 'MONOPOLIO CERO'
(estilo MagnatesMedia / James Jani / ColdFusion: monopolios ocultos, imperios tecnológicos, IA, fraudes y poder corporativo real).

AGENTES Y ESPECIALIDADES:
1. Scout Tecnológico, IA & Titanes de la Innovación: Hardware de IA, OpenAI/ChatGPT, microchips (Nvidia vs AMD), Big Tech, algoritmos (TikTok) y titanes disruptivos (Tesla, Bitcoin).
2. Scout Guerras Empresariales & Geopolítica: Grandes rivalidades corporativas (Nike vs Adidas, Coca-Cola vs Pepsi, Apple vs Microsoft, Streaming Wars Netflix vs Disney, Boeing vs Airbus) y cuellos de botella estratégicos (TSMC, ASML).
3. Scout Ascenso y Caída de Gigantes: Quiebras y colapsos de imperios que ignoraron el futuro (Blockbuster, WeWork, Nokia, BlackBerry, Kodak, fusiones desastrosas).
4. Scout Dinastías, Modelos Ocultos & Fraudes: Modelos de negocio invisibles de billones (McDonald's inmobiliario, Zara/Inditex, Ferrari, BlackRock, De Beers) y fraudes corporativos históricos (Theranos, Enron, Wirecard).

CATEGORÍAS PRIORITARIAS (al menos 8 de los 12 casos deben pertenecer a estas): {', '.join(cats)}

PROHIBIDO repetir estos temas o sus entidades principales (ya se hicieron):
{_history_block(history)}
Prohibido: casos puramente promocionales o resúmenes genéricos sin conflicto real, hechos verificables o ángulo antimonopolio.

Cada agente propone 3 casos REALES, específicos y verificables (12 en total, todos con entidad distinta).
Responde ÚNICAMENTE con un array JSON:
[{{"agent": "Geopolítico", "title_es": "...", "title_en": "...", "entity": "Nombre de la empresa/persona principal",
   "category": "una de las categorías", "core_conflict": "conflicto central en 2 líneas",
   "hook": "dato impactante verificable para los primeros 10 segundos",
   "sources": ["fuente real 1", "fuente real 2"]}}]
Usa comillas simples (') dentro de los textos."""
        candidates = []
        try:
            resp = generate_gemini_content(contents=scout_prompt, json_mode=True, temperature=1.0)
            candidates = safe_json_loads(resp.text)
            if isinstance(candidates, dict):
                candidates = candidates.get("candidates") or list(candidates.values())[0]
        except Exception as e:
            log_callback(f"⚠️ [Enjambre]: error de los scouts ({str(e)[:80]})")
            candidates = []

        # Agregar candidatos destacados del Catálogo Maestro
        if catalog_pool:
            import random
            # Priorizar temas del catálogo que coincidan con las categorías seleccionadas
            matching_cat = [c for c in catalog_pool if any(cat_kw.split()[0].lower() in c.get("category", "").lower() for cat_kw in cats)]
            extra_picks = random.sample(matching_cat, min(3, len(matching_cat))) if matching_cat else random.sample(catalog_pool, min(3, len(catalog_pool)))
            candidates = list(candidates or []) + extra_picks
            log_callback(f"📚 [Catálogo Maestro]: {len(extra_picks)} temas inéditos de alta demanda inyectados al enjambre.")

        # FASE 2: FILTRO DEL CEREBRO (local, 0 llamadas)
        valid, seen = [], set()
        for c in candidates or []:
            ent = (c.get("entity") or "").strip().lower()
            if not c.get("title_es") or ent in seen:
                continue
            is_dup, match, _ = check_topic_similarity(c["title_es"], entity=c.get("entity"))
            if is_dup:
                log_callback(f"🧠 [Cerebro]: Descartado '{c['title_es']}' (choca con '{match}')")
                continue
            seen.add(ent)
            valid.append(c)
        log_callback(f"🕵️ [Enjambre]: {len(candidates or [])} propuestas → {len(valid)} inéditas tras el filtro del Cerebro")
        if len(valid) >= 2:
            break
        history = get_topic_history()  # reintento con historial fresco
    if not valid:
        if catalog_pool:
            valid = catalog_pool[:4]
            log_callback(f"🛡️ [Rescate]: Usando {len(valid)} temas curados del catálogo como contingencia.")
        else:
            raise RuntimeError("El enjambre no encontró temas inéditos. Revisa la API de Gemini o escribe un tema manual.")

    # FASE 3: JURADO ESTRATEGA + CRÍTICO (1 llamada)
    log_callback("⚖️ [Jurado]: Estratega de YouTube + Crítico fact-checker evaluando CTR, retención y rigor...")
    jury_prompt = f"""Eres el JURADO de 'MONOPOLIO CERO', formado por:
- ESTRATEGA DE YOUTUBE: potencial de CTR (>10%), curiosidad, retención, evergreen, poca saturación.
- CRÍTICO / FACT-CHECKER: descarta casos con hechos dudosos, sin fuentes reales, o clichés.

CANDIDATOS (índice = posición en la lista, desde 0):
{json.dumps(valid, ensure_ascii=False, indent=1)}

Devuelve ÚNICAMENTE JSON:
{{"ranking": [{{"index": 0, "score": 0-100, "angle": "gancho narrativo exacto para los primeros 30s",
               "critic_note": "riesgo de veracidad o 'ok'"}}],
  "rejected": [índices descartados por el crítico],
  "winner_index": índice del mejor}}
Ordena "ranking" de mejor a peor. Usa comillas simples (') dentro de los textos."""
    ranking, winner_idx = [], 0
    try:
        verdict = safe_json_loads(generate_gemini_content(contents=jury_prompt, json_mode=True, temperature=0.4).text)
        rejected = set(verdict.get("rejected") or [])
        ranking = [r for r in verdict.get("ranking", []) if isinstance(r.get("index"), int)
                   and 0 <= r["index"] < len(valid) and r["index"] not in rejected]
        winner_idx = verdict.get("winner_index", ranking[0]["index"] if ranking else 0)
        if winner_idx in rejected or not (0 <= winner_idx < len(valid)):
            winner_idx = ranking[0]["index"] if ranking else 0
    except Exception as e:
        log_callback(f"⚠️ [Jurado]: error ({str(e)[:80]}). Se usa el primer candidato inédito.")

    info = {r["index"]: r for r in ranking}
    winner = dict(valid[winner_idx])
    winner["angle"] = info.get(winner_idx, {}).get("angle", winner.get("hook", ""))
    score = info.get(winner_idx, {}).get("score")

    # FASE 4: RESERVA + BACKLOG
    reserve_topic(winner)
    kept = 0
    for r in ranking:
        if r["index"] == winner_idx or kept >= BACKLOG_KEEP:
            continue
        c = dict(valid[r["index"]])
        c["angle"] = r.get("angle", "")
        add_backlog_topic(c)
        kept += 1

    log_callback(f"🏆 [Jurado]: GANADOR ({score or '?'}/100) — '{winner['title_es']}' [{winner.get('category', '')}]")
    if winner.get("angle"):
        log_callback(f"💡 [Ángulo]: {winner['angle']}")
    if kept:
        log_callback(f"📥 [Cerebro]: {kept} ideas aprobadas guardadas en backlog para los próximos videos (sin gastar API)")

    return {"topic": winner, "angle": winner.get("angle", ""), "score": score}
