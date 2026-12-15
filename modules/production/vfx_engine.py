"""Motor de Efectos Visuales Cinematográficos de Alta Energía (VFX & Kinetic Engine).

Implementa la estética explosiva de MagnatesMedia / Netflix Trailers:
1. RGB Split / Aberración Cromática en impactos y transiciones.
2. Film Flash / Destello de lente analógico en los cortes rápidos.
3. Ráfagas Stutter Cut (montaje acelerado de 3-5 imágenes en 1 segundo).
4. Tipografía cinética compuesta SOBRE video real (nunca fondos negros planos).
5. Sacudida de cámara (Camera Shake) en golpes de percusión y braams.
"""

import math
import subprocess
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONTS_DIR = ROOT / "assets" / "fonts"
W, H = 1920, 1080
FPS = 24


from modules.font_loader import load_font

def _get_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return load_font(name, size)


def apply_rgb_split(frame: np.ndarray, offset: int = 10) -> np.ndarray:
    """Aplica aberración cromática / glitch RGB desplazando los canales rojo y azul."""
    if offset <= 0:
        return frame
    h, w, c = frame.shape
    out = frame.copy()
    # Desplazar canal R a la derecha
    out[:, offset:, 2] = frame[:, :w-offset, 2]
    # Desplazar canal B a la izquierda
    out[:, :w-offset, 0] = frame[:, offset:, 0]
    return out


def apply_film_flash(frame: np.ndarray, intensity: float = 0.6,
                     color=(255, 235, 190)) -> np.ndarray:
    """Aplica un destello de película analógica (Film Flash / Burn)."""
    if intensity <= 0.01:
        return frame
    flash_layer = np.full_like(frame, color, dtype=np.float32)
    blended = frame.astype(np.float32) + flash_layer * intensity
    return np.clip(blended, 0, 255).astype(np.uint8)


def apply_camera_shake(frame: np.ndarray, t: float, duration: float,
                       amplitude: float = 16.0) -> np.ndarray:
    """Aplica sacudida de cámara orgánica de impacto que se amortigua con el tiempo."""
    if t > 0.4:
        return frame
    decay = math.exp(-t * 9.0)
    dx = int(amplitude * math.sin(t * 50.0) * decay)
    dy = int(amplitude * math.cos(t * 45.0) * decay)
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(frame, M, (W, H), borderMode=cv2.BORDER_REFLECT)


def render_explosive_kinetic_shot(bg_video_or_image: Path,
                                  text: str,
                                  sub_text: str,
                                  out_mp4: Path,
                                  duration: float = 1.8,
                                  badge_text: str = "",
                                  rgb_glitch_start: bool = True,
                                  accent_color: tuple = (212, 160, 23)) -> Path:
    """Renderiza un plano de alto impacto donde la tipografía y los efectos se componen SOBRE video real en movimiento.
    Diseño limpio, profesional y broadcast: CERO rectángulos oscuros sobrepuestos, tipografía nítida con sombra multicapa.
    """
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    # Cargar fondo
    is_video = False
    cap = None
    bg_img = None

    if bg_video_or_image and bg_video_or_image.exists():
        suffix = bg_video_or_image.suffix.lower()
        if suffix in (".mp4", ".mov", ".mkv"):
            cap = cv2.VideoCapture(str(bg_video_or_image))
            is_video = True
        else:
            bg_img = cv2.imread(str(bg_video_or_image))
            if bg_img is not None:
                bg_img = cv2.resize(bg_img, (W, H))

    # Pre-calcular viñeta cinematográfica suave
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2)/(H/2))**2)
    vignette = np.clip(1.0 - r * 0.70, 0.0, 1.0)[..., None]

    # Pre-calcular máscara de sombra suave radial centrada para máxima legibilidad orgánica
    center_y_norm = (yy - H/2) / (H * 0.35)
    center_x_norm = (xx - W/2) / (W * 0.50)
    radial_dist = np.sqrt(center_x_norm**2 + center_y_norm**2)
    center_shadow = (1.0 - 0.28 * np.exp(-radial_dist**2))[..., None]

    # Tipografía adaptativa y multi-línea con márgenes seguros (>20%) para evitar desbordes en pantalla
    import textwrap
    raw_text = text.strip().upper()
    words = raw_text.split()
    if len(words) > 12:
        raw_text = " ".join(words[:12])
        words = words[:12]

    # Retícula segura forense: 1076x648 px (márgenes de 422px en X y 216px en Y)
    MAX_TEXT_WIDTH = 1076
    MAX_TEXT_HEIGHT = 648

    if len(words) > 3 or len(raw_text) > 18:
        lines = textwrap.wrap(raw_text, width=20)
    else:
        lines = [raw_text]

    dummy_img = Image.new("RGB", (W, H))
    d_test = ImageDraw.Draw(dummy_img)

    base_font_size = 110 if len(lines) <= 2 else 80
    font_main = _get_font("BebasNeue.ttf", base_font_size)
    while base_font_size > 40:
        max_w = max(d_test.textbbox((0, 0), l, font=font_main)[2] - d_test.textbbox((0, 0), l, font=font_main)[0] for l in lines)
        total_h = len(lines) * int(base_font_size * 0.96)
        if max_w <= MAX_TEXT_WIDTH and total_h <= MAX_TEXT_HEIGHT:
            break
        base_font_size -= 4
        font_main = _get_font("BebasNeue.ttf", base_font_size)

    font_sub = _get_font("BebasNeue.ttf", 44)
    font_badge = _get_font("Montserrat.ttf", 20)
    line_h = int(base_font_size * 0.96)
    total_text_h = len(lines) * line_h

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    from modules.visual_fallback import cinematic_backdrop, smart_fit
    for frame_idx in range(n_frames):
        t = frame_idx / float(FPS)

        # 1. Obtener frame base
        if is_video and cap and cap.isOpened():
            ret, frame = cap.read()
            if not ret or frame is None:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = cap.read()
            if frame is not None:
                frame = smart_fit(frame, W, H)
            else:
                frame = cinematic_backdrop(W, H)
        elif bg_img is not None:
            zoom = 1.0 + 0.08 * (t / max(0.1, duration))
            cw, ch = int(W / zoom), int(H / zoom)
            x0, y0 = (W - cw) // 2, (H - ch) // 2
            crop = bg_img[y0:y0+ch, x0:x0+cw]
            frame = smart_fit(crop, W, H)
        else:
            frame = cinematic_backdrop(W, H)

        # 2. Gradar video para contraste cinematográfico (estilo Fincher/MagnatesMedia con fondo 100% visible)
        frame = (frame.astype(np.float32) * 0.88 * (0.85 + 0.15 * vignette) * center_shadow).astype(np.uint8)

        # 3. Aplicar Camera Shake en los primeros 0.3s
        frame = apply_camera_shake(frame, t, duration, amplitude=12.0)

        # 4. Aberración cromática en los primeros 0.22s
        if rgb_glitch_start and t < 0.22:
            rgb_offset = int(10 * (1.0 - t / 0.22))
            frame = apply_rgb_split(frame, offset=rgb_offset)

        # 5. Destello blanco en el frame inicial (0.0s - 0.10s)
        if t < 0.10:
            flash_int = (1.0 - t / 0.10) * 0.75
            frame = apply_film_flash(frame, intensity=flash_int)

        # 6. Renderizar tipografía limpia y nítida encima con Pillow
        img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(img)

        start_y = H // 2 - total_text_h // 2 - 15

        # A) Dibujar Badge superior con suficiente separación (48px arriba del bloque de texto)
        if badge_text:
            clean_badge = badge_text.strip().upper()
            bbox_b = draw.textbbox((0, 0), clean_badge, font=font_badge)
            bw = bbox_b[2] - bbox_b[0]
            bh = bbox_b[3] - bbox_b[1]
            bx = W // 2 - bw // 2
            by = start_y - bh - 45

            # Pill elegante con borde dorado fino y fondo oscuro translúcido
            pill_pad_x, pill_pad_y = 18, 6
            pill_rect = [bx - pill_pad_x, by - pill_pad_y, bx + bw + pill_pad_x, by + bh + pill_pad_y]
            draw.rounded_rectangle(pill_rect, radius=6, fill=(15, 20, 28), outline=(255, 205, 50), width=2)
            draw.text((bx, by), clean_badge, font=font_badge, fill=(255, 215, 60))

        # B) Texto principal multi-línea centrado y protegido contra desbordes
        for l_idx, line in enumerate(lines):
            bbox_m = draw.textbbox((0, 0), line, font=font_main)
            mw = bbox_m[2] - bbox_m[0]
            cx = W // 2 - mw // 2
            cy = start_y + l_idx * line_h

            is_highlight = any(char.isdigit() or char == '%' for char in line)
            main_color = (255, 215, 45) if is_highlight else (255, 255, 255)
            # Sombra profunda
            draw.text((cx, cy + 8), line, font=font_main, fill=(0, 0, 0), stroke_width=6, stroke_fill=(0, 0, 0))
            # Glifo principal con stroke nítido
            stroke_main = (30, 20, 0) if is_highlight else (15, 15, 15)
            draw.text((cx, cy), line, font=font_main, fill=main_color, stroke_width=2, stroke_fill=stroke_main)

        # C) Subtexto: ubicado con 35px de holgura por debajo del bloque completo
        if sub_text:
            clean_sub = sub_text.strip().upper()
            bbox_s = draw.textbbox((0, 0), clean_sub, font=font_sub)
            sw = bbox_s[2] - bbox_s[0]
            sx = W // 2 - sw // 2
            sy = start_y + total_text_h + 35

            draw.text((sx, sy + 5), clean_sub, font=font_sub, fill=(0, 0, 0), stroke_width=5, stroke_fill=(0, 0, 0))
            draw.text((sx, sy), clean_sub, font=font_sub, fill=(255, 255, 255), stroke_width=1, stroke_fill=(10, 10, 10))

        bgr_frame = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
        proc.stdin.write(bgr_frame.tobytes())

    if cap:
        cap.release()
    proc.stdin.close()
    proc.wait()
    return out_mp4


def render_cinematic_title_card(bg_video_or_image: Path | str = None,
                                title: str = "",
                                sub_title: str = "",
                                out_mp4: Path = None,
                                duration: float = 4.5,
                                channel_badge: str = "· MONOPOLIO CERO INVESTIGA ·") -> Path:
    """Renderiza el Title Card monumental y cinematográfico:
    - Tipografía documental Cinzel / Montserrat de alta gama.
    - Sombra multicapa cinematográfica sin cajas ni franjas oscuras transparentes.
    - Línea divisoria dorada que se expande elegantemente.
    - Movimiento sutil de cámara sobre el video/imagen de fondo.
    """
    # Flexibilidad si se llama como render_cinematic_title_card(title, out_mp4, duration=dur)
    if isinstance(bg_video_or_image, str) and (isinstance(title, (Path, str)) and ("." in str(title) or isinstance(title, Path))):
        out_mp4 = Path(title)
        title = bg_video_or_image
        bg_video_or_image = None
        if not sub_title:
            sub_title = "EL DOCUMENTAL"

    if out_mp4 is None:
        raise ValueError("out_mp4 debe ser una ruta válida")

    out_mp4 = Path(out_mp4)
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    # Cargar fondo
    is_video = False
    cap = None
    bg_img = None

    if bg_video_or_image:
        bg_path = Path(bg_video_or_image)
        if bg_path.exists():
            suffix = bg_path.suffix.lower()
            if suffix in (".mp4", ".mov", ".mkv"):
                cap = cv2.VideoCapture(str(bg_path))
                is_video = True
            else:
                bg_img = cv2.imread(str(bg_path))
                if bg_img is not None:
                    bg_img = cv2.resize(bg_img, (W, H))

    # Viñeta y atenuación central suave
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2)/(H/2))**2)
    vignette = np.clip(1.0 - r * 0.75, 0.0, 1.0)[..., None]

    center_y_norm = (yy - H/2) / (H * 0.40)
    center_x_norm = (xx - W/2) / (W * 0.55)
    radial_dist = np.sqrt(center_x_norm**2 + center_y_norm**2)
    center_shadow = (1.0 - 0.35 * np.exp(-radial_dist**2))[..., None]

    font_title = _get_font("Cinzel.ttf", 78)
    font_badge = _get_font("Montserrat.ttf", 22)
    font_sub = _get_font("BebasNeue.ttf", 48)

    # Partir título si es largo (ej: "ESTRANGULAMIENTO DE LA LUZ" -> "ESTRANGULAMIENTO" / "DE LA LUZ")
    words = title.strip().upper().split()
    if len(words) >= 4:
        mid = len(words) // 2
        lines = [" ".join(words[:mid]), " ".join(words[mid:])]
    else:
        lines = [" ".join(words)]

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    from modules.visual_fallback import cinematic_backdrop, smart_fit
    for frame_idx in range(n_frames):
        t = frame_idx / float(FPS)

        # 1. Obtener frame base con zoom push-in lento
        zoom = 1.0 + 0.04 * (t / max(0.1, duration))
        if is_video and cap and cap.isOpened():
            ret, frame = cap.read()
            if not ret or frame is None:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = cap.read()
            if frame is not None:
                cw, ch = int(W / zoom), int(H / zoom)
                x0, y0 = (W - cw) // 2, (H - ch) // 2
                crop = frame[y0:y0+ch, x0:x0+cw]
                frame = smart_fit(crop, W, H)
            else:
                frame = cinematic_backdrop(W, H)
        elif bg_img is not None:
            cw, ch = int(W / zoom), int(H / zoom)
            x0, y0 = (W - cw) // 2, (H - ch) // 2
            crop = bg_img[y0:y0+ch, x0:x0+cw]
            frame = smart_fit(crop, W, H)
        else:
            frame = cinematic_backdrop(W, H)

        # Grado oscuro y contrastado para fondo de título
        frame = (frame.astype(np.float32) * 0.38 * vignette * center_shadow).astype(np.uint8)

        # Camera Shake suave y aberración cromática RGB Split en los primeros 0.22s
        frame = apply_camera_shake(frame, t, duration, amplitude=9.0)
        if t < 0.20:
            split_off = int(10.0 * (1.0 - t / 0.20))
            frame = apply_rgb_split(frame, offset=split_off)

        # Destello de flash inicial sutil
        if t < 0.14:
            flash_int = (1.0 - t / 0.14) * 0.65
            frame = apply_film_flash(frame, intensity=flash_int)

        img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(img)

        # Medir alturas totales
        line_height = 88
        total_title_h = len(lines) * line_height
        cy_base = H // 2 - (total_title_h // 2) - 10

        # 1. Badge superior
        if channel_badge:
            clean_b = channel_badge.strip().upper()
            bbox_b = draw.textbbox((0, 0), clean_b, font=font_badge)
            bw = bbox_b[2] - bbox_b[0]
            bh = bbox_b[3] - bbox_b[1]
            bx = W // 2 - bw // 2
            by = cy_base - bh - 45
            draw.rounded_rectangle([bx - 16, by - 6, bx + bw + 16, by + bh + 6], radius=6, fill=(15, 20, 26), outline=(255, 205, 50), width=2)
            draw.text((bx, by), clean_b, font=font_badge, fill=(255, 215, 60))

        # 2. Título principal (Cinzel monumental)
        curr_y = cy_base
        for line in lines:
            bbox_l = draw.textbbox((0, 0), line, font=font_title)
            lw = bbox_l[2] - bbox_l[0]
            lx = W // 2 - lw // 2

            draw.text((lx, curr_y + 6), line, font=font_title, fill=(0, 0, 0), stroke_width=6, stroke_fill=(0, 0, 0))
            draw.text((lx, curr_y), line, font=font_title, fill=(255, 255, 255), stroke_width=2, stroke_fill=(30, 25, 10))
            curr_y += line_height

        # 3. Línea expansiva dorada con glow
        line_progress = min(1.0, t / 0.70)
        max_line_w = 680
        curr_line_w = int(max_line_w * line_progress)
        ly = curr_y + 15
        if curr_line_w > 0:
            draw.line([(W // 2 - curr_line_w // 2, ly), (W // 2 + curr_line_w // 2, ly)],
                      fill=(255, 205, 45), width=3)

        # 4. Subtítulo (debajo de la línea dorada con amplio respiro)
        if sub_title:
            clean_sub = sub_title.strip().upper()
            bbox_s = draw.textbbox((0, 0), clean_sub, font=font_sub)
            sw = bbox_s[2] - bbox_s[0]
            sx = W // 2 - sw // 2
            sy = ly + 32

            draw.text((sx, sy + 4), clean_sub, font=font_sub, fill=(0, 0, 0), stroke_width=4, stroke_fill=(0, 0, 0))
            draw.text((sx, sy), clean_sub, font=font_sub, fill=(255, 225, 130), stroke_width=1, stroke_fill=(20, 15, 5))

        # 5. Barras de cine anamórfico 2.39:1 limpias en el Title Card
        draw.rectangle([0, 0, W, 50], fill=(5, 5, 5))
        draw.rectangle([0, H - 50, W, H], fill=(5, 5, 5))

        bgr_frame = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
        proc.stdin.write(bgr_frame.tobytes())

    if cap:
        cap.release()
    proc.stdin.close()
    proc.wait()
    return out_mp4


def render_stutter_burst(image_paths: list[Path],
                         out_mp4: Path,
                         duration: float = 1.0) -> Path:
    """Crea una ráfaga Stutter Cut (4 a 6 fotos de archivo que se suceden a 4 frames cada una con destello de flash)."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    valid_imgs = [cv2.imread(str(p)) for p in image_paths if p and Path(p).exists()]
    if not valid_imgs:
        return None

    n_frames = max(12, int(duration * FPS))
    frames_per_img = max(3, n_frames // len(valid_imgs))

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    frame_count = 0
    img_idx = 0
    while frame_count < n_frames:
        curr_raw = valid_imgs[img_idx % len(valid_imgs)]
        from modules.visual_fallback import smart_fit
        curr_scaled = smart_fit(curr_raw, W, H)

        for f_sub in range(frames_per_img):
            if frame_count >= n_frames:
                break
            # En el primer frame de cada imagen: flash blanco y aberración cromática
            frame = curr_scaled.copy()
            if f_sub == 0:
                frame = apply_film_flash(frame, intensity=0.9)
                frame = apply_rgb_split(frame, offset=14)
            elif f_sub == 1:
                frame = apply_rgb_split(frame, offset=6)

            proc.stdin.write(frame.tobytes())
            frame_count += 1

        img_idx += 1

    proc.stdin.close()
    proc.wait()
    return out_mp4
