"""Generador de Miniaturas YouTube de Alto CTR Master-Grade (1920x1080 / 16:9 Full HD).
Implementa arquitectura visual estilo @MagnatesMedia, Johnny Harris y pósters de cine:
- Composición narrativa real del tema (duelo de protagonistas reales, máquinas icónicas, antes/después).
- Tipografía 3D en el tercio inferior (Y=820..1020) para NUNCA tapar rostros ni vehículos centrales.
- 3 Arquetipos A/B/C genuinamente distintos por documental:
  * MINIATURA_A: Duelo Cara a Cara (Protagonistas Reales + Choque de Imperios + Cita/Insulto Histórico).
  * MINIATURA_B: Choque Frontal de Leyendas (Escena Héroe 16:9 + Medallones de Protagonistas + Gancho de Venganza).
  * MINIATURA_C: Contraste de Origen a Imperio (Antes vs Después + Gancho de Error Multimillonario).
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import math
import re
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FONTS_DIR = ROOT / "assets" / "fonts"
LOGOS_DIR = ROOT / "assets" / "logos"

WIDTH, HEIGHT = 1920, 1080


def get_font(size: int, font_name: str = "BebasNeue.ttf"):
    font_path = FONTS_DIR / font_name
    if not font_path.exists():
        for fallback in ["Montserrat-Bold.ttf", "Cinzel.ttf", "Montserrat.ttf"]:
            alt = FONTS_DIR / fallback
            if alt.exists():
                font_path = alt
                break
    try:
        return ImageFont.truetype(str(font_path), size)
    except Exception:
        return ImageFont.load_default()


def _smart_crop_pil(img: Image.Image, target_w: int, target_h: int, y_bias: float = 0.22, is_portrait: bool = False) -> Image.Image:
    """Recorta inteligentemente manteniendo proporción y eliminando barras borrosas 16:9 preexistentes en retratos."""
    img = img.convert("RGB")
    w, h = img.size
    if w == 0 or h == 0:
        return Image.new("RGB", (target_w, target_h), (14, 16, 24))
    # Si es un retrato que fue guardado en lienzo 16:9 con laterales borrosos, extraer primero el núcleo nítido central
    if is_portrait and w >= int(h * 1.45):
        import cv2
        arr = np.array(img)
        gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
        left_var = float(cv2.Laplacian(gray[:, :int(w * 0.22)], cv2.CV_64F).var())
        center_var = float(cv2.Laplacian(gray[:, int(w * 0.35):int(w * 0.65)], cv2.CV_64F).var())
        if center_var > left_var * 2.5:
            cx0, cx1 = int(w * 0.32), int(w * 0.68)
            img = img.crop((cx0, 0, cx1, h))
            w, h = img.size
    scale = max(target_w / w, target_h / h)
    nw = max(target_w, int(round(w * scale)))
    nh = max(target_h, int(round(h * scale)))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = max(0, (nw - target_w) // 2)
    y0 = max(0, int((nh - target_h) * y_bias))
    if is_portrait and nh > target_h:
        try:
            import cv2
            g_res = cv2.cvtColor(np.array(resized), cv2.COLOR_RGB2GRAY)
            faces = []
            for xml_name in ["haarcascade_frontalface_default.xml", "haarcascade_frontalface_alt2.xml", "haarcascade_profileface.xml"]:
                cascade = cv2.CascadeClassifier(cv2.data.haarcascades + xml_name)
                det = cascade.detectMultiScale(g_res, scaleFactor=1.08, minNeighbors=3, minSize=(50, 50))
                if len(det) > 0:
                    faces = det
                    break
            if len(faces) > 0:
                fx, fy, fw, fh = max(faces, key=lambda b: b[2] * b[3])
                eye_y = fy + int(fh * 0.42)
                desired_eye_y = int(target_h * 0.34)
                y0 = max(0, min(nh - target_h, eye_y - desired_eye_y))
                face_cx = fx + fw // 2
                x0 = max(0, min(nw - target_w, face_cx - target_w // 2))
        except Exception:
            pass
    return resized.crop((x0, y0, x0 + target_w, y0 + target_h))


def _apply_dramatic_grade(img: Image.Image, contrast: float = 1.24, saturation: float = 1.08) -> Image.Image:
    """Aplica gradación cinematográfica de alto impacto."""
    img = ImageEnhance.Contrast(img).enhance(contrast)
    img = ImageEnhance.Color(img).enhance(saturation)
    img = ImageEnhance.Sharpness(img).enhance(1.22)
    return img


def _apply_heavy_vignette(img: Image.Image, intensity: float = 0.35) -> Image.Image:
    """Viñeta suave que protege el brillo del centro y las etiquetas superiores."""
    w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w * 0.5) / (w * 0.78)) ** 2 + ((yy - h * 0.44) / (h * 0.72)) ** 2)
    vig = np.clip(1.0 - r * (0.28 * (intensity / 0.45)), 0.38, 1.0)
    bottom_dark = np.clip(((h - yy) / (h * 0.32)), 0.18, 1.0)
    combined = (vig * bottom_dark)[..., None]
    img_np = (np.array(img.convert("RGB"), dtype=np.float32) * combined).astype(np.uint8)
    return Image.fromarray(img_np)


def _apply_text_zone_gradient(img: Image.Image, side: str = "bottom") -> Image.Image:
    """Gradiente oscuro en el tercio inferior para que la tipografía 3D resalte sin tapar la escena central."""
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    if side == "bottom":
        start_y = int(h * 0.60)
        for y in range(start_y, h):
            progress = (y - start_y) / max(1, (h - start_y))
            alpha = int((progress ** 1.45) * 235)
            d.line([(0, y), (w, y)], fill=(4, 6, 12, alpha))
    elif side == "left":
        for x in range(0, w // 2):
            progress = 1.0 - (x / (w // 2))
            alpha = int(progress * progress * 190)
            d.line([(x, 0), (x, h)], fill=(4, 6, 12, alpha))

    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def _draw_accent_bar(draw: ImageDraw.ImageDraw, x: int, y: int, width: int, height: int, color: tuple):
    draw.rectangle([x, y, x + width, y + height], fill=color)


def _draw_power_text(draw: ImageDraw.ImageDraw, xy: tuple, text: str,
                     font: ImageFont.ImageFont, fill_color: tuple,
                     shadow_color: tuple = (0, 0, 0),
                     outline_width: int = 8, glow_color: tuple = None):
    """Renderiza texto con profundidad (mantenido para compatibilidad con shorts)."""
    x, y = xy
    for sx, sy in [(6, 8), (5, 7), (7, 9)]:
        draw.text((x + sx, y + sy), text, font=font, fill=(*shadow_color, 160))
    for ox in range(-outline_width, outline_width + 1, 2):
        for oy in range(-outline_width, outline_width + 1, 2):
            if abs(ox) + abs(oy) > 2:
                draw.text((x + ox, y + oy), text, font=font, fill=(*shadow_color, 255))
    if glow_color:
        for ox in range(-3, 4):
            for oy in range(-3, 4):
                draw.text((x + ox, y + oy), text, font=font, fill=(*glow_color, 80))
    draw.text((x, y), text, font=font, fill=fill_color)


def _draw_magnates_badge_pill(draw: ImageDraw.ImageDraw, xy: tuple, text: str,
                              font: ImageFont.ImageFont,
                              bg_color: tuple = (10, 10, 12),
                              text_color: tuple = (255, 215, 0),
                              border_color: tuple = (255, 215, 0, 245),
                              pad_x: int = 18, pad_y: int = 8,
                              radius: int = 4,
                              show_dot: bool = False,
                              dot_color: tuple = (255, 55, 55)):
    x, y = xy
    clean = text.strip().upper()
    bbox = font.getbbox(clean)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    extra_dot_pad = 28 if show_dot else 0
    rect = [x, y, x + tw + pad_x * 2 + extra_dot_pad, y + th + pad_y * 2]
    draw.rounded_rectangle([x + 3, y + 4, rect[2] + 3, rect[3] + 4], radius=radius, fill=(0, 0, 0, 210))
    draw.rounded_rectangle(rect, radius=radius, fill=(*bg_color, 250), outline=border_color, width=3)
    text_start_x = x + pad_x
    if show_dot:
        dot_cx = x + pad_x + 8
        dot_cy = y + (rect[3] - y) // 2
        draw.ellipse([dot_cx - 9, dot_cy - 9, dot_cx + 9, dot_cy + 9], fill=(*dot_color, 110))
        draw.ellipse([dot_cx - 5, dot_cy - 5, dot_cx + 5, dot_cy + 5], fill=(*dot_color, 255))
        text_start_x += 24
    draw.text((text_start_x, y + pad_y - bbox[1]), clean, font=font, fill=text_color)
    return rect


def _draw_status_badge_glass(draw: ImageDraw.ImageDraw, cx: int, y: int, text: str,
                             accent_color: str = "gold") -> tuple:
    """Pastilla Glassmorphism de máxima calidad visual con punto indicador iluminado."""
    font_badge = get_font(size=32, font_name="Montserrat-Bold.ttf")
    clean = text.strip().upper()
    bb = draw.textbbox((0, 0), clean, font=font_badge, stroke_width=1)
    tw = bb[2] - bb[0]
    pill_w = tw + 110
    pill_h = 56
    x = cx - (pill_w // 2)

    draw.rounded_rectangle([x - 3, y - 1, x + pill_w + 3, y + pill_h + 5], radius=24, fill=(0, 0, 0, 215))

    if accent_color == "gold":
        border_col = (255, 215, 0, 255)
        dot_col = (255, 50, 50)
    elif accent_color == "red":
        border_col = (255, 65, 55, 255)
        dot_col = (255, 215, 0)
    else:
        border_col = (80, 225, 255, 255)
        dot_col = (255, 60, 60)

    draw.rounded_rectangle([x, y, x + pill_w, y + pill_h], radius=22, fill=(10, 12, 18, 248),
                           outline=border_col, width=3)

    dot_cx = x + 36
    dot_cy = y + pill_h // 2
    draw.ellipse([dot_cx - 12, dot_cy - 12, dot_cx + 12, dot_cy + 12], fill=(*dot_col, 95))
    draw.ellipse([dot_cx - 7, dot_cy - 7, dot_cx + 7, dot_cy + 7], fill=(*dot_col, 255))

    draw.text((x + 60, y + 11), clean, font=font_badge, fill=(255, 255, 255, 255),
              stroke_width=1, stroke_fill=(255, 255, 255, 255))
    return (x, y, pill_w, pill_h)


def _draw_vs_medallion(draw: ImageDraw.ImageDraw, cx: int, cy: int, radius: int = 54):
    """Dibuja un medallón metálico 'VS' de alto impacto para duelos de marcas/protagonistas."""
    draw.ellipse([cx - radius - 6, cy - radius - 6, cx + radius + 6, cy + radius + 6], fill=(0, 0, 0, 225))
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=(16, 18, 24, 255),
                 outline=(255, 210, 45, 255), width=5)
    font_vs = get_font(68, "BebasNeue.ttf")
    bb = draw.textbbox((0, 0), "VS", font=font_vs)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.text((cx - tw // 2, cy - th // 2 - 8), "VS", font=font_vs, fill=(255, 220, 55, 255),
              stroke_width=2, stroke_fill=(0, 0, 0, 255))


def _compose_split_rivalry_canvas(left_portrait: Path, right_portrait: Path,
                                  bottom_clash_img: Path = None,
                                  left_label: str = "FERRARI",
                                  right_label: str = "LAMBORGHINI") -> Image.Image:
    """Arquetipo A: Duelo de Titanes (Retratos históricos reales nítidos arriba + Choque de superdeportivos abajo)."""
    canvas = Image.new("RGB", (WIDTH, HEIGHT), (10, 12, 18))
    half_w = WIDTH // 2

    if bottom_clash_img and bottom_clash_img.exists():
        top_h = 560
        lp = _smart_crop_pil(Image.open(left_portrait), half_w, top_h, y_bias=0.14, is_portrait=True)
        rp = _smart_crop_pil(Image.open(right_portrait), half_w, top_h, y_bias=0.45, is_portrait=True)

        lp_np = np.array(_apply_dramatic_grade(lp, 1.32, 0.35), dtype=np.float32)
        lp_np[..., 0] = np.clip(lp_np[..., 0] * 1.22 + 18, 0, 255)
        rp_np = np.array(_apply_dramatic_grade(rp, 1.32, 0.35), dtype=np.float32)
        rp_np[..., 0] = np.clip(rp_np[..., 0] * 1.15 + 14, 0, 255)
        rp_np[..., 1] = np.clip(rp_np[..., 1] * 1.08 + 8, 0, 255)

        top_band = np.zeros((top_h, WIDTH, 3), dtype=np.uint8)
        top_band[:, :half_w] = lp_np.astype(np.uint8)
        top_band[:, half_w:] = rp_np.astype(np.uint8)

        cars_bg = _smart_crop_pil(Image.open(bottom_clash_img), WIDTH, HEIGHT, y_bias=0.55)
        cars_np = np.array(_apply_dramatic_grade(cars_bg, 1.26, 1.18), dtype=np.float32)

        full_np = cars_np.copy()
        for y in range(top_h):
            if y < 340:
                alpha = 1.0
            else:
                alpha = max(0.0, 1.0 - (y - 340) / float(top_h - 340))
            full_np[y] = (top_band[y].astype(np.float32) * alpha + cars_np[y] * (1.0 - alpha))

        canvas = Image.fromarray(np.clip(full_np, 0, 255).astype(np.uint8))
    else:
        lp = _smart_crop_pil(Image.open(left_portrait), half_w, HEIGHT, y_bias=0.16, is_portrait=True)
        rp = _smart_crop_pil(Image.open(right_portrait), half_w, HEIGHT, y_bias=0.16, is_portrait=True)
        canvas.paste(_apply_dramatic_grade(lp, 1.28, 0.85), (0, 0))
        canvas.paste(_apply_dramatic_grade(rp, 1.28, 0.85), (half_w, 0))

    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    clash_end_y = 480 if (bottom_clash_img and bottom_clash_img.exists()) else 760
    for w_glow, a_glow in [(14, 55), (8, 130), (4, 255)]:
        d.line([(half_w, 0), (half_w, clash_end_y)], fill=(255, 210, 50, a_glow), width=w_glow)

    _draw_vs_medallion(d, half_w, 235, radius=54)

    font_tag = get_font(32, "Montserrat-Bold.ttf")
    if left_label:
        _draw_magnates_badge_pill(
            d, (42, 36), left_label, font_tag,
            bg_color=(28, 8, 10), text_color=(255, 245, 240),
            border_color=(255, 65, 55, 255), pad_x=22, pad_y=10, radius=10,
            show_dot=True, dot_color=(255, 50, 50)
        )
    if right_label:
        bb_r = font_tag.getbbox(right_label.upper())
        rw = (bb_r[2] - bb_r[0]) + 80
        _draw_magnates_badge_pill(
            d, (WIDTH - rw - 42, 36), right_label, font_tag,
            bg_color=(24, 20, 8), text_color=(255, 230, 80),
            border_color=(255, 215, 45, 255), pad_x=22, pad_y=10, radius=10,
            show_dot=True, dot_color=(255, 215, 45)
        )

    return Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")


def _compose_clean_showdown_canvas(hero_bg_path: Path,
                                    left_label: str = "FERRARI",
                                    right_label: str = "LAMBORGHINI",
                                    show_vs: bool = True) -> Image.Image:
    """Arquetipo Héroe Moderno: Escena 16:9 limpia de alto impacto (hiperautos/iconos modernos) + insignias superiores y medallón VS."""
    base = _smart_crop_pil(Image.open(hero_bg_path), WIDTH, HEIGHT, y_bias=0.38)
    base = _apply_dramatic_grade(base, contrast=1.22, saturation=1.16)
    rgba = base.convert("RGBA")
    d = ImageDraw.Draw(rgba)

    font_tag = get_font(34, "Montserrat-Bold.ttf")
    if left_label:
        _draw_magnates_badge_pill(
            d, (46, 38), left_label, font_tag,
            bg_color=(24, 8, 10), text_color=(255, 245, 240),
            border_color=(255, 65, 55, 255), pad_x=24, pad_y=11, radius=12,
            show_dot=True, dot_color=(255, 50, 50)
        )
    if right_label:
        bb_r = font_tag.getbbox(right_label.upper())
        rw = (bb_r[2] - bb_r[0]) + 84
        _draw_magnates_badge_pill(
            d, (WIDTH - rw - 46, 38), right_label, font_tag,
            bg_color=(24, 18, 8), text_color=(255, 230, 80),
            border_color=(255, 215, 45, 255), pad_x=24, pad_y=11, radius=12,
            show_dot=True, dot_color=(255, 215, 45)
        )
    if show_vs:
        _draw_vs_medallion(d, WIDTH // 2, 66, radius=46)
    return rgba.convert("RGB")


def _compose_before_after_canvas(split_bg_path: Path,
                                 left_tag: str = "1963: TRACTORES",
                                 right_tag: str = "HOY: IMPERIO V12") -> Image.Image:
    """Arquetipo C: Contraste narrativo Antes vs Después (Origen humilde vs Imperio hipermoderno)."""
    base = _smart_crop_pil(Image.open(split_bg_path), WIDTH, HEIGHT, y_bias=0.42)
    base = _apply_dramatic_grade(base, contrast=1.22, saturation=1.16)
    rgba = base.convert("RGBA")
    d = ImageDraw.Draw(rgba)

    half_w = WIDTH // 2
    for w_glow, a_glow in [(14, 65), (7, 155), (4, 255)]:
        d.line([(half_w, 0), (half_w, 755)], fill=(255, 210, 55, a_glow), width=w_glow)

    font_tag = get_font(32, "Montserrat-Bold.ttf")
    _draw_magnates_badge_pill(
        d, (46, 38), left_tag, font_tag,
        bg_color=(22, 16, 12), text_color=(255, 235, 210),
        border_color=(245, 155, 75, 255), pad_x=22, pad_y=10, radius=10,
        show_dot=True, dot_color=(255, 130, 45)
    )
    bb_r = font_tag.getbbox(right_tag.upper())
    rw = (bb_r[2] - bb_r[0]) + 80
    _draw_magnates_badge_pill(
        d, (WIDTH - rw - 46, 38), right_tag, font_tag,
        bg_color=(26, 16, 8), text_color=(255, 230, 75),
        border_color=(255, 215, 45, 255), pad_x=22, pad_y=10, radius=10,
        show_dot=True, dot_color=(255, 55, 45)
    )
    return rgba.convert("RGB")


def create_thumbnail_variant(background_img: Image.Image,
                             text_lines: list[str],
                             variant_type: str = "A",
                             output_path: Path = None,
                             badge_text: str = None,
                             precomposed: bool = False) -> Path:
    """Crea una miniatura 16:9 (1920x1080) Master-Grade con el texto posicionado en el tercio inferior
    para dejar el 100% de los vehículos/iconos centrales completamente despejados."""
    if not precomposed:
        bg = _smart_crop_pil(background_img, WIDTH, HEIGHT, y_bias=0.35)
        bg = _apply_dramatic_grade(bg)
    else:
        bg = background_img.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS).convert("RGB")

    bg = _apply_heavy_vignette(bg, intensity=0.32)
    bg = _apply_text_zone_gradient(bg, side="bottom")

    if variant_type == "A":
        theme = "gold"
        spotlight_col = (255, 185, 30)
        line1_color = (255, 225, 45, 255)
        line2_color = (255, 255, 255, 255)
        default_badge = "FERRARI VS LAMBORGHINI"
    elif variant_type == "B":
        theme = "red"
        spotlight_col = (245, 45, 35)
        line1_color = (255, 75, 55, 255)
        line2_color = (255, 255, 255, 255)
        default_badge = "EL INSULTO QUE CREÓ UN IMPERIO"
    else:
        theme = "cyan"
        spotlight_col = (255, 195, 45)
        line1_color = (255, 255, 255, 255)
        line2_color = (255, 220, 45, 255)
        default_badge = "DE TRACTORES A HIPERAUTOS V12"

    badge_label = badge_text or default_badge

    lines = [str(l).strip().upper() for l in text_lines if str(l).strip()][:2]
    if not lines:
        lines = ["LA RIVALIDAD ETERNA"]

    base_size = 165 if len(lines) == 1 else 138
    font_test = get_font(base_size, "BebasNeue.ttf")
    max_w = int(WIDTH * 0.86)

    d_dummy = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    widest = max((d_dummy.textbbox((0, 0), l, font=font_test, stroke_width=4)[2] -
                  d_dummy.textbbox((0, 0), l, font=font_test, stroke_width=4)[0]) for l in lines)

    if widest > max_w:
        base_size = max(96, int(base_size * (max_w / widest)))

    font_main = get_font(base_size, "BebasNeue.ttf")
    line_h = int(base_size * 1.02)
    total_text_h = len(lines) * line_h

    cy = 885 if len(lines) == 1 else 860
    cx = WIDTH // 2

    glow_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d_glow = ImageDraw.Draw(glow_layer)
    for radius in range(440, 80, -40):
        alpha = int(72 * (1.0 - radius / 440.0) ** 1.35)
        d_glow.ellipse(
            [cx - int(radius * 1.65), cy - int(radius * 0.48),
             cx + int(radius * 1.65), cy + int(radius * 0.48)],
            fill=(spotlight_col[0], spotlight_col[1], spotlight_col[2], alpha)
        )
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=30))

    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    pill_y = cy - (total_text_h // 2) - 76
    _draw_status_badge_glass(d, cx, pill_y, badge_label, accent_color=theme)

    start_y = cy - (total_text_h // 2) + 8
    for l_idx, line in enumerate(lines):
        bb = d.textbbox((0, 0), line, font=font_main, stroke_width=4)
        lw = bb[2] - bb[0]
        lx = (WIDTH - lw) // 2
        ly = start_y + (l_idx * line_h)

        for ox in range(-14, 15, 5):
            for oy in range(-14, 15, 5):
                d.text((lx + ox, ly + oy + 8), line, font=font_main, fill=(0, 0, 0, 65))

        for depth in range(14, 0, -2):
            d.text((lx + depth, ly + depth), line, font=font_main, fill=(4, 4, 8, 255),
                   stroke_width=3, stroke_fill=(4, 4, 8, 255))

        fill_col = line1_color if l_idx == 0 else line2_color
        d.text((lx, ly), line, font=font_main, fill=fill_col,
               stroke_width=4, stroke_fill=(0, 0, 0, 255))

    composite = Image.alpha_composite(bg.convert("RGBA"), glow_layer)
    composite = Image.alpha_composite(composite, overlay).convert("RGB")

    grain = np.random.normal(0, 2.2, (HEIGHT, WIDTH, 3))
    final_np = np.clip(np.array(composite, dtype=np.float32) + grain, 0, 255).astype(np.uint8)
    final = Image.fromarray(final_np)

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        final.save(output_path, quality=96)
    return output_path


_GENERIC_BANNED_PUNCHLINES = {
    "EL DUEÑO", "EL DUENO", "THE OWNER",
    "CASO REAL", "REAL CASE",
    "BORRADO", "ERASED",
    "CENSURADO", "CLASSIFIED",
    "EL VERDUGO", "LA TRAICIÓN", "LA TRAICION",
    "PROHIBIDO", "FORBIDDEN",
    "PODER OCULTO", "HIDDEN POWER",
}


def _derive_story_hooks(topic_title: str, custom_punchlines: dict = None, is_es: bool = True) -> dict:
    """Genera ganchos de rivalidad y conflicto de alto CTR específicos para la historia."""
    t_low = topic_title.lower()
    if "ferrari" in t_low and "lamborghini" in t_low:
        if is_es:
            return {
                "var_a": ["LA RIVALIDAD ETERNA"],
                "badge_a": "FERRARI VS LAMBORGHINI",
                "var_b": ['"SOLO HACES TRACTORES"'],
                "badge_b": "EL INSULTO QUE CREÓ UN IMPERIO",
                "var_c": ["LA VENGANZA PERFECTA"],
                "badge_c": "DE TRACTORES A HIPERAUTOS V12",
                "left_tag_a": "FERRARI",
                "right_tag_a": "LAMBORGHINI",
                "left_tag_b": "MARANELLO",
                "right_tag_b": "SANT'AGATA",
                "left_tag_c": "1963: TRACTORES",
                "right_tag_c": "HOY: IMPERIO V12",
            }
        else:
            return {
                "var_a": ["THE ETERNAL RIVALRY"],
                "badge_a": "FERRARI VS LAMBORGHINI",
                "var_b": ['"STICK TO TRACTORS"'],
                "badge_b": "THE INSULT THAT BUILT AN EMPIRE",
                "var_c": ["THE ULTIMATE REVENGE"],
                "badge_c": "FROM TRACTORS TO V12 HYPERCARS",
                "left_tag_a": "FERRARI",
                "right_tag_a": "LAMBORGHINI",
                "left_tag_b": "MARANELLO",
                "right_tag_b": "SANT'AGATA",
                "left_tag_c": "1963: TRACTORS",
                "right_tag_c": "TODAY: V12 EMPIRE",
            }

    def _is_generic(lines_list):
        if not lines_list:
            return True
        joined = " ".join(str(x).strip().upper() for x in lines_list)
        return joined in _GENERIC_BANNED_PUNCHLINES

    main_part = topic_title.split(":")[0].strip().upper()
    sub_part = topic_title.split(":")[1].strip().upper() if ":" in topic_title else ""

    left_lbl, right_lbl = "", ""
    if " vs " in t_low:
        parts_vs = re.split(r"\bvs\.?\b", main_part, flags=re.IGNORECASE)
        left_lbl = parts_vs[0].strip()[:18]
        right_lbl = parts_vs[1].strip()[:18] if len(parts_vs) > 1 else ""

    var_a = custom_punchlines.get("var_a") if custom_punchlines else None
    var_b = custom_punchlines.get("var_b") if custom_punchlines else None
    var_c = custom_punchlines.get("var_c") if custom_punchlines else None

    if _is_generic(var_a):
        if " vs " in t_low:
            var_a = ["LA RIVALIDAD ETERNA"] if is_es else ["THE ETERNAL RIVALRY"]
        else:
            var_a = [sub_part[:24]] if sub_part and len(sub_part) <= 24 else (["EL IMPERIO INVISIBLE"] if is_es else ["THE HIDDEN EMPIRE"])
    if _is_generic(var_b):
        var_b = [sub_part[:24]] if (sub_part and len(sub_part) <= 24 and var_a != [sub_part[:24]]) else (["LA VENGANZA PERFECTA"] if is_es else ["THE ULTIMATE REVENGE"])
    if _is_generic(var_c):
        var_c = ["EL ERROR MÁS CARO"] if is_es else ["BIGGEST MISTAKE EVER"]

    return {
        "var_a": var_a,
        "badge_a": main_part[:32] or ("LA RIVALIDAD" if is_es else "THE RIVALRY"),
        "var_b": var_b,
        "badge_b": sub_part[:34] or main_part[:32] or ("GUERRA DE IMPERIOS" if is_es else "WAR OF EMPIRES"),
        "var_c": var_c,
        "badge_c": "ORIGEN VS IMPERIO" if is_es else "ORIGIN VS EMPIRE",
        "left_tag_a": left_lbl or (" PODER" if is_es else "POWER"),
        "right_tag_a": right_lbl or ("IMPERIO" if is_es else "EMPIRE"),
        "left_tag_b": left_lbl,
        "right_tag_b": right_lbl,
        "left_tag_c": "EL ORIGEN" if is_es else "THE ORIGIN",
        "right_tag_c": "HOY: EL IMPERIO" if is_es else "TODAY: THE EMPIRE",
    }


def generate_thumbnail_prompts_pack(topic_title: str, lang: str = "es") -> dict:
    """Genera 3 prompts 16:9 distintos para cualquier documental futuro usando SIEMPRE las versiones
    más modernas, icónicas y magnéticas del tema (hiperautos actuales, productos insignia modernos, etc.)."""
    t_low = topic_title.lower()
    if "ferrari" in t_low and "lamborghini" in t_low:
        return {
            "prompt_a": (
                "Ultra-photorealistic 8k cinematic automotive film poster, 16:9 widescreen. A brand-new modern 2025 "
                "Ferrari SF90 Stradale (glossy Rosso Corsa crimson red, sharp modern LED headlights, carbon fiber splitter) "
                "on the left and a brand-new modern 2025 Lamborghini Revuelto V12 hypercar (metallic glowing Arancio orange-gold, "
                "aggressive Y-shaped LED headlights, stealth-fighter angular bodywork) on the right, facing each other nose-to-nose "
                "on wet dark asphalt at night in heavy rain. Intense fiery sparks and steam erupting between their front bumpers. "
                "Dark wet asphalt in the bottom 28% of the frame for movie poster typography. No text, no watermarks."
            ),
            "prompt_b": (
                "Ultra-photorealistic 8k cinematic movie poster shot, 16:9 widescreen, dramatic three-quarter front low-angle view "
                "of two modern flagship hypercars dueling side-by-side at night on a wet circuit: on the left a brand-new modern red "
                "Ferrari LaFerrari with glowing red-hot ceramic brake discs and sharp LED headlights, and on the right a brand-new "
                "modern golden-yellow Lamborghini Aventador SVJ with aggressive aerodynamic wing, glowing Y-shaped LED lights, and "
                "blue-orange exhaust flames. Sparks flying off the wet asphalt, stadium lighting, dark wet road in the bottom 28%. No text."
            ),
            "prompt_c": (
                "Ultra-photorealistic 8k cinematic split-screen storytelling composition, 16:9 widescreen. On the left half: "
                "a vintage 1960s rusty red-and-iron Lamborghini agricultural tractor sitting in a dark muddy Italian field under stormy clouds. "
                "On the right half: a brand-new ultra-modern 2025 Lamborghini Revuelto V12 hypercar in glowing metallic orange with aggressive "
                "Y-shaped LED headlights and scissor doors open, facing off against a modern red Ferrari SF90 in front of a sleek illuminated "
                "modern glass supercar headquarters at night. Dark asphalt in the bottom 28% of the frame. No text, no watermarks."
            ),
        }

    # Intentar sintetizar con Gemini para cualquier tema futuro aplicando la Regla de Iconos Modernos
    import os
    import json
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if api_key:
        try:
            from google import genai
            client = genai.Client(api_key=api_key)
            sys_prompt = (
                f"Design 3 distinct 16:9 YouTube documentary thumbnail image prompts (in English) for the topic: '{topic_title}'.\n"
                "CRITICAL RULES FOR MAXIMUM CTR:\n"
                "1. ALWAYS feature the newest, most modern, recognizable flagship machines/products/headquarters/symbols of the brands or subjects "
                "(e.g., if about cars, use brand-new 2025 hypercars; if about tech/aviation/retail, use the sleekest modern flagship products/buildings).\n"
                "2. Prompt A ('prompt_a'): Head-to-head confrontation on wet dark asphalt at night in the rain with sparks and crimson vs golden-amber rim lighting.\n"
                "3. Prompt B ('prompt_b'): High-octane low-angle dynamic duel/power shot under dramatic stadium/cinematic lighting.\n"
                "4. Prompt C ('prompt_c'): Split-screen Before vs After contrast: humble historical origin on the left vs ultra-modern flagship empire on the right.\n"
                "5. Keep the bottom 28% of the frame dark and clean for movie poster typography. Specify '8k photorealistic, no text, no letters, no watermarks'.\n"
                "Return ONLY JSON: {\"prompt_a\": \"...\", \"prompt_b\": \"...\", \"prompt_c\": \"...\"}"
            )
            resp = client.models.generate_content(model="gemini-2.5-flash", contents=sys_prompt)
            m = re.search(r"\{.*\}", resp.text or "", flags=re.DOTALL)
            if m:
                data = json.loads(m.group(0))
                if data.get("prompt_a") and data.get("prompt_b") and data.get("prompt_c"):
                    return data
        except Exception:
            pass

    if " vs " in t_low:
        parts = re.split(r"\bvs\.?\b", topic_title.split(":")[0], flags=re.IGNORECASE)
        rival_a = parts[0].strip()
        rival_b = parts[1].strip() if len(parts) > 1 else "rival"
        return {
            "prompt_a": (
                f"Ultra-photorealistic 8k cinematic 16:9 movie poster confrontation: the newest, most modern flagship icon/product of "
                f"'{rival_a}' on the left (crimson red rim lighting) facing off nose-to-nose against the newest, most modern flagship icon/product of "
                f"'{rival_b}' on the right (golden-orange rim lighting) on wet dark asphalt at night in the rain with fiery sparks in the center. "
                f"Dark clean lower 28% for typography, no text, no watermarks."
            ),
            "prompt_b": (
                f"Ultra-photorealistic 8k low-angle dynamic duel shot of the modern flagship icons of '{rival_a}' and '{rival_b}' "
                f"under dramatic stadium lights at night, wet reflections, intense contrast, dark lower 28% for typography, no text, no watermarks."
            ),
            "prompt_c": (
                f"Ultra-photorealistic 8k split-screen storytelling 16:9 composition for '{topic_title}': on the left half, the humble historical "
                f"origin workshop; on the right half, the ultra-modern flagship '{rival_b}' and '{rival_a}' empire at night with neon reflections. "
                f"Dark clean lower 28% for typography, no text, no watermarks."
            ),
        }

    return {
        "prompt_a": (
            f"Ultra-photorealistic 8k cinematic 16:9 movie poster representing '{topic_title}', featuring the most iconic modern flagship "
            f"vehicles, products, or headquarters in dramatic Rembrandt chiaroscuro lighting at night in the rain, crimson and golden highlights, "
            f"dark clean lower 28% for typography, no text, no watermarks."
        ),
        "prompt_b": (
            f"Ultra-photorealistic 8k low-angle dramatic close-up of the modern flagship icon of '{topic_title}' with fiery sparks and "
            f"wet asphalt reflections at night, dark lower 28% for typography, no text, no watermarks."
        ),
        "prompt_c": (
            f"Ultra-photorealistic 8k split-screen 16:9 contrast for '{topic_title}': humble historical origin on the left half vs "
            f"gleaming ultra-modern multi-billion dollar flagship empire on the right half at night, dark lower 28% for typography, no text."
        ),
    }


def generate_thumbnail_pack(bg_image_path: Path, output_dir: Path,
                            topic_title: str, lang: str = "es",
                            custom_punchlines: dict = None,
                            work_dir: Path = None) -> list[Path]:
    """Genera 3 variantes A/B/C de miniaturas 16:9 Full HD con hiperautos/iconos modernos,
    composiciones limpias de póster de cine y ganchos de rivalidad para TODOS los videos."""
    import shutil
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    is_es = lang == "es"

    if not work_dir:
        slug_candidates = sorted((ROOT / "work").glob("*"), key=lambda p: p.stat().st_mtime, reverse=True)
        for cand in slug_candidates:
            if cand.is_dir() and (cand.name in output_dir.name or (cand / "real_assets").exists()):
                work_dir = cand
                break

    real_dir = (work_dir / "real_assets") if work_dir else (output_dir / "_raw_thumbs")
    real_dir.mkdir(parents=True, exist_ok=True)

    # Asegurar las 3 artes modernas dedicadas (A: Clash frontal, B: Duelo en pista, C: Origen vs Imperio moderno)
    prompts_pack = generate_thumbnail_prompts_pack(topic_title, lang=lang)
    art_a = real_dir / "thumb_modern_a.jpg"
    art_b = real_dir / "thumb_modern_b.jpg"
    art_c = real_dir / "thumb_modern_c.jpg"

    for art_path, prompt_key in [(art_a, "prompt_a"), (art_b, "prompt_b"), (art_c, "prompt_c")]:
        if not art_path.exists():
            try:
                from modules.images import generate_flux_image
                generate_flux_image(prompts_pack[prompt_key], art_path, model_name="black-forest-labs/flux-dev")
            except Exception as e:
                print(f"[thumbnail] WARN generando {art_path.name}: {e}")
                if bg_image_path and Path(bg_image_path).exists():
                    shutil.copy2(bg_image_path, art_path)

    hooks = _derive_story_hooks(topic_title, custom_punchlines, is_es=is_es)

    # 1. MINIATURA_A: Duelo Frontal Moderno ("LA RIVALIDAD ETERNA")
    canvas_a = _compose_clean_showdown_canvas(
        hero_bg_path=art_a if art_a.exists() else Path(bg_image_path),
        left_label=hooks.get("left_tag_a", "FERRARI"),
        right_label=hooks.get("right_tag_a", "LAMBORGHINI"),
        show_vs=True,
    )
    out_a = create_thumbnail_variant(
        canvas_a, hooks["var_a"], "A", output_dir / "MINIATURA_A.jpg",
        badge_text=hooks["badge_a"], precomposed=True
    )

    # 2. MINIATURA_B: Duelo Dinámico Moderno ('"SOLO HACES TRACTORES"')
    canvas_b = _compose_clean_showdown_canvas(
        hero_bg_path=art_b if art_b.exists() else (art_a if art_a.exists() else Path(bg_image_path)),
        left_label=hooks.get("left_tag_b", "MARANELLO"),
        right_label=hooks.get("right_tag_b", "SANT'AGATA"),
        show_vs=True,
    )
    out_b = create_thumbnail_variant(
        canvas_b, hooks["var_b"], "B", output_dir / "MINIATURA_B.jpg",
        badge_text=hooks["badge_b"], precomposed=True
    )

    # 3. MINIATURA_C: Contraste Origen vs Imperio Moderno ("LA VENGANZA PERFECTA")
    canvas_c = _compose_before_after_canvas(
        split_bg_path=art_c if art_c.exists() else (art_a if art_a.exists() else Path(bg_image_path)),
        left_tag=hooks.get("left_tag_c", "1963: TRACTORES"),
        right_tag=hooks.get("right_tag_c", "HOY: IMPERIO V12"),
    )
    out_c = create_thumbnail_variant(
        canvas_c, hooks["var_c"], "C", output_dir / "MINIATURA_C.jpg",
        badge_text=hooks["badge_c"], precomposed=True
    )

    # Limpiar imágenes base sin texto en la carpeta final y sincronizar thumb_base.jpg con MINIATURA_A.jpg
    for raw_leftover in ("thumb_showdown.jpg", "thumb_tractor_supercar.jpg"):
        (output_dir / raw_leftover).unlink(missing_ok=True)
    if out_a and out_a.exists():
        shutil.copy2(out_a, output_dir / "thumb_base.jpg")

    return [out_a, out_b, out_c]


def generate_thumbnail_image_prompt(topic_title: str, lang: str = "es", style: str = "metaphor") -> str:
    """Retorna el prompt principal (Variante A) con la regla de iconos modernos de alto CTR."""
    return generate_thumbnail_prompts_pack(topic_title, lang=lang)["prompt_a"]

