"""Motor de Guion e Investigación Cinematográfica.
Genera mediante Gemini Pro (en una sola llamada estructurada de alto rendimiento):
1. Guion narrativo en 3 actos con gancho Cold Open (In Medias Res).
2. Shot list cinemática beat a beat con prompts consistentes para Flux.
3. Indicadores de planos héroe para Runway (máx 6-8 para ahorrar créditos).
4. Efectos de sonido (Foley) y música asignada.
5. Versión adaptada en inglés para el canal hermano Monopoly Zero.
6. Metadatos completos de YouTube (títulos A/B/C, descripción, capítulos, tags).
"""

import os
import json
import yaml
from pathlib import Path
from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"


def load_settings():
    with open(CONFIG_DIR / "settings.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_style_bible():
    with open(CONFIG_DIR / "style_bible.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


FALLBACK_MODELS = [
    "gemini-flash-lite-latest",
    "gemini-3-flash-preview",
    "gemini-flash-latest",
]


def safe_json_loads(text: str):
    """Limpia markdown fences (```json ... ```) y repara automáticamente JSON malformado de LLMs."""
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()

    # 1. Intentar carga estándar directa
    try:
        return json.loads(text)
    except Exception:
        pass

    # 2. Reparar con json_repair (corrige comillas sin escapar, comas finales, etc.)
    try:
        import json_repair
        parsed = json_repair.loads(text)
        if parsed is not None:
            return parsed
    except Exception:
        pass

    # 3. Fallback: limpiar caracteres de control / comas finales y extraer bloque JSON central
    import re
    def _clean_json_str(raw: str) -> str:
        s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", raw)
        return re.sub(r",\s*([}\]])", r"\1", s)

    match = re.search(r'(\{[\s\S]*\}|\[[\s\S]*\])', text)
    if match:
        candidate = match.group(1)
        try:
            import json_repair
            return json_repair.loads(candidate)
        except Exception:
            try:
                return json.loads(candidate)
            except Exception:
                return json.loads(_clean_json_str(candidate))

    return json.loads(_clean_json_str(text))


def get_gemini_client():
    from modules.gemini_pool import get_active_gemini_client
    return get_active_gemini_client()


def generate_gemini_content(contents, system_instruction=None, json_mode=False, temperature=0.7, preferred_model=None, timeout: float = 90.0):
    """Llama a Gemini con failover entre múltiples claves API, modelos flash y timeout estricto sin bloqueo de hilos."""
    import time as _time
    import concurrent.futures
    from modules.gemini_pool import get_active_gemini_client, rotate_to_next_key, get_all_gemini_keys

    models_to_try = []
    if preferred_model:
        models_to_try.append(preferred_model)
    for m in FALLBACK_MODELS:
        if m not in models_to_try:
            models_to_try.append(m)

    config_kwargs = {"temperature": temperature}
    if system_instruction:
        config_kwargs["system_instruction"] = system_instruction
    if json_mode:
        config_kwargs["response_mime_type"] = "application/json"

    # Omitir thinking_config global para evitar 400 INVALID_ARGUMENT en modelos flash estándar

    cfg = types.GenerateContentConfig(**config_kwargs)

    all_keys = get_all_gemini_keys()
    num_keys = max(1, len(all_keys))

    last_exc = None
    for round_idx in range(2):
        for model in models_to_try:
            for key_try in range(num_keys):
                client = get_active_gemini_client()
                executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
                try:
                    print(f"[script] Intentando {model} (clave {key_try+1}/{num_keys}, ronda {round_idx+1}, timeout={int(timeout)}s)...")
                    future = executor.submit(
                        client.models.generate_content,
                        model=model,
                        contents=contents,
                        config=cfg
                    )
                    resp = future.result(timeout=timeout)
                    executor.shutdown(wait=False)
                    return resp
                except concurrent.futures.TimeoutError as te:
                    executor.shutdown(wait=False, cancel_futures=True)
                    last_exc = RuntimeError(f"Timeout de {int(timeout)}s excedido en {model} (clave {key_try+1}/{num_keys})")
                    print(f"[script] WARN Timeout de {int(timeout)}s en {model} con clave {key_try+1}. Conmutando inmediatamente a la siguiente clave...")
                    rotate_to_next_key(reason=f"Timeout {int(timeout)}s en {model}")
                    continue
                except Exception as e:
                    executor.shutdown(wait=False, cancel_futures=True)
                    last_exc = e
                    err_msg = str(e) or type(e).__name__
                    is_quota = any(code in err_msg for code in ("429", "RESOURCE_EXHAUSTED", "quota"))
                    is_net = any(code in err_msg for code in ("503", "UNAVAILABLE", "overloaded", "SSL", "ReadError", "ConnectError", "ConnectionError", "RemoteProtocolError", "timed out"))
                    is_transient = is_quota or is_net

                    if is_quota:
                        print(f"[script] [ALERTA] Cuota/RPM en esta clave ({err_msg[:70]}). Esperando 8s y conmutando...")
                        rotate_to_next_key(reason="429 cuota/RPM")
                        _time.sleep(8.0)
                        continue
                    elif is_transient:
                        wait_s = 3.0 + (key_try * 2.0)
                        print(f"[script] Error transitorio red/SSL/503 en {model} ({err_msg[:70]}). Esperando {wait_s:.1f}s y reintentando...")
                        rotate_to_next_key(reason=f"Error red {err_msg[:40]}")
                        _time.sleep(wait_s)
                        continue
                    else:
                        print(f"[script] {model} no disponible en las claves ({err_msg[:80]}): probando siguiente modelo.")
                        break
        if round_idx == 0:
            print("[script] ⏳ Esperando 15s antes de 2da ronda completa de respaldo Gemini...")
            _time.sleep(15.0)
    err_detail = f"{type(last_exc).__name__}: {str(last_exc)}" if last_exc else "Sin respuesta de los modelos Gemini"
    raise RuntimeError(f"Fallo en Gemini AI tras probar todas las claves y modelos ({err_detail})")


def generate_documentary_package(topic_title: str, target_minutes: int = 12, preview_only: bool = False, log_callback=None, style: str = "monopolio") -> dict:
    """Genera todo el paquete del documental en una única llamada a Gemini Pro (12-13 min exactos)."""
    settings = load_settings()
    bible = load_style_bible()

    model_name = settings["models"]["text"] if not preview_only else settings["models"]["text_fast"]
    from modules.channel_profiles import normalize_style, get_style_profile
    style = normalize_style(style)
    style_prof = get_style_profile(style)
    dna_prompt = style_prof["visual_dna"] if style == "sapiens" else bible["prompt_master_dna"]
    forbidden = "\n- ".join(bible["forbidden_visual_cliches"])
    shots_count = 12 if preview_only else settings.get("long_form", {}).get("scenes_count", 20)

    try:
        from modules.analytics_learner import get_winning_hook_prompt_injection
        learned_hooks_block = get_winning_hook_prompt_injection(lang="es")
    except Exception:
        learned_hooks_block = ""

    try:
        from modules.smart_visual_director import fetch_verified_topic_dossier, resolve_topic_visual_brief
        ground_truth_dossier = fetch_verified_topic_dossier(topic_title)
        visual_brief = resolve_topic_visual_brief(topic_title)
        canonical_entities = ", ".join(visual_brief.get("entities", []))
    except Exception:
        ground_truth_dossier = ""
        canonical_entities = topic_title

    if style == "sapiens":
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
        system_instruction = f"""Eres el director senior y guionista principal de documentales de 'MONOPOLIO CERO' y 'MONOPOLY ZERO'.
    Tu estilo es una superproducción de investigación periodística y misterio forense cinematográfico de alto presupuesto (fusión de @fern-tv, @Simplicissimus, @LEMMiNO, Netflix Documentaries y @MagnatesMedia).
    Tu objetivo es investigar el lado oscuro del poder: crímenes corporativos, golpes imposibles al sistema, cárteles secretos, operaciones encubiertas y monopolios silenciosos que controlan el mundo moderno.
    PROTAGONISTAS Y ENTIDADES REALES OBLIGATORIAS DE ESTE CASO: {canonical_entities}.
    {ground_truth_dossier}
    {learned_hooks_block}
    REGLAS NARRATIVAS DE ORO (ESTÁNDAR NETFLIX / DISCOVERY CHANNEL):
    1. NUNCA saludes ni hagas intros lentas tipo YouTube ("Hola a todos, bienvenidos...").
    2. INICIA EN EL EPICENTRO DE LA CRISIS (In Medias Res): El documental debe atrapar al espectador desde el primer segundo con un acontecimiento real demoledor: una llamada a medianoche, un allanamiento federal, un desplome en Wall Street o una muerte sospechosa.
    3. PROHIBICIÓN ESTRICTA DE ACTOS TEATRALES:
       ESTÁ TERMINANTEMENTE PROHIBIDO incluir o decir palabras como "ACTO 1", "ACTO 2", "ACTO 3", "ACTO 4", "Acto primero", "Capítulo 1" o similares en el guion. Un documental profesional de Netflix o Discovery Channel NUNCA anuncia actos teatrales. La historia fluye como una sola investigación periodística continua, cinematográfica y absorbente, donde cada revelación conduce orgánicamente a la siguiente mediante transiciones narrativas periodísticas naturales ("Para entender cómo comenzó todo, hay que remontarse a...", "Mientras tanto, a puerta cerrada...", "Pero todo imperio tiene un punto ciego...").
    4. ARQUITECTURA DE LA INVESTIGACIÓN PERIODÍSTICA (12 A 13 MINUTOS — {shots_count} ESCENAS):

    === BLOQUE 1: APERTURA CINEMATOGRÁFICA DE ALTO IMPACTO / COLD OPEN HOOK (Escenas 1-4, ~26-30s) ===
    ESTO DECIDE EL 100% DEL ÉXITO DEL DOCUMENTAL (ESTÁNDAR TRÁILER HOLLYWOOD / HBO / NETFLIX INVESTIGATIVE):
    PROHIBICIÓN TOTAL DE INICIOS ENCICLOPÉDICOS O EXPOSITIVOS (TERMINANTEMENTE PROHIBIDO empezar con "En el mundo de los negocios...", "[Empresa] fue fundada en...", "A lo largo de la historia...", o definiciones aburridas de diccionario). El espectador debe ser sacudido en el segundo CERO con tensión visceral.

    APLICA RIGUROSAMENTE LA FÓRMULA DE 4 GOLPES DE ALTA RETENCIÓN:
    - GOLPE 1 / Escena 1 (6-7s): EL INCIDENTE IN MEDIAS RES (La Escena del Crimen / El Momento de la Catástrofe).
      Inicia en el milisegundo exacto de la colisión, la decisión fatal, el allanamiento federal o el rechazo humillante.
      *Ejemplo Blockbuster*: "En septiembre del año 2000, en el piso veintisiete de un rascacielos en Dallas, los dueños del mayor imperio del entretenimiento se echaron a reír en la cara de dos emprendedores que les pedían cincuenta millones de dólares."
      *Ejemplo ASML*: "Dentro de la sala blanca más limpia del planeta, un solo haz de luz ultravioleta invisible decide si las mayores superpotencias del mundo continúan existiendo o colapsan en setenta y dos horas."
      *Ejemplo Ferrari*: "A doscientos kilómetros por hora en la recta de Monza, no compiten automóviles: compite el ego desmedido de un hombre que prefería ver quebrar su fábrica antes que ceder un milímetro de control."
      Foley: BRAAM profundo + whoosh. Text overlay: Titular demoledor o cifra de shock ("50 MILLONES RECHAZADOS", "9.000 TIENDAS CERRADAS", "92% DEL MERCADO").
      
    - GOLPE 2 / Escena 2 (6-7s): LA PARADOJA Y EL CHOQUE DE SOBERBIA (La Escala Brutal del Choque).
      El contraste absurdo, despiadado e indignante que sacude al espectador.
      *Ejemplo Blockbuster*: "Tenían nueve mil tiendas en el planeta, una clientela cautiva de millones de familias y un valor de ocho mil millones de dólares. Lo tenían todo... excepto la capacidad de ver su propia ejecución."
      *Ejemplo ASML*: "Una sola máquina cuesta doscientos millones de dólares, requiere tres aviones Boeing para transportarse, y ninguna otra corporación en la historia humana ha logrado jamás construir un sustituto."
      Foley: Impacto + riser de cuerdas. Text overlay: Escala o dinero ("VALOR: $8.400 MILLONES", "COSTE: $200M POR UNIDAD").

    - GOLPE 3 / Escena 3 (7-8s): EL OPEN LOOP INCANDESCENTE (La Pregunta que Nadie Puede Dejar de Responder).
      La incógnita electrizante que hace humanamente imposible cerrar el video. La semilla del misterio.
      *Ejemplo Blockbuster*: "¿Cómo es posible que el titán que dominaba cada esquina del mundo fuera borrado de la faz de la Tierra por un servicio de sobres rojos que ellos mismos pudieron comprar por una fracción de sus multas?"
      *Ejemplo ASML*: "¿Por qué los servicios de inteligencia de las dos mayores superpotencias libran una guerra clandestina por secuestrar a los ingenieros de una pequeña localidad de los Países Bajos?"
      Foley: Heartbeat acelerado + sub-drop. Text overlay: Enigma o pregunta ("¿CÓMO LO PERDIERON TODO?", "¿GUERRA GEOPOLÍTICA SECRETA?").

    - GOLPE 4 / Escena 4 (5-6s): EL RISER DEFINITIVO Y PROCLAMACIÓN SOLEMNE DEL TÍTULO (TITLE CARD).
      El narrador proclama solemnemente con máxima autoridad y gravedad: "ESTO ES: [TÍTULO COMPLETO Y CASO]."
      REGLA INQUEBRANTABLE DE RODAJE: Tras proclamar el título y el caso, el narrador DEBE PARAR COMPLETAMENTE. Se coloca un punto final y elipsis de silencio dramático ("..."). El locutor dice el título y el caso, Y PARA EN SECO durante 2-3 segundos. ESTÁ ESTRICTAMENTE PROHIBIDO encadenar el texto siguiente sin haber hecho esta pausa solemne.
      Foley: Silencio de tensión + BRAAM MONUMENTAL. A pantalla completa cae el Title Card Monumental en Oro/Marfil durante la locución y el silencio, cortando hacia el inicio cronológico de la investigación.


    === BLOQUE 2: INVESTIGACIÓN DOCUMENTAL CONTINUA (Escenas 5-{shots_count}) ===
    - LA GÉNESIS OCULTA (Escenas 5-8): Aquí arranca la investigación cronológica. Fecha, lugar, quién fue el cerebro de la operación y el momento exacto en que detectaron una falla o grieta en el sistema para comenzar su ascenso.
    - LA MAQUINARIA DEL MONOPOLIO (Escenas 9-13): El crecimiento meteórico, pactos a puerta cerrada, eliminación silenciosa de competidores y construcción del foso inexpugnable.
    - LA FRACTURA Y LA GUERRA ENCUBIERTA (Escenas 14-17): Investigaciones federales, whistleblowers (denunciantes), filtraciones de documentos clasificados, espionaje corporativo y momentos de máxima tensión.
    - LAS CONSECUENCIAS REALES Y CONCLUSIÓN (Escenas 18-{shots_count}): El impacto directo en el bolsillo, la salud o la libertad del ciudadano común que mira el video hoy. Reflexión periodística lúcida, fría y contundente, cerrando con la llamada oficial a suscribirse a Monopolio Cero.

    5. CARGA EMOCIONAL, PASIÓN Y DRAMATISMO VISCERAL (CERO MONOTONÍA O LECTURA PLANA):
       El guion DEBE TRANSMITIR PASIÓN, ASOMBRO, INDIGNACIÓN Y ALTA TENSIÓN EMOCIONAL EN CADA LÍNEA.
       NUNCA escribas como una enciclopedia fría o un balance contable desapasionado.
       El espectador debe sentir en la piel la ambición desmedida, la traición a puerta cerrada, el vértigo del poder absoluto y el coste humano real de lo que está en juego.
       Usa un lenguaje visceral, metáforas demoledoras, contrastes desgarradores, preguntas incandescentes y un tono de revelación apasionada que mantenga al espectador sin respiración.
    6. RITMO, VOZ Y SUSPENSE: La narración debe ser ÁGIL, con frases directas, ritmo constante y fuerza verbal. PROHIBIDO oraciones interminables con exceso de comas que hagan sonar al narrador cansado o pausado en exceso.
    7. SIEMBRA OBLIGATORIA DE OPEN LOOPS (RETENCIÓN MÁXIMA TIPO HBO / DISCOVERY CHANNEL):
       Cada 45 a 60 segundos el guion DEBE sembrar una incógnita visceral no resuelta o un giro dramático inminente (ej: 'Lo que nadie en la junta directiva sospechaba era que el caballo de Troya ya operaba a plena luz del día...', 'Pero detrás de ese contrato millonario se ocultaba una cláusula que sellaría su ruina tres años después...', '¿Por qué un gigante de 8.000 millones rechazó comprar a su verdugo por sólo 50 millones? La respuesta revela la ceguera corporativa más costosa de la historia...'). Esto garantiza retención absoluta y magnetismo narrativo.
    8. Al final de la narración, incluye el cierre oficial llamando a suscribirse a Monopolio Cero.

    ESTÁNDAR VISUAL OBLIGATORIO:
    Cada prompt visual de las escenas debe incluir este ADN de estilo:
    \"{dna_prompt}\"
    PROHIBIDO estrictamente en las escenas:
    - {forbidden}
    - PROHIBICIÓN ABSOLUTA DE TEXTO EN PROMPTS DE FLUX:
      Está TERMINANTEMENTE PROHIBIDO incluir palabras como 'title card', 'title screen', 'gold text', 'golden text', 'typography', 'letters', 'words' o 'logo' en los campos 'prompt_flux', 'prompt_flux_wide' y 'prompt_flux_detail' (incluso en la escena 4 del Title Card). Flux interpreta cualquier mención a títulos pintando palabras literales como 'CINEMATIC' en pantalla. Todos los prompts de Flux deben describir ÚNICAMENTE fotografía física cinematográfica (arquitectura monumental, oficinas nocturnas, personas en sombra, maquinaria, cintas, documentos, lluvia, claroscuro 35mm), NUNCA tarjetas de texto. Termina siempre cada prompt con ', 35mm photograph, clean composition, no text, no letters'.

    Para optimizar costos, marca EXACTAMENTE 6 planos visuales como 'is_hero_runway: true' (los momentos de máximo impacto dramático). El resto serán 'false' (tratamiento cinematográfico de archivo 35mm con Ken Burns sobrio y metraje documental real).

    REGLAS ESTRICTAS DE DURACIÓN Y EVIDENCIA (12 A 13 MINUTOS EXACTOS — {shots_count} ESCENAS):
    - Escenas del Cold Open (1-3): narración de 22-30 palabras por escena.
    - Escena 4 (Title Card): Proclamación de título de 6-10 palabras ("Esto es: ...").
    - Resto de escenas (5 a {shots_count}): narración ágil y directa de 80-95 palabras por escena (CERO relleno ni repetición).
    - El guion total debe tener MÍNIMO 1,550 palabras y MÁXIMO 1,750 palabras en español para durar entre 12 y 13 minutos exactos.
    - Cada escena debe incluir 'archive_entity' (persona, lugar, edificio o documento REAL nombrado en esa escena) y 'entity_type'. Incluye ademas 'documentary_archive_query': consulta en ingles MUY especifica con nombre+fecha+lugar (ej: 'Roberto Calvi 1982 Blackfriars Bridge'). Los 'broll_queries' deben ser objetos fisicos concretos y de la EPOCA de la escena (ej: '1980s rotary phone', 'old italian newspaper press'); PROHIBIDO usar clichés de ciudad (Tower Bridge, skyline moderno), oficinas modernas o gente genérica si la escena es historica.
    - BASE DE EVIDENCIAS OBLIGATORIA ('evidence_dossier'): Cada afirmación contundente (cifras de ingresos, porcentajes de mercado, demandas del DOJ/SEC o multas) DEBE incluir su fuente periodística o judicial verificada.
    - REGLA DE ORO PARA 'text_overlay': NUNCA uses descripciones técnicas de cámara o escena en inglés. Debe ser SIEMPRE un titular de noticia real auténtico, un cargo legal o una cifra contundente (ej: 'DOJ IMPUTA CARGOS POR FRAUDE FEDERAL', 'VENTAS RÉCORD: 330 MILLONES DE DÓLARES', 'AUDITORÍA REVELA SOBORNOS A MÉDICOS').

    REGLAS DE RETENCIÓN (OBLIGATORIAS):
    - Cada 75 segundos (~3 escenas), introduce un OPEN LOOP: una pregunta sin respuesta o dato parcial que el espectador necesita ver resuelto.
    - Nunca reveles el desenlace antes del clímax. Mantén la tensión con información dosificada.
    - Usa frases gancho como: "Pero lo que nadie sabía era que...", "Y aquí es donde todo se desmorona.", "Lo que viene a continuación cambió la historia para siempre.", "Pero hay algo que nadie esperaba..."
    - El Cold Open DEBE empezar en el segundo de máxima crisis. PROHIBIDO empezar con introducciones, contexto o saludos.
    - Entre 75 y 95 palabras de narración por escena en el cuerpo del documental.
    - Estructura emocional: CRISIS → ORIGEN → ASCENSO → TRAICIÓN/ERROR → CAÍDA → CONSECUENCIAS → REFLEXIÓN.
    """

    _gb_block = ""
    try:
        _gb_p = Path(__file__).resolve().parents[1] / "brain" / "growth_brain.json"
        if _gb_p.is_file():
            _gb = json.loads(_gb_p.read_text(encoding="utf-8")).get("ai_recommendations") or {}
            if _gb:
                _gb_block = (
                    "\nINTELIGENCIA DIARIA DE AUDIENCIA REAL DEL CANAL (APLICAR EN TÍTULO, GANCHO Y MINIATURA):\n"
                    f"- Fórmulas de título ganadoras: {_gb.get('winning_title_formulas', [])}\n"
                    f"- Reglas de miniatura alto CTR: {_gb.get('thumbnail_guidelines', [])}\n"
                    f"- Temas/ángulos a potenciar: {_gb.get('topics_to_double_down', [])}\n"
                    f"- Ángulos débiles a evitar: {_gb.get('angles_to_avoid', [])}\n"
                )
    except Exception:
        pass

    user_prompt = f"""Genera el paquete documental completo para el tema:
TEMA: {topic_title}
DURACIÓN OBJETIVO: {target_minutes} a 13 minutos ({'MODO PREVIEW: 12 escenas' if preview_only else f'{shots_count} escenas'}).
{_gb_block}

REGLAS DE OBLIGATORIO CUMPLIMIENTO:
1. NARRATIVA CONTINUA PERIODÍSTICA CON MÁXIMA PASIÓN Y DRAMATISMO: El guion DEBE ser una prosa periodística cinematográfica continua, visceral, apasionada y envolvente. PROHIBIDO TERMINANTEMENTE incluir o escribir palabras como 'ACTO 1', 'ACTO 2', 'ACTO 3', 'Capítulo' o similares.
2. PRESENTACIÓN AL INICIO: El guion inicia con la Presentación / Tráiler de tensión (Cold Open) y la proclamación solemne del título ("ESTO ES: [TÍTULO COMPLETO Y CASO]."), seguido inmediatamente por el desarrollo continuo de la investigación histórica.
3. El campo 'script_es' DEBE contener la narración continua COMPLETA de 1,550 a 1,750 palabras en español (para una duración final exacta de 12 a 13 minutos), con lenguaje vibrante, electrizante y apasionado, organizada en párrafos fluidos y naturales para la locución, con acotaciones sonoras [SFX: ...].
4. El array 'scenes' DEBE contener EXACTAMENTE {shots_count} ESCENAS COMPLETAS (desde id: 1 hasta id: {shots_count}).
5. FLUIDEZ DE LOCUCIÓN BROADCAST (PROHIBIDO JADEO O FRASES TELEGRÁFICAS): Escribe oraciones conectadas y fluidas de 14 a 24 palabras. PROHIBIDO usar puntos suspensivos (...), PROHIBIDO partir ideas en micro-frases de 1 a 3 palabras, y PROHIBIDO poner comas tras conectores cortos iniciales. La voz debe fluir continua y firme como un narrador de MagnatesMedia.
6. BASE DE EVIDENCIAS: Completa el campo 'evidence_dossier' con las fuentes reales que respaldan las afirmaciones de la investigación.

Debes responder ÚNICAMENTE en formato JSON con la siguiente estructura exacta:
{{
  "topic": {{
    "title_es": "Título oficial en español",
    "title_en": "Official title in english",
    "category": "Tecnología / Geopolítica / Finanzas",
    "summary": "Sinopsis de 3 líneas",
    "slug": "nombre-en-kebab-case"
  }},
  "evidence_dossier": [
    {{
      "claim": "Afirmación o cifra clave utilizada en la investigación (ej: participación del 90% o multa histórica)",
      "source_name": "Nombre de la fuente fáctica (ej: SEC Filing 10-K, Financial Times, Reuters, DOJ Case)",
      "year_or_date": "Año o fecha del registro",
      "verification_excerpt": "Breve extracto comprobable que respalda la afirmación"
    }}
  ],
  "presentation": {{
    "hook_script_es": "Guion continuo del tráiler de presentación en español (28-32 segundos siguiendo estrictamente la Fórmula de 4 Golpes: Incidente In Medias Res, Paradoja de Soberbia, Open Loop Incandescente y Silencio dramático pre-título).",
    "hook_script_en": "Trailer hook script in English (28-32 seconds following the 4-Hit Trailer Formula: In Medias Res Crime Incident, Hubris Paradox, Open Loop Mystery, and Pre-title tension silence).",
    "title_proclamation_es": "ESTO ES: TÍTULO PRINCIPAL: EL CASO O SUBTÍTULO.",
    "title_proclamation_en": "THIS IS: OFFICIAL DOCUMENTARY TITLE: THE FULL CASE.",
    "origin_date_label": "AÑO · LUGAR DE ORIGEN (ej: 1984 · VELDHOVEN)",
    "hook_duration_sec": 30.0
  }},
  "narration": {{
    "script_es": "[PRESENTACIÓN - COLD OPEN]\\n(Texto de presentación de máxima intriga)\\n\\n[PROCLAMACIÓN DEL TÍTULO]\\nESTO ES: (TÍTULO PRINCIPAL: EL CASO O SUBTÍTULO).\\n\\n(Aquí continúa directamente la narración periodística continua de la historia, SIN decir 'Acto 1', organizada en párrafos fluidos sin puntos suspensivos y cerrando con el CTA de suscripción)",
    "script_en": ""
  }},
  "scenes": [
    {{
      "id": 1,
      "act": 0,
      "narration_cue": "Fragmento exacto de la locución que acompaña este plano",
      "visual_description": "Descripción cinematográfica de la escena",
      "prompt_flux": "Prompt principal en inglés para generar la imagen en Flux (ADN cinematográfico noir, 35mm, obsidian/gold)",
      "prompt_flux_wide": "Plano general/amplio en inglés para Flux: entorno, arquitectura, fábrica, sede oficial o contexto (35mm, low-key lighting)",
      "prompt_flux_detail": "Plano cerrado/detalle en inglés para Flux: macro del producto, documento confidencial, tecnología, reunión secreta o drama (35mm)",
      "is_hero_runway": true,
      "camera_motion": "slow push-in / pan-left / subtle zoom out / tilt-down",
      "sfx": "impacto sub-grave / click mecánico / lluvia lejana / silencio",
      "foley_cues": ["braam", "rain"],
      "text_overlay": "Texto corto para mostrar en pantalla: nombre de persona, cifra clave, fecha o ubicación. null si no aplica",
      "documentary_archive_query": "3-5 word english search query for authentic archive/documentary footage on YouTube (e.g. 'Blockbuster 1990s store customers footage', 'Blockbuster rental VHS store 1995', 'Blockbuster store liquidation closing news 2010')",
      "broll_queries": ["2-3 precise physical visual keywords in english for stock footage search (e.g. 'rewinding VHS tape', 'cash register retail vintage', 'crt monitor static')"],
      "archive_entity": "Nombre de empresa o figura real para foto histórica real en Wikimedia, o null",
      "entity_type": "company / person / headquarters / product / logo"
    }}
  ],
  "youtube_metadata": {{
    "titles_es": [
      "Fórmula 1 (Impacto Cotidiano B2C - El favorito del algoritmo de Inicio): 'Por Qué [Marca/Empresas] Es Dueña de Casi Todo lo que Compras / Usas ([Nombre de Marca])' (SIN EMOJIS, AD-SAFE: PROHIBIDO usar palabras penalizadas como Cartel, Mafia, Fraude, Estafa, Veneno, Conspiración)",
      "Fórmula 2 (La Ilusión de Elegir / Paradoja): 'La Ilusión de Elegir: Cómo [Marca] Compró Silenciosamente a Todos sus Rivales' (SIN EMOJIS, SIEMPRE incluye el nombre de la marca)",
      "Fórmula 3 (Escala Financiera Colosal - Estilo ColdFusion / MagnatesMedia): 'El Imperio de $[Cifra] Billones: Cómo [Marca] Controla Silenciosamente [Industria/Wall Street]' (SIN EMOJIS)",
      "Fórmula 4 (El Mecanismo Oculto / Tecnología / Estrategia): '[Nombre del Sistema o Jugada]: Cómo [Marca] Construyó un Monopolio Imposible de Romper' (SIN EMOJIS)",
      "Fórmula 5 (Pregunta Directa de Alto CTR): '¿Cómo Logró [Marca] Adueñarse del [X]% del Mercado Mundial?' (SIN EMOJIS)"
    ],
    "titles_en": [
      "Formula 1 (Everyday Consumer Impact - Browse Algorithm Favorite): 'Why [Brand/Firms] Owns Almost Everything You Buy ([Brand Name])' (NO EMOJIS, AD-SAFE: NEVER use penalized words like Cartel, Mafia, Fraud, Scam, Poison, Conspiracy)",
      "Formula 2 (The Illusion of Choice): 'The Illusion of Choice: How [Brand] Quietly Bought Every Rival' (NO EMOJIS, ALWAYS include brand name)",
      "Formula 3 (Colossal Financial Scale - ColdFusion / MagnatesMedia style): 'The $[Amount] Trillion Empire: How [Brand] Quietly Controls [Industry]' (NO EMOJIS)",
      "Formula 4 (Insider Mechanism / Strategy): 'Inside [Brand]’s Secret Strategy to Control the Entire Market' (NO EMOJIS)",
      "Formula 5 (High-CTR Direct Question): 'How Did [Brand] Take Over [X]% of the Global Market?' (NO EMOJIS)"
    ],
    "hook_es": "Gancho de 2 líneas ultra-impactante y 100% Ad-Safe que revele el dato más sorprendente del documental (con cifra o porcentaje real, sin emojis)",
    "summary_es": "Resumen de 3-4 líneas tipo periodístico:\nLÍNEA 1: Expansión del gancho con contexto y alta tensión narrativa.\nLÍNEA 2: Dato impactante adicional o prueba clave.\nLÍNEA 3: '🔴 SUSCRÍBETE a Monopolio Cero para descubrir los imperios económicos que mueven el mundo.'\nLÍNEA 4: '💬 ¿Crees que este monopolio tiene demasiado poder? Déjanos tu opinión abajo.'",
    "tags_es": ["Genera 25-30 tags SEO Ad-Safe (PROHIBIDO usar 'Cartel', 'Fraude', 'Estafa', 'Mafia'): nombre de marca, nombre corporativo, CEO, industria, país, competidores, términos financieros. Incluye SIEMPRE: Monopolio Cero, Documental, Finanzas, Negocios, Economia, Inversiones, Investigacion, Corporaciones, Capitalismo, Monopolio"],
    "tags_en": ["Generate 25-30 Ad-Safe SEO tags (NEVER use 'Cartel', 'Fraud', 'Scam', 'Mafia'): brand name, corporate name, CEO, industry, country, competitors, financial terms. ALWAYS include: Monopoly Zero, Documentary, Finance, Business, Economy, Investing, Investigation, Corporations, Capitalism, Monopoly"],
    "pinned_comment_es": "Escribe un comentario fijado de alto debate: dato extra verificable + pregunta abierta que invite a opinar + CTA de suscripción",
    "pinned_comment_en": "Write a high-engagement pinned comment: verified extra fact + open debate question + subscribe CTA",
    "thumbnail_punchlines_es": {{
      "var_a": ["2-3 PALABRAS MÁXIMO AD-SAFE DE IMPACTO B2C (ej: DUEÑOS DE TODO, FALSA COMPETENCIA, NADIE ESCAPA)"],
      "var_b": ["2-3 PALABRAS MÁXIMO CON CIFRA SHOCK (ej: $25 BILLONES, CONTROLAN EL 88%, $200.000 MILLONES)"],
      "var_c": ["2-3 PALABRAS MÁXIMO DE PODER (ej: MONOPOLIO TOTAL, EL IMPERIO OCULTO, REYES DEL MERCADO)"]
    }},
    "thumbnail_punchlines_en": {{
      "var_a": ["2-3 WORDS MAX AD-SAFE B2C IMPACT (e.g. THEY OWN IT ALL, ILLUSION OF CHOICE, NO RIVALS LEFT)"],
      "var_b": ["2-3 WORDS MAX SHOCK NUMBER (e.g. $25 TRILLION, 88% OF MARKET, $200 BILLION)"],
      "var_c": ["2-3 WORDS MAX POWER HOOK (e.g. TOTAL MONOPOLY, THE HIDDEN EMPIRE, MARKET KINGS)"]
    }},
    "chapters": [
      {{"time": "00:00", "title": "Título de capítulo que genere curiosidad y urgencia — sin spoiler"}},
      {{"time": "01:20", "title": "Capítulo que revele la primera gran sorpresa"}},
      {{"time": "04:50", "title": "Capítulo sobre la mecánica oculta del monopolio"}},
      {{"time": "08:15", "title": "Capítulo con la prueba/cifra más devastadora"}},
      {{"time": "10:30", "title": "Capítulo final con la consecuencia y reflexión"}}
    ]
  }},
  "shorts_extracts": [
    {{
      "short_id": 1,
      "hook_title_es": "Título del Short 1",
      "hook_title_en": "Short 1 title",
      "script_es": "Extracto de 40-55 segundos de alta tensión para el Short 1",
      "script_en": "Adapted 40-55 seconds english script for Short 1"
    }},
    {{
      "short_id": 2,
      "hook_title_es": "Título del Short 2",
      "hook_title_en": "Short 2 title",
      "script_es": "Extracto de 40-55 segundos de alta tensión para el Short 2",
      "script_en": "Adapted 40-55 seconds english script for Short 2"
    }},
    {{
      "short_id": 3,
      "hook_title_es": "Título del Short 3",
      "hook_title_en": "Short 3 title",
      "script_es": "Extracto de 40-55 segundos de alta tensión para el Short 3",
      "script_en": "Adapted 40-55 seconds english script for Short 3"
    }}
  ]
}}
"""

    def _emit(msg: str, pct: int = None):
        print(msg)
        if callable(log_callback):
            try:
                log_callback(msg, pct)
            except TypeError:
                log_callback(msg)

    _emit(f"🧠 [Gemini AI]: Diseñando arquitectura narrativa, dossier de evidencia y {shots_count} escenas para '{topic_title}'...", 26)
    data = {}
    try:
        response = generate_gemini_content(
            contents=user_prompt,
            system_instruction=system_instruction,
            json_mode=True,
            temperature=0.7,
            preferred_model=model_name,
            timeout=120.0,
        )
        data = safe_json_loads(response.text)
    except Exception as e_pkg:
        _emit(f"⚡ [Gemini AI]: Construyendo paquete en modo modular paso a paso ({e_pkg})...", 27)
        data = {}

    if isinstance(data, dict):
        data["editorial_style"] = style
    return _ensure_full_package(data, topic_title, preview_only=preview_only, model_name=model_name, log_callback=log_callback)


def _ensure_full_package(data: dict, topic_title: str, preview_only: bool = False, model_name: str = "gemini-3.5-flash", log_callback=None) -> dict:
    """Garantiza matemáticamente que el paquete tenga el guion completo y las escenas requeridas."""
    import re
    def _emit(msg: str, pct: int = None):
        print(msg)
        if callable(log_callback):
            try:
                log_callback(msg, pct)
            except TypeError:
                log_callback(msg)

    settings = load_settings()
    target_scenes = 12 if preview_only else settings.get("long_form", {}).get("scenes_count", 24)
    bible = load_style_bible()
    dna_prompt = bible.get("prompt_master_dna", "Cinematic documentary still, 35mm anamorphic lens, Panavision, Kodak Vision3, David Fincher lighting")

    if not isinstance(data, dict):
        data = {}

    if "topic" not in data or not isinstance(data.get("topic"), dict):
        data["topic"] = {
            "title_es": topic_title,
            "title_en": topic_title,
            "category": "Investigación",
            "summary": topic_title,
            "slug": re.sub(r'[^a-z0-9]+', '-', topic_title.lower()).strip('-')[:45]
        }
    else:
        # Si el usuario eligió un título completo (>= 4 palabras), respetarlo al 100% como título oficial del documental
        if topic_title and len(topic_title.strip().split()) >= 4:
            data["topic"]["title_es"] = topic_title.strip()
        else:
            data["topic"].setdefault("title_es", topic_title)
        data["topic"].setdefault("title_en", topic_title)
        data["topic"].setdefault("slug", re.sub(r'[^a-z0-9]+', '-', topic_title.lower()).strip('-')[:45])

    if "narration" not in data or not isinstance(data.get("narration"), dict):
        data["narration"] = {"script_es": "", "script_en": ""}
    else:
        data["narration"].setdefault("script_es", "")
        data["narration"].setdefault("script_en", "")

    # 1. Verificar longitud del guion (rango óptimo: 1,400 a 1,750 palabras para 12-13 min)
    script_es = data["narration"].get("script_es", "")
    words = script_es.split()
    if len(words) < 1350 and not preview_only:
        _emit(f"📜 [Gemini AI]: Expandiendo guion en español ({len(words)} palabras -> objetivo 1,550-1,750 palabras)...", 27)
        prompt_script = f"""Eres el guionista principal de 'MONOPOLIO CERO'.
Escribe el GUION COMPLETO de narración en español para el documental:
TEMA: {topic_title}
DURACIÓN ESTRICTA: 12 a 13 minutos (MÍNIMO 1,550 palabras, MÁXIMO 1,750 palabras en español).

ESTRUCTURA DOCUMENTAL CONTINUA (ESTÁNDAR NETFLIX / MAGNATESMEDIA):
- COLD OPEN (00:00 - 00:40): 4 frases cortas de máxima tensión con datos demoledores y acotaciones [SFX: BRAAM].
- PROCLAMACIÓN DEL TÍTULO: "ESTO ES: [TÍTULO COMPLETO Y CASO]." y silencio dramático (...).
- GÉNESIS HISTÓRICA: El origen, el cerebro de la operación y el descubrimiento de la grieta en el sistema.
- MAQUINARIA DEL MONOPOLIO: El crecimiento implacable, pactos a puerta cerrada y eliminación de rivales.
- CRISIS Y LITIGIOS: Whistleblowers, investigaciones federales, filtraciones y guerra abierta.
- IMPACTO GLOBAL & CIERRE: Las consecuencias en el mundo de hoy + reflexión sobre el poder + llamado a suscribirse a Monopolio Cero.

REGLA SAGRADA: PROHIBIDO TERMINANTEMENTE incluir o decir palabras como 'ACTO 1', 'ACTO 2', 'Capítulo' o similares. Es una narración continua y cinematográfica sin divisiones teatrales.

Responde ÚNICAMENTE con el texto continuo de la narración en español, con acotaciones de sonido [SFX: ...] entre corchetes."""
        try:
            resp_scr = generate_gemini_content(contents=prompt_script, preferred_model=model_name)
            expanded_text = resp_scr.text.strip()
            if len(expanded_text.split()) > len(words):
                data["narration"]["script_es"] = expanded_text
                words = expanded_text.split()
                _emit(f"✅ [Gemini AI]: Guion en español completado ({len(words)} palabras).", 27)
        except Exception as e_scr:
            print(f"[script] Error calibrando guion: {e_scr}")
    else:
        _emit(f"✅ [Gemini AI]: Guion en español redactado ({len(words)} palabras).", 27)

    # Techo estricto para no superar nunca los 13 minutos (~1,820 palabras máx)
    script_es = data["narration"].get("script_es", "")
    words = script_es.split()
    if len(words) > 1850 and not preview_only:
        paragraphs = [p.strip() for p in script_es.split("\n\n") if p.strip()]
        if len(paragraphs) > 6:
            kept_head = paragraphs[:3]
            kept_tail = paragraphs[-2:]
            middle = paragraphs[3:-2]
            current_total = sum(len(p.split()) for p in kept_head + kept_tail)
            trimmed_middle = []
            for mp in middle:
                mp_words = len(mp.split())
                if current_total + mp_words <= 1750:
                    trimmed_middle.append(mp)
                    current_total += mp_words
            data["narration"]["script_es"] = "\n\n".join(kept_head + trimmed_middle + kept_tail)
            print(f"[script] Guion recortado al techo de 12-13 min: {len(data['narration']['script_es'].split())} palabras.")

    # 1b. Verificar guion en inglés (OBLIGATORIO para producciones bilingües / MONOPOLY ZERO)
    script_en = data["narration"].get("script_en", "")
    words_en = script_en.split() if script_en else []
    if (len(words_en) < 800 or script_en.strip() in ("...", "")) and not preview_only:
        _emit("🌐 [Gemini AI]: Adaptando guion cinematográfico al inglés (Monopoly Zero)...", 28)
        prompt_en = f"""You are the master narrator and scriptwriter for 'MONOPOLY ZERO' (Netflix / Discovery Channel documentary style).
Translate and adapt the following complete Spanish documentary narration into gripping, dramatic, natural American English:
TOPIC: {topic_title}

ORIGINAL SPANISH SCRIPT:
{data['narration'].get('script_es', '')}

CRITICAL REQUIREMENTS:
- Netflix / HBO / Discovery Channel continuous investigative documentary style.
- STRICTLY FORBIDDEN to include or speak theatrical act labels like 'ACT 1', 'ACT 2', 'Chapter 1'. The narrative flows seamlessly.
- Match the presentation structure: [PRESENTATION], [TITLE PROCLAMATION], followed by the continuous investigative narrative and final epilogue.
- Keep all sound effect markers [SFX: ...] exactly in place.
- Style: Corporate noir, investigative, clinical cynicism, devastating facts.
- Target length: 1,500 to 1,750 words (12-13 minutes). Provide ONLY the continuous narration text in English."""
        try:
            resp_en = generate_gemini_content(contents=prompt_en, preferred_model=model_name)
            expanded_en = resp_en.text.strip()
            if len(expanded_en.split()) > 500:
                data["narration"]["script_en"] = expanded_en
                _emit(f"✅ [Gemini AI]: Guion en inglés adaptado ({len(expanded_en.split())} palabras).", 29)
        except Exception as e_en:
            print(f"[script] Error adaptando guion en inglés: {e_en}")

    # 2. Verificar escenas (OBLIGATORIO: target_scenes)
    scenes = data.get("scenes", [])
    if len(scenes) < target_scenes:
        _emit(f"🎬 [Gemini AI]: Generando desglose visual de {target_scenes} escenas cinematográficas...", 29)
        prompt_scenes = f"""Eres el director visual de 'MONOPOLIO CERO'.
Desglosa el documental '{topic_title}' en EXACTAMENTE {target_scenes} ESCENAS CINEMATOGRÁFICAS (id: 1 a id: {target_scenes}).

ADN VISUAL: {dna_prompt}

Cada escena debe ser un objeto con:
- "id": número de 1 a {target_scenes}
- "act": número de acto (0=Cold Open, 1=Origen, 2=Monopolio, 3=Crisis, 4=Cierre)
- "narration_cue": fragmento de narración de esta escena
- "visual_description": descripción visual detallada en estilo David Fincher / 35mm
- "prompt_flux": prompt en inglés para Flux Schnell/Dev (35mm, cinematic, noir, volumetric lighting)
- "is_hero_runway": true en exactamente 6 escenas clave (id: 1, 2, 7, 14, 21, 26), false en el resto
- "camera_motion": "slow push-in", "pan-left", "subtle zoom out"
- "sfx": efecto de sonido clave (braam, impact, whoosh, clock_tick)
- "foley_cues": ["braam", "impact"]
- "text_overlay": texto corto o null
- "broll_queries": ["2-3 palabras clave en inglés para stock"]
- "archive_entity": nombre de empresa o figura real, o null
- "entity_type": "company", "person", "headquarters" o null

Responde ÚNICAMENTE en JSON con un array de {target_scenes} objetos:
[
  {{"id": 1, ...}},
  ...
  {{"id": {target_scenes}, ...}}
]"""
        try:
            resp_sc = generate_gemini_content(contents=prompt_scenes, json_mode=True, preferred_model=model_name)
            new_scenes = safe_json_loads(resp_sc.text)
            if isinstance(new_scenes, list) and len(new_scenes) >= target_scenes - 2:
                data["scenes"] = new_scenes
                _emit(f"✅ [Gemini AI]: Desglose de {len(new_scenes)} escenas completado.", 29)
        except Exception as e_sc:
            print(f"[script] Error generando desglose de escenas: {e_sc}")

    # Asegurar que tengamos al menos target_scenes rellenando si falta alguna
    current_scenes = data.get("scenes", [])
    if len(current_scenes) < target_scenes:
        print(f"[script] Autocompletando escenas faltantes ({len(current_scenes)} -> {target_scenes})...")
        while len(current_scenes) < target_scenes:
            idx = len(current_scenes) + 1
            act_num = 0 if idx <= 4 else (1 if idx <= 10 else (2 if idx <= 18 else (3 if idx <= 24 else 4)))
            is_hero = idx in (1, 2, 7, 14, 21, 26)
            current_scenes.append({
                "id": idx,
                "act": act_num,
                "narration_cue": f"Escena {idx} del caso {topic_title}.",
                "visual_description": f"Cinematic 35mm documentary shot illustrating {topic_title}, dramatic lighting, deep shadows, 8k.",
                "prompt_flux": f"Cinematic documentary still, 35mm anamorphic, dramatic noir lighting, high contrast, {topic_title}, 8k, photorealistic.",
                "prompt_flux_wide": f"Wide establishing shot of {topic_title}, cinematic architecture, gloomy atmosphere, 8k.",
                "prompt_flux_detail": f"Macro close-up detail shot, dramatic texture and lighting, {topic_title}, 8k.",
                "is_hero_runway": is_hero,
                "camera_motion": "slow push-in",
                "sfx": "impact",
                "foley_cues": ["impact", "whoosh"],
                "text_overlay": None,
                "broll_queries": ["cinematic business", "corporate building night", "dramatic lighting"],
                "archive_entity": None,
                "entity_type": None
            })
        data["scenes"] = current_scenes

    if "presentation" not in data or not isinstance(data.get("presentation"), dict):
        data["presentation"] = {
            "hook_script_es": "",
            "hook_script_en": "",
            "title_proclamation_es": f"ESTO ES: {topic_title}.",
            "title_proclamation_en": f"THIS IS: {topic_title}.",
            "origin_date_label": "ARCHIVO CONFIDENCIAL",
            "hook_duration_sec": 30.0,
        }

    if "youtube_metadata" not in data or not isinstance(data.get("youtube_metadata"), dict):
        data["youtube_metadata"] = {
            "titles_es": [
                f"El Monopolio Oculto de {topic_title}: La Historia Jamás Contada",
                f"Cómo {topic_title} Construyó un Imperio Intocable",
                f"El Secreto Multimillonario Detrás de {topic_title}",
            ],
            "titles_en": [
                f"The Hidden Monopoly of {topic_title}: The Untold Story",
                f"How {topic_title} Built an Untouchable Empire",
                f"The Billion-Dollar Secret Behind {topic_title}",
            ],
            "hook_es": f"La investigación definitiva sobre {topic_title} y el poder corporativo que controla el mercado.",
            "summary_es": f"Descubre cómo {topic_title} consolidó su dominio.\n🔴 SUSCRÍBETE a Monopolio Cero para más documentales.",
            "tags_es": ["Monopolio Cero", "Documental", "Finanzas", "Negocios", "Economia", "Investigacion", topic_title[:25]],
            "tags_en": ["Monopoly Zero", "Documentary", "Finance", "Business", "Economy", "Investigation", topic_title[:25]],
            "pinned_comment_es": f"¿Crees que el poder de {topic_title} debería regularse? Déjanos tu opinión abajo 👇",
            "pinned_comment_en": f"Do you think {topic_title} has too much power? Drop your thoughts below 👇",
            "chapters": [
                {"time": "00:00", "title": "El Incidente Inicial"},
                {"time": "02:30", "title": "El Origen del Imperio"},
                {"time": "06:00", "title": "La Maquinaria del Monopolio"},
                {"time": "09:30", "title": "La Consecuencia Final"},
            ],
        }

    if "shorts_extracts" not in data or not isinstance(data.get("shorts_extracts"), list) or not data["shorts_extracts"]:
        data["shorts_extracts"] = [
            {"short_id": 1, "hook_title_es": f"{topic_title} · El Mecanismo Oculto", "hook_title_en": f"{topic_title} · The Hidden Mechanism", "script_es": f"El secreto detrás de {topic_title}.", "script_en": f"The secret behind {topic_title}."},
            {"short_id": 2, "hook_title_es": f"{topic_title} · La Cifra Millonaria", "hook_title_en": f"{topic_title} · The Billion Dollar Stat", "script_es": f"Las cifras ocultas de {topic_title}.", "script_en": f"The hidden numbers of {topic_title}."},
            {"short_id": 3, "hook_title_es": f"{topic_title} · El Imperio Detrás", "hook_title_en": f"{topic_title} · The Shadow Empire", "script_es": f"Cómo {topic_title} controla el sector.", "script_en": f"How {topic_title} controls the industry."},
        ]

    return verify_script_facts(harmonize_documentary_package(data), topic_title)




def _apply_fuzzy_fix(script: str, wrong: str, right: str, min_ratio: float = 0.72):
    """Reemplaza 'wrong' en el guion; si no coincide exacto, busca la oracion mas parecida (difflib) y la sustituye por 'right'."""
    import re as _re
    import difflib
    if wrong in script:
        return script.replace(wrong, right, 1), True
    sents = _re.split(r"(?<=[.!?])\s+", script)
    best, best_r = None, 0.0
    for s in sents:
        r = difflib.SequenceMatcher(None, wrong.lower(), s.lower()).ratio()
        if r > best_r:
            best, best_r = s, r
    if best and best_r >= min_ratio:
        return script.replace(best, right, 1), True
    return script, False


def verify_script_facts(data: dict, topic_title: str) -> dict:
    """UNA llamada a Gemini: detecta datos/fechas/cargos incorrectos y afirmaciones no probadas; aplica reemplazos exactos."""
    try:
        narr = data.get("narration", {})
        script = narr.get("script_es", "")
        if not script:
            return data
        prompt = (
            "Eres verificador de hechos de documentales. Tema: " + topic_title + ". Revisa el guion y devuelve SOLO JSON "
            '{"corrections":[{"wrong":"ORACION COMPLETA copiada literal del guion","right":"esa misma oracion ya corregida, mismo estilo, cifras en palabras","reason":"..."}]}. '
            "Incluye: nombres/cargos/fechas/cifras incorrectos y afirmaciones judicialmente no probadas narradas como hechos "
            "(reescribelas atribuidas: 'segun la investigacion...'). Maximo 8, solo si estas seguro. Si todo es correcto: corrections=[].\n\nGUION:\n" + script
        )
        resp = generate_gemini_content(contents=prompt, json_mode=True, temperature=0.1)
        fixes = safe_json_loads(resp.text).get("corrections", [])
        applied, unapplied = [], []
        for f in fixes:
            w, r = f.get("wrong", ""), f.get("right", "")
            if w and r:
                script, ok = _apply_fuzzy_fix(script, w, r)
                (applied if ok else unapplied).append(f)
            else:
                unapplied.append(f)
        narr["script_es"] = script
        data["narration"] = narr
        data["fact_check"] = {"corrections_applied": applied, "corrections_unapplied": unapplied}
    except Exception as e:
        data["fact_check"] = {"error": str(e)[:200], "corrections_applied": [], "corrections_unapplied": []}
    return data


def harmonize_documentary_package(data: dict) -> dict:
    """Garantiza al 100% que presentation, narration y scenes estén unificados sin duplicaciones.
    Reemplaza limpiamente cualquier intro residual en script_es por el Cold Open oficial único.
    """
    import re
    if not isinstance(data, dict):
        return data

    # Sanitizador automático Ad-Safe ANTES de construir la proclamación del título para coincidencia 100% exacta
    _adsafe_es = [
        (r"\b[Cc]ártel\b|\b[Cc]artel\b", "Imperio"),
        (r"\b[Mm]afia\b", "Monopolio"),
        (r"\b[Ee]stafa\b", "Estrategia"),
        (r"\b[Ff]raude\b", "Sistema Oculto"),
        (r"\b[Vv]eneno\b", "Trampa"),
        (r"\b[Cc]onspiración\b|\b[Cc]onspiracion\b", "Alianza Silenciosa"),
        (r"\b[Ee]l [Pp]acto [Ss]ecreto\b", "La Alianza Silenciosa"),
        (r"\b[Pp]acto [Ss]ecreto\b", "Alianza Silenciosa"),
    ]
    _adsafe_en = [
        (r"\b[Cc]artel\b", "Empire"),
        (r"\b[Mm]afia\b", "Monopoly"),
        (r"\b[Ss]cam\b", "Strategy"),
        (r"\b[Ff]raud\b", "Hidden System"),
        (r"\b[Pp]oison\b", "Trap"),
        (r"\b[Cc]onspiracy\b", "Silent Alliance"),
        (r"\b[Ss]ecret [Pp]act\b|\b[Ss]ecret [Aa]lliance\b", "Silent Alliance"),
    ]
    def _clean_str_pre(s: str, rules: list) -> str:
        out = str(s or "")
        for pat, rep in rules:
            out = re.sub(pat, rep, out)
        return out
    if isinstance(data.get("topic"), dict):
        if data["topic"].get("title_es"):
            data["topic"]["title_es"] = _clean_str_pre(data["topic"]["title_es"], _adsafe_es)
        if data["topic"].get("title_en"):
            data["topic"]["title_en"] = _clean_str_pre(data["topic"]["title_en"], _adsafe_en)

    pres = data.get("presentation", {})
    narr = data.get("narration", {})
    topic_obj = data.get("topic", {}) if isinstance(data.get("topic"), dict) else {}

    official_title_es = (topic_obj.get("title_es") or data.get("title") or "").strip()
    official_title_en = (topic_obj.get("title_en") or "").strip()

    p_hook_es = pres.get("hook_script_es", "").strip()
    # Garantizar 100% que el título hablado coincida palabra por palabra con el título oficial del video en pantalla
    p_proc_es = f"Esto es: {official_title_es}." if official_title_es else pres.get("title_proclamation_es", "").strip()
    if p_proc_es:
        prefix = "Esto es: "
        clean_p = re.sub(r'^(?:ESTO\s+ES|Esto\s+es|THIS\s+IS|This\s+is)\s*:\s*', '', p_proc_es, flags=re.IGNORECASE).strip()
        if clean_p.isupper() and len(clean_p) > 10:
            words = clean_p.split()
            clean_p = " ".join(w if w in ("IA", "AI", "FBI", "DEA", "NASA", "ASML", "USA", "CEO", "CFO", "IBM", "DVD", "VHS") else w.capitalize() for w in words)
        clean_p = re.sub(r'\s*:\s*', ', ', clean_p)
        clean_p = clean_p.rstrip('.,') + '.'
        p_proc_es = f"{prefix}{clean_p}"
        pres["title_proclamation_es"] = p_proc_es

    script_es = narr.get("script_es", "").strip()

    if script_es and p_hook_es and p_proc_es:
        marker = "esto es"
        all_occ = [m.start() for m in re.finditer(re.escape(marker), script_es.lower())]
        cold_occ = [o for o in all_occ if o < 2500]
        if cold_occ:
            last_cold = cold_occ[-1]
            nl_pos = script_es.find("\n", last_cold)
            _m_dot = re.search(r"(?:[^.!?\n]|\.(?=\d)|(?<=\b[A-Z])\.)+[.!?]", script_es[last_cold:])
            dot_pos = (last_cold + _m_dot.end() - 1) if _m_dot else script_es.find(".", last_cold + 10)
            if dot_pos != -1 and (nl_pos == -1 or dot_pos < nl_pos):
                title_line_end = dot_pos + 1
            elif nl_pos != -1:
                title_line_end = nl_pos
            else:
                title_line_end = min(len(script_es), last_cold + 100)
            body = script_es[title_line_end:].strip()
            body = re.sub(r'^\s*[\.\s]+\s*', '', body)
            script_es = f"[PRESENTACIÓN - COLD OPEN]\n{p_hook_es}\n\n[PROCLAMACIÓN DEL TÍTULO]\n{p_proc_es}\n\n{body}"
            data["narration"]["script_es"] = script_es
            print("[script] [Armonizador]: Cold Open y Título Oficial unificados al 100% en script_es.")
        else:
            script_es = f"[PRESENTACIÓN - COLD OPEN]\n{p_hook_es}\n\n[PROCLAMACIÓN DEL TÍTULO]\n{p_proc_es}\n\n{script_es}"
            data["narration"]["script_es"] = script_es

    script_en = narr.get("script_en", "").strip()
    p_hook_en = pres.get("hook_script_en", "").strip()
    p_proc_en = f"This is: {official_title_en}." if official_title_en else pres.get("title_proclamation_en", "").strip()
    if p_proc_en:
        clean_p_en = re.sub(r'^(?:THIS\s+IS|This\s+is|ESTO\s+ES|Esto\s+es)\s*:\s*', '', p_proc_en, flags=re.IGNORECASE).strip()
        clean_p_en = re.sub(r'\s*:\s*', ', ', clean_p_en).rstrip('.,') + '.'
        p_proc_en = f"This is: {clean_p_en}"
        pres["title_proclamation_en"] = p_proc_en

    if script_en and p_hook_en and p_proc_en:
        all_occ_en = [m.start() for m in re.finditer(r'this is', script_en.lower())]
        cold_occ_en = [o for o in all_occ_en if o < 2500]
        if cold_occ_en:
            last_cold_en = cold_occ_en[-1]
            nl_pos_en = script_en.find("\n", last_cold_en)
            _m_dot_en = re.search(r"(?:[^.!?\n]|\.(?=\d)|(?<=\b[A-Z])\.)+[.!?]", script_en[last_cold_en:])
            dot_pos_en = (last_cold_en + _m_dot_en.end() - 1) if _m_dot_en else script_en.find(".", last_cold_en + 10)
            if dot_pos_en != -1 and (nl_pos_en == -1 or dot_pos_en < nl_pos_en):
                title_line_end_en = dot_pos_en + 1
            elif nl_pos_en != -1:
                title_line_end_en = nl_pos_en
            else:
                title_line_end_en = min(len(script_en), last_cold_en + 100)
            body_en = script_en[title_line_end_en:].strip()
            body_en = re.sub(r'^\s*[\.\s]+\s*', '', body_en)
            data["narration"]["script_en"] = f"[PRESENTATION - COLD OPEN]\n{p_hook_en}\n\n[TITLE PROCLAMATION]\n{p_proc_en}\n\n{body_en}"
            print("[script] [Armonizador]: Cold Open y Título Oficial unificados al 100% en script_en.")
        else:
            data["narration"]["script_en"] = f"[PRESENTATION - COLD OPEN]\n{p_hook_en}\n\n[TITLE PROCLAMATION]\n{p_proc_en}\n\n{script_en}"

    # Sanitizador automático Ad-Safe para títulos, tags y miniaturas (evita icono amarillo / supresión algorítmica)
    _adsafe_es = [
        (r"\b[Cc]ártel\b|\b[Cc]artel\b", "Imperio"),
        (r"\b[Mm]afia\b", "Monopolio"),
        (r"\b[Ee]stafa\b", "Estrategia"),
        (r"\b[Ff]raude\b", "Sistema Oculto"),
        (r"\b[Vv]eneno\b", "Trampa"),
        (r"\b[Cc]onspiración\b|\b[Cc]onspiracion\b", "Alianza Silenciosa"),
        (r"\b[Ee]l [Pp]acto [Ss]ecreto\b", "La Alianza Silenciosa"),
        (r"\b[Pp]acto [Ss]ecreto\b", "Alianza Silenciosa"),
    ]
    _adsafe_en = [
        (r"\b[Cc]artel\b", "Empire"),
        (r"\b[Mm]afia\b", "Monopoly"),
        (r"\b[Ss]cam\b", "Strategy"),
        (r"\b[Ff]raud\b", "Hidden System"),
        (r"\b[Pp]oison\b", "Trap"),
        (r"\b[Cc]onspiracy\b", "Silent Alliance"),
        (r"\b[Ss]ecret [Pp]act\b|\b[Ss]ecret [Aa]lliance\b", "Silent Alliance"),
    ]

    def _clean_str(s: str, rules: list) -> str:
        out = str(s or "")
        for pat, rep in rules:
            out = re.sub(pat, rep, out)
        return out

    from modules.viral_title_engine import sanitize_viral_text, sanitize_viral_tags
    if isinstance(data.get("topic"), dict):
        if data["topic"].get("title_es"):
            data["topic"]["title_es"] = sanitize_viral_text(data["topic"]["title_es"], lang="es")
        if data["topic"].get("title_en"):
            data["topic"]["title_en"] = sanitize_viral_text(data["topic"]["title_en"], lang="en")

    yt_m = data.get("youtube_metadata")
    if isinstance(yt_m, dict):
        if isinstance(yt_m.get("titles_es"), list):
            yt_m["titles_es"] = [sanitize_viral_text(t, lang="es") for t in yt_m["titles_es"]]
        if isinstance(yt_m.get("titles_en"), list):
            yt_m["titles_en"] = [sanitize_viral_text(t, lang="en") for t in yt_m["titles_en"]]
        if yt_m.get("description_es"):
            yt_m["description_es"] = sanitize_viral_text(yt_m["description_es"], lang="es")
        if yt_m.get("description_en"):
            yt_m["description_en"] = sanitize_viral_text(yt_m["description_en"], lang="en")
        if isinstance(yt_m.get("tags_es"), list):
            yt_m["tags_es"] = sanitize_viral_tags(yt_m["tags_es"], lang="es")
        if isinstance(yt_m.get("tags_en"), list):
            yt_m["tags_en"] = sanitize_viral_tags(yt_m["tags_en"], lang="en")

    return data
