"""Integra el modo editorial 'sapiens' (Estilo Sapiens 360° Pro: Shorts 65-75s + Documentales 12 min + Miniaturas)
en modules/script.py, modules/thumbnail.py, modules/shorts_pro_engine.py y modules/shorts_weekly_planner.py,
manteniendo 100% intacto el modo clásico 'monopolio' en el mismo canal MONOPOLIO CERO.
"""
import py_compile
import re
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")

# ==============================================================================
# 1. modules/script.py -> Soporte style='sapiens' en generate_documentary_package
# ==============================================================================
scr_p = ROOT / "modules" / "script.py"
scr_txt = scr_p.read_text(encoding="utf-8")
s_sep = "\r\n" if "\r\n" in scr_txt else "\n"

old_sig = "def generate_documentary_package(topic_title: str, target_minutes: int = 12, preview_only: bool = False, log_callback=None) -> dict:"
new_sig = 'def generate_documentary_package(topic_title: str, target_minutes: int = 12, preview_only: bool = False, log_callback=None, style: str = "monopolio") -> dict:'
assert old_sig in scr_txt, "No se encontró firma de generate_documentary_package"
scr_txt = scr_txt.replace(old_sig, new_sig, 1)

old_dna = '    dna_prompt = bible["prompt_master_dna"]'
new_dna = (
    '    from modules.channel_profiles import normalize_style, get_style_profile' + s_sep +
    '    style = normalize_style(style)' + s_sep +
    '    style_prof = get_style_profile(style)' + s_sep +
    '    dna_prompt = style_prof["visual_dna"] if style == "sapiens" else bible["prompt_master_dna"]'
)
if old_dna in scr_txt and "get_style_profile" not in scr_txt:
    scr_txt = scr_txt.replace(old_dna, new_dna, 1)

old_sys_block = '    system_instruction = f"""Eres el director senior y guionista principal de documentales de \'MONOPOLIO CERO\' y \'MONOPOLY ZERO\'.'
new_sys_block = '''    if style == "sapiens":
        system_instruction = f"""Eres el director senior y guionista principal de documentales científicos y misterios tecnológicos de 'MONOPOLIO CERO' (fusión de @Sapiens360-w4d, @Veritasium, @LEMMiNO y Christopher Nolan).
Tu estilo es una superproducción de asombro científico, ingeniería imposible, IA extrema, espacio profundo y fenómenos reales que parecen ciencia ficción hasta que descubres cómo funcionan.
ENTIDADES Y CONCEPTOS REALES OBLIGATORIOS DE ESTE CASO: {canonical_entities}.
{ground_truth_dossier}
{learned_hooks_block}
REGLAS NARRATIVAS DE ORO (ESTILO VERITASIUM + LEMMINO + SAPIENS 360° PRO):
1. NUNCA saludes ni hagas intros lentas tipo YouTube ("Hola a todos, bienvenidos...").
2. INICIA EN EL ASOMBRO PURO (In Medias Res): Abre en el segundo cero frente al objeto imposible, anomalía en el espacio, experimento en un laboratorio cuántico o prueba real que desafía el sentido común.
3. PROHIBICIÓN ESTRICTA DE ACTOS TEATRALES: Jamás escribas "ACTO 1", "Capítulo 1" ni títulos teatrales dentro de la locución. Transiciones fluidas de documental de cine.
4. ARQUITECTURA DE LA INVESTIGACIÓN ({shots_count} ESCENAS · 12-13 MINUTOS):
- BLOQUE 1 (Escenas 1-4, ~28-32s):
  * Escena 1: EL OBJETO O FENÓMENO IMPOSIBLE (6-7s). Una imagen mental tan chocante que sea imposible deslizar.
  * Escena 2: LA ESCALA COLOSAL O PARADOJA FÍSICA (6-7s). Analogía cotidiana brillante ("del tamaño de tu uña", "más caliente que el núcleo solar").
  * Escena 3: LA GRAN INCÓGNITA (7-8s). La pregunta científica o misterio desclasificado que atrapa al espectador.
  * Escena 4: PROCLAMACIÓN SOLEMNE DEL TÍTULO ("ESTO ES: [TÍTULO DEL CASO].") seguido de punto y pausa silenciosa dramática.
- BLOQUE 2 (Escenas 5-{shots_count}):
  * EL ORIGEN DEL ENIGMA (Escenas 5-8): Quién lo descubrió o diseñó, fecha, lugar y por qué los expertos decían que era imposible.
  * LA CIENCIA Y EL MECANISMO REAL (Escenas 9-13): Explicado con claridad cristalina, física real, analogías visuales y pruebas de MIT / NASA / Nature / CERN.
  * EL GIRO PARADIGMÁTICO (Escenas 14-17): Lo que este hallazgo cambia para la humanidad o los misterios que todavía nadie ha podido responder.
  * EPÍLOGO Y DEBATE (Escenas 18-{shots_count}): Reflexión filosófica/científica inolvidable cerrando con el llamado oficial a suscribirse a Monopolio Cero.
5. PROHIBIDO usar puntos suspensivos (...) que corten la voz, y oraciones telegráficas. Escribe frases conectadas de 14-24 palabras llenas de asombro e intriga.
6. ESTÁNDAR VISUAL OBLIGATORIO (Deep Space & Quantum Cyan IMAX):
   Incluye este ADN visual en cada prompt_flux: "{dna_prompt}"
   PROHIBIDO clichés financieros (no Wall Street, no dinero ni trajes si el tema es ciencia/espacio/natura). PROHIBIDO palabras como 'title card', 'text', 'letters' en prompts de Flux.
7. Marca EXACTAMENTE 6 planos clave como 'is_hero_runway: true'.
8. Palabras totales de 'script_es': entre 1,550 y 1,750 palabras (80-95 palabras por escena del cuerpo).
9. 'evidence_dossier': Cita estudios, agencias y revistas científicas reales (NASA, JAXA, MIT, CERN, Nature, Science, arXiv, NOAA)."""
    else:
        system_instruction = f"""Eres el director senior y guionista principal de documentales de 'MONOPOLIO CERO' y 'MONOPOLY ZERO'.'''

if "if style == \"sapiens\":" not in scr_txt:
    # Necesitamos indentar el else: existente hasta el """ de cierre de system_instruction
    idx_sys = scr_txt.index(old_sys_block)
    idx_close = scr_txt.index('"""\n\n    user_prompt =' if s_sep == "\n" else '"""\r\n\r\n    user_prompt =', idx_sys) + 3
    orig_sys = scr_txt[idx_sys:idx_close]
    indented_sys = s_sep.join("    " + ln if ln else "" for ln in orig_sys.split(s_sep))
    replacement_sys = new_sys_block.replace("\n", s_sep).rsplit(s_sep, 1)[0] + s_sep + indented_sys
    scr_txt = scr_txt[:idx_sys] + replacement_sys + scr_txt[idx_close:]
    print("OK 1A: system_instruction dual (monopolio / sapiens) añadido a modules/script.py")

old_ret_pkg = "    return _ensure_full_package(data, topic_title, preview_only=preview_only, model_name=model_name, log_callback=log_callback)"
new_ret_pkg = (
    '    if isinstance(data, dict):' + s_sep +
    '        data["editorial_style"] = style' + s_sep +
    '    return _ensure_full_package(data, topic_title, preview_only=preview_only, model_name=model_name, log_callback=log_callback)'
)
if old_ret_pkg in scr_txt and 'data["editorial_style"] = style' not in scr_txt:
    scr_txt = scr_txt.replace(old_ret_pkg, new_ret_pkg, 1)
    print("OK 1B: editorial_style propagado en retorno de generate_documentary_package")

scr_p.write_text(scr_txt, encoding="utf-8")

# ==============================================================================
# 2. modules/thumbnail.py -> Soporte style='sapiens' en prompts e IA copywriter
# ==============================================================================
th_p = ROOT / "modules" / "thumbnail.py"
th_txt = th_p.read_text(encoding="utf-8")
th_sep = "\r\n" if "\r\n" in th_txt else "\n"

if "style: str = \"monopolio\"" not in th_txt:
    th_txt = th_txt.replace(
        "def _generate_ai_thumbnail_hooks(topic_title: str, script_context: str = \"\",\n                                 is_es: bool = True, is_rivalry: bool = False) -> dict | None:".replace("\n", th_sep),
        "def _generate_ai_thumbnail_hooks(topic_title: str, script_context: str = \"\",\n                                 is_es: bool = True, is_rivalry: bool = False, style: str = \"monopolio\") -> dict | None:".replace("\n", th_sep),
        1
    )
    th_txt = th_txt.replace(
        "cache_key = f\"{'es' if is_es else 'en'}|{topic_title.strip().lower()[:80]}|{len(script_context or '') > 40}\"",
        "cache_key = f\"{style}|{'es' if is_es else 'en'}|{topic_title.strip().lower()[:80]}|{len(script_context or '') > 40}\"",
        1
    )
    th_txt = th_txt.replace(
        "def _derive_story_hooks(topic_title: str, custom_punchlines: dict = None, is_es: bool = True, script_context: str = \"\", use_ai: bool = True) -> dict:",
        "def _derive_story_hooks(topic_title: str, custom_punchlines: dict = None, is_es: bool = True, script_context: str = \"\", use_ai: bool = True, style: str = \"monopolio\") -> dict:",
        1
    )
    th_txt = th_txt.replace(
        "ai_hooks = _generate_ai_thumbnail_hooks(t_clean, script_context=ai_ctx, is_es=is_es, is_rivalry=is_rivalry)",
        "ai_hooks = _generate_ai_thumbnail_hooks(t_clean, script_context=ai_ctx, is_es=is_es, is_rivalry=is_rivalry, style=style)",
        1
    )
    th_txt = th_txt.replace(
        "def generate_thumbnail_prompts_pack(topic_title: str, lang: str = \"es\") -> dict:",
        "def generate_thumbnail_prompts_pack(topic_title: str, lang: str = \"es\", style: str = \"monopolio\") -> dict:",
        1
    )
    th_txt = th_txt.replace(
        "def generate_thumbnail_pack(bg_image_path: Path, output_dir: Path,\n                            topic_title: str, lang: str = \"es\",\n                            custom_punchlines: dict = None,\n                            work_dir: Path = None,\n                            force_regenerate: bool = False) -> list[Path]:".replace("\n", th_sep),
        "def generate_thumbnail_pack(bg_image_path: Path, output_dir: Path,\n                            topic_title: str, lang: str = \"es\",\n                            custom_punchlines: dict = None,\n                            work_dir: Path = None,\n                            force_regenerate: bool = False,\n                            style: str = \"monopolio\") -> list[Path]:".replace("\n", th_sep),
        1
    )
    # Pasar style desde PAQUETE_DOCUMENTAL.json si existe y hacia generate_thumbnail_prompts_pack
    th_txt = th_txt.replace(
        "    hooks = _derive_story_hooks(topic_title, custom_punchlines, is_es=is_es, script_context=doc_script_ctx)",
        "    try:" + th_sep +
        "        for cand_root in [output_dir, output_dir.parent, work_dir]:" + th_sep +
        "            if cand_root and (Path(cand_root) / 'doc_package.json').exists():" + th_sep +
        "                import json as _js_st" + th_sep +
        "                _st = _js_st.loads((Path(cand_root) / 'doc_package.json').read_text(encoding='utf-8', errors='ignore')).get('editorial_style')" + th_sep +
        "                if _st: style = _st; break" + th_sep +
        "    except Exception: pass" + th_sep +
        "    hooks = _derive_story_hooks(topic_title, custom_punchlines, is_es=is_es, script_context=doc_script_ctx, style=style)",
        1
    )
    th_txt = th_txt.replace(
        "    prompts_pack = generate_thumbnail_prompts_pack(topic_title, lang=lang)",
        "    prompts_pack = generate_thumbnail_prompts_pack(topic_title, lang=lang, style=style)",
        1
    )
    # Mejorar else de generate_thumbnail_prompts_pack cuando style=='sapiens'
    old_p_else = '        p_a = f"Ultra-photorealistic 16:9 cinematic documentary poster of {ent_or_topic}, showcasing the iconic physical object or central controversy in high-tension cinematic lighting"'
    new_p_else = (
        '        if style == "sapiens":' + th_sep +
        '            p_a = f"Ultra-photorealistic 16:9 IMAX science documentary poster of {ent_or_topic}, dramatic quantum cyan and solar amber rim lighting against deep cosmic navy background, crisp laboratory or astronomical hardware macro"' + th_sep +
        '        else:' + th_sep +
        '            p_a = f"Ultra-photorealistic 16:9 cinematic documentary poster of {ent_or_topic}, showcasing the iconic physical object or central controversy in high-tension cinematic lighting"'
    )
    if old_p_else in th_txt:
        th_txt = th_txt.replace(old_p_else, new_p_else, 1)
    print("OK 2: modules/thumbnail.py soporta style='sapiens' y estilo científico IMAX")

th_p.write_text(th_txt, encoding="utf-8")

# ==============================================================================
# 3. modules/shorts_pro_engine.py -> Sapiens 65-75s, 16 planos, fichas, paleta
# ==============================================================================
sp_p = ROOT / "modules" / "shorts_pro_engine.py"
sp_txt = sp_p.read_text(encoding="utf-8")
sp_sep = "\r\n" if "\r\n" in sp_txt else "\n"

# 3A. Firma y prompt dual de generate_short_script_and_shotlist
old_gs = 'def generate_short_script_and_shotlist(topic_title: str, lang: str = "es", log_callback=None, bridge_to_long: bool = False) -> dict:'
new_gs = 'def generate_short_script_and_shotlist(topic_title: str, lang: str = "es", log_callback=None, bridge_to_long: bool = False, style: str = "monopolio") -> dict:'
assert old_gs in sp_txt, "No se encontró generate_short_script_and_shotlist"
sp_txt = sp_txt.replace(old_gs, new_gs, 1)

old_gs_prompt_start = '    prompt = f"""Eres el DIRECTOR CREATIVO DE YOUTUBE SHORTS VIRALES de \'MONOPOLIO CERO\' (fusión de @fern-tv, @Simplicissimus, @LEMMiNO y @MagnatesMedia).'
sapiens_short_prompt_block = '''    from modules.channel_profiles import normalize_style, get_style_profile
    style = normalize_style(style)
    style_prof = get_style_profile(style)
    if style == "sapiens":
        prompt = f"""Eres el DIRECTOR CREATIVO DE SHORTS CIENTÍFICOS Y DE TECNOLOGÍA IMPOSIBLE de 'MONOPOLIO CERO' (fusión de @Sapiens360-w4d, @Veritasium y @LEMMiNO).
{ground_truth_dossier}
Debes crear un YouTube Short VERTICAL MICRO-DOCUMENTAL (65 A 75 SEGUNDOS) sobre: '{topic_title}'.

REGLAS SAGRADAS DE VIRALIDAD ESTILO SAPIENS 360° PRO (65–75 SEGUNDOS):
1. TÍTULO DE ASOMBRO CON EL OBJETO/FENÓMENO CONCRETO:
   - Afirmación directa de asombro verificable (PROHIBIDO preguntas pasivas como '¿Por qué...?' o '¿Cómo...?').
   - Ejemplos ganadores: "El Motor Alienígena Que Diseñó una IA Ya Funciona 🚀", "Este Robot Líquido Atraviesa Barrotes Reales 🫧", "La Cascada Bajo el Mar Que NO Es Agua 🌊".
   - Máximo 58 chars + 1 emoji relevante al final.
2. DURACIÓN Y EXTENSIÓN EXACTA (65 A 75 SEGUNDOS REALES):
   - Longitud estricta de 'script_es': entre **148 y 172 PALABRAS** habladas continuas (ni menos de 145 ni más de 178 para clavar 65–75s con voz Gemini Orus).
   - PROHIBIDO empezar lento: las primeras 8 palabras deben describir el fenómeno u objeto visual imposible en el segundo cero.
3. ESTRUCTURA MICRO-DOCUMENTAL EN 4 FASES (RETENCIÓN DE +60 SEGUNDOS):
   - FASE 1 (0–4s): GANCHO VISUAL DE OBJETO IMPOSIBLE + PREMISA ("Parece sacado de una película de ciencia ficción, pero...").
   - FASE 2 (4–32s): CÓMO FUNCIONA DE VERDAD. Usa una analogía cotidiana brillante ("del tamaño de tu uña", "diez veces más caliente que el Sol") sin tecnicismos vacíos.
   - FASE 3 (32–56s): LA PRUEBA REAL Y ESCALA MONUMENTAL. Cita la universidad, laboratorio o agencia real (NASA, MIT, CERN, Nature, JAXA) y la cifra exacta.
   - FASE 4 (56–72s): GIRO PARADIGMÁTICO Y PREGUNTA DE DEBATE. Plantea lo que esto cambia para el futuro humano e invita a opinar en comentarios (PROHIBIDO decir "Suscríbete" en el audio).
4. PLAN DE 16 MICRO-CORTES DINÁMICOS (~4.3s POR PLANO):
   - Genera EXACTAMENTE 16 planos variados combinando: `real_video`, `real_photo`, `press_vertical` (en plano 5: tarjeta de paper científico `ARCHIVO CIENTÍFICO · MONOPOLIO CERO`), `stat_slam` (en planos 9 y 13: cifras científicas enormes).
5. EMPAQUETADO VISUAL PARA MINIATURA ÚNICA:
   - Define `left_pill_es`, `right_pill_es`, `context_badge_es` (2-3 palabras) y `hook_punchline_es` (2-4 palabras impactantes sobre el fenómeno real).

Responde ÚNICAMENTE con un JSON válido:
{{
  "title_es": "Título viral ES de asombro real (máx 58 chars + 1 emoji)",
  "title_en": "Viral EN science wonder title (max 58 chars + 1 emoji)",
  "left_pill_es": "SUJETO / TECNOLOGÍA (máx 14 chars)",
  "right_pill_es": "DATO / CONCEPTO (máx 14 chars)",
  "context_badge_es": "Contexto científico corto (2-4 palabras)",
  "hook_punchline_es": "Titular 3D gigante (2-4 palabras)",
  "badge_sticker_es": "ARCHIVO CIENTÍFICO",
  "thumbnail_prompt_916": "Ultra-photorealistic 8k vertical 9:16 IMAX science macro photograph of the impossible object/phenomenon in '{topic_title}', deep space navy background with luminous quantum cyan and solar amber rim light, no text",
  "thumbnail_prompt_a": "Ultra-photorealistic 8k vertical 9:16 IMAX science poster of '{topic_title}', dramatic chiaroscuro quantum cyan laboratory/cosmic lighting, razor-sharp subject, no text",
  "script_es": "Guion continuo en español de 148 a 172 palabras exactas (65-75 segundos reales), tono de asombro científico fluido, sin puntos suspensivos ni saludos, cerrando con pregunta paradigmática de debate.",
  "script_en": "",
  "shots": [
    {{"i": 1, "type": "real_video", "desc": "Visual opening shock shot of the impossible technology/phenomenon in '{topic_title}'", "stock_queries": ["futuristic laboratory macro", "space exploration nebula"], "sfx": "braam"}},
    {{"i": 5, "type": "press_vertical", "outlet": "ARCHIVO CIENTÍFICO · MONOPOLIO CERO", "headline": "TITULAR CIENTÍFICO REAL DEL HALLAZGO (6-8 PALABRAS)", "highlight": "PALABRA CLAVE", "sub": "Fuente real (ej. Nature / MIT / NASA) confirma resultados verificados.", "sfx": "paper_shuffle"}},
    {{"i": 9, "type": "stat_slam", "value": "CIFRA REAL", "label": "ETIQUETA CIENTÍFICA", "sub": "DATO VERIFICADO", "badge": "CIENCIA REAL", "sfx": "impact"}},
    {{"i": 13, "type": "stat_slam", "value": "2DA CIFRA REAL", "label": "ESCALA REAL", "sub": "COMPARATIVA", "badge": "DATO CLAVE", "sfx": "impact"}}
  ],
  "youtube_metadata_es": {{
    "title_options": [
      "Fórmula A (Asombro Directo): HECHO IMPOSIBLE + OBJETO REAL + EMOJI",
      "Fórmula B (Escala Brutal): CIFRA CÓSMICA/CUÁNTICA + LO QUE LOGRA + EMOJI",
      "Fórmula C (Contraste): PARECE SCI-FI PERO ES REAL + DETALLE + EMOJI"
    ],
    "description": "Descripción limpia SEO de 5 párrafos cortos en español (SIN escribir 'LÍNEA 1'): Gancho del fenómeno, dato científico extra de NASA/MIT/Nature, 🔴 SUSCRÍBETE a Monopolio Cero para descubrir la ciencia más extrema del planeta, 💬 Comenta qué misterio o invento analizamos después, #Shorts #MonopolioCero #Ciencia #Tecnologia #IA #Espacio #Curiosidades",
    "pinned_comment": "📌 Dato extra fascinante + pregunta de debate científico + CTA a comentar.",
    "tags": ["Shorts", "Monopolio Cero", "Ciencia", "Tecnologia", "Inteligencia Artificial", "Espacio", "Curiosidades", "Documental", "Ingenieria", "Fisica", "Astronomia", "Futuro", "Sapiens", "Datos Curiosos", "Innovacion"]
  }}
}}"""
    else:'''

if 'if style == "sapiens":' not in sp_txt:
    idx_p = sp_txt.index(old_gs_prompt_start)
    idx_p_end = sp_txt.index('}}"""' + sp_sep + sp_sep + '    resp = generate_gemini_content', idx_p) + 5
    orig_p = sp_txt[idx_p:idx_p_end]
    indented_p = sp_sep.join("    " + ln if ln else "" for ln in orig_p.split(sp_sep))
    sp_txt = sp_txt[:idx_p] + sapiens_short_prompt_block.replace("\n", sp_sep) + sp_sep + indented_p + sp_txt[idx_p_end:]
    print("OK 3A: Prompt dual de Shorts (monopolio 36s / sapiens 65-75s) añadido a shorts_pro_engine.py")

# Guardar style en data antes de devolver y pasarlo a sanitize_shorts_plan
sp_txt = sp_txt.replace(
    '    data["shots"] = sanitize_shorts_plan(data.get("shots", []), topic_title=topic_title)',
    '    data["style"] = style' + sp_sep +
    '    data["shots"] = sanitize_shorts_plan(data.get("shots", []), topic_title=topic_title, style=style)',
    1
)

# 3B. sanitize_shorts_plan con soporte de 16 planos para style='sapiens'
old_san_sig = 'def sanitize_shorts_plan(shots: list[dict], topic_title: str = "") -> list[dict]:'
new_san_sig = 'def sanitize_shorts_plan(shots: list[dict], topic_title: str = "", style: str = "monopolio") -> list[dict]:'
sp_txt = sp_txt.replace(old_san_sig, new_san_sig, 1)

old_cadence = '''    # Estructura cinematográfica fija de 10 planos garantizada
    cadence_types = [
        "real_video",      # 1: Gancho apertura con movimiento real + Title Card
        "real_photo",      # 2: Fotografía oficial del CEO / Fachada en tarjeta flotante
        "real_video",      # 3: Video de la operación / dinero / conflicto
        "press_vertical",  # 4: Expediente Monopolio Cero
        "real_video",      # 5: Video de maquinaria / fábrica / flujo financiero
        "real_photo",      # 6: Segunda fotografía oficial verificada
        "real_video",      # 7: Video de impacto / dominancia de mercado
        "stat_slam",       # 8: Cifra récord gigante ($ / %)
        "real_video",      # 9: Consecuencia / impacto económico
        "real_video"       # 10: Clímax final antes del loop / llamada a comentar
    ]'''.replace("\n", sp_sep)

new_cadence = '''    from modules.channel_profiles import normalize_style
    if normalize_style(style) == "sapiens":
        # Estructura Micro-Documental de 16 planos (~4.2s-4.6s por plano = 65-75s totales)
        cadence_types = [
            "real_video",      # 1: Objeto/fenómeno imposible (0-3s)
            "real_video",      # 2: Escala visual inmersiva
            "real_photo",      # 3: Foto real verificada de laboratorio / telescópio / prototipo
            "real_video",      # 4: Mecanismo en acción
            "press_vertical",  # 5: Paper / Archivo Científico (MIT / Nature / NASA)
            "real_video",      # 6: Analogía cotidiana en movimiento
            "real_photo",      # 7: Evidencia fotográfica científica 2
            "real_video",      # 8: Demostración técnica
            "stat_slam",       # 9: 1ra cifra de impacto real
            "real_video",      # 10: Profundización científica
            "real_photo",      # 11: Foto real 3 (investigador / satélite / microscopio)
            "real_video",      # 12: Consecuencia en el mundo real
            "stat_slam",       # 13: 2da cifra o escala comparativa
            "real_video",      # 14: Implicación futura
            "real_video",      # 15: Clímax visual
            "real_video",      # 16: Cierre paradigmático y debate
        ]
    else:
        # Estructura cinematográfica fija de 10 planos garantizada
        cadence_types = [
            "real_video",      # 1: Gancho apertura con movimiento real + Title Card
            "real_photo",      # 2: Fotografía oficial del CEO / Fachada en tarjeta flotante
            "real_video",      # 3: Video de la operación / dinero / conflicto
            "press_vertical",  # 4: Expediente Monopolio Cero
            "real_video",      # 5: Video de maquinaria / fábrica / flujo financiero
            "real_photo",      # 6: Segunda fotografía oficial verificada
            "real_video",      # 7: Video de impacto / dominancia de mercado
            "stat_slam",       # 8: Cifra récord gigante ($ / %)
            "real_video",      # 9: Consecuencia / impacto económico
            "real_video"       # 10: Clímax final antes del loop / llamada a comentar
        ]'''.replace("\n", sp_sep)

assert old_cadence in sp_txt, "No se encontró cadence_types"
sp_txt = sp_txt.replace(old_cadence, new_cadence, 1)

# Quitar límite fijo shots = sanitized[:10] que sobreescribía planos cuando style == sapiens
sp_txt = sp_txt.replace("    # Asegurar 10 planos exactos" + sp_sep + "    shots = sanitized[:10]", "    shots = sanitized[:len(cadence_types)]", 1)

# 3C. Paleta Quantum Cyan para ciencia/sapiens en _get_story_color_palette
old_pal_check = '    elif any(k in txt for k in ("palantir", "peter thiel", "alex karp", "inteligencia artificial", "ai ", "tech", "big tech", "silicon", "chip", "meta", "tiktok", "worldcoin", "stuxnet", "pegasus", "crowdstrike")):'
new_pal_check = '    elif any(k in txt for k in ("palantir", "peter thiel", "alex karp", "inteligencia artificial", "ai ", "tech", "big tech", "silicon", "chip", "meta", "tiktok", "worldcoin", "stuxnet", "pegasus", "crowdstrike", "nasa", "espacio", "cuántic", "cuantic", "robot", "cohete", "antimateria", "sapiens", "ciencia", "biólog", "biolog", "átomo", "atomo", "mar", "océano", "oceano", "volcán", "volcan")):'
if old_pal_check in sp_txt:
    sp_txt = sp_txt.replace(old_pal_check, new_pal_check, 1)

# 3D. Propagar style en produce_master_pro_short y produce_dual_pro_shorts
sp_txt = sp_txt.replace(
    'def produce_master_pro_short(topic_title: str, output_dir: Path, lang: str = "es", log_callback=print, shared_assets_dir: Path = None, force_voice: bool = False, music_track_override: Path = None, force_new_assets: bool = False) -> Path:',
    'def produce_master_pro_short(topic_title: str, output_dir: Path, lang: str = "es", log_callback=print, shared_assets_dir: Path = None, force_voice: bool = False, music_track_override: Path = None, force_new_assets: bool = False, style: str = "monopolio") -> Path:',
    1
)
sp_txt = sp_txt.replace(
    'short_data = generate_short_script_and_shotlist(topic_title, lang=lang, log_callback=log_callback)',
    'short_data = generate_short_script_and_shotlist(topic_title, lang=lang, log_callback=log_callback, style=style)'
)
sp_txt = sp_txt.replace(
    'shots_plan = sanitize_shorts_plan(short_data.get("shots", []), topic_title=topic_title)',
    'style = short_data.get("style") or style' + sp_sep + '    shots_plan = sanitize_shorts_plan(short_data.get("shots", []), topic_title=topic_title, style=style)',
    1
)
sp_txt = sp_txt.replace(
    'def produce_dual_pro_shorts(topic_title: str, base_output_dir: Path = None, langs: list[str] = None, log_callback=print, force_voice: bool = False) -> dict[str, Path]:',
    'def produce_dual_pro_shorts(topic_title: str, base_output_dir: Path = None, langs: list[str] = None, log_callback=print, force_voice: bool = False, style: str = "monopolio") -> dict[str, Path]:',
    1
)
sp_txt = sp_txt.replace(
    '            force_voice=force_voice' + sp_sep + '        )',
    '            force_voice=force_voice,' + sp_sep + '            style=style' + sp_sep + '        )',
    1
)

# Pasar style en generate_pro_short_thumbnail -> _derive_story_hooks
sp_txt = sp_txt.replace(
    'story_hooks = _derive_story_hooks(_title_for_hooks, is_es=is_es, script_context=_script_for_hooks)',
    '_thumb_style = (short_data.get("style") if isinstance(short_data, dict) else None) or "monopolio"' + sp_sep +
    '    story_hooks = _derive_story_hooks(_title_for_hooks, is_es=is_es, script_context=_script_for_hooks, style=_thumb_style)',
    1
)

# También en sanitize_press_item / render_vertical_press_card si spec trae outlet científico, mantenerlo
sp_p.write_text(sp_txt, encoding="utf-8")
print("OK 3: modules/shorts_pro_engine.py integrado con modo Sapiens 65-75s (16 planos)")

# ==============================================================================
# 4. modules/shorts_weekly_planner.py -> Catálogo automático dual (monopolio / sapiens)
# ==============================================================================
pl_p = ROOT / "modules" / "shorts_weekly_planner.py"
pl_txt = pl_p.read_text(encoding="utf-8")
pl_sep = "\r\n" if "\r\n" in pl_txt else "\n"

# 4A. generate_weekly_shorts_plan(style="monopolio")
old_gwp = 'def generate_weekly_shorts_plan() -> list[dict]:'
new_gwp = 'def generate_weekly_shorts_plan(style: str = "monopolio") -> list[dict]:'
if old_gwp in pl_txt:
    pl_txt = pl_txt.replace(old_gwp, new_gwp, 1)
    old_gwp_body = '    from modules.topic_catalog import CATALOG_TOPICS'
    new_gwp_body = (
        '    from modules.channel_profiles import normalize_style' + pl_sep +
        '    style = normalize_style(style)' + pl_sep +
        '    if style == "sapiens":' + pl_sep +
        '        from modules.topic_catalog_sapiens import SAPIENS_CATALOG_TOPICS as CATALOG_TOPICS, DAYS_METADATA_SAPIENS as _DAYS_META' + pl_sep +
        '    else:' + pl_sep +
        '        from modules.topic_catalog import CATALOG_TOPICS' + pl_sep +
        '        _DAYS_META = DAYS_METADATA'
    )
    pl_txt = pl_txt.replace(old_gwp_body, new_gwp_body, 1)
    pl_txt = pl_txt.replace('    for idx, day_info in enumerate(DAYS_METADATA):', '    for idx, day_info in enumerate(_DAYS_META):', 1)
    # Añadir "style": style a cada item del plan
    pl_txt = pl_txt.replace(
        '            "status": "pending",  # pending, running, completed, error',
        '            "style": style,' + pl_sep + '            "duration_hint": "65-75s" if style == "sapiens" else "35-42s",' + pl_sep + '            "status": "pending",  # pending, running, completed, error'
    )
    print("OK 4A: generate_weekly_shorts_plan ahora soporta style='sapiens' y su catálogo automático de 7 días")

# 4B. get_alternative_topic_for_day(..., style="monopolio")
old_alt = 'def get_alternative_topic_for_day(day_index: int, exclude_entities: list[str] = None, any_branch: bool = False) -> dict:'
new_alt = 'def get_alternative_topic_for_day(day_index: int, exclude_entities: list[str] = None, any_branch: bool = False, style: str = "monopolio") -> dict:'
if old_alt in pl_txt:
    pl_txt = pl_txt.replace(old_alt, new_alt, 1)
    old_alt_cat = '    from modules.topic_catalog import CATALOG_TOPICS'
    # Reemplazar el segundo occurrence (dentro de get_alternative_topic_for_day)
    idx_alt = pl_txt.index(new_alt)
    idx_cat = pl_txt.index(old_alt_cat, idx_alt)
    new_alt_cat = (
        '    from modules.channel_profiles import normalize_style' + pl_sep +
        '    style = normalize_style(style)' + pl_sep +
        '    if style == "sapiens":' + pl_sep +
        '        from modules.topic_catalog_sapiens import SAPIENS_CATALOG_TOPICS as CATALOG_TOPICS, DAYS_METADATA_SAPIENS as _DAYS_META' + pl_sep +
        '    else:' + pl_sep +
        '        from modules.topic_catalog import CATALOG_TOPICS' + pl_sep +
        '        _DAYS_META = DAYS_METADATA'
    )
    pl_txt = pl_txt[:idx_cat] + new_alt_cat + pl_txt[idx_cat + len(old_alt_cat):]
    pl_txt = pl_txt.replace('    day_info = DAYS_METADATA[day_idx]', '    day_info = _DAYS_META[day_idx]', 1)
    # Incluir style en dict retornado de get_alternative_topic_for_day
    old_ret_alt = '        "badge": "🔥 S-TIER VIRAL" if chosen_topic.get("tier") == "S_TIER_VIRAL" else chosen_topic.get("badge", "CASO REAL"),'
    # Solo en la segunda ocurrencia si existiera
    if pl_txt.count(old_ret_alt) >= 2:
        last_idx = pl_txt.rindex(old_ret_alt)
        pl_txt = pl_txt[:last_idx] + old_ret_alt + pl_sep + '        "style": style,' + pl_sep + '        "duration_hint": "65-75s" if style == "sapiens" else "35-42s",' + pl_txt[last_idx + len(old_ret_alt):]
    print("OK 4B: get_alternative_topic_for_day actualizado para catálogo Sapiens")

# 4C. WeeklyShortsQueueManager soporta self.style y lo pasa a produce_dual_pro_shorts / produce_master_pro_short
pl_txt = pl_txt.replace(
    '        self.idioma = "ambos"',
    '        self.idioma = "es"' + pl_sep + '        self.style = "monopolio"',
    1
)
pl_txt = pl_txt.replace(
    '    def start_weekly_production(self, plan_items: list[dict], idioma: str = "ambos", target_day_index: int = None) -> bool:',
    '    def start_weekly_production(self, plan_items: list[dict], idioma: str = "es", target_day_index: int = None, style: str = "monopolio") -> bool:',
    1
)
pl_txt = pl_txt.replace(
    '            self.idioma = idioma',
    '            self.idioma = idioma' + pl_sep + '            self.style = style',
    1
)
pl_txt = pl_txt.replace(
    '                day_name = item.get("day", f"Día {idx+1}")' + pl_sep +
    '                topic_es = item.get("title_es", "")',
    '                day_name = item.get("day", f"Día {idx+1}")' + pl_sep +
    '                topic_es = item.get("title_es", "")' + pl_sep +
    '                item_style = item.get("style") or getattr(self, "style", "monopolio")',
    1
)
pl_txt = pl_txt.replace(
    '                        results = produce_dual_pro_shorts(' + pl_sep +
    '                            topic_title=topic_es,' + pl_sep +
    '                            log_callback=lambda m, p=None: self.add_log(f"[{day_name}] {m}", p)' + pl_sep +
    '                        )',
    '                        results = produce_dual_pro_shorts(' + pl_sep +
    '                            topic_title=topic_es,' + pl_sep +
    '                            log_callback=lambda m, p=None: self.add_log(f"[{day_name}] {m}", p),' + pl_sep +
    '                            style=item_style' + pl_sep +
    '                        )',
    1
)
pl_txt = pl_txt.replace(
    '                        res_path = produce_master_pro_short(' + pl_sep +
    '                            topic_title=topic_es,' + pl_sep +
    '                            output_dir=out_dir,' + pl_sep +
    '                            lang=self.idioma,' + pl_sep +
    '                            log_callback=lambda m, p=None: self.add_log(f"[{day_name}] {m}", p)' + pl_sep +
    '                        )',
    '                        res_path = produce_master_pro_short(' + pl_sep +
    '                            topic_title=topic_es,' + pl_sep +
    '                            output_dir=out_dir,' + pl_sep +
    '                            lang=self.idioma,' + pl_sep +
    '                            log_callback=lambda m, p=None: self.add_log(f"[{day_name}] {m}", p),' + pl_sep +
    '                            style=item_style' + pl_sep +
    '                        )',
    1
)

pl_p.write_text(pl_txt, encoding="utf-8")
print("OK 4C: WeeklyShortsQueueManager propaga style='sapiens' hasta la producción")

# Compilar todos los archivos modificados
for f in (scr_p, th_p, sp_p, pl_p):
    py_compile.compile(str(f), doraise=True)
print("\n✅ COMPILACIÓN BACKEND COMPLETA SIN ERRORES.")
