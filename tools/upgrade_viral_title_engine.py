"""Patcher para actualizar el motor de generación de títulos en Shorts Pro y Weekly Planner."""
import re
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")

# 1. Parchear modules/shorts_pro_engine.py
pro_engine_path = ROOT / "modules" / "shorts_pro_engine.py"
content_engine = pro_engine_path.read_text(encoding="utf-8")

old_formula = """      "Fórmula A (Estilo Larry Ellison): EL IMPERIO / LA JUGADA + MARCA O PERSONAJE FAMOSO + MECANISMO MILLONARIO (ej: 'El Imperio de Larry Ellison y sus Licencias 💸', 'Red Bull Gana $10.000M Sin Fabricar NADA 🤯', 'Por Qué Costco NO Sube su Hot Dog de $1.50 🌭') — PROHIBIDO usar palabras bloqueadas por YouTube como hackeo, robo, cártel, mafia, estafa, tráfico, armas, Corea del Norte o el emoji 💀.",
      "Fórmula B: PREGUNTA PROHIBIDA + EMOJI (ej: '¿Por Qué NADIE Puede Comprar un Rolex? 🚫', '¿Sabías Que TU Cerveza Tiene UN Solo Dueño? 🍺')",
      "Fórmula C: SECRETO/TRAMPA + CONSECUENCIA (ej: 'La Trampa de Tinder Que Te Cobra Sin Que Lo Sepas 💔', 'El Fraude de $65.000M Que Wall Street NO Vio Venir 💰')"""

new_formula = """      "Fórmula A (Impacto Directo Boeing/Xbox): CIFRA O HECHO DE CHOQUE + MARCA + VERBO ACTIVO (ej: '346 VIDAS Perdidas: El SECRETO de Boeing ✈️', 'Xbox Pagó $69.000M Para Destruir a PlayStation 🎮', 'Google Paga $20.000M al Año a Apple por Este Botón 📱').",
      "Fórmula B (La Revelación Prohibida): AFIRMACIÓN DIRECTA + SECRETO DESTAPADO (ej: 'La Empresa Suiza que Vendió a 120 Países a la CIA 🕵️', 'DuPont Ocultó este Químico en el 99% de los Humanos 🧪', 'Tus Gafas de $300 Cuestan $15 Fabricarlas 🕶️') — ESTRICTAMENTE PROHIBIDO iniciar con preguntas pasivas como '¿Por qué...?', '¿Cómo...?' o '¿Sabías que...?'.",
      "Fórmula C (La Trampa del Monopolio): ENTIDAD + VERBO DE PODER + IMPACTO EN EL ESPECTADOR (ej: 'El Algoritmo Secreto que Disparó Tu Alquiler 🏢', 'Costco Amenazó de Muerte por Subir su Hot Dog a $1.50 🌭', 'Red Bull Gana $10.000M Sin Fabricar NADA 🥤')." """

if old_formula in content_engine:
    content_engine = content_engine.replace(old_formula, new_formula, 1)
    pro_engine_path.write_text(content_engine, encoding="utf-8")
    print("SUCCESS: Patched modules/shorts_pro_engine.py with high-CTR formulas!")
else:
    print("WARNING: Target in shorts_pro_engine.py not found directly, checking CRLF...")
    old_crlf = old_formula.replace("\n", "\r\n")
    if old_crlf in content_engine:
        content_engine = content_engine.replace(old_crlf, new_formula.replace("\n", "\r\n"), 1)
        pro_engine_path.write_text(content_engine, encoding="utf-8")
        print("SUCCESS: Patched modules/shorts_pro_engine.py (CRLF)!")
    else:
        print("ERROR: Could not find old_formula in shorts_pro_engine.py")

# 2. Parchear modules/shorts_weekly_planner.py
planner_path = ROOT / "modules" / "shorts_weekly_planner.py"
content_planner = planner_path.read_text(encoding="utf-8")

old_planner_rule = """            ("ferrari", "¿Por Qué Tener Millones NO Alcanza Para Comprar un Ferrari? 🏎️"),"""
new_planner_rule = """            ("ferrari", "Ferrari Te Prohíbe Comprar sus Autos Aunque Tengas Millones 🏎️"),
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
            ("lego", "Lego: El Carpintero Que Superó 3 Incendios 🧱"),"""

if old_planner_rule in content_planner:
    content_planner = content_planner.replace(old_planner_rule, new_planner_rule, 1)
    planner_path.write_text(content_planner, encoding="utf-8")
    print("SUCCESS: Patched modules/shorts_weekly_planner.py with shock B2C titles!")
elif old_planner_rule.replace("\n", "\r\n") in content_planner:
    content_planner = content_planner.replace(old_planner_rule.replace("\n", "\r\n"), new_planner_rule.replace("\n", "\r\n"), 1)
    planner_path.write_text(content_planner, encoding="utf-8")
    print("SUCCESS: Patched modules/shorts_weekly_planner.py (CRLF)!")
else:
    print("WARNING: Target in shorts_weekly_planner.py not found.")

print("\nVerificando compilación:")
import py_compile
py_compile.compile(str(pro_engine_path), doraise=True)
py_compile.compile(str(planner_path), doraise=True)
print("ALL COMPILED CLEANLY!")
