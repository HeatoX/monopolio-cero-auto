"""Perfiles Editoriales Duales dentro del mismo canal MONOPOLIO CERO.

Permite producir con la misma infraestructura broadcast de élite dos líneas editoriales distintas:
1. 'monopolio': Noir Corporativo, Finanzas, True Crime Empresarial (Shorts 35-42s, Docs 12-13 min).
2. 'sapiens': Ciencia Extrema, IA, Robótica, Espacio y Fenómenos Imposibles estilo Sapiens 360° Pro
   (Shorts Micro-Doc 65-75s con tarjetas científicas MIT/NASA/Nature, Docs 12-13 min estilo Veritasium/LEMMiNO).

Ambos estilos exportan al mismo canal MONOPOLIO CERO (LISTOS_PARA_SUBIR/ES) y comparten el Cerebro
anti-repetición unificado para no repetir jamás ningún tema.
"""

STYLE_PROFILES = {
    "monopolio": {
        "id": "monopolio",
        "label": "🏛️ Monopolio Cero (Finanzas, Corporaciones & Poder)",
        "channel_name": "MONOPOLIO CERO",
        "short_min_words": 68,
        "short_max_words": 78,
        "short_target_sec": "34-38",
        "short_shots_count": 10,
        "press_masthead_es": "EXPEDIENTE MONOPOLIO CERO",
        "press_masthead_en": "MONOPOLY ZERO DOSSIER",
        "visual_dna": (
            "Cinematic documentary still, 35mm anamorphic lens, Panavision, Kodak Vision3 film stock. "
            "Direction by David Fincher, cinematography by Roger Deakins. Dramatic low-key chiaroscuro lighting, "
            "deep obsidian shadows, cold cyan highlights with targeted brushed gold accents. "
            "Hyper-detailed photorealistic 8k, no text, no cartoon."
        ),
        "accent_palette": "noir_gold",
    },
    "sapiens": {
        "id": "sapiens",
        "label": "🔬 Ciencia, IA & Misterios Imposibles (Estilo Sapiens 360° · Shorts 65-75s)",
        "channel_name": "MONOPOLIO CERO",
        "short_min_words": 148,
        "short_max_words": 172,
        "short_target_sec": "65-75",
        "short_shots_count": 16,
        "press_masthead_es": "ARCHIVO CIENTÍFICO · MONOPOLIO CERO",
        "press_masthead_en": "SCIENCE ARCHIVE · MONOPOLY ZERO",
        "visual_dna": (
            "Ultra-photorealistic 8k IMAX science & cosmic documentary still, 35mm anamorphic macro/wide lens, "
            "Veritasium meets Christopher Nolan Interstellar aesthetic. Deep space dark navy (#040A16) with "
            "luminous quantum cyan (#00E5FF) and solar amber volumetric lighting, razor-sharp laboratory hardware, "
            "aerospace propulsion, bioluminescence or microscopic nano-textures. No text, no watermark, no cartoon."
        ),
        "accent_palette": "quantum_cyan",
    },
}


def normalize_style(style: str | None) -> str:
    s = str(style or "monopolio").strip().lower()
    if s in ("sapiens", "sapiens360", "ciencia", "science", "tech_mystery"):
        return "sapiens"
    return "monopolio"


def get_style_profile(style: str | None) -> dict:
    return STYLE_PROFILES[normalize_style(style)]
