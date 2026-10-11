# ESPECIFICACIÓN DE CASTING VOCAL Y RITMO PSICOLÓGICO (MONOPOLIO CERO)

## 1. El Problema Detectado
Una voz excesivamente lenta, tenebrosa y fúnebre destruye la retención en historias corporativas de ritmo ágil, disrupción tecnológica o automoción (ej. Blockbuster, Ferrari, Apple, Netflix). El espectador moderno de YouTube exige **dinamismo, claridad y cadencia rítmica** (135–150 palabras/minuto), adaptando el género vocal al arquetipo del caso.

---

## 2. La Terna Oficial de Voces (2 Masculinas, 1 Femenina)

| Arquetipo | Voz | Género | ID ElevenLabs | Edge-TTS Fallback | Velocidad | Casos Ideales |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Dynamic Storyteller** | **Carlos** | Masculino | `ThT5KcBeYPX3keUQqHPh` | `es-MX-JorgeNeural` (+4%) | **1.04x** | **Blockbuster**, **Ferrari**, Apple, Netflix, startups, retail, velocidad, disrupción. |
| **Forensic Investigator** | **Sergio** | Masculino | `IKne3meq5aSn9XLyUdCD` | `es-ES-AlvaroNeural` (+0%) | **1.01x** | **Insys Fentanilo**, **Enron**, Maersk Cártel, quiebras fraudulentas, DEA/FBI, juicios. |
| **Prestige Analyst** | **Laura** | Femenino | `FGY2WhTYpPnrIDTdsKH5` | `es-ES-ElviraNeural` (+2%) | **1.03x** | **Rolex**, **ASML Microchips**, LVMH, Hermès, dinastías Rockefeller/Rothschild, lujo. |

---

## 3. Métricas y Estadísticas de Retención en Guiones
El módulo `modules/voice_casting_director.py` analiza el guion antes de sintetizar:
1. **WPM Estimado**: 140–150 WPM para retención óptima (frente a 120 WPM del tono fúnebre anterior).
2. **Índice de Dinamismo (0-100)**: Densidad de cifras financieras (`$`, `%`), oraciones de impacto, preguntas retóricas y verbos de acción.
3. **Puntuación de Afinidad de Audiencia (%)**: Mapea semánticamente palabras clave hacia el arquetipo más efectivo.
4. **Reporte Auditable**: Genera `voice_casting_report.json` en la carpeta de producción y se audita en el Scorecard del `EditorialDirector`.

---

## 4. Uso en Código
```python
from modules.voice_casting_director import select_best_documentary_voice

# Selección automática inteligente
casting = select_best_documentary_voice(topic_title="Ferrari: El Monopolio de la Velocidad", script_text=guion)
print(casting["name"])       # "Carlos"
print(casting["speed"])      # 1.04
print(casting["archetype"])  # "Dynamic Storyteller"
```
