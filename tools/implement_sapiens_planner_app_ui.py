"""Completa la integración del Estilo Sapiens 360° Pro (Shorts 65-75s + Documentales + Catálogo Automático)
en modules/shorts_weekly_planner.py, app.py y templates/index.html dentro del mismo canal MONOPOLIO CERO.
"""
import py_compile
import re
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")

# ==============================================================================
# 1. modules/shorts_weekly_planner.py -> generate_weekly_shorts_plan(..., style)
# ==============================================================================
pl_p = ROOT / "modules" / "shorts_weekly_planner.py"
pl_txt = pl_p.read_text(encoding="utf-8")
pl_sep = "\r\n" if "\r\n" in pl_txt else "\n"

old_gwp = "def generate_weekly_shorts_plan(custom_prefs: dict = None) -> list[dict]:"
new_gwp = 'def generate_weekly_shorts_plan(custom_prefs: dict = None, style: str = "monopolio") -> list[dict]:'
if old_gwp in pl_txt:
    pl_txt = pl_txt.replace(old_gwp, new_gwp, 1)
    old_import_line = "    from modules.topic_catalog import CATALOG_TOPICS, refresh_catalog"
    new_import_block = (
        '    from modules.channel_profiles import normalize_style' + pl_sep +
        '    style = normalize_style(style)' + pl_sep +
        '    if style == "sapiens":' + pl_sep +
        '        from modules.topic_catalog_sapiens import SAPIENS_CATALOG_TOPICS as CATALOG_TOPICS, DAYS_METADATA_SAPIENS as _DAYS_META' + pl_sep +
        '        refresh_catalog = None' + pl_sep +
        '    else:' + pl_sep +
        '        from modules.topic_catalog import CATALOG_TOPICS, refresh_catalog' + pl_sep +
        '        _DAYS_META = DAYS_METADATA'
    )
    pl_txt = pl_txt.replace(old_import_line, new_import_block, 1)
    pl_txt = pl_txt.replace(
        "    if available_count < 50:",
        "    if refresh_catalog and available_count < 50:",
        1
    )
    pl_txt = pl_txt.replace(
        "    for idx, day_info in enumerate(DAYS_METADATA):",
        "    for idx, day_info in enumerate(_DAYS_META):",
        1
    )
    pl_txt = pl_txt.replace(
        '            "status": "pending",  # pending, running, completed, error',
        '            "style": style,' + pl_sep +
        '            "duration_hint": "65-75s" if style == "sapiens" else "35-42s",' + pl_sep +
        '            "status": "pending",  # pending, running, completed, error'
    )
    print("OK 1: generate_weekly_shorts_plan conectado a SAPIENS_CATALOG_TOPICS + DAYS_METADATA_SAPIENS")

pl_p.write_text(pl_txt, encoding="utf-8")

# ==============================================================================
# 2. app.py -> Propagar style en producción, ideas, buscador, catálogo semanal + fix ENABLE_ENGLISH
# ==============================================================================
app_p = ROOT / "app.py"
app_txt = app_p.read_text(encoding="utf-8")
a_sep = "\r\n" if "\r\n" in app_txt else "\n"

# 2A. run_production_thread(..., style="monopolio")
old_rth = "def run_production_thread(tema: str, idioma: str, preview: bool, auto_pause: bool = True, voice_id: str = None, force_new: bool = False):"
new_rth = 'def run_production_thread(tema: str, idioma: str, preview: bool, auto_pause: bool = True, voice_id: str = None, force_new: bool = False, style: str = "monopolio"):'
if old_rth in app_txt:
    app_txt = app_txt.replace(old_rth, new_rth, 1)

# 2B. Standalone short_solo -> Usar siempre produce_dual_pro_shorts con style=style (evita caer en modules.shorts viejo)
old_short_solo_branch = """            if idioma in ("ambos", "both", "all"):

                add_log("🌐 Modo DUAL activo: Produciendo Shorts en ESPAÑOL e INGLÉS con los mismos visuales reales...", 10)

                from modules.shorts_pro_engine import produce_dual_pro_shorts

                produce_dual_pro_shorts(tema, langs=["es"], log_callback=add_log)

                add_log("🎉 ¡Shorts en Español e Inglés completados y archivados en el Cerebro!", 100)

            else:

                out_final_dir = ROOT / "LISTOS_PARA_SUBIR" / idioma.upper() / slug

                generate_independent_short(tema, out_final_dir, lang=idioma, log_callback=add_log)

                add_log(f"🎉 ¡Short vertical [{idioma.upper()}] completado y archivado en el Cerebro!", 100)"""

new_short_solo_branch = """            from modules.shorts_pro_engine import produce_dual_pro_shorts
            from modules.channel_profiles import normalize_style
            _st = normalize_style(style)
            _dur_msg = "65-75s (Estilo Sapiens 360° Pro)" if _st == "sapiens" else "35-42s (Estilo Monopolio Cero)"
            add_log(f"🎬 Produciendo Short Pro 9:16 [{_dur_msg}] en Español...", 10)
            produce_dual_pro_shorts(tema, langs=["es"], log_callback=add_log, style=_st)
            add_log("🎉 ¡Short vertical [ES] completado y archivado en el Cerebro!", 100)"""

old_ss_sep = old_short_solo_branch.replace("\n", a_sep)
if old_ss_sep in app_txt:
    app_txt = app_txt.replace(old_ss_sep, new_short_solo_branch.replace("\n", a_sep), 1)
    print("OK 2B: short_solo actualizado a produce_dual_pro_shorts con style")

# 2C. generate_documentary_package(..., style=style) y fix if ENABLE_ENGLISH:
app_txt = app_txt.replace(
    "doc_pkg = generate_documentary_package(tema, target_minutes=12, preview_only=preview, log_callback=add_log)",
    "doc_pkg = generate_documentary_package(tema, target_minutes=12, preview_only=preview, log_callback=add_log, style=style)",
    1
)
app_txt = app_txt.replace(
    "        # 3. Voz y Narración (Español + Inglés — SIEMPRE para ambos canales)" + a_sep + a_sep + "        if True:",
    "        # 3. Voz y Narración (Exclusivo Español salvo que ENABLE_ENGLISH=True)" + a_sep + a_sep + "        if ENABLE_ENGLISH:",
    1
)

# 2D. POST /api/produce recibe style
old_prod_force = '    force_new = data.get("force_new", False)'
new_prod_force = (
    '    force_new = data.get("force_new", False)' + a_sep + a_sep +
    '    from modules.channel_profiles import normalize_style' + a_sep + a_sep +
    '    style = normalize_style(data.get("style", "monopolio"))'
)
if old_prod_force in app_txt and "style = normalize_style" not in app_txt:
    app_txt = app_txt.replace(old_prod_force, new_prod_force, 1)
    app_txt = app_txt.replace(
        "thread = threading.Thread(target=run_production_thread, args=(tema, idioma, preview, auto_pause, voice_id, force_new))",
        "thread = threading.Thread(target=run_production_thread, args=(tema, idioma, preview, auto_pause, voice_id, force_new, style))",
        1
    )
    print("OK 2D: POST /api/produce propaga style")

# 2E. GET /api/ideas?style=sapiens
old_ideas_cat = '        category = request.args.get("category", "").strip()'
new_ideas_cat = (
    '        from modules.channel_profiles import normalize_style' + a_sep + a_sep +
    '        style = normalize_style(request.args.get("style", "monopolio"))' + a_sep + a_sep +
    '        category = request.args.get("category", "").strip()'
)
if old_ideas_cat in app_txt:
    app_txt = app_txt.replace(old_ideas_cat, new_ideas_cat, 1)
    old_ideas_get = '        if not force_ai:' + a_sep + a_sep + '            ideas = get_all_catalog_topics(category)'
    new_ideas_get = (
        '        if not force_ai:' + a_sep + a_sep +
        '            if style == "sapiens":' + a_sep + a_sep +
        '                from modules.topic_catalog_sapiens import get_sapiens_catalog_topics' + a_sep + a_sep +
        '                ideas = get_sapiens_catalog_topics(category)' + a_sep + a_sep +
        '            else:' + a_sep + a_sep +
        '                ideas = get_all_catalog_topics(category)'
    )
    app_txt = app_txt.replace(old_ideas_get, new_ideas_get, 1)

    old_ideas_ai_prompt = '            cat_hint = f" Enfócate específicamente en la rama temática: {category}."'
    new_ideas_ai_prompt = (
        '            if style == "sapiens":' + a_sep + a_sep +
        '                cat_hint = f" Rama: {category}." if category and category != "Todos" else " Ramas: IA & Robótica Extrema, Espacio & Astrofísica Imposible, Nanotecnología & Física Cuántica, Bioingeniería & Medicina, Naturaleza Extrema, Misterios Científicos e Ingeniería Imposible."' + a_sep + a_sep +
        '                prompt = f"""Genera 8 temas virales reales de ciencia, IA, espacio o fenómenos imposibles estilo Sapiens 360° / Veritasium para MONOPOLIO CERO.{cat_hint}' + a_sep +
        'Responde SOLO en JSON: [{{"title_es": "Afirmación de asombro con el objeto real + emoji", "title_en": "...", "entity": "...", "category": "...", "summary": "1-2 líneas científicas reales", "hook": "Gancho visual 0-2s", "short_hook": "Gancho Short 65-75s"}}]"""' + a_sep + a_sep +
        '            else:' + a_sep + a_sep +
        '                cat_hint = f" Enfócate específicamente en la rama temática: {category}."'
    )
    # Encapsular el else para prompt clásico
    old_ideas_block = (
        '            cat_hint = f" Enfócate específicamente en la rama temática: {category}." if category and category != "Todos" else " Incluye temas de las ramas de MONOPOLIO CERO: Monopolios Cotidianos, True Crime Corporativo, Poder en la Sombra & Dinastías, Adicción y Guerra Psicológica, Geopolítica & Cuellos de Botella, Inteligencia Artificial & Big Tech, Guerras Empresariales (Nike vs Adidas, Apple vs MS), Ascenso y Caída de Gigantes (Blockbuster, WeWork, Nokia), y Titanes & Innovación (Tesla, McDonald\'s, OpenAI, Ferrari, Zara, Bitcoin)."' + a_sep + a_sep +
        '            prompt = f"""Genera 8 temas documentales de máximo impacto viral para \'MONOPOLIO CERO\' (estilo MagnatesMedia / ColdFusion / James Jani / Jake Tran).' + a_sep + a_sep +
        '{cat_hint}' + a_sep + a_sep +
        'Responde ÚNICAMENTE en JSON:' + a_sep + a_sep +
        '[' + a_sep + a_sep +
        '  {{"title_es": "...", "title_en": "...", "entity": "...", "category": "...", "summary": "1-2 líneas con el conflicto o monopolio oculto", "hook": "Dato o frase impactante para los primeros 10 segundos del documental", "short_hook": "Gancho fulminante de 1 frase para Short (9:16)"}}' + a_sep + a_sep +
        ']"""'
    )
    if old_ideas_block in app_txt:
        indented_ideas_block = (a_sep + a_sep).join("    " + p for p in old_ideas_block.split(a_sep + a_sep) if p)
        app_txt = app_txt.replace(
            old_ideas_block,
            '            if style == "sapiens":' + a_sep + a_sep +
            '                cat_hint = f" Enfócate en la rama: {category}." if category and category != "Todos" else " Ramas: IA & Robótica Extrema, Espacio & Astrofísica Imposible, Nanotecnología & Física Cuántica, Bioingeniería & Medicina, Naturaleza Extrema, Misterios Científicos e Ingeniería Imposible."' + a_sep + a_sep +
            '                prompt = f"""Genera 8 temas reales de ciencia extrema, IA, espacio o fenómenos que parecen imposibles estilo Sapiens 360° / Veritasium para MONOPOLIO CERO.{cat_hint} Responde SOLO JSON: [{{"title_es": "Afirmación de asombro + emoji", "title_en": "...", "entity": "...", "category": "...", "summary": "1-2 líneas reales", "hook": "Gancho 0-2s", "short_hook": "Gancho Short 65-75s"}}]"""' + a_sep + a_sep +
            '            else:' + a_sep + a_sep + indented_ideas_block,
            1
        )
    # Categorías dinámicas en respuesta de /api/ideas
    old_cats_ret = '''            "categories": [

                "Todos",

                "Monopolios Cotidianos",

                "True Crime & Fraudes",

                "Poder en la Sombra & Dinastías",

                "Guerra Psicológica & Adicción",

                "Geopolítica & Cuellos de Botella",

                "Inteligencia Artificial & Big Tech",

                "Guerras Empresariales",

                "Ascenso y Caída de Gigantes",

                "Titanes & Innovación"

            ],'''.replace("\n", a_sep)
    new_cats_ret = '''            "categories": ([
                "Todos", "IA & Robótica Extrema", "Espacio & Astrofísica Imposible",
                "Nanotecnología, Chips & Física Cuántica", "Bioingeniería & Medicina Futurista",
                "Naturaleza Extrema & Tierra Oculta", "Misterios Científicos & Archivos Desclasificados",
                "Ingeniería Imposible & Megaestructuras"
            ] if style == "sapiens" else [
                "Todos", "Monopolios Cotidianos", "True Crime & Fraudes",
                "Poder en la Sombra & Dinastías", "Guerra Psicológica & Adicción",
                "Geopolítica & Cuellos de Botella", "Inteligencia Artificial & Big Tech",
                "Guerras Empresariales", "Ascenso y Caída de Gigantes", "Titanes & Innovación"
            ]),'''.replace("\n", a_sep)
    if old_cats_ret in app_txt:
        app_txt = app_txt.replace(old_cats_ret, new_cats_ret, 1)
    print("OK 2E: GET /api/ideas soporta style='sapiens' y sus 7 ramas científicas")

# 2F. /api/weekly_plan, /api/weekly_plan/alternative, /api/weekly_produce soportan style
app_txt = app_txt.replace(
    "        plan = generate_weekly_shorts_plan()",
    '        from modules.channel_profiles import normalize_style' + a_sep +
    '        style = normalize_style(request.args.get("style", "monopolio"))' + a_sep +
    '        plan = generate_weekly_shorts_plan(style=style)',
    1
)
app_txt = app_txt.replace(
    "        alt = get_alternative_topic_for_day(day_index, exclude, any_branch=any_branch)",
    '        from modules.channel_profiles import normalize_style' + a_sep +
    '        style = normalize_style(data.get("style", "monopolio"))' + a_sep +
    '        alt = get_alternative_topic_for_day(day_index, exclude, any_branch=any_branch, style=style)',
    1
)
app_txt = app_txt.replace(
    '        target_day_index = data.get("target_day_index", None)',
    '        target_day_index = data.get("target_day_index", None)' + a_sep + a_sep +
    '        from modules.channel_profiles import normalize_style' + a_sep + a_sep +
    '        style = normalize_style(data.get("style", "monopolio"))',
    1
)
app_txt = app_txt.replace(
    "        success = WEEKLY_MANAGER.start_weekly_production(plan, idioma=idioma, target_day_index=target_day_index)",
    "        success = WEEKLY_MANAGER.start_weekly_production(plan, idioma=idioma, target_day_index=target_day_index, style=style)",
    1
)

# 2G. /api/search_topics también busca en SAPIENS_CATALOG_TOPICS si style=='sapiens'
old_search_call = '        results = search_and_generate_topics(query, auto_create_if_missing=auto_ai)'
new_search_call = (
    '        from modules.channel_profiles import normalize_style' + a_sep +
    '        style = normalize_style(data.get("style", "monopolio"))' + a_sep +
    '        if style == "sapiens":' + a_sep +
    '            from modules.topic_catalog_sapiens import SAPIENS_CATALOG_TOPICS' + a_sep +
    '            ql = query.lower()' + a_sep +
    '            results = [t for t in SAPIENS_CATALOG_TOPICS if ql in str(t.get("title_es","")).lower() or ql in str(t.get("entity","")).lower() or ql in str(t.get("summary","")).lower()]' + a_sep +
    '            if not results and auto_ai:' + a_sep +
    '                from modules.script import generate_gemini_content, safe_json_loads' + a_sep +
    '                resp_s = generate_gemini_content(contents=f"""Genera 3 temas científicos/IA/espacio/misterio reales estilo Sapiens 360° sobre: \'{query}\'. Responde SOLO JSON lista: [{{"title_es": "...", "entity": "...", "category": "Ciencia & Misterio", "summary": "...", "short_hook": "..."}}]""", json_mode=True, temperature=0.5)' + a_sep +
    '                parsed_s = safe_json_loads(resp_s.text)' + a_sep +
    '                if isinstance(parsed_s, list): results = parsed_s' + a_sep +
    '        else:' + a_sep +
    '            results = search_and_generate_topics(query, auto_create_if_missing=auto_ai)'
)
if old_search_call in app_txt:
    app_txt = app_txt.replace(old_search_call, new_search_call, 1)
    print("OK 2G: /api/search_topics soporta modo Sapiens 360°")

app_p.write_text(app_txt, encoding="utf-8")

# ==============================================================================
# 3. templates/index.html -> Selector de Estilo Editorial + propagación JS
# ==============================================================================
tpl_p = ROOT / "templates" / "index.html"
h_txt = tpl_p.read_text(encoding="utf-8")
h_sep = "\r\n" if "\r\n" in h_txt else "\n"

STYLE_SWITCHER_DOC = '''      <!-- SELECTOR DE ESTILO EDITORIAL (MISMO CANAL MONOPOLIO CERO) -->
      <div class="card" style="padding:14px 18px; margin-bottom:16px; border:1px solid rgba(0,229,255,0.28); background:linear-gradient(90deg, rgba(17,22,31,0.98) 0%, rgba(10,20,36,0.98) 100%);">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
          <div>
            <div style="font-size:11px; font-weight:700; color:#58a6ff; text-transform:uppercase; letter-spacing:1px;">🎨 Estilo Editorial del Video (Mismo Canal: MONOPOLIO CERO)</div>
            <div class="editorial-style-desc" style="font-size:12px; color:var(--text-muted); margin-top:3px;">Elige entre Documental Noir Financiero o Ciencia, IA & Misterios Imposibles (estilo Sapiens 360° Pro).</div>
          </div>
          <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <button type="button" class="btn btn-style-opt btn-style-monopolio" onclick="setEditorialStyle('monopolio')" style="padding:8px 14px; font-size:12px;">
              🏛️ Monopolio Cero (Finanzas & Poder)
            </button>
            <button type="button" class="btn btn-secondary btn-style-opt btn-style-sapiens" onclick="setEditorialStyle('sapiens')" style="padding:8px 14px; font-size:12px; border-color:#00e5ff; color:#00e5ff;">
              🔬 Ciencia & Misterio (Estilo Sapiens 360° · Shorts 65-75s)
            </button>
          </div>
        </div>
      </div>'''

if "setEditorialStyle(" not in h_txt:
    anchor_doc_hdr = '      <!-- ENJAMBRE AUTÓNOMO -->'
    anchor_sh_hdr = '      <!-- PANEL 1: LOTE SEMANAL AUTOMÁTICO / ALEATORIO (7 SHORTS CON CEREBRO) -->'
    h_txt = h_txt.replace(anchor_doc_hdr, STYLE_SWITCHER_DOC.replace("\n", h_sep) + h_sep + h_sep + anchor_doc_hdr, 1)
    h_txt = h_txt.replace(anchor_sh_hdr, STYLE_SWITCHER_DOC.replace("\n", h_sep) + h_sep + h_sep + anchor_sh_hdr, 1)
    print("OK 3A: Selectores visuales de Estilo Editorial añadidos en Documentales y Shorts")

    # Añadir lógica JS de setEditorialStyle y enganchar window._editorialStyle a todos los fetch
    STYLE_JS = '''
    window._editorialStyle = localStorage.getItem('mc_editorial_style') || 'monopolio';
    function setEditorialStyle(st) {
      window._editorialStyle = (st === 'sapiens') ? 'sapiens' : 'monopolio';
      localStorage.setItem('mc_editorial_style', window._editorialStyle);
      document.querySelectorAll('.btn-style-monopolio').forEach(b => {
        if (window._editorialStyle === 'monopolio') {
          b.className = 'btn btn-style-opt btn-style-monopolio';
          b.style.background = 'linear-gradient(135deg, var(--gold) 0%, #b58d23 100%)';
          b.style.color = '#090c10';
          b.style.borderColor = 'var(--gold)';
        } else {
          b.className = 'btn btn-secondary btn-style-opt btn-style-monopolio';
          b.style.background = 'transparent';
          b.style.color = 'var(--gold)';
          b.style.borderColor = 'var(--card-border)';
        }
      });
      document.querySelectorAll('.btn-style-sapiens').forEach(b => {
        if (window._editorialStyle === 'sapiens') {
          b.className = 'btn btn-style-opt btn-style-sapiens';
          b.style.background = 'linear-gradient(135deg, #00e5ff 0%, #0284c7 100%)';
          b.style.color = '#040a16';
          b.style.borderColor = '#00e5ff';
        } else {
          b.className = 'btn btn-secondary btn-style-opt btn-style-sapiens';
          b.style.background = 'transparent';
          b.style.color = '#00e5ff';
          b.style.borderColor = 'rgba(0,229,255,0.45)';
        }
      });
      document.querySelectorAll('.editorial-style-desc').forEach(el => {
        el.innerText = window._editorialStyle === 'sapiens'
          ? 'Modo ACTIVO: Ciencia, IA, Espacio & Misterios Imposibles (Shorts 65-75s micro-documental + Docs 12 min estilo Veritasium/Sapiens).'
          : 'Modo ACTIVO: Noir Corporativo, Finanzas & Poder Empresarial (Shorts 35-42s + Docs 12 min estilo Monopolio Cero).';
      });
      window._currentDocCategory = 'Todos';
      window._currentShortCategory = 'Todos';
      if (typeof loadDocTrendingTopics === 'function') loadDocTrendingTopics(false);
      if (typeof loadShortTrendingTopics === 'function') loadShortTrendingTopics(false);
      const wp = document.getElementById('weekly-plan-container');
      if (wp && wp.style.display !== 'none' && typeof generateWeeklyPlan === 'function') {
        generateWeeklyPlan();
      }
    }
    document.addEventListener('DOMContentLoaded', () => { setEditorialStyle(window._editorialStyle); });
'''
    anchor_js = "    async function loadDocTrendingTopics(forceAi = false) {"
    h_txt = h_txt.replace(anchor_js, STYLE_JS.replace("\n", h_sep) + h_sep + anchor_js, 1)

    # Propagar style en URLs / payloads JS
    h_txt = h_txt.replace(
        "const url = `/api/ideas?category=${encodeURIComponent(cat)}&force_ai=${forceAi}`;",
        "const url = `/api/ideas?category=${encodeURIComponent(cat)}&force_ai=${forceAi}&style=${encodeURIComponent(window._editorialStyle || 'monopolio')}`;",
    )
    h_txt = h_txt.replace(
        "const res = await fetch('/api/weekly_plan');",
        "const res = await fetch(`/api/weekly_plan?style=${encodeURIComponent(window._editorialStyle || 'monopolio')}`);",
        1
    )
    h_txt = h_txt.replace(
        "any_branch: Boolean(anyBranch)",
        "any_branch: Boolean(anyBranch)," + h_sep + "            style: window._editorialStyle || 'monopolio'",
        1
    )
    h_txt = h_txt.replace(
        "body: JSON.stringify({ plan: _weeklyPlan, idioma: idioma })",
        "body: JSON.stringify({ plan: _weeklyPlan, idioma: idioma, style: window._editorialStyle || 'monopolio' })",
        1
    )
    h_txt = h_txt.replace(
        "body: JSON.stringify({ tema, idioma, modo: 'short_solo' })",
        "body: JSON.stringify({ tema, idioma, modo: 'short_solo', style: window._editorialStyle || 'monopolio' })",
        1
    )
    h_txt = h_txt.replace(
        "body: JSON.stringify({ tema, idioma, modo, auto_pause, voice_id })",
        "body: JSON.stringify({ tema, idioma, modo, auto_pause, voice_id, style: window._editorialStyle || 'monopolio' })",
        1
    )
    h_txt = h_txt.replace(
        "body: JSON.stringify({query: q, auto_ai: true})",
        "body: JSON.stringify({query: q, auto_ai: true, style: window._editorialStyle || 'monopolio'})",
        1
    )
    print("OK 3B: Lógica JS setEditorialStyle propagada a todas las rutas API")

tpl_p.write_text(h_txt, encoding="utf-8")

# Compilar todo
for fp in (pl_p, app_p):
    py_compile.compile(str(fp), doraise=True)

print("\n✅ INTEGRACIÓN COMPLETA COMPILADA SIN ERRORES.")
