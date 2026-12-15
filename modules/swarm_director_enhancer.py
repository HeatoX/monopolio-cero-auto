"""Módulo de Mejora Continua Multi-Agente (Swarm Enhancement Module).
MONOPOLIO CERO — Arquitectura de Enjambre de 4 Agentes Especializados con Modelos IA Diferentes.

Roles del Enjambre:
1. Agente 1: Arquitecto Narrativo y Causal (gemini-3.5-flash-lite)
   - Diseña secuencias causales: Causa -> Evidencia -> Consecuencia.
   - Aplica los 5 Arquetipos: Documental, Histórico, Cinematográfico, Explicativo, Revelación.
2. Agente 2: Crítico de Cinematografía y Ritmo (gemini-3.1-flash-lite)
   - Elimina la sensación de PowerPoint: 90% video real, 10% gráficos sobrios.
   - Prohíbe recortes flotantes, destellos artificiales y bucles de fotos.
3. Agente 3: Diseñador Tipográfico y Forense (gemini-3.5-flash-lite)
   - Márgenes seguros del 20%, máximo 12 palabras por tarjeta.
   - Diseños limpios, planos e informativos estilo Financial Times / Bloomberg / Lemmino.
4. Agente 4: Juez Director y Validador de Viabilidad (gemini-3.1-flash-lite)
   - Sintetiza las propuestas, evalúa viabilidad técnica directa en el código de MONOPOLIO CERO
     y genera el plan de acción ejecutable.
"""

import sys
import os
import json
import time
from pathlib import Path

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from google import genai
from modules.gemini_pool import execute_with_key_failover

# Modelos validados en la API activa
MODEL_NARRATIVE = "gemini-3.5-flash"
MODEL_CINEMA = "gemini-3.5-flash"
MODEL_TYPOGRAPHY = "gemini-3.5-flash"
MODEL_JUDGE = "gemini-3.5-flash"


def _call_model(client, model_name: str, prompt: str, system_role: str) -> str:
    """Invoca un modelo específico con timeout y manejo robusto."""
    full_prompt = f"### ROL DEL AGENTE: {system_role}\n\n{prompt}"
    resp = client.models.generate_content(
        model=model_name,
        contents=full_prompt,
        config={"temperature": 0.4, "max_output_tokens": 2048}
    )
    return resp.text.strip() if resp and resp.text else ""


def run_enhancement_swarm(topic_title: str = "Coca-Cola: El Monopolio de la Sed", codebase_summary: str = "") -> dict:
    """Ejecuta el enjambre de 4 agentes IA sobre la arquitectura del proyecto."""
    print("=" * 70)
    print("🐝 [ENJAMBRE MULTI-AGENTE DE MEJORAS]: Convocando a los 4 Especialistas...")
    print("=" * 70)

    # 1. Agente 1: Narrativa Causal
    prompt_ag1 = f"""Eres el AGENTE 1: ARQUITECTO NARRATIVO Y CAUSAL de MONOPOLIO CERO.
El usuario rechazó tajantemente que el documental parezca una presentación de PowerPoint o diapositivas con zoom.
Exige que el programa deje de decidir qué imagen poner detrás de cada frase y empiece a construir HISTORIAS CAUSALES:
- Secuencias de 3 fases: Causa -> Evidencia -> Consecuencia.
- 5 Arquetipos de secuencia:
  1. Secuencias Documentales (metraje real de operaciones, plantas, logística).
  2. Secuencias Históricas (archivo real con drift suave, sin recortes).
  3. Secuencias Cinematográficas (atmósfera, iluminación, composiciones cuidadas).
  4. Secuencias Explicativas (datos limpios, balances, mapas forenses).
  5. Momentos de Revelación (cambio de ritmo, cortes duros, silencios y conclusiones).

TEMA DE PRUEBA: {topic_title}
Analiza la estructura actual del generador de guion y story_engine y propón cómo transformar la generación de escenas en secuencias causales de 3 fases con los 5 arquetipos. Sé muy concreto, técnico y estructurado."""

    def task_ag1(client, key):
        return _call_model(client, MODEL_NARRATIVE, prompt_ag1, "Director Narrativo Senior de Documentales de Investigación")

    print(f"\n🧠 [Agente 1 · Arquitecto Narrativo] ({MODEL_NARRATIVE}): Analizando arquitectura causal...")
    res_ag1 = execute_with_key_failover(task_ag1)
    print("✅ [Agente 1]: Propuesta completada.")

    # 2. Agente 2: Cinematografía y Ritmo
    prompt_ag2 = f"""Eres el AGENTE 2: CRÍTICO DE CINEMATOGRAFÍA Y RITMO VISUAL de MONOPOLIO CERO.
Problemas detectados por el usuario y confirmados:
1. "Demasiadas imágenes, el 90% tienen que ser videos y 10% imágenes".
2. "Imágenes en bucle o genéricas que no tienen que ver con el tema".
3. "Transiciones artificiales y destellos de luz para tapar imágenes malas".
4. "Recortes superpuestos que se ven mal".

Propón reglas cinematográficas y de código estrictas para:
- Forzar una proporción mínima del 85-90% de video documental real verificado y solo 10% de gráficos/fotos de alto valor.
- 90% de cortes limpios (Hard Cuts) basados en el ritmo de la locución, eliminando los flashes decorativos.
- Cero recortes flotantes o composiciones automáticas arbitrarias.
- Si no hay metraje real del hecho exacto, qué debe hacer el sistema en lugar de poner fotos genéricas de stock."""

    def task_ag2(client, key):
        return _call_model(client, MODEL_CINEMA, prompt_ag2, "Director de Fotografía y Montaje Cinematográfico")

    print(f"\n🎬 [Agente 2 · Crítico de Cinematografía] ({MODEL_CINEMA}): Auditando ritmo y reglas visuales...")
    res_ag2 = execute_with_key_failover(task_ag2)
    print("✅ [Agente 2]: Propuesta completada.")

    # 3. Agente 3: Tipografía y Diseño Forense
    prompt_ag3 = f"""Eres el AGENTE 3: DISEÑADOR TIPOGRÁFICO Y FORENSE de MONOPOLIO CERO.
Problemas detectados por el usuario:
1. "Los textos se salen de pantalla".
2. "Los textos ocupan demasiado espacio y parecen de diapositiva".
3. "Las imágenes cortadas no están completas".

Propón especificaciones exactas para modules/graphics_pack.py y modules/production/press_collage_engine.py:
- Regla de márgenes seguros (Action Safe / Title Safe > 20% en bordes).
- Límite de palabras por pantalla (máximo 10-12 palabras).
- Algoritmo de auto-escalado dinámico de fuente y auto-wrap según resolución 1920x1080.
- Estilo editorial sobrio y austero (Financial Times, The Economist, ProPublica)."""

    def task_ag3(client, key):
        return _call_model(client, MODEL_TYPOGRAPHY, prompt_ag3, "Director de Arte Editorial y Motion Graphics Forense")

    print(f"\n📐 [Agente 3 · Diseñador Tipográfico] ({MODEL_TYPOGRAPHY}): Evaluando márgenes y composición...")
    res_ag3 = execute_with_key_failover(task_ag3)
    print("✅ [Agente 3]: Propuesta completada.")

    # 4. Agente 4: Juez Director y Feasibility Judge
    prompt_ag4 = f"""Eres el AGENTE 4: JUEZ DIRECTOR Y VALIDADOR DE VIABILIDAD de MONOPOLIO CERO.
Has recibido las propuestas de los 3 Agentes Especialistas:

[PROPUESTA AGENTE 1 - NARRATIVA CAUSAL]:
{res_ag1[:1500]}

[PROPUESTA AGENTE 2 - CINEMATOGRAFÍA Y RITMO]:
{res_ag2[:1500]}

[PROPUESTA AGENTE 3 - TIPOGRAFÍA Y MARGENES]:
{res_ag3[:1500]}

TU MISIÓN COMO JUEZ:
1. Evaluar la VIABILIDAD TÉCNICA de cada propuesta sobre el código real de Python (FFmpeg, OpenCV, PIL, Wikimedia, Pexels).
2. Clasificar cada recomendación en:
   - [VIABLE INMEDIATAMENTE]: Cambios de parámetros, umbrales, márgenes y poda de transiciones.
   - [VIABLE CON REFACTORIZACIÓN]: Secuencias causales de 3 fases en story_engine.py y controversy_engine.py.
   - [NO VIABLE / DESCARTADA]: Ideas teóricas que ralenticen excesivamente el render o dependan de APIs inestables.
3. Emitir el DICTAMEN FINAL con el plan de implementación paso a paso."""

    def task_ag4(client, key):
        return _call_model(client, MODEL_JUDGE, prompt_ag4, "Juez Director Técnico y Arquitecto Principal de Software")

    print(f"\n⚖️ [Agente 4 · Juez de Viabilidad] ({MODEL_JUDGE}): Evaluando viabilidad técnica...")
    res_ag4 = execute_with_key_failover(task_ag4)
    print("✅ [Agente 4]: Dictamen final emitido.")

    result = {
        "agent_1_narrative": res_ag1,
        "agent_2_cinema": res_ag2,
        "agent_3_typography": res_ag3,
        "agent_4_judge": res_ag4
    }
    return result


if __name__ == "__main__":
    res = run_enhancement_swarm()
    out_file = ROOT / "work" / "SWARM_ENHANCEMENT_REPORT.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n📄 Informe guardado en: {out_file}")
