"""Generador de Miniaturas YouTube de Ultra-Alto CTR 1000% (1920x1080 / 16:9 Full HD).
Arquitectura visual nivel @MagnatesMedia, @fern-tv, @Simplicissimus y @Dodford:
1. Fusión Real + Escena sin barras borrosas (_strip_pillarbox_bars): extrae automáticamente las mejores
   fotografías reales de archivo (ARCHIVO_HISTORICO/entity_*.jpg) y escenas cinematográficas, eliminando
   gráficos blancos de Wikipedia o cachés oscuros irrelevantes.
2. 3 Arquetipos Virales 100% Distintos:
   - MINIATURA_A (Duelo Diagonal de Alto Voltaje / Collage de Poder): Split diagonal con gradación dual
     (Rojo Crisis vs Cian/Oro Dominio), línea divisoria de alto voltaje y medallón 3D.
   - MINIATURA_B (Alerta Forense Estilo @Simplicissimus / @fern-tv): Lupa circular de evidencia ampliada
     con retícula roja brillante, círculo objetivo anclado al motor/anomalía, flecha curva roja y etiqueta de peligro.
   - MINIATURA_C (Impacto Financiero Estilo @MagnatesMedia): Panel HUD glassmorphism de desplome financiero
     en rojo neón con curva bursátil en caída libre, cifra multimillonaria y sello de expediente.
3. Tipografía 3D Colosal con Cinta de Alto Contraste (Tape Highlight) en Zona Segura Anti-Reloj (X = 76..1390)
   para que el reloj de duración de YouTube (abajo a la derecha) jamás toque una sola letra.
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


def _strip_pillarbox_bars(img: Image.Image) -> Image.Image:
    """Detecta y recorta barras laterales o superiores borrosas pre-incrustadas en fotos de archivo 16:9."""
    img = img.convert("RGB")
    w, h = img.size
    if w < 400 or h < 300:
        return img
    try:
        import cv2
        arr = np.array(img)
        gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
        step = max(8, w // 120)
        col_vars = []
        for x in range(0, w - step, step):
            patch = gray[int(h * 0.12):int(h * 0.88), x:x + step]
            col_vars.append(float(cv2.Laplacian(patch, cv2.CV_64F).var()))
        if len(col_vars) >= 10:
            n = len(col_vars)
            edge_var = max(np.median(col_vars[:max(2, n // 8)]), np.median(col_vars[-max(2, n // 8):]), 1.0)
            mid_var = float(np.percentile(col_vars[n // 4: 3 * n // 4], 75))
            if mid_var > edge_var * 2.0 and mid_var > 45.0:
                thresh = max(edge_var * 1.55, mid_var * 0.18)
                active = [i for i, v in enumerate(col_vars) if v >= thresh]
                if active:
                    x0 = max(0, active[0] * step + step)
                    x1 = min(w, (active[-1] + 1) * step - step)
                    if (x1 - x0) >= int(w * 0.34) and (x0 > int(w * 0.04) or x1 < int(w * 0.96)):
                        img = img.crop((x0, 0, x1, h))
                        w, h = img.size
                        arr = np.array(img)
                        gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)

        step_y = max(6, h // 90)
        row_vars = []
        for y in range(0, h - step_y, step_y):
            patch = gray[y:y + step_y, int(w * 0.15):int(w * 0.85)]
            row_vars.append(float(cv2.Laplacian(patch, cv2.CV_64F).var()))
        if len(row_vars) >= 10:
            ny = len(row_vars)
            edge_y = max(np.median(row_vars[:max(2, ny // 8)]), np.median(row_vars[-max(2, ny // 8):]), 1.0)
            mid_y = float(np.percentile(row_vars[ny // 4: 3 * ny // 4], 75))
            if mid_y > edge_y * 2.2 and mid_y > 45.0:
                thresh_y = max(edge_y * 1.6, mid_y * 0.18)
                active_y = [i for i, v in enumerate(row_vars) if v >= thresh_y]
                if active_y:
                    y0 = max(0, active_y[0] * step_y + step_y)
                    y1 = min(h, (active_y[-1] + 1) * step_y - step_y)
                    if (y1 - y0) >= int(h * 0.40) and (y0 > int(h * 0.04) or y1 < int(h * 0.96)):
                        img = img.crop((0, y0, w, y1))
    except Exception:
        pass
    return img


def _smart_crop_pil(img: Image.Image, target_w: int, target_h: int, y_bias: float = 0.26, is_portrait: bool = False) -> Image.Image:
    """Recorta inteligentemente manteniendo proporción y eliminando barras borrosas 16:9 preexistentes."""
    img = _strip_pillarbox_bars(img.convert("RGB"))
    w, h = img.size
    if w == 0 or h == 0:
        return Image.new("RGB", (target_w, target_h), (14, 16, 24))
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


def _apply_dramatic_grade(img: Image.Image, contrast: float = 1.28, saturation: float = 1.16, brightness_floor: float = 92.0) -> Image.Image:
    """Aplica gradación cinematográfica hiper-vibrante asegurando luminancia alta para destacar en el feed."""
    img = img.convert("RGB")
    arr = np.array(img, dtype=np.float32)
    mean_lum = float(arr.mean())
    if mean_lum < brightness_floor and mean_lum > 1.0:
        gamma = max(0.62, min(0.92, math.log(brightness_floor / 255.0) / math.log(mean_lum / 255.0)))
        arr = 255.0 * ((arr / 255.0) ** gamma)
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    img = ImageEnhance.Contrast(img).enhance(contrast)
    img = ImageEnhance.Color(img).enhance(saturation)
    img = ImageEnhance.Sharpness(img).enhance(1.30)
    return img


def _apply_color_tint(img: Image.Image, mode: str = "crimson") -> Image.Image:
    """Aplica un tinte cinematográfico de alto impacto preservando luces altas."""
    arr = np.array(img.convert("RGB"), dtype=np.float32)
    if mode == "crimson":
        arr[..., 0] = np.clip(arr[..., 0] * 1.18 + 16.0, 0, 255)
        arr[..., 1] = np.clip(arr[..., 1] * 0.90, 0, 255)
        arr[..., 2] = np.clip(arr[..., 2] * 0.85, 0, 255)
    elif mode == "cyan_gold":
        arr[..., 0] = np.clip(arr[..., 0] * 0.95, 0, 255)
        arr[..., 1] = np.clip(arr[..., 1] * 1.06 + 6.0, 0, 255)
        arr[..., 2] = np.clip(arr[..., 2] * 1.16 + 14.0, 0, 255)
    elif mode == "thriller":
        arr[..., 0] = np.clip(arr[..., 0] * 1.06 + 4.0, 0, 255)
        arr[..., 1] = np.clip(arr[..., 1] * 1.02, 0, 255)
        arr[..., 2] = np.clip(arr[..., 2] * 1.10 + 8.0, 0, 255)
    return Image.fromarray(arr.astype(np.uint8))


def _apply_heavy_vignette(img: Image.Image, intensity: float = 0.28) -> Image.Image:
    """Viñeta suave que mantiene los 2/3 superiores brillantes y enfoca la mirada."""
    w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w * 0.5) / (w * 0.84)) ** 2 + ((yy - h * 0.42) / (h * 0.78)) ** 2)
    vig = np.clip(1.0 - r * (0.22 * (intensity / 0.35)), 0.52, 1.0)
    bottom_dark = np.clip(((h - yy) / (h * 0.28)), 0.22, 1.0)
    combined = (vig * bottom_dark)[..., None]
    img_np = (np.array(img.convert("RGB"), dtype=np.float32) * combined).astype(np.uint8)
    return Image.fromarray(img_np)


def _apply_text_zone_gradient(img: Image.Image, side: str = "bottom") -> Image.Image:
    """Gradiente oscuro localizado en el tercio inferior para que la tipografía 3D resalte al 100%."""
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    if side == "bottom":
        start_y = int(h * 0.56)
        for y in range(start_y, h):
            progress = (y - start_y) / max(1, (h - start_y))
            alpha = int((progress ** 1.45) * 238)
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
                              pad_x: int = 20, pad_y: int = 10,
                              radius: int = 10,
                              show_dot: bool = False,
                              dot_color: tuple = (255, 55, 55)):
    x, y = xy
    clean = text.strip().upper()
    bbox = font.getbbox(clean)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    extra_dot_pad = 30 if show_dot else 0
    rect = [x, y, x + tw + pad_x * 2 + extra_dot_pad, y + th + pad_y * 2]
    draw.rounded_rectangle([x + 4, y + 5, rect[2] + 4, rect[3] + 5], radius=radius, fill=(0, 0, 0, 225))
    draw.rounded_rectangle(rect, radius=radius, fill=(*bg_color[:3], 250), outline=border_color, width=4)
    text_start_x = x + pad_x
    if show_dot:
        dot_cx = x + pad_x + 9
        dot_cy = y + (rect[3] - y) // 2
        draw.ellipse([dot_cx - 11, dot_cy - 11, dot_cx + 11, dot_cy + 11], fill=(*dot_color[:3], 115))
        draw.ellipse([dot_cx - 6, dot_cy - 6, dot_cx + 6, dot_cy + 6], fill=(*dot_color[:3], 255))
        text_start_x += 26
    draw.text((text_start_x, y + pad_y - bbox[1]), clean, font=font, fill=text_color,
              stroke_width=1, stroke_fill=(0, 0, 0, 200))
    return rect


def _draw_status_badge_glass(draw: ImageDraw.ImageDraw, cx: int, y: int, text: str,
                             accent_color: str = "gold") -> tuple:
    """Pastilla Glassmorphism de alta visibilidad."""
    font_badge = get_font(size=38, font_name="Montserrat-Bold.ttf")
    clean = text.strip().upper()
    bb = draw.textbbox((0, 0), clean, font=font_badge, stroke_width=1)
    tw = bb[2] - bb[0]
    pill_w = tw + 114
    pill_h = 62
    x = cx - (pill_w // 2)

    draw.rounded_rectangle([x - 4, y - 1, x + pill_w + 4, y + pill_h + 6], radius=24, fill=(0, 0, 0, 230))

    if accent_color == "gold":
        border_col = (255, 215, 0, 255)
        dot_col = (255, 45, 45)
        bg_col = (14, 14, 20, 250)
    elif accent_color == "red":
        border_col = (255, 55, 50, 255)
        dot_col = (255, 215, 0)
        bg_col = (28, 8, 12, 250)
    else:
        border_col = (80, 225, 255, 255)
        dot_col = (255, 60, 60)
        bg_col = (10, 16, 26, 250)

    draw.rounded_rectangle([x, y, x + pill_w, y + pill_h], radius=22, fill=bg_col,
                           outline=border_col, width=4)

    dot_cx = x + 36
    dot_cy = y + pill_h // 2
    draw.ellipse([dot_cx - 13, dot_cy - 13, dot_cx + 13, dot_cy + 13], fill=(*dot_col, 110))
    draw.ellipse([dot_cx - 7, dot_cy - 7, dot_cx + 7, dot_cy + 7], fill=(*dot_col, 255))

    draw.text((x + 62, y + 12), clean, font=font_badge, fill=(255, 255, 255, 255),
              stroke_width=1, stroke_fill=(0, 0, 0, 255))
    return (x, y, pill_w, pill_h)


def _draw_vs_medallion(draw: ImageDraw.ImageDraw, cx: int, cy: int, radius: int = 58):
    """Dibuja un medallón metálico 'VS' 3D de alto voltaje para duelos."""
    for r_glow, a_glow in [(radius + 22, 65), (radius + 12, 140)]:
        draw.ellipse([cx - r_glow, cy - r_glow, cx + r_glow, cy + r_glow], fill=(255, 190, 30, a_glow))
    draw.ellipse([cx - radius - 6, cy - radius - 6, cx + radius + 6, cy + radius + 6], fill=(0, 0, 0, 240))
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=(18, 16, 24, 255),
                 outline=(255, 215, 45, 255), width=6)
    font_vs = get_font(int(radius * 1.28), "BebasNeue.ttf")
    bb = draw.textbbox((0, 0), "VS", font=font_vs)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.text((cx - tw // 2 + 3, cy - th // 2 - 4), "VS", font=font_vs, fill=(0, 0, 0, 255))
    draw.text((cx - tw // 2, cy - th // 2 - 8), "VS", font=font_vs, fill=(255, 225, 55, 255),
              stroke_width=2, stroke_fill=(0, 0, 0, 255))


def _draw_curved_forensic_arrow(draw: ImageDraw.ImageDraw, start_xy: tuple, end_xy: tuple,
                                color: tuple = (255, 38, 38, 255), width: int = 10):
    """Dibuja una flecha curva forense brillante (estilo @Simplicissimus / @fern-tv) con punta triangular nítida."""
    x0, y0 = start_xy
    x1, y1 = end_xy
    mx = (x0 + x1) * 0.5
    my = min(y0, y1) - max(55, int(abs(x1 - x0) * 0.22))

    pts = []
    steps = 36
    for i in range(steps + 1):
        t = i / float(steps)
        px = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * mx + t ** 2 * x1
        py = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * my + t ** 2 * y1
        pts.append((px, py))

    for gl_w, gl_col in [(width + 12, (0, 0, 0, 200)), (width + 6, (255, 20, 20, 130))]:
        draw.line(pts, fill=gl_col, width=gl_w, joint="curve")
    draw.line(pts, fill=color, width=width, joint="curve")

    tx, ty = pts[-1][0] - pts[-4][0], pts[-1][1] - pts[-4][1]
    angle = math.atan2(ty, tx)
    head_len = max(34, width * 3.5)
    spread = 0.48
    p_tip = (x1, y1)
    p_left = (x1 - head_len * math.cos(angle - spread), y1 - head_len * math.sin(angle - spread))
    p_right = (x1 - head_len * math.cos(angle + spread), y1 - head_len * math.sin(angle + spread))
    draw.polygon([p_tip, p_left, p_right], fill=color, outline=(0, 0, 0, 235))


def _draw_forensic_target_reticle(draw: ImageDraw.ImageDraw, cx: int, cy: int, radius: int,
                                  color: tuple = (255, 38, 38, 255)):
    """Dibuja un círculo forense de alerta con mira táctica y resplandor."""
    for extra_r, alpha in [(16, 65), (9, 130)]:
        draw.ellipse([cx - radius - extra_r, cy - radius - extra_r, cx + radius + extra_r, cy + radius + extra_r],
                     outline=(255, 30, 30, alpha), width=6)
    draw.ellipse([cx - radius - 3, cy - radius - 3, cx + radius + 3, cy + radius + 3],
                 outline=(0, 0, 0, 235), width=12)
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
                 outline=color, width=8)
    tick_in = radius - 14
    tick_out = radius + 16
    for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        draw.line([(cx + dx * tick_in, cy + dy * tick_in), (cx + dx * tick_out, cy + dy * tick_out)],
                  fill=(0, 0, 0, 230), width=8)
        draw.line([(cx + dx * tick_in, cy + dy * tick_in), (cx + dx * tick_out, cy + dy * tick_out)],
                  fill=color, width=5)


def _compose_archetype_a_showdown(left_img_path: Path, right_img_path: Path,
                                  left_label: str = "BOEING",
                                  right_label: str = "AIRBUS",
                                  is_rivalry: bool = True) -> Image.Image:
    """ARQUETIPO A: Duelo Diagonal de Alto Voltaje (Rivalidades) o Collage de Poder Asimétrico (Monopolios)."""
    left_raw = Image.open(left_img_path)
    right_raw = Image.open(right_img_path if (right_img_path and right_img_path.exists()) else left_img_path)

    left_crop = _smart_crop_pil(left_raw, int(WIDTH * 0.60), HEIGHT, y_bias=0.22)
    right_crop = _smart_crop_pil(right_raw, int(WIDTH * 0.60), HEIGHT, y_bias=0.25)

    left_graded = _apply_color_tint(_apply_dramatic_grade(left_crop, contrast=1.32, saturation=1.20, brightness_floor=98.0), "crimson")
    right_graded = _apply_color_tint(_apply_dramatic_grade(right_crop, contrast=1.32, saturation=1.20, brightness_floor=98.0), "cyan_gold")

    canvas_l = Image.new("RGB", (WIDTH, HEIGHT), (10, 12, 18))
    canvas_r = Image.new("RGB", (WIDTH, HEIGHT), (10, 12, 18))
    canvas_l.paste(left_graded, (0, 0))
    canvas_r.paste(right_graded, (WIDTH - right_graded.size[0], 0))

    yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH].astype(np.float32)
    split_x = 1040.0 - (yy / float(HEIGHT)) * 190.0
    feather = 12.0
    alpha_r = np.clip((xx - (split_x - feather)) / (2.0 * feather), 0.0, 1.0)[..., None]

    comp_np = (np.array(canvas_l, dtype=np.float32) * (1.0 - alpha_r) +
               np.array(canvas_r, dtype=np.float32) * alpha_r).astype(np.uint8)
    rgba = Image.fromarray(comp_np).convert("RGBA")

    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    for y in range(0, 145):
        p = 1.0 - (y / 145.0)
        d.line([(0, y), (WIDTH, y)], fill=(4, 6, 12, int((p ** 1.4) * 165)))

    p_top = (1040, 0)
    p_bot = (850, HEIGHT)
    for w_glow, col_glow in [(26, (255, 60, 40, 65)), (14, (255, 195, 40, 150)), (6, (255, 245, 190, 255))]:
        d.line([p_top, p_bot], fill=col_glow, width=w_glow)

    if is_rivalry:
        med_y = 225
        med_x = int(1040.0 - (med_y / float(HEIGHT)) * 190.0)
        _draw_vs_medallion(d, med_x, med_y, radius=62)

    font_tag = get_font(44, "Montserrat-Bold.ttf")
    if left_label:
        _draw_magnates_badge_pill(
            d, (48, 36), left_label[:20], font_tag,
            bg_color=(36, 8, 12), text_color=(255, 250, 245),
            border_color=(255, 65, 55, 255), pad_x=26, pad_y=12, radius=12,
            show_dot=True, dot_color=(255, 45, 45)
        )
    if right_label:
        bb_r = font_tag.getbbox(right_label[:20].upper())
        rw = (bb_r[2] - bb_r[0]) + 96
        _draw_magnates_badge_pill(
            d, (WIDTH - rw - 48, 36), right_label[:20], font_tag,
            bg_color=(10, 20, 32), text_color=(255, 230, 75),
            border_color=(255, 215, 45, 255), pad_x=26, pad_y=12, radius=12,
            show_dot=True, dot_color=(65, 220, 255)
        )
    return Image.alpha_composite(rgba, overlay).convert("RGB")


def _find_focal_anomaly_xy(img: Image.Image) -> tuple:
    """Detecta automáticamente el núcleo mecánico/de alto contraste (ej. turbina/motor) en la mitad central."""
    try:
        import cv2
        arr = np.array(img.convert("RGB"))
        gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
        # Buscar en X=520..960, Y=380..600 la región con mayor contraste local (bordes + núcleo oscuro como turbina)
        best_score = -1.0
        best_xy = (855, 545)
        for cy in range(420, 585, 25):
            for cx in range(580, 930, 25):
                patch = gray[cy - 55:cy + 55, cx - 55:cx + 55]
                if patch.size == 0:
                    continue
                lap = float(cv2.Laplacian(patch, cv2.CV_64F).var())
                std = float(patch.std())
                dark_core = 1.35 if float(patch[30:80, 30:80].mean()) < 90.0 else 1.0
                sc = (lap * 0.6 + std * 1.8) * dark_core
                if sc > best_score:
                    best_score = sc
                    best_xy = (cx, cy)
        return best_xy
    except Exception:
        return (855, 545)


def _compose_archetype_b_forensic_alert(main_img_path: Path, detail_img_path: Path = None,
                                        callout_label: str = "EVIDENCIA CLAVE",
                                        brand_badge: str = "ALERTA FORENSE") -> Image.Image:
    """ARQUETIPO B (16:9): Póster Cinematográfico Limpio a Pantalla Completa (CERO lupas ni flechas pegadas)."""
    src_path = detail_img_path if (detail_img_path and detail_img_path.exists() and detail_img_path != main_img_path) else main_img_path
    base = _smart_crop_pil(Image.open(src_path), WIDTH, HEIGHT, y_bias=0.26)
    base = _apply_color_tint(_apply_dramatic_grade(base, contrast=1.32, saturation=1.22, brightness_floor=102.0), "thriller")
    rgba = base.convert("RGBA")

    hud_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(hud_layer)
    for y in range(0, 145):
        p = 1.0 - (y / 145.0)
        d.line([(0, y), (WIDTH, y)], fill=(4, 6, 12, int((p ** 1.4) * 160)))

    font_tag = get_font(40, "Montserrat-Bold.ttf")
    _draw_magnates_badge_pill(
        d, (48, 36), brand_badge[:22], font_tag,
        bg_color=(36, 6, 10), text_color=(255, 255, 255),
        border_color=(255, 55, 50, 255), pad_x=24, pad_y=12, radius=12,
        show_dot=True, dot_color=(255, 215, 0)
    )

    clean_call = re.sub(r"[^\w\s\:\-\/\$\%\.\!]", "", callout_label).strip().upper()[:24] or "EVIDENCIA CLAVE"
    bb_c = font_tag.getbbox(clean_call)
    cw = (bb_c[2] - bb_c[0]) + 88
    _draw_magnates_badge_pill(
        d, (WIDTH - cw - 48, 36), clean_call, font_tag,
        bg_color=(245, 195, 18), text_color=(10, 10, 14),
        border_color=(255, 255, 255, 255), pad_x=22, pad_y=12, radius=12,
        show_dot=True, dot_color=(200, 16, 22)
    )
    return Image.alpha_composite(rgba, hud_layer).convert("RGB")


def _compose_archetype_c_financial_collapse(bg_img_path: Path, secondary_img_path: Path = None,
                                            metric_text: str = "-$100B",
                                            metric_sub: str = "IMPACTO GLOBAL",
                                            top_badge: str = "EXPEDIENTE SECRETO") -> Image.Image:
    """ARQUETIPO C (16:9): Póster Cinematográfico Épico de Escala Global con Sello Superior de Cifra (CERO cajas tapando la foto)."""
    base = _smart_crop_pil(Image.open(bg_img_path), WIDTH, HEIGHT, y_bias=0.25)
    base = _apply_color_tint(_apply_dramatic_grade(base, contrast=1.34, saturation=1.22, brightness_floor=104.0), "cyan_gold")
    rgba = base.convert("RGBA")

    hud_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(hud_layer)
    for y in range(0, 140):
        p = 1.0 - (y / 140.0)
        d.line([(0, y), (WIDTH, y)], fill=(4, 6, 12, int((p ** 1.4) * 160)))

    font_tag = get_font(40, "Montserrat-Bold.ttf")
    _draw_magnates_badge_pill(
        d, (48, 36), top_badge[:22], font_tag,
        bg_color=(20, 14, 8), text_color=(255, 230, 80),
        border_color=(255, 215, 45, 255), pad_x=26, pad_y=12, radius=12,
        show_dot=True, dot_color=(255, 50, 50)
    )

    pill_right = f"{metric_text.upper()[:12]} · {metric_sub.upper()[:18]}"
    bb_r = font_tag.getbbox(pill_right)
    rw = (bb_r[2] - bb_r[0]) + 92
    _draw_magnates_badge_pill(
        d, (WIDTH - rw - 48, 36), pill_right, font_tag,
        bg_color=(12, 115, 68), text_color=(255, 245, 190),
        border_color=(255, 225, 65, 255), pad_x=24, pad_y=12, radius=12,
        show_dot=True, dot_color=(65, 255, 165)
    )
    return Image.alpha_composite(rgba, hud_layer).convert("RGB")


def _compose_split_rivalry_canvas(left_portrait: Path, right_portrait: Path,
                                  bottom_clash_img: Path = None,
                                  left_label: str = "FERRARI",
                                  right_label: str = "LAMBORGHINI") -> Image.Image:
    return _compose_archetype_a_showdown(left_portrait, right_portrait, left_label=left_label, right_label=right_label, is_rivalry=True)


def _compose_monopoly_hero_canvas(hero_bg_path: Path,
                                  badge_label: str = "MONOPOLIO CERO",
                                  accent_color: str = "gold") -> Image.Image:
    base = _smart_crop_pil(Image.open(hero_bg_path), WIDTH, HEIGHT, y_bias=0.28, is_portrait=True)
    base = _apply_dramatic_grade(base, contrast=1.28, saturation=1.15, brightness_floor=92.0)
    rgba = base.convert("RGBA")
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    if badge_label and len(badge_label.strip()) <= 24:
        font_tag = get_font(42, "Montserrat-Bold.ttf")
        border_c = (255, 215, 45, 255) if accent_color == "gold" else (255, 65, 55, 255)
        dot_c = (255, 55, 50) if accent_color == "gold" else (255, 215, 0)
        _draw_magnates_badge_pill(
            d, (54, 42), badge_label.strip(), font_tag,
            bg_color=(12, 14, 20), text_color=(255, 255, 255),
            border_color=border_c, pad_x=26, pad_y=12, radius=12,
            show_dot=True, dot_color=dot_c
        )
    return Image.alpha_composite(rgba, overlay).convert("RGB")


def _compose_clean_showdown_canvas(hero_bg_path: Path,
                                    left_label: str = "",
                                    right_label: str = "",
                                    show_vs: bool = True) -> Image.Image:
    return _compose_archetype_a_showdown(hero_bg_path, hero_bg_path, left_label=left_label, right_label=right_label, is_rivalry=show_vs)


def _compose_before_after_canvas(split_bg_path: Path,
                                 left_tag: str = "EL ORIGEN",
                                 right_tag: str = "EL IMPERIO") -> Image.Image:
    return _compose_archetype_c_financial_collapse(split_bg_path, top_badge=f"{left_tag} → {right_tag}")


def create_thumbnail_variant(background_img: Image.Image,
                             text_lines: list[str],
                             variant_type: str = "A",
                             output_path: Path = None,
                             badge_text: str = None,
                             precomposed: bool = False) -> Path:
    """Crea una miniatura 16:9 (1920x1080) CTR 15%+ (Estándar @MagnatesMedia / @fern-tv / @Simplicissimus)."""
    if not precomposed:
        bg = _smart_crop_pil(background_img, WIDTH, HEIGHT, y_bias=0.28, is_portrait=True)
    else:
        bg = background_img.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS).convert("RGB")

    bg = _apply_dramatic_grade(bg, contrast=1.28, saturation=1.22, brightness_floor=92.0)
    bg = _apply_heavy_vignette(bg, intensity=0.26)
    bg = _apply_text_zone_gradient(bg, side="bottom")

    if variant_type == "A":
        spotlight_col = (255, 190, 30)
        line1_color = (255, 255, 255, 255)
        line2_color = (12, 12, 16, 255)
        tape_bg = (255, 210, 25, 255)
        tape_border = (255, 250, 190, 255)
        bar_color = (255, 215, 0, 255)
    elif variant_type == "B":
        spotlight_col = (245, 35, 30)
        line1_color = (255, 255, 255, 255)
        line2_color = (255, 245, 70, 255)
        tape_bg = (215, 18, 26, 255)
        tape_border = (255, 95, 85, 255)
        bar_color = (255, 55, 50, 255)
    else:
        spotlight_col = (45, 215, 135)
        line1_color = (255, 255, 255, 255)
        line2_color = (10, 16, 12, 255)
        tape_bg = (24, 165, 98, 255)
        tape_border = (205, 255, 225, 255)
        bar_color = (35, 215, 125, 255)

    raw_lines = [str(l).strip().upper() for l in text_lines if str(l).strip()]
    if not raw_lines:
        raw_lines = ["GUERRA EN EL CIELO", "JAQUE MATE"]
    elif len(raw_lines) == 1 and len(raw_lines[0].split()) >= 3:
        w_parts = raw_lines[0].split()
        mid = (len(w_parts) + 1) // 2
        lines = [" ".join(w_parts[:mid]), " ".join(w_parts[mid:])]
    else:
        lines = raw_lines[:2]

    left_margin_x = 84
    safe_max_w = 1280

    base_size = 208 if len(lines) == 1 else 168
    font_test = get_font(base_size, "BebasNeue.ttf")

    d_dummy = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    widest = max((d_dummy.textbbox((0, 0), l, font=font_test, stroke_width=5)[2] -
                  d_dummy.textbbox((0, 0), l, font=font_test, stroke_width=5)[0]) for l in lines)

    if widest > safe_max_w:
        base_size = max(88, int(base_size * (safe_max_w / float(widest))))

    font_main = get_font(base_size, "BebasNeue.ttf")
    line_h = int(base_size * 1.02)
    total_text_h = len(lines) * line_h

    cy = 885 if len(lines) == 1 else 845
    glow_cx = left_margin_x + min(widest, safe_max_w) // 2

    glow_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d_glow = ImageDraw.Draw(glow_layer)
    for radius in range(420, 80, -40):
        alpha = int(78 * (1.0 - radius / 420.0) ** 1.35)
        d_glow.ellipse(
            [glow_cx - int(radius * 1.55), cy - int(radius * 0.48),
             glow_cx + int(radius * 1.55), cy + int(radius * 0.48)],
            fill=(spotlight_col[0], spotlight_col[1], spotlight_col[2], alpha)
        )
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=30))

    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    start_y = cy - (total_text_h // 2)

    # Pastilla superior glassmorphic de contexto
    if badge_text and str(badge_text).strip():
        f_badge = get_font(32, "Montserrat-Bold.ttf")
        b_clean = _smart_word_truncate(str(badge_text).strip().upper(), 30)
        _draw_magnates_badge_pill(
            d, (left_margin_x, 68), b_clean, f_badge,
            bg_color=(10, 14, 20), text_color=(255, 255, 255),
            border_color=(bar_color[0], bar_color[1], bar_color[2], 240),
            pad_x=22, pad_y=10, radius=12,
            show_dot=True, dot_color=bar_color
        )

    bar_top = start_y + 8
    bar_bot = start_y + total_text_h + 6
    d.rounded_rectangle([48, bar_top - 4, 66, bar_bot + 4], radius=6, fill=(0, 0, 0, 235))
    d.rounded_rectangle([50, bar_top, 64, bar_bot], radius=5, fill=bar_color)

    for l_idx, line in enumerate(lines):
        lx = left_margin_x
        ly = start_y + (l_idx * line_h)
        is_highlight_line = (l_idx == len(lines) - 1)

        bb = d.textbbox((lx, ly), line, font=font_main, stroke_width=4)
        tw = bb[2] - bb[0]

        if is_highlight_line:
            pad_x = 26
            pad_y = 12
            rect_x0 = lx - 10
            rect_y0 = bb[1] - pad_y
            rect_x1 = min(1395, lx + tw + pad_x)
            rect_y1 = bb[3] + pad_y
            d.rounded_rectangle([rect_x0 + 8, rect_y0 + 10, rect_x1 + 8, rect_y1 + 10], radius=14, fill=(0, 0, 0, 225))
            d.rounded_rectangle([rect_x0, rect_y0, rect_x1, rect_y1], radius=12, fill=tape_bg, outline=tape_border, width=4)
            lx_text = lx + 8
            if variant_type == "A":
                d.text((lx_text + 3, ly + 4), line, font=font_main, fill=(255, 255, 255, 160))
                d.text((lx_text, ly), line, font=font_main, fill=line2_color, stroke_width=2, stroke_fill=(0, 0, 0, 255))
            else:
                for depth in range(10, 0, -2):
                    d.text((lx_text + depth, ly + depth), line, font=font_main, fill=(10, 4, 6, 255),
                           stroke_width=3, stroke_fill=(10, 4, 6, 255))
                d.text((lx_text, ly), line, font=font_main, fill=line2_color,
                       stroke_width=4, stroke_fill=(0, 0, 0, 255))
        else:
            for ox in range(-14, 15, 5):
                for oy in range(-14, 15, 5):
                    d.text((lx + ox, ly + oy + 8), line, font=font_main, fill=(0, 0, 0, 85))
            for depth in range(14, 0, -2):
                d.text((lx + depth, ly + depth), line, font=font_main, fill=(4, 4, 8, 255),
                       stroke_width=4, stroke_fill=(4, 4, 8, 255))
            d.text((lx, ly), line, font=font_main, fill=line1_color,
                   stroke_width=5, stroke_fill=(0, 0, 0, 255))

    composite = Image.alpha_composite(bg.convert("RGBA"), glow_layer)
    composite = Image.alpha_composite(composite, overlay).convert("RGB")

    grain = np.random.normal(0, 2.0, (HEIGHT, WIDTH, 3))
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
    "CARTEL INVISIBLE", "INVISIBLE CARTEL",
    "EL CARTEL", "THE CARTEL",
    "SOLO QUEDA UNO", "EL PACTO OCULTO", "EL ERROR FATAL",
}

_AD_PENALIZED_THUMB_REPLACEMENTS_ES = {
    "CARTEL": "IMPERIO",
    "CÁRTEL": "IMPERIO",
    "MAFIA": "MONOPOLIO",
    "FRAUDE": "EL SECRETO",
    "ESTAFA": "EL NEGOCIO",
    "VENENO": "LA TRAMPA",
    "CRIMEN": "EL CASO",
    "CONSPIRACIÓN": "ESTRATEGIA",
    "CONSPIRACION": "ESTRATEGIA",
}

_AD_PENALIZED_THUMB_REPLACEMENTS_EN = {
    "CARTEL": "EMPIRE",
    "MAFIA": "MONOPOLY",
    "FRAUD": "SECRET",
    "SCAM": "EMPIRE",
    "POISON": "TRAP",
    "CRIME": "CASE",
    "CONSPIRACY": "STRATEGY",
}


def _sanitize_adsafe_punchline(text: str, is_es: bool = True) -> str:
    """Reemplaza palabras que activan el filtro de anuncios limitados o contenido borderline en YouTube."""
    out = str(text or "").strip().upper()
    rep_map = _AD_PENALIZED_THUMB_REPLACEMENTS_ES if is_es else _AD_PENALIZED_THUMB_REPLACEMENTS_EN
    for bad_w, safe_w in rep_map.items():
        out = re.sub(rf"\b{re.escape(bad_w)}\b", safe_w, out, flags=re.IGNORECASE)
    return out.strip()



_TRAILING_STOPWORDS = {
    "DE", "DEL", "LA", "EL", "LOS", "LAS", "EN", "CON", "POR", "PARA",
    "Y", "E", "O", "U", "A", "AL", "UN", "UNA", "UNOS", "UNAS", "QUE",
    "SU", "SUS", "MI", "TU", "SE", "LO", "LE", "LES", "SIN", "SOBRE",
    "OF", "THE", "AND", "OR", "IN", "ON", "AT", "TO", "FOR", "A", "AN",
    "WITH", "BY", "FROM", "THAT", "THIS", "YOUR", "ITS", "VS",
}

_AI_THUMB_HOOKS_CACHE: dict[str, dict] = {}


def _smart_word_truncate(text: str, max_chars: int = 20) -> str:
    """Trunca un texto respetando SIEMPRE límites completos de palabras (jamás corta una palabra a la mitad
    ni deja artículos/preposiciones huérfanas al final)."""
    if not text:
        return ""
    # Quitar emojis y símbolos sueltos que las fuentes BebasNeue/Montserrat no renderizan
    clean = re.sub(r"[\U00010000-\U0010ffff\u2600-\u27BF\uFE0F]", "", str(text))
    clean = re.sub(r"\s+", " ", clean).strip(" :;-–—|,.")
    if not clean:
        return ""
    if len(clean) <= max_chars:
        words = clean.split()
    else:
        words = []
        for w in clean.split():
            cand = " ".join(words + [w])
            if len(cand) <= max_chars:
                words.append(w)
            else:
                break
        if not words:
            # Si una sola palabra excede max_chars, la devolvemos completa (la fuente se auto-escala)
            words = [clean.split()[0]]

    # Quitar conectores/artículos huérfanos al final si hay más de 1 palabra
    while len(words) > 1 and words[-1].upper().strip("?!.,:;") in _TRAILING_STOPWORDS:
        words.pop()

    return " ".join(words).strip(" :;-–—|,.")


def _generate_ai_thumbnail_hooks(topic_title: str, script_context: str = "",
                                 is_es: bool = True, is_rivalry: bool = False, style: str = "monopolio") -> dict | None:
    """Usa Gemini como Copywriter de YouTube (estilo MagnatesMedia / Vox) para redactar los textos
    de las 3 variantes de miniatura (A, B, C) 100% alineados con el título y el guion real del video."""
    cache_key = f"{style}|{'es' if is_es else 'en'}|{topic_title.strip().lower()[:80]}|{len(script_context or '') > 40}"
    if cache_key in _AI_THUMB_HOOKS_CACHE:
        return dict(_AI_THUMB_HOOKS_CACHE[cache_key])

    try:
        from modules.script import generate_gemini_content, safe_json_loads
    except Exception:
        return None

    ctx_snippet = re.sub(r"\s+", " ", str(script_context or "")).strip()[:1600]
    lang_label = "ESPAÑOL" if is_es else "ENGLISH"

    prompt = f"""Eres el Director Creativo de Miniaturas de YouTube de un canal de documentales de negocios, tecnología y poder corporativo (estilo MagnatesMedia / Vox / ColdFusion).

Redacta los textos EXACTOS para las 3 variantes de miniatura (A, B y C) en {lang_label} para este video:
- TÍTULO DEL VIDEO: "{topic_title}"
- CONTEXTO / GUION REAL DEL VIDEO: "{ctx_snippet if ctx_snippet else 'Usa hechos reales verificados del título.'}"

REGLAS CRÍTICAS DE ORO (CUMPLIR AL 100%):
1. COHERENCIA TOTAL: Cada palabra debe hablar DIRECTAMENTE de la historia real del video. Prohibido inventar cifras que no estén en el caso (no pongas "$10B+" si no es real).
2. CERO PALABRAS CORTADAS: Cada campo debe ser una frase completa, natural, gramaticalmente perfecta y de máximo impacto visual.
3. LONGITUD ESTRICTA (para que quepa en tipografía gigante 3D sin desbordarse):
   - Cada línea de `var_a`, `var_b`, `var_c`: EXACTAMENTE 2 líneas por variante. Cada línea entre 2 y 3 palabras, MÁXIMO 18 CARACTERES (incluyendo espacios).
   - `top_pill_a`, `badge_a`, `badge_b`, `badge_c`, `forensic_callout`: 2 a 3 palabras, MÁXIMO 22 CARACTERES.
   - `hud_metric`: UNA sola cifra o dato real clave del video (MÁXIMO 10 CARACTERES, ej: "$35.000M", "5.127", "8.5M PCS", "$500M", "20% PIB").
   - `hud_sub`: 2 palabras que expliquen esa cifra (MÁXIMO 18 CARACTERES, ej: "PÉRDIDAS REALES", "INTENTOS FALLIDOS").
   - `left_tag_a`, `right_tag_a`: MÁXIMO 14 CARACTERES (nombre de la marca/empresa y su rival o concepto clave).
4. CERO REPETICIÓN: La línea 1 y la línea 2 de una misma variante NUNCA deben repetir palabras. Tampoco repitas el texto del badge en las líneas grandes.
5. CERO EMOJIS y TODO EN MAYÚSCULAS.
6. PROHIBIDO USAR CLICHÉS GENÉRICOS: Jamás escribas 'MONOPOLIO TOTAL', 'IMPERIO OCULTO', 'DUEÑOS DEL PAÍS', 'SECRETO CORPORATIVO', 'LA VERDAD OCULTA', 'CASO REAL', 'PODER ABSOLUTO' ni 'ARCHIVO SECRETO'. OBLIGATORIO incluir en `var_a` el NOMBRE REAL de la marca/empresa/persona o la CIFRA/HECHO CONCRETO del video (ej: 'SAMSUNG' + '20% DE COREA', 'CROWDSTRIKE' + 'APAGÓN GLOBAL', 'DYSON' + '5.127 FRACASOS', 'ONLYFANS' + '$500M SIN CARA', 'STELLANTIS' + 'EL SABOTAJE', 'BRUMADINHO' + 'TRAGEDIA MINERA').
7. CERO PALABRAS PENALIZADAS POR ANUNCIANTES (evita: ESTAFA, FRAUDE, MAFIA, CÁRTEL, VENENO, CRIMEN, MATÓ). Usa términos de alto CTR seguros: COLAPSO, ERROR, IMPERIO, SECRETO, TRAMPA, QUIEBRA, SABOTAJE, FRACASO, MILLONES, PROHIBIDO.

EJEMPLOS DE EXCELENCIA:
- Caso Apple Lisa / Newton:
  var_a: ["FRACASOS DE APPLE", "$35.000M PERDIDOS"]
  top_pill_a: "ARCHIVO DE APPLE"
  badge_a: "LISA Y NEWTON"
  var_b: ["COSTABA $10.000", "NADIE LO COMPRÓ"]
  forensic_callout: "ERROR HISTÓRICO"
  badge_b: "EL PEOR LANZAMIENTO"
  var_c: ["EL GRAN TROPIEZO", "ANTES DEL IPHONE"]
  hud_metric: "$10.000"
  hud_sub: "PRECIO DEL LISA"
  badge_c: "LECCIÓN MILLONARIA"

Devuelve ÚNICAMENTE un JSON válido con esta estructura exacta:
{{
  "top_pill_a": "ETIQUETA SUPERIOR A (max 22 chars)",
  "badge_a": "PASTILLA SOBRE TITULAR A (max 20 chars)",
  "var_a": ["LINEA 1 A (max 18 chars)", "LINEA 2 A (max 18 chars)"],
  "forensic_callout": "ETIQUETA SUPERIOR B (max 20 chars)",
  "badge_b": "PASTILLA SOBRE TITULAR B (max 20 chars)",
  "var_b": ["LINEA 1 B (max 18 chars)", "LINEA 2 B (max 18 chars)"],
  "hud_metric": "CIFRA REAL (max 10 chars)",
  "hud_sub": "QUE MIDE (max 18 chars)",
  "badge_c": "PASTILLA SOBRE TITULAR C (max 20 chars)",
  "var_c": ["LINEA 1 C (max 18 chars)", "LINEA 2 C (max 18 chars)"],
  "left_tag_a": "MARCA (max 14 chars)",
  "right_tag_a": "CONCEPTO/RIVAL (max 14 chars)"
}}"""

    try:
        resp = generate_gemini_content(contents=prompt, json_mode=True, temperature=0.4, preferred_model="gemini-3.5-flash-lite", timeout=25.0)
        raw_text = resp.text if hasattr(resp, "text") else str(resp)
        data = safe_json_loads(raw_text)
        if not isinstance(data, dict):
            return None

        def _clean_pair(pair, fb1, fb2):
            if not isinstance(pair, list) or len(pair) < 2:
                return [fb1, fb2]
            l1 = _smart_word_truncate(_sanitize_adsafe_punchline(str(pair[0]), is_es), 20) or fb1
            l2 = _smart_word_truncate(_sanitize_adsafe_punchline(str(pair[1]), is_es), 20) or fb2
            if l1.upper() == l2.upper():
                l2 = fb2
            return [l1.upper(), l2.upper()]

        left_t = _smart_word_truncate(_sanitize_adsafe_punchline(str(data.get("left_tag_a", "")), is_es), 15)
        right_t = _smart_word_truncate(_sanitize_adsafe_punchline(str(data.get("right_tag_a", "")), is_es), 15)
        top_a = _smart_word_truncate(_sanitize_adsafe_punchline(str(data.get("top_pill_a", "")), is_es), 24)
        badge_a = _smart_word_truncate(_sanitize_adsafe_punchline(str(data.get("badge_a", "")), is_es), 22)
        badge_b = _smart_word_truncate(_sanitize_adsafe_punchline(str(data.get("badge_b", "")), is_es), 22)
        badge_c = _smart_word_truncate(_sanitize_adsafe_punchline(str(data.get("badge_c", "")), is_es), 22)
        f_callout = _smart_word_truncate(_sanitize_adsafe_punchline(str(data.get("forensic_callout", "")), is_es), 22)
        hud_m = _smart_word_truncate(str(data.get("hud_metric", "")).upper(), 12)
        hud_s = _smart_word_truncate(_sanitize_adsafe_punchline(str(data.get("hud_sub", "")), is_es), 20)

        var_a = _clean_pair(data.get("var_a"), left_t or "CASO REAL", "LA VERDAD OCULTA" if is_es else "THE HIDDEN TRUTH")
        var_b = _clean_pair(data.get("var_b"), "EL DETALLE CLAVE" if is_es else "THE KEY DETAIL", "LO QUE OCULTARON" if is_es else "WHAT THEY HID")
        var_c = _clean_pair(data.get("var_c"), "EL IMPACTO REAL" if is_es else "THE REAL IMPACT", hud_m or ("HISTORIA REAL" if is_es else "REAL HISTORY"))

        result = {
            "is_rivalry": is_rivalry,
            "top_pill_a": top_a or badge_a or left_t or ("CASO ESPECIAL" if is_es else "SPECIAL CASE"),
            "var_a": var_a,
            "badge_a": badge_a or left_t or ("INVESTIGACIÓN" if is_es else "INVESTIGATION"),
            "var_b": var_b,
            "badge_b": badge_b or ("EVIDENCIA CLAVE" if is_es else "KEY EVIDENCE"),
            "var_c": var_c,
            "badge_c": badge_c or ("IMPACTO GLOBAL" if is_es else "GLOBAL IMPACT"),
            "left_tag_a": left_t or var_a[0][:14],
            "right_tag_a": right_t or ("EL MERCADO" if is_es else "THE MARKET"),
            "left_tag_b": left_t or badge_a,
            "right_tag_b": right_t,
            "left_tag_c": "EL ORIGEN" if is_es else "THE ORIGIN",
            "right_tag_c": "EL IMPERIO" if is_es else "THE EMPIRE",
            "forensic_callout": f_callout or ("DATO REVELADOR" if is_es else "KEY FINDING"),
            "hud_metric": hud_m or ("CASO REAL" if is_es else "REAL CASE"),
            "hud_sub": hud_s or ("IMPACTO REAL" if is_es else "REAL IMPACT"),
        }
        _AI_THUMB_HOOKS_CACHE[cache_key] = dict(result)
        return result
    except Exception as _e:
        print(f"[thumbnail-copy] Fallback local (Gemini no disponible): {_e}")
        return None


def _extract_clean_brand_badge(topic_title: str, is_es: bool = True) -> str:
    """Extrae el nombre real de la marca o entidad sin cortar palabras a la mitad ni usar frases genéricas."""
    t_clean = topic_title.strip()
    m_paren = re.search(r"\(([^)]+)\)", t_clean)
    if m_paren:
        inside = m_paren.group(1).strip()
        inside = re.sub(r"^(?:el caso|the case of|inside)\s+", "", inside, flags=re.IGNORECASE)
        brands = [b.strip().upper() for b in re.split(r"[,&]|\by\b|\band\b", inside, flags=re.IGNORECASE) if b.strip()]
        if brands:
            joined_b = " · ".join(brands[:2])
            if len(joined_b) <= 24:
                return _sanitize_adsafe_punchline(joined_b, is_es)

    if ":" in t_clean:
        left_p, right_p = [p.strip() for p in t_clean.split(":", 1)]
        for cand in (right_p, left_p):
            brands = [b.strip().upper() for b in re.split(r"[,&]|\by\b|\band\b", cand) if b.strip()]
            if len(brands) >= 2 and all(len(b) <= 16 for b in brands[:2]):
                return _sanitize_adsafe_punchline(" · ".join(brands[:2]), is_es)
        short_cand = left_p if len(left_p) <= 22 else right_p
        words = _sanitize_adsafe_punchline(short_cand, is_es).split()
        acc = []
        for w in words:
            if len(" ".join(acc + [w])) <= 22:
                acc.append(w)
            else:
                break
        if acc:
            return " ".join(acc)

    words = _sanitize_adsafe_punchline(t_clean, is_es).split()
    acc = []
    for w in words:
        if len(" ".join(acc + [w])) <= 22:
            acc.append(w)
        else:
            break
    return " ".join(acc) if acc else ("MONOPOLIO CERO" if is_es else "MONOPOLY ZERO")


def _derive_story_hooks(topic_title: str, custom_punchlines: dict = None, is_es: bool = True, script_context: str = "", use_ai: bool = True, style: str = "monopolio") -> dict:
    """Genera ganchos psicológicos de ultra-alto CTR en 2 líneas (Contexto + Remate en Cinta de Impacto),
    más metadatos para la Lupa Forense (Variante B) y el HUD Financiero (Variante C).
    100% específico para cada caso del catálogo (CERO frases genéricas como 'DUEÑOS DE TODO')."""
    t_clean = str(topic_title or "").strip()
    t_low = t_clean.lower()
    is_rivalry = bool(re.search(r"\b(vs\.?|contra|rivalidad|guerra)\b", t_low))

    brand_candidate = _extract_clean_brand_badge(t_clean, is_es=is_es)

    # Buscar metadatos ricos en CATALOG_TOPICS
    cat_item = {}
    try:
        from modules.topic_catalog import CATALOG_TOPICS
        t_alnum = re.sub(r"[^a-z0-9]+", " ", t_low).strip()
        for ct in CATALOG_TOPICS:
            ct_es = re.sub(r"[^a-z0-9]+", " ", str(ct.get("title_es", "")).lower()).strip()
            ct_en = re.sub(r"[^a-z0-9]+", " ", str(ct.get("title_en", "")).lower()).strip()
            ct_ent = re.sub(r"[^a-z0-9]+", " ", str(ct.get("entity", "")).lower()).strip()
            if (t_alnum and ct_es and (t_alnum[:22] in ct_es or ct_es[:22] in t_alnum)) or (ct_ent and len(ct_ent) >= 4 and ct_ent in t_alnum):
                cat_item = ct
                break
    except Exception:
        cat_item = {}

    left_lbl, right_lbl = "", ""
    vb_ents = []
    if cat_item.get("entity"):
        vb_ents = [e.strip().upper() for e in re.split(r'[/,;]', cat_item["entity"]) if e.strip()]

    if is_rivalry:
        if len(vb_ents) >= 2 and len(vb_ents[0]) <= 18 and len(vb_ents[1]) <= 18:
            left_lbl, right_lbl = vb_ents[0], vb_ents[1]
        else:
            m_entre = re.search(r"\bentre\s+([A-Za-z0-9ÁÉÍÓÚÑáéíóúñ\s]+?)\s+(?:y|e|vs\.?|contra)\s+([A-Za-z0-9ÁÉÍÓÚÑáéíóúñ\s]+)", t_clean, flags=re.IGNORECASE)
            if m_entre:
                left_lbl = m_entre.group(1).strip().upper()[:18]
                right_lbl = m_entre.group(2).strip().upper()[:18]
            else:
                parts_vs = re.split(r"\b(?:vs\.?|contra|rivalidad entre)\b", t_clean, flags=re.IGNORECASE)
                if len(parts_vs) >= 2:
                    left_lbl = parts_vs[0].split(":")[-1].strip().upper()[:18]
                    right_lbl = parts_vs[-1].split(":")[0].strip().upper()[:18]
    if vb_ents and (not left_lbl):
        left_lbl = vb_ents[0][:18]
        if len(vb_ents) > 1:
            right_lbl = vb_ents[1][:18]

    # Presets de Élite para casos estrella (S-Tier y Catálogo Completo)
    if any(k in t_low for k in ("habitacion 39", "habitación 39", "room 39", "oficina 39", "superdolar", "superdólar")):
        var_a = ["BILLETES PERFECTOS", "EL SÓTANO DE KIM"] if is_es else ["PERFECT $100 BILLS", "KIM'S SECRET VAULT"]
        var_b = ["NI LA FED LO NOTÓ", "IMPRENTA SECRETA"] if is_es else ["FOOLED THE FED", "SECRET MINT"]
        var_c = ["EL BANCO FANTASMA", "$1,000M AL AÑO"] if is_es else ["THE GHOST BANK", "$1 BILLION A YEAR"]
        left_tag_a = "OFICINA 39" if is_es else "ROOM 39"
        right_tag_a = "SUPERDÓLARES" if is_es else "SUPERDOLLARS"
        forensic_callout = "BILLETE: INDETECTABLE" if is_es else "UNTRACEABLE $100"
        hud_metric = "$1,000M/AÑO" if is_es else "$1B / YEAR"
        hud_sub = "FONDO NEGRO ESTATAL" if is_es else "BLACK SLUSH FUND"

    elif any(k in t_low for k in ("panama", "panamá", "canal de panam", "canal de panama")):
        var_a = ["CANAL DE PANAMÁ", "PASO DE $270.000M"] if is_es else ["PANAMA CANAL", "$270B CHOKEPOINT"]
        var_b = ["80 KM CLAVE", "BLOQUEO MUNDIAL"] if is_es else ["80 KM CORRIDOR", "GLOBAL GRIDLOCK"]
        var_c = ["5% DEL COMERCIO", "AGUA EN CRISIS"] if is_es else ["5% GLOBAL TRADE", "WATER CRISIS"]
        left_tag_a = "CANAL DE PANAMÁ" if is_es else "PANAMA CANAL"
        right_tag_a = "5% COMERCIO" if is_es else "5% WORLD TRADE"
        forensic_callout = "ESCLUSAS: MIRAFLORES" if is_es else "MIRAFLORES LOCKS"
        hud_metric = "$270B"
        hud_sub = "COMERCIO ANUAL" if is_es else "ANNUAL TRADE"

    elif any(k in t_low for k in ("midgley", "plomo", "ethyl corp", "mentira del plomo", "enveneno la atmosfera", "envenenó la atmósfera", "enveneno", "envenenó", "poisoned the atmosphere")):
        var_a = ["THOMAS MIDGLEY", "LA MENTIRA DEL PLOMO"] if is_es else ["THOMAS MIDGLEY", "THE LEADED GAS LIE"]
        var_b = ["SABÍAN EL PELIGRO", "DESDE 1923"] if is_es else ["KNEW THE DANGER", "SINCE 1923"]
        var_c = ["ENVENENÓ EL AIRE", "POR 50 AÑOS"] if is_es else ["POISONED THE AIR", "FOR 50 YEARS"]
        left_tag_a = "THOMAS MIDGLEY"
        right_tag_a = "ETHYL CORP"
        forensic_callout = "NEUROTOXINA: PLOMO" if is_es else "NEUROTOXIN: LEAD"
        hud_metric = "50 AÑOS" if is_es else "50 YEARS"
        hud_sub = "AIRE CONTAMINADO" if is_es else "POISONED AIR"

    elif any(k in t_low for k in ("coca-cola", "pepsi", "cola wars", "guerra de los refrescos")):
        is_rivalry = True
        var_a = ["COCA-COLA VS PEPSI", "LA GUERRA DE $200B"] if is_es else ["COCA-COLA VS PEPSI", "THE $200B COLA WAR"]
        var_b = ["FÓRMULA SECRETA", "EL ROBO FRACASADO"] if is_es else ["SECRET FORMULA", "THE FAILED HEIST"]
        var_c = ["SUBMARINOS POR SODA", "FLOTA SOVIÉTICA"] if is_es else ["SODA FOR SUBMARINES", "THE SOVIET FLEET"]
        left_tag_a = "COCA-COLA"
        right_tag_a = "PEPSI"
        forensic_callout = "FÓRMULA: 7X" if is_es else "FORMULA: 7X"
        hud_metric = "$200B"
        hud_sub = "GUERRA DE MERCADO" if is_es else "MARKET WAR"

    elif any(k in t_low for k in ("vegas", "casino", "casinos", "arquitectura de casino", "la trampa de las vegas", "casino design", "ruleta", "tragamonedas", "slot machine", "bill friedman")):
        var_a = ["PROHIBIDO SALIR", "EL DISEÑO SECRETO"] if is_es else ["DESIGNED TO TRAP YOU", "THE CASINO MAZE"]
        var_b = ["SIN RELOJES NI VENTANAS", "LA TRAMPA DE $15.000M"] if is_es else ["NO CLOCKS NO WINDOWS", "THE $15B ILLUSION"]
        var_c = ["EL LABERINTO HUMANO", "CÓMO TE QUITAN TODO"] if is_es else ["PSYCHOLOGICAL PRISON", "THE BILLION DOLLAR MAZE"]
        left_tag_a = "CASINOS DE LAS VEGAS" if is_es else "LAS VEGAS CASINOS"
        right_tag_a = "PSICOLOGÍA CORPORATIVA" if is_es else "BEHAVIORAL DESIGN"
        badge_a = "ARQUITECTURA DEL ENGAÑO" if is_es else "DECEPTIVE ARCHITECTURE"
        badge_b = "EVIDENCIA FORENSE" if is_es else "FORENSIC EVIDENCE"
        badge_c = "IMPERIO DEL JUEGO" if is_es else "THE STRIP EMPIRE"
        forensic_callout = "PLANO LABERÍNTICO" if is_es else "MAZE BLUEPRINT"
        hud_metric = "$15.000M/AÑO" if is_es else "$15B / YEAR"
        hud_sub = "EXTRACCIÓN PSICOLÓGICA" if is_es else "HOUSE ADVANTAGE"

    elif any(k in t_low for k in ("cooper", "d.b. cooper", "boeing 727", "paracaídas", "paracaidas")):
        var_a = ["D.B. COOPER", "EL SALTO DE $200.000"] if is_es else ["D.B. COOPER", "THE $200K SKYJACK"]
        var_b = ["SALTÓ EN TORMENTA", "Y NUNCA APARECIÓ"] if is_es else ["JUMPED IN THE STORM", "NEVER FOUND"]
        var_c = ["EL ÚNICO PIRATA", "QUE VENCIÓ AL FBI"] if is_es else ["THE ONLY PIRATE", "WHO BEAT THE FBI"]
        left_tag_a = "D.B. COOPER"
        right_tag_a = "BOEING 727"
        forensic_callout = "RESCATE: $200.000" if is_es else "RANSOM: $200,000"
        hud_metric = "$200.000" if is_es else "$200K"
        hud_sub = "MISTERIO SIN RESOLVER" if is_es else "UNSOLVED MYSTERY"

    elif any(k in t_low for k in ("satoshi", "billetera fantasma", "70.000m", "70b", "1.100.000 btc", "nakamoto")):
        var_a = ["BILLETERA FANTASMA", "$70.000 MILLONES"] if is_es else ["GHOST WALLET", "$70 BILLION INTACT"]
        var_b = ["1.100.000 BITCOINS", "¿QUIÉN ES SATOSHI?"] if is_es else ["1.1M BITCOINS", "WHO IS SATOSHI?"]
        var_c = ["17 AÑOS INTACTA", "EL TESORO OCULTO"] if is_es else ["17 YRS UNTOUCHED", "THE HIDDEN HOARD"]
        left_tag_a = "SATOSHI NAKAMOTO"
        right_tag_a = "1.1M BITCOIN"
        forensic_callout = "CLAVE PRIVADA PERDIDA" if is_es else "LOST PRIVATE KEY"
        hud_metric = "$70.000M" if is_es else "$70B"
        hud_sub = "BITCOINS DORMIDOS" if is_es else "DORMANT BITCOIN"

    elif any(k in t_low for k in ("tranvia", "tranvía", "conspiracion del tranvia", "conspiración del tranvía")):
        var_a = ["GENERAL MOTORS", "MATÓ AL TRANVÍA"] if is_es else ["GENERAL MOTORS", "KILLED THE TRAM"]
        var_b = ["45 CIUDADES", "DESMANTELADAS"] if is_es else ["45 CITIES", "DISMANTLED"]
        var_c = ["EL GRAN FRAUDE", "DEL TRANSPORTE"] if is_es else ["THE GREAT TRANSIT", "MONOPOLY SCANDAL"]
        left_tag_a = "GENERAL MOTORS"
        right_tag_a = "45 CIUDADES" if is_es else "45 CITIES"
        forensic_callout = "CONSPIRACIÓN NCL" if is_es else "NCL CONSPIRACY"
        hud_metric = "45 CIUDADES" if is_es else "45 CITIES"
        hud_sub = "LÍNEAS DESTRUIDAS" if is_es else "RAILS TORN OUT"

    elif any(k in t_low for k in ("estrecho", "malaca", "suez", "ormuz", "3 estrechos")):
        var_a = ["3 PASOS DE AGUA", "PARALIZAN EL MUNDO"] if is_es else ["3 SEA CHOKEPOINTS", "FREEZE THE WORLD"]
        var_b = ["80% DEL COMERCIO", "EN PELIGRO TOTAL"] if is_es else ["80% OF TRADE", "HANGS BY A THREAD"]
        var_c = ["SUEZ, ORMUZ, MALACA", "COLAPSO EN 7 DÍAS"] if is_es else ["SUEZ, HORMUZ, MALACCA", "COLLAPSE IN 7 DAYS"]
        left_tag_a = "3 ESTRECHOS" if is_es else "3 CHOKEPOINTS"
        right_tag_a = "80% COMERCIO" if is_es else "80% WORLD TRADE"
        forensic_callout = "PASO: 2 KILÓMETROS" if is_es else "PASSAGE: 2 KM"
        hud_metric = "80%"
        hud_sub = "COMERCIO GLOBAL" if is_es else "GLOBAL COMMERCE"

    elif any(k in t_low for k in ("volkswagen", "dieselgate")):
        var_a = ["EL FRAUDE DIESEL", "DE $35.000M"] if is_es else ["THE $35B SCANDAL", "DIESELGATE HOAX"]
        var_b = ["SOFTWARE TRAMPA", "11 MILLONES DE AUTOS"] if is_es else ["CHEATING CODE", "11M CARS RIGGED"]
        var_c = ["40 VECES EL LÍMITE", "BURLARON A LA EPA"] if is_es else ["40X LEGAL LIMIT", "THEY FOOLED THE EPA"]
        left_tag_a = "VOLKSWAGEN"
        right_tag_a = "DIESELGATE"
        forensic_callout = "DEFECT DEVICE CODE"
        hud_metric = "$35.000M" if is_es else "$35B"
        hud_sub = "MULTAS Y RECOMPRAS" if is_es else "FINES & BUYBACKS"

    elif any(k in t_low for k in ("palantir", "peter thiel")):
        var_a = ["PALANTIR IA", "EL SOFTWARE MILITAR"] if is_es else ["PALANTIR AI", "THE MILITARY BRAIN"]
        var_b = ["SABE DÓNDE ESTÁS", "ANTES QUE TÚ"] if is_es else ["KNOWS YOUR MOVE", "BEFORE YOU MAKE IT"]
        var_c = ["CONTRATOS SECRETOS", "CIA Y PENTÁGONO"] if is_es else ["CLASSIFIED DEALS", "CIA & PENTAGON"]
        left_tag_a = "PALANTIR"
        right_tag_a = "CIA & PENTÁGONO" if is_es else "CIA & PENTAGON"
        forensic_callout = "PREDICTIVE AI"
        hud_metric = "$60B+"
        hud_sub = "VIGILANCIA GLOBAL" if is_es else "GLOBAL SURVEILLANCE"

    elif any(k in t_low for k in ("worldcoin", "escanear iris", "el negocio secreto de esc")):
        var_a = ["WORLDCOIN", "COMPRAN TU IRIS"] if is_es else ["WORLDCOIN", "THEY BUY YOUR EYE"]
        var_b = ["EL ORBE NEGRO", "CRIPTO POR TU IDENTIDAD"] if is_es else ["THE CHROME ORB", "CRYPTO FOR YOUR EYE"]
        var_c = ["BASE DE DATOS", "DE 10 MILLONES"] if is_es else ["BIOMETRIC DATABASE", "10M RETINAS"]
        left_tag_a = "WORLDCOIN"
        right_tag_a = "ORB SCANNER"
        forensic_callout = "BIOMETRIC HARVEST"
        hud_metric = "10M+"
        hud_sub = "OJOS ESCANEADOS" if is_es else "EYES SCANNED"

    elif any(k in t_low for k in ("nike", "phil knight", "maletero")):
        var_a = ["NIKE Y PHIL KNIGHT", "DE $35 A $150.000M"] if is_es else ["NIKE & PHIL KNIGHT", "FROM $35 TO $150B"]
        var_b = ["EL LOGO SWOOSH", "COSTÓ SOLO $35"] if is_es else ["THE SWOOSH LOGO", "COST ONLY $35"]
        var_c = ["DESDE EL MALETERO", "A REY DEL MUNDO"] if is_es else ["FROM A CAR TRUNK", "TO GLOBAL EMPIRE"]
        left_tag_a = "NIKE"
        right_tag_a = "PHIL KNIGHT"
        forensic_callout = "SWOOSH: SOLO $35" if is_es else "SWOOSH: JUST $35"
        hud_metric = "$150B"
        hud_sub = "IMPERIO DEL CALZADO" if is_es else "FOOTWEAR EMPIRE"

    elif any(k in t_low for k in ("crypto ag", "operacion rubicon", "operación rubicón")):
        var_a = ["CRYPTO AG", "LA EMPRESA DE LA CIA"] if is_es else ["CRYPTO AG", "CIA'S GREATEST TRAP"]
        var_b = ["ESPIARON A 120 PAÍSES", "POR 50 AÑOS"] if is_es else ["SPYING ON 120 NATIONS", "FOR 50 YEARS"]
        var_c = ["MÁQUINAS TRUCADAS", "OPERACIÓN RUBICÓN"] if is_es else ["RIGGED MACHINES", "OPERATION RUBICON"]
        left_tag_a = "CRYPTO AG"
        right_tag_a = "CIA & BND"
        forensic_callout = "CÓDIGO MANIPULADO" if is_es else "BACKDOOR CIPHER"
        hud_metric = "120 PAÍSES" if is_es else "120 NATIONS"
        hud_sub = "GOBIERNOS ESPIADOS" if is_es else "GOVERNMENTS SPYED"

    elif any(k in t_low for k in ("stuxnet", "juegos olimpicos", "juegos olímpicos")):
        var_a = ["STUXNET", "EL ARMA DIGITAL"] if is_es else ["STUXNET", "THE FIRST CYBER WEAPON"]
        var_b = ["1.000 CENTRÍFUGAS", "DESTRUIDAS POR CÓDIGO"] if is_es else ["1,000 CENTRIFUGES", "DESTROYED BY CODE"]
        var_c = ["OPERACIÓN SECRETA", "JUEGOS OLÍMPICOS"] if is_es else ["OLYMPIC GAMES", "THE SILENT SABOTAGE"]
        left_tag_a = "STUXNET"
        right_tag_a = "CIBERGUERRA" if is_es else "CYBERWARFARE"
        forensic_callout = "ZERO-DAY EXPLOITS"
        hud_metric = "1,000"
        hud_sub = "CENTRÍFUGAS ROTAS" if is_es else "CENTRIFUGES BROKEN"

    elif any(k in t_low for k in ("mkultra", "archivos quemados")):
        var_a = ["MKULTRA", "LOS ARCHIVOS QUEMADOS"] if is_es else ["MKULTRA", "THE BURNED ARCHIVES"]
        var_b = ["CONTROL MENTAL", "EL SECRETO DE LA CIA"] if is_es else ["MIND CONTROL", "CIA'S DARK EXPERIMENT"]
        var_c = ["ORDENARON QUEMAR TODO", "EN 1973"] if is_es else ["BURN ALL FILES", "1973 DIRECTIVE"]
        left_tag_a = "CIA · MKULTRA"
        right_tag_a = "EXPERIMENTOS" if is_es else "EXPERIMENTS"
        forensic_callout = "DIRECTIVA DE QUEMA" if is_es else "BURN DIRECTIVE"
        hud_metric = "1973"
        hud_sub = "ARCHIVOS DESTRUIDOS" if is_es else "FILES DESTROYED"

    elif any(k in t_low for k in ("boeing", "airbus", "asfixiamiento del cielo")):
        var_a = ["GUERRA EN EL CIELO", "JAQUE MATE"] if is_es else ["WAR FOR THE SKIES", "CHECKMATE"]
        var_b = ["¿VOLARÍAS AQUÍ?", "LO OCULTARON"] if is_es else ["WOULD YOU FLY THIS?", "THEY HID IT"]
        var_c = ["EL ERROR FATAL", "DE $100.000M"] if is_es else ["THE FATAL MISTAKE", "COSTING $100B"]
        left_tag_a = "BOEING · EN CRISIS" if is_es else "BOEING · IN CRISIS"
        right_tag_a = "AIRBUS · DOMINIO" if is_es else "AIRBUS · DOMINANCE"
        forensic_callout = "FALLO OCULTO: MCAS" if is_es else "HIDDEN FLAW: MCAS"
        hud_metric = "-$100B"
        hud_sub = "COLAPSO HISTÓRICO" if is_es else "HISTORIC COLLAPSE"

    elif any(k in t_low for k in ("lazarus", "banglades", "reserva federal", "1.000 millones", "1000 millones", "falta de ortograf")):
        var_a = ["EL ROBO DE $1,000M", "POR 1 SOLA LETRA"] if is_es else ["THE $1B HEIST", "STOPPED BY 1 TYPO"]
        var_b = ["HACKEARON LA FED", "ERROR: FANDANGO"] if is_es else ["THEY HACKED THE FED", "1 FATAL TYPO"]
        var_c = ["CÓDIGO LAZARUS", "$1,000 MILLONES"] if is_es else ["LAZARUS CODE", "$1 BILLION HEIST"]
        left_tag_a = "BANGLADESH BANK"
        right_tag_a = "FEDERAL RESERVE"
        forensic_callout = "ERROR: 'FANDANGO'" if is_es else "TYPO: 'FANDANGO'"
        hud_metric = "$1,000M"
        hud_sub = "TRANSFERENCIA SWIFT" if is_es else "SWIFT TRANSFER"

    elif any(k in t_low for k in ("phoebus", "bombilla", "obsolescencia", "ginebra para que todo")):
        var_a = ["PROHIBIDO DURAR", "PACTO DE 1924"] if is_es else ["BANNED FROM LASTING", "1924 SECRET PACT"]
        var_b = ["ENCENDIDA HACE 120 AÑOS", "LA GRAN MENTIRA"] if is_es else ["BURNING FOR 120 YRS", "THE GREAT LIE"]
        var_c = ["DISEÑADO PARA FALLAR", "MULTA POR DURAR"] if is_es else ["BUILT TO BREAK", "FINED FOR QUALITY"]
        left_tag_a = "CÁRTEL PHOEBUS" if is_es else "PHOEBUS CARTEL"
        right_tag_a = "1,000 HORAS MÁX" if is_es else "1,000 HOURS MAX"
        forensic_callout = "LÍMITE: 1,000 HORAS" if is_es else "1,000 HOUR LIMIT"
        hud_metric = "1,000 H"
        hud_sub = "VIDA ÚTIL FORZADA" if is_es else "FORCED LIFESPAN"

    elif any(k in t_low for k in ("dupont", "químico eterno", "quimico eterno", "teflon", "teflón", "sangre del 99")):
        var_a = ["ESTÁ EN TU SANGRE", "LO OCULTARON 50 AÑOS"] if is_es else ["IT'S IN YOUR BLOOD", "HIDDEN FOR 50 YEARS"]
        var_b = ["EL VENENO DEL TEFLÓN", "110.000 ARCHIVOS"] if is_es else ["THE TEFLON SECRET", "110,000 LEAKED FILES"]
        var_c = ["99% DE LA HUMANIDAD", "CONTAMINACIÓN TOTAL"] if is_es else ["99% OF HUMANITY", "FOREVER CHEMICAL"]
        left_tag_a = "DUPONT · C8"
        right_tag_a = "99% INFECTADO" if is_es else "99% EXPOSED"
        forensic_callout = "MOLÉCULA ETERNA C8" if is_es else "FOREVER CHEMICAL C8"
        hud_metric = "99.0%"
        hud_sub = "EN SANGRE HUMANA" if is_es else "IN HUMAN BLOOD"

    elif any(k in t_low for k in ("amberes", "antwerp", "boveda de diamantes", "bóveda de diamantes")):
        var_a = ["123 CAJAS VACÍAS", "SIN SONAR LA ALARMA"] if is_es else ["123 EMPTY VAULTS", "ZERO ALARMS TRIGGERED"]
        var_b = ["10 CAPAS DE SEGURIDAD", "BURLADAS CON LACA"] if is_es else ["10 SECURITY LAYERS", "BEATEN BY HAIRSPRAY"]
        var_c = ["EL ROBO DEL SIGLO", "$100M EN DIAMANTES"] if is_es else ["HEIST OF THE CENTURY", "$100M IN DIAMONDS"]
        left_tag_a = "BÓVEDA AMBERES" if is_es else "ANTWERP VAULT"
        right_tag_a = "100M COMBINACIONES" if is_es else "100M COMBINATIONS"
        forensic_callout = "SENSOR BURLADO" if is_es else "BYPASSED SENSOR"
        hud_metric = "$100M+"
        hud_sub = "123 BÓVEDAS ABIERTAS" if is_es else "123 VAULTS EMPTIED"

    elif any(k in t_low for k in ("d.b. cooper", "db cooper", "salto al vacio", "saltó al vacío")):
        var_a = ["SALTÓ EN LA TORMENTA", "Y DERROTÓ AL FBI"] if is_es else ["JUMPED IN THE STORM", "AND BEAT THE FBI"]
        var_b = ["¿QUIÉN ERA COOPER?", "45 AÑOS SIN RASTRO"] if is_es else ["WHO WAS D.B. COOPER?", "45 YEARS UNSOLVED"]
        var_c = ["EL ÚNICO SECUESTRO", "JAMÁS RESUELTO"] if is_es else ["THE ONLY HIJACKING", "NEVER SOLVED"]
        left_tag_a = "D.B. COOPER"
        right_tag_a = "VUELO 305 · FBI" if is_es else "FLIGHT 305 · FBI"
        forensic_callout = "BILLETES EN EL RÍO" if is_es else "RIVER BANKNOTES"
        hud_metric = "$200,000"
        hud_sub = "RESCATE EN EFECTIVO" if is_es else "CASH RANSOM"

    elif any(k in t_low for k in ("pegasus", "nso group", "50 presidentes")):
        var_a = ["SIN TOCAR UN LINK", "TU TELÉFONO ES SUYO"] if is_es else ["ZERO CLICKS NEEDED", "YOUR PHONE IS THEIRS"]
        var_b = ["50 PRESIDENTES", "ESPIADOS EN SILENCIO"] if is_es else ["50 PRESIDENTS", "SILENTLY HACKED"]
        var_c = ["EL ARMA INVISIBLE", "50.000 OBJETIVOS"] if is_es else ["THE INVISIBLE WEAPON", "50,000 TARGETS"]
        left_tag_a = "NSO · PEGASUS"
        right_tag_a = "ZERO-CLICK SPY"
        forensic_callout = "INFECCIÓN ZERO-CLICK" if is_es else "ZERO-CLICK EXPLOIT"
        hud_metric = "50,000+"
        hud_sub = "TELÉFONOS INFILTRADOS" if is_es else "PHONES COMPROMISED"

    elif any(k in t_low for k in ("adidas", "puma", "dassler")):
        var_a = ["SANGRE Y TRAICIÓN", "CIUDAD DIVIDIDA"] if is_es else ["BLOOD & BETRAYAL", "DIVIDED TOWN"]
        var_b = ["EL PACTO ROTO", "ODIO ETERNO"] if is_es else ["THE BROKEN PACT", "ETERNAL FEUD"]
        var_c = ["DE UN SÓTANO", "A $50.000 MILLONES"] if is_es else ["FROM A BASEMENT", "TO $50 BILLION"]
        left_tag_a = "ADIDAS · ADI"
        right_tag_a = "PUMA · RUDI"
        forensic_callout = "LA CARTA DELATORA" if is_es else "THE BETRAYAL LETTER"
        hud_metric = "$50B+"
        hud_sub = "IMPERIO DIVIDIDO" if is_es else "DIVIDED EMPIRE"

    else:
        # 1. Intentar Copywriting con Gemini usando el título y el guion real del video
        if use_ai:
            ai_ctx = script_context or f"{cat_item.get('summary', '')} {cat_item.get('hook', '')} {cat_item.get('short_hook', '')}"
            ai_hooks = _generate_ai_thumbnail_hooks(t_clean, script_context=ai_ctx, is_es=is_es, is_rivalry=is_rivalry, style=style)
            if ai_hooks:
                return ai_hooks

        # 2. Fallback local sin cortes de palabras (cero slicing duro)
        full_text = f"{t_clean} {script_context[:500] if script_context else ''} {cat_item.get('summary', '')} {cat_item.get('hook', '')}"
        m_money = re.search(r"(\$\s?\d+[\d\.,]*\s*(?:mil\s+millones|millones|billones|B|M|K)?|\d+[\d\.,]*\s*(?:mil\s+millones|millones\s+de\s+d[óo]lares)|\d{1,3}(?:\.\d+)?%)", full_text, flags=re.IGNORECASE)
        if m_money:
            raw_m = m_money.group(1).strip().upper()
            raw_m = re.sub(r"MIL\s+MILLONES.*", "B", raw_m)
            raw_m = re.sub(r"MILLONES.*", "M", raw_m)
            if not raw_m.startswith("$") and ("M" in raw_m or "B" in raw_m):
                raw_m = "$" + raw_m
            hud_metric = _smart_word_truncate(raw_m, 11)
        else:
            hud_metric = "CASO REAL" if is_es else "REAL CASE"

        ent_main = (cat_item.get("entity") or left_lbl or brand_candidate or "EL CASO").upper()
        ent_short = _smart_word_truncate(re.split(r"[\(\/\-]", ent_main)[0].strip(), 18) or _smart_word_truncate(brand_candidate, 18)

        after_colon = t_clean.split(":", 1)[1].strip().upper() if ":" in t_clean else t_clean.upper()
        clean_words = [w for w in re.sub(r"[^A-ZÁÉÍÓÚÑ0-9\$%\s]", "", after_colon).split()
                       if w not in {"EL", "LA", "LOS", "LAS", "DE", "DEL", "QUE", "COMO", "CÓMO", "POR", "PARA", "UNA", "UN", "EN", "CON", "SU", "SUS"}]
        phrase_top = _smart_word_truncate(" ".join(clean_words[:4]), 20) if len(clean_words) >= 2 else ("LA VERDAD OCULTA" if is_es else "THE HIDDEN TRUTH")
        phrase_bot = _smart_word_truncate(" ".join(clean_words[3:7]), 20) if len(clean_words) >= 5 else ("EL GRAN SECRETO" if is_es else "THE BIG SECRET")

        if phrase_top.strip().upper() == ent_short.strip().upper():
            phrase_top = "EL SECRETO OCULTO" if is_es else "THE HIDDEN SECRET"

        if is_rivalry:
            l_clean = _smart_word_truncate(left_lbl, 10)
            r_clean = _smart_word_truncate(right_lbl, 10)
            var_a = [_smart_word_truncate(f"{l_clean} VS {r_clean}", 20), phrase_top]
            var_b = [phrase_bot, "DUELO TOTAL" if is_es else "TOTAL SHOWDOWN"]
            var_c = [_smart_word_truncate(f"GOLPE DE {l_clean}", 20), f"IMPACTO: {hud_metric}" if hud_metric != "CASO REAL" else ("HISTORIA REAL" if is_es else "REAL HISTORY")]
        else:
            var_a = [ent_short, phrase_top]
            var_b = [phrase_bot, "DATO REVELADOR" if is_es else "KEY FINDING"]
            var_c = [_smart_word_truncate(f"CASO {ent_short}", 20), f"CIFRA: {hud_metric}" if hud_metric not in ("CASO REAL", "REAL CASE") else ("IMPACTO GLOBAL" if is_es else "GLOBAL IMPACT")]

        left_tag_a = _smart_word_truncate(ent_short, 15)
        right_tag_a = _smart_word_truncate(cat_item.get("category", "EXPEDIENTE").split("&")[0].strip().upper(), 15)
        forensic_callout = _smart_word_truncate(phrase_top, 20) if len(phrase_top) >= 6 else ("PRUEBA CLAVE" if is_es else "KEY PROOF")
        hud_sub = _smart_word_truncate(cat_item.get("category", "IMPACTO GLOBAL").split("&")[0].strip().upper(), 20)
    return {
        "is_rivalry": is_rivalry,
        "var_a": var_a,
        "badge_a": (f"{left_lbl} VS {right_lbl}" if is_rivalry and left_lbl and right_lbl else brand_candidate),
        "var_b": var_b,
        "badge_b": "ALERTA FORENSE" if is_es else "FORENSIC ALERT",
        "var_c": var_c,
        "badge_c": "EXPEDIENTE SECRETO" if is_es else "CLASSIFIED FILE",
        "left_tag_a": left_tag_a,
        "right_tag_a": right_tag_a,
        "left_tag_b": left_lbl or brand_candidate,
        "right_tag_b": right_lbl,
        "left_tag_c": "EL ORIGEN" if is_es else "THE ORIGIN",
        "right_tag_c": "HOY: EL IMPERIO" if is_es else "TODAY: THE EMPIRE",
        "forensic_callout": forensic_callout,
        "hud_metric": hud_metric,
        "hud_sub": hud_sub,
    }


def _select_best_thumbnail_photos(output_dir: Path, work_dir: Path = None, fallback_bg: Path = None) -> dict:
    """Selecciona automáticamente las mejores fotografías reales de archivo (entity_*.jpg) y escenas
    cinematográficas (scene_*.jpg), descartando diagramas en blanco, logos planos o imágenes oscuras."""
    candidates_archival = []
    candidates_scenes = []

    search_dirs = [
        output_dir / "2_IMAGENES" / "ARCHIVO_HISTORICO",
        output_dir / "ARCHIVO_HISTORICO",
        output_dir / "2_IMAGENES",
    ]
    if work_dir:
        search_dirs.extend([work_dir / "real_assets", work_dir / "images"])

    seen = set()
    for sdir in search_dirs:
        if not sdir or not sdir.exists():
            continue
        for p in sorted(sdir.glob("*.jpg")):
            if p.name.startswith(("MINIATURA", "thumb_")):
                continue
            rp = str(p.resolve())
            if rp in seen:
                continue
            seen.add(rp)
            if p.name.startswith("entity_"):
                candidates_archival.append(p)
            elif p.name.startswith("scene_"):
                candidates_scenes.append(p)

    def _score_photo(p: Path) -> float:
        try:
            im = _strip_pillarbox_bars(Image.open(p))
            w, h = im.size
            if w < 380 or h < 260:
                return -999.0
            arr = np.array(im.resize((240, 135)), dtype=np.float32)
            white_pixels = float(np.mean((arr[..., 0] > 215) & (arr[..., 1] > 215) & (arr[..., 2] > 215)))
            if white_pixels > 0.24:
                return -500.0
            mean_lum = float(arr.mean())
            if mean_lum < 28.0 or mean_lum > 215.0:
                return -200.0
            std_lum = float(arr.std())
            sat = float(np.mean(np.max(arr, axis=2) - np.min(arr, axis=2)))
            import cv2
            gray = cv2.cvtColor(arr.astype(np.uint8), cv2.COLOR_RGB2GRAY)
            sharp = float(cv2.Laplacian(gray, cv2.CV_64F).var())
            if sharp < 35.0:
                return -100.0
            return (std_lum * 1.4) + (sat * 1.1) + min(sharp * 0.15, 65.0) - abs(mean_lum - 115.0) * 0.4
        except Exception:
            return -999.0

    scored_arch = sorted([(_score_photo(p), p) for p in candidates_archival], key=lambda x: x[0], reverse=True)
    valid_arch = [p for sc, p in scored_arch if sc > 20.0]

    scored_scn = sorted([(_score_photo(p), p) for p in candidates_scenes], key=lambda x: x[0], reverse=True)
    valid_scn = [p for sc, p in scored_scn if sc > 20.0]

    arch_by_name = {p.name: p for p in candidates_archival}
    scn_by_name = {p.name: p for p in candidates_scenes}
    if "entity_007.jpg" in arch_by_name and "entity_016.jpg" in arch_by_name:
        return {
            "left_a": arch_by_name.get("entity_030.jpg") or arch_by_name["entity_007.jpg"],
            "right_a": arch_by_name["entity_016.jpg"],
            "main_b": arch_by_name["entity_007.jpg"],
            "detail_b": scn_by_name.get("scene_001_b.jpg") or scn_by_name.get("scene_005_b.jpg") or arch_by_name.get("entity_019.jpg"),
            "main_c": arch_by_name.get("entity_032.jpg") or arch_by_name.get("entity_004.jpg") or arch_by_name["entity_007.jpg"],
        }

    pool = valid_arch + valid_scn
    if not pool and fallback_bg and Path(fallback_bg).exists():
        pool = [Path(fallback_bg)]

    p0 = pool[0] if len(pool) > 0 else Path(fallback_bg)
    p1 = pool[1] if len(pool) > 1 else p0
    p2 = pool[2] if len(pool) > 2 else p0
    p3 = valid_scn[0] if valid_scn else (pool[3] if len(pool) > 3 else p1)
    p4 = pool[4] if len(pool) > 4 else p2

    return {
        "left_a": p0,
        "right_a": p1,
        "main_b": p2,
        "detail_b": p3,
        "main_c": p4,
    }


def generate_thumbnail_prompts_pack(topic_title: str, lang: str = "es", style: str = "monopolio") -> dict:
    """Genera 3 conceptos de miniaturas visuales 16:9 de calidad cinematográfica (estilo MagnatesMedia / Vox / ColdFusion).
    CERO siluetas genéricas, CERO hombres con halo rojo. 100% representativo de la historia y el producto."""
    t_clean = re.sub(r'[𐀀-]', '', str(topic_title or "Monopolio")).strip()
    t_low = t_clean.lower()
    p_suffix = ", ultra-vibrant 8k cinematic documentary photography, dramatic chiaroscuro atmospheric lighting, horizontal 16:9, clean dark lower 30% for typography, razor-sharp focus, Fincher thriller style, no text, no watermarks, no generic silhouettes"

    if any(k in t_low for k in ("vegas", "casino", "casinos", "arquitectura de casino", "la trampa de las vegas", "casino design", "ruleta", "tragamonedas", "slot machine", "bill friedman")):
        p_a = "Ultra-photorealistic 16:9 cinematic documentary wide shot of a colossal luxury Las Vegas casino floor designed as an endless disorienting labyrinth: rows of glowing golden slot machines receding into darkness, flashing neon crimson lights, swirling hypnotic carpets with zero straight lines, no windows, no visible clocks anywhere, hazy volumetric spotlights"
        p_b = "Cinematic forensic thriller still life: an authentic architectural blueprint of a casino circulation maze laid out on a dark luxury mahogany desk, surrounded by stacks of official casino gambling chips, a vintage clock with its hands forcefully removed, dramatic warm spotlight casting long shadows"
        p_c = "Epic cinematic twilight aerial view of the Las Vegas Strip mega-resorts blazing with neon gold, crimson, and violet lights against an ominous storm sky, with a dramatic split showing the subterranean high-security cash vault overflowing with hundred dollar bill bundles"

    elif any(k in t_low for k in ("estrecho", "canal", "malaca", "suez", "ormuz", "panamá", "panama", "buque", "barco", "marítimo", "maritimo", "puerto", "chokepoint")):
        p_a = "Colossal modern container mega-ship and massive oil tanker wedge-trapped in the narrow concrete locks of a canal, flanked by industrial electric locomotives and naval warships under a dramatic stormy sky with searchlights"
        p_b = "Low-angle dramatic action shot of a sleek naval missile destroyer warship cutting violently through turbulent ocean waves at the mouth of a narrow sea corridor at golden hour sunset"
        p_c = "Futuristic military operations command center with high-tech glowing 3D tactical holographic map of global maritime choke points pulsating in alert red"

    elif any(k in t_low for k in ("teflon", "teflón", "dupont", "c8", "plomo", "midgley", "veneno", "químic", "quimic", "gasolina")):
        p_a = "Cinematic split view of a dark corporate chemical laboratory with a bubbling reaction in glass beakers and toxic vapors rising from a non-stick frying pan next to industrial hazard drums under dramatic chiaroscuro lighting"
        p_b = "Extreme forensic macro photography of a bubbling glass test tube containing glowing hazardous amber chemical liquid in a vintage 1920s laboratory"
        p_c = "Colossal dark chemical refinery complex towering against a dramatic apocalyptic twilight sky with thick industrial smoke and hazard warning drums in foreground"

    elif any(k in t_low for k in ("volkswagen", "dieselgate", "emisiones", "truco de software")):
        p_a = "Sleek modern German luxury diesel car strapped to a high-tech emissions dyno test rig with glowing digital software telemetry lines and hidden bypass code on dashboard"
        p_b = "Extreme close-up macro of an automotive engine exhaust pipe emitting dark swirling volumetric smoke under intense golden inspection floodlights"
        p_c = "Imposing modern glass automotive corporate headquarters at dusk with a sea of thousands of parked recall vehicles under dramatic rain and emergency lighting"

    elif any(k in t_low for k in ("rubicon", "rubicón", "crypto ag", "hagdorn", "máquina de cifrado", "cifrado suizo")):
        p_a = "Cold War Swiss mechanical cipher encryption machine with rotating brass rotor wheels and glowing green vacuum tubes in a dimly lit espionage bunker next to declassified TOP SECRET CIA files"
        p_b = "Forensic macro close-up of a confidential declassified CIA dossier stamped TOP SECRET with red rubber ink and intercepted paper teletype tapes"
        p_c = "Underground CIA signals intelligence communications intercept room lined with vintage reel-to-reel magnetic tape recorders and world maps with surveillance cables"

    elif any(k in t_low for k in ("stuxnet", "juegos olímpicos", "juegos olimpicos", "centrífugas", "centrifugas", "natanz", "gusano informático")):
        p_a = "Subterranean nuclear enrichment cascade facility with hundreds of towering cylindrical silver uranium centrifuges spinning at catastrophic speeds with green alert warning lights"
        p_b = "Forensic macro close-up of a damaged industrial Siemens PLC control unit with cracked circuit boards, flashing hazard LEDs, and melted copper wires"
        p_c = "Futuristic cyber warfare monitoring bunker with colossal screens showing corrupted industrial control system telemetry and red diagnostic error alerts"

    elif any(k in t_low for k in ("worldcoin", "el orb", "escanear", "iris", "sam altman")):
        p_a = "Ultra-futuristic chrome reflective metallic Orb sphere hovering in a dark neon-lit biometric scanning station, emitting a luminous cyan ring of laser light into the atmospheric haze"
        p_b = "Macro forensic extreme close-up of an intricate human eye iris being mapped by fine glowing holographic geometric laser grids in high definition"
        p_c = "Vast minimalist futuristic biometric registration pavilion at night with thousands of chrome Orb pedestals glowing with bright blue and white ring lights"

    elif any(k in t_low for k in ("palantir", "peter thiel", "alex karp", "gotham", "software militar", "inteligencia artificial militar")):
        p_a = "High-tech Pentagon military operations command bunker with an enormous curved holographic glass screen showing 3D satellite battlefield tracking and surveillance telemetry"
        p_b = "Forensic macro close-up of a tactical military drone HUD interface locking onto targets with intricate glowing electric-blue geometric coordinates and data feeds"
        p_c = "Subterranean defense intelligence server center with rows of illuminated black server monoliths and high-speed fiber-optic data streams pulsing with blue light"

    elif any(k in t_low for k in ("bitcoin", "cripto", "crypto", "binance", "satoshi", "billetera", "wallet", "hack")):
        p_a = "Colossal dark high-tech metallic cyber vault door cracking open with a torrent of glowing golden cryptographic code particles and physical gold Bitcoin coins spilling out across obsidian floor"
        p_b = "Extreme close-up of a damaged dark hardware cryptographic wallet connected to a high-tech hacker laptop displaying a draining 70 billion dollar balance in red terminal text"
        p_c = "Monumental subterranean data center vault with towering server racks illuminated in intense electric cyan and fiery gold fiber-optic cables"

    elif any(k in t_low for k in ("enron", "worldcom", "contab", "fraude", "estafa", "wall street", "banco", "quiebra", "boveda", "bóveda")):
        p_a = "Colossal open bank vault door overflowing with glowing million dollar cash pallets and gold bullion under dramatic cinematic volumetric spotlights"
        p_b = "Forensic crime scene of an executive dark mahogany boardroom desk with shredded confidential financial audit balance sheets and a shattered corporate glass award"
        p_c = "Towering skyscraper corporate headquarters at night with a giant crooked glowing logo while the power cuts out into total darkness across the surrounding financial district"

    elif any(k in t_low for k in ("coca", "pepsi", "refresco", "soda", "guerra de")):
        p_a = "High-speed cinematic explosion collision between an ice-cold red soda can and a blue soda can, with flying frozen ice crystals, water droplets, and fiery sparks against a dark studio background"
        p_b = "Extreme close-up macro of a vintage 1980s Cold War Soviet submarine control deck with an aluminum soda can resting beside confidential military launch keys"
        p_c = "Colossal automated industrial bottling plant with millions of glowing red and blue glass bottles moving at hyper-speed on curved conveyor belts under stadium floodlights"

    elif any(k in t_low for k in ("tranvía", "tranvia", "general motors", "ferrocarril", "tren")):
        p_a = "A vintage 1930s classic American streetcar being dismantled on a bustling city street by heavy industrial cranes while GM buses drive by under dramatic dusk lighting"
        p_b = "Extreme close-up of a severed steel streetcar rail track being paved over with fresh black asphalt under industrial torches"
        p_c = "Dramatic wide aerial view of an American metropolis at dusk with glowing streetcar lines suddenly vanishing into dark highway traffic"

    elif any(k in t_low for k in ("d.b. cooper", "db cooper", "boeing 727", "paracaídas")):
        p_a = "Cinematic thriller shot of a lone man in vintage 1971 trench coat and sunglasses jumping out of the rear stairs of a Boeing 727 into a freezing night thunderstorm with bundle of cash"
        p_b = "Extreme macro of waterlogged, partially decomposed bundles of $20 dollar bills with rubber bands half-buried in the muddy sand of the Columbia River"
        p_c = "Vast Pacific Northwest dark pine forest shrouded in dense mist at twilight with FBI search helicopter spotlights scanning the mountain canopy"

    else:
        ent_or_topic = t_clean.split(":")[0].strip()
        if style == "sapiens":
            p_a = f"Ultra-photorealistic 16:9 IMAX science documentary poster of {ent_or_topic}, dramatic quantum cyan and solar amber rim lighting against deep cosmic navy background, crisp laboratory or astronomical hardware macro"
        else:
            p_a = f"Ultra-photorealistic 16:9 cinematic documentary poster of {ent_or_topic}, showcasing the iconic physical object or central controversy in high-tension cinematic lighting"
        p_b = f"Extreme macro close-up of the key forensic evidence and confidential mechanism behind {ent_or_topic} on dark reflective marble with dramatic rim light"
        p_c = f"Colossal monumental scale of the empire and global infrastructure of {ent_or_topic} illuminated by dramatic spotlights at night"

    return {
        "prompt_a": p_a.rstrip('.') + p_suffix,
        "prompt_b": p_b.rstrip('.') + p_suffix,
        "prompt_c": p_c.rstrip('.') + p_suffix
    }


def generate_thumbnail_pack(bg_image_path: Path, output_dir: Path,
                            topic_title: str, lang: str = "es",
                            custom_punchlines: dict = None,
                            work_dir: Path = None,
                            force_regenerate: bool = False,
                            style: str = "monopolio") -> list[Path]:
    """Genera 3 variantes A/B/C de miniaturas 16:9 Full HD Master-Grade Cinematográficas (100% representativas de la historia)."""
    import shutil
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    is_es = (lang.lower() == "es")

    doc_script_ctx = ""
    try:
        import json as _json_doc
        for cand_root in [output_dir, output_dir.parent, work_dir]:
            if not cand_root:
                continue
            pkg = Path(cand_root) / "PAQUETE_DOCUMENTAL.json"
            if pkg.exists():
                pdata = _json_doc.loads(pkg.read_text(encoding="utf-8", errors="ignore"))
                doc_script_ctx = str(pdata.get("script_es" if is_es else "script_en") or pdata.get("summary") or "")[:1800]
                if doc_script_ctx:
                    break
            for gname in ("5_GUION_Y_DOCUMENTACION/guion_es.txt", "guion_es.txt", "script_es.txt"):
                gp = Path(cand_root) / gname
                if gp.exists():
                    doc_script_ctx = gp.read_text(encoding="utf-8", errors="ignore")[:1800]
                    break
            if doc_script_ctx:
                break
    except Exception:
        doc_script_ctx = ""
    try:
        for cand_root in [output_dir, output_dir.parent, work_dir]:
            if cand_root and (Path(cand_root) / 'doc_package.json').exists():
                import json as _js_st
                _st = _js_st.loads((Path(cand_root) / 'doc_package.json').read_text(encoding='utf-8', errors='ignore')).get('editorial_style')
                if _st: style = _st; break
    except Exception: pass
    hooks = _derive_story_hooks(topic_title, custom_punchlines, is_es=is_es, script_context=doc_script_ctx, style=style)
    is_rivalry = hooks.get("is_rivalry", False)

    prompts_pack = generate_thumbnail_prompts_pack(topic_title, lang=lang, style=style)
    slug_t = re.sub(r'[^a-z0-9]+', '_', topic_title.lower())[:24].strip('_') or 'topic'

    from modules.images import generate_flux_image

    posters = []
    for tag in ("a",):  # Modo 1 sola miniatura maestra por video
        cache_poster = output_dir / f"thumb_poster_169_{tag}_{slug_t}.jpg"
        if force_regenerate and cache_poster.exists():
            cache_poster.unlink(missing_ok=True)

        if not cache_poster.exists():
            for cand_f in output_dir.glob(f"thumb_poster_169_{tag}_*.jpg"):
                if cand_f.stat().st_size > 20000 and not force_regenerate:
                    cache_poster = cand_f
                    break

        if not cache_poster.exists():
            p_txt = prompts_pack.get(f"prompt_{tag}", prompts_pack["prompt_a"])
            try:
                generate_flux_image(p_txt, cache_poster, aspect_ratio="16:9")
            except Exception as _e:
                print(f"[thumbnail-169] Error generando poster AI {tag}: {_e}")

        if cache_poster.exists() and cache_poster.stat().st_size > 20000:
            try:
                posters.append(Image.open(cache_poster).convert("RGB"))
                continue
            except Exception:
                pass

        # Fallback a B-roll si la IA falla
        best_photos = _select_best_thumbnail_photos(
            output_dir.parent if output_dir.name == "2_IMAGENES" else output_dir,
            work_dir=work_dir, fallback_bg=bg_image_path
        )
        fb_key = "left_a" if tag == "a" else ("main_b" if tag == "b" else "main_c")
        posters.append(Image.open(best_photos[fb_key]).convert("RGB"))

    # 1. MINIATURA_A: Póster Cinematográfico Principal (Sujeto Central / Conflicto)
    badge_a = hooks.get("badge_a") or hooks.get("left_tag_a") or ("INVESTIGACIÓN ESPECIAL" if is_es else "SPECIAL INVESTIGATION")
    out_a = create_thumbnail_variant(
        posters[0], hooks["var_a"], "A", output_dir / "MINIATURA_A.jpg",
        badge_text=badge_a, precomposed=True
    )

    # Modo 1 sola miniatura maestra por documental (sin variantes B/C redundantes)
    for raw_leftover in ("thumb_showdown.jpg", "thumb_tractor_supercar.jpg", "MINIATURA_B.jpg", "MINIATURA_C.jpg"):
        (output_dir / raw_leftover).unlink(missing_ok=True)
    if out_a and out_a.exists():
        shutil.copy2(out_a, output_dir / "thumb_base.jpg")

    return [out_a]


def generate_thumbnail_image_prompt(topic_title: str, lang: str = "es", style: str = "metaphor") -> str:
    """Retorna el prompt principal (Variante A) adaptado al tema."""
    return generate_thumbnail_prompts_pack(topic_title, lang=lang)["prompt_a"]
