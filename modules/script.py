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
    "gemini-3.8-flash",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.6-flash",
    "gemini-3.7-flash",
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

    # 3. Fallback: extraer bloque JSON central
    import re
    match = re.search(r'(\{[\s\S]*\}|\[[\s\S]*\])', text)
    if match:
        try:
            import json_repair
            return json_repair.loads(match.group(1))
        except Exception:
            return json.loads(match.group(1))

    return json.loads(text)


def get_gemini_client():
    from modules.gemini_pool import get_active_gemini_client
    return get_active_gemini_client()


def generate_gemini_content(contents, system_instruction=None, json_mode=False, temperature=0.7, preferred_model=None):
    """Llama a Gemini con failover entre múltiples claves API y modelos flash."""
    import time as _time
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

    cfg = types.GenerateContentConfig(**config_kwargs)

    all_keys = get_all_gemini_keys()
    num_keys = max(1, len(all_keys))

    last_exc = None
    for model in models_to_try:
        # Intentar en las distintas claves configuradas
        for key_try in range(num_keys):
            client = get_active_gemini_client()
            try:
                print(f"[script] Intentando {model} (clave {key_try+1}/{num_keys})...")
                resp = client.models.generate_content(
                    model=model,
                    contents=contents,
                    config=cfg
                )
                return resp
            except Exception as e:
                last_exc = e
                err_msg = str(e)
                is_quota = any(code in err_msg for code in ("429", "RESOURCE_EXHAUSTED", "quota"))
                is_transient = is_quota or any(code in err_msg for code in ("503", "UNAVAILABLE", "overloaded"))

                if is_quota:
                    print(f"[script] [ALERTA] Cuota agotada en esta clave ({err_msg[:70]}). Conmutando inmediatamente a la siguiente clave...")
                    rotate_to_next_key(reason="429 cuota agotada")
                    continue
                elif is_transient and key_try < num_keys - 1:
                    print(f"[script] Error transitorio en {model}. Conmutando a siguiente clave...")
                    rotate_to_next_key(reason=f"Error {err_msg[:50]}")
                    _time.sleep(1.0)
                    continue
                else:
                    print(f"[script] {model} no disponible en las claves: probando siguiente modelo.")
                    break
    raise last_exc


def generate_documentary_package(topic_title: str, target_minutes: int = 14, preview_only: bool = False) -> dict:
    """Genera todo el paquete del documental en una única llamada a Gemini Pro (13-15 min exactos)."""
    settings = load_settings()
    bible = load_style_bible()

    model_name = settings["models"]["text"] if not preview_only else settings["models"]["text_fast"]
    dna_prompt = bible["prompt_master_dna"]
    forbidden = "\n- ".join(bible["forbidden_visual_cliches"])

    system_instruction = f"""Eres el director senior y guionista principal de documentales de 'MONOPOLIO CERO' y 'MONOPOLY ZERO'.
Tu estilo es una superproducción de investigación periodística cinematográfica de alto presupuesto (estilo Netflix Documentaries, Discovery Channel Investigative, HBO True Crime, David Fincher / A24).
Tu objetivo es investigar imperios invisibles, monopolios silenciosos, guerras tecnológicas, conspiraciones corporativas y secretos financieros que controlan el mundo moderno.

REGLAS NARRATIVAS DE ORO (ESTÁNDAR NETFLIX / DISCOVERY CHANNEL):
1. NUNCA saludes ni hagas intros lentas tipo YouTube ("Hola a todos, bienvenidos...").
2. INICIA EN EL EPICENTRO DE LA CRISIS (In Medias Res): El documental debe atrapar al espectador desde el primer segundo con un acontecimiento real demoledor: una llamada a medianoche, un allanamiento federal, un desplome en Wall Street o una muerte sospechosa.
3. PROHIBICIÓN ESTRICTA DE ACTOS TEATRALES:
   ESTÁ TERMINANTEMENTE PROHIBIDO incluir o decir palabras como "ACTO 1", "ACTO 2", "ACTO 3", "ACTO 4", "Acto primero", "Capítulo 1" o similares en el guion. Un documental profesional de Netflix o Discovery Channel NUNCA anuncia actos teatrales. La historia fluye como una sola investigación periodística continua, cinematográfica y absorbente, donde cada revelación conduce orgánicamente a la siguiente mediante transiciones narrativas periodísticas naturales ("Para entender cómo comenzó todo, hay que remontarse a...", "Mientras tanto, a puerta cerrada...", "Pero todo imperio tiene un punto ciego...").
4. ARQUITECTURA DE LA INVESTIGACIÓN PERIODÍSTICA (13 A 15 MINUTOS — 28 ESCENAS):

=== BLOQUE 1: APERTURA CINEMATOGRÁFICA DE ALTO IMPACTO / COLD OPEN HOOK (Escenas 1-4, ~28-32s) ===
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


=== BLOQUE 2: INVESTIGACIÓN DOCUMENTAL CONTINUA (Escenas 5-28) ===
- LA GÉNESIS OCULTA (Escenas 5-10): Aquí arranca la investigación cronológica. Fecha, lugar, quién fue el cerebro de la operación y el momento exacto en que detectaron una falla o grieta en el sistema para comenzar su ascenso.
- LA MAQUINARIA DEL MONOPOLIO (Escenas 11-18): El crecimiento meteórico, pactos a puerta cerrada, eliminación silenciosa de competidores y construcción del foso inexpugnable.
- LA FRACTURA Y LA GUERRA ENCUBIERTA (Escenas 19-24): Investigaciones federales, whistleblowers (denunciantes), filtraciones de documentos clasificados, espionaje corporativo y momentos de máxima tensión.
- LAS CONSECUENCIAS REALES Y CONCLUSIÓN (Escenas 25-28): El impacto directo en el bolsillo, la salud o la libertad del ciudadano común que mira el video hoy. Reflexión periodística lúcida, fría y contundente, cerrando con la llamada oficial a suscribirse a Monopolio Cero.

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

REGLAS ESTRICTAS DE DURACIÓN (13 A 15 MINUTOS):
- Escenas del Cold Open (1-3): narración de 25-35 palabras por escena.
- Escena 4 (Title Card): Proclamación de título de 6-12 palabras ("Esto es: ...").
- Resto de escenas (5-28): narración de 80-100 palabras por escena.
- El guion total debe tener MÍNIMO 2,500 palabras y MÁXIMO 3,000 palabras en español.
- Cada escena debe incluir 'archive_entity' si menciona una empresa o figura real, y 'entity_type'.
- REGLA DE ORO PARA 'text_overlay': NUNCA uses descripciones técnicas de cámara o escena en inglés. Debe ser SIEMPRE un titular de noticia real auténtico, un cargo legal o una cifra contundente (ej: 'DOJ IMPUTA CARGOS POR FRAUDE FEDERAL', 'VENTAS RÉCORD: 330 MILLONES DE DÓLARES', 'AUDITORÍA REVELA SOBORNOS A MÉDICOS').

REGLAS DE RETENCIÓN (OBLIGATORIAS):
- Cada 90 segundos (~3 escenas), introduce un OPEN LOOP: una pregunta sin respuesta o dato parcial que el espectador necesita ver resuelto.
- Nunca reveles el desenlace antes del Acto 3. Mantén la tensión con información dosificada.
- Usa frases gancho como: "Pero lo que nadie sabía era que...", "Y aquí es donde todo se desmorona.", "Lo que viene a continuación cambió la historia para siempre.", "Pero hay algo que nadie esperaba..."
- El Cold Open DEBE empezar en el segundo de máxima crisis. PROHIBIDO empezar con introducciones, contexto o saludos.
- MÍNIMO 80 palabras de narración por escena. Si una escena tiene menos de 80 palabras, combínala con la siguiente.
- Estructura emocional: CRISIS → ORIGEN → ASCENSO → TRAICIÓN/ERROR → CAÍDA → CONSECUENCIAS → REFLEXIÓN.
"""

    shots_count = 12 if preview_only else 28

    user_prompt = f"""Genera el paquete documental completo para el tema:
TEMA: {topic_title}
DURACIÓN OBJETIVO: {target_minutes} minutos ({'MODO PREVIEW: 12 escenas' if preview_only else f'{shots_count} escenas'}).

REGLAS DE OBLIGATORIO CUMPLIMIENTO:
1. NARRATIVA CONTINUA PERIODÍSTICA CON MÁXIMA PASIÓN Y DRAMATISMO: El guion DEBE ser una prosa periodística cinematográfica continua, visceral, apasionada y envolvente. PROHIBIDO TERMINANTEMENTE incluir o escribir palabras como 'ACTO 1', 'ACTO 2', 'ACTO 3', 'Capítulo' o similares.
2. PRESENTACIÓN AL INICIO: El guion inicia con la Presentación / Tráiler de tensión (Cold Open) y la proclamación solemne del título ("ESTO ES: [TÍTULO COMPLETO Y CASO]."), seguido inmediatamente por el desarrollo continuo de la investigación histórica.
3. El campo 'script_es' DEBE contener la narración continua COMPLETA de 1,700 a 1,900 palabras en español, con lenguaje vibrante, electrizante y apasionado, organizada en párrafos fluidos y naturales para la locución, con acotaciones sonoras [SFX: ...].
4. El array 'scenes' DEBE contener EXACTAMENTE {shots_count} ESCENAS COMPLETAS (desde id: 1 hasta id: {shots_count}).
5. FLUIDEZ DE LOCUCIÓN BROADCAST (PROHIBIDO JADEO O FRASES TELEGRÁFICAS): Escribe oraciones conectadas y fluidas de 14 a 24 palabras. PROHIBIDO usar puntos suspensivos (...), PROHIBIDO partir ideas en micro-frases de 1 a 3 palabras (ej. prohibido escribir 'El embrague. Estaba roto.'), y PROHIBIDO poner comas tras conectores cortos iniciales ('Pero ', 'Sin embargo ', 'Y '). La voz debe fluir continua y firme como un narrador de MagnatesMedia.

Debes responder ÚNICAMENTE en formato JSON con la siguiente estructura exacta:
{{
  "topic": {{
    "title_es": "Título oficial en español",
    "title_en": "Official title in english",
    "category": "Tecnología / Geopolítica / Finanzas",
    "summary": "Sinopsis de 3 líneas",
    "slug": "nombre-en-kebab-case"
  }},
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
    "script_en": "Adapted natural english narration script with [PRESENTATION], [TITLE PROCLAMATION] and continuous investigative documentary narrative."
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
      "Fórmula A: CIFRA IMPACTANTE + MARCA FAMOSA + REVELACIÓN (ej: 'Red Bull: $10.000 Millones Sin Fabricar NADA 🤯')",
      "Fórmula B: PREGUNTA PROHIBIDA (ej: '¿Por Qué NADIE Puede Comprar un Rolex? 🚫')",
      "Fórmula C: SECRETO EXPUESTO (ej: 'El Secreto Más Oscuro de Nike Que NADIE Te Cuenta 💀')"
    ],
    "titles_en": [
      "Formula A: SHOCKING NUMBER + BRAND + REVEAL (e.g. 'Red Bull: $10 Billion Without Making ANYTHING 🤯')",
      "Formula B: FORBIDDEN QUESTION (e.g. 'Why NOBODY Can Buy a Rolex? 🚫')",
      "Formula C: SECRET EXPOSED (e.g. 'Nike's Darkest Secret NOBODY Talks About 💀')"
    ],
    "hook_es": "Gancho de 2 líneas ultra-impactante que revele el dato más sorprendente del documental (con cifra o porcentaje)",
    "summary_es": "Resumen de 3-4 líneas tipo periodístico:\nLÍNEA 1: Expansión del gancho con contexto.\nLÍNEA 2: Dato impactante adicional.\nLÍNEA 3: '🔴 SUSCRÍBETE a Monopolio Cero para más investigaciones exclusivas.'\nLÍNEA 4: '💬 Comenta qué empresa quieres que destapemos en el próximo documental.'",
    "tags_es": ["Genera 25-30 tags SEO: nombre de marca, nombre corporativo, CEO, industria, país, sinónimos, competidores, términos financieros. Incluye SIEMPRE: Monopolio Cero, Documental, Finanzas, Negocios, Economia, Poder, Investigacion, Corporaciones, Capitalismo, Monopolio"],
    "tags_en": ["Generate 25-30 SEO tags: brand name, corporate name, CEO, industry, country, synonyms, competitors, financial terms. ALWAYS include: Monopoly Zero, Documentary, Finance, Business, Economy, Power, Investigation, Corporations, Capitalism, Monopoly"],
    "pinned_comment_es": "Escribe un comentario fijado POLÉMICO: dato extra impactante + pregunta divisiva que genere debate + CTA de suscripción",
    "pinned_comment_en": "Write a CONTROVERSIAL pinned comment: extra shocking fact + divisive debate question + subscribe CTA",
    "thumbnail_punchlines_es": {{
      "var_a": ["PALABRA IMPACTO GRANDE Y VIRAL"],
      "var_b": ["CIFRA SHOCK QUE ASUSTE"],
      "var_c": ["PALABRA FRÍA DEVASTADORA"]
    }},
    "thumbnail_punchlines_en": {{
      "var_a": ["BIG VIRAL IMPACT WORD"],
      "var_b": ["SCARY SHOCK FIGURE"],
      "var_c": ["DEVASTATING COLD WORD"]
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

    response = generate_gemini_content(
        contents=user_prompt,
        system_instruction=system_instruction,
        json_mode=True,
        temperature=0.7,
        preferred_model=model_name
    )

    data = safe_json_loads(response.text)
    return _ensure_full_package(data, topic_title, preview_only=preview_only, model_name=model_name)


def _ensure_full_package(data: dict, topic_title: str, preview_only: bool = False, model_name: str = "gemini-3.8-flash") -> dict:
    """Garantiza matemáticamente que el paquete tenga el guion completo y las 28 escenas requeridas."""
    import re
    target_scenes = 12 if preview_only else 28
    bible = load_style_bible()
    dna_prompt = bible.get("prompt_master_dna", "Cinematic documentary still, 35mm anamorphic lens, Panavision, Kodak Vision3, David Fincher lighting")

    if not isinstance(data, dict):
        data = {}

    if "topic" not in data:
        data["topic"] = {
            "title_es": topic_title,
            "title_en": topic_title,
            "category": "Investigación",
            "summary": topic_title,
            "slug": re.sub(r'[^a-z0-9]+', '-', topic_title.lower()).strip('-')
        }

    if "narration" not in data:
        data["narration"] = {}

    # 1. Verificar longitud del guion (mínimo 1,500 palabras para 13-15 min)
    script_es = data["narration"].get("script_es", "")
    words = script_es.split()
    if len(words) < 2200 and not preview_only:
        print(f"[script] GUION CORTO DETECTADO ({len(words)} palabras). Ampliando a 1,700-1,900 palabras...")
        prompt_script = f"""Eres el guionista principal de 'MONOPOLIO CERO'.
Escribe el GUION COMPLETO de narración en español para el documental:
TEMA: {topic_title}
DURACIÓN: 13 a 15 minutos (MÍNIMO 1,700 palabras, MÁXIMO 1,900 palabras en español).

ESTRUCTURA DOCUMENTAL CONTINUA (ESTÁNDAR NETFLIX / DISCOVERY CHANNEL):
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
                print(f"[script] Guion ampliado exitosamente: {len(expanded_text.split())} palabras.")
        except Exception as e_scr:
            print(f"[script] Error ampliando guion: {e_scr}")

    # 1b. Verificar guion en inglés (OBLIGATORIO para producciones bilingües / MONOPOLY ZERO)
    script_en = data["narration"].get("script_en", "")
    words_en = script_en.split() if script_en else []
    if (len(words_en) < 800 or script_en.strip() in ("...", "")) and not preview_only:
        print(f"[script] GUION EN INGLÉS INCOMPLETO ({len(words_en)} palabras). Generando adaptación cinematográfica oficial...")
        prompt_en = f"""You are the master narrator and scriptwriter for 'MONOPOLY ZERO' (Netflix / Discovery Channel documentary style).
Translate and adapt the following complete Spanish documentary narration into gripping, dramatic, natural American English:
TOPIC: {topic_title}

ORIGINAL SPANISH SCRIPT:
{data['narration']['script_es']}

CRITICAL REQUIREMENTS:
- Netflix / HBO / Discovery Channel continuous investigative documentary style.
- STRICTLY FORBIDDEN to include or speak theatrical act labels like 'ACT 1', 'ACT 2', 'Chapter 1'. The narrative flows seamlessly.
- Match the presentation structure: [PRESENTATION], [TITLE PROCLAMATION], followed by the continuous investigative narrative and final epilogue.
- Keep all sound effect markers [SFX: ...] exactly in place.
- Style: Corporate noir, investigative, clinical cynicism, devastating facts.
- Minimum 1,500 words. Provide ONLY the continuous narration text in English."""
        try:
            resp_en = generate_gemini_content(contents=prompt_en, preferred_model=model_name)
            expanded_en = resp_en.text.strip()
            if len(expanded_en.split()) > 500:
                data["narration"]["script_en"] = expanded_en
                print(f"[script] Guion en inglés adaptado exitosamente: {len(expanded_en.split())} palabras.")
        except Exception as e_en:
            print(f"[script] Error adaptando guion en inglés: {e_en}")

    # 2. Verificar escenas (OBLIGATORIO: target_scenes)
    scenes = data.get("scenes", [])
    if len(scenes) < target_scenes:
        print(f"[script] ESCENAS INSUFICIENTES DETECTADAS ({len(scenes)} de {target_scenes}). Generando desglose cinematográfico completo...")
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
                print(f"[script] Desglose de escenas completado: {len(new_scenes)} escenas generadas.")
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

    return harmonize_documentary_package(data)


def harmonize_documentary_package(data: dict) -> dict:
    """Garantiza al 100% que presentation, narration y scenes estén unificados sin duplicaciones.
    Reemplaza limpiamente cualquier intro residual en script_es por el Cold Open oficial único.
    """
    import re
    if not isinstance(data, dict):
        return data

    pres = data.get("presentation", {})
    narr = data.get("narration", {})

    p_hook_es = pres.get("hook_script_es", "").strip()
    p_proc_es = pres.get("title_proclamation_es", "").strip()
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
            title_line_end = script_es.find("\n", last_cold)
            if title_line_end == -1:
                title_line_end = last_cold + 80
            body = script_es[title_line_end:].strip()
            body = re.sub(r'^\s*[\.\s]+\s*', '', body)
            script_es = f"[PRESENTACIÓN - COLD OPEN]\n{p_hook_es}\n\n[PROCLAMACIÓN DEL TÍTULO]\n{p_proc_es}\n\n{body}"
            data["narration"]["script_es"] = script_es
            print("[script] [Armonizador]: Cold Open unificado y sincronizado con éxito en script_es.")
        else:
            script_es = f"[PRESENTACIÓN - COLD OPEN]\n{p_hook_es}\n\n[PROCLAMACIÓN DEL TÍTULO]\n{p_proc_es}\n\n{script_es}"
            data["narration"]["script_es"] = script_es

    script_en = narr.get("script_en", "").strip()
    p_hook_en = pres.get("hook_script_en", "").strip()
    p_proc_en = pres.get("title_proclamation_en", "").strip()
    if p_proc_en and not p_proc_en.endswith("."):
        p_proc_en += "."

    if script_en and p_hook_en and p_proc_en:
        all_occ_en = [m.start() for m in re.finditer(r'this is', script_en.lower())]
        cold_occ_en = [o for o in all_occ_en if o < 2500]
        if cold_occ_en:
            last_cold_en = cold_occ_en[-1]
            title_line_end_en = script_en.find("\n", last_cold_en)
            if title_line_end_en == -1:
                title_line_end_en = last_cold_en + 80
            body_en = script_en[title_line_end_en:].strip()
            body_en = re.sub(r'^\s*[\.\s]+\s*', '', body_en)
            data["narration"]["script_en"] = f"[PRESENTATION - COLD OPEN]\n{p_hook_en}\n\n[TITLE PROCLAMATION]\n{p_proc_en}\n\n{body_en}"
            print("[script] [Armonizador]: Cold Open unificado y sincronizado con éxito en script_en.")
        else:
            data["narration"]["script_en"] = f"[PRESENTATION - COLD OPEN]\n{p_hook_en}\n\n[TITLE PROCLAMATION]\n{p_proc_en}\n\n{script_en}"

    return data
