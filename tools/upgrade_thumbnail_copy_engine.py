"""Actualización de raíz del motor de textos de miniaturas (Shorts 9:16 y Documentales 16:9).
1. Elimina todos los cortes ciegos por caracteres ([:18], [:22], [:26]) reemplazándolos por _smart_word_truncate().
2. Añade _generate_ai_thumbnail_hooks() con Gemini leyendo el título y guion real del video para crear
   textos 100% coherentes, con cifras reales y de alto CTR en variantes A, B y C.
3. Integra el motor tanto en modules/thumbnail.py (documentales largos) como en modules/shorts_pro_engine.py (Shorts).
"""
import py_compile
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")
THUMB_PY = ROOT / "modules" / "thumbnail.py"
SHORTS_PY = ROOT / "modules" / "shorts_pro_engine.py"

SMART_HELPERS_CODE = '''
_TRAILING_STOPWORDS = {
    "DE", "DEL", "LA", "EL", "LOS", "LAS", "EN", "CON", "POR", "PARA",
    "Y", "E", "O", "U", "A", "AL", "UN", "UNA", "UNOS", "UNAS", "QUE",
    "SU", "SUS", "MI", "TU", "SE", "LO", "LE", "LES", "SIN", "SOBRE",
    "OF", "THE", "AND", "OR", "IN", "ON", "AT", "TO", "FOR", "A", "AN",
    "WITH", "BY", "FROM", "THAT", "THIS", "YOUR", "ITS", "VS",
}

_AI_THUMB_HOOKS_CACHE: dict[str, dict] = {}


def _smart_word_truncate(text: str, max_chars: int = 20) -> str:
    """Trunca un texto respetando SIEMPRE límites completos de palabras (jamás corta una palabra a la mitad
    ni deja artículos/preposiciones huérfanas al final)."""
    if not text:
        return ""
    # Quitar emojis y símbolos sueltos que las fuentes BebasNeue/Montserrat no renderizan
    clean = re.sub(r"[\\U00010000-\\U0010ffff\\u2600-\\u27BF\\uFE0F]", "", str(text))
    clean = re.sub(r"\\s+", " ", clean).strip(" :;-–—|,.")
    if not clean:
        return ""
    if len(clean) <= max_chars:
        words = clean.split()
    else:
        words = []
        for w in clean.split():
            cand = " ".join(words + [w])
            if len(cand) <= max_chars:
                words.append(w)
            else:
                break
        if not words:
            # Si una sola palabra excede max_chars, la devolvemos completa (la fuente se auto-escala)
            words = [clean.split()[0]]

    # Quitar conectores/artículos huérfanos al final si hay más de 1 palabra
    while len(words) > 1 and words[-1].upper().strip("?!.,:;") in _TRAILING_STOPWORDS:
        words.pop()

    return " ".join(words).strip(" :;-–—|,.")


def _generate_ai_thumbnail_hooks(topic_title: str, script_context: str = "",
                                 is_es: bool = True, is_rivalry: bool = False) -> dict | None:
    """Usa Gemini como Copywriter de YouTube (estilo MagnatesMedia / Vox) para redactar los textos
    de las 3 variantes de miniatura (A, B, C) 100% alineados con el título y el guion real del video."""
    cache_key = f"{'es' if is_es else 'en'}|{topic_title.strip().lower()[:80]}|{len(script_context or '') > 40}"
    if cache_key in _AI_THUMB_HOOKS_CACHE:
        return dict(_AI_THUMB_HOOKS_CACHE[cache_key])

    try:
        from modules.script import generate_gemini_content, safe_json_loads
    except Exception:
        return None

    ctx_snippet = re.sub(r"\\s+", " ", str(script_context or "")).strip()[:1600]
    lang_label = "ESPAÑOL" if is_es else "ENGLISH"

    prompt = f"""Eres el Director Creativo de Miniaturas de YouTube de un canal de documentales de negocios, tecnología y poder corporativo (estilo MagnatesMedia / Vox / ColdFusion).

Redacta los textos EXACTOS para las 3 variantes de miniatura (A, B y C) en {lang_label} para este video:
- TÍTULO DEL VIDEO: "{topic_title}"
- CONTEXTO / GUION REAL DEL VIDEO: "{ctx_snippet if ctx_snippet else 'Usa hechos reales verificados del título.'}"

REGLAS CRÍTICAS DE ORO (CUMPLIR AL 100%):
1. COHERENCIA TOTAL: Cada palabra debe hablar DIRECTAMENTE de la historia real del video. Prohibido inventar cifras que no estén en el caso (no pongas "$10B+" si no es real).
2. CERO PALABRAS CORTADAS: Cada campo debe ser una frase completa, natural, gramaticalmente perfecta y de máximo impacto visual.
3. LONGITUD ESTRICTA (para que quepa en tipografía gigante 3D sin desbordarse):
   - Cada línea de `var_a`, `var_b`, `var_c`: EXACTAMENTE 2 líneas por variante. Cada línea entre 2 y 3 palabras, MÁXIMO 18 CARACTERES (incluyendo espacios).
   - `top_pill_a`, `badge_a`, `badge_b`, `badge_c`, `forensic_callout`: 2 a 3 palabras, MÁXIMO 22 CARACTERES.
   - `hud_metric`: UNA sola cifra o dato real clave del video (MÁXIMO 10 CARACTERES, ej: "$35.000M", "5.127", "8.5M PCS", "$500M", "20% PIB").
   - `hud_sub`: 2 palabras que expliquen esa cifra (MÁXIMO 18 CARACTERES, ej: "PÉRDIDAS REALES", "INTENTOS FALLIDOS").
   - `left_tag_a`, `right_tag_a`: MÁXIMO 14 CARACTERES (nombre de la marca/empresa y su rival o concepto clave).
4. CERO REPETICIÓN: La línea 1 y la línea 2 de una misma variante NUNCA deben repetir palabras. Tampoco repitas el texto del badge en las líneas grandes.
5. CERO EMOJIS y TODO EN MAYÚSCULAS.
6. CERO PALABRAS PENALIZADAS POR ANUNCIANTES (evita: ESTAFA, FRAUDE, MAFIA, CÁRTEL, VENENO, CRIMEN, MATÓ). Usa términos de alto CTR seguros: COLAPSO, ERROR, IMPERIO, SECRETO, TRAMPA, QUIEBRA, SABOTAJE, FRACASO, MILLONES, PROHIBIDO.

EJEMPLOS DE EXCELENCIA:
- Caso Apple Lisa / Newton:
  var_a: ["FRACASOS DE APPLE", "$35.000M PERDIDOS"]
  top_pill_a: "ARCHIVO DE APPLE"
  badge_a: "LISA Y NEWTON"
  var_b: ["COSTABA $10.000", "NADIE LO COMPRÓ"]
  forensic_callout: "ERROR HISTÓRICO"
  badge_b: "EL PEOR LANZAMIENTO"
  var_c: ["EL GRAN TROPIEZO", "ANTES DEL IPHONE"]
  hud_metric: "$10.000"
  hud_sub: "PRECIO DEL LISA"
  badge_c: "LECCIÓN MILLONARIA"

Devuelve ÚNICAMENTE un JSON válido con esta estructura exacta:
{{
  "top_pill_a": "ETIQUETA SUPERIOR A (max 22 chars)",
  "badge_a": "PASTILLA SOBRE TITULAR A (max 20 chars)",
  "var_a": ["LINEA 1 A (max 18 chars)", "LINEA 2 A (max 18 chars)"],
  "forensic_callout": "ETIQUETA SUPERIOR B (max 20 chars)",
  "badge_b": "PASTILLA SOBRE TITULAR B (max 20 chars)",
  "var_b": ["LINEA 1 B (max 18 chars)", "LINEA 2 B (max 18 chars)"],
  "hud_metric": "CIFRA REAL (max 10 chars)",
  "hud_sub": "QUE MIDE (max 18 chars)",
  "badge_c": "PASTILLA SOBRE TITULAR C (max 20 chars)",
  "var_c": ["LINEA 1 C (max 18 chars)", "LINEA 2 C (max 18 chars)"],
  "left_tag_a": "MARCA (max 14 chars)",
  "right_tag_a": "CONCEPTO/RIVAL (max 14 chars)"
}}"""

    try:
        resp = generate_gemini_content(contents=prompt, json_mode=True, temperature=0.45, timeout=35.0)
        raw_text = resp.text if hasattr(resp, "text") else str(resp)
        data = safe_json_loads(raw_text)
        if not isinstance(data, dict):
            return None

        def _clean_pair(pair, fb1, fb2):
            if not isinstance(pair, list) or len(pair) < 2:
                return [fb1, fb2]
            l1 = _smart_word_truncate(_sanitize_adsafe_punchline(str(pair[0]), is_es), 20) or fb1
            l2 = _smart_word_truncate(_sanitize_adsafe_punchline(str(pair[1]), is_es), 20) or fb2
            if l1.upper() == l2.upper():
                l2 = fb2
            return [l1.upper(), l2.upper()]

        left_t = _smart_word_truncate(_sanitize_adsafe_punchline(str(data.get("left_tag_a", "")), is_es), 15)
        right_t = _smart_word_truncate(_sanitize_adsafe_punchline(str(data.get("right_tag_a", "")), is_es), 15)
        top_a = _smart_word_truncate(_sanitize_adsafe_punchline(str(data.get("top_pill_a", "")), is_es), 24)
        badge_a = _smart_word_truncate(_sanitize_adsafe_punchline(str(data.get("badge_a", "")), is_es), 22)
        badge_b = _smart_word_truncate(_sanitize_adsafe_punchline(str(data.get("badge_b", "")), is_es), 22)
        badge_c = _smart_word_truncate(_sanitize_adsafe_punchline(str(data.get("badge_c", "")), is_es), 22)
        f_callout = _smart_word_truncate(_sanitize_adsafe_punchline(str(data.get("forensic_callout", "")), is_es), 22)
        hud_m = _smart_word_truncate(str(data.get("hud_metric", "")).upper(), 12)
        hud_s = _smart_word_truncate(_sanitize_adsafe_punchline(str(data.get("hud_sub", "")), is_es), 20)

        var_a = _clean_pair(data.get("var_a"), left_t or "CASO REAL", "LA VERDAD OCULTA" if is_es else "THE HIDDEN TRUTH")
        var_b = _clean_pair(data.get("var_b"), "EL DETALLE CLAVE" if is_es else "THE KEY DETAIL", "LO QUE OCULTARON" if is_es else "WHAT THEY HID")
        var_c = _clean_pair(data.get("var_c"), "EL IMPACTO REAL" if is_es else "THE REAL IMPACT", hud_m or ("HISTORIA REAL" if is_es else "REAL HISTORY"))

        result = {
            "is_rivalry": is_rivalry,
            "top_pill_a": top_a or badge_a or left_t or ("CASO ESPECIAL" if is_es else "SPECIAL CASE"),
            "var_a": var_a,
            "badge_a": badge_a or left_t or ("INVESTIGACIÓN" if is_es else "INVESTIGATION"),
            "var_b": var_b,
            "badge_b": badge_b or ("EVIDENCIA CLAVE" if is_es else "KEY EVIDENCE"),
            "var_c": var_c,
            "badge_c": badge_c or ("IMPACTO GLOBAL" if is_es else "GLOBAL IMPACT"),
            "left_tag_a": left_t or var_a[0][:14],
            "right_tag_a": right_t or ("EL MERCADO" if is_es else "THE MARKET"),
            "left_tag_b": left_t or badge_a,
            "right_tag_b": right_t,
            "left_tag_c": "EL ORIGEN" if is_es else "THE ORIGIN",
            "right_tag_c": "EL IMPERIO" if is_es else "THE EMPIRE",
            "forensic_callout": f_callout or ("DATO REVELADOR" if is_es else "KEY FINDING"),
            "hud_metric": hud_m or ("CASO REAL" if is_es else "REAL CASE"),
            "hud_sub": hud_s or ("IMPACTO REAL" if is_es else "REAL IMPACT"),
        }
        _AI_THUMB_HOOKS_CACHE[cache_key] = dict(result)
        return result
    except Exception as _e:
        print(f"[thumbnail-copy] Fallback local (Gemini no disponible): {_e}")
        return None
'''

# ==============================================================================
# 1. PARCHEAR modules/thumbnail.py
# ==============================================================================
txt = THUMB_PY.read_text(encoding="utf-8")

# 1A. Insertar _smart_word_truncate y _generate_ai_thumbnail_hooks antes de _extract_clean_brand_badge
anchor_helpers = "def _extract_clean_brand_badge("
if "def _smart_word_truncate(" not in txt:
    assert anchor_helpers in txt, "No se encontró _extract_clean_brand_badge en thumbnail.py"
    txt = txt.replace(anchor_helpers, SMART_HELPERS_CODE + "\n\n" + anchor_helpers, 1)
    print("OK 1A: Insertados _smart_word_truncate y _generate_ai_thumbnail_hooks en thumbnail.py")

# 1B. Actualizar firma de _derive_story_hooks para aceptar script_context y use_ai
old_sig = "def _derive_story_hooks(topic_title: str, custom_punchlines: dict = None, is_es: bool = True) -> dict:"
new_sig = "def _derive_story_hooks(topic_title: str, custom_punchlines: dict = None, is_es: bool = True, script_context: str = \"\", use_ai: bool = True) -> dict:"
if old_sig in txt:
    txt = txt.replace(old_sig, new_sig, 1)
    print("OK 1B: Firma de _derive_story_hooks actualizada")

# 1C. Reemplazar la rama else: de _derive_story_hooks (donde estaban los [:18], [:22], [:16], [:12])
old_else_start = "    else:\n        # Extracción dinámica inteligente con salvaguarda estricta anti-duplicados"
old_else_end = "        hud_sub = (cat_item.get(\"category\", \"IMPACTO GLOBAL\").upper()[:22])"

old_else_start_crlf = old_else_start.replace("\n", "\r\n")
sep = "\r\n" if old_else_start_crlf in txt else "\n"
s_mark = old_else_start.replace("\n", sep)
e_mark = old_else_end

if s_mark in txt and e_mark in txt:
    idx_s = txt.index(s_mark)
    idx_e = txt.index(e_mark, idx_s) + len(e_mark)
    new_else = f"""    else:
        # 1. Intentar Copywriting con Gemini usando el título y el guion real del video
        if use_ai:
            ai_ctx = script_context or f"{{cat_item.get('summary', '')}} {{cat_item.get('hook', '')}} {{cat_item.get('short_hook', '')}}"
            ai_hooks = _generate_ai_thumbnail_hooks(t_clean, script_context=ai_ctx, is_es=is_es, is_rivalry=is_rivalry)
            if ai_hooks:
                return ai_hooks

        # 2. Fallback local sin cortes de palabras (cero slicing duro)
        full_text = f"{{t_clean}} {{script_context[:500] if script_context else ''}} {{cat_item.get('summary', '')}} {{cat_item.get('hook', '')}}"
        m_money = re.search(r"(\\$\\s?\\d+[\\d\\.,]*\\s*(?:mil\\s+millones|millones|billones|B|M|K)?|\\d+[\\d\\.,]*\\s*(?:mil\\s+millones|millones\\s+de\\s+d[óo]lares)|\\d{{1,3}}(?:\\.\\d+)?%)", full_text, flags=re.IGNORECASE)
        if m_money:
            raw_m = m_money.group(1).strip().upper()
            raw_m = re.sub(r"MIL\\s+MILLONES.*", "B", raw_m)
            raw_m = re.sub(r"MILLONES.*", "M", raw_m)
            if not raw_m.startswith("$") and ("M" in raw_m or "B" in raw_m):
                raw_m = "$" + raw_m
            hud_metric = _smart_word_truncate(raw_m, 11)
        else:
            hud_metric = "CASO REAL" if is_es else "REAL CASE"

        ent_main = (cat_item.get("entity") or left_lbl or brand_candidate or "EL CASO").upper()
        ent_short = _smart_word_truncate(re.split(r"[\\(\\/\\-]", ent_main)[0].strip(), 18) or _smart_word_truncate(brand_candidate, 18)

        after_colon = t_clean.split(":", 1)[1].strip().upper() if ":" in t_clean else t_clean.upper()
        clean_words = [w for w in re.sub(r"[^A-ZÁÉÍÓÚÑ0-9\\$%\\s]", "", after_colon).split()
                       if w not in {{"EL", "LA", "LOS", "LAS", "DE", "DEL", "QUE", "COMO", "CÓMO", "POR", "PARA", "UNA", "UN", "EN", "CON", "SU", "SUS"}}]
        phrase_top = _smart_word_truncate(" ".join(clean_words[:4]), 20) if len(clean_words) >= 2 else ("LA VERDAD OCULTA" if is_es else "THE HIDDEN TRUTH")
        phrase_bot = _smart_word_truncate(" ".join(clean_words[3:7]), 20) if len(clean_words) >= 5 else ("EL GRAN SECRETO" if is_es else "THE BIG SECRET")

        if phrase_top.strip().upper() == ent_short.strip().upper():
            phrase_top = "EL SECRETO OCULTO" if is_es else "THE HIDDEN SECRET"

        if is_rivalry:
            l_clean = _smart_word_truncate(left_lbl, 10)
            r_clean = _smart_word_truncate(right_lbl, 10)
            var_a = [_smart_word_truncate(f"{{l_clean}} VS {{r_clean}}", 20), phrase_top]
            var_b = [phrase_bot, "DUELO TOTAL" if is_es else "TOTAL SHOWDOWN"]
            var_c = [_smart_word_truncate(f"GOLPE DE {{l_clean}}", 20), f"IMPACTO: {{hud_metric}}" if hud_metric != "CASO REAL" else ("HISTORIA REAL" if is_es else "REAL HISTORY")]
        else:
            var_a = [ent_short, phrase_top]
            var_b = [phrase_bot, "DATO REVELADOR" if is_es else "KEY FINDING"]
            var_c = [_smart_word_truncate(f"CASO {{ent_short}}", 20), f"CIFRA: {{hud_metric}}" if hud_metric not in ("CASO REAL", "REAL CASE") else ("IMPACTO GLOBAL" if is_es else "GLOBAL IMPACT")]

        left_tag_a = _smart_word_truncate(ent_short, 15)
        right_tag_a = _smart_word_truncate(cat_item.get("category", "EXPEDIENTE").split("&")[0].strip().upper(), 15)
        forensic_callout = _smart_word_truncate(phrase_top, 20) if len(phrase_top) >= 6 else ("PRUEBA CLAVE" if is_es else "KEY PROOF")
        hud_sub = _smart_word_truncate(cat_item.get("category", "IMPACTO GLOBAL").split("&")[0].strip().upper(), 20)""".replace("\n", sep)

    txt = txt[:idx_s] + new_else + txt[idx_e:]
    print("OK 1C: Rama else de _derive_story_hooks reemplazada con IA + _smart_word_truncate")
else:
    print("WARN 1C: No se encontró bloque else de _derive_story_hooks (¿ya parcheado?)")

# 1D. Evitar que create_thumbnail_variant corte badge_text por carácter y permitir mayor auto-escalado
old_badge_cut = "b_clean = str(badge_text).strip().upper()[:36]"
new_badge_cut = "b_clean = _smart_word_truncate(str(badge_text).strip().upper(), 30)"
if old_badge_cut in txt:
    txt = txt.replace(old_badge_cut, new_badge_cut, 1)
    print("OK 1D: badge_text en create_thumbnail_variant protegido con _smart_word_truncate")

old_font_floor = "base_size = max(116, int(base_size * (safe_max_w / float(widest))))"
new_font_floor = "base_size = max(88, int(base_size * (safe_max_w / float(widest))))"
if old_font_floor in txt:
    txt = txt.replace(old_font_floor, new_font_floor, 1)
    print("OK 1E: Auto-escalado de fuente en create_thumbnail_variant ampliado a min 88px")

# 1F. En generate_thumbnail_pack, leer guion/contexto real del documental si existe y pasarlo a _derive_story_hooks
old_hooks_call = "    hooks = _derive_story_hooks(topic_title, custom_punchlines, is_es=is_es)"
new_hooks_call = """    doc_script_ctx = ""
    try:
        import json as _json_doc
        for cand_root in [output_dir, output_dir.parent, work_dir]:
            if not cand_root:
                continue
            pkg = Path(cand_root) / "PAQUETE_DOCUMENTAL.json"
            if pkg.exists():
                pdata = _json_doc.loads(pkg.read_text(encoding="utf-8", errors="ignore"))
                doc_script_ctx = str(pdata.get("script_es" if is_es else "script_en") or pdata.get("summary") or "")[:1800]
                if doc_script_ctx:
                    break
            for gname in ("5_GUION_Y_DOCUMENTACION/guion_es.txt", "guion_es.txt", "script_es.txt"):
                gp = Path(cand_root) / gname
                if gp.exists():
                    doc_script_ctx = gp.read_text(encoding="utf-8", errors="ignore")[:1800]
                    break
            if doc_script_ctx:
                break
    except Exception:
        doc_script_ctx = ""
    hooks = _derive_story_hooks(topic_title, custom_punchlines, is_es=is_es, script_context=doc_script_ctx)""".replace("\n", sep)

if old_hooks_call in txt:
    txt = txt.replace(old_hooks_call, new_hooks_call, 1)
    print("OK 1F: generate_thumbnail_pack ahora pasa el guion real del documental a _derive_story_hooks")

THUMB_PY.write_text(txt, encoding="utf-8")

# ==============================================================================
# 2. PARCHEAR modules/shorts_pro_engine.py
# ==============================================================================
stxt = SHORTS_PY.read_text(encoding="utf-8")
ssep = "\r\n" if "\r\n" in stxt else "\n"

# 2A. Ampliar auto-escalado de _render_colossal_short_headline y proteger badge_text
old_sh_floor = "    if widest > max_w:" + ssep + "        base_size = max(104, int(base_size * (max_w / widest)))"
new_sh_floor = "    if widest > max_w:" + ssep + "        base_size = max(84, int(base_size * (max_w / widest)))"
if old_sh_floor in stxt:
    stxt = stxt.replace(old_sh_floor, new_sh_floor, 1)
    print("OK 2A: Auto-escalado de titular de Shorts ampliado a min 84px")

old_sh_badge = "        _draw_status_badge_glass(d, W // 2, pill_y, badge_text.strip().upper()[:32], accent_color=badge_accent)"
new_sh_badge = "        from modules.thumbnail import _smart_word_truncate" + ssep + "        _draw_status_badge_glass(d, W // 2, pill_y, _smart_word_truncate(badge_text.strip().upper(), 26), accent_color=badge_accent)"
if old_sh_badge in stxt:
    stxt = stxt.replace(old_sh_badge, new_sh_badge, 1)
    print("OK 2B: Badge de _render_colossal_short_headline protegido con _smart_word_truncate")

# 2C. Importar _smart_word_truncate en generate_pro_short_thumbnail y pasar script_context a _derive_story_hooks
old_imp = """    from modules.thumbnail import (
        _smart_crop_pil,
        _apply_dramatic_grade,
        _draw_magnates_badge_pill,
        _draw_vs_medallion,
        _derive_story_hooks,
    )""".replace("\n", ssep)

new_imp = """    from modules.thumbnail import (
        _smart_crop_pil,
        _apply_dramatic_grade,
        _draw_magnates_badge_pill,
        _draw_vs_medallion,
        _derive_story_hooks,
        _smart_word_truncate,
    )""".replace("\n", ssep)

if old_imp in stxt:
    stxt = stxt.replace(old_imp, new_imp, 1)
    print("OK 2C: Importado _smart_word_truncate en generate_pro_short_thumbnail")

old_derive_call = "    story_hooks = _derive_story_hooks(topic_title or hook_text, is_es=is_es)"
new_derive_call = """    _title_for_hooks = (short_data.get("title_es" if is_es else "title_en") if isinstance(short_data, dict) else "") or topic_title or hook_text
    _script_for_hooks = (short_data.get("script_es" if is_es else "script_en") if isinstance(short_data, dict) else "") or ""
    story_hooks = _derive_story_hooks(_title_for_hooks, is_es=is_es, script_context=_script_for_hooks)""".replace("\n", ssep)

if old_derive_call in stxt:
    stxt = stxt.replace(old_derive_call, new_derive_call, 1)
    print("OK 2D: generate_pro_short_thumbnail ahora pasa el título y guion real del Short a _derive_story_hooks")

# 2E. Eliminar TODOS los slicing ciegos en generate_pro_short_thumbnail ([:15], [:26], [:16], [:18])
replacements_shorts = [
    ("left_pill[:15]", "_smart_word_truncate(left_pill, 16)"),
    ("right_pill[:15]", "_smart_word_truncate(right_pill, 16)"),
    ("right_pill[:15].upper()", "_smart_word_truncate(right_pill, 16).upper()"),
    (
        'top_badge_txt = str(short_data.get("context_badge_es" if is_es else "context_badge_en") or left_pill or "INVESTIGACIÓN ESPECIAL").upper()' + ssep +
        '        bb_top = font_tag.getbbox(top_badge_txt[:26])' + ssep +
        '        tw = (bb_top[2] - bb_top[0]) + 80' + ssep +
        '        _draw_magnates_badge_pill(' + ssep +
        '            da, ((W - tw) // 2, top_pill_y), top_badge_txt[:26], font_tag,',
        'raw_top_badge = str(story_hooks.get("top_pill_a") or short_data.get("context_badge_es" if is_es else "context_badge_en") or left_pill or "CASO ESPECIAL").upper()' + ssep +
        '        top_badge_txt = _smart_word_truncate(raw_top_badge, 24)' + ssep +
        '        bb_top = font_tag.getbbox(top_badge_txt)' + ssep +
        '        tw = (bb_top[2] - bb_top[0]) + 80' + ssep +
        '        _draw_magnates_badge_pill(' + ssep +
        '            da, ((W - tw) // 2, top_pill_y), top_badge_txt, font_tag,'
    ),
    ("[left_pill[:16], hook_text[:18]]", "[_smart_word_truncate(left_pill, 18), _smart_word_truncate(hook_text, 19)]"),
    ('["LA PRUEBA OCULTA", hook_text[:18]]', '["LA PRUEBA OCULTA", _smart_word_truncate(hook_text, 19)]'),
    (
        'callout_txt = story_hooks.get("forensic_callout", "EVIDENCIA CLAVE")',
        'callout_txt = _smart_word_truncate(story_hooks.get("forensic_callout", "EVIDENCIA CLAVE"), 22)'
    ),
    (
        'top_c_txt = f"{metric_txt} · {sub_txt}"',
        'top_c_txt = _smart_word_truncate(f"{metric_txt} · {sub_txt}", 28)'
    ),
]

for old_s, new_s in replacements_shorts:
    if old_s in stxt:
        stxt = stxt.replace(old_s, new_s)
        print(f"OK 2E: Reemplazado '{old_s[:45]}...'")
    else:
        print(f"WARN 2E: No encontrado '{old_s[:45]}...'")

SHORTS_PY.write_text(stxt, encoding="utf-8")

# 3. Compilar ambos archivos
py_compile.compile(str(THUMB_PY), doraise=True)
py_compile.compile(str(SHORTS_PY), doraise=True)
print("\n✅ COMPILACIÓN VERIFICADA SIN ERRORES: modules/thumbnail.py y modules/shorts_pro_engine.py")
