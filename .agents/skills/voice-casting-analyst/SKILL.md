---
name: voice-casting-analyst
description: >-
  Analiza la historia, guion y estadísticas de retención para seleccionar la voz
  óptima (Carlos - Storyteller Dinámico, Sergio - Investigador Forense, Laura - Analista de Prestigio)
  y calibrar el ritmo (WPM) en documentales estilo HBO/MagnatesMedia.
---

# Voice Casting & Retention Analyst Skill

Esta skill guía la selección vocal y el control de ritmo de locución para evitar tonos excesivamente lentos o tenebrosos en documentales donde la historia exige dinamismo, velocidad o prestigio.

## Arquetipos Vocales y Afinidad Temática

### 1. Carlos — Storyteller Dinámico (Masculino · 1.04x)
- **ID ElevenLabs**: `ThT5KcBeYPX3keUQqHPh` | **Edge-TTS**: `es-MX-JorgeNeural` (+4%)
- **Perfil Psicológico**: Ágil, entusiasta, ritmo moderno YouTube (145 WPM).
- **Temas**: Retail, disrupción comercial, automoción, velocidad, startups (Blockbuster, Ferrari, Apple, Netflix, Red Bull, Tesla).

### 2. Sergio — Investigador Forense (Masculino · 1.01x)
- **ID ElevenLabs**: `IKne3meq5aSn9XLyUdCD` | **Edge-TTS**: `es-ES-AlvaroNeural` (+0%)
- **Perfil Psicológico**: Tensión criminal, sobriedad, expediente clasificado (135 WPM).
- **Temas**: Fraude financiero, crisis de salud pública, conspiraciones corporativas, cárteles encubiertos (Insys Fentanilo, Enron, Maersk, Purdue Pharma).

### 3. Laura — Analista de Prestigio (Femenina · 1.03x)
- **ID ElevenLabs**: `FGY2WhTYpPnrIDTdsKH5` | **Edge-TTS**: `es-ES-ElviraNeural` (+2%)
- **Perfil Psicológico**: Sofisticada, elegante, incisiva, estilo BBC Storyville (140 WPM).
- **Temas**: Dinastías financieras, alta costura, joyas y monopolios del lujo, geopolítica de microchips (Rolex, ASML Litografía, LVMH, Hermès, Rockefeller).

## Métricas de Auditoría
El script debe evaluar:
1. `dynamism_score`: densidad de números, signos monetarios y oraciones cortas.
2. `affinity_scores`: coincidencia porcentual con palabras clave del género.
3. `voice_casting_report.json`: reporte JSON que valida la elección y acompaña al Scorecard del Editorial Director.
