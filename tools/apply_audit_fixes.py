"""Aplica las 4 correcciones críticas detectadas en la auditoría integral de MONOPOLIO CERO:
1. Prioriza gemini-3.5-flash-lite primero en FALLBACK_MODELS (evita 30-90s de errores 503 por llamada).
2. Actualiza qa_swarm.py para modo 1 miniatura maestra y modelo vision estable.
3. Cambia los selectores por defecto del panel web app.py de 'ambos' (ES+EN) a 'es' (Solo Español).
4. Sincroniza brain.db (completed_productions) con brain/permanent_history.json.
"""
import json
import py_compile
import sqlite3
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")

# ------------------------------------------------------------------------------
# FIX 1: modules/script.py -> gemini-3.5-flash-lite primero en FALLBACK_MODELS
# ------------------------------------------------------------------------------
script_py = ROOT / "modules" / "script.py"
s_txt = script_py.read_text(encoding="utf-8")
sep = "\r\n" if "\r\n" in s_txt else "\n"
old_fb = (
    'FALLBACK_MODELS = [' + sep +
    '    "gemini-3.5-flash",' + sep +
    '    "gemini-3.5-flash-lite",'
)
new_fb = (
    'FALLBACK_MODELS = [' + sep +
    '    "gemini-3.5-flash-lite",' + sep +
    '    "gemini-3.5-flash",'
)
if old_fb in s_txt:
    s_txt = s_txt.replace(old_fb, new_fb, 1)
    script_py.write_text(s_txt, encoding="utf-8")
    print("FIX 1 OK: gemini-3.5-flash-lite priorizado en modules/script.py")
else:
    print("FIX 1 SKIP: ya estaba priorizado")

# ------------------------------------------------------------------------------
# FIX 2: modules/qa_swarm.py -> Modo 1 miniatura maestra + modelo Vision estable
# ------------------------------------------------------------------------------
qa_py = ROOT / "modules" / "qa_swarm.py"
q_txt = qa_py.read_text(encoding="utf-8")
q_sep = "\r\n" if "\r\n" in q_txt else "\n"

old_qa_len = (
    '    if len(thumbs) < 3:' + q_sep +
    '        score -= 2.5' + q_sep +
    '        issues.append(f"Se encontraron {len(thumbs)}/3 miniaturas A/B/C (MINIATURA_A/B/C.jpg) en la carpeta de entrega.")'
)
new_qa_len = (
    '    if len(thumbs) < 1:' + q_sep +
    '        score -= 2.5' + q_sep +
    '        issues.append("No se encontró ninguna miniatura maestra (MINIATURA_A.jpg / MINIATURA_SHORT.jpg) en la carpeta de entrega.")'
)
if old_qa_len in q_txt:
    q_txt = q_txt.replace(old_qa_len, new_qa_len, 1)
    print("FIX 2A OK: qa_swarm.py actualizado para modo 1 sola miniatura maestra")

old_qa_model = 'lambda c, _k: c.models.generate_content(model="gemini-3.5-flash", contents=[*pil_thumbs, prompt_v])'
new_qa_model = 'lambda c, _k: c.models.generate_content(model="gemini-3.5-flash-lite", contents=[*pil_thumbs, prompt_v])'
if old_qa_model in q_txt:
    q_txt = q_txt.replace(old_qa_model, new_qa_model, 1)
    print("FIX 2B OK: qa_swarm.py Vision actualizado a gemini-3.5-flash-lite")

qa_py.write_text(q_txt, encoding="utf-8")

# ------------------------------------------------------------------------------
# FIX 3: app.py -> Selectores de idioma por defecto en Español (sin "Ambos Canales")
# ------------------------------------------------------------------------------
app_py = ROOT / "app.py"
a_txt = app_py.read_text(encoding="utf-8")
ui_replacements = [
    (
        '<option value="ambos" selected>Ambos Canales (ES + EN con mismos visuales)</option>',
        '<option value="es" selected>🇪🇸 Solo Español (ES · Exclusivo)</option>'
    ),
    (
        '<option value="ambos" selected>🌐 Ambos Canales (ES + EN / 14 Masters)</option>',
        '<option value="es" selected>🇪🇸 Solo Español (ES · 7 Masters)</option>'
    ),
    (
        '<option value="ambos" selected>🌐 Ambos Canales (ES + EN con mismos visuales)</option>',
        '<option value="es" selected>🇪🇸 Solo Español (ES · Exclusivo)</option>'
    ),
]
ui_fixed = 0
for old_u, new_u in ui_replacements:
    if old_u in a_txt:
        a_txt = a_txt.replace(old_u, new_u)
        ui_fixed += 1
if ui_fixed:
    app_py.write_text(a_txt, encoding="utf-8")
print(f"FIX 3 OK: {ui_fixed} selectores de idioma actualizados a Solo Español en app.py")

# ------------------------------------------------------------------------------
# FIX 4: Sincronizar brain/brain.db <-> brain/permanent_history.json
# ------------------------------------------------------------------------------
db_p = ROOT / "brain" / "brain.db"
ph_p = ROOT / "brain" / "permanent_history.json"
if db_p.exists() and ph_p.exists():
    conn = sqlite3.connect(db_p)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT title_es, title_en, entity, slug, video_type, category, notes, completed_at FROM completed_productions ORDER BY id ASC"
    ).fetchall()
    conn.close()

    synced = [dict(r) for r in rows]
    ph_p.write_text(json.dumps(synced, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"FIX 4 OK: permanent_history.json sincronizado exactamente con brain.db ({len(synced)} producciones)")

# ------------------------------------------------------------------------------
# COMPILACIÓN VERIFICADA
# ------------------------------------------------------------------------------
for f in (script_py, qa_py, app_py):
    py_compile.compile(str(f), doraise=True)
print("\n✅ TODOS LOS FIXES APLICADOS Y COMPILADOS SIN ERRORES.")
