# DEPRECATED: Toda la lógica de casting está en voice.py._resolve_voice_config()
"""Director de Casting Vocal y Ritmo Psicológico para Monopolio Cero.

Analiza estadísticamente el guion y el tema del documental para seleccionar
la voz óptima entre la terna oficial de 3 arquetipos vocales (2 masculinas, 1 femenina):

1. Carlos (Masculino - Dinámico / Storyteller Moderno):
   - Estilo: Ágil, enérgico, cautivador (estilo MagnatesMedia / ColdFusion / Bloomberg).
   - Casos: Retail comercial noventero, automoción y velocidad, startups tecnológicas, auge y caída rápida.
   - Ejemplos: Blockbuster, Ferrari, Apple, Tesla, Netflix, Red Bull.
   - Velocidad: 1.04x (elimina lentitud fúnebre).

2. Sergio (Masculino - Investigador Forense / Thriller Criminal):
   - Estilo: Sobrio, profundo, tenso, solemne (estilo Expediente X / Crimen Corporativo).
   - Casos: Muertes por fentanilo, fraudes multimillonarios, cárteles encubiertos, juicios penales.
   - Ejemplos: Insys Therapeutics, Enron, Maersk Cártel Marítimo, Purdue Pharma, Madoff.
   - Velocidad: 1.01x.

3. Laura (Femenina - Analista de Prestigio / Elegancia & Vanguardia):
   - Estilo: Sofisticada, incisiva, aristocrática, analítica (estilo BBC Storyville / Vanity Fair).
   - Casos: Monopolios del lujo, dinastías de poder familiar, microchips y geopolítica de silicio.
   - Ejemplos: Rolex, LVMH, Hermès, ASML Litografía, Rockefeller, Rothschild, De Beers.
   - Velocidad: 1.03x.
"""

import json
import re
from pathlib import Path
from typing import Dict, Any, Tuple

# Dúo Oficial de Voces de Monopolio Cero (Predeterminada Masculina y Femenina Oficial)
VOICE_CASTING_ROSTER = {
    "predeterminada": {
        "voice_id": "ziigB5Dny14v5lDIHo0x",
        "name": "Voz Masculina Predeterminada Oficial",
        "gender": "male",
        "archetype": "Narrador Oficial (Voz Predeterminada)",
        "eleven_settings": {
            "stability": 0.52,
            "similarity_boost": 0.85,
            "style": 0.15,
            "speed": 1.01
        },
        "edge_fallback": "es-ES-AlvaroNeural",
        "edge_rate": "+1%",
        "keywords": [],
        "vibe_description": "Voz oficial sobria, profesional y de gran autoridad narrativa para documentales."
    },
    "femenina": {
        "voice_id": "ymzRMT3KhmGqv6KLkAFb",
        "name": "Voz Femenina Oficial",
        "gender": "female",
        "archetype": "Narradora Femenina Oficial",
        "eleven_settings": {
            "stability": 0.52,
            "similarity_boost": 0.85,
            "style": 0.15,
            "speed": 1.02
        },
        "edge_fallback": "es-ES-ElviraNeural",
        "edge_rate": "+2%",
        "keywords": [
            "mujer", "femenina", "prestigio", "lujo", "joyas", "rolex", "hermès", "moda"
        ],
        "vibe_description": "Voz femenina natural, elegante y cinematográfica sin inflexiones robóticas."
    }
}


class VoiceCastingDirector:
    """Motor autónomo de análisis y casting vocal basado en psicología de retención de YouTube."""

    def __init__(self, roster: Dict[str, Any] = None):
        self.roster = roster or VOICE_CASTING_ROSTER

    def analyze_script_metrics(self, text: str) -> Dict[str, Any]:
        """Calcula estadísticas lingüísticas y métricas de ritmo del guion."""
        # Limpiar texto de acotaciones
        clean = re.sub(r'\[.*?\]', '', text)
        clean = re.sub(r'\(.*?\)', '', clean)
        clean = re.sub(r'\s+', ' ', clean).strip()

        words = clean.split()
        total_words = len(words)
        total_chars = len(clean)

        sentences = [s.strip() for s in re.split(r'[.!?]+', clean) if s.strip()]
        total_sentences = max(1, len(sentences))
        avg_sentence_len = round(total_words / total_sentences, 1)

        # Contar métricas de dinamismo
        exclamations = len(re.findall(r'[!¡]', clean))
        questions = len(re.findall(r'[?¿]', clean))
        numbers = len(re.findall(r'\b\d+(?:[.,]\d+)?\b', clean))
        financial_symbols = len(re.findall(r'[$€%]', clean))

        # Índice de Dinamismo (0 a 100): oraciones más cortas + cifras + preguntas = mayor dinamismo
        dynamism_score = min(100, int((numbers * 1.5) + (financial_symbols * 2) + (questions * 3) + max(0, 30 - avg_sentence_len) * 2))

        return {
            "total_words": total_words,
            "total_chars": total_chars,
            "total_sentences": total_sentences,
            "avg_sentence_length_words": avg_sentence_len,
            "financial_data_density": round((numbers + financial_symbols) / max(1, total_words) * 100, 2),
            "dynamism_score": dynamism_score,
            "estimated_target_wpm": 145 if dynamism_score > 50 else 135
        }

    def cast_best_voice(self, topic_title: str, script_text: str = "", manual_voice: str = None) -> Dict[str, Any]:
        """Evalúa el caso y el guion para seleccionar la voz perfecta con sus estadísticas."""
        # Si se solicitó una voz manual específica
        alias_map = {
            "predeterminada": "predeterminada",
            "default": "predeterminada",
            "masculina": "predeterminada",
            "male": "predeterminada",
            "carlos": "predeterminada",
            "sergio": "predeterminada",
            "ziigb5dny14v5ldiho0x": "predeterminada",
            "femenina": "femenina",
            "female": "femenina",
            "mujer": "femenina",
            "laura": "femenina",
            "ymzrmt3khmgqv6klkafb": "femenina"
        }
        if manual_voice:
            mv_clean = manual_voice.lower().strip()
            mapped = alias_map.get(mv_clean)
            if mapped and mapped in self.roster:
                chosen_key = mapped
                chosen_cfg = self.roster[chosen_key]
                metrics = self.analyze_script_metrics(script_text)
                return self._build_report(chosen_key, chosen_cfg, metrics, manual=True, affinity_scores={chosen_key: 100})

            for k, v in self.roster.items():
                if mv_clean in (v["voice_id"].lower(), v["name"].lower()) or v["voice_id"].lower() == mv_clean:
                    chosen_key = k
                    chosen_cfg = v
                    metrics = self.analyze_script_metrics(script_text)
                    return self._build_report(chosen_key, chosen_cfg, metrics, manual=True, affinity_scores={chosen_key: 100})

        combined_text = f"{topic_title or ''} {topic_title or ''} {script_text[:4000] if script_text else ''}".lower()
        metrics = self.analyze_script_metrics(script_text or topic_title)

        # Si se detecta afinidad explícita femenina (o requested femenina), usar voz de mujer.
        # En caso contrario, SIEMPRE usar la voz predeterminada masculina oficial.
        fem_matches = sum(len(re.findall(r'\b' + re.escape(kw) + r'\b', combined_text)) for kw in self.roster["femenina"]["keywords"])
        if fem_matches >= 3 or any(k in combined_text for k in ("voz femenina", "narradora", "voz de mujer")):
            winner_key = "femenina"
            affinity_scores = {"femenina": 85.0, "predeterminada": 15.0}
        else:
            winner_key = "predeterminada"
            affinity_scores = {"predeterminada": 90.0, "femenina": 10.0}

        winner_cfg = self.roster[winner_key]
        return self._build_report(winner_key, winner_cfg, metrics, manual=False, affinity_scores=affinity_scores)

    def _build_report(self, key: str, cfg: Dict[str, Any], metrics: Dict[str, Any], manual: bool, affinity_scores: Dict[str, float]) -> Dict[str, Any]:
        """Construye el reporte detallado de casting."""
        justification = (
            f"Selección manual forzada por el usuario." if manual else
            f"El caso y el guion muestran una afinidad dominante del {affinity_scores.get(key, 100)}% con el arquetipo '{cfg['archetype']}'. "
            f"{cfg['vibe_description']} Ritmo calibrado a {cfg['eleven_settings']['speed']}x para máxima retención en YouTube."
        )

        return {
            "key": key,
            "voice_id": cfg["voice_id"],
            "name": cfg["name"],
            "gender": cfg["gender"],
            "archetype": cfg["archetype"],
            "speed": cfg["eleven_settings"]["speed"],
            "stability": cfg["eleven_settings"]["stability"],
            "style": cfg["eleven_settings"]["style"],
            "similarity_boost": cfg["eleven_settings"]["similarity_boost"],
            "edge_fallback": cfg["edge_fallback"],
            "edge_rate": cfg["edge_rate"],
            "affinity_scores": affinity_scores,
            "metrics": metrics,
            "justification": justification
        }


# Instancia singleton del Director de Casting Vocal
voice_caster = VoiceCastingDirector()


def select_best_documentary_voice(topic_title: str, script_text: str = "", requested_voice: str = None) -> Dict[str, Any]:
    """Punto de entrada rápido para auditar y seleccionar la voz ideal de un documental."""
    return voice_caster.cast_best_voice(topic_title, script_text, requested_voice)
