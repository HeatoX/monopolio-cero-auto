"""Auditoría estática, estructural y de salud del proyecto MONOPOLIO CERO en una sola pasada."""
import ast
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")
sys.path.insert(0, str(ROOT))

PY_FILES = []
for base in [ROOT, ROOT / "modules", ROOT / "brain"]:
    if base.exists():
        for p in sorted(base.glob("*.py")):
            if not p.name.startswith(("test_", "debug_")):
                PY_FILES.append(p)

print(f"=== 1. SINTAXIS Y COMPILACIÓN ({len(PY_FILES)} archivos) ===")
syntax_errors = []
asts = {}
for p in PY_FILES:
    try:
        src = p.read_text(encoding="utf-8", errors="replace")
        asts[p] = (src, ast.parse(src, filename=str(p)))
    except SyntaxError as e:
        syntax_errors.append(f"{p.relative_to(ROOT)}:{e.lineno}: {e.msg}")
print(f"Errores de sintaxis: {len(syntax_errors)}")
for err in syntax_errors:
    print("  [ERROR]", err)

print("\n=== 2. CHECKS DE COMPATIBILIDAD Y BUGS REALES ===")
findings = []

for p, (src, tree) in asts.items():
    rel = str(p.relative_to(ROOT))
    lines = src.splitlines()

    # 2A. Desempaquetado de 3 valores desde generate_thumbnail_pack o _acquire_three_distinct_poster_backgrounds
    for idx, line in enumerate(lines, 1):
        if "generate_thumbnail_pack(" in line and re.search(r"^\s*\w+\s*,\s*\w+\s*,\s*\w+\s*=", line):
            findings.append(f"[BUG-UNPACK] {rel}:{idx} -> {line.strip()}")
        if "posters[1]" in line or "posters[2]" in line:
            findings.append(f"[BUG-INDEX] {rel}:{idx} -> {line.strip()}")
        # 2B. Referencias a MINIATURA_B / MINIATURA_C que puedan asumir que existen
        if ("MINIATURA_B" in line or "MINIATURA_C" in line) and "unlink" not in line and "glob" not in line and not line.strip().startswith("#"):
            findings.append(f"[REF-BC] {rel}:{idx} -> {line.strip()[:100]}")
        # 2C. Rutas hardcodeadas a otros proyectos o usuarios
        if "Banda Msuical" in line or "Banda Musical" in line:
            findings.append(f"[HARDCODE-EXT] {rel}:{idx} -> {line.strip()[:100]}")
        # 2D. Modelos Gemini viejos o caídos
        if re.search(r"gemini-(?:1\.5|2\.0-flash-exp|3\.5-flash[\"'])", line):
            findings.append(f"[MODEL-CHECK] {rel}:{idx} -> {line.strip()[:100]}")

    # 2E. Imports locales a modules.* o brain.* que no existen
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            if node.module.startswith(("modules.", "brain.")):
                mod_parts = node.module.split(".")
                mod_file = ROOT.joinpath(*mod_parts).with_suffix(".py")
                if not mod_file.exists():
                    findings.append(f"[BROKEN-IMPORT] {rel}:{node.lineno} -> from {node.module}")

    # 2F. Contar funciones duplicadas en el mismo archivo
    fn_names = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            fn_names.setdefault(node.name, []).append(node.lineno)
    for fn, lnos in fn_names.items():
        if len(lnos) > 1:
            findings.append(f"[DUP-FUNC] {rel}: '{fn}' definida {len(lnos)} veces en líneas {lnos}")

print(f"Total hallazgos estáticos: {len(findings)}")
for f in findings[:60]:
    print(" ", f)

print("\n=== 3. SALUD DE CEREBRO, CONFIG Y .ENV ===")
# .env
env_p = ROOT / ".env"
if env_p.exists():
    env_keys = {}
    for l in env_p.read_text(encoding="utf-8", errors="ignore").splitlines():
        l = l.strip()
        if l and not l.startswith("#") and "=" in l:
            k, v = l.split("=", 1)
            env_keys[k.strip()] = bool(v.strip().strip('"').strip("'"))
    print(".env claves configuradas:", {k: ("OK" if v else "VACÍA") for k, v in env_keys.items()})

# config.py
try:
    from modules import config
    print("ENABLE_ENGLISH:", getattr(config, "ENABLE_ENGLISH", "N/A"), "| ACTIVE_LANGS:", getattr(config, "ACTIVE_LANGS", "N/A"))
except Exception as e:
    print("Error importando config:", e)

# brain.db
db_p = ROOT / "brain" / "brain.db"
if db_p.exists():
    conn = sqlite3.connect(db_p)
    c = conn.cursor()
    tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    counts = {t: c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
    conn.close()
    print("brain.db tablas:", counts)

# permanent_history.json
ph_p = ROOT / "brain" / "permanent_history.json"
if ph_p.exists():
    ph = json.loads(ph_p.read_text(encoding="utf-8"))
    print(f"permanent_history.json: {len(ph)} registros")

print("\n=== 4. ARCHIVOS SUELTOS / BASURA EN RAÍZ Y MODULES ===")
root_py = [p.name for p in sorted(ROOT.glob("*.py"))]
bak_files = [str(p.relative_to(ROOT)) for p in ROOT.rglob("*.bak*")]
print(f"Scripts .py en raíz ({len(root_py)}):", root_py[:25])
print(f"Archivos .bak ({len(bak_files)}):", bak_files[:15])
