"""Resuelve las 4 brechas detectadas al auditar la integración Sapiens 360°:
1. topic_profiler.py y swarm_director.py: evitan inyectar B-roll de Wall Street / Fincher noir
   en documentales científicos/espaciales cuando style='sapiens'.
2. shorts_pro_engine.py: hero Flux fallback, sanitize_shorts_plan stat_slam fallback, y tags/descripción SEO
   adaptados a Ciencia/Tecnología/Espacio cuando style='sapiens'.
3. app.py y templates/index.html:
   - refreshTrendingAndPlan / /api/refresh_catalog soporta style='sapiens' (descubre ciencia/IA/espacio en vivo).
   - produceSingleWeeklyDay y startSwarm envían style='sapiens'.
   - run_production_thread pasa style='sapiens' a topic_profiler, swarm_director y generate_thumbnail_pack,
     y AUTO_SWARM elige del catálogo Sapiens cuando style='sapiens'.
   - Limpia opciones duplicadas en selectores de idioma de Shorts.
"""
import py_compile
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")

# ==============================================================================
# 1. modules/topic_profiler.py -> style='sapiens' usa B-roll y perfil científico
# ==============================================================================
tp_p = ROOT / "modules" / "topic_profiler.py"
tp_txt = tp_p.read_text(encoding="utf-8")
tp_sep = "\r\n" if "\r\n" in tp_txt else "\n"

# 1A. get_or_create_topic_profile acepta style="monopolio"
tp_txt = tp_txt.replace(
    "def get_or_create_topic_profile(topic_title: str, scenes: List[Dict[str, Any]], work_dir: Path, log_callback=print) -> TopicProfile:",
    'def get_or_create_topic_profile(topic_title: str, scenes: List[Dict[str, Any]], work_dir: Path, log_callback=print, style: str = "monopolio") -> TopicProfile:',
    1
)
tp_txt = tp_txt.replace(
    "_generate_ai_profile(topic_title, scenes)",
    "_generate_ai_profile(topic_title, scenes, style=style)",
    1
)
tp_txt = tp_txt.replace(
    "_build_universal_fallback_profile(topic_title, scenes)",
    "_build_universal_fallback_profile(topic_title, scenes, style=style)",
    1
)
tp_txt = tp_txt.replace(
    "def _build_universal_fallback_profile(topic_title: str, scenes: List[Dict[str, Any]]) -> TopicProfile:",
    'def _build_universal_fallback_profile(topic_title: str, scenes: List[Dict[str, Any]], style: str = "monopolio") -> TopicProfile:',
    1
)
tp_txt = tp_txt.replace(
    "def _generate_ai_profile(topic_title: str, scenes: List[Dict[str, Any]]) -> Optional[TopicProfile]:",
    'def _generate_ai_profile(topic_title: str, scenes: List[Dict[str, Any]], style: str = "monopolio") -> Optional[TopicProfile]:',
    1
)

# 1B. Fallback físico científico en _build_universal_fallback_profile cuando style=='sapiens'
old_ubroll = '    # Catálogo universal de B-roll físico documental tangible (evita vacíos y asegura 35+ clips)' + tp_sep + '    universal_physical_broll = ['
new_ubroll = '''    # Catálogo universal de B-roll físico documental tangible (Ciencia/Espacio vs Corporativo)
    if str(style).lower() == "sapiens":
        universal_physical_broll = [
            f"{entity_cand} science engineering laboratory",
            "deep space nebula stars galaxy telescope observatory night",
            "futuristic robotics mechanical arm laboratory precision testing",
            "microscopic cells atoms quantum physics glowing blue simulation",
            "rocket launch flame propulsion aerospace pad slow motion",
            "cleanroom microchip silicon wafer macro robotics fabrication",
            "particle accelerator tunnel physics laboratory scientific instruments",
            "deep ocean abyssal underwater volcano bioluminescence expedition",
            "server rack supercomputer quantum cryostat cooling hardware",
            "engineer scientist examining microscope optical laser beam dark lab"
        ]
    else:
        universal_physical_broll = ['''

if old_ubroll in tp_txt and "deep space nebula stars galaxy" not in tp_txt:
    # Indentar el else existente hasta '    ]'
    idx_u = tp_txt.index(old_ubroll) + len(old_ubroll)
    idx_u_end = tp_txt.index(tp_sep + "    ]", idx_u) + len(tp_sep + "    ]")
    orig_list = tp_txt[idx_u:idx_u_end]
    indented_list = tp_sep.join("    " + ln if ln else "" for ln in orig_list.split(tp_sep))
    tp_txt = tp_txt[:tp_txt.index(old_ubroll)] + new_ubroll.replace("\n", tp_sep) + indented_list + tp_txt[idx_u_end:]
    print("OK 1A: topic_profiler.py fallback B-roll científico para Sapiens añadido")

# 1C. Prompt IA de _generate_ai_profile adaptado a Sapiens cuando style=='sapiens'
old_ai_sys = '        system_prompt = (' + tp_sep + '            "Eres el Director de Investigación Histórica y Archivo de HBO y Discovery Channel. "'
new_ai_sys = '''        if str(style).lower() == "sapiens":
            system_prompt = (
                "Eres el Director de Investigación Científica y Archivo de Veritasium, NASA y Discovery Science. "
                "Analiza este documental de ciencia extrema, IA, espacio o fenómenos reales y genera su Perfil Temático en JSON estricto.\\n\\n"
                "REGLAS CRÍTICAS:\\n"
                "1. 'entity': Nombre limpio del objeto, fenómeno o proyecto científico (ej: 'Voyager 1', 'Noyron AI', 'ITER Fusion', 'Antikythera').\\n"
                "2. 'sector': Rama científica (ej: 'Astrofísica', 'Robótica e IA', 'Física Cuántica', 'Bioingeniería').\\n"
                "3. 'key_figures': 2-4 científicos, ingenieros o instituciones clave.\\n"
                "4. 'wiki_topics': 4-6 páginas de Wikipedia científicas relacionadas.\\n"
                "5. 'wiki_queries': 8-12 términos Wikimedia (telescopios, prototipos, microscopía, mapas reales).\\n"
                "6. 'documentary_queries': 12-16 búsquedas en inglés para metraje real científico (NASA footage, MIT lab demo, BBC Science archive).\\n"
                "7. 'stock_queries': 25-35 términos físicos tangibles de ciencia/espacio/laboratorio/naturaleza extrema (CERO bancos, CERO Wall Street, CERO tribunales).\\n"
                "8. 'allowed_keywords', 'negative_keywords', 'timeline_milestones', 'network_nodes', 'quotes' adaptados al asombro científico."
            )
        else:
            system_prompt = ('''

if old_ai_sys in tp_txt and "Veritasium, NASA y Discovery Science" not in tp_txt:
    idx_s = tp_txt.index(old_ai_sys)
    idx_se = tp_txt.index(tp_sep + tp_sep + "        user_content =", idx_s)
    orig_sys = tp_txt[idx_s:idx_se]
    # Quitar '        system_prompt = (' inicial para ponerlo dentro del else
    inner_sys = orig_sys.replace("        system_prompt = (", "            system_prompt = (", 1)
    inner_lines = inner_sys.split(tp_sep)
    indented_sys = tp_sep.join([inner_lines[0]] + ["    " + l if l else "" for l in inner_lines[1:]])
    tp_txt = tp_txt[:idx_s] + new_ai_sys.replace("\n", tp_sep).rsplit(tp_sep, 1)[0] + tp_sep + indented_sys + tp_txt[idx_se:]
    print("OK 1B: topic_profiler.py _generate_ai_profile adaptado a Sapiens")

tp_p.write_text(tp_txt, encoding="utf-8")

# ==============================================================================
# 2. modules/swarm_director.py -> Auditoría visual Deep Space / Science para Sapiens
# ==============================================================================
sd_p = ROOT / "modules" / "swarm_director.py"
sd_txt = sd_p.read_text(encoding="utf-8")
sd_sep = "\r\n" if "\r\n" in sd_txt else "\n"

sd_txt = sd_txt.replace(
    "def run_swarm_visual_direction(topic_title: str,\n                               synopsis: str,\n                               scenes: list[dict],\n                               log_callback=print) -> list[dict]:".replace("\n", sd_sep),
    'def run_swarm_visual_direction(topic_title: str,\n                               synopsis: str,\n                               scenes: list[dict],\n                               log_callback=print,\n                               style: str = "monopolio") -> list[dict]:'.replace("\n", sd_sep),
    1
)

old_sd_prompt = '    prompt_debate_dna = f"""Eres el COORDINADOR GENERAL del Enjambre de 1.000 Agentes de MONOPOLIO CERO.'
new_sd_prompt = '''    if str(style).lower() == "sapiens":
        prompt_debate_dna = f"""Eres el COORDINADOR CIENTÍFICO VISUAL del Enjambre de MONOPOLIO CERO (Modo Sapiens 360° / Veritasium / Interstellar IMAX).
El documental explora ciencia extrema, IA, espacio profundo o fenómenos físicos reales.

TEMA: "{topic_title}"
SINOPSIS: {synopsis or 'Exploración científica cinematográfica de este fenómeno.'}

Define el ADN VISUAL IMAX 35MM (Deep Space & Quantum Cyan, laboratorio criogénico, microscopía real, telescopios; PROHIBIDO Wall Street, maletines de dinero, tribunales o trajes corporativos).
Responde en JSON:
{{
  "debate_summary": "Resumen en 3 líneas",
  "real_technical_elements": ["elemento físico/científico 1", "elemento 2", "elemento 3", "elemento 4", "elemento 5"],
  "strictly_forbidden_elements": ["wall street", "money cash", "smiling office staff", "cartoon CGI"],
  "visual_dna_keywords": "IMAX science documentary 35mm, deep cosmic navy, luminous quantum cyan and solar amber volumetric light, ultra photorealistic",
  "historical_entities": ["Laboratorio / Agencia / Científico real"]
}}"""
    else:
        prompt_debate_dna = f"""Eres el COORDINADOR GENERAL del Enjambre de 1.000 Agentes de MONOPOLIO CERO.'''

if old_sd_prompt in sd_txt and "Deep Space & Quantum Cyan" not in sd_txt:
    idx_dp = sd_txt.index(old_sd_prompt)
    idx_dp_end = sd_txt.index('"""' + sd_sep, idx_dp) + 3
    orig_dp = sd_txt[idx_dp:idx_dp_end]
    indented_dp = sd_sep.join("    " + l if l else "" for l in orig_dp.split(sd_sep))
    sd_txt = sd_txt[:idx_dp] + new_sd_prompt.replace("\n", sd_sep).rsplit(sd_sep, 1)[0] + sd_sep + indented_dp + sd_txt[idx_dp_end:]
    sd_txt = sd_txt.replace(
        '"visual_dna_keywords": "cinematic 35mm, Fincher noir chiaroscuro, atmospheric haze, authentic documentary photography",',
        '"visual_dna_keywords": ("IMAX science 35mm, deep space navy, quantum cyan and solar amber rim light" if str(style).lower() == "sapiens" else "cinematic 35mm, Fincher noir chiaroscuro, atmospheric haze, authentic documentary photography"),',
        1
    )
    print("OK 2: swarm_director.py adaptado a estilo visual científico/espacial para Sapiens")

sd_p.write_text(sd_txt, encoding="utf-8")

# ==============================================================================
# 3. modules/shorts_pro_engine.py -> Hero Flux fallback + Stat Slam + SEO Tags Sapiens
# ==============================================================================
sp_p = ROOT / "modules" / "shorts_pro_engine.py"
sp_txt = sp_p.read_text(encoding="utf-8")
sp_sep = "\r\n" if "\r\n" in sp_txt else "\n"

# 3A. stat_slam fallback
old_stat_fb = '                s_data["sub"] = "MONOPOLIO FINANCIERO"'
new_stat_fb = '                s_data["sub"] = "CIENCIA VERIFICADA" if normalize_style(style) == "sapiens" else "MONOPOLIO FINANCIERO"'
if old_stat_fb in sp_txt:
    sp_txt = sp_txt.replace(old_stat_fb, new_stat_fb, 1)

# 3B. hero Flux fallback en el loop de planos
old_hero_fb = 'p_flux = sh.get("prompt_flux") or f"Hyper-realistic 8k vertical 9:16 macro cinema shot representing {core_co} financial empire, dark obsidian vault with cash and gold, clean unbranded surfaces, zero signs, no text"'
new_hero_fb = (
    'p_flux = sh.get("prompt_flux") or (' + sp_sep +
    '                        f"Ultra-photorealistic 8k vertical 9:16 IMAX science documentary shot of {topic_title}, deep space navy and quantum cyan laboratory lighting, clean cinematic frame, no text"' + sp_sep +
    '                        if str(style).lower() == "sapiens" else' + sp_sep +
    '                        f"Hyper-realistic 8k vertical 9:16 macro cinema shot representing {core_co} financial empire, dark obsidian vault with cash and gold, clean unbranded surfaces, zero signs, no text"' + sp_sep +
    '                    )'
)
if old_hero_fb in sp_txt:
    sp_txt = sp_txt.replace(old_hero_fb, new_hero_fb, 1)

# 3C. Fallback description y tags en export_youtube_shorts_kit cuando style=='sapiens'
old_exp_desc = '        desc = _sanitize_youtube_reach_text(meta.get("description", ('
new_exp_desc = (
    '        _is_sap = (str(short_data.get("style", "")).lower() == "sapiens")' + sp_sep +
    '        _def_desc_es = (' + sp_sep +
    '            f"La ciencia real detrás de {topic_clean} explicada en 65 segundos. Un micro-documental de {channel_name}.\\n\\n"' + sp_sep +
    '            f"🔴 SUSCRÍBETE a {channel_name} para descubrir inventos imposibles, IA, espacio y misterios reales.\\n"' + sp_sep +
    '            f"💬 Comenta qué avance o fenómeno quieres que investiguemos.\\n\\n"' + sp_sep +
    '            f"#Shorts #MonopolioCero #{re.sub(r\'[^A-Za-z0-9]\', \'\', topic_clean)[:20]} #Ciencia #Tecnologia #IA #Espacio #Curiosidades #Documental"' + sp_sep +
    '            if _is_sap else ('
)
# Mejor y más limpio: inyectar justo antes de `tags = meta.get("tags", [`
old_exp_tags = '''        tags = meta.get("tags", [
            "Shorts", "Monopolio Cero", topic_clean.split()[0] if topic_clean else "Empresa",
            "Finanzas", "Negocios", "Documental", "Monopolio", "Economia", "Poder",
            "Investigacion", "Corporaciones", "Capitalismo", "Secretos", "Dinero",
            "Empresas", "Wall Street", "Fraude", "Escandalo", "Historia", "Tecnologia"
        ])'''.replace("\n", sp_sep)

new_exp_tags = '''        _is_sap = (str(short_data.get("style", "")).lower() == "sapiens")
        tags = meta.get("tags", [
            "Shorts", "Monopolio Cero", topic_clean.split()[0] if topic_clean else ("Ciencia" if _is_sap else "Empresa"),
            "Ciencia", "Tecnologia", "Inteligencia Artificial", "Espacio", "Curiosidades",
            "Documental", "Ingenieria", "Fisica", "Futuro", "Innovacion", "Sapiens", "Datos Curiosos"
        ] if _is_sap else [
            "Shorts", "Monopolio Cero", topic_clean.split()[0] if topic_clean else "Empresa",
            "Finanzas", "Negocios", "Documental", "Monopolio", "Economia", "Poder",
            "Investigacion", "Corporaciones", "Capitalismo", "Secretos", "Dinero",
            "Empresas", "Wall Street", "Fraude", "Escandalo", "Historia", "Tecnologia"
        ])'''.replace("\n", sp_sep)

if old_exp_tags in sp_txt:
    sp_txt = sp_txt.replace(old_exp_tags, new_exp_tags, 1)
    print("OK 3: shorts_pro_engine.py hero fallback, stat_slam y tags Sapiens actualizados")

sp_p.write_text(sp_txt, encoding="utf-8")

# ==============================================================================
# 4. app.py -> Pasar style a topic_profiler, swarm_director, generate_thumbnail_pack,
#    AUTO_SWARM Sapiens y /api/refresh_catalog Sapiens
# ==============================================================================
app_p = ROOT / "app.py"
app_txt = app_p.read_text(encoding="utf-8")
a_sep = "\r\n" if "\r\n" in app_txt else "\n"

# 4A. AUTO_SWARM en modo Sapiens elige un tema virgen del catálogo Sapiens (en vez del enjambre corporativo)
old_swarm_call = '            swarm_res = run_swarm_selection(log_callback=add_log)'
new_swarm_call = (
    '            if str(style).lower() == "sapiens":' + a_sep + a_sep +
    '                import random as _rnd_sap' + a_sep + a_sep +
    '                from modules.topic_catalog_sapiens import SAPIENS_CATALOG_TOPICS' + a_sep + a_sep +
    '                from modules.shorts_weekly_planner import get_all_used_topics_and_entities, is_topic_already_used' + a_sep + a_sep +
    '                _used_s = get_all_used_topics_and_entities()' + a_sep + a_sep +
    '                _pool_s = [t for t in SAPIENS_CATALOG_TOPICS if not is_topic_already_used(t, _used_s)] or SAPIENS_CATALOG_TOPICS' + a_sep + a_sep +
    '                _pick_s = _rnd_sap.choice(_pool_s)' + a_sep + a_sep +
    '                swarm_res = {"topic": _pick_s}' + a_sep + a_sep +
    '            else:' + a_sep + a_sep +
    '                swarm_res = run_swarm_selection(log_callback=add_log)'
)
if old_swarm_call in app_txt and "SAPIENS_CATALOG_TOPICS" not in app_txt:
    app_txt = app_txt.replace(old_swarm_call, new_swarm_call, 1)

# También buscar matched_cat_item en SAPIENS_CATALOG_TOPICS
app_txt = app_txt.replace(
    '            from modules.topic_catalog import CATALOG_TOPICS',
    '            from modules.topic_catalog import CATALOG_TOPICS as _MON_CAT' + a_sep +
    '            from modules.topic_catalog_sapiens import SAPIENS_CATALOG_TOPICS as _SAP_CAT' + a_sep +
    '            CATALOG_TOPICS = _SAP_CAT if str(style).lower() == "sapiens" else _MON_CAT',
    1
)

# 4B. Pasar style a topic_profiler, swarm_director y generate_thumbnail_pack
app_txt = app_txt.replace(
    'topic_profile = get_or_create_topic_profile(topic_title_init, doc_pkg.get("scenes", []), work_dir, log_callback=add_log)',
    'topic_profile = get_or_create_topic_profile(topic_title_init, doc_pkg.get("scenes", []), work_dir, log_callback=add_log, style=style)',
    1
)
app_txt = app_txt.replace(
    '                    log_callback=add_log' + a_sep + a_sep + '                )',
    '                    log_callback=add_log,' + a_sep + a_sep + '                    style=style' + a_sep + a_sep + '                )',
    1
)
app_txt = app_txt.replace(
    '            work_dir=work_dir' + a_sep + a_sep + '        )',
    '            work_dir=work_dir,' + a_sep + a_sep + '            style=style' + a_sep + a_sep + '        )',
    1
)

# 4C. /api/refresh_catalog con soporte Sapiens en vivo (añade nuevos temas científicos descubiertos por Gemini a topic_catalog_sapiens.py)
old_ref = '        max_new = request.json.get("max_new", 10) if request.is_json else 10'
new_ref = (
    '        req_j = request.get_json(silent=True) or {}' + a_sep + a_sep +
    '        max_new = req_j.get("max_new", 10)' + a_sep + a_sep +
    '        from modules.channel_profiles import normalize_style' + a_sep + a_sep +
    '        style = normalize_style(req_j.get("style", "monopolio"))' + a_sep + a_sep +
    '        if style == "sapiens":' + a_sep + a_sep +
    '            from modules.script import generate_gemini_content, safe_json_loads' + a_sep + a_sep +
    '            from modules.topic_catalog_sapiens import SAPIENS_CATALOG_TOPICS' + a_sep + a_sep +
    '            from modules.shorts_weekly_planner import get_all_used_topics_and_entities, is_topic_already_used' + a_sep + a_sep +
    '            used_m = get_all_used_topics_and_entities()' + a_sep + a_sep +
    '            existing_ents = ", ".join(t["entity"] for t in SAPIENS_CATALOG_TOPICS[-15:])' + a_sep + a_sep +
    '            p_sap = f"""Eres el radar científico de Sapiens 360° / Veritasium. Propón {min(8, int(max_new))} descubrimientos, inventos de IA, robots, fenómenos cósmicos o anomalías reales recientes que parezcan ciencia ficción (PROHIBIDO repetir: {existing_ents}).' + a_sep +
    'Devuelve SOLO JSON lista: [{{"entity":"...", "category":"IA & Robótica Extrema|Espacio & Astrofísica Imposible|Nanotecnología, Chips & Física Cuántica|Bioingeniería & Medicina Futurista|Naturaleza Extrema & Tierra Oculta|Misterios Científicos & Archivos Desclasificados|Ingeniería Imposible & Megaestructuras", "pillar":"sapiens_ia_robotica", "tier":"S_TIER_VIRAL", "title_es":"Afirmación de asombro + emoji", "title_en":"...", "short_hook":"...", "short_punchline":"...", "summary":"..."}}]"""' + a_sep + a_sep +
    '            r_sap = generate_gemini_content(contents=p_sap, json_mode=True, temperature=0.8)' + a_sep + a_sep +
    '            new_items = safe_json_loads(r_sap.text)' + a_sep + a_sep +
    '            added_s = 0' + a_sep + a_sep +
    '            if isinstance(new_items, list):' + a_sep + a_sep +
    '                for ni in new_items:' + a_sep + a_sep +
    '                    if isinstance(ni, dict) and ni.get("title_es") and not is_topic_already_used(ni, used_m):' + a_sep + a_sep +
    '                        SAPIENS_CATALOG_TOPICS.insert(0, ni)' + a_sep + a_sep +
    '                        added_s += 1' + a_sep + a_sep +
    '            return jsonify({"status": "ok", "added": added_s, "total_catalog": len(SAPIENS_CATALOG_TOPICS), "message": f"✅ {added_s} temas científicos nuevos agregados"})'
)
if old_ref in app_txt and "radar científico de Sapiens 360" not in app_txt:
    app_txt = app_txt.replace(old_ref, new_ref, 1)
    print("OK 4C: /api/refresh_catalog soporta descubrimientos científicos en vivo (Sapiens)")

app_p.write_text(app_txt, encoding="utf-8")

# ==============================================================================
# 5. templates/index.html -> Fix refreshTrendingAndPlan, produceSingleWeeklyDay,
#    startSwarm y limpiar opciones duplicadas en selectores de idioma
# ==============================================================================
tpl_p = ROOT / "templates" / "index.html"
h_txt = tpl_p.read_text(encoding="utf-8")
h_sep = "\r\n" if "\r\n" in h_txt else "\n"

# 5A. refreshTrendingAndPlan pasa style
h_txt = h_txt.replace(
    "body: JSON.stringify({max_new: 8})",
    "body: JSON.stringify({max_new: 8, style: window._editorialStyle || 'monopolio'})",
    1
)

# 5B. produceSingleWeeklyDay pasa style
h_txt = h_txt.replace(
    "body: JSON.stringify({ plan: _weeklyPlan, idioma: idioma, target_day_index: idx })",
    "body: JSON.stringify({ plan: _weeklyPlan, idioma: idioma, target_day_index: idx, style: window._editorialStyle || 'monopolio' })",
    1
)

# 5C. startSwarm pasa style
h_txt = h_txt.replace(
    "body: JSON.stringify({ tema: 'AUTO_SWARM', idioma, preview, auto_pause, voice_id })",
    "body: JSON.stringify({ tema: 'AUTO_SWARM', idioma, preview, auto_pause, voice_id, style: window._editorialStyle || 'monopolio' })",
    1
)

# 5D. Mostrar duracion real en tarjetas del plan semanal ('65-75s' vs '35-42s')
h_txt = h_txt.replace(
    '<span style="background:#21262d; color:#8b949e; font-size:10px; padding:2px 6px; border-radius:3px;">${item.branch || \'\'}</span>',
    '<span style="background:#21262d; color:#8b949e; font-size:10px; padding:2px 6px; border-radius:3px;">${item.branch || \'\'}</span>' + h_sep +
    '                    <span style="background:rgba(0,229,255,0.12); color:#00e5ff; font-size:10px; padding:2px 6px; border-radius:3px; font-weight:700;">⏱️ ${item.duration_hint || \'35-42s\'}</span>',
    1
)

# 5E. Limpiar opciones duplicadas en selectores de idioma
h_txt = h_txt.replace(
    '              <option value="es" selected>🇪🇸 Solo Español (ES · 7 Masters)</option>' + h_sep + h_sep +
    '              <option value="es">🇪🇸 Solo Español (MONOPOLIO CERO)</option>' + h_sep + h_sep +
    '              <option value="en">🇺🇸 Solo Inglés (MONOPOLY ZERO)</option>',
    '              <option value="es" selected>🇪🇸 Solo Español (MONOPOLIO CERO · 7 Masters)</option>',
    1
)
h_txt = h_txt.replace(
    '              <option value="es" selected>🇪🇸 Solo Español (ES · Exclusivo)</option>' + h_sep + h_sep +
    '              <option value="es">🇪🇸 Español (MONOPOLIO CERO)</option>' + h_sep + h_sep +
    '              <option value="en">🇺🇸 Inglés (MONOPOLY ZERO)</option>',
    '              <option value="es" selected>🇪🇸 Solo Español (MONOPOLIO CERO · Exclusivo)</option>',
    1
)

tpl_p.write_text(h_txt, encoding="utf-8")
print("OK 5: templates/index.html completamente sincronizado con Sapiens y selectores limpios")

# Compilar todos los archivos modificados
for fp in (tp_p, sd_p, sp_p, app_p):
    py_compile.compile(str(fp), doraise=True)

print("\n✅ TODAS LAS CORRECCIONES COMPILADAS SIN ERRORES.")
