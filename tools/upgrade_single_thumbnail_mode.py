"""Configura el sistema en modo 1 SOLA MINIATURA MAESTRA por video (Shorts y Documentales Largos)
y refuerza el prompt de Gemini para textos 100% específicos del caso (cero clichés genéricos).
"""
import py_compile
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")
THUMB_PY = ROOT / "modules" / "thumbnail.py"
SHORTS_PY = ROOT / "modules" / "shorts_pro_engine.py"

# ==============================================================================
# 1. ACTUALIZAR modules/thumbnail.py (Prompt ultra-específico + 1 sola miniatura 16:9)
# ==============================================================================
t_txt = THUMB_PY.read_text(encoding="utf-8")
t_sep = "\r\n" if "\r\n" in t_txt else "\n"

# 1A. Mejorar el prompt en _generate_ai_thumbnail_hooks y usar preferred_model="gemini-3.5-flash-lite"
old_prompt_rule = "6. CERO PALABRAS PENALIZADAS POR ANUNCIANTES"
new_prompt_rule = (
    "6. PROHIBIDO USAR CLICHÉS GENÉRICOS: Jamás escribas 'MONOPOLIO TOTAL', 'IMPERIO OCULTO', 'DUEÑOS DEL PAÍS', "
    "'SECRETO CORPORATIVO', 'LA VERDAD OCULTA', 'CASO REAL', 'PODER ABSOLUTO' ni 'ARCHIVO SECRETO'. "
    "OBLIGATORIO incluir en `var_a` el NOMBRE REAL de la marca/empresa/persona o la CIFRA/HECHO CONCRETO del video "
    "(ej: 'SAMSUNG' + '20% DE COREA', 'CROWDSTRIKE' + 'APAGÓN GLOBAL', 'DYSON' + '5.127 FRACASOS', "
    "'ONLYFANS' + '$500M SIN CARA', 'STELLANTIS' + 'EL SABOTAJE', 'BRUMADINHO' + 'TRAGEDIA MINERA')." + t_sep +
    "7. CERO PALABRAS PENALIZADAS POR ANUNCIANTES"
)
if old_prompt_rule in t_txt and "PROHIBIDO USAR CLICHÉS GENÉRICOS" not in t_txt:
    t_txt = t_txt.replace(old_prompt_rule, new_prompt_rule, 1)
    print("OK 1A: Regla anti-clichés añadida al prompt de miniaturas")

old_gem_call = 'resp = generate_gemini_content(contents=prompt, json_mode=True, temperature=0.45, timeout=35.0)'
new_gem_call = 'resp = generate_gemini_content(contents=prompt, json_mode=True, temperature=0.4, preferred_model="gemini-3.5-flash-lite", timeout=25.0)'
if old_gem_call in t_txt:
    t_txt = t_txt.replace(old_gem_call, new_gem_call, 1)
    print("OK 1B: preferred_model='gemini-3.5-flash-lite' activado para respuesta rápida")

# 1C. En generate_thumbnail_pack (Documentales Largos), generar SOLO 1 póster (A) y SOLO 1 miniatura (MINIATURA_A.jpg)
old_loop_169 = '    for tag in ("a", "b", "c"):'
new_loop_169 = '    for tag in ("a",):  # Modo 1 sola miniatura maestra por video'
if old_loop_169 in t_txt:
    t_txt = t_txt.replace(old_loop_169, new_loop_169, 1)
    print("OK 1C: Documentales largos ahora generan solo 1 póster Flux (A)")

old_variants_block = """    # 2. MINIATURA_B: Evidencia Forense / Mecanismo Revelado
    badge_b = hooks.get("badge_b") or hooks.get("forensic_callout") or ("EVIDENCIA FORENSE" if is_es else "FORENSIC EVIDENCE")
    out_b = create_thumbnail_variant(
        posters[1], hooks["var_b"], "B", output_dir / "MINIATURA_B.jpg",
        badge_text=badge_b, precomposed=True
    )

    # 3. MINIATURA_C: Escala Monumental / Impacto Financiero
    badge_c = hooks.get("badge_c") or f"{hooks.get('hud_metric', '$10B+')} · {hooks.get('hud_sub', 'IMPACTO')}"
    out_c = create_thumbnail_variant(
        posters[2], hooks["var_c"], "C", output_dir / "MINIATURA_C.jpg",
        badge_text=badge_c, precomposed=True
    )

    for raw_leftover in ("thumb_showdown.jpg", "thumb_tractor_supercar.jpg"):
        (output_dir / raw_leftover).unlink(missing_ok=True)
    if out_a and out_a.exists():
        shutil.copy2(out_a, output_dir / "thumb_base.jpg")

    return [out_a, out_b, out_c]""".replace("\n", t_sep)

new_variants_block = """    # Modo 1 sola miniatura maestra por documental (sin variantes B/C redundantes)
    for raw_leftover in ("thumb_showdown.jpg", "thumb_tractor_supercar.jpg", "MINIATURA_B.jpg", "MINIATURA_C.jpg"):
        (output_dir / raw_leftover).unlink(missing_ok=True)
    if out_a and out_a.exists():
        shutil.copy2(out_a, output_dir / "thumb_base.jpg")

    return [out_a]""".replace("\n", t_sep)

if old_variants_block in t_txt:
    t_txt = t_txt.replace(old_variants_block, new_variants_block, 1)
    print("OK 1D: generate_thumbnail_pack ahora produce 1 sola miniatura maestra (MINIATURA_A.jpg)")
else:
    print("WARN 1D: No se encontró bloque B/C en generate_thumbnail_pack")

THUMB_PY.write_text(t_txt, encoding="utf-8")

# ==============================================================================
# 2. ACTUALIZAR modules/shorts_pro_engine.py (1 solo póster + 1 sola miniatura MINIATURA_SHORT.jpg)
# ==============================================================================
s_txt = SHORTS_PY.read_text(encoding="utf-8")
s_sep = "\r\n" if "\r\n" in s_txt else "\n"

# 2A. En _acquire_three_distinct_poster_backgrounds, generar solo el póster A
old_short_poster_loop = '    for idx_v, (v_tag, p_txt) in enumerate([("a", prompts["prompt_a"]), ("b", prompts["prompt_b"]), ("c", prompts["prompt_c"])]):'
new_short_poster_loop = '    for idx_v, (v_tag, p_txt) in enumerate([("a", prompts["prompt_a"])]):  # Modo 1 sola miniatura maestra'
if old_short_poster_loop in s_txt:
    s_txt = s_txt.replace(old_short_poster_loop, new_short_poster_loop, 1)
    print("OK 2A: Shorts ahora generan solo 1 póster Flux (A)")
else:
    print("WARN 2A: Revisando patrón de loop de posters en shorts_pro_engine.py")

# 2B. En generate_pro_short_thumbnail, desempaquetar solo posters[0] y generar SOLO MINIATURA_SHORT.jpg
old_unpack = "    img_a, img_b, img_c = posters[0], posters[1], posters[2]"
new_unpack = "    img_a = posters[0]"
if old_unpack in s_txt:
    s_txt = s_txt.replace(old_unpack, new_unpack, 1)
    print("OK 2B: Desempaquetado de posters simplificado a img_a")

old_short_save_end = """    _finalize_and_save(canvas_a, output_thumb)
    _finalize_and_save(canvas_a, output_thumb.parent / "MINIATURA_A.jpg")

    # ═══════════════════════════════════════════════════════════════════════════
    # VARIANTE B: Póster Cinematográfico 2 (Macro / Evidencia Forense / Acción)""".replace("\n", s_sep)

marker_return = "    _finalize_and_save(canvas_c, output_thumb.parent / \"MINIATURA_C.jpg\")" + s_sep + s_sep + "    return output_thumb"

if old_short_save_end in s_txt and marker_return in s_txt:
    idx1 = s_txt.index(old_short_save_end)
    idx2 = s_txt.index(marker_return, idx1) + len(marker_return)
    new_short_save_end = """    _finalize_and_save(canvas_a, output_thumb)
    # Modo 1 sola miniatura maestra por Short (limpiar variantes redundantes si existieran)
    for extra_name in ("MINIATURA_A.jpg", "MINIATURA_B.jpg", "MINIATURA_C.jpg"):
        extra_p = output_thumb.parent / extra_name
        if extra_p.exists() and extra_p.resolve() != output_thumb.resolve():
            extra_p.unlink(missing_ok=True)

    return output_thumb""".replace("\n", s_sep)
    s_txt = s_txt[:idx1] + new_short_save_end + s_txt[idx2:]
    print("OK 2C: generate_pro_short_thumbnail ahora produce 1 sola miniatura maestra (MINIATURA_SHORT.jpg)")
else:
    print("WARN 2C: No se encontró bloque B/C en generate_pro_short_thumbnail")

SHORTS_PY.write_text(s_txt, encoding="utf-8")

py_compile.compile(str(THUMB_PY), doraise=True)
py_compile.compile(str(SHORTS_PY), doraise=True)
print("\n✅ COMPILACIÓN VERIFICADA SIN ERRORES: Modo 1 Miniatura Maestra activo en Shorts y Documentales.")
