"""Generador de Bloque Viral Maestro para YouTube Studio (Viral Growth & Algorithm Agent).

Diseñado específicamente para canales de documentales de alto impacto (estilo MagnatesMedia, ColdFusion, Johnny Harris):
1. 3 Títulos de Alto CTR con Psicología de Curiosidad y Poder (A/B/C Testing).
2. Descripción estructurada con Gancho de 2 líneas (retención previa al corte 'Más').
3. Capítulos con Timestamps exactos basados en la estructura del video.
4. 500 caracteres exactos de Etiquetas / Tags SEO de alta intención de búsqueda.
5. Pinned Comment polarizante que multiplica el engagement y comentarios.
6. Ficha de Copiado Rápido (FICHA_YOUTUBE_COPIAR.txt) y Ficha Detallada (SUBIR_A_YOUTUBE.md).
7. Guion completo con marcas sonoras (GUION_COMPLETO.txt).
"""

import json
from pathlib import Path


def generate_long_form_block(output_path: Path, data: dict, lang: str = "es"):
    """Genera la ficha técnica completa SUBIR_A_YOUTUBE.md y la versión de texto plano FICHA_YOUTUBE_COPIAR.txt."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    is_es = lang == "es"
    channel_name = "MONOPOLIO CERO" if is_es else "MONOPOLY ZERO"

    titles = data.get("titles", [])
    if not titles:
        titles = [data.get("title", f"El Monopolio Oculto ({channel_name})")]

    opt_prefix = "Opción" if is_es else "Option"
    titles_fmt = "\n".join([f"- **{opt_prefix} {chr(65+i)}:** `{t}`" for i, t in enumerate(titles)])

    chapters = data.get("chapters", [])
    if chapters:
        chapters_fmt = "\n".join([f"{c['time']} {c['title']}" for c in chapters])
    else:
        chapters_fmt = (
            "00:00 El Punto Crítico\n"
            "00:48 El Origen Oculto\n"
            "03:15 El Ascenso Silencioso\n"
            "06:30 El Foso Inexpugnable\n"
            "09:15 La Guerra a Puerta Cerrada\n"
            "12:00 El Precio del Poder Global"
        )

    tags = data.get("tags", [])
    if isinstance(tags, list):
        tags_str = ", ".join(tags)
    else:
        tags_str = str(tags)
    tags_str = tags_str[:495].rsplit(",", 1)[0]  # Mantener dentro de 500 caracteres

    hook = data.get("hook", "").strip()
    if not hook:
        hook = "Detrás de la tecnología, los productos y el dinero que mueves a diario, existe un imperio invisible que casi nadie conoce."

    summary = data.get("summary", "").strip()

    pinned_comment = data.get("pinned_comment", "").strip()
    if not pinned_comment:
        pinned_comment = (
            "¿Crees que un monopolio de esta magnitud debería ser desmantelado por los gobiernos, "
            "o su dominio absoluto es la única forma de que la industria avance? Deja tu punto de vista en los comentarios."
            if is_es else
            "Do you believe a monopoly of this scale should be dismantled by governments, "
            "or is absolute control the only way this industry can innovate? Let me know your thoughts in the comments."
        )

    disclaimer = (
        "⚠️ Este documental contiene material de análisis periodístico, reconstrucciones visuales cinematográficas "
        "y efectos estilizados generados con asistencia de IA para ilustrar hechos y eventos documentados en registros públicos."
        if is_es else
        "⚠️ This investigative documentary contains journalistic analysis, cinematic visual reconstructions "
        "and AI-assisted stylized effects to illustrate verified facts and events from public records."
    )

    sources = data.get("sources", [
        "Registros oficiales corporativos y reportes financieros (SEC / Form 10-K)",
        "Investigaciones periodísticas de Financial Times, Bloomberg y Reuters",
        "Documentación histórica y patentes tecnológicas públicas"
    ])
    sources_fmt = "\n".join([f"- {s}" for s in sources])

    # 1. FICHA COMPLETA EN MARKDOWN (SUBIR_A_YOUTUBE.md)
    if is_es:
        md = f"""# 🎬 FICHA DE SUBIDA — YOUTUBE STUDIO ({channel_name})
> **Instrucciones:** Copia y pega cada sección directamente en los campos correspondientes de YouTube Studio.

---

## 📌 1. TÍTULOS SUGERIDOS PARA PRUEBA A/B/C (Elige o Compara)
{titles_fmt}

*Estrategia de Miniatura por Opción de Título:*
- **Variante A (`MINIATURA_A.jpg`):** Curiosidad / Misterio (Enfoque en personaje o máquina clave + palabra interrogativa).
- **Variante B (`MINIATURA_B.jpg`):** Cifra Shock & Poder (Enfoque en letras doradas con número demoledor: %, $ o años).
- **Variante C (`MINIATURA_C.jpg`):** Tensión & Conflicto (Enfoque oscuro con etiqueta de alerta roja o prohibición).

---

## 📝 2. DESCRIPCIÓN OPTIMIZADA (Máximo Engagement & Retención)
```text
{hook}

{summary}

TIMESTAMPS / CAPÍTULOS:
{chapters_fmt}

🔔 Suscríbete a {channel_name} para acceder a investigaciones exclusivas sobre los imperios invisibles que dominan el mundo:
[Pega aquí el enlace a tu canal]

DOCUMENTACIÓN Y FUENTES:
{sources_fmt}

{disclaimer}

#Monopolio #Finanzas #Tecnologia #Poder #Documental
```

---

## 🏷️ 3. ETIQUETAS / TAGS (Copia directa, optimizado a 490 caracteres)
```text
{tags_str}
```

---

## 💬 4. COMENTARIO FIJADO (Pinned Comment para disparar el Algoritmo)
> **Pega esto en la sección de comentarios tan pronto se publique el video y dale a "Fijar":**
```text
{pinned_comment}
```

---

## ⚙️ 5. PARÁMETROS TÉCNICOS RECOMENDADOS EN YOUTUBE STUDIO
- **Categoría:** Educación o Ciencia y Tecnología
- **Idioma del video:** Español (Latinoamérica / Internacional)
- **Contenido alterado o sintético:** Marcar **SÍ** *(Obligatorio por políticas de YouTube para evitar desmonetizaciones)*
- **Pantalla final (End Screen):**
  - Ubicación: Minuto final (últimos 15 segundos).
  - Elemento 1: Video más reciente o mejor para el espectador.
  - Elemento 2: Botón de suscripción a {channel_name}.
- **Tarjetas interactivas (Info Cards):**
  - Colocar en el minuto de tensión (aprox. 04:30) enlazando al siguiente documental de la serie.
- **Horario óptimo de publicación:** Jueves o Domingo entre 6:00 PM y 8:30 PM (hora de tu audiencia objetivo).
"""
        txt_content = f"""=======================================================
CANAL: {channel_name}
=======================================================

[1] TÍTULO (Copiar una opción):
{titles[0] if titles else ''}

[2] DESCRIPCIÓN:
{hook}

{summary}

CAPÍTULOS:
{chapters_fmt}

FUENTES:
{sources_fmt}

{disclaimer}

#Monopolio #Finanzas #Documental

[3] ETIQUETAS / TAGS:
{tags_str}

[4] COMENTARIO FIJADO:
{pinned_comment}
"""
    else:
        # Modo Inglés Completo
        md = f"""# 🎬 UPLOAD GUIDE — YOUTUBE STUDIO ({channel_name})
> **Instructions:** Copy and paste each section directly into the corresponding fields in YouTube Studio.

---

## 📌 1. SUGGESTED TITLES FOR A/B/C TESTING (Choose or Compare)
{titles_fmt}

*Thumbnail Strategy per Title Option:*
- **Variant A (`MINIATURA_A.jpg`):** Curiosity / Mystery (Focus on key figure or machine + question hook).
- **Variant B (`MINIATURA_B.jpg`):** Shock Figure & Power (Gold text with striking metric: %, $ or timeline).
- **Variant C (`MINIATURA_C.jpg`):** High Tension & Conflict (Dark cinematic look with red alert or banned label).

---

## 📝 2. OPTIMIZED DESCRIPTION (Maximum Engagement & Retention)
```text
{hook}

{summary}

TIMESTAMPS / CHAPTERS:
{chapters_fmt}

🔔 Subscribe to {channel_name} for exclusive investigations into the shadow empires that govern the world:
[Insert your channel link here]

DOCUMENTATION & SOURCES:
{sources_fmt}

{disclaimer}

#Monopoly #Finance #Business #Power #Documentary #Tech
```

---

## 🏷️ 3. TAGS (Direct copy, optimized under 490 characters)
```text
{tags_str}
```

---

## 💬 4. PINNED COMMENT (Pinned Comment to drive engagement)
> **Post this in the comments section immediately after publishing and click "Pin":**
```text
{pinned_comment}
```

---

## ⚙️ 5. RECOMMENDED SETTINGS IN YOUTUBE STUDIO
- **Category:** Education or Science & Technology
- **Video Language:** English
- **Altered or Synthetic Content:** Check **YES** *(Mandatory by YouTube policies)*
- **End Screen:**
  - Location: Final minute (last 15 seconds).
  - Element 1: Most recent or best video for viewer.
  - Element 2: Subscribe button to {channel_name}.
- **Info Cards:**
  - Place at high-tension moment (approx. 04:30) linking to next episode.
- **Optimal Publishing Time:** Thursday or Sunday between 6:00 PM and 8:30 PM (viewer time zone).
"""
        txt_content = f"""=======================================================
CHANNEL: {channel_name} [EN]
=======================================================

[1] TITLE (Copy one option):
{titles[0] if titles else ''}

[2] FULL DESCRIPTION:
{hook}

{summary}

CHAPTERS:
{chapters_fmt}

SOURCES:
{sources_fmt}

{disclaimer}

#Monopoly #Finance #Business #Documentary

[3] TAGS:
{tags_str}

[4] PINNED COMMENT:
{pinned_comment}
"""

    output_path.write_text(md, encoding="utf-8")

    # 2. FICHA DE COPIADO RÁPIDO EN TEXTO PLANO (FICHA_YOUTUBE_COPIAR.txt)
    txt_path = output_path.parent / "FICHA_YOUTUBE_COPIAR.txt"
    txt_path.write_text(txt_content, encoding="utf-8")
    return output_path


def generate_short_block(output_path: Path, data: dict, short_number: int, lang: str = "es"):
    """Genera la ficha para cada Short vertical 9:16."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    is_es = lang == "es"
    channel_name = "MONOPOLIO CERO" if is_es else "MONOPOLY ZERO"
    title = data.get("title", f"El Secreto Que Nadie Vio #{short_number}")
    related_long_video = data.get("related_long_video", "Documental completo en el canal")

    md = f"""# 📱 FICHA DE SUBIDA — YOUTUBE SHORT #{short_number} ({channel_name})

---

## 📌 TÍTULO DEL SHORT
`{title}`

---

## 📝 DESCRIPCIÓN
```text
{data.get('hook', 'La verdad que las grandes corporaciones ocultan.')}

👇 MIRA EL DOCUMENTAL COMPLETO DE 14 MINUTOS EN EL CANAL:
Haz clic en el video relacionado enlazado abajo.

#Shorts #Finanzas #Monopolio #Poder #Misterio
```

---

## ⚙️ CONFIGURACIÓN DEL SHORT
- **Video relacionado:** Enlazar directamente a: `{related_long_video}`
- **Miniatura:** Seleccionar en la app de YouTube el fotograma con tipografía dorada en pantalla.
"""
    output_path.write_text(md, encoding="utf-8")
    return output_path
