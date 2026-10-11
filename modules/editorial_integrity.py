"""Integridad Editorial — Monopolio Cero / Monopoly Zero.

Regla de oro: NUNCA se muestra en pantalla la cabecera de un medio real (WSJ, FT, Bloomberg,
Reuters, NYT...) ni de un organismo oficial (DOJ, SEC, Comisión Europea) a menos que el recorte
venga de una fuente VERIFICADA con URL (por ejemplo, una cita real extraída de Wikipedia).

Todo lo que no esté verificado se re-etiqueta automáticamente como material propio del canal:
  ES: "EXPEDIENTE MONOPOLIO CERO"   ·   EN: "MONOPOLY ZERO FILES"
y se eliminan números de causa / expediente inventados.

Este módulo es el ÚNICO punto de decisión: lo usan los renderizadores de prensa de los
documentales largos (press_collage_engine) y de los Shorts (shorts_pro_engine).
"""

from __future__ import annotations

import re
import threading
import unicodedata

HOUSE_MASTHEAD = {"es": "EXPEDIENTE MONOPOLIO CERO", "en": "MONOPOLY ZERO FILES"}
HOUSE_KICKER = {"es": "ANÁLISIS EDITORIAL · MONOPOLIO CERO", "en": "EDITORIAL ANALYSIS · MONOPOLY ZERO"}
HOUSE_DATE = {"es": "INVESTIGACIÓN PROPIA", "en": "IN-HOUSE INVESTIGATION"}

# Medios y organismos reales cuya identidad visual no se puede imitar sin fuente verificada
_REAL_SOURCES = [
    "wall street journal", "wsj", "new york times", "nyt", "financial times", "ft.com",
    "bloomberg", "reuters", "forbes", "cnbc", "the economist", "economist", "washington post",
    "the guardian", "guardian", "bbc", "cnn", "associated press", "fortune", "business insider",
    "el pais", "el mundo", "expansion", "le monde", "der spiegel", "handelsblatt", "nikkei",
    "department of justice", "departamento de justicia", "doj", "securities and exchange commission",
    "sec", "european commission", "comision europea", "federal trade commission", "ftc", "fbi",
]

_FAKE_CASE_RE = re.compile(
    r"(?:\b(?:CASE|CASO|CAUSA|EXPEDIENTE|DOCKET)\b[^·\n]{0,25}?)?\b(?:N[ºO°]\.?\s*)?\d{1,2}-(?:CR|CV|MD|MC)-\d{3,6}\b",
    re.IGNORECASE,
)

_lock = threading.Lock()
_REPORT: list[dict] = []


def _norm(s: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFD", str(s or "")) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s.lower()).strip()


def guess_lang(text: str) -> str:
    """Heurística mínima ES/EN para elegir la cabecera propia correcta."""
    t = f" {_norm(text)} "
    es_hits = sum(w in t for w in (" el ", " la ", " de ", " que ", " los ", " del ", " las ", " por ", " una ", " con "))
    en_hits = sum(w in t for w in (" the ", " of ", " and ", " to ", " in ", " for ", " with ", " how ", " why "))
    return "en" if en_hits > es_hits else "es"


def is_real_outlet(outlet: str) -> bool:
    n = _norm(outlet)
    if not n:
        return False
    if n in (_norm(HOUSE_MASTHEAD["es"]), _norm(HOUSE_MASTHEAD["en"])):
        return False
    for src in _REAL_SOURCES:
        if len(src) <= 4:
            if re.search(rf"\b{re.escape(src)}\b", n):
                return True
        elif src in n:
            return True
    return False


def is_verified(item: dict) -> bool:
    url = str(item.get("source_url") or "").strip()
    return bool(item.get("verified") is True and url.startswith("http"))


def strip_fake_case_numbers(text: str, lang: str = "es") -> str:
    if not text:
        return text
    repl = "REF. EDITORIAL" if lang == "es" else "EDITORIAL REF."
    return _FAKE_CASE_RE.sub(repl, str(text))


def sanitize_press_item(item: dict, lang: str | None = None, context: str = "") -> dict:
    """Devuelve una copia segura del recorte de prensa.
    - Fuente real + verificada (URL)  -> se respeta tal cual.
    - Fuente real sin verificar       -> cabecera propia del canal, sin números de causa inventados.
    """
    it = dict(item or {})
    outlet = str(it.get("outlet") or it.get("sub") or "")
    headline = str(it.get("headline") or it.get("text") or "")
    lang = lang or guess_lang(headline)
    lang = "en" if lang == "en" else "es"

    if is_real_outlet(outlet) and not is_verified(it):
        it["outlet"] = HOUSE_MASTHEAD[lang]
        it["original_outlet_blocked"] = outlet
        it["integrity"] = "house_rebranded"
        date_s = str(it.get("date") or "")
        if not re.search(r"\b(19|20)\d{2}\b", date_s):
            it["date"] = HOUSE_DATE[lang]
        it["docket"] = HOUSE_KICKER[lang]
        _record(context, f"Cabecera '{outlet}' sin fuente verificada -> reemplazada por '{HOUSE_MASTHEAD[lang]}'", headline)
    elif not outlet:
        it["outlet"] = HOUSE_MASTHEAD[lang]
        it["integrity"] = "house_default"
    else:
        it.setdefault("integrity", "verified" if is_verified(it) else "house_or_neutral")

    for k in ("docket", "date", "sub", "subheadline", "summary"):
        if it.get(k) and it.get("integrity") != "verified":
            it[k] = strip_fake_case_numbers(it[k], lang)
    return it


def _record(context: str, msg: str, headline: str = ""):
    with _lock:
        _REPORT.append({"context": context, "message": msg, "headline": headline[:120]})
    print(f"[integridad] {msg}")


def pop_integrity_report() -> list[dict]:
    """Devuelve y vacía el registro de correcciones editoriales de la producción actual."""
    with _lock:
        out = list(_REPORT)
        _REPORT.clear()
    return out


PROMPT_RULES_ES = (
    "REGLA DE INTEGRIDAD EDITORIAL (OBLIGATORIA): No atribuyas titulares a medios reales (WSJ, FT, Bloomberg, Reuters, NYT, Forbes) "
    "ni a organismos oficiales (DOJ, SEC, Comisión Europea) ni inventes números de causa. Para tarjetas de prensa usa "
    "\"outlet\": \"EXPEDIENTE MONOPOLIO CERO\" y redacta el titular como análisis propio basado en hechos públicos verificables."
)
PROMPT_RULES_EN = (
    "EDITORIAL INTEGRITY RULE (MANDATORY): Never attribute headlines to real outlets (WSJ, FT, Bloomberg, Reuters, NYT, Forbes) "
    "or official bodies (DOJ, SEC, European Commission) and never invent case numbers. For press cards use "
    "\"outlet\": \"MONOPOLY ZERO FILES\" and phrase the headline as in-house analysis based on verifiable public facts."
)
