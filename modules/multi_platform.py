"""Exportador Multi-Plataforma — MONOPOLIO CERO.

Genera fichas de publicación optimizadas para TikTok e Instagram Reels
a partir de un Short ya producido para YouTube.
"""

import re
from pathlib import Path
from datetime import datetime


def _clean_title(title: str) -> str:
    """Limpia título removiendo emojis BMP y astrales para caption TikTok/Instagram."""
    cleaned = re.sub(r'[\U00010000-\U0010ffff\u2190-\u2bff\u2600-\u27bf\ufe00-\ufe0f]', '', str(title or ""))
    return re.sub(r'\s+', ' ', cleaned).strip()


def export_tiktok(output_dir: Path, short_data: dict, topic_title: str, lang: str = "es"):
    """Genera ficha de publicación optimizada para TikTok.
    
    El video de YouTube Shorts (9:16, <60s) ya es compatible con TikTok.
    Solo cambian: caption corta, hashtags trending, y estilo de CTA.
    """
    is_en = (lang == "en")
    title = short_data.get("title_en" if is_en else "title_es", topic_title)
    title_clean = _clean_title(title)

    if is_en:
        caption = f"{title_clean} 🔥 Follow @monopolyzero for more exposés"
        hashtags = (
            "#monopoly #business #finance #corporatescandal #money #fyp #foryou "
            "#foryoupage #viral #documentary #investigation #exposed #secrets "
            "#capitalism #wallstreet #tech #economy #richvsrich"
        )
        cta = "Follow for more corporate exposés 🔍"
        channel = "MONOPOLY ZERO"
    else:
        caption = f"{title_clean} 🔥 Sígueme para más investigaciones"
        hashtags = (
            "#monopolio #negocios #finanzas #dinero #empresas #fyp #parati "
            "#viral #documental #investigacion #secretos #capitalismo "
            "#economia #poder #fraude #corporaciones #monopoliocero"
        )
        cta = "Sígueme para más revelaciones corporativas 🔍"
        channel = "MONOPOLIO CERO"

    # Generar keywords específicas del tema
    topic_words = re.findall(r'[A-Za-zÁ-ÿ]{4,}', topic_title)
    topic_tags = " ".join(f"#{w.lower()}" for w in topic_words[:5])

    content = f"""================================================================================
FICHA DE PUBLICACIÓN — TIKTOK ({channel})
TEMA: {title_clean}
================================================================================

[1] CAPTION (Pegar en la descripción de TikTok — máx 150 chars):
{caption[:150]}

--------------------------------------------------------------------------------
[2] HASHTAGS (Pegar después de la caption):
{topic_tags} {hashtags}

--------------------------------------------------------------------------------
[3] CTA EN PANTALLA (Texto sugerido para overlay final):
{cta}

--------------------------------------------------------------------------------
[4] CONFIGURACIÓN:
- Sonido: Original (no usar sonido trending, ya tiene narración)
- Permitir Duet: Sí
- Permitir Stitch: Sí
- Horario óptimo: 18:00 - 21:00 hora local
- Video: Usar el mismo archivo SHORT.mp4 de YouTube
================================================================================
"""

    (output_dir / "FICHA_TIKTOK.txt").write_text(content, encoding="utf-8")
    print(f"[multi-platform] ✅ Ficha TikTok generada: {output_dir / 'FICHA_TIKTOK.txt'}")


def export_instagram_reels(output_dir: Path, short_data: dict, topic_title: str, lang: str = "es"):
    """Genera ficha de publicación optimizada para Instagram Reels.
    
    Instagram permite captions largas (2200 chars) y 30 hashtags.
    Los hashtags van en el primer comentario, no en la caption.
    """
    is_en = (lang == "en")
    title = short_data.get("title_en" if is_en else "title_es", topic_title)
    title_clean = _clean_title(title)

    if is_en:
        caption = (
            f"🔴 {title_clean}\n\n"
            f"Did you know this? Most people have no idea how this works behind the scenes.\n\n"
            f"💡 Save this reel so you don't forget it 🔖\n"
            f"👉 Follow @monopolyzero for weekly investigations\n"
            f"💬 Tag someone who needs to see this\n\n"
            f"🎬 Full documentary on our YouTube channel: Monopoly Zero"
        )
        hashtag_block = (
            "#business #finance #money #documentary #investigation #exposed "
            "#corporatescandal #monopoly #capitalism #wallstreet #economy "
            "#entrepreneur #investing #secrets #wealth #power #fraud "
            "#reels #reelsviral #explorepage #trending #educational "
            "#didyouknow #factsyoudidntknow #mindblowing "
            "#corporatepower #billionaire #scandal #truth #darkside"
        )
        channel = "MONOPOLY ZERO"
    else:
        caption = (
            f"🔴 {title_clean}\n\n"
            f"¿Sabías esto? La mayoría de personas no tiene idea de lo que pasa detrás.\n\n"
            f"💡 Guarda este reel para no olvidarlo 🔖\n"
            f"👉 Sígueme @monopoliocero para investigaciones semanales\n"
            f"💬 Etiqueta a alguien que necesita ver esto\n\n"
            f"🎬 Documental completo en nuestro canal de YouTube: Monopolio Cero"
        )
        hashtag_block = (
            "#negocios #finanzas #dinero #documental #investigacion #monopolio "
            "#capitalismo #economia #empresas #poder #fraude #secretos "
            "#emprendimiento #inversion #riqueza #corporaciones "
            "#reels #reelsviral #explorar #viral #educativo "
            "#sabiasque #datoscuriosos #increible "
            "#podercorporativo #millonarios #escandalo #verdad #ladooscuro"
        )
        channel = "MONOPOLIO CERO"

    content = f"""================================================================================
FICHA DE PUBLICACIÓN — INSTAGRAM REELS ({channel})
TEMA: {title_clean}
================================================================================

[1] CAPTION (Pegar en la descripción del Reel):
{caption}

--------------------------------------------------------------------------------
[2] HASHTAGS — PRIMER COMENTARIO (Publicar inmediatamente como comentario):
{hashtag_block}

--------------------------------------------------------------------------------
[3] CONFIGURACIÓN:
- Audio: "Audio original"
- Portada: Seleccionar fotograma impactante o subir miniatura
- Ubicación: No agregar (contenido global)
- Etiquetar: No etiquetar personas
- Compartir en Feed: SÍ (además de Reels)
- Horario óptimo: 12:00 - 14:00 o 19:00 - 21:00
- Video: Usar el mismo archivo SHORT.mp4 de YouTube

[4] TIPS INSTAGRAM:
- Los Reels SIN subtítulos quemados funcionan mejor (IG auto-genera)
- Si el video tiene subtítulos quemados, funciona igual
- Caption larga > caption corta (el algoritmo premia engagement)
- Responder TODOS los comentarios en las primeras 2 horas
================================================================================
"""

    (output_dir / "FICHA_INSTAGRAM.txt").write_text(content, encoding="utf-8")
    print(f"[multi-platform] ✅ Ficha Instagram generada: {output_dir / 'FICHA_INSTAGRAM.txt'}")


def export_all_platforms(output_dir: Path, short_data: dict, topic_title: str, lang: str = "es"):
    """Genera fichas para TikTok + Instagram de una sola vez.
    
    La ficha de YouTube (FICHA_YOUTUBE_COPIAR.txt) ya se genera en shorts_pro_engine.py.
    Esta función añade las fichas de TikTok e Instagram.
    """
    try:
        export_tiktok(output_dir, short_data, topic_title, lang)
    except Exception as e:
        print(f"[multi-platform] ⚠️ Error generando ficha TikTok: {e}")

    try:
        export_instagram_reels(output_dir, short_data, topic_title, lang)
    except Exception as e:
        print(f"[multi-platform] ⚠️ Error generando ficha Instagram: {e}")

    print(f"[multi-platform] ✅ Fichas multi-plataforma generadas para {lang.upper()}")
