# 🧠 CEREBRO DEL PROYECTO — MONOPOLIO CERO
> Última actualización: 2026-10-05 01:10 (Suite de Producción Cinematográfica y Motor Multi-Ángulo)
> Este archivo es la memoria persistente del proyecto. Léelo SIEMPRE al inicio de cada sesión.

---

## 📋 QUÉ ES ESTE PROYECTO

**Monopolio Cero** es una fábrica automatizada de mini-documentales cinematográficos de alto impacto para YouTube, inspirada en el formato de investigación y storytelling de **MagnatesMedia** y la estética visual de David Fincher / A24.

- **Canal ES**: MONOPOLIO CERO
- **Canal EN**: MONOPOLY ZERO
- **Creador**: Pablo González (Venezuela)
- **Stack**: Python 3.12 + Flask + FFmpeg 9.0 + PIL / OpenCV + APIs de IA
- **Panel web**: `http://127.0.0.1:7860` (ejecutar `python app.py`)
- **Ruta del proyecto**: `C:\Users\PABLO\Desktop\Monopolio Cero`

---

## 🏗️ ARQUITECTURA MODULAR DE PRODUCCIÓN (SUITE ESPECIALIZADA)

```
app.py                               → Servidor Flask (puerto 7860) + Panel de Control Web Noir
├── brain/brain.py                   → Base de datos SQLite (temas, tracking de créditos, deduplicación)
├── modules/
│   ├── production/                  → SUITE DE MONTAJE Y DIRECCIÓN DE ÉLITE
│   │   ├── master_director.py       → Orquestador general: correlación de tiempos y render master
│   │   ├── cold_open_engine.py      → Cold Open explosivo (cortes 0.8s-2.0s + Title Card)
│   │   ├── story_engine.py          → Montaje de origen y ascenso (cortes 2.8s-3.5s multi-ángulo)
│   │   ├── controversy_engine.py    → Bloque de crisis, demandas y recortes de periódicos
│   │   ├── lessons_engine.py        → Tarjetas ejecutivas de lecciones de negocio + Outro
│   │   ├── sound_master.py          → Masterización broadcast -14 LUFS con ducking sidechain
│   │   └── vfx_engine.py            → Tipografía cinética limpia (reborde/sombra), RGB split y flashes
│   ├── script.py                    → Guion 3 actos con Gemini Pro (multi-prompt wide/detail + entidades)
│   ├── voice.py                     → Narración ES (Ludovico GTY55jD77hLBRrnQOhNk) + EN (Gemini TTS gratis)
│   ├── transcribe.py                → Faster-Whisper (alineación de timestamps exactos y subtítulos SRT)
│   ├── images.py                    → Flux Schnell/Dev (generación dual: Ángulo A Wide + Ángulo B Detail)
│   ├── broll_smart.py               → Archivo Real Wikimedia Commons (sedes/logos) + CLIP estricto (0.78)
│   ├── graphics_pack.py             → Contadores dinámicos, periódicos 3D, timeline dates y quote cards
│   ├── cinematic.py                 → Motor Parallax 2.5D con cámara virtual y partículas de polvo
│   ├── sfx_library.py               → Biblioteca de efectos de sonido reales de impacto (braams, whooshes)
│   ├── thumbnail.py                 → Generador de miniaturas virales de alto CTR (Chiaroscuro + A/B testing)
│   ├── shorts.py                    → Extractor de YouTube Shorts verticales 9:16 con badge stickers
│   └── youtube_block.py             → Ficha técnica SEO para publicación (títulos, tags, capítulos)
├── config/
│   ├── settings.yaml                → Ajustes de modelos, duración objetivo y estilo visual
│   └── .env                         → Credenciales de APIs
├── assets/
│   ├── fonts/                       → Bebas Neue, Montserrat, Cinzel (con soporte UTF-8 español)
│   ├── logos/                       → Emblema oficial Monopolio Cero
│   ├── music_library/               → Pistas OST de tensión orquestal y dark drones
│   └── sfx/                         → SFX masterizados (braams, caídas de sub-graves, flashes)
├── work/                            → Espacio de trabajo temporal por documental
└── LISTOS_PARA_SUBIR/               → Master finales ordenados por idioma (ES / EN) y fecha
```

---

## 🔑 ESTADO DE APIS Y MODELOS

| Servicio | Variable .env | Estado | Notas de Configuración |
|---|---|---|---|
| **ElevenLabs** | `ELEVENLABS_API_KEY` | ✅ Activa | **Voz oficial**: `GTY55jD77hLBRrnQOhNk` (Ludovico - Narrador de Intriga y Poder). |
| **Google Gemini** | `GEMINI_API_KEYS` (1, 2, 3) | ✅ 3 Claves Activas | Pool rotativo con failover instantáneo para generación de guion y metadatos. |
| **Gemini TTS** | `GEMINI_API_KEY` | ✅ Activo (GRATIS) | Locución en inglés con voz *Charon* (ahorra 100% de créditos ElevenLabs en inglés). |
| **Replicate Flux** | `REPLICATE_API_TOKEN` | ✅ Activo | Flux Schnell para planos estándar ($0.003/img) y Flux Dev para planos héroe. |
| **Wikimedia Commons** | No requiere clave | ✅ Activo (Browser UA) | Descarga automática de sedes reales, campus, fotos de fundadores y logos vectoriales. |
| **Pexels / Pixabay** | `PEXELS_API_KEY` / `PIXABAY_` | ✅ Activo | Filtrado con CLIP >= 0.78 (descarta 100% de clichés genéricos de oficina). |
| **Runway Web** | Web Manual | ✅ 2250 créditos | Panel de subida drag & drop en `app.py` para reemplazar planos clave por video Runway. |

---

## ⚡ REGLAS VISUALES Y NARRATIVAS (ESTÁNDAR MAGNATESMEDIA)

### 1. Ritmo de Montaje Acelerado (Zero Static Shots)
- Duración promedio por corte: **2.8s a 3.5s**.
- Ningún plano o gráfico permanece estático más de 4 segundos.
- Un documental de 15 minutos contiene entre **220 y 280 cortes visuales**.

### 2. Multi-Ángulo y Variedad por Escena
Cada escena de ~32 segundos alterna cíclicamente entre 6 fuentes visuales:
1. **Flux Ángulo A (Wide)**: Plano general de atmósfera y arquitectura con movimiento push-in continuo.
2. **Archivo Real**: Fotografía histórica auténtica de la sede oficial, fábrica o fundador (Wikimedia).
3. **Motion Graphic procedural**: Contador de cifra financiera o recorte de prensa con subrayado dinámico.
4. **Flux Ángulo B (Detail)**: Primer plano macro de chips, contratos secretos o salas de reuniones.
5. **Tipografía Cinética (Slam Text)**: Impacto de texto con reborde sólido negro y sombra profunda.
6. **Logotipo Corporativo**: Logotipo oficial pre-renderizado en alta definición sobre tarjeta noir obsidian.

### 3. Filtro Estricto Anti-Clichés ("Cero Videos XS")
- Prohibido utilizar material genérico de oficina, gente sonriendo o apretones de manos abstractos.
- Si un clip de stock no supera el umbral de similitud semántica CLIP de **0.78**, se rechaza automáticamente y el sistema recurre al archivo real o al segundo ángulo de IA.

### 4. Estructura Sonora Broadcast
- Narración principal normalizada a **-14 LUFS** (estándar YouTube/Netflix).
- Compresión **sidechain ducking (-8 dB)**: la música baja automáticamente de forma quirúrgica cuando el narrador habla y se eleva en las pausas dramáticas.
- Puntos de Foley sincronizados: braam profundo al inicio del Cold Open, impacto en caídas de cifras y shuffle de periódico en titulares judiciales.

---

## 🎬 ESTRUCTURA DRAMÁTICA DEL DOCUMENTAL (12 - 20 MIN)

```
00:00 - 00:35  COLD OPEN / GANCHO EXPLOSIVO
               4 micro-escenas con frases telegráficas + cifras shock + ráfagas rápidas.
00:35 - 00:40  TITLE CARD CINEMÁTICO
               Silencio dramático + braam profundo + proclamación oficial del título.
00:40 - 04:30  ACTO I: EL ORIGEN Y EL FUNDADOR
               Inicios cronológicos, ambición temprana, archivo de la primera sede/fábrica.
04:30 - 09:30  ACTO II: EL ASCENSO Y EL MONOPOLIO
               Estrategia de crecimiento agresiva, pactos confidenciales, contadores financieros.
09:30 - 14:00  ACTO III: LAS CONTROVERSIAS Y LA CRISIS
               Demandas antimonopolio, filtraciones, titulares de prensa, tensión visual oscura.
14:00 - 16:30  ACTO IV: LECCIONES MAESTRAS Y CIERRE
               3 tarjetas ejecutivas de lecciones de negocio + open loop final + outro oficial.
```

---

## 🚀 CÓMO EJECUTAR Y OPERAR EL SISTEMA

1. **Iniciar el servidor**:
   ```powershell
   python app.py
   ```
   Abrir navegador en `http://127.0.0.1:7860`.
2. **Generar documental**:
   - Ingresar el tema (o solicitar ideas al Enjambre de Agentes).
   - Seleccionar duración (ej: 12-15 minutos) e idioma.
   - Presionar **"INICIAR PRODUCCIÓN"**.
3. **Salida final**:
   - Master de video con color grading Fincher, letterbox 2.39:1 y subtítulos dinámicos.
   - Carpeta generada en `LISTOS_PARA_SUBIR/ES/YYYY-MM-DD_slug/`:
     - `VIDEO.mp4`
     - 3 Miniaturas A/B testing de alto CTR.
     - 3 YouTube Shorts verticales en 9:16 con stickers de choque.
     - `SUBIR_A_YOUTUBE.md` con títulos, gancho, descripción, capítulos y tags SEO.

---

## 🏆 HITO DE PRODUCCIÓN MASTER: ASML MONOPOLIO (23 MINUTOS)
- **Fecha de Producción**: 2026-10-05
- **Documental**: *El Estrangulamiento de la Luz: El Monopolio Absoluto de ASML*
- **Ruta Master**: `LISTOS_PARA_SUBIR/ES/2026-10-04_estrangulamiento-de-la-luz-monopolio-asml/VIDEO.mp4`
- **Especificaciones Técnicas**:
  - **Duración**: 1.380,44 segundos (23 minutos exactos).
  - **Cortes Cinematográficos**: **456 cortes individuales** (promedio: 3.03 segundos por plano, ritmo MagnatesMedia).
  - **Material de Archivo**: Fotografías históricas reales de alta resolución descargadas de Wikimedia Commons (sede Veldhoven, Peter Wennink, escáneres EUV en salas limpias, TSMC, Carl Zeiss).
  - **Color Grading**: 3D LUT Fincher Noir 35mm (`assets/luts/fincher_noir_35mm.cube`) con contraste analógico y grano sutil.
  - **Formato**: 1920x1080 Full HD 24 fps, Letterbox 2.39:1 panorámico.
  - **Audio**: Broadcast mastering a **-14 LUFS** con compresión sidechain ducking y **201 puntos de Foley** sincronizados.
  - **Peso de Archivo**: **306,6 MB** optimizado para YouTube.
- **Respaldo Previo**: El video anterior estático se conserva intacto como `VIDEO_ANTERIOR_ESTATICO.mp4`.

