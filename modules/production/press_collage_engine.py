"""Motor de Collage de Prensa Real y Evidencias Documentales (Press Collage & Evidence Engine).

Genera recursos visuales de investigación estilo Fincher / MagnatesMedia / Netflix True Crime:
1. `render_press_collage_shot`: Muro multicapa de prensa real flotante (WSJ, NYT, Bloomberg, Reuters, DOJ)
   con rotación 3D, sombras profundas, barrido de marcador fluorescente y sellos de evidencia.
2. `render_video_split_collage`: Mosaico multi-pantalla de videos reales de archivo/stock con timecodes tácticos.
3. `render_forensic_dossier_shot`: Expediente judicial desclasificado con barras de censura, foto con clip y sellos rojos.
4. `render_breaking_news_digital_shot`: Alerta digital de última hora con cintillo televisivo broadcast.

Salida: 1920x1080 24fps, H.264, sin audio, duración exacta.
"""

import math
import subprocess
import textwrap
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
FONTS_DIR = ROOT / "assets" / "fonts"

W, H = 1920, 1080
FPS = 24
GOLD = (212, 160, 23)
RED_STAMP = (185, 38, 28)
FLUOR_YELLOW = (255, 238, 50)


from modules.font_loader import load_font

def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return load_font(name, size)


def _newspaper_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    win = Path("C:/Windows/Fonts") / name
    if win.exists():
        try:
            return ImageFont.truetype(str(win), size)
        except Exception:
            pass
    local = FONTS_DIR / name
    if local.exists():
        try:
            return ImageFont.truetype(str(local), size)
        except Exception:
            pass
    return _font("Cinzel.ttf" if any(k in name.lower() for k in ("old", "times", "cinzel")) else "Montserrat.ttf", size)


def _encoder(out: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


def _create_moody_background(bg_image: Path | None, t: float, duration: float) -> np.ndarray:
    """Fondo cinematográfico estilo documental de prestigio (HBO / Discovery / Netflix).
    Iluminación atmosférica, desenfoque suave, grano y viñeta controlada. NUNCA PANTALLA NEGRA.
    """
    zoom = 1.0 + 0.03 * (t / max(1.0, duration))
    if bg_image and Path(bg_image).exists():
        try:
            im = cv2.imread(str(bg_image))
            if im is not None and im.size > 0:
                from modules.visual_fallback import smart_fit
                im = smart_fit(im, W, H)
                # Auto-exposición: Si la imagen de origen es oscura, elevar sombras y contraste
                gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
                mean_luma = float(np.mean(gray))
                if mean_luma < 50:
                    gain = max(1.4, 60.0 / max(10.0, mean_luma))
                    im = cv2.convertScaleAbs(im, alpha=min(2.2, gain), beta=20)

                # Desenfoque suave para separar plano principal manteniendo siluetas reconocibles
                im = cv2.GaussianBlur(im, (27, 27), 0)
                # Zoom sutil
                cw, ch = int(W / zoom), int(H / zoom)
                x0, y0 = (W - cw) // 2, (H - ch) // 2
                crop = im[y0:y0+ch, x0:x0+cw]
                im = cv2.resize(crop, (W, H))
                # Mantener luminosidad óptima (60%) con tinte cinemático azul pizarra
                im = (im.astype(np.float32) * 0.62).astype(np.uint8)
                tint = np.full((H, W, 3), [44, 30, 20], dtype=np.uint8)  # BGR navy tint
                im = cv2.addWeighted(im, 0.78, tint, 0.22, 0)
                # Viñeta suave (no destructiva, mínimo 0.58 en esquinas)
                yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
                r = np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2)/(H/2))**2)
                vig = np.clip(1.0 - r * 0.38, 0.58, 1.0)
                im = (im.astype(np.float32) * vig[..., None]).astype(np.uint8)
                return im
        except Exception:
            pass

    # Fondo procedimental de estudio broadcast iluminado / mesa de investigación
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2.4)/(H/2.4))**2)
    grad = np.clip(1.0 - r * 0.55, 0.0, 1.0)

    # Base BGR: azul pizarra profundo iluminado (nunca negro plano)
    base_center = np.array([76, 52, 34], dtype=np.float32)  # BGR centro iluminado
    base_edge = np.array([40, 26, 18], dtype=np.float32)    # BGR bordes
    bg = base_edge + (base_center - base_edge) * grad[..., None]

    # Patrón sutil de puntos de cuadrícula broadcast
    grid_mask = ((xx.astype(int) % 40 < 2) & (yy.astype(int) % 40 < 2)).astype(np.float32) * 12.0
    bg = np.clip(bg + grid_mask[..., None], 0, 255).astype(np.uint8)
    return bg



def _draw_newspaper_clipping(width: int, height: int, outlet: str, headline: str,
                             date_str: str = "OCTOBER 24", photo_img: np.ndarray | None = None,
                             highlight_words: str = "", source_item: dict | None = None) -> Image.Image:
    """Dibuja un recorte de prensa. Las cabeceras de medios reales SOLO se usan con fuente verificada;
    en cualquier otro caso se dibuja la cabecera propia 'EXPEDIENTE MONOPOLIO CERO' (ver editorial_integrity)."""
    from modules.editorial_integrity import sanitize_press_item, HOUSE_MASTHEAD, HOUSE_KICKER
    _src = dict(source_item or {})
    _src.update({"outlet": outlet, "headline": headline, "date": date_str})
    _safe = sanitize_press_item(_src, context="press_collage")
    outlet, headline, date_str = _safe["outlet"], _safe["headline"], _safe["date"]
    _is_house = outlet in HOUSE_MASTHEAD.values()
    _house_lang = "en" if outlet == HOUSE_MASTHEAD["en"] else "es"

    # Papel envejecido con textura y micro-ruido
    np.random.seed(int(abs(hash(outlet + headline)) % 10000))
    paper_color = [238, 234, 222] if outlet != "Financial Times" else [245, 220, 205] # Salmón característico de FT
    paper = np.full((height, width, 3), paper_color, dtype=np.float32)
    noise = np.random.normal(0, 3.5, (height, width, 3)).astype(np.float32)
    paper = np.clip(paper + noise, 0, 255).astype(np.uint8)

    img = Image.fromarray(paper)
    draw = ImageDraw.Draw(img)

    f_meta = _newspaper_font("times.ttf", 10)
    f_body = _newspaper_font("times.ttf", 9)
    f_caption = _newspaper_font("timesi.ttf", 8)

    # 1. Cabecera según medio
    top_y = 12
    if _is_house:
        # Cabecera propia del canal: banda roja corporativa + sello de análisis editorial
        draw.rectangle([20, top_y + 4, width - 20, top_y + 30], fill=(150, 18, 22))
        draw.text((width // 2, top_y + 17), outlet, font=_font("Montserrat.ttf", 14), fill=(255, 245, 235), anchor="mm")
        draw.text((22, top_y + 36), HOUSE_KICKER[_house_lang], font=f_meta, fill=(90, 30, 30))
        draw.text((width - 22, top_y + 36), date_str, font=f_meta, fill=(60, 60, 60), anchor="ra")
        draw.line([(20, top_y + 48), (width - 20, top_y + 48)], fill=(150, 18, 22), width=1)
        content_top = top_y + 56

    elif outlet == "The Wall Street Journal":
        f_mast = _newspaper_font("timesbd.ttf", 26)
        draw.text((width // 2, top_y + 12), "THE WALL STREET JOURNAL.", font=f_mast, fill=(20, 20, 20), anchor="mm")
        draw.line([(20, top_y + 26), (width - 20, top_y + 26)], fill=(30, 30, 30), width=2)
        draw.line([(20, top_y + 29), (width - 20, top_y + 29)], fill=(80, 80, 80), width=1)
        draw.text((22, top_y + 36), f"VOL. CCLXXIV NO. 92 · {date_str}", font=f_meta, fill=(60, 60, 60))
        draw.text((width - 22, top_y + 36), "INFORME ESPECIAL DE INVESTIGACIÓN", font=f_meta, fill=(60, 60, 60), anchor="ra")
        draw.line([(20, top_y + 48), (width - 20, top_y + 48)], fill=(30, 30, 30), width=1)
        content_top = top_y + 56

    elif outlet == "The New York Times":
        f_mast = _newspaper_font("timesbd.ttf", 28)
        draw.text((width // 2, top_y + 12), "The New York Times", font=f_mast, fill=(15, 15, 15), anchor="mm")
        draw.line([(20, top_y + 26), (width - 20, top_y + 26)], fill=(30, 30, 30), width=2)
        draw.text((22, top_y + 34), f"EDICIÓN ESPECIAL INVESTIGATIVA · {date_str}", font=f_meta, fill=(70, 70, 70))
        draw.text((width - 22, top_y + 34), "SECCIÓN INVESTIGACIÓN", font=f_meta, fill=(70, 70, 70), anchor="ra")
        draw.line([(20, top_y + 46), (width - 20, top_y + 46)], fill=(30, 30, 30), width=1)
        content_top = top_y + 54

    elif outlet == "Bloomberg":
        draw.rectangle([20, top_y + 6, 20 + 130, top_y + 28], fill=(15, 20, 30))
        draw.text((26, top_y + 8), "Bloomberg", font=_font("Montserrat.ttf", 15), fill=(255, 255, 255))
        draw.text((160, top_y + 11), f"MERCADOS & LITIGIOS · {date_str}", font=f_meta, fill=(50, 50, 50))
        draw.line([(20, top_y + 34), (width - 20, top_y + 34)], fill=(220, 120, 20), width=2)
        content_top = top_y + 44

    elif outlet == "Reuters":
        draw.ellipse([20, top_y + 8, 36, top_y + 24], fill=(220, 40, 30))
        draw.text((42, top_y + 8), "REUTERS", font=_font("Montserrat.ttf", 15), fill=(20, 20, 20))
        draw.text((130, top_y + 11), f"DESPACHO DE INVESTIGACIÓN · {date_str}", font=f_meta, fill=(60, 60, 60))
        draw.line([(20, top_y + 34), (width - 20, top_y + 34)], fill=(220, 40, 30), width=2)
        content_top = top_y + 44

    elif outlet == "Department of Justice":
        draw.rectangle([20, top_y + 6, width - 20, top_y + 30], fill=(20, 30, 48))
        draw.text((width // 2, top_y + 12), "DEPARTAMENTO DE JUSTICIA DE EE.UU. · COMUNICADO OFICIAL", font=_font("Montserrat.ttf", 11), fill=(240, 240, 240), anchor="mm")
        draw.text((22, top_y + 36), "OFICINA DE ASUNTOS PÚBLICOS · DIFUSIÓN INMEDIATA", font=f_meta, fill=(60, 60, 60))
        draw.text((width - 22, top_y + 36), f"{date_str}", font=f_meta, fill=(60, 60, 60), anchor="ra")
        draw.line([(20, top_y + 48), (width - 20, top_y + 48)], fill=(20, 30, 48), width=1)
        content_top = top_y + 56

    else: # Otro medio real VERIFICADO (ej. cita de Wikipedia): se imprime su nombre auténtico
        f_mast = _newspaper_font("timesbd.ttf", 26 if len(outlet) <= 22 else 18)
        draw.text((width // 2, top_y + 12), outlet.upper()[:34], font=f_mast, fill=(35, 25, 20), anchor="mm")
        draw.line([(20, top_y + 26), (width - 20, top_y + 26)], fill=(60, 40, 30), width=2)
        draw.text((22, top_y + 34), f"{date_str}", font=f_meta, fill=(70, 50, 40))
        draw.text((width - 22, top_y + 34), "FUENTE CITADA", font=f_meta, fill=(70, 50, 40), anchor="ra")
        draw.line([(20, top_y + 46), (width - 20, top_y + 46)], fill=(60, 40, 30), width=1)
        content_top = top_y + 54

    # 2. Titular principal en tipografía de prensa
    hl_font_size = 23 if len(headline) < 45 else (19 if len(headline) < 70 else 16)
    f_hl = _newspaper_font("timesbd.ttf", hl_font_size)

    lines = textwrap.wrap(headline.upper(), width=36 if hl_font_size >= 21 else 44)
    cur_y = content_top + 6
    for line in lines[:3]:
        draw.text((22, cur_y), line, font=f_hl, fill=(15, 15, 15))
        cur_y += hl_font_size + 4

    draw.line([(20, cur_y + 2), (width - 20, cur_y + 2)], fill=(120, 115, 105), width=1)
    cur_y += 10

    # 3. Columnas con foto y texto denso
    col_w = (width - 50) // 2
    photo_w = col_w - 10
    photo_h = min(120, height - cur_y - 25)

    if photo_img is not None and photo_h > 40:
        try:
            # Redimensionar foto y aplicar semitono B&W
            im_cv = cv2.resize(photo_img, (photo_w, photo_h))
            if len(im_cv.shape) == 3:
                im_cv = cv2.cvtColor(im_cv, cv2.COLOR_BGR2GRAY)
            # Trama de semitono
            for py in range(0, photo_h, 2):
                im_cv[py, :] = np.clip(im_cv[py, :].astype(np.int16) - 25, 0, 255).astype(np.uint8)
            photo_rgb = cv2.cvtColor(im_cv, cv2.COLOR_GRAY2RGB)
            img.paste(Image.fromarray(photo_rgb), (20, cur_y))
            draw.rectangle([20, cur_y, 20 + photo_w, cur_y + photo_h], outline=(50, 45, 40), width=1)
            draw.text((20, cur_y + photo_h + 3), "Fig 1. Imagen de archivo.", font=f_caption, fill=(70, 70, 70))
        except Exception:
            pass

    # Columna de texto a la derecha: textura tipográfica neutra (líneas grises), sin afirmar hechos inventados
    body_x = 20 + col_w + 10
    body_max_w = width - body_x - 22
    txt_y = cur_y + 2
    rng_body = np.random.RandomState(int(abs(hash(headline)) % 99991))
    while txt_y < height - 18:
        frac = 1.0 if rng_body.rand() > 0.18 else rng_body.uniform(0.45, 0.8)
        draw.line([(body_x, txt_y), (body_x + int(body_max_w * frac), txt_y)], fill=(150, 146, 138), width=3)
        txt_y += 9

    # Línea divisoria entre columnas
    draw.line([(20 + col_w, cur_y), (20 + col_w, height - 15)], fill=(180, 175, 165), width=1)

    return img


def _rotate_and_shadow(card_img: Image.Image, angle: float) -> tuple[Image.Image, int, int]:
    """Rota la tarjeta y genera una sombra suave multicapa ultra-realista."""
    # Convertir a RGBA
    card_rgba = card_img.convert("RGBA")
    cw, ch = card_rgba.size

    # Crear sombra
    pad = 50
    shadow_base = Image.new("RGBA", (cw + pad*2, ch + pad*2), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow_base)
    s_draw.rectangle([pad + 8, pad + 14, pad + cw + 8, pad + ch + 14], fill=(0, 0, 0, 140))
    shadow_blur = shadow_base.filter(ImageFilter.GaussianBlur(16))

    # Pegar tarjeta sobre la sombra
    composite = shadow_blur.copy()
    composite.paste(card_rgba, (pad, pad), card_rgba)

    # Rotar suavemente
    rotated = composite.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    return rotated, rotated.width, rotated.height


def render_press_collage_shot(spec: dict, out_mp4: Path, duration: float = 4.2,
                              bg_image: Path | None = None) -> Path:
    """Renderiza el Muro Flotante de Noticias Reales (Press Collage) estilo Fincher / Magnates:
    - 3 recortes de prensa auténticos de medios de élite (WSJ, Reuters, NYT, Bloomberg, DOJ).
    - Rotación tridimensional suave y perspectiva con sombras profundas.
    - Barrido dinámico de resaltador amarillo sobre palabras clave del titular principal.
    - Sello rojo de impacto forense 'EVIDENCE // EXHIBIT A'.
    """
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    # Extraer titulares del spec (o banco de noticias reales)
    clippings_data = spec.get("clippings", [])
    real_news_pool = spec.get("real_news") or []
    if not real_news_pool and spec.get("work_dir"):
        rn_file = Path(spec["work_dir"]) / "real_news.json"
        if rn_file.exists():
            try:
                import json
                with open(rn_file, "r", encoding="utf-8") as f:
                    real_news_pool = json.load(f)
            except Exception:
                pass

    if not clippings_data and real_news_pool:
        # Extraer 3 noticias reales de distintos medios para el collage
        angles = [-3.5, 3.0, -0.8]
        main_cands = [n for n in real_news_pool if n.get("is_main") or any(k in n.get("outlet", "").lower() for k in ("justice", "commission", "sec"))]
        other_cands = [n for n in real_news_pool if n not in main_cands]

        c0 = other_cands[0] if other_cands else real_news_pool[0]
        c1 = other_cands[1] if len(other_cands) > 1 else (real_news_pool[1] if len(real_news_pool) > 1 else c0)
        c2 = main_cands[0] if main_cands else (real_news_pool[2] if len(real_news_pool) > 2 else c0)

        def _card(c, default_outlet, default_date, angle, is_main=False):
            d = {"outlet": c.get("outlet", default_outlet), "headline": c.get("headline", ""), "date": c.get("date", default_date),
                 "angle": angle, "source_url": c.get("source_url", ""), "verified": c.get("verified", False)}
            if is_main:
                d["is_main"] = True
            return d

        clippings_data = [
            _card(c0, "The Wall Street Journal", "EDICIÓN ESPECIAL", angles[0]),
            _card(c1, "Bloomberg", "INFORME ESPECIAL", angles[1]),
            _card(c2, "Department of Justice", "EXPEDIENTE OFICIAL", angles[2], is_main=True),
        ]

    if not clippings_data:
        main_hl = spec.get("headline") or spec.get("text") or "EXPEDIENTE JUDICIAL DESCLASIFICADO"
        entity = spec.get("entity", "CASO CORPORATIVO")
        clippings_data = [
            {"outlet": "The Wall Street Journal", "headline": f"INVESTIGACIÓN: {entity.upper()} ANTE UN ESCRUTINIO HISTÓRICO", "date": "14 DE SEPTIEMBRE", "angle": -3.5},
            {"outlet": "Bloomberg", "headline": f"ESTRANGULAMIENTO REGULATORIO: DENTRO DEL IMPERIO DE {entity.upper()}", "date": "02 DE OCTUBRE", "angle": 3.0},
            {"outlet": "Department of Justice", "headline": main_hl, "date": "24 DE OCTUBRE", "angle": -0.8, "is_main": True}
        ]

    # Cargar imagen real de archivo para usar en los recortes
    scene_photo = None
    real_photo_path = spec.get("real_photo") or spec.get("arch_file")
    if real_photo_path and Path(real_photo_path).exists():
        try:
            scene_photo = cv2.imread(str(real_photo_path))
        except Exception:
            pass
    if scene_photo is None and bg_image and bg_image.exists():
        try:
            scene_photo = cv2.imread(str(bg_image))
        except Exception:
            pass

    # Generar las tarjetas PIL
    cards = []
    for c_idx, cd in enumerate(clippings_data[:3]):
        w_card = 820 if cd.get("is_main") else 720
        h_card = 460 if cd.get("is_main") else 380
        c_img = _draw_newspaper_clipping(
            width=w_card,
            height=h_card,
            outlet=cd.get("outlet", "The Wall Street Journal"),
            headline=cd.get("headline", "INVESTIGACIÓN DE ÚLTIMA HORA"),
            date_str=cd.get("date", "EDICIÓN ESPECIAL"),
            photo_img=scene_photo if cd.get("is_main") or c_idx == 0 else None,
            source_item=cd
        )
        rot_img, rw, rh = _rotate_and_shadow(c_img, cd.get("angle", 0.0))
        cards.append({
            "img": rot_img,
            "w": rw,
            "h": rh,
            "angle": cd.get("angle", 0.0),
            "is_main": cd.get("is_main", False),
            "outlet": cd.get("outlet"),
            "headline": cd.get("headline")
        })

    # Coordenadas base de las 3 tarjetas en pantalla (1920x1080)
    # Card 0 (Arriba-Izquierda / WSJ)
    # Card 1 (Abajo-Derecha / Bloomberg)
    # Card 2 (Centro / DOJ Héroe al frente)
    coords = [
        {"base_x": 420, "base_y": 360, "entry_delay": 0.0},
        {"base_x": 1460, "base_y": 720, "entry_delay": 0.25},
        {"base_x": 960, "base_y": 550, "entry_delay": 0.45}
    ]

    enc = _encoder(out_mp4)

    # Preparar sello rojo 'EVIDENCIA'
    stamp_w, stamp_h = 320, 90
    stamp_img = Image.new("RGBA", (stamp_w, stamp_h), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(stamp_img)
    s_draw.rectangle([4, 4, stamp_w - 4, stamp_h - 4], outline=RED_STAMP, width=5)
    s_draw.rectangle([10, 10, stamp_w - 10, stamp_h - 10], outline=RED_STAMP, width=2)
    s_font = _newspaper_font("timesbd.ttf", 26)
    s_draw.text((stamp_w // 2, stamp_h // 2), "EVIDENCIA // ANEXO A", font=s_font, fill=RED_STAMP, anchor="mm")
    stamp_rot = stamp_img.rotate(12.0, resample=Image.Resampling.BICUBIC, expand=True)

    for f_idx in range(n_frames):
        t = f_idx / float(FPS)
        # Zoom push-in lento general
        zoom = 1.0 + 0.035 * (t / max(0.1, duration))

        # 1. Fondo atmosférico
        bg = _create_moody_background(bg_image, t, duration)
        bg_pil = Image.fromarray(cv2.cvtColor(bg, cv2.COLOR_BGR2RGB))

        # 2. Componer las tarjetas con movimiento
        for i, card in enumerate(cards):
            coord = coords[i]
            t_rel = max(0.0, t - coord["entry_delay"])
            # Deslizamiento de entrada con inercia
            p_in = min(1.0, t_rel / 0.5)
            ease = 1.0 - (1.0 - p_in)**3

            # Desplazamiento sutil hacia su posición final
            offset_y = int(35.0 * (1.0 - ease))
            cx = coord["base_x"]
            cy = coord["base_y"] + offset_y

            # Ajustar por zoom general
            cx_z = int(W/2 + (cx - W/2) * zoom)
            cy_z = int(H/2 + (cy - H/2) * zoom)

            c_w, c_h = card["w"], card["h"]
            x_paste = cx_z - c_w // 2
            y_paste = cy_z - c_h // 2

            card_pil = card["img"]

            # Si es la tarjeta principal y ya entró, aplicar barrido de resaltador sobre el titular
            if card["is_main"] and t > 0.7:
                card_pil = card_pil.copy()
                hl_progress = min(1.0, (t - 0.7) / 0.8) # 0.8s de barrido fluido
                hw = int(320 * hl_progress)
                if hw > 10:
                    hl_layer = Image.new("RGBA", card_pil.size, (0, 0, 0, 0))
                    hld = ImageDraw.Draw(hl_layer)
                    # Posición exacta de la primera línea del titular en la tarjeta héroe
                    hl_box = [c_w // 2 - 220, c_h // 2 - 65, c_w // 2 - 220 + hw, c_h // 2 - 38]
                    hld.rectangle(hl_box, fill=(255, 235, 30, 140))
                    card_pil = Image.alpha_composite(card_pil, hl_layer)

            # Estampar sello 'EVIDENCE' a partir de t=1.2s con rotación e impacto
            if card["is_main"] and t > 1.2:
                t_stamp = t - 1.2
                scale_stamp = 1.3 - min(0.3, t_stamp / 0.12) if t_stamp < 0.12 else 1.0
                sw_cur, sh_cur = int(stamp_rot.width * scale_stamp), int(stamp_rot.height * scale_stamp)
                st_resized = stamp_rot.resize((sw_cur, sh_cur), Image.Resampling.BILINEAR)
                card_pil.paste(st_resized, (c_w - sw_cur - 25, 20), st_resized)

            bg_pil.paste(card_pil, (x_paste, y_paste), card_pil)

        frame_rgb = np.array(bg_pil)
        frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
        enc.stdin.write(frame_bgr.tobytes())

    enc.stdin.close()
    enc.wait()
    return out_mp4


def render_video_split_collage(video_paths: list[Path], out_mp4: Path, duration: float = 4.5,
                               title: str = "REGISTRO DOCUMENTAL MULTI-FUENTE",
                               labels: list[str] = None) -> Path:
    """Renderiza un collage de videos reales / stock multi-pantalla con timecodes tácticos y división broadcast."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    valid_vids = [Path(p) for p in video_paths if p and Path(p).exists()]
    caps = []
    for vp in valid_vids[:3]:
        suf = vp.suffix.lower()
        if suf in (".mp4", ".mov", ".mkv"):
            c = cv2.VideoCapture(str(vp))
            if c.isOpened():
                caps.append({"type": "video", "cap": c})
        else:
            im = cv2.imread(str(vp))
            if im is not None:
                caps.append({"type": "image", "img": im})

    # Si no hay fuentes, generar fallback noir
    if not caps:
        from modules.visual_fallback import cinematic_backdrop
        enc = _encoder(out_mp4)
        bg = cv2.cvtColor(cinematic_backdrop(W, H), cv2.COLOR_RGB2BGR)
        for _ in range(n_frames):
            enc.stdin.write(bg.tobytes())
        enc.stdin.close()
        enc.wait()
        return out_mp4

    # Diseño Split: 2-pantallas o 3-pantallas
    # Si tenemos 2 o más: Izquierda 60% (1152px), Derecha Arriba 40% (768x540), Derecha Abajo 40% (768x540)
    layout_3 = len(caps) >= 2
    enc = _encoder(out_mp4)

    f_badge = _font("Montserrat.ttf", 16)
    f_tc = _font("Montserrat.ttf", 20)

    for f_idx in range(n_frames):
        t = f_idx / float(FPS)
        canvas = np.zeros((H, W, 3), dtype=np.uint8)

        # Leer frames
        frames = []
        for src in caps:
            if src["type"] == "video":
                ret, frm = src["cap"].read()
                if not ret or frm is None:
                    src["cap"].set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frm = src["cap"].read()
                frames.append(frm if ret and frm is not None else np.zeros((H, W, 3), dtype=np.uint8))
            else:
                frames.append(src["img"])

        # Renderizar mosaico
        if layout_3:
            # 1. Panel Izquierdo Principal (1140 x 1080)
            f0 = cv2.resize(frames[0], (1140, 1080))
            canvas[:, :1140] = f0

            # 2. Panel Derecho Superior (780 x 536)
            f1_src = frames[1] if len(frames) > 1 else frames[0]
            f1 = cv2.resize(f1_src, (780, 536))
            canvas[:536, 1140:] = f1

            # 3. Panel Derecho Inferior (780 x 536)
            f2_src = frames[2] if len(frames) > 2 else (frames[0] if len(frames) == 1 else frames[1])
            f2 = cv2.resize(f2_src, (780, 536))
            canvas[544:, 1140:] = f2

            # Líneas divisorias doradas / ámbar
            canvas[:, 1138:1142] = [20, 160, 212]  # BGR dorado
            canvas[536:544, 1140:] = [20, 160, 212]

        else:
            # Pantalla completa con marco de supervisión táctica
            f0 = cv2.resize(frames[0], (W, H))
            canvas = f0

        # Dibujar marcas de tiempo y etiquetas de vigilancia con PIL
        img_pil = Image.fromarray(cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(img_pil)

        # Badges tácticos
        # REC parpadeante
        rec_dot_color = (240, 40, 30) if int(t * 2) % 2 == 0 else (120, 20, 20)
        draw.ellipse([45, 45, 65, 65], fill=rec_dot_color)
        draw.text((75, 43), "● REC  00:18:24:12", font=f_tc, fill=(240, 240, 240))

        # Etiqueta de la fuente
        lbl1 = labels[0] if labels and len(labels) > 0 else "FUENTE: ARCHIVO JUDICIAL / NOTICIAS REALES"
        draw.text((45, H - 70), lbl1, font=f_badge, fill=(212, 160, 23))

        if layout_3:
            lbl2 = labels[1] if labels and len(labels) > 1 else "REGISTRO B: OPERACIONES"
            draw.text((1160, 45), lbl2, font=f_badge, fill=(200, 200, 200))

            lbl3 = labels[2] if labels and len(labels) > 2 else "REGISTRO C: PERITAJE FINANCIERO"
            draw.text((1160, 565), lbl3, font=f_badge, fill=(200, 200, 200))

        # Título superior central
        draw.text((W // 2, 45), title.upper(), font=f_badge, fill=(240, 240, 240), anchor="ma")

        bgr_frame = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
        enc.stdin.write(bgr_frame.tobytes())

    for c in caps:
        if c["type"] == "video":
            c["cap"].release()

    enc.stdin.close()
    enc.wait()
    return out_mp4


def render_forensic_dossier_shot(spec: dict, out_mp4: Path, duration: float = 4.0,
                                 bg_image: Path | None = None) -> Path:
    """Renderiza un Expediente Forense Desclasificado (Dossier con barras de censura que se revelan)."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    entity = str(spec.get("entity") or "INVESTIGACIÓN OFICIAL").upper()
    headline = str(spec.get("headline") or "EXPEDIENTE JUDICIAL CLASIFICADO").upper()

    enc = _encoder(out_mp4)

    f_title = _newspaper_font("timesbd.ttf", 36)
    f_sub = _newspaper_font("times.ttf", 16)
    f_stamp = _newspaper_font("timesbd.ttf", 32)
    f_meta = _font("Montserrat.ttf", 13)

    for f_idx in range(n_frames):
        t = f_idx / float(FPS)
        zoom = 1.0 + 0.04 * (t / max(0.1, duration))

        bg = _create_moody_background(bg_image, t, duration)
        img_pil = Image.fromarray(cv2.cvtColor(bg, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(img_pil)

        # Carpeta manila / expediente en el centro
        dw, dh = int(1240 * zoom), int(760 * zoom)
        dx0, dy0 = (W - dw) // 2, (H - dh) // 2

        # Sombra
        draw.rectangle([dx0 + 15, dy0 + 20, dx0 + dw + 15, dy0 + dh + 20], fill=(5, 5, 5))
        # Carpeta manila oscura
        draw.rectangle([dx0, dy0, dx0 + dw, dy0 + dh], fill=(225, 215, 195), outline=(60, 50, 40), width=3)
        # Borde de expediente
        draw.line([(dx0 + 40, dy0 + 90), (dx0 + dw - 40, dy0 + 90)], fill=(80, 70, 60), width=2)

        # Membrete propio del canal (sin imitar organismos oficiales)
        from modules.editorial_integrity import HOUSE_MASTHEAD, HOUSE_KICKER, guess_lang
        _lang = guess_lang(headline)
        draw.text((dx0 + 50, dy0 + 40), f"{HOUSE_MASTHEAD[_lang]} · EXPEDIENTE DE INVESTIGACIÓN", font=f_meta, fill=(60, 50, 40))
        draw.text((dx0 + dw - 50, dy0 + 40), "ARCHIVO RESERVADO", font=f_meta, fill=RED_STAMP, anchor="ra")

        # Título del caso
        draw.text((dx0 + 50, dy0 + 120), f"CASO: {entity}", font=f_title, fill=(20, 20, 20))
        draw.text((dx0 + 50, dy0 + 175), headline[:75], font=f_sub, fill=(50, 50, 50))

        # Foto de evidencia grapada / con clip al expediente
        real_photo_path = spec.get("real_photo") or spec.get("arch_file")
        if real_photo_path and Path(real_photo_path).exists():
            try:
                ev_photo = cv2.imread(str(real_photo_path))
                if ev_photo is not None:
                    pw, ph = 230, 150
                    from modules.visual_fallback import smart_fit
                    ev_resized = smart_fit(ev_photo, pw, ph)
                    ev_gray = cv2.cvtColor(ev_resized, cv2.COLOR_BGR2GRAY)
                    ev_rgb = cv2.cvtColor(ev_gray, cv2.COLOR_GRAY2RGB)
                    px, py = dx0 + dw - pw - 60, dy0 + 195
                    # Marco polaroid de papel fotográfico
                    draw.rectangle([px - 6, py - 6, px + pw + 6, py + ph + 24], fill=(245, 245, 240), outline=(80, 70, 60), width=1)
                    img_pil.paste(Image.fromarray(ev_rgb), (px, py))
                    f_cap = _newspaper_font("timesi.ttf", 9)
                    draw.text((px, py + ph + 4), "EVIDENCIA FOTOGRÁFICA // ANEXO A", font=f_cap, fill=(50, 50, 50))
                    # Clip plateado metálico dibujado en esquina superior
                    draw.line([(px + 15, py - 12), (px + 15, py + 18)], fill=(160, 165, 170), width=3)
                    draw.arc([px + 15, py - 16, px + 27, py - 4], start=180, end=0, fill=(160, 165, 170), width=3)
                    draw.line([(px + 27, py - 12), (px + 27, py + 12)], fill=(160, 165, 170), width=3)
            except Exception:
                pass

        # Líneas de expediente con barras de censura negras
        y_lines = dy0 + 240
        real_summary = spec.get("summary") or spec.get("docket")
        if real_summary:
            dummy_clauses = [
                f"CLÁUSULA 01: Referencia editorial — {HOUSE_MASTHEAD[_lang]}.",
                f"CLÁUSULA 02: {str(real_summary)[:95]}",
                "CLÁUSULA 03: Investigadores documentaron comunicaciones ejecutivas y registros contables."
            ]
        else:
            dummy_clauses = [
                "CLÁUSULA 01: Se constató la existencia de pagos confidenciales no declarados ante las autoridades.",
                "CLÁUSULA 02: Los reportes internos fueron modificados sistemáticamente antes de la auditoría regulatoria.",
                "CLÁUSULA 03: Testimonios protegidos confirman acuerdos para bloquear competidores directos en la región."
            ]
        for cl_idx, cl in enumerate(dummy_clauses):
            draw.text((dx0 + 50, y_lines), cl, font=f_sub, fill=(40, 40, 40))
            # Barra de censura negra en la cláusula 2 que se retira lentamente a partir de t=1.2s
            if cl_idx == 1:
                wipe = min(1.0, max(0.0, (t - 1.2) / 1.0))
                bar_len = int(500 * (1.0 - wipe))
                if bar_len > 0:
                    draw.rectangle([dx0 + 50, y_lines - 2, dx0 + 50 + bar_len, y_lines + 22], fill=(15, 15, 15))
            y_lines += 55

        # Sello rojo 'DESCLASIFICADO' o 'CONFIDENCIAL'
        if t > 0.6:
            draw.text((dx0 + dw - 240, dy0 + 130), "CONFIDENCIAL", font=f_stamp, fill=RED_STAMP)
            draw.rectangle([dx0 + dw - 260, dy0 + 115, dx0 + dw - 15, dy0 + 175], outline=RED_STAMP, width=3)

        bgr_frame = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
        enc.stdin.write(bgr_frame.tobytes())

    enc.stdin.close()
    enc.wait()
    return out_mp4


def render_breaking_news_digital_shot(spec: dict, out_mp4: Path, duration: float = 4.0,
                                      bg_image: Path | None = None) -> Path:
    """Renderiza una Alerta Digital de Última Hora (Breaking News) estilo cadena financiera global (CNBC / Bloomberg / HBO).
    Fondo iluminado y nítido, monitor central de evidencia fotográfica de archivo, zócalo broadcast y cinta de teletipo.
    CERO PANTALLAS NEGRAS.
    """
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    entity = str(spec.get("entity") or "INVESTIGACIÓN EN CURSO").upper()
    headline = str(spec.get("headline") or "DESPLOME FINANCIERO Y ACCIONES LEGALES").upper()
    ticker = spec.get("ticker", f"{entity} // REGLAMENTACIÓN FEDERAL // MERCADOS EN ALERTA // ARCHIVO CERTIFICADO")
    date_str = str(spec.get("date") or "ARCHIVO HISTÓRICO").upper()
    summary_raw = str(spec.get("summary") or "SUBASTA JUDICIAL Y LIQUIDACIÓN DE ACTIVOS").strip()

    # Resolver foto de archivo para el monitor central de emisión
    photo_file = None
    for cand in [
        spec.get("real_photo"),
        spec.get("arch_file"),
        spec.get("img"),
        spec.get("photo_file"),
        bg_image
    ]:
        if cand and Path(cand).exists() and Path(cand).stat().st_size > 2000:
            photo_file = Path(cand)
            break

    # Si no se pasó bg_image explícito pero tenemos photo_file, usarlo para fondo bokeh iluminado
    if (not bg_image or not Path(bg_image).exists()) and photo_file:
        bg_image = photo_file

    enc = _encoder(out_mp4)

    f_live = _font("Montserrat-Bold.ttf", 17)
    f_chan = _font("Montserrat-Bold.ttf", 23)
    f_hl = _font("BebasNeue.ttf", 46)
    f_sub = _font("Montserrat.ttf", 19)
    f_tick = _font("Montserrat-Bold.ttf", 16)
    f_meta = _font("Montserrat-Bold.ttf", 14)
    f_card_sub = _font("Montserrat.ttf", 16)

    # Dimensiones del monitor central broadcast
    mw, mh = 1140, 580
    mx0 = (W - mw) // 2
    my0 = 85

    for f_idx in range(n_frames):
        t = f_idx / float(FPS)

        bg = _create_moody_background(bg_image, t, duration)
        img_pil = Image.fromarray(cv2.cvtColor(bg, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(img_pil)

        # 1. Barra superior: Emisora financiera global
        draw.rectangle([0, 0, W, 52], fill=(10, 12, 18))
        draw.text((45, 15), "GLOBAL FINANCIAL NETWORK // DESPACHO ESPECIAL DE INVESTIGACIÓN", font=f_live, fill=(230, 235, 245))
        draw.text((W - 45, 15), f"SEÑAL VÍA SATÉLITE · {date_str[:25]}", font=f_live, fill=(230, 180, 40), anchor="ra")
        draw.line([(0, 52), (W, 52)], fill=(55, 70, 95), width=2)

        # 2. Central Media Monitor (Ventana de emisión broadcast de archivo)
        # Sombra proyectada
        draw.rectangle([mx0 + 12, my0 + 14, mx0 + mw + 12, my0 + mh + 14], fill=(6, 8, 12))
        # Bezel exterior del monitor
        draw.rectangle([mx0, my0, mx0 + mw, my0 + mh], fill=(16, 20, 28), outline=(60, 80, 110), width=2)

        # Contenido visual del monitor
        if photo_file and photo_file.exists():
            p_raw = cv2.imread(str(photo_file))
            if p_raw is not None and p_raw.size > 0:
                pw, ph = mw - 16, mh - 50
                p_zoom = 1.0 + 0.02 * (t / max(1.0, duration))
                p_cw, p_ch = int(pw / p_zoom), int(ph / p_zoom)
                p_resized = cv2.resize(p_raw, (pw, ph))
                p_x0, p_y0 = (pw - p_cw) // 2, (ph - p_ch) // 2
                p_crop = p_resized[p_y0:p_y0+p_ch, p_x0:p_x0+p_cw]
                p_final = cv2.resize(p_crop, (pw, ph))
                p_rgb = cv2.cvtColor(p_final, cv2.COLOR_BGR2RGB)
                img_pil.paste(Image.fromarray(p_rgb), (mx0 + 8, my0 + 42))
        else:
            # Fallback procedimental si no hay foto: Tarjeta de expediente financiero
            draw.rectangle([mx0 + 8, my0 + 42, mx0 + mw - 8, my0 + mh - 8], fill=(22, 28, 40))
            draw.text((mx0 + 40, my0 + 90), f"EXPEDIENTE FINANCIERO // {entity}", font=f_chan, fill=(230, 180, 40))
            draw.line([(mx0 + 40, my0 + 130), (mx0 + mw - 40, my0 + 130)], fill=(70, 90, 120), width=2)
            lines_doss = textwrap.wrap(summary_raw, width=70)
            for d_idx, dl in enumerate(lines_doss[:4]):
                draw.text((mx0 + 40, my0 + 160 + d_idx * 35), dl, font=f_card_sub, fill=(220, 225, 235))

        # Barra superior del monitor central
        draw.rectangle([mx0, my0, mx0 + mw, my0 + 40], fill=(14, 18, 26))
        # Indicador de transmisión satélite
        draw.ellipse([mx0 + 18, my0 + 14, mx0 + 30, my0 + 26], fill=(235, 45, 45))
        draw.text((mx0 + 38, my0 + 11), "SEÑAL ARCHIVADA // SATÉLITE 04", font=f_meta, fill=(235, 240, 250))
        draw.text((mx0 + mw - 20, my0 + 11), f"DOCUMENTACIÓN JUDICIAL · {date_str[:20]}", font=f_meta, fill=(230, 180, 40), anchor="ra")

        # Retículas angulares doradas broadcast HUD
        bracket_len = 24
        # Superior Izquierda
        draw.line([(mx0 + 8, my0 + 42), (mx0 + 8 + bracket_len, my0 + 42)], fill=(230, 180, 40), width=2)
        draw.line([(mx0 + 8, my0 + 42), (mx0 + 8, my0 + 42 + bracket_len)], fill=(230, 180, 40), width=2)
        # Superior Derecha
        draw.line([(mx0 + mw - 8, my0 + 42), (mx0 + mw - 8 - bracket_len, my0 + 42)], fill=(230, 180, 40), width=2)
        draw.line([(mx0 + mw - 8, my0 + 42), (mx0 + mw - 8, my0 + 42 + bracket_len)], fill=(230, 180, 40), width=2)
        # Inferior Izquierda
        draw.line([(mx0 + 8, my0 + mh - 8), (mx0 + 8 + bracket_len, my0 + mh - 8)], fill=(230, 180, 40), width=2)
        draw.line([(mx0 + 8, my0 + mh - 8), (mx0 + 8, my0 + mh - 8 - bracket_len)], fill=(230, 180, 40), width=2)
        # Inferior Derecha
        draw.line([(mx0 + mw - 8, my0 + mh - 8), (mx0 + mw - 8 - bracket_len, my0 + mh - 8)], fill=(230, 180, 40), width=2)
        draw.line([(mx0 + mw - 8, my0 + mh - 8), (mx0 + mw - 8, my0 + mh - 8 - bracket_len)], fill=(230, 180, 40), width=2)

        # 3. Badge de BREAKING NEWS parpadeante
        b_flash = (225, 30, 30) if int(t * 3) % 2 == 0 else (175, 20, 20)
        draw.rectangle([80, H - 255, 350, H - 200], fill=b_flash)
        draw.text((215, H - 238), "ÚLTIMA HORA", font=f_chan, fill=(255, 255, 255), anchor="mm")

        # 4. Zócalo / Lower Third principal
        draw.rectangle([80, H - 200, W - 80, H - 85], fill=(13, 17, 24), outline=(50, 65, 85), width=2)
        draw.line([(80, H - 200), (W - 80, H - 200)], fill=(230, 180, 40), width=3)

        # Titular auto-ajustado y legible
        if len(headline) > 58:
            lines = textwrap.wrap(headline, width=54)
            draw.text((110, H - 180), lines[0], font=f_hl, fill=(250, 245, 235))
            if len(lines) > 1:
                draw.text((110, H - 138), lines[1], font=f_hl, fill=(250, 245, 235))
        else:
            draw.text((110, H - 180), headline, font=f_hl, fill=(250, 245, 235))
            sub_txt = f"CASO: {entity} · {summary_raw[:85]}"
            draw.text((110, H - 122), sub_txt, font=f_sub, fill=(230, 180, 40))

        # 5. Ticker inferior continuo
        draw.rectangle([0, H - 55, W, H], fill=(8, 10, 14))
        scroll_x = int((t * 85) % 800)
        ticker_text = f"// {ticker} // ARCHIVO CERTIFICADO DISPONIBLE // MERCADOS EN ALERTA " * 3
        draw.text((45 - scroll_x, H - 40), ticker_text, font=f_tick, fill=(215, 220, 230))

        bgr_frame = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
        enc.stdin.write(bgr_frame.tobytes())

    enc.stdin.close()
    enc.wait()
    return out_mp4


def get_contextual_clippings_for_scene(topic_title: str,
                                       scene: dict,
                                       scene_idx: int = 1) -> list[dict]:
    """Genera 3 recortes de prensa realistas, específicos y periodísticos para la escena,
    evitando totalmente textos genéricos o vacíos.
    """
    entity = scene.get("archive_entity") or scene.get("entity") or ""
    text_overlay = scene.get("text_overlay") or ""
    vis_desc = scene.get("visual_description") or ""

    # Extraer palabras clave del tema
    topic_clean = topic_title.replace("Bailarinas, Sobornos y Fentanilo:", "").replace("El Crimen de Insys", "Insys").strip()

    # Tarjetas de ANÁLISIS PROPIO (sin atribuir a medios reales ni inventar acusaciones o fechas)
    from modules.editorial_integrity import HOUSE_MASTHEAD, HOUSE_DATE
    house = HOUSE_MASTHEAD["es"]
    subject = (entity or topic_clean).upper()
    angles_pool = [-3.2, 2.8, -2.0, 3.5, -0.8, 2.2]
    a1 = angles_pool[(scene_idx * 2) % len(angles_pool)]
    a2 = angles_pool[(scene_idx * 2 + 1) % len(angles_pool)]

    if text_overlay and len(str(text_overlay)) > 6 and str(text_overlay).lower() not in ("null", "none"):
        hl_main = str(text_overlay).upper()
    else:
        hl_main = f"ANÁLISIS: LA ESTRATEGIA QUE CONVIRTIÓ A {subject} EN UN IMPERIO"

    hl_1 = f"EL MODELO DE NEGOCIO DE {subject}, PIEZA A PIEZA"
    hl_2 = f"LAS DECISIONES QUE MARCARON EL RUMBO DE {subject}"

    return [
        {"outlet": house, "headline": hl_1, "date": HOUSE_DATE["es"], "angle": a1},
        {"outlet": house, "headline": hl_2, "date": HOUSE_DATE["es"], "angle": a2},
        {"outlet": house, "headline": hl_main, "date": HOUSE_DATE["es"], "angle": -0.8, "is_main": True}
    ]

