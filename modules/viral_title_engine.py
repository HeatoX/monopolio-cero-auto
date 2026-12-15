"""Motor Central de Títulos Virales y Blindaje Anti-Bloqueo de YouTube (Ad-Safe & High-CTR).

Basado en la analítica real del canal MONOPOLIO CERO:
- Los videos con vocabulario financiero/empresarial limpio y paradojas de dinero (ej. "El Imperio de Larry Ellison y sus Licencias 💸", 37s)
  entran libremente al Seed Pool del Shorts Feed y multiplican por 20x–50x las vistas.
- Los títulos/descripciones/tags con palabras de listas negras de anunciantes ("hackeo", "tráfico de armas",
  "Corea del Norte", "falsificación", "cártel", "mafia", "robo", "violó", "mató", "drogas", "sangre", "💀")
  o con etiquetas de plantilla ("LÍNEA 1:") sufren restricción silenciosa de alcance (2 a 30 vistas).
"""

import re

# Emojis penalizados o asociados a violencia/muerte -> Emojis de dinero/curiosidad de alto CTR
EMOJI_REPLACEMENTS = {
    "💀": "💸",
    "☠️": "🤯",
    "☠": "🤯",
    "🩸": "🧪",
    "🔫": "⚡",
    "💣": "💥",
    "💉": "🧬",
    "💊": "🧪",
    "🔪": "⚡",
}

# Reglas de transformación semántica en Español (preservan el misterio y aumentan el CTR sin activar filtros de seguridad)
ADSAFE_RULES_ES = [
    # Eliminar cualquier prefijo de plantilla tipo "LÍNEA 1:", "Opción A:", etc.
    (r"(?im)^\s*(?:l[íi]nea|line|opci[óo]n|option|f[óo]rmula|formula)\s*[0-9a-cA-C]+\s*[:\-–—]\s*", ""),
    # Ciberseguridad / Hackeos -> Infiltración / Código / Acceso Silencioso
    (r"\bhacke[óo]\s+en\s+silencio\b", "entró en silencio a"),
    (r"\bhacke[óo]\b", "infiltró"),
    (r"\bhackearon\b", "infiltraron"),
    (r"\bun\s+hackeo\b", "un golpe digital"),
    (r"\bel\s+hackeo\b", "el golpe digital"),
    (r"\bhackeo\b", "acceso secreto"),
    (r"\bhackers\s+norcoreanos\b", "operadores fantasma"),
    (r"\bgrupo\s+de\s+hackers\b", "grupo cibernético"),
    (r"\bhackers\b", "expertos digitales"),
    # Geopolítica sensible en títulos/descripciones -> Enfoque financiero/bóveda
    (r"\bde\s+corea\s+del\s+norte\b", "de la Oficina 39"),
    (r"\bcorea\s+del\s+norte\b", "la Oficina 39"),
    (r"\bkim\s+jong[\s\-]*(?:un|il)\b", "la dinastía de Pionyang"),
    (r"\bmantiene\s+vivo\s+a\s+un\s+r[ée]gimen\b", "imprime billetes de $100 indetectables"),
    (r"\bal\s+r[ée]gimen\b", "a la élite estatal"),
    (r"\bun\s+r[ée]gimen\b", "un Estado hermético"),
    # Crimen / Armas / Tráfico / Falsificación -> Vocabulario documental financiero
    (r"\btr[áa]fico\s+de\s+armas\b", "comercio fantasma"),
    (r"\btrafica\s+armas\b", "opera flotas fantasma"),
    (r"\bactividades\s+ilegales\b", "operaciones fuera del radar"),
    (r"\bil[íi]citas\b", "clandestinas"),
    (r"\bfalsificaci[óo]n\b", "réplica exacta"),
    (r"\bfalsificando\b", "imprimiendo"),
    (r"\bfalsificar\b", "replicar"),
    (r"\bbilletes\s+falsos\b", "Superdólares de $100"),
    (r"\bel\s+robo\s+de\b", "el golpe de"),
    (r"\bel\s+robo\s+del\s+siglo\b", "el golpe maestro del siglo"),
    (r"\brobo\b", "golpe financiero"),
    (r"\brobaron\b", "vaciaron"),
    (r"\bc[áa]rtel\b", "imperio"),
    (r"\bmafia\s+legal\b", "monopolio silencioso"),
    (r"\bmafia\b", "monopolio"),
    (r"\bestafa\b", "jugada oculta"),
    (r"\bfraude\b", "agujero contable"),
    (r"\bsoborno\b", "pago silencioso"),
    (r"\bviol[óo]\s+leyes\b", "burló las reglas"),
    (r"\bviol[óo]\b", "desafió"),
    (r"\bilegal(?:es)?\b", "fuera de la ley"),
    # Salud / Violencia / Muerte -> Enfoque corporativo
    (r"\bcontamin[óo]\s+la\s+sangre\b", "dejó su huella en el 99%"),
    (r"\ben\s+la\s+sangre\b", "en el 99% de las personas"),
    (r"\bsangre\b", "organismo"),
    (r"\bmat[óo]\s+a\b", "apagó para siempre"),
    (r"\bmat[óo]\b", "hundió"),
    (r"\best[áa]\s+destruyendo\b", "está hundiendo a"),
    (r"\bdestruy[óo]\b", "aplastó a"),
    (r"\bveneno\b", "compuesto oculto"),
    (r"\bt[óo]xico\b", "oculto"),
    (r"\bfentanilo\b", "su producto más adictivo"),
    (r"\bdrogas\b", "sustancias"),
    (r"\btorpedo\s+nuclear\b", "botón rojo"),
    (r"\bguerra\s+nuclear\b", "colapso total"),
]

ADSAFE_RULES_EN = [
    (r"(?im)^\s*(?:line|option|formula)\s*[0-9a-cA-C]+\s*[:\-–—]\s*", ""),
    (r"\bsilently\s+hacked\b", "silently accessed"),
    (r"\bsecretly\s+hacked\b", "secretly accessed"),
    (r"\bhacked\b", "infiltrated"),
    (r"\bhacking\b", "digital breach"),
    (r"\bhackers\b", "cyber operators"),
    (r"\bnorth\s+korea'?s\b", "Room 39's"),
    (r"\bnorth\s+korea\b", "Room 39"),
    (r"\bkim\s+jong[\s\-]*(?:un|il)\b", "Pyongyang's elite"),
    (r"\bweapons\s+trafficking\b", "ghost fleet trade"),
    (r"\btraffics\s+weapons\b", "operates ghost fleets"),
    (r"\billegal\s+activities\b", "off-the-grid operations"),
    (r"\bcounterfeit\s+bills\b", "Superdollar bills"),
    (r"\bcounterfeiting\b", "supernote printing"),
    (r"\bheist\b", "vault operation"),
    (r"\brobbery\b", "billion-dollar sweep"),
    (r"\bcartel\b", "empire"),
    (r"\bmafia\b", "monopoly"),
    (r"\bscam\b", "hidden strategy"),
    (r"\bfraud\b", "accounting trap"),
    (r"\bpoison(?:ed)?\b", "hidden compound"),
    (r"\bcontaminated\s+99%\s+of\s+human\s+blood\b", "entered 99% of the world"),
    (r"\bhuman\s+blood\b", "humanity"),
    (r"\bkilled\b", "shut down"),
    (r"\bdeadly\b", "billion-dollar"),
    (r"\bbroke\s+laws\b", "bypassed rules"),
]

# Lista negra estricta para TAGS de YouTube (nunca incluir tags que disparen clasificación de contenido sensible)
BANNED_TAG_SUBSTRINGS = {
    "corea del norte", "north korea", "kim jong", "tráfico de armas", "trafico de armas",
    "falsificación", "falsificacion", "counterfeiting", "hackeo", "hacker", "hackers",
    "spyware", "robo", "robbery", "crimen", "crime", "mafia", "cartel", "cártel",
    "estafa", "scam", "fraude", "fraud", "drogas", "fentanilo", "veneno", "armas",
    "terrorismo", "sanciones", "dinero negro", "black budget", "illegal", "ilegal",
}


def sanitize_viral_text(text: str, lang: str = "es") -> str:
    """Limpia cualquier título, descripción o comentario fijado para que sea 100% apto para el Seed Pool de YouTube."""
    if not text:
        return ""
    out = str(text)
    for bad_em, good_em in EMOJI_REPLACEMENTS.items():
        out = out.replace(bad_em, good_em)
    rules = ADSAFE_RULES_ES if lang == "es" else ADSAFE_RULES_EN
    for pat, rep in rules:
        out = re.sub(pat, rep, out, flags=re.IGNORECASE)
    # Limpiar espacios dobles sin romper saltos de línea
    out = re.sub(r"[ \t]{2,}", " ", out)
    return out.strip()


def sanitize_viral_tags(tags: list[str], lang: str = "es") -> list[str]:
    """Filtra y reemplaza etiquetas (tags) que puedan limitar el alcance del video en YouTube Studio."""
    clean_list = []
    seen = set()
    for t in (tags or []):
        t_clean = sanitize_viral_text(str(t), lang=lang).strip()
        if not t_clean:
            continue
        t_low = t_clean.lower()
        if any(bad in t_low for bad in BANNED_TAG_SUBSTRINGS):
            continue
        if t_low not in seen:
            seen.add(t_low)
            clean_list.append(t_clean)

    # Asegurar tags de alto CPM financiero/empresarial (como en el video de Larry Ellison)
    high_cpm_es = [
        "Shorts", "Monopolio Cero", "Finanzas", "Negocios", "Economía",
        "Imperios Empresariales", "Historia Financiera", "Documental", "Dinero", "Wall Street"
    ]
    high_cpm_en = [
        "Shorts", "Monopoly Zero", "Finance", "Business", "Economy",
        "Business Empires", "Financial History", "Documentary", "Money", "Wall Street"
    ]
    for fallback_t in (high_cpm_es if lang == "es" else high_cpm_en):
        if fallback_t.lower() not in seen:
            seen.add(fallback_t.lower())
            clean_list.append(fallback_t)
    return clean_list[:28]
