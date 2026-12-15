"""Catálogo Maestro de Temas Documentales — MONOPOLIO CERO.

Arquitectura Temática Multi-Formato (Documentales Largos 12-15 min & Shorts Virales 9:16).
9 Ramas Estratégicas de Alto Impacto:
1. Monopolios Cotidianos (Lo que tocas todos los días)
2. True Crime Corporativo & Fraudes Legendarios
3. Poder en la Sombra & Dinastías Ocultas
4. Guerra Psicológica & El Negocio de la Adicción
5. Geopolítica & Cuellos de Botella Mundiales
6. Inteligencia Artificial & Big Tech
7. Guerras Empresariales
8. Ascenso y Caída de Gigantes
9. Titanes & Innovación

SISTEMA DE TEMAS DINÁMICOS:
- Los temas estáticos están hardcodeados en _STATIC_CATALOG abajo.
- Los temas dinámicos (auto-generados por Gemini) se guardan en brain/dynamic_topics.json.
- CATALOG_TOPICS siempre contiene la unión de ambos (sin duplicados).
- refresh_catalog() genera ~10 temas nuevos basados en noticias actuales.
"""

import re
import json
import unicodedata
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
BRAIN_DIR = ROOT / "brain"
DYNAMIC_TOPICS_FILE = BRAIN_DIR / "dynamic_topics.json"

# Categorías y pillars válidos
VALID_CATEGORIES = [
    "Monopolios Cotidianos", "True Crime & Fraudes", "Poder en la Sombra & Dinastías",
    "Guerra Psicológica & Adicción", "Geopolítica & Cuellos de Botella",
    "Inteligencia Artificial & Big Tech", "Guerras Empresariales",
    "Ascenso y Caída de Gigantes", "Titanes & Innovación"
]
CATEGORY_TO_PILLAR = {
    "Monopolios Cotidianos": "cotidianos", "True Crime & Fraudes": "true_crime",
    "Poder en la Sombra & Dinastías": "dinastias", "Guerra Psicológica & Adicción": "adiccion",
    "Geopolítica & Cuellos de Botella": "geopolitica", "Inteligencia Artificial & Big Tech": "ia_tech",
    "Guerras Empresariales": "guerras_empresariales", "Ascenso y Caída de Gigantes": "ascenso_caida",
    "Titanes & Innovación": "titanes_innovacion"
}


def _load_dynamic_topics() -> list[dict]:
    """Carga temas dinámicos desde brain/dynamic_topics.json (si existe)."""
    if not DYNAMIC_TOPICS_FILE.exists():
        return []
    try:
        with open(DYNAMIC_TOPICS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_dynamic_topics(topics: list[dict]):
    """Guarda temas dinámicos en brain/dynamic_topics.json."""
    BRAIN_DIR.mkdir(parents=True, exist_ok=True)
    with open(DYNAMIC_TOPICS_FILE, "w", encoding="utf-8") as f:
        json.dump(topics, f, ensure_ascii=False, indent=2)


def _get_all_entity_keys(topics_list: list[dict]) -> set:
    """Extrae claves normalizadas de todas las entidades para detección de duplicados."""
    keys = set()
    for t in topics_list:
        ent = t.get("entity", "").lower().strip()
        # Normalizar: quitar acentos, espacios extra, separadores
        norm = unicodedata.normalize("NFD", ent)
        norm = "".join(c for c in norm if unicodedata.category(c) != "Mn")
        norm = re.sub(r"[^a-z0-9]+", " ", norm).strip()
        if norm:
            keys.add(norm)
            # También añadir partes individuales (para "FTX / Sam Bankman-Fried" → "ftx", "sam bankman fried")
            for part in re.split(r"[\\/,\-&]+", ent):
                part_clean = re.sub(r"[^a-z0-9]+", " ", part.strip().lower()).strip()
                if len(part_clean) >= 3:
                    keys.add(part_clean)
    return keys


def refresh_catalog(max_new: int = 10) -> int:
    """Auto-genera nuevos temas usando Gemini basándose en noticias actuales.
    
    - Consulta Gemini sobre escándalos corporativos, monopolios y tendencias actuales
    - Valida que no sean duplicados del catálogo existente
    - Los guarda en brain/dynamic_topics.json
    - Retorna la cantidad de temas nuevos añadidos
    
    Funciona tanto para Shorts como para documentales largos.
    """
    existing = list(_STATIC_CATALOG) + _load_dynamic_topics()
    existing_keys = _get_all_entity_keys(existing)
    existing_titles = set(t.get("title_es", "").lower().strip() for t in existing)

    try:
        from modules.script import generate_gemini_content
    except Exception:
        print("[catalog] ⚠️ No se pudo importar generate_gemini_content")
        return 0

    categories_str = ", ".join(VALID_CATEGORIES)
    prompt = f"""You are the editorial director of "Monopolio Cero", a Spanish-language YouTube channel about corporate monopolies, business scandals, and power structures.

Generate {max_new} NEW documentary topic ideas based on CURRENT NEWS and trending business stories.

RULES:
- Each topic must be about a REAL company, person, or industry
- Focus on: monopolies, scandals, price manipulation, corporate fraud, tech antitrust, pharma exploitation, geopolitical bottlenecks, corporate wars, rise-and-fall stories
- Topics must be VIRAL (shocking reveals, secret monopolies, corporate crimes)
- DO NOT repeat any of these entities already in our catalog: {', '.join(list(existing_keys)[:80])}

CATEGORIES (assign one per topic): {categories_str}

Return ONLY a valid JSON array. Each object must have exactly these fields:
{{
  "title_es": "Título viral en español (máximo 80 caracteres)",
  "title_en": "Viral English title",
  "entity": "Company/Person name",
  "category": "One of the categories listed above",
  "summary": "2-3 sentence summary in Spanish",
  "hook": "Hook de retención para documental largo (1 frase provocadora en español)",
  "short_hook": "Hook de 1 línea para Short viral (español)",
  "short_punchline": "Punchline devastador de cierre (español, 1 línea)"
}}

Respond with ONLY the JSON array, no markdown, no explanation."""

    try:
        resp = generate_gemini_content(contents=prompt, temperature=0.7)
        raw = resp.text.strip()
        # Limpiar posible markdown wrapping
        if raw.startswith("```"):
            raw = re.sub(r"^```\w*\n?", "", raw)
            raw = re.sub(r"\n?```$", "", raw)
        new_topics = json.loads(raw)
    except Exception as e:
        print(f"[catalog] ⚠️ Error generando temas con Gemini: {e}")
        return 0

    if not isinstance(new_topics, list):
        return 0

    # Validar y filtrar duplicados
    dynamic_existing = _load_dynamic_topics()
    all_keys = existing_keys | _get_all_entity_keys(dynamic_existing)
    added = 0

    for topic in new_topics:
        if not isinstance(topic, dict):
            continue
        # Validar campos requeridos
        if not all(k in topic for k in ["title_es", "title_en", "entity", "category"]):
            continue
        # Verificar categoría válida
        cat = topic.get("category", "")
        if cat not in VALID_CATEGORIES:
            # Intentar match parcial
            matched = False
            for vc in VALID_CATEGORIES:
                if cat.lower() in vc.lower() or vc.lower() in cat.lower():
                    topic["category"] = vc
                    matched = True
                    break
            if not matched:
                topic["category"] = "Titanes & Innovación"  # default
        # Asignar pillar
        topic["pillar"] = CATEGORY_TO_PILLAR.get(topic["category"], "titanes_innovacion")
        # Verificar no duplicado
        ent_norm = re.sub(r"[^a-z0-9]+", " ", topic["entity"].lower().strip()).strip()
        title_lower = topic.get("title_es", "").lower().strip()
        if ent_norm in all_keys or title_lower in existing_titles:
            continue
        # Marcar como auto-generado
        topic["source"] = "auto_gemini"
        topic["generated_at"] = datetime.now().isoformat()
        # Asegurar campos opcionales
        topic.setdefault("summary", "")
        topic.setdefault("hook", topic.get("short_hook", ""))
        topic.setdefault("short_hook", "")
        topic.setdefault("short_punchline", "")

        dynamic_existing.append(topic)
        all_keys.add(ent_norm)
        existing_titles.add(title_lower)
        added += 1

    if added > 0:
        _save_dynamic_topics(dynamic_existing)
        print(f"[catalog] ✅ {added} temas nuevos auto-generados y guardados en dynamic_topics.json")
        # Recargar CATALOG_TOPICS global
        _reload_catalog()
    else:
        print("[catalog] ℹ️ No se encontraron temas nuevos únicos")

    return added


def _reload_catalog():
    """Recarga CATALOG_TOPICS fusionando estáticos + dinámicos y aplicando el blindaje Ad-Safe de títulos virales."""
    global CATALOG_TOPICS
    from modules.viral_title_engine import sanitize_viral_text
    dynamic = _load_dynamic_topics()
    static_keys = _get_all_entity_keys(_STATIC_CATALOG)
    unique_dynamic = []
    for dt in dynamic:
        dt_key = re.sub(r"[^a-z0-9]+", " ", dt.get("entity", "").lower().strip()).strip()
        if dt_key and dt_key not in static_keys:
            unique_dynamic.append(dt)
            static_keys.add(dt_key)
    combined = list(_STATIC_CATALOG) + unique_dynamic
    for item in combined:
        if item.get("title_es"):
            item["title_es"] = sanitize_viral_text(item["title_es"], lang="es")
        if item.get("title_en"):
            item["title_en"] = sanitize_viral_text(item["title_en"], lang="en")
        if item.get("short_hook"):
            item["short_hook"] = sanitize_viral_text(item["short_hook"], lang="es")
    CATALOG_TOPICS = combined


_STATIC_CATALOG = [
    # =========================================================================
    # 0. BÓVEDA S-TIER: PODER OSCURO, ATRACOS AL SISTEMA & MISTERIOS FORENSES
    # (Fusión @MONOPOLIOCERO × @fern-tv / @Simplicissimus / @LEMMiNO / @Trash)
    # =========================================================================
    {
        "title_es": "Cómo 1 Sola Letra Salvó $1,000 Millones en la Reserva Federal 💸",
        "title_en": "How 1 Single Typo Saved $1 Billion at the Federal Reserve 💸",
        "entity": "Bangladesh Bank robbery",
        "category": "True Crime & Fraudes",
        "pillar": "true_crime",
        "tier": "S_TIER_VIRAL",
        "summary": "En febrero de 2016, el grupo de hackers norcoreano Lazarus infiltró el sistema SWIFT del Banco Central de Bangladés para vaciar 1.000 millones de dólares de la Reserva Federal de Nueva York. Solo un error al escribir la palabra 'Foundation' detuvo el mayor golpe financiero de la historia.",
        "hook": "Estuvieron a cinco letras mal escritas de vaciar mil millones de dólares de la bóveda más vigilada de la Reserva Federal sin disparar una sola bala.",
        "short_hook": "Un error de ortografía salvó a la Reserva Federal de perder mil millones de dólares en una noche.",
        "short_punchline": "Escribieron 'Fandango' en lugar de 'Foundation' y activaron la alarma del sistema SWIFT."
    },
    {
        "title_es": "El Billete de $100 Tan Perfecto Que Engañó a la Reserva Federal (Oficina 39) 💵",
        "title_en": "The $100 Bill So Flawless It Fooled the Federal Reserve (Room 39) 💵",
        "entity": "Room 39",
        "category": "Poder en la Sombra & Dinastías",
        "pillar": "dinastias",
        "tier": "S_TIER_VIRAL",
        "summary": "Dentro del tercer piso de un edificio blindado en Pionyang opera la Oficina 39: una organización estatal clandestina que imprime 'Superdólares' indetectables, trafica armas y opera flotas fantasma para financiar a la élite de Corea del Norte.",
        "hook": "Existe una oficina gubernamental secreta cuya única misión oficial es falsificar billetes de cien dólares tan perfectos que ni la Reserva Federal podía distinguirlos.",
        "short_hook": "En el tercer piso de un búnker en Pionyang existe la empresa más ilegal del planeta: la Habitación 39.",
        "short_punchline": "Así es como un país bloqueado del sistema bancario recauda miles de millones en efectivo cada año."
    },
    {
        "title_es": "La Bombilla de 1901 y el Acuerdo en Suiza Para Que Todo Dure 1,000 Horas 💡",
        "title_en": "The 1901 Lightbulb and the Swiss Agreement That Limited Lifespans to 1,000 Hours 💡",
        "entity": "Phoebus cartel",
        "category": "Monopolios Cotidianos",
        "pillar": "cotidianos",
        "tier": "S_TIER_VIRAL",
        "summary": "En la Navidad de 1924, Osram, Philips y General Electric firmaron en Suiza el pacto más lucrativo y cínico del siglo XX: multar a cualquier fábrica cuyas bombillas duraran más de 1.000 horas, naciendo la obsolescencia programada moderna.",
        "hook": "En una estación de bomberos de California hay una bombilla que lleva encendida desde 1901 sin apagarse, y es la prueba viviente de un pacto secreto firmado en Ginebra contra tu bolsillo.",
        "short_hook": "En 1924, los mayores fabricantes del mundo se reunieron en secreto para prohibir que las cosas duraran demasiado.",
        "short_punchline": "Redujeron la vida útil a la mitad por decreto y crearon el negocio infinito de la obsolescencia programada."
    },
    {
        "title_es": "Pegasus: El Software de $1,000M Que Entra a Cualquier Teléfono Sin Tocarlo 📱",
        "title_en": "Pegasus: The $1B Software That Accesses Any Phone With Zero Clicks 📱",
        "entity": "Pegasus (spyware)",
        "category": "Inteligencia Artificial & Big Tech",
        "pillar": "ia_tech",
        "tier": "S_TIER_VIRAL",
        "summary": "NSO Group creó el arma cibernética 'Zero-Click' definitiva: un software capaz de encender la cámara y el micrófono de cualquier iPhone o Android sin que el dueño toque un solo enlace, vendido a gobiernos de todo el mundo.",
        "hook": "No necesitas abrir un enlace ni contestar una llamada para que una corporación privada a diez mil kilómetros vea todo lo que enfoca la cámara de tu teléfono.",
        "short_hook": "Existe una empresa privada cuyo software puede encender el micrófono de tu teléfono sin que toques la pantalla.",
        "short_punchline": "Se llama Pegasus, cuesta millones por licencia y convirtió el espionaje de Estado en una industria privada."
    },
    {
        "title_es": "El Secreto del Teflón: La Molécula de DuPont Que Está en el 99% del Mundo 🧪",
        "title_en": "The Teflon Secret: How DuPont's Molecule Entered 99% of the World 🧪",
        "entity": "DuPont",
        "category": "Guerra Psicológica & Adicción",
        "pillar": "adiccion",
        "tier": "S_TIER_VIRAL",
        "summary": "Durante 50 años, DuPont supo en secreto que el compuesto C8 (PFOA) usado para fabricar el Teflón no se degradaba jamás en la naturaleza y se acumulaba en la sangre humana, hasta que un abogado corporativo destapó 110.000 páginas de archivos internos.",
        "hook": "Cuando los científicos buscaron muestras de sangre humana limpia para comparar los efectos de un químico industrial, tuvieron que usar sangre congelada de 1950 porque ya quedaba en el 99% de la humanidad.",
        "short_hook": "El 99% de los seres humanos vivos hoy tienen en su sangre una molécula sintética creada por una sola empresa.",
        "short_punchline": "DuPont conocía los estudios internos desde los años 60, pero el Teflón generaba mil millones al año."
    },
    {
        "title_es": "Cómo Abrieron la Bóveda de Diamantes Más Segura del Mundo con Laca de $3 💎",
        "title_en": "How the World's Safest Diamond Vault Was Opened With $3 Hairspray 💎",
        "entity": "Antwerp diamond heist",
        "category": "True Crime & Fraudes",
        "pillar": "true_crime",
        "tier": "S_TIER_VIRAL",
        "summary": "Diez capas de seguridad, radar Doppler, sensores sísmicos, llave de 100 millones de combinaciones y patrullas armadas. En 2003, Leonardo Notarbartolo y la 'Escuela de Turín' vaciaron 123 cajas fuertes del Centro Mundial de Diamantes de Amberes sin disparar una alarma.",
        "hook": "La bóveda tenía un radar Doppler, sensores térmicos y una cerradura con cien millones de combinaciones, pero fue derrotada con una lata de laca para el cabello y un trozo de poliestireno.",
        "short_hook": "Vaciaron la bóveda de diamantes más protegida del planeta usando una lata de laca para el pelo de tres dólares.",
        "short_punchline": "Se llevaron más de cien millones en diamantes sin cortar y el botín jamás volvió a aparecer."
    },
    {
        "title_es": "D.B. Cooper: El Hombre de Traje que Cobró $200.000, Saltó al Vacío y Derrotó al FBI",
        "title_en": "D.B. Cooper: The Only Unsolved Skyjacking Mystery in FBI History",
        "entity": "D. B. Cooper",
        "category": "True Crime & Fraudes",
        "pillar": "true_crime",
        "tier": "S_TIER_VIRAL",
        "summary": "El 24 de noviembre de 1971, un hombre educado con traje negro y gafas oscuras pidió un bourbon en un Boeing 727, cobró 200.000 dólares en billetes de veinte y saltó en paracaídas en medio de una tormenta helada. Tras 45 años y mil sospechosos, el FBI se rindió.",
        "hook": "Es el único pirata aéreo en la historia de los Estados Unidos que jamás fue capturado, y obligó a rediseñar físicamente todos los aviones comerciales del planeta.",
        "short_hook": "Pidió un whisky, cobró doscientos mil dólares en efectivo y saltó de un avión comercial en plena tormenta nocturna.",
        "short_punchline": "Tras cuarenta y cinco años buscando entre mil sospechosos, el FBI cerró el caso D.B. Cooper sin resolverlo."
    },
    {
        "title_es": "El Hombre que Salvó a la Humanidad a 50 Metros Bajo el Mar (Vasili Arkhipov y el B-59)",
        "title_en": "The Man Who Saved the World Inside a Dying Soviet Submarine (Vasili Arkhipov)",
        "entity": "Vasili Arkhipov",
        "category": "Geopolítica & Cuellos de Botella",
        "pillar": "geopolitica",
        "tier": "S_TIER_VIRAL",
        "summary": "El 27 de octubre de 1962, acorralado por once destructores estadounidenses, sin aire y a 50 grados de calor, el capitán del submarino soviético B-59 ordenó disparar un torpedo nuclear de 10 kilotones. Solo el voto de un hombre detuvo la Tercera Guerra Mundial.",
        "hook": "En octubre de 1962, dos de los tres oficiales necesarios para disparar un torpedo nuclear contra la flota de Estados Unidos ya habían dicho que sí.",
        "short_hook": "Estás vivo hoy gracias a que un solo oficial naval soviético se negó a girar su llave bajo el mar en 1962.",
        "short_punchline": "Vasili Arkhipov detuvo el lanzamiento de un torpedo nuclear cuando su submarino creía que la guerra ya había empezado."
    },
    {
        "title_es": "El Misterio del Vuelo MH370: Qué Ocurrió Realmente en la Cabina del Boeing 777",
        "title_en": "The Mystery of Flight MH370: Forensic Reconstruction of the Vanished Boeing 777",
        "entity": "Malaysia Airlines Flight 370",
        "category": "Geopolítica & Cuellos de Botella",
        "pillar": "geopolitica",
        "tier": "S_TIER_VIRAL",
        "summary": "Un Boeing 777 con 239 personas —incluyendo 20 especialistas de élite en semiconductores de Freescale— apagó sus transpondedores exactamente en la frontera entre dos radares, dio un giro militar táctico y voló en silencio durante 7 horas hacia la nada.",
        "hook": "Treinta y nueve minutos después de despegar, alguien dentro de la cabina apagó los sistemas de rastreo en el punto ciego exacto entre dos países y ejecutó una maniobra de piloto experto.",
        "short_hook": "El avión más avanzado de su época no cayó por accidente: alguien apagó sus radares y lo pilotó durante siete horas en la oscuridad.",
        "short_punchline": "Un solo satélite captó siete pulsos electrónicos silenciosos que revelaron la ruta imposible del vuelo MH370."
    },
    {
        "title_es": "La Billetera Fantasma de $70,000 Millones: ¿Por Qué Satoshi Nakamoto Jamás Tocó su Fortuna?",
        "title_en": "The $70 Billion Ghost Wallet: Why Satoshi Nakamoto Vanished Forever",
        "entity": "Satoshi Nakamoto",
        "category": "Inteligencia Artificial & Big Tech",
        "pillar": "ia_tech",
        "tier": "S_TIER_VIRAL",
        "summary": "Creó una red financiera de un billón de dólares, minó 1.1 millones de Bitcoins en silencio y el 26 de abril de 2011 envió su último correo electrónico antes de esfumarse para siempre, dejando intacta una fortuna de 70.000 millones de dólares a la vista de todo el mundo.",
        "hook": "A la vista de todo el planeta existe una cuenta con más de setenta mil millones de dólares que nadie ha tocado ni un solo centavo desde el año 2010.",
        "short_hook": "Imagina tener setenta mil millones de dólares en una cuenta pública y desaparecer sin gastar un solo dólar.",
        "short_punchline": "Si una sola moneda de la billetera original de Satoshi Nakamoto se moviera hoy, colapsaría el mercado mundial en minutos."
    },
    {
        "title_es": "Cicada 3301: El Enigma Criptográfico Más Oscuro de la Historia de Internet",
        "title_en": "Cicada 3301: Inside the Internet's Most Mysterious Secret Recruitment Puzzle",
        "entity": "Cicada 3301",
        "category": "Inteligencia Artificial & Big Tech",
        "pillar": "ia_tech",
        "tier": "S_TIER_VIRAL",
        "summary": "El 4 de enero de 2012 apareció una imagen negra con una cigarra buscando 'individuos altamente inteligentes'. Lo que parecía un juego escondía esteganografía militar, literatura maya, teléfonos públicos físicos en 14 ciudades del planeta y un libro rúnico aún sin descifrar.",
        "hook": "Para superar la tercera fase del acertijo, los participantes tuvieron que salir de sus casas a medianoche y buscar códigos QR pegados en postes de luz reales en Varsovia, Seúl, París y Seattle simultáneamente.",
        "short_hook": "En 2012, una organización anónima colocó teléfonos públicos y códigos físicos en catorce países al mismo tiempo para reclutar genios.",
        "short_punchline": "Quienes resolvieron el enigma final de Cicada 3301 firmaron silencio absoluto y jamás volvieron a hablar en público."
    },
    {
        "title_es": "Aladdin de BlackRock: El Superordenador Secreto que Vigila $21 Billones de la Economía Mundial",
        "title_en": "BlackRock's Aladdin: The Secret Supercomputer Controlling $21 Trillion",
        "entity": "BlackRock",
        "category": "Poder en la Sombra & Dinastías",
        "pillar": "dinastias",
        "tier": "S_TIER_VIRAL",
        "summary": "En centros de datos búnker en el estado de Washington corre Aladdin, la inteligencia artificial financiera de BlackRock que gestiona el riesgo de 21 billones de dólares —más que el PIB de Estados Unidos—, decidiendo en milisegundos el destino de bancos, pensiones y países.",
        "hook": "Un solo sistema informático privado supervisa hoy más dinero que el Producto Interno Bruto de Estados Unidos y la Unión Europea combinados.",
        "short_hook": "El verdadero cerebro de Wall Street no es un banquero humano: es una supercomputadora llamada Aladdin.",
        "short_punchline": "Pertenece a BlackRock y vigila en tiempo real veintiún billones de dólares de la economía global."
    },
    {
        "title_es": "Operación Rubicón (Crypto AG): La Empresa Suiza de Cifrado que en Secreto Pertenecía a la CIA",
        "title_en": "Operation Rubicon (Crypto AG): The Swiss Encryption Company Secretly Owned by the CIA",
        "entity": "Crypto AG",
        "category": "Inteligencia Artificial & Big Tech",
        "pillar": "ia_tech",
        "tier": "S_TIER_VIRAL",
        "badge": "🔥 S-TIER VIRAL",
        "summary": "Durante más de 50 años, 120 gobiernos del mundo pagaron millones a la empresa suiza Crypto AG para proteger sus secretos militares y diplomáticos, sin saber que la compañía había sido comprada en secreto por la CIA y el espionaje alemán para leer todos sus mensajes en tiempo real.",
        "hook": "Más de cien gobiernos pagaron millones de dólares por máquinas suizas para cifrar sus secretos de Estado, sin saber que el dueño oculto de la fábrica era la propia CIA.",
        "short_hook": "Durante cincuenta años, ciento veinte países le compraron sus máquinas de cifrado secreto directamente a la CIA sin saberlo.",
        "short_punchline": "Se llamó Operación Rubicón: el golpe de inteligencia electrónica más rentable de todo el siglo XX."
    },
    {
        "title_es": "Stuxnet (Operación Juegos Olímpicos): El Virus Secreto que Destruyó 1.000 Centrifugadoras Nucleares",
        "title_en": "Stuxnet (Operation Olympic Games): The Secret Cyberweapon That Destroyed a Nuclear Plant",
        "entity": "Stuxnet",
        "category": "Guerras Empresariales",
        "pillar": "guerras_empresariales",
        "tier": "S_TIER_VIRAL",
        "badge": "🔥 S-TIER VIRAL",
        "summary": "La primera arma cibernética de la historia capaz de destruir infraestructura física: un gusano informático infiltrado mediante memorias USB en la planta subterránea de Natanz que hacía girar las centrifugadoras nucleares hasta reventarlas mientras reproducía grabaciones falsas de normalidad en los monitores.",
        "hook": "Mientras las pantallas de la sala de control mostraban que todo funcionaba a la perfección, al otro lado del cristal blindado mil turbinas nucleares se estaban despedazando solas.",
        "short_hook": "Un código oculto en una memoria USB logró destruir mil centrifugadoras nucleares bajo tierra sin disparar un solo misil.",
        "short_punchline": "Stuxnet engañaba a los sensores de seguridad mientras aceleraba los rotores hasta hacerlos estallar en silencio."
    },
    {
        "title_es": "El Robo Industrial del Siglo (Caso Enercon): Cuando una Red de Espionaje Robó Patentes para un Rival",
        "title_en": "The Enercon Espionage Affair: When Intelligence Satellites Stole Corporate Secrets for a Rival",
        "entity": "Enercon",
        "category": "Guerras Empresariales",
        "pillar": "guerras_empresariales",
        "tier": "S_TIER_VIRAL",
        "badge": "🔥 S-TIER VIRAL",
        "summary": "En los años 90, el ingeniero alemán Aloys Wobben desarrolló la turbina eólica más avanzada del planeta en Enercon, pero cuando intentó entrar al mercado estadounidense descubrió que su competidor Kenetech ya había patentado exactamente su diseño secreto tras una interceptación de la red ECHELON.",
        "hook": "Imagina inventar una tecnología revolucionaria en secreto dentro de tu laboratorio y descubrir que otra empresa al otro lado del océano ya patentó tus planos palabra por palabra.",
        "short_hook": "Una empresa alemana intentó vender su invento en Estados Unidos y descubrió que su rival ya había patentado sus planos secretos.",
        "short_punchline": "Un informe del Parlamento Europeo reveló que la red de satélites ECHELON había interceptado sus comunicaciones internas."
    },
    {
        "title_es": "La Conspiración del Tranvía: Cómo General Motors Compró y Destruyó el Transporte Público de 45 Ciudades",
        "title_en": "The Great Streetcar Scandal: How General Motors Secretly Bought and Destroyed Public Transit",
        "entity": "General Motors streetcar conspiracy",
        "category": "Guerras Empresariales",
        "pillar": "guerras_empresariales",
        "tier": "S_TIER_VIRAL",
        "badge": "🔥 S-TIER VIRAL",
        "summary": "Entre 1936 y 1950, General Motors, Firestone y Standard Oil crearon la empresa fachada National City Lines para comprar las redes de tranvías eléctricos de 45 grandes ciudades de EE. UU., arrancar los rieles, quemar los vagones y obligar a millones de personas a comprar automóviles y gasolina.",
        "hook": "Hace ochenta años podías cruzar casi cualquier ciudad de Estados Unidos en tranvía eléctrico barato, hasta que una empresa fantasma los compró todos solo para prenderles fuego.",
        "short_hook": "General Motors, Firestone y Standard Oil se unieron en secreto para comprar los tranvías de cuarenta y cinco ciudades y destruirlos.",
        "short_punchline": "Cuando el tribunal federal los declaró culpables de monopolio, la multa fue de apenas cinco mil dólares."
    },
    {
        "title_es": "El Pacto Secreto del Azúcar: Cómo Pagaron a Científicos de Harvard en 1967 para Culpar a la Grasa",
        "title_en": "The 1967 Sugar Conspiracy: How the Sugar Cartel Paid Scientists to Blame Fat",
        "entity": "Sugar Research Foundation",
        "category": "Monopolios Cotidianos",
        "pillar": "cotidianos",
        "tier": "S_TIER_VIRAL",
        "badge": "🔥 S-TIER VIRAL",
        "summary": "Documentos internos descubiertos 50 años después revelaron el 'Proyecto 226': la Sugar Research Foundation pagó en secreto el equivalente a 50.000 dólares a tres investigadores de Harvard en 1967 para publicar un estudio manipulado que absolvía al azúcar de las enfermedades cardíacas y culpaba exclusivamente a las grasas.",
        "hook": "Toda la pirámide alimenticia con la que creciste nació en 1967 cuando un cártel industrial compró en silencio la firma de tres científicos de Harvard.",
        "short_hook": "En 1967, el lobby del azúcar pagó en secreto a tres científicos de Harvard para borrar al azúcar como causa de los infartos.",
        "short_punchline": "Cambiaron la dieta de todo el planeta durante cincuenta años con un solo estudio comprado."
    },
    {
        "title_es": "El Hombre que Envenenó la Atmósfera por Dinero: Thomas Midgley Jr. y la Mentira del Plomo",
        "title_en": "The Man Who Poisoned the World for Profit: Thomas Midgley Jr. and the Leaded Gas Cartel",
        "entity": "Thomas Midgley Jr.",
        "category": "Guerra Psicológica & Adicción",
        "pillar": "adiccion",
        "tier": "S_TIER_VIRAL",
        "badge": "🔥 S-TIER VIRAL",
        "summary": "General Motors y Standard Oil sabían desde 1923 que el plomo era neurotóxico, pero crearon Ethyl Corporation y llamaron a su aditivo 'Ethyl' para ocultar la palabra plomo, inhalándolo en ruedas de prensa mientras envenenaban la atmósfera y reducían el coeficiente intelectual de generaciones enteras.",
        "hook": "Para convencer a los periodistas de que su nuevo combustible no era tóxico, su inventor se lavó las manos con plomo líquido frente a las cámaras justo después de pasar meses hospitalizado por envenenamiento.",
        "short_hook": "Una sola corporación redujo el coeficiente intelectual de millones de personas durante medio siglo solo para poder patentar la gasolina.",
        "short_punchline": "Ocultaron la palabra plomo bajo la marca comercial Ethyl y recaudaron miles de millones mientras envenenaban el aire."
    },
    {
        "title_es": "Los Archivos Quemados de MKUltra: El Proyecto Financiero y Psicológico Más Oscuro de la Guerra Fría",
        "title_en": "The Burned Files of MKUltra: Inside the Cold War's Darkest Mind Control Program",
        "entity": "MKUltra",
        "category": "Guerra Psicológica & Adicción",
        "pillar": "adiccion",
        "tier": "S_TIER_VIRAL",
        "badge": "🔥 S-TIER VIRAL",
        "summary": "En 1973, el director de la CIA ordenó destruir todas las cintas y documentos de los 149 subproyectos de MKUltra, pero un error burocrático dejó 20.000 páginas financieras intactas en un almacén de presupuestos, destapando cómo 80 instituciones y universidades operaron experimentos encubiertos.",
        "hook": "Creyeron haber borrado cada rastro del programa en 1973, pero olvidaron destruir siete cajas de recibos contables guardadas en otro edificio.",
        "short_hook": "La verdad sobre el proyecto MKUltra solo se descubrió porque alguien olvidó quemar siete cajas de facturas contables en 1973.",
        "short_punchline": "Esos recibos revelaron ochenta instituciones fachada y ciento cuarenta y nueve experimentos secretos financiados con fondos negros."
    },
    {
        "title_es": "Proyecto Azorian: El Barco Minero Falso de Howard Hughes que la CIA Usó para Robar un Submarino Soviético",
        "title_en": "Project Azorian: How Howard Hughes and the CIA Built a Fake Ship to Steal a Soviet Submarine",
        "entity": "Project Azorian",
        "category": "Geopolítica & Cuellos de Botella",
        "pillar": "geopolitica",
        "tier": "S_TIER_VIRAL",
        "badge": "🔥 S-TIER VIRAL",
        "summary": "En 1974, cuando el submarino nuclear soviético K-129 se hundió a 5.000 metros en el Pacífico, la CIA convenció al multimillonario Howard Hughes de fingir que buscaba minerales en el fondo del mar para construir el Glomar Explorer: un buque con una garra mecánica gigante diseñado para levantar el submarino entero.",
        "hook": "Todo el mundo creyó que el multimillonario más excéntrico de Estados Unidos había perdido la cabeza buscando piedras en el fondo del océano, pero su barco era en realidad una garra gigante de la CIA.",
        "short_hook": "En 1974, la CIA usó a un multimillonario como fachada para construir un barco gigante y robar un submarino nuclear del fondo del mar.",
        "short_punchline": "Bajaron una garra de acero a cinco kilómetros de profundidad frente a las narices de la flota soviética."
    },
    {
        "title_es": "El Banco Más Peligroso de la Historia (BCCI): La Bóveda Clandestina de Espías, Reyes y Carteles",
        "title_en": "The Dirtiest Bank in History (BCCI): The Secret Vault of Spies, Cartels and Presidents",
        "entity": "Bank of Credit and Commerce International",
        "category": "Poder en la Sombra & Dinastías",
        "pillar": "dinastias",
        "tier": "S_TIER_VIRAL",
        "badge": "🔥 S-TIER VIRAL",
        "summary": "En su apogeo, el BCCI tenía oficinas en 78 países y activos de 20.000 millones de dólares, pero los investigadores descubrieron que no era un banco ordinario: tenía su propia red de inteligencia ('La Red Negra'), sobornaba bancos centrales y movía dinero simultáneamente para la CIA, Abu Nidal, Noriega y cárteles globales.",
        "hook": "No era un banco que cometía delitos: era una agencia de inteligencia clandestina con setenta y ocho sucursales disfrazada de banco internacional.",
        "short_hook": "Existió un banco de veinte mil millones de dólares que tenía su propio ejército privado y lavaba dinero para espías y dictadores a la vez.",
        "short_punchline": "Cuando el BCCI colapsó en 1991, destapó la mayor red de cuentas secretas de la historia financiera moderna."
    },
    {
        "title_es": "El Banquero que Apareció Bajo el Puente de Londres: Roberto Calvi y el Agujero de $1,300 Millones",
        "title_en": "The Banker Under Blackfriars Bridge: Roberto Calvi and the $1.3 Billion Vatican Bank Scandal",
        "entity": "Roberto Calvi",
        "category": "True Crime & Fraudes",
        "pillar": "true_crime",
        "tier": "S_TIER_VIRAL",
        "badge": "🔥 S-TIER VIRAL",
        "summary": "El 18 de junio de 1982, Roberto Calvi, presidente del Banco Ambrosiano, apareció colgado bajo el puente de Blackfriars en Londres con cinco ladrillos en los bolsillos y 14.000 dólares en efectivo, horas después de que su secretaria cayera del cuarto piso de la sede del banco en Milán.",
        "hook": "Apareció bajo un puente de Londres con los bolsillos llenos de ladrillos y billetes de tres países distintos justo cuando iba a revelar dónde estaban mil trescientos millones de dólares desaparecidos.",
        "short_hook": "El presidente del mayor banco privado de Italia apareció bajo un puente de Londres con ladrillos en los bolsillos y un secreto de mil millones.",
        "short_punchline": "El colapso del Banco Ambrosiano expuso una red de empresas fantasma que conectaba a la logia P2 con la alta finanza europea."
    
    },

    # =========================================================================
    # 1. MONOPOLIOS COTIDIANOS (Lo que compras y usas a diario)
    # =========================================================================
    {
        "title_es": "El Cártel de la Cerveza: El Conglomerado que Controla lo que Bebes",
        "title_en": "The Beer Cartel: The Giant That Controls What You Drink",
        "entity": "AB InBev",
        "category": "Monopolios Cotidianos",
        "pillar": "cotidianos",
        "summary": "Corona, Budweiser, Stella Artois, Modelo, Brahma y más de 500 marcas pertenecen a una sola corporación que compra a la competencia y controla los bares del mundo.",
        "hook": "Crees que tienes libertad de elección cuando vas a un bar, pero el 80% de las cervezas más vendidas del planeta tienen el mismo dueño.",
        "short_hook": "¿Sabías que no eliges qué cerveza tomas?",
        "short_punchline": "No es variedad, es la ilusión del libre mercado."
    },
    {
        "title_es": "El Monopolio de la Vista: Por Qué Luxottica Cobra un 1.000% Más por tus Lentes",
        "title_en": "The Eye Monopoly: Why Luxottica Overcharges 1,000% for Eyeglasses",
        "entity": "Luxottica",
        "category": "Monopolios Cotidianos",
        "pillar": "cotidianos",
        "summary": "Ray-Ban, Oakley, Chanel, Prada y las mayores ópticas de los centros comerciales pertenecen al mismo conglomerado italiano que fija precios con márgenes del 1.000%.",
        "hook": "Crees que tienes decenas de marcas de diseñador para elegir, pero el 80% de los lentes del mundo salen de la misma fábrica en Italia.",
        "short_hook": "Tus lentes de marca cuestan 20 dólares fabricarlos, pero pagas 300.",
        "short_punchline": "Luxottica es dueña de la montura, la tienda y la aseguradora."
    },
    {
        "title_es": "Ticketmaster y Live Nation: La Mafia Legal de la Música en Vivo",
        "title_en": "Ticketmaster and Live Nation: The Live Music Cartel",
        "entity": "Ticketmaster / Live Nation",
        "category": "Monopolios Cotidianos",
        "pillar": "cotidianos",
        "summary": "Controlan los estadios, la venta de entradas y los contratos de los artistas. Tarifas abusivas de servicio y reventa legal que convirtieron un concierto en un lujo inalcanzable.",
        "hook": "No puedes comprar una entrada para ver a tu artista favorito sin pagarle un peaje abusivo a la empresa más odiada de la industria musical.",
        "short_hook": "¿Por qué las entradas a conciertos son ridículamente caras?",
        "short_punchline": "Si una sola empresa controla al artista, el estadio y la taquilla, tú siempre pierdes."
    },
    {
        "title_es": "El Cártel Phoebus: La Conspiración Secreta de las Bombillas",
        "title_en": "The Phoebus Cartel: The Secret Lightbulb Conspiracy",
        "entity": "Cártel Phoebus",
        "category": "Monopolios Cotidianos",
        "pillar": "cotidianos",
        "summary": "En 1924, los principales fabricantes del mundo se reunieron en Ginebra para obligar a que las bombillas duraran menos tiempo, inventando la obsolescencia programada.",
        "hook": "En una estación de bomberos de California hay una bombilla que lleva 120 años encendida. En 1924, los fabricantes decidieron prohibir que eso volviera a pasar.",
        "short_hook": "Tus bombillas están diseñadas para romperse a propósito.",
        "short_punchline": "El Cártel Phoebus multaba a los fabricantes cuyas bombillas duraban demasiado."
    },
    {
        "title_es": "El Arquitecto del Sabor y Olor: El Laboratorio Secreto de Givaudan",
        "title_en": "The Secret Architect of Taste: Givaudan & Firmenich",
        "entity": "Givaudan / Firmenich",
        "category": "Monopolios Cotidianos",
        "pillar": "cotidianos",
        "summary": "Dos corporaciones en Suiza diseñan en secreto las moléculas del sabor de tus snacks, refrescos y comidas rápidas, así como el aroma de los perfumes de lujo y detergentes.",
        "hook": "Casi cada olor y sabor que experimentas desde que despiertas hasta que te duermes fue sintetizado por el mismo laboratorio secreto en Ginebra.",
        "short_hook": "El olor de tu perfume favorito y el sabor de tus papitas vienen del mismo sitio.",
        "short_punchline": "Ellos no venden comida ni perfumes: venden adicción química."
    },
    {
        "title_es": "El Monopolio de la Comida: Las 4 Familias que Controlan el Grano Mundial",
        "title_en": "The Grain Monopoly: The Four Families Behind the World's Food",
        "entity": "Cargill / ABCD Group",
        "category": "Monopolios Cotidianos",
        "pillar": "cotidianos",
        "summary": "ADM, Bunge, Cargill y Louis Dreyfus controlan el 75% del comercio global de cereales y granos, decidiendo el precio del pan, la carne y el aceite sin cotizar en bolsa.",
        "hook": "No cotizan en bolsa, no publican informes y casi nadie conoce sus nombres, pero controlan casi cada caloría que llega a tu plato.",
        "short_hook": "Cuatro familias privadas deciden el precio de lo que comes a diario.",
        "short_punchline": "El monopolio del hambre opera en total oscuridad."
    },

    # =========================================================================
    # 2. TRUE CRIME CORPORATIVO & FRAUDES LEGENDARIOS
    # =========================================================================
    {
        "title_es": "Theranos y Elizabeth Holmes: La Mayor Estafa de Silicon Valley",
        "title_en": "Theranos & Elizabeth Holmes: Silicon Valley's Greatest Fraud",
        "entity": "Theranos",
        "category": "True Crime & Fraudes",
        "pillar": "true_crime",
        "summary": "Cómo una joven de 19 años falsificó análisis de sangre, engañó a generales, secretarios de Estado y magnates con una máquina que nunca funcionó.",
        "hook": "Prometía detectar cientos de enfermedades con una sola gota de sangre. Terminó engañando a expresidentes con análisis de sangre falsificados.",
        "short_hook": "La mujer que engañó a multimillonarios con una máquina de mentiras.",
        "short_punchline": "En Silicon Valley, fingir hasta lograrlo puede llevarte directo a la cárcel."
    },
    {
        "title_es": "Wirecard: El Monstruo Financiero que Engañó a Alemania y a los Espías",
        "title_en": "Wirecard: The German Financial Fraud and the Fugitive COO",
        "entity": "Wirecard",
        "category": "True Crime & Fraudes",
        "pillar": "true_crime",
        "summary": "El titán fintech alemán que infló sus cuentas con 2.000 millones de euros inexistentes en bancos de Filipinas mientras espiaba a periodistas y huía hacia Moscú.",
        "hook": "Era la joya tecnológica de Alemania hasta que descubrieron que dos mil millones de euros en sus cuentas bancarias simplemente no existían.",
        "short_hook": "Dos mil millones de euros desaparecieron en el aire con un clic.",
        "short_punchline": "Su director de operaciones huyó en un avión privado y hoy vive protegido en Rusia."
    },
    {
        "title_es": "Enron: Los Ejecutivos que Apagaban Ciudades para Hacerse Ricos",
        "title_en": "Enron: The Executives Who Turned Off Power Grids for Profit",
        "entity": "Enron Corporation",
        "category": "True Crime & Fraudes",
        "pillar": "true_crime",
        "summary": "La mayor estafa de Wall Street: manipulaban el suministro eléctrico de California provocando apagones deliberados para disparar las tarifas y burlarse de las víctimas.",
        "hook": "Los ejecutivos de Enron se reían en llamadas grabadas mientras dejaban sin electricidad a millones de familias para ganar millones en la bolsa.",
        "short_hook": "Apagaban la luz de un estado entero para inflar sus bonos millonarios.",
        "short_punchline": "La codicia pura corporativa documentada en audios reales."
    },
    {
        "title_es": "WeWork y Adam Neumann: La Secta Inmobiliaria de 47 Billones de Dólares",
        "title_en": "WeWork & Adam Neumann: The $47 Billion Real Estate Cult",
        "entity": "WeWork",
        "category": "True Crime & Fraudes",
        "pillar": "true_crime",
        "summary": "Alquilar oficinas presentado como una revolución espiritual para 'elevar la conciencia del mundo': la vorágine de fiestas, tequila y el colapso financiero de SoftBank.",
        "hook": "Logró convencer a Wall Street de que una empresa de alquiler de escritorios valía 47.000 millones de dólares antes de estrellarse contra el suelo.",
        "short_hook": "Cómo un hombre con aires de mesías quemó 40 billones de dólares.",
        "short_punchline": "La empresa quebró, pero su fundador se fue con mil millones en el bolsillo."
    },
    {
        "title_es": "Bailarinas, Sobornos y Fentanilo: El Crimen de Insys Therapeutics",
        "title_en": "SubSys & Kickbacks: The True Crime of Insys Therapeutics",
        "entity": "Insys Therapeutics",
        "category": "True Crime & Fraudes",
        "pillar": "true_crime",
        "summary": "John Kapoor contrató estríperes y pagó sobornos a médicos para recetar un spray de fentanilo 50 veces más potente que la heroína a pacientes que ni tenían cáncer.",
        "hook": "Un multimillonario convirtió un anestésico letal contra el dolor del cáncer en un negocio millonario a costa de miles de vidas inocentes.",
        "short_hook": "Sobornos, fiestas y fentanilo: la mafia farmacéutica al descubierto.",
        "short_punchline": "El primer multimillonario farmacéutico en ser condenado por crimen organizado."
    },
    {
        "title_es": "FTX y Sam Bankman-Fried: El Robo de 8.000 Millones de Dólares",
        "title_en": "FTX & Sam Bankman-Fried: The $8 Billion Crypto Heist",
        "entity": "FTX / Alameda Research",
        "category": "True Crime & Fraudes",
        "pillar": "true_crime",
        "summary": "El supuesto genio altruista en camiseta y bermudas que financió políticos y atletas mientras desviaba miles de millones de sus clientes para apostar en secreto.",
        "hook": "Se presentaba como el multimillonario que donaría toda su fortuna, mientras transfería en secreto los fondos de sus usuarios a su fondo privado.",
        "short_hook": "El chico prodigio que robó 8.000 millones de dólares en pijamas.",
        "short_punchline": "El mayor fraude con criptomonedas terminó con una condena de 25 años."
    },

    # =========================================================================
    # 3. PODER EN LA SOMBRA & DINASTÍAS OCULTAS
    # =========================================================================
    {
        "title_es": "De Beers y la Gran Mentira de los Diamantes",
        "title_en": "De Beers and the Great Diamond Illusion",
        "entity": "De Beers Cartel",
        "category": "Poder en la Sombra & Dinastías",
        "pillar": "dinastias",
        "summary": "Los diamantes no son raros ni escasos. De Beers acaparó las minas, controló el suministro y convenció al planeta de que el amor se mide en quilates.",
        "hook": "El valor de un anillo de compromiso no es una tradición milenaria; fue una campaña de marketing de 1938 para rescatar a un monopolio en quiebra.",
        "short_hook": "Los diamantes no valen nada: te vendieron una mentira perfecta.",
        "short_punchline": "De Beers creó la escasez artificial más rentable de la historia."
    },
    {
        "title_es": "Purdue Pharma y la Dinastía Sackler: La Fábrica de la Epidemia",
        "title_en": "Purdue Pharma & The Sackler Dynasty: The Opioid Machine",
        "entity": "Purdue Pharma / Familia Sackler",
        "category": "Poder en la Sombra & Dinastías",
        "pillar": "dinastias",
        "summary": "Comercializaron OxyContin como un calmante milagroso 'no adictivo', sobornaron a reguladores y generaron una crisis nacional que dejó más de 500.000 muertes.",
        "hook": "Donaban millones a museos para lavar su apellido, mientras su empresa provocaba la peor crisis de sobredosis en la historia de Norteamérica.",
        "short_hook": "La familia multimillonaria que financió museos con una droga letal.",
        "short_punchline": "Ganaron 35.000 millones vendiendo una adicción letal en farmacias."
    },
    {
        "title_es": "McKinsey & Company: Los Asesores Secretos del Poder Mundial",
        "title_en": "McKinsey & Company: The Secret Puppeteers of Global Power",
        "entity": "McKinsey & Company",
        "category": "Poder en la Sombra & Dinastías",
        "pillar": "dinastias",
        "summary": "La firma de consultoría más influyente del mundo: asesoran a gobiernos autoritarios, farmacéuticas y petroleras, diseñando recortes masivos sin asumir culpa.",
        "hook": "No tienen oficinas con letreros ni productos físicos, pero sus consultores han redactado los planes más oscuros de las mayores corporaciones y gobiernos.",
        "short_hook": "La empresa secreta que le dice a los presidentes qué hacer.",
        "short_punchline": "Cuando un gobierno despide a miles o una empresa sube precios, McKinsey estuvo detrás."
    },
    {
        "title_es": "BlackRock y Aladdin: El Algoritmo que Controla 20 Billones de Dólares",
        "title_en": "BlackRock & Aladdin: The 20 Trillion Dollar Algorithm",
        "entity": "BlackRock",
        "category": "Poder en la Sombra & Dinastías",
        "pillar": "dinastias",
        "summary": "Larry Fink y la supercomputadora Aladdin que calcula el riesgo y guía las inversiones de bancos centrales, fondos de pensiones y gobiernos de todo el mundo.",
        "hook": "Un solo sistema informático en Manhattan monitorea más dinero que el producto interno bruto combinado de Estados Unidos y China.",
        "short_hook": "El algoritmo que controla más dinero que el PIB de EE.UU. y China juntos.",
        "short_punchline": "BlackRock no es un banco: es el dueño silencioso de Wall Street."
    },
    {
        "title_es": "Nestlé y la Guerra del Agua Potable",
        "title_en": "Nestlé and the Secret War for Global Drinking Water",
        "entity": "Nestlé Waters",
        "category": "Poder en la Sombra & Dinastías",
        "pillar": "dinastias",
        "summary": "Compran manantiales públicos por fracciones de centavo en comunidades desérticas, embotellan el agua y la revenden con márgenes superiores al 1.000%.",
        "hook": "Un expresidente de Nestlé declaró en video que el acceso al agua potable no debería ser considerado un derecho humano universal.",
        "short_hook": "¿El agua debería ser un derecho o una mercancía privada?",
        "short_punchline": "Nestlé extrae millones de litros casi gratis y te los vende en plástico."
    },
    {
        "title_es": "Vitol: Los Señores del Petróleo que Nadie Conoce",
        "title_en": "Vitol: The Invisible Oil Kings of the World",
        "entity": "Vitol Group",
        "category": "Poder en la Sombra & Dinastías",
        "pillar": "dinastias",
        "summary": "Mueven más de 8 millones de barriles de crudo diarios y facturan más de 400.000 millones de dólares sin que el 99% de los ciudadanos sepa quiénes son.",
        "hook": "Facturan más dinero que Apple o Microsoft, pero su sede principal en Róterdam ni siquiera tiene un logotipo en la puerta de entrada.",
        "short_hook": "La empresa petrolera más rica del mundo no tiene estaciones de servicio.",
        "short_punchline": "Mueven los barcos que deciden si hoy tienes combustible o no."
    },

    # =========================================================================
    # 4. GUERRA PSICOLÓGICA & EL NEGOCIO DE LA ADICCIÓN
    # =========================================================================
    {
        "title_es": "El Monopolio del Amor: Por Qué Match Group Quiere que Sigas Soltero",
        "title_en": "The Love Monopoly: Why Match Group Keeps You Single",
        "entity": "Match Group (Tinder, Hinge, OkCupid)",
        "category": "Guerra Psicológica & Adicción",
        "pillar": "adiccion",
        "summary": "Son dueños de Tinder, Hinge, OkCupid y Plenty of Fish. Si encuentras pareja estable, pierden un cliente; su algoritmo está diseñado para dar dopamina y cobrar suscripciones.",
        "hook": "Si una sola compañía es dueña de todas las aplicaciones de citas del mercado, el peor negocio posible para ellos es que encuentres el amor de tu vida.",
        "short_hook": "Tinder no quiere que te enamores: este es su algoritmo secreto.",
        "short_punchline": "Un usuario soltero y frustrado vale 30 dólares al mes."
    },
    {
        "title_es": "El Algoritmo de TikTok: La Guerra Cognitiva de ByteDance",
        "title_en": "TikTok's Algorithm: ByteDance's Cognitive Warfare",
        "entity": "ByteDance / TikTok",
        "category": "Guerra Psicológica & Adicción",
        "pillar": "adiccion",
        "summary": "En China, la versión Douyin promueve ciencia, matemáticas y valores patrióticos; en Occidente, el algoritmo premia el baile viral, la polarización y la pérdida de atención.",
        "hook": "No es solo una red social de videos cortos: es el motor de retención neuronal más sofisticado y peligroso jamás construido por una potencia militar.",
        "short_hook": "¿Por qué TikTok en China te enseña ciencia y aquí te quema el cerebro?",
        "short_punchline": "Es un arma de distracción masiva operada a escala global."
    },
    {
        "title_es": "Por Qué Rolex Destruye sus Relojes sin Vender",
        "title_en": "Why Rolex Destroys Its Own Brand New Watches",
        "entity": "Rolex Foundation",
        "category": "Guerra Psicológica & Adicción",
        "pillar": "adiccion",
        "summary": "Para mantener su aura de exclusividad inalcanzable, Rolex destruye miles de relojes nuevos cada año antes de rebajar un centavo de sus precios oficiales.",
        "hook": "Prefieren convertir acero y oro macizo en chatarra con prensas industriales antes que bajar sus precios o inundar las tiendas.",
        "short_hook": "Rolex destruye sus propios relojes nuevos en secreto.",
        "short_punchline": "El verdadero lujo es destruir producto para fabricar escasez."
    },
    {
        "title_es": "Casinos Online y Apuestas: La Trampa de Dopamina en el Teléfono",
        "title_en": "Online Gambling & Sports Betting: The Brain Hijack",
        "entity": "Bet365 / Flutter Entertainment",
        "category": "Guerra Psicológica & Adicción",
        "pillar": "adiccion",
        "summary": "Cómo las apuestas deportivas integraron algoritmos de máquinas tragamonedas en el fútbol para convertir la pasión de millones de adolescentes en ludopatía digital.",
        "hook": "Instalaron un casino de Las Vegas en el bolsillo de cada adolescente, diseñado con psicología militar para vaciar cuentas bancarias en segundos.",
        "short_hook": "Por qué las apps de apuestas siempre te dejan ganar al principio.",
        "short_punchline": "El algoritmo sabe exactamente cuándo doparte y cuándo desplumarte."
    },
    {
        "title_es": "El Gran Engaño del Azúcar: El Soborno Científico de los 60",
        "title_en": "The Sugar Conspiracy: How Big Sugar Bought Harvard Scientists",
        "entity": "Sugar Research Foundation",
        "category": "Guerra Psicológica & Adicción",
        "pillar": "adiccion",
        "summary": "En 1965, la industria azucarera pagó a prestigiosos científicos de Harvard para culpar a las grasas saturadas de las enfermedades cardíacas y ocultar el veneno del azúcar.",
        "hook": "Durante cincuenta años te dijeron que la grasa era tu enemiga. La verdad es que la industria del azúcar compró el silencio de la ciencia por 50.000 dólares.",
        "short_hook": "La industria del azúcar pagó a científicos para mentirle al mundo.",
        "short_punchline": "Cincuenta años comiendo veneno gracias a un soborno corporativo."
    },
    {
        "title_es": "Meta e Instagram: Los Papeles Secretos sobre la Salud Mental",
        "title_en": "Instagram & Meta: The Secret Internal Files on Mental Health",
        "entity": "Meta Platforms",
        "category": "Guerra Psicológica & Adicción",
        "pillar": "adiccion",
        "summary": "Investigaciones internas filtradas demostraron que Meta sabía con certeza que Instagram empeoraba los pensamientos suicidas en adolescentes y optaron por archivarlas.",
        "hook": "Sus propios científicos descubrieron que su plataforma destruía la autoestima de millones de jóvenes, y la directiva decidió ocultar el informe para proteger ganancias.",
        "short_hook": "Los documentos secretos que Mark Zuckerberg no quería que leyeras.",
        "short_punchline": "Sabían el daño que causaban y eligieron seguir facturando."
    },

    # =========================================================================
    # 5. GEOPOLÍTICA & CUELLOS DE BOTELLA MUNDIALES
    # =========================================================================
    {
        "title_es": "La Maldición del Cobalto: La Guerra Sucia en las Minas del Congo",
        "title_en": "The Cobalt Curse: The Dirty War in Congolese Mines",
        "entity": "Minas de Cobalto del Congo / Glencore",
        "category": "Geopolítica & Cuellos de Botella",
        "pillar": "geopolitica",
        "summary": "El 70% del cobalto mundial sale de la República Democrática del Congo, extraído a mano en túneles tóxicos para que las Big Tech fabriquen baterías limpias.",
        "hook": "Tu auto eléctrico y tu teléfono inteligente tienen sangre en su batería: la cara oculta de la transición verde que nadie quiere mostrar.",
        "short_hook": "El oscuro secreto detrás de la batería de tu teléfono.",
        "short_punchline": "La revolución verde se sostiene sobre la miseria del Congo."
    },
    {
        "title_es": "TSMC: La Isla de Silicio que Puede Detener la Civilización",
        "title_en": "TSMC: The Silicon Island That Could Freeze Civilization",
        "entity": "TSMC",
        "category": "Geopolítica & Cuellos de Botella",
        "pillar": "geopolitica",
        "summary": "Taiwán fabrica el 90% de los microchips más avanzados del planeta. La geopolítica extrema entre Estados Unidos y China por el escudo de silicio.",
        "hook": "Si una sola fábrica en Taiwán se apaga mañana, la economía mundial colapsa en menos de setenta y dos horas.",
        "short_hook": "Una sola isla en Asia tiene de rehén a toda la tecnología mundial.",
        "short_punchline": "Si Taiwán cae, tu teléfono y tu auto dejan de existir."
    },
    {
        "title_es": "ASML: La Máquina Más Compleja de la Historia Humana",
        "title_en": "ASML: The Most Complex Machine in Human History",
        "entity": "ASML",
        "category": "Geopolítica & Cuellos de Botella",
        "pillar": "geopolitica",
        "summary": "La máquina litográfica EUV de 350 millones de dólares con espejos de Zeiss que disparan láseres contra gotas de estaño fundido 50.000 veces por segundo.",
        "hook": "Solo una empresa en los Países Bajos tiene el monopolio de las máquinas sin las cuales ningún teléfono moderno o IA puede existir.",
        "short_hook": "La máquina de 350 millones que ninguna potencia puede copiar.",
        "short_punchline": "Un solo pueblo en Holanda controla el futuro del silicio."
    },
    {
        "title_es": "Los 3 Estrechos que Paralizan el Mundo: Malaca, Suez y Ormuz",
        "title_en": "The 3 Chokepoints That Could Freeze World Trade",
        "entity": "Chokepoints Marítimos",
        "category": "Geopolítica & Cuellos de Botella",
        "pillar": "geopolitica",
        "summary": "Si piratas, drones o tensiones bélicas bloquean uno solo de estos tres pasos angostos en el mar, el comercio mundial de energía y alimentos quiebra en una semana.",
        "hook": "El 80% de todo lo que consumes viaja en barcos que deben cruzar pasos de apenas dos kilómetros de ancho vigilados por fragatas de guerra.",
        "short_hook": "Tres líneas en el mar que si se cierran, el planeta se apaga.",
        "short_punchline": "La globalización pende de un hilo de agua de dos kilómetros."
    },
    {
        "title_es": "El Zar Invisible del Uranio: La Llave Maestra de Kazajistán",
        "title_en": "The Uranium Tsar: Kazakhstan's Master Key",
        "entity": "Kazatomprom",
        "category": "Geopolítica & Cuellos de Botella",
        "pillar": "geopolitica",
        "summary": "Kazatomprom controla más del 40% del uranio mundial para reactores nucleares civiles y militares, atrapado entre las garras de Rusia, China y Occidente.",
        "hook": "Si una sola empresa en Kazajistán frena sus trenes de carga, un tercio de las centrales nucleares de Occidente se quedan a oscuras.",
        "short_hook": "¿Quién tiene la llave maestra de la energía nuclear del mundo?",
        "short_punchline": "Kazajistán tiene el control del combustible más codiciado del siglo XXI."
    },
    {
        "title_es": "Las Arterias del Océano: El Negocio Secreto de los Cables Submarinos",
        "title_en": "The Ocean's Arteries: The Secret Business of Subsea Cables",
        "entity": "Cables Submarinos de Internet",
        "category": "Geopolítica & Cuellos de Botella",
        "pillar": "geopolitica",
        "summary": "El 99% de internet no está en los satélites ni en las nubes: viaja por finos cables de fibra óptica en el fondo del mar controlados por Google y gigantes de telecomunicaciones.",
        "hook": "Si alguien corta tres cables en el fondo del Atlántico Norte, Wall Street y los bancos centrales dejan de comunicarse al instante.",
        "short_hook": "Internet no está en el cielo: está en el fondo del mar.",
        "short_punchline": "Cables del grosor de una manguera mueven toda la economía del planeta."
    },

    # =========================================================================
    # 6. INTELIGENCIA ARTIFICIAL & BIG TECH
    # =========================================================================
    {
        "title_es": "Nvidia: El Cártel de los Microchips de Inteligencia Artificial",
        "title_en": "Nvidia: The Microchip Cartel That Controls AI",
        "entity": "Nvidia",
        "category": "Inteligencia Artificial & Big Tech",
        "pillar": "ia_tech",
        "summary": "Cómo Jensen Huang transformó una empresa de videojuegos en un monopolio del 90% del hardware de IA, cobrando márgenes del 80% a las naciones más ricas.",
        "hook": "En este instante, el 92% de toda la inteligencia artificial del planeta se ejecuta sobre el silicio de un solo hombre.",
        "short_hook": "El hombre que le vende las palas a la fiebre del oro de la IA.",
        "short_punchline": "Nvidia no compite: dicta las reglas de la inteligencia artificial."
    },
    {
        "title_es": "OpenAI: La Guerra Secreta por la Inteligencia General",
        "title_en": "OpenAI: The Secret War for the AGI Algorithm",
        "entity": "OpenAI",
        "category": "Inteligencia Artificial & Big Tech",
        "pillar": "ia_tech",
        "summary": "De laboratorio benéfico sin fines de lucro a monstruo corporativo de 150.000 millones: la traición a Elon Musk, los despidos internos y el pacto con Microsoft.",
        "hook": "Nació con la promesa de salvar a la humanidad de la IA... y terminó vendiéndose al mejor postor de Silicon Valley.",
        "short_hook": "¿Por qué OpenAI abandonó su promesa de ser sin fines de lucro?",
        "short_punchline": "Prometieron salvar al mundo y terminaron privatizando el futuro."
    },
    {
        "title_es": "La Sed Secreta de la IA: Los Servidores que Secan los Ríos",
        "title_en": "The Hidden Thirst of AI: Data Centers Draining Power & Water",
        "entity": "Centros de Datos de IA",
        "category": "Inteligencia Artificial & Big Tech",
        "pillar": "ia_tech",
        "summary": "La crisis oculta detrás de cada prompt: gigantes tecnológicos comprando plantas nucleares enteras y millones de litros de agua potable para refrigerar servidores.",
        "hook": "Generar una sola imagen con inteligencia artificial consume tanta agua como recargar la batería de tu teléfono dos veces.",
        "short_hook": "Cada vez que usas ChatGPT, un servidor se bebe un vaso de agua.",
        "short_punchline": "La inteligencia artificial tiene sed y está compitiendo por tu energía."
    },
    {
        "title_es": "Palantir: La Inteligencia Artificial Militar que Todo lo Sabe",
        "title_en": "Palantir: The Military AI That Knows Everything",
        "entity": "Palantir Technologies",
        "category": "Inteligencia Artificial & Big Tech",
        "pillar": "ia_tech",
        "summary": "Fundada por Peter Thiel y financiada por la CIA: cómo un software predice movimientos en el campo de batalla, rastrea ciudadanos y guía ataques de precisión.",
        "hook": "No tienen redes sociales ni tiendas físicas, pero sus algoritmos deciden quién es considerado una amenaza en las guerras del siglo XXI.",
        "short_hook": "El software secreto de la CIA que predice el futuro.",
        "short_punchline": "Palantir ve todo lo que haces antes de que lo hagas."
    },
    {
        "title_es": "Google y el Juicio Antimonopolio del Siglo",
        "title_en": "Google and the Antitrust Trial of the Century",
        "entity": "Google / Alphabet",
        "category": "Inteligencia Artificial & Big Tech",
        "pillar": "ia_tech",
        "summary": "Veintiséis mil millones de dólares anuales en sobornos legales a Apple y telefónicas para asegurar el monopolio del buscador. El fallo histórico que podría dividir a Google.",
        "hook": "La justicia de Estados Unidos finalmente lo declaró culpable: el buscador que usas todos los días es un monopolio ilegal.",
        "short_hook": "Google pagó 26 billones a Apple para ser tu único buscador.",
        "short_punchline": "El monopolio más grande de internet fue declarado ilegal."
    },
    {
        "title_es": "CrowdStrike y Microsoft: La Línea de Código que Apagó el Planeta",
        "title_en": "CrowdStrike & Microsoft: The 10MB Update That Froze Earth",
        "entity": "CrowdStrike",
        "category": "Inteligencia Artificial & Big Tech",
        "pillar": "ia_tech",
        "summary": "Cómo una actualización errónea de 10 megabytes paralizó 8.5 millones de computadoras Windows, cancelando vuelos y cerrando hospitales en menos de 24 horas.",
        "hook": "Una simple línea de código errónea demostró que toda la infraestructura del planeta depende de una sola empresa de ciberseguridad.",
        "short_hook": "Una actualización de 10 megabytes apagó los aeropuertos del mundo.",
        "short_punchline": "La fragilidad de la civilización moderna condensada en un error de código."
    },

    # =========================================================================
    # NUEVOS CASOS MAESTROS (AMPLIACIÓN CURADA MONOPOLIO CERO)
    # =========================================================================
    # 1. MONOPOLIOS COTIDIANOS (Ampliación)
    {
        "title_es": "Sysco y US Foods: El Monopolio Invisible de los Restaurantes",
        "title_en": "Sysco & US Foods: The Invisible Restaurant Monopoly",
        "entity": "Sysco Corporation",
        "category": "Monopolios Cotidianos",
        "pillar": "cotidianos",
        "summary": "El 70% de los restaurantes independientes y cadenas compran exactamente los mismos ingredientes y recetas prefabricadas a dos camiones gigantes que controlan la comida urbana.",
        "hook": "Crees que cada restaurante tiene un chef con receta única, pero la mayoría recibe la misma comida del mismo camión refrigerado.",
        "short_hook": "¿Por qué todos los restaurantes saben exactamente igual?",
        "short_punchline": "Dos empresas privadas controlan el menú de todo el continente."
    },
    {
        "title_es": "Tetra Pak: El Envase Secreto que Conquistó el Planeta",
        "title_en": "Tetra Pak: The Secret Packaging Empire",
        "entity": "Tetra Laval / Tetra Pak",
        "category": "Monopolios Cotidianos",
        "pillar": "cotidianos",
        "summary": "La dinastía sueca Rausing inventó el envasado aséptico de 6 capas de cartón y aluminio. Cobran una tarifa por cada cartón de leche y jugo que se abre en el mundo.",
        "hook": "Hay un cartón en tu cocina ahora mismo. La familia que lo patentó es más rica que la realeza británica y nadie sabe sus nombres.",
        "short_hook": "El cartón de leche de tu cocina financió una de las mayores fortunas del mundo.",
        "short_punchline": "No venden leche: venden la patente obligatoria para que no se pudra."
    },
    {
        "title_es": "YKK: El Monopolio Secreto de las Cremalleras",
        "title_en": "YKK: The Secret Zipper Monopoly",
        "entity": "YKK Group",
        "category": "Monopolios Cotidianos",
        "pillar": "cotidianos",
        "summary": "Revisa tu pantalón o chaqueta: las letras YKK están en la mitad de todas las cremalleras de la Tierra. Una sola corporación japonesa monopoliza el cierre de la ropa mundial.",
        "hook": "Mira la cremallera de tu pantalón. Nueve de cada diez veces verás tres letras grabadas en el metal: YKK.",
        "short_hook": "Tres letras en tu ropa que representan un monopolio mundial de billones.",
        "short_punchline": "Si Tokio frena sus máquinas, el mundo se queda sin poder abrocharse la ropa."
    },
    {
        "title_es": "Shimano: El Monopolio Silencioso de las Bicicletas",
        "title_en": "Shimano: The Silent Bicycle Cartel",
        "entity": "Shimano",
        "category": "Monopolios Cotidianos",
        "pillar": "cotidianos",
        "summary": "El 85% de los cambios, frenos y transmisiones de bicicletas del mundo salen de una sola firma japonesa. Cuando su fábrica paró en pandemia, la industria global quebró.",
        "hook": "No importa qué marca de bicicleta compres: los engranajes que la mueven vienen del mismo fabricante japonés intocable.",
        "short_hook": "Una sola fábrica en Japón decide si puedes comprar una bicicleta hoy.",
        "short_punchline": "Controlan el 85% de las piezas mecánicas de dos ruedas del planeta."
    },
    {
        "title_es": "Monsanto y Bayer: La Patente de las Semillas del Mundo",
        "title_en": "Monsanto & Bayer: Patenting the World's Seeds",
        "entity": "Monsanto / Bayer",
        "category": "Monopolios Cotidianos",
        "pillar": "cotidianos",
        "summary": "Diseñaron semillas transgénicas estériles y demandan en tribunales a agricultores si el viento esparce su polen patentado a campos vecinos sin pagar licencia.",
        "hook": "Privatizaron el código genético de los cultivos. Si un agricultor guarda semillas para el año siguiente, termina en la bancarrota por una demanda federal.",
        "short_hook": "La empresa que te cobra licencia por plantar semillas en tu propia tierra.",
        "short_punchline": "El monopolio que convirtió el alimento básico en software patentado."
    },
    {
        "title_es": "Waste Management: El Negocio Sucio de la Basura",
        "title_en": "Waste Management: The Multi-Billion Trash Empire",
        "entity": "Waste Management Inc.",
        "category": "Monopolios Cotidianos",
        "pillar": "cotidianos",
        "summary": "Monopolizan los vertederos privados y contratos municipales de basura con márgenes garantizados por ley. Convertir tus desechos en el negocio más estable de Wall Street.",
        "hook": "El negocio de la basura mueve más dinero que los videojuegos, y una sola empresa es dueña de los vertederos donde termina todo.",
        "short_hook": "Tu basura es el negocio más rentable y secreto de Wall Street.",
        "short_punchline": "Ganan dinero cuando compras y vuelven a ganar cuando lo botas."
    },

    # 2. TRUE CRIME CORPORATIVO (Ampliación)
    {
        "title_es": "Bernie Madoff: El Esquema Ponzi de 65.000 Millones de Dólares",
        "title_en": "Bernie Madoff: The $65 Billion Ponzi Empire",
        "entity": "Bernard L. Madoff Investment",
        "category": "True Crime & Fraudes",
        "pillar": "true_crime",
        "summary": "El expresidente de NASDAQ que engañó a bancos suizos, multimillonarios y fundaciones benéficas durante cuatro décadas con extractos bancarios impresos en impresoras viejas.",
        "hook": "Era el hombre más respetado de Wall Street. En realidad, durante 40 años no compró ni una sola acción con el dinero de sus clientes.",
        "short_hook": "El expresidente de NASDAQ que se robó 65 billones de dólares en papel.",
        "short_punchline": "La estafa financiera más grande de la historia terminó con una condena de 150 años."
    },
    {
        "title_es": "Parmalat: La Quiebra de 14.000 Millones que Desapareció en un Escáner",
        "title_en": "Parmalat: The $14 Billion Milk Black Hole",
        "entity": "Parmalat",
        "category": "True Crime & Fraudes",
        "pillar": "true_crime",
        "summary": "El gigante lácteo italiano falsificó una cuenta con 4.000 millones de euros en Bank of America usando una carta escaneada y pegada con tijeras que engañó a auditores por años.",
        "hook": "El mayor imperio lácteo de Europa colapsó cuando un auditor descubrió que una carta bancaria de 4.000 millones había sido falsificada con fotocopiadora.",
        "short_hook": "El fraude de 14.000 millones de euros hecho con tijeras y una fotocopiadora.",
        "short_punchline": "El 'Enron europeo' que arruinó a decenas de miles de ahorristas italianos."
    },
    {
        "title_es": "Volkswagen y el Dieselgate: El Algoritmo que Engañó al Mundo",
        "title_en": "Volkswagen & Dieselgate: The Software That Cheated Earth",
        "entity": "Volkswagen Group",
        "category": "True Crime & Fraudes",
        "pillar": "true_crime",
        "summary": "Instalaron un código informático secreto en 11 millones de vehículos diésel que detectaba cuándo el auto estaba en banco de prueba y reducía las emisiones contaminantes 40 veces.",
        "hook": "Vendieron millones de autos bajo la etiqueta de 'diésel limpio'. El auto sabía cuándo lo estaban inspeccionando y mentía en tiempo real.",
        "short_hook": "El código secreto de Volkswagen que engañó a inspectores de todo el planeta.",
        "short_punchline": "Un fraude de 35.000 millones de dólares programado en una sola línea de código."
    },
    {
        "title_es": "Barings Bank y Nick Leeson: El Trader que Hundió un Banco de 200 Años",
        "title_en": "Barings Bank & Nick Leeson: The Rogue Trader Who Broke Queen's Bank",
        "entity": "Barings Bank",
        "category": "True Crime & Fraudes",
        "pillar": "true_crime",
        "summary": "Un empleado de 28 años en una oficina de Singapur ocultó pérdidas masivas en la cuenta secreta 88888 apostando en la bolsa de Tokio hasta quebrar el banco de la realeza británica.",
        "hook": "El banco que financió las guerras napoleónicas fue destruido en semanas por las apuestas secretas de un joven de 28 años.",
        "short_hook": "Cómo un solo joven quebró el banco más antiguo de Inglaterra por 1 libra.",
        "short_punchline": "La cuenta de error 88888 que costó 1.400 millones de dólares."
    },
    {
        "title_es": "WorldCom: El Maquillaje Contable de 11.000 Millones",
        "title_en": "WorldCom: The $11 Billion Accounting Mirage",
        "entity": "WorldCom",
        "category": "True Crime & Fraudes",
        "pillar": "true_crime",
        "summary": "Bernard Ebbers clasificó gastos operativos rutinarios como inversiones de capital a largo plazo para inflar utilidades ficticias y sostener el precio de la acción hasta la quiebra.",
        "hook": "Disfrazaron gastos de alquiler como activos de inversión para crear once mil millones de dólares de ganancias ficticias de la nada.",
        "short_hook": "El truco contable más descarado que mandó a su CEO a 25 años de prisión.",
        "short_punchline": "Cuando los números no cuadran en Wall Street, el castillo de naipes explota."
    },
    {
        "title_es": "Tyco y Dennis Kozlowski: El Saqueo Corporativo Sin Pudor",
        "title_en": "Tyco & Dennis Kozlowski: The Corporate Looting Orgy",
        "entity": "Tyco International",
        "category": "True Crime & Fraudes",
        "pillar": "true_crime",
        "summary": "Fiestas privadas de 2 millones de dólares en Cerdeña, paraguas de 15.000 dólares y cortinas de ducha pagadas con el dinero de accionistas como si fuera su caja chica personal.",
        "hook": "Utilizaba la cuenta de su empresa como billetera personal para financiar fiestas romanas con estatuas de hielo que escupían vodka.",
        "short_hook": "La fiesta de dos millones de dólares pagada con dinero robado de accionistas.",
        "short_punchline": "El caso que definió la extravagancia y la codicia sin límites de los años 2000."
    },

    # 3. PODER EN LA SOMBRA (Ampliación)
    {
        "title_es": "Standard Oil y Rockefeller: El Monopolio que Creó el Capitalismo",
        "title_en": "Standard Oil & Rockefeller: The Blueprint of Modern Monopoly",
        "entity": "Standard Oil",
        "category": "Poder en la Sombra & Dinastías",
        "pillar": "dinastias",
        "summary": "John D. Rockefeller controló el 90% de las refinerías y ferrocarriles de Estados Unidos, obligando a crear las leyes antimonopolio y acumulando la mayor fortuna privada de la historia.",
        "hook": "Llegó a controlar el 90% del petróleo del mundo y compró ferrocarriles enteros para asfixiar a cualquier competidor que intentara nacer.",
        "short_hook": "El hombre más rico de todos los tiempos inventó la palabra monopolio.",
        "short_punchline": "Standard Oil fue desmantelada en 34 partes, y Rockefeller se hizo aún más rico."
    },
    {
        "title_es": "Marc Rich y Glencore: El Fundador del Mercado Negro de Materias Primas",
        "title_en": "Marc Rich & Glencore: The King of Shadow Commodities",
        "entity": "Glencore / Marc Rich",
        "category": "Poder en la Sombra & Dinastías",
        "pillar": "dinastias",
        "summary": "Comerciaba con el régimen del Apartheid en Sudáfrica y con Irán durante la crisis de los rehenes. El mayor prófugo del FBI que fundó el imperio multimillonario de Glencore.",
        "hook": "Estuvo en la lista de los diez más buscados del FBI durante veinte años, mientras dirigía el comercio de metales y petróleo desde Suiza.",
        "short_hook": "El prófugo del FBI que fundó la corporación minera más rica del mundo.",
        "short_punchline": "Fue perdonado por Bill Clinton en las últimas dos horas de su presidencia."
    },
    {
        "title_es": "Trafigura: El Barco de la Muerte en Costa de Marfil",
        "title_en": "Trafigura: The Toxic Waste Scandal of Abidjan",
        "entity": "Trafigura",
        "category": "Poder en la Sombra & Dinastías",
        "pillar": "dinastias",
        "summary": "Para ahorrarse 500.000 dólares de tratamiento en Holanda, descargaron 500 toneladas de lodo tóxico en basureros públicos de África, intoxicando a más de 100.000 personas.",
        "hook": "La multinacional que intentó amordazar a la prensa británica con órdenes judiciales secretas para ocultar un crimen ecológico masivo.",
        "short_hook": "El barco que descargó veneno en África para ahorrarse medio millón de dólares.",
        "short_punchline": "Intentaron silenciar a periodistas con demandas, pero el escándalo explotó."
    },
    {
        "title_es": "Vanguard y State Street: Los Dueños Pasivos de Todo Wall Street",
        "title_en": "Vanguard & State Street: The Passive Giants Owning Wall Street",
        "entity": "Vanguard Group",
        "category": "Poder en la Sombra & Dinastías",
        "pillar": "dinastias",
        "summary": "Junto a BlackRock, forman los 'Tres Grandes' que poseen el bloque mayoritario de votos en el 88% de las empresas del S&P 500, decidiendo directivas y fusiones globales.",
        "hook": "Tres fondos de inversión en Estados Unidos tienen más poder de voto corporativo que cualquier gobierno democrático en la historia humana.",
        "short_hook": "Tres corporaciones poseen el 88% de las acciones de las mayores empresas del mundo.",
        "short_punchline": "No necesitan comprar empresas: sus algoritmos de fondos ya son los dueños."
    },
    {
        "title_es": "Red Bull y Dietrich Mateschitz: El Imperio que No Produce Nada",
        "title_en": "Red Bull: The Billion-Dollar Empire That Produces Nothing",
        "entity": "Red Bull GmbH",
        "category": "Poder en la Sombra & Dinastías",
        "pillar": "dinastias",
        "summary": "Red Bull no tiene fábricas propias ni produce la lata ni el líquido; subcontrata la receta a una embotelladora austriaca y gasta el 30% de sus ingresos en marketing extremo.",
        "hook": "Facturan 10.000 millones de euros al año con una bebida energética que ellos mismos ni siquiera fabrican en sus oficinas.",
        "short_hook": "Red Bull no vende bebidas energéticas: vende la ilusión del riesgo extremo.",
        "short_punchline": "Una máquina de marketing disfrazada de lata que domina el deporte mundial."
    },
    {
        "title_es": "De Beers vs Diamantes Sintéticos: La Guerra Sucia por el Brillo",
        "title_en": "De Beers vs Lab Diamonds: The War for Artificial Scarcity",
        "entity": "De Beers / Lightbox",
        "category": "Poder en la Sombra & Dinastías",
        "pillar": "dinastias",
        "summary": "Cuando científicos lograron crear diamantes químicamente idénticos a los de mina por el 10% del precio, De Beers lanzó su propia marca barata para destruir el valor del laboratorio.",
        "hook": "Durante un siglo dijeron que un diamante dura para siempre. Cuando un reactor de microondas pudo fabricarlos iguales, entraron en pánico.",
        "short_hook": "Los diamantes de laboratorio son idénticos, y el cártel intentó destruirlos.",
        "short_punchline": "El monopolio del lujo se enfrenta a la física: la escasez artificial ha muerto."
    },

    # 4. GUERRA PSICOLÓGICA & ADICCIÓN (Ampliación)
    {
        "title_es": "Philip Morris y Marlboro: La Ingeniería Química de la Nicotina",
        "title_en": "Philip Morris & Marlboro: The Ammonia Chemistry of Addiction",
        "entity": "Philip Morris International",
        "category": "Guerra Psicológica & Adicción",
        "pillar": "adiccion",
        "summary": "Descubrieron que rociar amoníaco en las hojas de tabaco convertía la nicotina en base libre, logrando que llegara a los receptores del cerebro en menos de siete segundos exactos.",
        "hook": "No era solo tabaco enrollado: contrataron químicos para diseñar una descarga de nicotina en el cerebro más rápida que una inyección intravenosa.",
        "short_hook": "El truco químico del amoníaco que volvió adicto a medio planeta.",
        "short_punchline": "Siete segundos exactos entre la inhalación y el secuestro de tus neuronas."
    },
    {
        "title_es": "DuPont y el Teflón: La Sustancia Tóxica Eterna (C8)",
        "title_en": "DuPont & Teflon: The Forever Chemical in Human Blood",
        "entity": "DuPont",
        "category": "Guerra Psicológica & Adicción",
        "pillar": "adiccion",
        "summary": "Sabían desde los años 60 que el ácido perfluorooctanoico (C8) causaba cáncer y malformaciones, pero continuaron vertiéndolo en ríos públicos durante cuatro décadas.",
        "hook": "El 99% de los seres humanos del planeta hoy tienen trazas de teflón en su torrente sanguíneo debido a la negligencia de una sola corporación química.",
        "short_hook": "Tienes una sustancia química de DuPont en tu sangre ahora mismo.",
        "short_punchline": "Ocultaron los estudios de toxicidad durante 40 años para no frenar las sartenes antiadherentes."
    },
    {
        "title_es": "Johnson & Johnson y el Talco: 50 Años de Asbesto Oculto",
        "title_en": "Johnson & Johnson & Baby Powder: 50 Years of Hidden Asbestos",
        "entity": "Johnson & Johnson",
        "category": "Guerra Psicológica & Adicción",
        "pillar": "adiccion",
        "summary": "Documentos internos revelaron que directivos sabían desde 1971 que su polvo de talco para bebés contenía trazas de amianto cancerígeno y decidieron no retirarlo del mercado.",
        "hook": "La marca asociada con el cuidado más tierno de los bebés ocultó durante cinco décadas que su producto insignia contenía un carcinógeno letal.",
        "short_hook": "Los documentos secretos de Johnson & Johnson sobre el asbesto en talco.",
        "short_punchline": "Diez mil millones de dólares en indemnizaciones tras medio siglo de mentiras."
    },
    {
        "title_es": "Temu y PDD Holdings: El Algoritmo de Dopamina que Hackeó el Comercio",
        "title_en": "Temu & PDD: The Slot Machine E-Commerce Algorithm",
        "entity": "PDD Holdings / Temu",
        "category": "Guerra Psicológica & Adicción",
        "pillar": "adiccion",
        "summary": "Transformaron las compras online en un casino: ruletas de descuento, temporizadores falsos y cupones de urgencia diseñados con psicología de máquinas tragamonedas.",
        "hook": "No es una tienda en línea barata: es un videojuego de apuestas que te premia con baratijas para que sigas deslizando tu dedo sin parar.",
        "short_hook": "¿Por qué no puedes dejar de comprar cosas inútiles en Temu?",
        "short_punchline": "Diseñado en Shanghái con algoritmos de ludopatía pura para atrapar tu billetera."
    },
    {
        "title_es": "Juul Labs: La Epidemia del Vapeo Diseñada para Jóvenes",
        "title_en": "Juul Labs: The High-Nicotine Vaping Machine",
        "entity": "Juul Labs",
        "category": "Guerra Psicológica & Adicción",
        "pillar": "adiccion",
        "summary": "Vendieron dispositivos que parecían memorias USB con concentraciones de sales de nicotina cinco veces superiores a los cigarrillos tradicionales, atacando colegios secundarios.",
        "hook": "Lograron enganchar a una generación que nunca había tocado un cigarrillo con un aparato que parecía un accesorio tecnológico de Apple.",
        "short_hook": "Cómo dos graduados de Stanford reinventaron la adicción al tabaco para adolescentes.",
        "short_punchline": "Altria pagó 13.000 millones por ellos y el regulador terminó confiscando sus pods."
    },
    {
        "title_es": "La Trampa de Las Vegas: La Arquitectura Secreta de los Casinos",
        "title_en": "The Las Vegas Trap: The Dark Architecture of Casino Design",
        "entity": "MGM Resorts / Caesars",
        "category": "Guerra Psicológica & Adicción",
        "pillar": "adiccion",
        "summary": "Sin ventanas, sin relojes, laberintos alfombrados y sonidos en clave de Do mayor afinados para hacer creer al cerebro que siempre está a punto de ganar.",
        "hook": "Entras a un casino y pierdes la noción del tiempo. No es casualidad: cada alfombra, luz y sonido fue diseñado por psicólogos militares.",
        "short_hook": "¿Por qué los casinos nunca tienen ventanas ni relojes en sus paredes?",
        "short_punchline": "La prisión de dopamina donde las luces te hacen olvidar el valor del dinero."
    },

    # 5. GEOPOLÍTICA & CUELLOS DE BOTELLA (Ampliación)
    {
        "title_es": "Boeing y la Crisis del 737 MAX: La Codicia que Apagó la Seguridad Aérea",
        "title_en": "Boeing & 737 MAX: When Wall Street Flew the Plane",
        "entity": "Boeing",
        "category": "Geopolítica & Cuellos de Botella",
        "pillar": "geopolitica",
        "summary": "Para competir con Airbus sin gastar en certificaciones de pilotos, instalaron el software MCAS con un solo sensor y ocultaron su existencia en los manuales de vuelo.",
        "hook": "Ocultaron a los pilotos de todo el mundo que una computadora podía empujar la nariz del avión hacia el suelo sin que ellos supieran por qué.",
        "short_hook": "El software secreto que Boeing no le contó a los pilotos de aerolíneas.",
        "short_punchline": "346 vidas perdidas porque Wall Street exigió recortar costos de ingeniería."
    },
    {
        "title_es": "Tierras Raras de China: El Rehén de la Tecnología Militar",
        "title_en": "China's Rare Earth Monopoly: The Pentagon's Hostage",
        "entity": "China Northern Rare Earth",
        "category": "Geopolítica & Cuellos de Botella",
        "pillar": "geopolitica",
        "summary": "China controla el 70% de la extracción y el 90% del refinado de neodimio y disprosio, sin los cuales ningún caza F-35, misil crucero o turbina eólica puede volar.",
        "hook": "Cada avión de combate de última generación de Estados Unidos necesita 400 kilos de minerales que solo pueden refinarse en una provincia de China.",
        "short_hook": "El mineral secreto sin el cual los aviones de guerra de EE.UU. no pueden volar.",
        "short_punchline": "Pekín tiene la llave maestra de la supremacía militar y tecnológica mundial."
    },
    {
        "title_es": "Vale y Brumadinho: La Tragedia del Hierro Brasileño",
        "title_en": "Vale S.A.: The Cost of Iron Ore at Brumadinho",
        "entity": "Vale S.A.",
        "category": "Geopolítica & Cuellos de Botella",
        "pillar": "geopolitica",
        "summary": "Ignoraron advertencias técnicas de inestabilidad en una presa de residuos mineros para no detener la exportación de mineral de hierro a las acerías de China.",
        "hook": "Un tsunami de lodo tóxico enterró a cientos de trabajadores mientras los auditores firmaban informes de seguridad falsificados bajo presión corporativa.",
        "short_hook": "El colapso de la presa minera más mortífera de la historia de América Latina.",
        "short_punchline": "El precio de alimentar el apetito insaciable de hierro de la economía global."
    },
    {
        "title_es": "Maersk y el Cártel Marítimo: El Monopolio de los Contenedores",
        "title_en": "Maersk & The Shipping Cartel: The Container Chokepoint",
        "entity": "Maersk / MSC / 2M Alliance",
        "category": "Geopolítica & Cuellos de Botella",
        "pillar": "geopolitica",
        "summary": "Tres alianzas navieras controlan el 80% de la capacidad de transporte de contenedores marítimos del mundo, fijando tarifas conjuntas que dispararon la inflación mundial.",
        "hook": "Durante la pandemia, el costo de mover un contenedor de Asia a Occidente subió de 2.000 a 20.000 dólares. Tres empresas duplicaron sus ganancias históricas.",
        "short_hook": "¿Por qué todo subió de precio de golpe? Conoce al cártel de los barcos.",
        "short_punchline": "Tres alianzas en Copenhague y Ginebra deciden el peaje del comercio mundial."
    },
    {
        "title_es": "Foxconn y la Ciudad iPhone: La Megafábrica del Silicio",
        "title_en": "Foxconn & iPhone City: The 300,000-Worker Fortress",
        "entity": "Foxconn / Hon Hai Precision",
        "category": "Geopolítica & Cuellos de Botella",
        "pillar": "geopolitica",
        "summary": "Una ciudadela de 300.000 trabajadores en Zhengzhou con dormitorios masivos y redes antisuicidio que ensambla medio millón de teléfonos de Apple al día.",
        "hook": "Si una sola ciudadela en el centro de China cierra sus portones, no hay un solo nuevo teléfono de gama alta en las tiendas del mundo para Navidad.",
        "short_hook": "La ciudad fortaleza de 300.000 personas donde se fabrica tu teléfono.",
        "short_punchline": "La cadena de suministro más gigantesca y despiadada jamás construida."
    },
    {
        "title_es": "Samsung y la República de Corea: La Dinastía Intocable",
        "title_en": "Samsung: The Corporate Republic of South Korea",
        "entity": "Samsung Group",
        "category": "Geopolítica & Cuellos de Botella",
        "pillar": "geopolitica",
        "summary": "Generan el 20% del PIB de todo el país: tienen hospitales, aseguradoras, astilleros navales y ciudades universitarias. En Corea dicen que es imposible nacer o morir sin Samsung.",
        "hook": "En Corea del Sur existe un dicho popular: hay tres cosas inevitables en la vida: la muerte, los impuestos y Samsung.",
        "short_hook": "La corporación que es dueña del 20% de la economía de un país entero.",
        "short_punchline": "Un imperio familiar que sobrevive a presidentes y condenas judiciales."
    },

    # 6. INTELIGENCIA ARTIFICIAL & BIG TECH (Ampliación)
    {
        "title_es": "Amazon vs Diapers.com: La Guerra Depredatoria de Precios",
        "title_en": "Amazon vs Diapers.com: The Predatory Price War",
        "entity": "Amazon.com",
        "category": "Inteligencia Artificial & Big Tech",
        "pillar": "ia_tech",
        "summary": "Jeff Bezos bajó el precio de los pañales en Amazon perdiendo 100 millones de dólares en tres meses para asfixiar financieramente a Quidsi hasta obligarla a venderse.",
        "hook": "Dispuestos a perder cien millones de dólares de sus propios bolsillos con tal de ver a su rival más pequeño quebrar de rodillas.",
        "short_hook": "Cómo Jeff Bezos perdió 100 millones a propósito para aplastar a un rival.",
        "short_punchline": "La técnica del precio depredador explicada en el caso de los pañales."
    },
    {
        "title_es": "Apple y el Impuesto del 30%: El Peaje Digital de la App Store",
        "title_en": "Apple & The 30% Tax: The Walled Garden Toll",
        "entity": "Apple Inc.",
        "category": "Inteligencia Artificial & Big Tech",
        "pillar": "ia_tech",
        "summary": "Controlan la única puerta de entrada a mil millones de dispositivos móviles en el mundo, cobrando una comisión del 30% sobre cada suscripción y compra dentro de apps.",
        "hook": "No puedes vender software en un iPhone sin pagarle un diezmo obligatorio del 30% a la empresa más valiosa del planeta.",
        "short_hook": "El peaje secreto que pagas en cada aplicación sin darte cuenta.",
        "short_punchline": "El jardín amurallado de Cupertino genera 80 billones de dólares en comisiones puras."
    },
    {
        "title_es": "Microsoft vs Netscape: La Primera Guerra Sucia de Internet",
        "title_en": "Microsoft vs Netscape: The Battle for the Web",
        "entity": "Microsoft Corporation",
        "category": "Inteligencia Artificial & Big Tech",
        "pillar": "ia_tech",
        "summary": "Bill Gates integró Internet Explorer gratuitamente en Windows para 'cortarle el oxígeno' a Netscape Navigator, desatando el juicio antimonopolio más famoso de los años 90.",
        "hook": "En los memorandos internos de Microsoft la orden era explícita: 'cortarles el suministro de aire hasta que no puedan respirar'.",
        "short_hook": "La guerra sucia que casi destruye a Microsoft en los años 90.",
        "short_punchline": "Aplastaron al primer navegador de la historia integrando el suyo por la fuerza."
    },
    {
        "title_es": "Uber y Greyball: El Algoritmo que Hackeaba a la Policía",
        "title_en": "Uber & Greyball: The Secret Police Evasion Algorithm",
        "entity": "Uber Technologies",
        "category": "Inteligencia Artificial & Big Tech",
        "pillar": "ia_tech",
        "summary": "Travis Kalanick creó un programa informático encubierto que identificaba agentes de tránsito y policías encubiertos en ciudades sin licencia, mostrándoles autos fantasmas en la pantalla.",
        "hook": "Si un policía encubierto abría la app para multar a un conductor de Uber, la aplicación le mostraba un mapa falso con autos que nunca llegaban.",
        "short_hook": "El algoritmo secreto con el que Uber engañaba a la policía en todo el mundo.",
        "short_punchline": "Despliegue tecnológico encubierto para violar regulaciones municipales a escala."
    },
    {
        "title_es": "DeepMind y AlphaFold: El Monopolio del Código de la Vida",
        "title_en": "DeepMind & AlphaFold: The AI Monopoly on Biology",
        "entity": "Google DeepMind",
        "category": "Inteligencia Artificial & Big Tech",
        "pillar": "ia_tech",
        "summary": "Predijeron la estructura tridimensional de más de 200 millones de proteínas en semanas, un hito científico que tardaría milenios en laboratorios convencionales.",
        "hook": "La inteligencia artificial de Google resolvió en meses el enigma biológico más grande de los últimos cincuenta años.",
        "short_hook": "La IA que descifró el código de todas las proteínas de la Tierra.",
        "short_punchline": "El monopolio del descubrimiento de medicamentos ahora corre en servidores de Google."
    },
    {
        "title_es": "Oracle y Larry Ellison: Las Licencias que Financiaron un Imperio",
        "title_en": "Oracle & Larry Ellison: The Software Audit Trap",
        "entity": "Oracle Corporation",
        "category": "Inteligencia Artificial & Big Tech",
        "pillar": "ia_tech",
        "summary": "Venden software para bases de datos gubernamentales y bancarias con cláusulas de auditoría draconianas que imponen multas de decenas de millones si se cambia un servidor.",
        "hook": "En Silicon Valley dicen que Oracle no es una empresa de software: es un bufete de abogados que casualmente vende bases de datos.",
        "short_hook": "La empresa de software más temida por los bancos de todo el mundo.",
        "short_punchline": "Entrar en su ecosistema es fácil; intentar salirte te cuesta millones en multas."
    },

    # =========================================================================
    # 7. GUERRAS EMPRESARIALES & RIVALIDADES LEGENDARIAS
    # =========================================================================
    {
        "title_es": "Nike vs Adidas: La Guerra de los Mil Millones de Dólares",
        "title_en": "Nike vs Adidas: The Billion-Dollar War",
        "entity": "Nike vs Adidas",
        "category": "Guerras Empresariales",
        "pillar": "guerras_empresariales",
        "summary": "Dos hermanos alemanes enfrentados dieron origen a Adidas y Puma, mientras un profesor y un corredor en Oregón crearon Nike robando a los atletas más famosos del planeta.",
        "hook": "En 1984, una marca de zapatillas al borde de la bancarrota apostó todo su presupuesto a un novato que ni siquiera quería reunirse con ellos: Michael Jordan.",
        "short_hook": "La guerra entre Nike y Adidas comenzó con dos hermanos que se odiaban a muerte.",
        "short_punchline": "Hoy es una guerra de 50.000 millones donde los atletas son soldados."
    },
    {
        "title_es": "Nvidia vs AMD: La Guerra Secreta de los Microchips",
        "title_en": "Nvidia vs AMD: The Secret Chip War",
        "entity": "Nvidia vs AMD",
        "category": "Guerras Empresariales",
        "pillar": "guerras_empresariales",
        "summary": "Jensen Huang de Nvidia y Lisa Su de AMD son primos lejanos que dominaron la industria de los semiconductores, compitiendo a muerte por el monopolio del hardware gamer y la inteligencia artificial.",
        "hook": "Los dos directores ejecutivos más poderosos de la industria de los microchips son primos lejanos, y llevan 20 años en una guerra sin tregua por el cerebro de la tecnología mundial.",
        "short_hook": "Nvidia y AMD no son solo rivales: sus líderes son familia.",
        "short_punchline": "Una cena familiar que controla el 99% de la potencia gráfica del planeta."
    },
    {
        "title_es": "Apple vs Microsoft: La Traición que Creó la Computación Moderna",
        "title_en": "Apple vs Microsoft: The Betrayal That Built Modern Tech",
        "entity": "Apple vs Microsoft",
        "category": "Guerras Empresariales",
        "pillar": "guerras_empresariales",
        "summary": "Steve Jobs acusó a Bill Gates de robarle la interfaz gráfica de Macintosh, desatando una batalla legal de décadas hasta que Microsoft tuvo que salvar a Apple de la quiebra con 150 millones de dólares en 1997.",
        "hook": "Steve Jobs le gritó a Bill Gates: '¡Nos robaste!'. Gates respondió con calma: 'Creo que ambos teníamos un vecino rico llamado Xerox y cuando entré a robar el televisor, descubrí que ya te lo habías llevado'.",
        "short_hook": "El día que Bill Gates salvó a Steve Jobs de la quiebra total.",
        "short_punchline": "Microsoft le prestó 150 millones a Apple solo para evitar ser considerado un monopolio."
    },
    {
        "title_es": "La Guerra del Streaming: Cómo Netflix, Disney y HBO Destruyeron la Televisión",
        "title_en": "The Streaming Wars Explained: How Netflix, Disney & HBO Broke TV",
        "entity": "Netflix vs Disney+ vs HBO",
        "category": "Guerras Empresariales",
        "pillar": "guerras_empresariales",
        "summary": "Gastaron cientos de miles de millones de dólares en contenido para atrapar suscriptores, provocando una saturación brutal que obligó a volver a la publicidad y a cancelar series sin piedad.",
        "hook": "Las plataformas de streaming gastaron más de 300.000 millones de dólares en una guerra sin cuartel, solo para terminar reinventando exactamente lo que prometieron destruir: la televisión por cable con anuncios.",
        "short_hook": "La guerra del streaming gastó 300 billones para volver a ponerte anuncios.",
        "short_punchline": "Destruyeron el cable para cobrarte el triple por 5 suscripciones separadas."
    },
    {
        "title_es": "Coca-Cola vs Pepsi: La Guerra de los Refrescos que Llegó a la Guerra Fría",
        "title_en": "The Cola Wars: The Secret Battles Behind Global Dominance",
        "entity": "Coca-Cola vs Pepsi",
        "category": "Guerras Empresariales",
        "pillar": "guerras_empresariales",
        "summary": "Desde el 'Reto Pepsi' y el fiasco suicida de 'New Coke' hasta el día en que la Unión Soviética le pagó a Pepsi con una flota de submarinos de guerra para poder vender refrescos.",
        "hook": "En 1989, Pepsi se convirtió momentáneamente en la sexta potencia militar del planeta cuando la Unión Soviética le entregó 17 submarinos de guerra a cambio de concentrado de refresco.",
        "short_hook": "¿Sabías que Pepsi llegó a tener la sexta flota naval militar más grande del mundo?",
        "short_punchline": "La guerra del azúcar no conoce fronteras ni diplomacia."
    },

    # =========================================================================
    # 8. ASCENSO Y CAÍDA DE GIGANTES & MEGA-FRACASOS
    # =========================================================================
    {
        "title_es": "La Caída de Blockbuster: El Error de 50 Millones que los Destruyó",
        "title_en": "The Rise and Fall of Blockbuster: The $50M Mistake",
        "entity": "Blockbuster",
        "category": "Ascenso y Caída de Gigantes",
        "pillar": "ascenso_caida",
        "summary": "Tenían 9.000 tiendas y millones de clientes diarios. En el año 2000, un pequeño emprendimiento llamado Netflix les ofreció venderse por 50 millones de dólares y el CEO de Blockbuster se rió en su cara.",
        "hook": "En el año 2000, los fundadores de Netflix le suplicaron a Blockbuster que los comprara por 50 millones. El director general de Blockbuster los echó de la sala entre risas. Diez años después, Blockbuster estaba en quiebra.",
        "short_hook": "El mayor error en la historia de los negocios costó 50 millones de dólares.",
        "short_punchline": "Blockbuster se rió de Netflix; hoy solo queda una tienda en todo el mundo."
    },
    {
        "title_es": "El Ascenso y Caída de WeWork: La Estafa de Humo de 47.000 Millones",
        "title_en": "The Rise and Fall of WeWork: Adam Neumann's $47 Billion Bubble",
        "entity": "WeWork",
        "category": "Ascenso y Caída de Gigantes",
        "pillar": "ascenso_caida",
        "summary": "Adam Neumann convenció a SoftBank de que una empresa de alquiler de escritorios compartidos valía 47.000 millones de dólares gracias a 'energía espiritual', antes de un colapso financiero histórico que dejó miles de despidos.",
        "hook": "Alquilaba oficinas, ponía cerveza gratis en los pasillos y afirmaba que estaba 'elevando la conciencia del mundo'. En realidad, perdía 219.000 dólares cada hora.",
        "short_hook": "Cómo un hombre vendió humo de oficinas por 47.000 millones de dólares.",
        "short_punchline": "WeWork quebró, pero Adam Neumann se llevó 1.000 millones en efectivo."
    },
    {
        "title_es": "La Caída de Nokia: Cómo el Monopolio Móvil Perdió el Planeta en 3 Años",
        "title_en": "The Fall of Nokia: How the Mobile King Lost Everything",
        "entity": "Nokia",
        "category": "Ascenso y Caída de Gigantes",
        "pillar": "ascenso_caida",
        "summary": "Controlaban más del 40% de todos los teléfonos móviles de la Tierra y tenían presupuestos ilimitados de I+D. La arrogancia interna y el miedo al cambio hicieron que Steve Jobs los borrara del mapa con el iPhone.",
        "hook": "En 2007, la revista Forbes publicó en portada: 'Nokia tiene mil millones de clientes. ¿Podrá alguien quitarle el trono?'. Ese mismo mes, Steve Jobs presentó el primer iPhone.",
        "short_hook": "Nokia tenía el 40% del mercado mundial y lo perdió todo por pura arrogancia.",
        "short_punchline": "El gigante que inventó el teléfono móvil murió por no querer poner pantallas táctiles."
    },
    {
        "title_es": "BlackBerry: El Ascenso y Trágico Fin del Teléfono de los Presidentes",
        "title_en": "BlackBerry: The Rise and Fall of the Smartphone Pioneer",
        "entity": "BlackBerry / RIM",
        "category": "Ascenso y Caída de Gigantes",
        "pillar": "ascenso_caida",
        "summary": "Llegó a apodarse 'CrackBerry' por su adicción entre ejecutivos, banqueros y presidentes mundiales. Se negaron a abandonar el teclado físico y su cuota de mercado cayó del 50% al 0%.",
        "hook": "Barack Obama se negó a entregar su BlackBerry cuando asumió la presidencia de Estados Unidos. Menos de cinco años después, la empresa no valía prácticamente nada.",
        "short_hook": "El teléfono favorito de Wall Street que desapareció de la noche a la mañana.",
        "short_punchline": "Juraron que la gente nunca cambiaría los botones físicos por pantallas táctiles."
    },
    {
        "title_es": "Empresas que Perdieron Miles de Millones: Los Mayores Colapsos de Capital",
        "title_en": "Companies That Lost Billions: The Greatest Capital Destruction in History",
        "entity": "Mega-Fracasos Corporativos",
        "category": "Ascenso y Caída de Gigantes",
        "pillar": "ascenso_caida",
        "summary": "Casos impactantes como Quibi tirando 1.750 millones en 6 meses, Juicero vendiendo exprimidores por 400 dólares, y AOL Time Warner perdiendo 99.000 millones en una sola fusión.",
        "hook": "AOL y Time Warner cerraron en el año 2000 la mayor fusión de la historia por 165.000 millones. Dos años después registraron una pérdida histórica de 99.000 millones en un solo trimestre.",
        "short_hook": "La fusión empresarial que destruyó 100.000 millones de dólares en 24 meses.",
        "short_punchline": "En Wall Street, la codicia desenfrenada destruye más dinero que cualquier guerra."
    },
    {
        "title_es": "Los Mayores Fracasos Tecnológicos: Los Inventos Millonarios que Nadie Quiso",
        "title_en": "The Biggest Tech Failures Ever: Billion-Dollar Inventions Nobody Wanted",
        "entity": "Fracasos Tech Legendarios",
        "category": "Ascenso y Caída de Gigantes",
        "pillar": "ascenso_caida",
        "summary": "Desde el Metaverso de Zuckerberg quemando 50.000 millones hasta las Google Glass, el Segway que prometía rediseñar las ciudades y el Fire Phone de Amazon.",
        "hook": "Prometieron que cambiarían la forma en que los seres humanos caminan, se comunican y ven la realidad. Los inversores quemaron decenas de miles de millones antes de admitir que eran un fracaso absoluto.",
        "short_hook": "Mark Zuckerberg quemó 50 billones en el Metaverso y casi nadie lo usa.",
        "short_punchline": "Ni siquiera los multimillonarios más poderosos pueden obligar a la gente a usar lo que no quiere."
    },

    # =========================================================================
    # 9. TITANES, INNOVACIÓN & DINERO
    # =========================================================================
    {
        "title_es": "La Historia de OpenAI y ChatGPT: El Negocio Detrás de la Revolución de la IA",
        "title_en": "The Story Behind OpenAI & ChatGPT: From Non-Profit to Trillion-Dollar Race",
        "entity": "OpenAI",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "Fundada como una organización sin fines de lucro para proteger a la humanidad, terminó aliada con Microsoft y desatando una guerra despiadada por el monopolio del intelecto artificial.",
        "hook": "Sam Altman y Elon Musk fundaron OpenAI bajo la promesa solemne de que el código sería abierto y sin afán de lucro. Hoy está valorada en más de 150.000 millones y busca privatizar la mente humana.",
        "short_hook": "La empresa que prometió salvar al mundo de la IA hoy cobra por controlarla.",
        "short_punchline": "De laboratorio benéfico a la corporación más codiciada de la Tierra."
    },
    {
        "title_es": "Tesla: La Apuesta Más Arriesgada del Siglo XXI",
        "title_en": "Tesla: The Riskiest Bet of the 21st Century",
        "entity": "Tesla / Elon Musk",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "Al borde de la bancarrota en 2008 y nuevamente durante la producción del Model 3 en 2018, Elon Musk arriesgó toda su fortuna personal desafiando a los gigantes automotrices de Detroit y Alemania.",
        "hook": "En 2018, Tesla estuvo a solo tres días de quedarse sin dinero para pagar a sus empleados. Elon Musk dormía en el piso de la fábrica mientras Wall Street apostaba miles de millones a su ruina.",
        "short_hook": "Tesla estuvo a 72 horas de la bancarrota total antes de cambiar el mundo.",
        "short_punchline": "Hoy vale más que los 5 fabricantes de autos más grandes del planeta juntos."
    },
    {
        "title_es": "Cómo McDonald's Construyó un Imperio Inmobiliario Secreto",
        "title_en": "How McDonald's Built a Real Estate Empire: The Truth Behind Fast Food",
        "entity": "McDonald's Corporation",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "Ray Kroc no construyó su fortuna vendiendo hamburguesas con queso, sino convirtiendo a McDonald's en el mayor dueño de terrenos comerciales del planeta, cobrando alquileres obligatorios a sus franquiciados.",
        "hook": "Si crees que McDonald's está en el negocio de la comida rápida, estás equivocado. En realidad son los mayores terratenientes comerciales del planeta Tierra.",
        "short_hook": "McDonald's no gana dinero con hamburguesas: es una empresa inmobiliaria.",
        "short_punchline": "Poseen más de 40.000 propiedades en las esquinas más caras del mundo."
    },
    {
        "title_es": "Por Qué Zara Revolucionó la Moda: El Secreto de Amancio Ortega",
        "title_en": "The Secret Behind Zara: How Inditex Revolutionized Global Fashion",
        "entity": "Zara / Inditex",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "Mientras los diseñadores tardaban 9 meses en llevar una prenda a las tiendas, Amancio Ortega creó un sistema ultraveloz que diseña, fabrica y distribuye cualquier tendencia en menos de 15 días a todo el planeta.",
        "hook": "Amancio Ortega empezó como repartidor de camisas en un pueblo de España. Hoy es uno de los hombres más ricos del mundo gracias a un secreto logístico que humilló a la alta costura.",
        "short_hook": "Zara tarda solo 15 días en copiar una pasarela de París y ponerla en tus manos.",
        "short_punchline": "El imperio de la moda rápida que convirtió la ropa en un producto desechable."
    },
    {
        "title_es": "La Historia Secreta de Ferrari: De la Quiebra al Mayor Símbolo de Estatus",
        "title_en": "Ferrari: The Story Behind the Legend and Artificial Scarcity",
        "entity": "Ferrari",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "Enzo Ferrari solo vendía autos de calle para financiar sus autos de carreras. Hoy Ferrari domina el arte de la escasez artificial: si tienes el dinero no puedes comprarlo; ellos eligen a quién le permiten comprar.",
        "hook": "Ferrari tiene una lista negra de celebridades multimillonarias a las que les tiene prohibido volver a comprar uno de sus autos. No venden velocidad: venden exclusividad extrema.",
        "short_hook": "Tener millones en el banco no te garantiza poder comprar un Ferrari.",
        "short_punchline": "La marca que gana más dinero diciendo que 'no' que vendiendo coches."
    },
    {
        "title_es": "Cómo Samsung Superó a Todos: El Conglomerado que Gobierna un País",
        "title_en": "How Samsung Outsmarted Everyone: The Chaebol That Rules a Nation",
        "entity": "Samsung Group",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "Representa cerca del 20% del PIB de Corea del Sur. Fabrican desde barcos cargueros gigantes y hospitales hasta los microprocesadores y pantallas que Apple necesita para fabricar el iPhone.",
        "hook": "En Corea del Sur puedes nacer en un hospital de Samsung, vivir en un apartamento construido por Samsung, asegurar tu vida con Samsung y ser velado en una funeraria de Samsung.",
        "short_hook": "Samsung no es una marca de teléfonos: es el dueño del 20% de un país.",
        "short_punchline": "Apple compite contra ellos mientras les paga miles de millones por sus pantallas."
    },
    {
        "title_es": "TikTok: La Máquina de Dopamina que Cambió la Economía de Internet",
        "title_en": "TikTok: The Algorithm That Hijacked Human Attention",
        "entity": "TikTok / ByteDance",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "El algoritmo de recomendación de ByteDance descifró los deseos inconscientes del cerebro humano en fragmentos de 15 segundos, desatando una guerra geopolítica entre Washington y Pekín.",
        "hook": "No necesita saber quiénes son tus amigos ni a quién sigues. En solo 40 minutos de uso, el algoritmo de TikTok sabe más sobre tus debilidades psicológicas que tu propia familia.",
        "short_hook": "El algoritmo más adictivo jamás creado por la mente humana.",
        "short_punchline": "Un arma de captura de atención que Washington intentó prohibir por ley."
    },
    {
        "title_es": "Cómo Airbnb Cambió los Viajes: De Inflar Colchones a la Crisis de Vivienda",
        "title_en": "How Airbnb Changed Travel Forever: From Air Mattresses to Housing Crisis",
        "entity": "Airbnb",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "Tres jóvenes sin dinero para pagar el alquiler inflaron tres colchones de aire en su sala. Quince años después, Airbnb provocó la transformación del turismo mundial y la crisis inmobiliaria de las grandes capitales.",
        "hook": "Para pagar el alquiler de su departamento en San Francisco, compraron tres colchones inflables y cobraron 80 dólares la noche. Hoy controlan más habitaciones que los 5 mayores grupos hoteleros del mundo juntos.",
        "short_hook": "Tres colchones inflables crearon una empresa de 80.000 millones de dólares.",
        "short_punchline": "Cambiaron los viajes para siempre, pero encarecieron el alquiler en todo el planeta."
    },
    {
        "title_es": "La Verdad Sobre Bitcoin: El Secreto del Dinero que Nadie Puede Imprimir",
        "title_en": "The Truth About Bitcoin: The Digital Gold Revolution",
        "entity": "Bitcoin / Satoshi Nakamoto",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "Nació en las cenizas de la crisis bancaria de 2008 firmado por un creador anónimo que desapareció sin dejar rastro. De valer fracciones de centavo a convertirse en reserva de valor de estados y fondos de Wall Street.",
        "hook": "En 2010, un programador pagó 10.000 bitcoins por dos pizzas familiares. Hoy, ese dinero compraría rascacielos enteros en Nueva York y flotas de aviones privados.",
        "short_hook": "La historia del hombre que gastó cientos de millones en dos pizzas.",
        "short_punchline": "El dinero digital que ningún gobierno ni banco central puede devaluar."
    },
    {
        "title_es": "El Hombre Más Rico del Mundo: La Verdad Oculta Tras las Grandes Fortunas",
        "title_en": "The World's Richest Man: The Hidden Machinery of Extreme Wealth",
        "entity": "Grandes Fortunas & Dinero Global",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "Cómo los magnates más acaudalados de la historia estructuran fideicomisos, préstamos libres de impuestos y acciones corporativas para acumular cientos de miles de millones sin pagar impuestos sobre la renta.",
        "hook": "Los multimillonarios más ricos del mundo técnicamente no tienen salarios y no pagan impuestos sobre la renta. Viven de una fórmula financiera secreta: comprar, pedir prestado y jamás vender.",
        "short_hook": "El truco legal con el que los mayores multimillonarios pagan cero impuestos.",
        "short_punchline": "En la cima del capitalismo, las reglas del dinero son completamente diferentes."
    },
    {
        "title_es": "Las Empresas que Dominarán los Próximos 10 Años: La Carrera por el Futuro",
        "title_en": "Companies That Will Shape the Next 10 Years: The Battle for the Future",
        "entity": "Líderes de la Próxima Década",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "Desde la fusión nuclear y la computación cuántica hasta los centros de datos espaciales y la biotecnología: los conglomerados que están acaparando las patentes que regirán el siglo XXI.",
        "hook": "Mientras el mundo discute sobre las redes sociales de hoy, un puñado de corporaciones en la sombra ya patentó las tecnologías que decidirán quién controla la energía, la comida y la vida en 2035.",
        "short_hook": "Cinco empresas ya son dueñas de las patentes que controlarán el año 2035.",
        "short_punchline": "El monopolio del futuro no se ganará en la bolsa, sino en los laboratorios secretos."
    },
    {
        "title_es": "Ferrari vs Lamborghini: El Insulto que Creó a una Leyenda",
        "title_en": "Ferrari vs Lamborghini: The Insult That Created a Supercar Legend",
        "entity": "Ferrari vs Lamborghini",
        "category": "Guerras Empresariales",
        "pillar": "guerras_empresariales",
        "summary": "Ferruccio Lamborghini era un fabricante de tractores que fue a quejarse personalmente con Enzo Ferrari por el embrague roto de su 250 GT. Enzo lo despidió diciéndole: 'Un campesino no sabe conducir un Ferrari'. Ferruccio juró venganza y construyó el Miura para destronarlo.",
        "hook": "Enzo Ferrari miró a los ojos a un fabricante de tractores y le dijo: 'El problema no es el auto, el problema eres tú. Vuelve a tus tractores y déjame los deportivos a mí'. Ese insulto dio origen a Lamborghini.",
        "short_hook": "El insulto de Enzo Ferrari que creó a su peor pesadilla.",
        "short_punchline": "Nunca insultes a un mecánico terco con millones en el banco."
    },
    {
        "title_es": "La Oscura Biografía de Coca-Cola: Del Elixir con Cocaína al Monopolio del Agua",
        "title_en": "The Dark History of Coca-Cola: From Cocaine Elixir to Water Monopoly",
        "entity": "Coca-Cola",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "Creada en 1886 por un farmacéutico morfinómano en Atlanta como jarabe con extracto de coca y nuez de cola. La biografía de cómo una bebida local esquivó prohibiciones, inventó la figura moderna de Santa Claus y compró acuíferos en todo el mundo.",
        "hook": "En 1886, un veterano de guerra adicto a la morfina inventó un jarabe oscuro en una olla de latón para calmar sus dolores. Ciento cuarenta años después, una sola compañía consume más agua limpia que naciones enteras.",
        "short_hook": "La fórmula de Coca-Cola comenzó como medicina para un adicto a la morfina.",
        "short_punchline": "Hoy gastan 4.000 millones al año para que nunca olvides su color rojo."
    },
    {
        "title_es": "Ford vs Ferrari: La Venganza de Le Mans 1966",
        "title_en": "Ford vs Ferrari: The $25 Million Revenge at Le Mans 1966",
        "entity": "Ford vs Ferrari",
        "category": "Guerras Empresariales",
        "pillar": "guerras_empresariales",
        "summary": "Henry Ford II gastó millones auditando a Ferrari para comprarla en 1963. En el último segundo, Enzo Ferrari canceló el trato por no ceder el control de las carreras. Furioso, Ford ordenó crear el GT40 con un único objetivo: humillar a Ferrari en Le Mans.",
        "hook": "Enzo Ferrari hizo esperar semanas a los abogados de Ford en Módena, solo para rechazar una oferta de 18 millones de dólares con una sola palabra en tinta morada. Henry Ford II juró venganza cueste lo que cueste.",
        "short_hook": "El hombre que gastó 25 millones de dólares solo para vengarse de Enzo Ferrari.",
        "short_punchline": "Le Mans 1966 no fue una carrera de autos: fue una vendetta personal entre dos imperios."
    },
    {
        "title_es": "Nike y Phil Knight: El Maletero que Conquistó el Deporte Mundial",
        "title_en": "Shoe Dog: How Phil Knight Built the $150 Billion Nike Empire",
        "entity": "Nike / Phil Knight",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "Phil Knight vendía zapatillas japonesas Onitsuka Tiger desde el maletero de su automóvil Plymouth verde. Su entrenador Bill Bowerman arruinó la plancha de waffles de su esposa para inventar la suela de goma que cambió el calzado para siempre.",
        "hook": "En 1964, un contador tímido de Oregón empezó a vender zapatillas desde la cajuela de su coche en pistas de atletismo polvorientas. Cuarenta años después, el logo de 35 dólares que diseñó una estudiante era el símbolo más reconocido del planeta.",
        "short_hook": "El hombre que creó un imperio de 150.000 millones vendiendo zapatos desde su cajuela.",
        "short_punchline": "Pagaron solo 35 dólares por el logo del Swoosh de Nike."
    },
    {
        "title_es": "Adidas vs Puma: La Guerra a Muerte de los Hermanos Dassler",
        "title_en": "Adidas vs Puma: The Fratricidal Hatred That Split a Town in Two",
        "entity": "Adidas vs Puma",
        "category": "Guerras Empresariales",
        "pillar": "guerras_empresariales",
        "summary": "Adolf y Rudolf Dassler comenzaron fabricando calzado deportivo en la lavandería de su madre en Baviera. Durante la Segunda Guerra Mundial el odio personal y las acusaciones mutuas quebraron a la familia, dividiendo al pueblo de Herzogenaurach en dos bandos irreconciliables.",
        "hook": "Un río dividía el pueblo alemán de Herzogenaurach. Si cruzabas el puente con zapatillas Adidas a la orilla de Puma, los camareros se negaban a servirte y las familias desheredaban a sus hijos por casarse con el rival.",
        "short_hook": "La guerra entre dos hermanos que dividió una ciudad entera por la mitad.",
        "short_punchline": "Están enterrados en el mismo cementerio, pero en extremos opuestos para no verse jamás."
    },
    {
        "title_es": "Red Bull: La Empresa que No Fabrica Bebidas",
        "title_en": "Red Bull: The Marketing Machine That Doesn't Make Drinks",
        "entity": "Red Bull / Dietrich Mateschitz",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "Dietrich Mateschitz descubrió una bebida dulce tailandesa para camioneros llamada Krating Daeng. No construyó fábricas ni embotelladoras: subcontrató todo y destinó un tercio de cada lata a financiar aviones acrobáticos, saltos desde la estratosfera y escuderías de Fórmula 1.",
        "hook": "Red Bull no posee una sola fábrica de refrescos en todo el planeta. Es una empresa de medios de comunicación y deportes extremos que financia su imperio vendiendo latas de aluminio con cafeína.",
        "short_hook": "La empresa de bebidas más famosa del mundo no tiene ni una sola fábrica.",
        "short_punchline": "Un tercio de cada lata que compras va directo a financiar autos de carreras y paracaidistas."
    },
    {
        "title_es": "Nintendo: De la Yakuza a Super Mario (El Secreto de 1889)",
        "title_en": "Nintendo's Secret 1889 Origins: From Yakuza Cards to Global Domination",
        "entity": "Nintendo",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "Fundada en Kioto en 1889 por Fusajiro Yamauchi fabricando barajas artesanales de Hanafuda usadas en los garitos ilegales de juego de la Yakuza. Pasaron por hoteles del amor y taxis antes de que un conserje cambiara el destino de la empresa inventando juguetes electrónicos.",
        "hook": "Cien años antes de que existiera Super Mario, Nintendo era un negocio clandestino en los callejones de Kioto que proveía cartas de juego a los jefes de la mafia japonesa Yakuza.",
        "short_hook": "Nintendo se fundó en 1889 para abastecer a la mafia japonesa.",
        "short_punchline": "De garitos ilegales de juego a controlar la infancia de tres generaciones."
    },
    {
        "title_es": "Porsche: El Pacto Secreto y la Dinastía que Gobierna Volkswagen",
        "title_en": "Porsche: The Secret Pact, Hitler's Beetle & The Family Ruling Europe",
        "entity": "Porsche / Familia Piëch",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "Ferdinand Porsche diseñó el 'Auto del Pueblo' (Käfer) bajo encargo directo del régimen nazi. Décadas después, en 2008, su nieto Wolfgang Porsche intentó comprar en secreto al gigante Volkswagen mediante opciones financieras, desatando una guerra dinástica que casi quiebra a Alemania.",
        "hook": "En 2008, un pequeño fabricante de deportivos de lujo llamado Porsche casi compra en secreto a Volkswagen, una empresa diez veces más grande, en la jugada financiera más audaz y peligrosa de la historia del automóvil.",
        "short_hook": "El día que Porsche intentó comprar al gigante Volkswagen en secreto.",
        "short_punchline": "Una dinastía familiar que controla los mayores fabricantes de autos de Europa."
    },
    {
        "title_es": "Lego: El Carpintero que Sobrevivió a 3 Incendios para Dominar el Planeta",
        "title_en": "Lego: How a Bankrupt Danish Carpenter Built the Toy Kingdom",
        "entity": "Lego / Ole Kirk Christiansen",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "Ole Kirk Christiansen perdió su taller en tres incendios catastróficos y vio morir a su esposa en plena Gran Depresión. Se negó a rendirse, cambió la madera por máquinas de inyección de plástico británicas y diseñó el sistema de tubos entrelazados con tolerancia de 0,002 milímetros.",
        "hook": "Su carpintería se quemó tres veces hasta los cimientos. Sus vecinos le dijeron que estaba loco por fabricar bloques de plástico baratos. Hoy se fabrican más de 100.000 piezas de Lego cada minuto.",
        "short_hook": "El hombre que vio quemarse su negocio 3 veces y terminó creando Lego.",
        "short_punchline": "Hay más de 80 bloques de Lego por cada habitante del planeta Tierra."
    },
    {
        "title_es": "Rolex: El Huérfano que Inventó el Lujo y la Fundación Secreta de Ginebra",
        "title_en": "Rolex: The Orphan Who Invented the Modern Luxury Watch",
        "entity": "Rolex / Hans Wilsdorf",
        "category": "Titanes & Innovación",
        "pillar": "titanes_innovacion",
        "summary": "Hans Wilsdorf quedó huérfano a los 12 años en Baviera. Inventó el primer reloj de pulsera resistente al agua (Oyster) y cruzó el Canal de la Mancha en la muñeca de Mercedes Gleitze para demostrarlo. Tras la muerte de su esposa, donó el 100% de Rolex a una fundación benéfica secreta que no tiene dueños ni paga dividendos.",
        "hook": "La marca de lujo más deseada de la Tierra no cotiza en bolsa, no tiene accionistas y no le pertenece a nadie: es propiedad de una fundación privada que dona sus beneficios en secreto.",
        "short_hook": "Rolex no tiene accionistas y no reparte dividendos a nadie.",
        "short_punchline": "Un huérfano de 12 años creó un imperio blindado que nadie puede comprar."
    },

    # =========================================================================
    # EXPANSIÓN v2 — 50 TEMAS NUEVOS DE ALTO POTENCIAL VIRAL (Oct 2026)
    # =========================================================================

    # --- MONOPOLIOS COTIDIANOS (nuevos) ---
    {"title_es": "Visa y Mastercard: El Peaje Invisible en Cada Compra del Planeta", "title_en": "Visa & Mastercard: The Invisible Tax on Every Purchase", "entity": "Visa / Mastercard", "category": "Monopolios Cotidianos", "pillar": "cotidianos", "summary": "Dos empresas controlan el 90% de los pagos electrónicos globales, cobrando comisiones invisibles en cada transacción.", "hook": "Cada vez que pasas la tarjeta, dos empresas cobran un impuesto que ni siquiera ves.", "short_hook": "¿Sabías que pagas un impuesto invisible en cada compra?", "short_punchline": "Visa y Mastercard ganan más que todos los bancos del mundo."},
    {"title_es": "Corning: La Empresa que Fabrica Todas las Pantallas del Mundo", "title_en": "Corning: The Company Behind Every Screen You Touch", "entity": "Corning Incorporated", "category": "Monopolios Cotidianos", "pillar": "cotidianos", "summary": "El vidrio Gorilla Glass de Corning protege el 80% de los smartphones del planeta. Un monopolio invisible de 170 años.", "hook": "Una empresa de 170 años fabrica el vidrio que protege todos tus dispositivos.", "short_hook": "¿Quién fabrica la pantalla de tu teléfono? Una sola empresa.", "short_punchline": "170 años de monopolio del vidrio que nunca viste."},
    {"title_es": "Spotify: La Plataforma que Paga $0.003 Por Canción a los Artistas", "title_en": "Spotify: Paying Artists $0.003 Per Stream", "entity": "Spotify", "category": "Monopolios Cotidianos", "pillar": "cotidianos", "summary": "Spotify controla el 31% del streaming musical global pero paga fracciones de centavo a los artistas mientras genera miles de millones.", "hook": "Tu artista favorito necesita 300.000 reproducciones para ganar lo que tú pagas de suscripción.", "short_hook": "Spotify paga menos de un centavo por canción.", "short_punchline": "300.000 streams = un mes de tu suscripción."},
    {"title_es": "Autodesk: El Software que Secuestra a Todos los Arquitectos del Mundo", "title_en": "Autodesk: The Software Holding Every Architect Hostage", "entity": "Autodesk", "category": "Monopolios Cotidianos", "pillar": "cotidianos", "summary": "AutoCAD y Revit son obligatorios para construir cualquier edificio. Autodesk subió precios 300% al cambiar a suscripción.", "hook": "No puedes construir un edificio legalmente sin pagarle a una sola empresa de software.", "short_hook": "¿Quieres construir un edificio? Necesitas pagarle a esta empresa.", "short_punchline": "Monopolio del diseño: no hay alternativa real."},

    # --- TRUE CRIME & FRAUDES (nuevos) ---
    {"title_es": "FTX y Sam Bankman-Fried: El Robo de $8.000 Millones en Crypto", "title_en": "FTX & SBF: The $8 Billion Crypto Heist", "entity": "FTX / Sam Bankman-Fried", "category": "True Crime & Fraudes", "pillar": "true_crime", "summary": "Sam Bankman-Fried mezcló fondos de clientes con su fondo Alameda Research, provocando el colapso de FTX y la pérdida de miles de millones.", "hook": "Vivía en un penthouse de $40 millones en Bahamas mientras robaba los ahorros crypto de millones de personas.", "short_hook": "El genio crypto que robó $8.000 millones.", "short_punchline": "De héroe de Forbes a prisionero federal en 12 meses."},
    {"title_es": "Enron: La Mentira Contable que Destruyó 20.000 Empleos", "title_en": "Enron: The Accounting Lie That Destroyed 20,000 Jobs", "entity": "Enron Corporation", "category": "True Crime & Fraudes", "pillar": "true_crime", "summary": "Enron falsificó sus estados financieros durante años, engañando a inversores y empleados hasta su espectacular colapso en 2001.", "hook": "La séptima empresa más grande de Estados Unidos era un castillo de naipes construido con facturas falsas.", "short_hook": "Enron engañó a todo Wall Street durante años.", "short_punchline": "20.000 empleados perdieron todo: ahorros, pensión y trabajo."},
    {"title_es": "Do Kwon y Terra Luna: Los $40.000 Millones que Se Evaporaron en 48 Horas", "title_en": "Do Kwon & Terra Luna: $40B Vanished in 48 Hours", "entity": "Terra Luna / Do Kwon", "category": "True Crime & Fraudes", "pillar": "true_crime", "summary": "La stablecoin UST de Do Kwon colapsó en mayo 2022, destruyendo $40.000 millones y las vidas de miles de inversores.", "hook": "Prometió una moneda estable respaldada por un algoritmo. El algoritmo falló y se evaporaron $40.000 millones en dos días.", "short_hook": "$40.000 millones desaparecieron en 48 horas.", "short_punchline": "El algoritmo mágico era un castillo de arena."},
    {"title_es": "Elizabeth Holmes y Theranos: La Gota de Sangre que Engañó a Todos", "title_en": "Elizabeth Holmes: The Blood Drop That Fooled Everyone", "entity": "Elizabeth Holmes / Theranos", "category": "True Crime & Fraudes", "pillar": "true_crime", "summary": "Holmes prometió revolucionar los análisis de sangre con una sola gota. Todo era mentira. Engañó a inversores, pacientes y al gobierno.", "hook": "La mujer más joven en convertirse en multimillonaria por mérito propio. Todo era una mentira.", "short_hook": "Prometió diagnosticar 200 enfermedades con una gota de sangre.", "short_punchline": "La máquina nunca funcionó. Ni una sola vez."},

    # --- PODER EN LA SOMBRA & DINASTÍAS (nuevos) ---
    {"title_es": "BlackRock: La Empresa que Controla $10 Billones y Nadie Conoce", "title_en": "BlackRock: The Company That Owns $10 Trillion and Nobody Knows", "entity": "BlackRock", "category": "Poder en la Sombra & Dinastías", "pillar": "dinastias", "summary": "BlackRock es el mayor gestor de activos del mundo con $10 billones. Es accionista mayoritario de casi todas las empresas del S&P 500.", "hook": "Una sola empresa es accionista de Apple, Microsoft, Amazon, Google, y casi todas las empresas que conoces.", "short_hook": "¿Quién es el verdadero dueño de todas las empresas?", "short_punchline": "BlackRock tiene más dinero que el PIB de Japón."},
    {"title_es": "La Familia Walton: La Dinastía Más Rica de EE.UU. que Nadie Envidia", "title_en": "The Walton Family: America's Richest Dynasty Nobody Envies", "entity": "Walton Family / Walmart", "category": "Poder en la Sombra & Dinastías", "pillar": "dinastias", "summary": "Los Walton controlan Walmart, la empresa más grande del mundo. Sus empleados dependen de cupones de comida del gobierno.", "hook": "La familia más rica de América paga salarios tan bajos que sus empleados necesitan ayuda del gobierno para comer.", "short_hook": "Los Walton tienen $250.000 millones. Sus empleados no llegan a fin de mes.", "short_punchline": "El mayor empleador privado del mundo paga salarios de pobreza."},
    {"title_es": "McKinsey: La Consultora Secreta que Asesora a Dictadores y Corporaciones", "title_en": "McKinsey: The Secret Consulting Firm Behind Dictators and Corporations", "entity": "McKinsey & Company", "category": "Poder en la Sombra & Dinastías", "pillar": "dinastias", "summary": "McKinsey ha asesorado simultáneamente a gobiernos, sus reguladores Y las empresas que esos gobiernos regulan. También asesoró a Purdue Pharma sobre cómo vender más opioides.", "hook": "La firma de consultoría más poderosa del mundo asesoró a Purdue Pharma sobre cómo vender más opioides.", "short_hook": "McKinsey aconsejó vender más opioides. Murieron 500.000 personas.", "short_punchline": "La consultora que cobra millones por optimizar la miseria."},
    {"title_es": "Los Sackler y Purdue Pharma: La Familia que Creó la Crisis de Opioides", "title_en": "The Sackler Family: The Dynasty Behind the Opioid Crisis", "entity": "Sackler Family / Purdue Pharma", "category": "Poder en la Sombra & Dinastías", "pillar": "dinastias", "summary": "Los Sackler crearon OxyContin, minimizaron su adicción, y ganaron $13.000 millones mientras 500.000 americanos morían de sobredosis.", "hook": "Una familia vendía pastillas que sabían eran adictivas. Medio millón de personas murieron.", "short_hook": "La familia Sackler ganó $13.000 millones matando gente.", "short_punchline": "Pagaron $6.000 millones de multa. Siguen siendo multimillonarios."},

    # --- GUERRA PSICOLÓGICA & ADICCIÓN (nuevos) ---
    {"title_es": "Shein: La Moda Desechable que Produce 10.000 Diseños al Día", "title_en": "Shein: The Disposable Fashion Empire Producing 10,000 Designs Daily", "entity": "Shein", "category": "Guerra Psicológica & Adicción", "pillar": "adiccion", "summary": "Shein usa IA para copiar diseños en 3 días, produce ropa desechable de $2 y genera más CO2 que el transporte aéreo global.", "hook": "Compras una camiseta de $2 que se desintegra después de 3 lavados. Es diseño intencional.", "short_hook": "Shein produce 10.000 diseños nuevos al día. ¿A qué costo?", "short_punchline": "Fast fashion: te hacen sentir que necesitas ropa nueva cada semana."},
    {"title_es": "Nestlé y el Agua: La Privatización del Recurso Más Básico", "title_en": "Nestlé and Water: Privatizing the Most Basic Human Need", "entity": "Nestlé Waters", "category": "Guerra Psicológica & Adicción", "pillar": "adiccion", "summary": "Nestlé extrae millones de litros de agua de comunidades vulnerables, la embotella y la revende con un margen del 4.000%.", "hook": "El CEO de Nestlé dijo que el agua NO debería ser un derecho humano. Luego la embotelló y la vendió.", "short_hook": "Nestlé dijo que el agua NO es un derecho humano.", "short_punchline": "Extraen agua gratis y la venden con 4.000% de margen."},
    {"title_es": "OnlyFans: La Plataforma que Se Queda con el 20% de Todo", "title_en": "OnlyFans: The Platform Taking 20% of Everything", "entity": "OnlyFans / Fenix International", "category": "Guerra Psicológica & Adicción", "pillar": "adiccion", "summary": "OnlyFans cobra 20% de comisión a sus creadores. El dueño es un empresario británico que ganó $500 millones sin aparecer en cámara.", "hook": "El dueño de OnlyFans ganó $500 millones. Nunca ha mostrado su cara en la plataforma.", "short_hook": "El hombre que gana $500 millones sin mostrar la cara.", "short_punchline": "OnlyFans se queda con 20 centavos de cada dólar."},

    # --- GEOPOLÍTICA & CUELLOS DE BOTELLA (nuevos) ---
    {"title_es": "El Canal de Panamá: El Cuello de Botella que Controla el Comercio Mundial", "title_en": "The Panama Canal: The Chokepoint Controlling World Trade", "entity": "Canal de Panamá / ACP", "category": "Geopolítica & Cuellos de Botella", "pillar": "geopolitica", "summary": "El 5% del comercio mundial pasa por una zanja de 80km en Centroamérica. La sequía de 2023 redujo el tráfico y disparó los precios globales.", "hook": "Una zanja de 80 kilómetros en Centroamérica controla el 5% de todo el comercio mundial.", "short_hook": "Si este canal se cierra, el mundo se paraliza.", "short_punchline": "80 kilómetros de agua controlan la economía global."},
    {"title_es": "Taiwan y TSMC: La Isla que Fabrica el 92% de los Chips del Mundo", "title_en": "Taiwan & TSMC: The Island Making 92% of Advanced Chips", "entity": "TSMC / Taiwan", "category": "Geopolítica & Cuellos de Botella", "pillar": "geopolitica", "summary": "TSMC en Taiwan fabrica el 92% de los chips más avanzados. Si China invade Taiwan, la economía mundial colapsa.", "hook": "Una isla del tamaño de Maryland fabrica el 92% de los chips que necesita la humanidad.", "short_hook": "Si China invade Taiwan, tu iPhone dejará de existir.", "short_punchline": "92% de los chips avanzados del mundo salen de una sola isla."},
    {"title_es": "Rusia y el Gas: La Llave Energética que Paralizó a Europa", "title_en": "Russia & Gas: The Energy Weapon That Froze Europe", "entity": "Gazprom / Nord Stream", "category": "Geopolítica & Cuellos de Botella", "pillar": "geopolitica", "summary": "Europa dependía del gas ruso al 40%. Cuando Putin cerró la llave, la factura energética se triplicó y la industria alemana se paralizó.", "hook": "Un solo hombre cerró una llave de gas y 400 millones de europeos pasaron frío.", "short_hook": "Putin cerró una llave y Europa se congeló.", "short_punchline": "40% del gas europeo venía de un solo país."},

    # --- INTELIGENCIA ARTIFICIAL & BIG TECH (nuevos) ---
    {"title_es": "Palantir: El Gran Hermano que Usan los Gobiernos para Espiarte", "title_en": "Palantir: The Big Brother Governments Use to Spy on You", "entity": "Palantir Technologies", "category": "Inteligencia Artificial & Big Tech", "pillar": "ia_tech", "summary": "Palantir vende software de vigilancia masiva a la CIA, el FBI, ICE y docenas de gobiernos. Su fundador Peter Thiel es el libertario más paradójico de Silicon Valley.", "hook": "Una empresa de Silicon Valley le vende a la CIA la herramienta más poderosa de vigilancia masiva jamás creada.", "short_hook": "Palantir sabe más de ti que Google y Facebook juntos.", "short_punchline": "La CIA y el FBI son sus mejores clientes."},
    {"title_es": "Meta y el Metaverso: Cómo Quemar $50.000 Millones en una Idea que Nadie Quería", "title_en": "Meta's Metaverse: How to Burn $50 Billion on an Idea Nobody Wanted", "entity": "Meta Platforms / Metaverse", "category": "Inteligencia Artificial & Big Tech", "pillar": "ia_tech", "summary": "Mark Zuckerberg apostó todo al Metaverso, quemó $50.000 millones, y los usuarios no aparecieron. El pivot más caro de la historia tech.", "hook": "Zuckerberg cambió el nombre de Facebook y apostó $50.000 millones a un mundo virtual que nadie pidió.", "short_hook": "$50.000 millones quemados en un mundo que nadie visitó.", "short_punchline": "El pivot más caro de la historia de Silicon Valley."},
    {"title_es": "CrowdStrike: El Error de Software que Paralizó al Mundo en Julio 2024", "title_en": "CrowdStrike: The Software Bug That Crashed the World", "entity": "CrowdStrike", "category": "Inteligencia Artificial & Big Tech", "pillar": "ia_tech", "summary": "Una actualización defectuosa de CrowdStrike causó la mayor caída informática de la historia: aeropuertos, bancos, hospitales y bolsas paralizados.", "hook": "Una sola línea de código defectuosa paralizó aeropuertos, bancos y hospitales en todo el mundo.", "short_hook": "Una actualización de software paralizó el mundo entero.", "short_punchline": "Un solo archivo corrupto causó $10.000 millones en pérdidas."},
    {"title_es": "Anthropic y la Carrera por la IA Segura: ¿Salvadores o Monopolistas?", "title_en": "Anthropic and the AI Safety Race: Saviors or Monopolists?", "entity": "Anthropic", "category": "Inteligencia Artificial & Big Tech", "pillar": "ia_tech", "summary": "Fundada por ex-empleados de OpenAI preocupados por la seguridad. Ahora recibe miles de millones de Amazon y Google para competir en la misma carrera.", "hook": "Se fueron de OpenAI porque era muy peligroso. Ahora hacen exactamente lo mismo pero con más dinero.", "short_hook": "Se fueron de OpenAI por miedo a la IA. Ahora compiten contra ellos.", "short_punchline": "La ironía de los 'salvadores' que buscan los mismos miles de millones."},

    # --- GUERRAS EMPRESARIALES (nuevos — categoría que estaba débil) ---
    {"title_es": "Uber vs Taxis: La Guerra Ilegal que Cambió el Transporte Para Siempre", "title_en": "Uber vs Taxis: The Illegal War That Changed Transport Forever", "entity": "Uber vs Taxis", "category": "Guerras Empresariales", "pillar": "guerras_empresariales", "summary": "Uber operó ilegalmente en docenas de ciudades, usó el programa secreto Greyball para esquivar a la policía, y destruyó una industria de siglos.", "hook": "Uber entró ilegalmente a ciudades, engañó a la policía con software espía, y ganó.", "short_hook": "Uber usó un software secreto para engañar a la policía.", "short_punchline": "Operaron ilegalmente hasta que era demasiado tarde para detenerlos."},
    {"title_es": "Samsung vs Apple: La Guerra de Patentes de $2.000 Millones", "title_en": "Samsung vs Apple: The $2 Billion Patent War", "entity": "Samsung vs Apple", "category": "Guerras Empresariales", "pillar": "guerras_empresariales", "summary": "Samsung copió el diseño del iPhone. Apple demandó por $2.000 millones. Samsung fabricaba los chips de Apple. La guerra más absurda de la tecnología.", "hook": "Apple demandó a Samsung por copiar el iPhone. Samsung fabricaba los chips del iPhone.", "short_hook": "Apple demandó a su propio proveedor de chips.", "short_punchline": "Tu rival fabrica las piezas de tu propio producto."},
    {"title_es": "Google vs Microsoft: La Batalla por el Futuro de la Búsqueda con IA", "title_en": "Google vs Microsoft: The AI Search War", "entity": "Google vs Microsoft / Bing AI", "category": "Guerras Empresariales", "pillar": "guerras_empresariales", "summary": "Microsoft invirtió $13.000 millones en OpenAI y lanzó Copilot. Google entró en pánico y aceleró Gemini. La guerra que redefinirá internet.", "hook": "Microsoft apostó $13.000 millones contra el monopolio de búsqueda de Google. La guerra más cara de la historia tech.", "short_hook": "Microsoft gastó $13.000 millones para matar a Google.", "short_punchline": "La guerra de la IA que redefinirá internet para siempre."},
    {"title_es": "Boeing vs Airbus: El Duopolio que Controla Todos los Aviones del Cielo", "title_en": "Boeing vs Airbus: The Duopoly Controlling Every Plane in the Sky", "entity": "Boeing vs Airbus", "category": "Guerras Empresariales", "pillar": "guerras_empresariales", "summary": "Solo dos empresas fabrican aviones comerciales grandes. Boeing recorta costos y mata gente. Airbus recibe subsidios europeos. No hay tercera opción.", "hook": "No importa en qué aerolínea vueles: tu avión lo hizo una de solo dos empresas del planeta.", "short_hook": "Solo 2 empresas fabrican los aviones del mundo.", "short_punchline": "Duopolio perfecto: no hay competencia real."},
    {"title_es": "SpaceX vs NASA: Cómo un Millonario le Quitó el Espacio al Gobierno", "title_en": "SpaceX vs NASA: How a Billionaire Stole Space from the Government", "entity": "SpaceX vs NASA", "category": "Guerras Empresariales", "pillar": "guerras_empresariales", "summary": "SpaceX lanza cohetes por 10x menos que NASA. Ahora la agencia espacial depende de una empresa privada para llegar al espacio.", "hook": "La NASA ya no puede llevar astronautas al espacio sin pedirle un taxi a Elon Musk.", "short_hook": "NASA no puede ir al espacio sin SpaceX.", "short_punchline": "El gobierno más poderoso del mundo depende de una empresa privada."},

    # --- ASCENSO Y CAÍDA (nuevos — categoría que estaba débil) ---
    {"title_es": "Kodak: La Empresa que Inventó la Cámara Digital y Se Negó a Usarla", "title_en": "Kodak: The Company That Invented Digital Photography and Refused to Use It", "entity": "Kodak", "category": "Ascenso y Caída de Gigantes", "pillar": "ascenso_caida", "summary": "Un ingeniero de Kodak inventó la cámara digital en 1975. Los ejecutivos enterraron el invento para proteger el negocio del film. Kodak quebró en 2012.", "hook": "Kodak inventó la cámara digital en 1975 y la escondió para no matar su propio negocio. Alguien más la usó.", "short_hook": "Kodak inventó la cámara digital... y la escondió.", "short_punchline": "Protegieron el negocio viejo y perdieron el nuevo."},
    {"title_es": "Yahoo: De Valer $125.000 Millones a Venderse por Nada", "title_en": "Yahoo: From $125 Billion to Sold for Scraps", "entity": "Yahoo", "category": "Ascenso y Caída de Gigantes", "pillar": "ascenso_caida", "summary": "Yahoo rechazó comprar Google por $1 millón, rechazó la oferta de Microsoft por $44.000 millones, y terminó vendiéndose a Verizon por una fracción.", "hook": "Yahoo pudo comprar Google por $1 millón. Dijo que no. Luego rechazó $44.000 millones de Microsoft.", "short_hook": "Yahoo rechazó comprar Google por $1 millón.", "short_punchline": "La peor serie de decisiones en la historia de internet."},
    {"title_es": "Toys R Us: El Gigante de los Juguetes que Amazon Destrozó", "title_en": "Toys R Us: The Toy Giant That Amazon Destroyed", "entity": "Toys R Us", "category": "Ascenso y Caída de Gigantes", "pillar": "ascenso_caida", "summary": "Toys R Us dominó los juguetes por 70 años. Amazon y los fondos buitre la cargaron de deuda hasta destruirla. 30.000 empleados perdieron su trabajo.", "hook": "Los fondos de inversión compraron Toys R Us, la llenaron de deuda, y la dejaron morir. Se quedaron con el dinero.", "short_hook": "Los fondos buitre compraron Toys R Us y la mataron.", "short_punchline": "30.000 empleados perdieron su trabajo. Los fondos se quedaron con los millones."},
    {"title_es": "Vine: La Red Social que Inventó los Videos Cortos y Murió en Manos de Twitter", "title_en": "Vine: The App That Invented Short Videos and Died", "entity": "Vine / Twitter", "category": "Ascenso y Caída de Gigantes", "pillar": "ascenso_caida", "summary": "Vine inventó los videos de 6 segundos antes que TikTok. Twitter la compró y la mató. Los creadores se fueron a YouTube.", "hook": "La app que inventó los videos cortos fue asesinada por Twitter. Años después, TikTok copió la idea y vale $250.000 millones.", "short_hook": "Twitter mató a Vine. TikTok robó su idea y vale $250B.", "short_punchline": "Inventaron el formato que domina internet... y lo tiraron a la basura."},
    {"title_es": "Sears: De Catálogo del Siglo XX a la Ruina del Siglo XXI", "title_en": "Sears: From America's Amazon to Total Ruin", "entity": "Sears Holdings", "category": "Ascenso y Caída de Gigantes", "pillar": "ascenso_caida", "summary": "Sears fue el Amazon del siglo XX: vendía TODO por catálogo e inventó las compras a distancia. Su CEO destruyó la empresa aplicando filosofía libertaria.", "hook": "Sears inventó las compras por catálogo 100 años antes que Amazon. Su propio CEO la destruyó.", "short_hook": "Sears era el Amazon de 1900. Su CEO la destruyó.", "short_punchline": "El hombre que compró Sears la usó como cajero automático personal."},
    {"title_es": "Theranos: La Startup de $9.000 Millones que Nunca Funcionó", "title_en": "Theranos: The $9 Billion Startup That Never Worked", "entity": "Theranos / Elizabeth Holmes", "category": "Ascenso y Caída de Gigantes", "pillar": "ascenso_caida", "summary": "Elizabeth Holmes convenció a Kissinger, Murdoch y Walgreens de invertir miles de millones en una máquina de sangre que nunca funcionó.", "hook": "La mujer más joven en ser billonaria de Silicon Valley. Su empresa nunca hizo funcionar ni un solo test.", "short_hook": "$9.000 millones invertidos en algo que nunca funcionó.", "short_punchline": "Ni un solo test de sangre funcionó correctamente."},

    # --- TITANES & INNOVACIÓN (nuevos) ---
    {"title_es": "IKEA: El Sueco que Se Hizo Rico Vendiendo Muebles que Tú Armas", "title_en": "IKEA: The Genius Who Got Rich Selling Furniture You Build Yourself", "entity": "IKEA / Ingvar Kamprad", "category": "Titanes & Innovación", "pillar": "titanes_innovacion", "summary": "Ingvar Kamprad inventó los muebles en paquete plano. Te vende un armario que tú armas con una llave Allen. Genio o estafador.", "hook": "Te cobra por armarlo tú mismo. Y encima le das las gracias.", "short_hook": "IKEA te cobra por hacer el trabajo tú mismo.", "short_punchline": "Inventó una empresa donde el cliente trabaja gratis."},
    {"title_es": "SpaceX: De 3 Cohetes Estrellados a Monopolizar el Espacio", "title_en": "SpaceX: From 3 Crashed Rockets to Space Monopoly", "entity": "SpaceX", "category": "Titanes & Innovación", "pillar": "titanes_innovacion", "summary": "Los 3 primeros cohetes de SpaceX explotaron. Musk estaba a días de la quiebra. Hoy controlan el 80% de los lanzamientos comerciales.", "hook": "Tres cohetes explotaron. El cuarto funcionó con los últimos dólares de Elon Musk.", "short_hook": "Los 3 primeros cohetes de SpaceX explotaron.", "short_punchline": "Del borde de la quiebra al monopolio del espacio."},
    {"title_es": "Costco: La Tienda que Pierde Dinero Vendiendo Hot Dogs a $1.50 desde 1985", "title_en": "Costco: Losing Money on $1.50 Hot Dogs Since 1985", "entity": "Costco", "category": "Titanes & Innovación", "pillar": "titanes_innovacion", "summary": "Costco vende hot dogs a $1.50 desde 1985 a pérdida intencional. Su verdadero negocio son las membresías de $60/año. Genio estratégico.", "hook": "El CEO amenazó con matar al que subiera el precio del hot dog. Llevan 40 años a $1.50.", "short_hook": "Costco vende hot dogs a pérdida desde 1985. ¿Por qué?", "short_punchline": "El hot dog es el cebo. La membresía es la trampa."},
    {"title_es": "Dyson: El Ingeniero que Hizo 5.127 Prototipos Antes de Triunfar", "title_en": "Dyson: 5,127 Failed Prototypes Before Success", "entity": "Dyson / James Dyson", "category": "Titanes & Innovación", "pillar": "titanes_innovacion", "summary": "James Dyson construyó 5.127 aspiradoras fallidas en 15 años. Ningún banco le prestó dinero. Hoy vale más que la Reina de Inglaterra.", "hook": "5.127 fracasos en 15 años. El fracaso 5.128 creó una empresa de $7.000 millones.", "short_hook": "5.127 aspiradoras que fallaron antes de una que funcionó.", "short_punchline": "15 años de fracaso continuo hasta convertirse en multimillonario."},

    # --- TEMAS EXTRA DE ALTO POTENCIAL VIRAL ---
    {"title_es": "La Mafia del Aguacate: Los Cárteles que Controlan tu Guacamole", "title_en": "The Avocado Mafia: Drug Cartels Controlling Your Guacamole", "entity": "Cárteles del Aguacate / Michoacán", "category": "Geopolítica & Cuellos de Botella", "pillar": "geopolitica", "summary": "Los cárteles mexicanos controlan la producción de aguacate en Michoacán. Extorsión, asesinatos y deforestación detrás de cada tostada de aguacate.", "hook": "Cada vez que comes guacamole, estás financiando indirectamente a un cártel mexicano.", "short_hook": "Tu aguacate financia a los cárteles mexicanos.", "short_punchline": "La fruta de moda tiene sangre en cada caja."},
    {"title_es": "3M: La Empresa que Envenenó el Agua del Mundo con PFAS y Lo Sabía", "title_en": "3M: The Company That Poisoned the World's Water with PFAS", "entity": "3M Corporation / PFAS", "category": "Guerra Psicológica & Adicción", "pillar": "adiccion", "summary": "3M fabricó PFAS ('químicos eternos') durante décadas sabiendo que eran tóxicos. Ahora están en la sangre del 98% de los humanos.", "hook": "El 98% de los humanos tiene químicos de 3M en la sangre. Lo sabían desde los años 70.", "short_hook": "El 98% de los humanos tiene veneno de 3M en la sangre.", "short_punchline": "Los 'químicos eternos' nunca desaparecen de tu cuerpo."},
    {"title_es": "Inditex y la Explotación: Quién Cose Tu Ropa de Zara por $2 al Día", "title_en": "Inditex Exploitation: Who Sews Your Zara Clothes for $2/Day", "entity": "Inditex / Zara Factories", "category": "Monopolios Cotidianos", "pillar": "cotidianos", "summary": "Los trabajadores en Bangladesh, Turquía y Myanmar cosen ropa de Zara por $2 al día. El fundador Amancio Ortega es el hombre más rico de Europa.", "hook": "Tu camiseta de Zara de $30 la cosió alguien que gana $2 al día.", "short_hook": "$30 tu camiseta. $2 al día el que la cosió.", "short_punchline": "El hombre más rico de Europa gracias a salarios de $2 diarios."},
    {"title_es": "Adobe: El Software que Te Cobra $600 al Año Sin Alternativa Real", "title_en": "Adobe: The Software Charging $600/Year With No Real Alternative", "entity": "Adobe Inc.", "category": "Inteligencia Artificial & Big Tech", "pillar": "ia_tech", "summary": "Adobe pasó de vender Photoshop por $699 una vez a cobrar $600/año de suscripción. Si cancelas, pierdes acceso a tus propios archivos.", "hook": "Tus propios archivos de diseño se vuelven inaccesibles si dejas de pagar. Es secuestro digital.", "short_hook": "Si dejas de pagar Adobe, pierdes acceso a TUS archivos.", "short_punchline": "De comprar una vez a pagar para siempre. Sin alternativa."},
    {"title_es": "Uber Eats y la Economía Gig: El Repartidor que Gana Menos que el Salario Mínimo", "title_en": "Uber Eats and the Gig Economy: Drivers Earning Below Minimum Wage", "entity": "Uber Eats / DoorDash / Gig Economy", "category": "Monopolios Cotidianos", "pillar": "cotidianos", "summary": "Los repartidores de Uber Eats y DoorDash ganan menos que el salario mínimo después de descontar gasolina y desgaste del auto.", "hook": "El repartidor que te trae la comida gana menos de lo que tú pagaste de propina.", "short_hook": "Tu repartidor gana $3 por llevar tu comida.", "short_punchline": "La app se queda con el 30%. El repartidor con las migajas."},
    {"title_es": "Novo Nordisk y Ozempic: La Pastilla de $1.000 que Cuesta $5 Fabricar", "title_en": "Novo Nordisk & Ozempic: The $1,000 Drug That Costs $5 to Make", "entity": "Novo Nordisk / Ozempic", "category": "Guerra Psicológica & Adicción", "pillar": "adiccion", "summary": "Ozempic cuesta $5 producir y se vende por $1.000 en EE.UU. Novo Nordisk se convirtió en la empresa más valiosa de Europa vendiendo inyecciones para bajar de peso.", "hook": "La inyección que cuesta $5 fabricar y te cobran $1.000. Novo Nordisk vale más que toda Dinamarca.", "short_hook": "Ozempic cuesta $5 de fabricar. Te cobran $1.000.", "short_punchline": "Una inyección para bajar de peso vale más que todo un país."},

    # --- MEGA-EXPANSIÓN B2C VIRAL (Marcas Populares y Cotidianas) ---
    {"title_es": "Netflix: Cómo un Error de $50 Millones de Blockbuster Creó al Rey del Streaming", "title_en": "Netflix: The $50M Mistake That Crowned the King of Streaming", "entity": "Netflix", "category": "Guerras Empresariales", "pillar": "guerras_empresariales", "summary": "Blockbuster se rió de Netflix cuando pidieron 50 millones. Hoy Netflix domina el planeta mientras Blockbuster tiene una sola tienda.", "hook": "En el año 2000, el CEO de Blockbuster se echó a reír en la cara de los fundadores de Netflix. Fue la risa más cara de la historia.", "short_hook": "Blockbuster pudo comprar Netflix por una miseria y se rió.", "short_punchline": "Una risa de $50 millones que terminó en la quiebra absoluta."},
    {"title_es": "Airbnb: Cómo Dos Chicos Sin Dinero Destruyeron la Industria Hotelera Mundial", "title_en": "Airbnb: How Air Mattresses Crushed the Global Hotel Monopoly", "entity": "Airbnb", "category": "Titanes & Innovación", "pillar": "titanes_innovacion", "summary": "Empezaron alquilando colchones inflables para pagar la renta. Hoy Airbnb tiene más habitaciones que las 5 mayores cadenas hoteleras juntas.", "hook": "Los hoteles gastaron billones en construir rascacielos. Dos desempleados los vencieron alquilando habitaciones ajenas.", "short_hook": "Airbnb no posee ni un solo edificio y vale más que Hilton y Marriott juntos.", "short_punchline": "El monopolio inmobiliario que convirtió cada casa en un hotel."},
    {"title_es": "Starbucks: La Cafetería que Cobra $7 por Leche con Azúcar y Domina el Mundo", "title_en": "Starbucks: The $7 Sugar Coffee Monopoly Dominating Earth", "entity": "Starbucks", "category": "Monopolios Cotidianos", "pillar": "cotidianos", "summary": "Starbucks no vende café: vende estatus y un tercer espacio. Tienen más de 38.000 tiendas y controlan miles de millones en tarjetas prepago no reclamadas.", "hook": "Starbucks tiene más dinero en depósitos bancarios no regulados que docenas de bancos comerciales.", "short_hook": "Starbucks es secretamente un banco que vende café con azúcar.", "short_punchline": "Más de 1.500 millones de dólares en tarjetas de regalo que la gente nunca gasta."},
    {"title_es": "PlayStation vs Xbox: La Guerra Secreta de $70 Billones por Tu Tiempo Libre", "title_en": "PlayStation vs Xbox: The $70 Billion War for Your Screen", "entity": "Sony PlayStation vs Microsoft Xbox", "category": "Guerras Empresariales", "pillar": "guerras_empresariales", "summary": "Sony y Microsoft pelean por el control del entretenimiento digital comprando estudios legendarios para obligarte a elegir bando.", "hook": "La guerra de consolas no es sobre gráficos: es una guerra de $70.000 millones por secuestrar tu atención.", "short_hook": "Microsoft gastó $69.000 millones solo para golpear a PlayStation.", "short_punchline": "En la guerra de consolas, el botín es tu cerebro."},
    {"title_es": "Red Bull: La Empresa de $10.000 Millones que No Fabrica Ni Una Sola Lata", "title_en": "Red Bull: The $10 Billion Empire That Outsourced Everything", "entity": "Red Bull", "category": "Titanes & Innovación", "pillar": "titanes_innovacion", "summary": "Red Bull no embotella su bebida ni posee fábricas. Son una agencia de marketing extremo que subcontrata el líquido y gana billones.", "hook": "Venden 12.000 millones de latas al año, pero no tienen ni una sola fábrica de producción.", "short_hook": "Red Bull gana $10.000 millones sin fabricar absolutamente nada.", "short_punchline": "El mayor imperio de bebidas del mundo es en realidad una agencia de marketing."},
    {"title_es": "Monster Energy: El Monstruo que Casi Quiebra y Hoy Vence a Coca-Cola", "title_en": "Monster Energy: The Near-Bankrupt Rebel Taking on Giants", "entity": "Monster Beverage", "category": "Guerras Empresariales", "pillar": "guerras_empresariales", "summary": "La acción que más ha subido en la historia de Wall Street en el siglo XXI no es Apple ni Amazon, es Monster Energy.", "hook": "Si hubieras invertido $1.000 en esta bebida energética en el año 2000, hoy tendrías más de 1 millón de dólares.", "short_hook": "La acción más rentable de Wall Street no es tecnológica: es Monster.", "short_punchline": "Un crecimiento de más del 100.000% vendiendo latas negras."},
    {"title_es": "Disney: El Conglomerado que Compró Tu Infancia y Tu Entretenimiento", "title_en": "Disney: The Conglomerate That Bought Your Entire Childhood", "entity": "The Walt Disney Company", "category": "Monopolios Cotidianos", "pillar": "cotidianos", "summary": "Pixar, Marvel, Star Wars, 20th Century Fox, ESPN y National Geographic. Una sola corporación decide qué historias ve la humanidad.", "hook": "Crees que tienes opciones en el cine, pero casi cada franquicia taquillera le pertenece al mismo ratón.", "short_hook": "¿Sabías que Disney es dueña de casi todo lo que ves?", "short_punchline": "Compraron Marvel, Star Wars y Fox: el monopolio del entretenimiento."},
    {"title_es": "Warner Bros Discovery: Cómo Borrar Películas de $90M para Ahorrar Impuestos", "title_en": "Warner Bros: Deleting $90M Movies Just to Evade Taxes", "entity": "Warner Bros Discovery", "category": "Ascenso y Caída de Gigantes", "pillar": "ascenso_caida", "summary": "David Zaslav canceló y destruyó películas terminadas como Batgirl y Coyote vs Acme para deducir impuestos corporativos.", "hook": "Gastaron 90 millones de dólares en hacer una película, la terminaron... y la borraron del servidor para siempre.", "short_hook": "La corporación que destruye películas terminadas para no pagar impuestos.", "short_punchline": "Es más rentable borrar el arte que dejar que la gente lo vea."},
    {"title_es": "Temu y PDD: La Guerra Relámpago que Desafía a Amazon con Precios de Risa", "title_en": "Temu & PDD: The Price War Threatening Amazon's Monopoly", "entity": "Temu / PDD Holdings", "category": "Guerras Empresariales", "pillar": "guerras_empresariales", "summary": "Gastaron cientos de millones en el Super Bowl invitándote a 'comprar como multimillonario'. Fábricas chinas directo a tu puerta.", "hook": "¿Cómo puede una empresa enviarte un producto desde China por $2 con envío gratis y seguir existiendo?", "short_hook": "La trampa detrás de los productos de $1 dólar en Temu.", "short_punchline": "Subsidios masivos y recolección de datos para destruir al comercio local."},
    {"title_es": "Uber: Cómo una App Rompió Leyes en 60 Países y Creó un Monopolio", "title_en": "Uber: Breaking Laws in 60 Countries to Build a Ride Monopoly", "entity": "Uber Technologies", "category": "Titanes & Innovación", "pillar": "titanes_innovacion", "summary": "Travis Kalanick aplicó el principio de pedir perdón antes que permiso. Invadieron ciudades, espiaron autoridades y conquistaron el planeta.", "hook": "Contrataron espías, usaron algoritmos secretos para burlar a la policía y conquistaron el transporte urbano mundial.", "short_hook": "¿Cómo Uber destruyó a los taxis violando la ley?", "short_punchline": "Demasiado grande para ser prohibido: la victoria de la fuerza bruta tecnológica."},
    {"title_es": "Zara vs H&M: El Secreto Español de la Moda en 14 Días", "title_en": "Zara vs H&M: The Spanish 14-Day Fast Fashion Weapon", "entity": "Zara / Inditex vs H&M", "category": "Guerras Empresariales", "pillar": "guerras_empresariales", "summary": "Mientras la competencia tarda 6 meses en diseñar y distribuir ropa, Zara lo hace en 14 días desde Arteixo, Galicia.", "hook": "Si una celebridad usa un vestido un lunes, el viernes de la siguiente semana ya está colgado en 2.000 tiendas de Zara en todo el mundo.", "short_hook": "El arma secreta que hizo a Amancio Ortega el rey de la moda.", "short_punchline": "Producción ultra-rápida y escasez artificial: el truco de la adicción a comprar."},
    {"title_es": "Coca-Cola vs Pepsi: La Guerra Fría de los Refrescos y la Flota Naval Soviética", "title_en": "Coke vs Pepsi: The Soda Cold War and the Soviet Navy Deal", "entity": "Coca-Cola vs Pepsi", "category": "Guerras Empresariales", "pillar": "guerras_empresariales", "summary": "Pepsi llegó a tener la sexta flota militar más grande del mundo tras un trueque de submarinos y buques de guerra con la Unión Soviética.", "hook": "Hubo un momento en la historia donde Pepsi fue dueña de 17 submarinos soviéticos y buques de guerra.", "short_hook": "El día que Pepsi se convirtió en la sexta potencia naval del mundo.", "short_punchline": "Cambiaron jarabe de soda por buques de guerra soviéticos."}
]

# Inicializar CATALOG_TOPICS fusionando estáticos + dinámicos al cargar el módulo
CATALOG_TOPICS = list(_STATIC_CATALOG)
_reload_catalog()


def _norm_str(s: str) -> str:
    """Normaliza texto eliminando acentos/diacríticos y espacios sobrantes."""
    if not s:
        return ""
    norm = unicodedata.normalize("NFD", str(s))
    return "".join(c for c in norm if unicodedata.category(c) != "Mn").lower().strip()


def get_all_catalog_topics(category: str = None) -> list[dict]:
    """Retorna los temas del catálogo maestro, opcionalmente filtrados por categoría.
    Mapea inteligentemente las consultas del panel web a las ramas estratégicas.
    """
    if not category or category.strip().lower() in ("todos", "all", ""):
        return list(CATALOG_TOPICS)

    cn = _norm_str(category)
    if any(k in cn for k in ("s tier", "s-tier", "boveda", "elite global", "misterio", "forense")):
        return [t for t in CATALOG_TOPICS if t.get("tier") == "S_TIER_VIRAL"]
    words = set(re.findall(r"[a-z0-9]+", cn))

    # Identificar pilar objetivo de manera semántica
    target_pillar = None
    pillar_slugs = ["guerras_empresariales", "ascenso_caida", "titanes_innovacion", "cotidianos", "true_crime", "dinastias", "adiccion", "geopolitica", "ia_tech"]
    for ps in pillar_slugs:
        if ps == cn or ps in cn:
            target_pillar = ps
            break

    if not target_pillar:
        if any(k in cn for k in ("guerra empresarial", "guerras empresariales", "rival", "versus", "vs", "nike", "adidas", "pepsi", "guerras")):
            target_pillar = "guerras_empresariales"
        elif any(k in cn for k in ("caida", "ascenso", "fracaso", "blockbuster", "wework", "nokia", "blackberry", "quiebra")):
            target_pillar = "ascenso_caida"
        elif any(k in cn for k in ("titan", "innovacion", "tesla", "mcdonald", "zara", "ferrari", "samsung", "tiktok", "airbnb", "bitcoin", "rico")):
            target_pillar = "titanes_innovacion"
        elif any(k in cn for k in ("cotidiano", "cerveza", "lentes", "boleto", "ticket", "bombilla", "sabor", "grano", "comida")):
            target_pillar = "cotidianos"
        elif any(k in cn for k in ("crime", "fraude", "estafa", "theranos", "wirecard", "enron", "fentanilo", "ftx")):
            target_pillar = "true_crime"
        elif any(k in cn for k in ("dinastia", "sombra", "diamante", "sackler", "mckinsey", "blackrock", "nestle", "vitol")):
            target_pillar = "dinastias"
        elif any(k in cn for k in ("adiccion", "psicolog", "tinder", "match", "rolex", "apuesta", "azucar", "meta", "instagram")):
            target_pillar = "adiccion"
        elif any(k in cn for k in ("geopolitica", "congo", "cobalto", "tsmc", "asml", "estrecho", "malaca", "uranio", "cable")):
            target_pillar = "geopolitica"
        elif "ia" in words or any(k in cn for k in ("inteligencia", "artificial", "datacenter", "palantir", "crowdstrike")):
            target_pillar = "ia_tech"

    if target_pillar:
        return [t for t in CATALOG_TOPICS if t.get("pillar") == target_pillar]

    results = []
    for t in CATALOG_TOPICS:
        # Fallback a coincidencia léxica en categoría, entidad o título
        t_cat = _norm_str(t.get("category", ""))
        t_title = _norm_str(t.get("title_es", ""))
        t_entity = _norm_str(t.get("entity", ""))
        if cn in t_cat or cn in t_title or cn in t_entity:
            results.append(t)

    return results



def get_categories_list() -> list[str]:
    """Retorna la lista de categorías únicas disponibles."""
    cats = []
    for t in CATALOG_TOPICS:
        c = t["category"]
        if c not in cats:
            cats.append(c)
    return cats


def search_and_generate_topics(query: str, auto_create_if_missing: bool = True) -> list[dict]:
    """Buscador inteligente con IA: busca en el catálogo o genera temas nuevos con Gemini en vivo."""
    q_norm = _norm_str(query)
    if not q_norm:
        return list(CATALOG_TOPICS[:15])

    # 1. Búsqueda directa en catálogo existente (por entidad, título, o keywords)
    matches = []
    tokens = set(re.findall(r"[a-z0-9]+", q_norm))
    for t in CATALOG_TOPICS:
        t_ent = _norm_str(t.get("entity", ""))
        t_tit = _norm_str(t.get("title_es", ""))
        t_sum = _norm_str(t.get("summary", ""))
        score = 0
        if q_norm in t_ent:
            score += 10
        if q_norm in t_tit:
            score += 8
        matched_tokens = sum(1 for tok in tokens if tok in t_ent or tok in t_tit or tok in t_sum)
        score += matched_tokens * 2
        if score > 0:
            matches.append((score, t))

    matches.sort(key=lambda x: -x[0])
    results = [item for _, item in matches[:10]]

    # 2. Si no hay suficientes resultados y auto_create_if_missing=True, pedir a Gemini que investigue el tema
    if len(results) < 3 and auto_create_if_missing:
        try:
            from modules.script import generate_gemini_content, safe_json_loads
            prompt = f"""You are the editorial director of "Monopolio Cero".
A creator is searching for corporate monopolies and scandals related to: "{query}".

Generate 3-5 VIRAL documentary/Short topic ideas specifically covering "{query}" or related major brands and scandals.
Return ONLY a valid JSON array:
[
  {{
    "title_es": "Título viral en español (máx 75 caracteres)",
    "title_en": "Viral English title",
    "entity": "Exact company or mogul name",
    "category": "Titanes & Innovación",
    "summary": "1-2 lines in Spanish exposing the hidden monopoly or controversy",
    "hook": "Dramático hook para documental",
    "short_hook": "Hook impactante de 1 frase para Short",
    "short_punchline": "Punchline fulminante de cierre"
  }}
]"""
            resp = generate_gemini_content(prompt, json_mode=True, temperature=0.7)
            raw = resp if isinstance(resp, str) else getattr(resp, "text", "")
            ai_topics = safe_json_loads(raw)
            if isinstance(ai_topics, list):
                dynamic_existing = _load_dynamic_topics()
                existing_keys = _get_all_entity_keys(list(CATALOG_TOPICS) + dynamic_existing)
                added_ai = []
                for at in ai_topics:
                    if not isinstance(at, dict) or not at.get("entity") or not at.get("title_es"):
                        continue
                    at["pillar"] = CATEGORY_TO_PILLAR.get(at.get("category", ""), "titanes_innovacion")
                    at["source"] = "search_gemini"
                    at["generated_at"] = datetime.now().isoformat()
                    ent_k = _norm_str(at.get("entity", ""))
                    if ent_k not in existing_keys:
                        dynamic_existing.append(at)
                        existing_keys.add(ent_k)
                        added_ai.append(at)
                if added_ai:
                    _save_dynamic_topics(dynamic_existing)
                    _reload_catalog()
                    results = added_ai + results
        except Exception as e:
            print(f"[catalog] ⚠️ Error en búsqueda inteligente con Gemini: {e}")

    return results

