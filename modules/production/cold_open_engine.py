"""Motor de Cold Open / Tráiler Cinematográfico Explosivo (Cold Open & Trailer Hook Engine).

Arquitectura de Tráiler Documental (0:00 -> Fin de Proclamación del Título):
- 100% Material REAL del tema seleccionado (videos reales de archivo/acción + fotografías históricas reales de los protagonistas y máquinas reales).
- CERO pantallas planas de color: todo texto de impacto (Slam Text) y titular se renderiza SOBRE fotografía o video real en movimiento con iluminación dramática y flash de corte.
- Ritmo de tráiler de película (cortes de 1.3s a 2.0s antes del título, ráfaga estroboscópica real de 6 fotos históricas, y duelo en pantalla dividida pre-título).
- Title Card Monumental Dinámico (cambia de fondo real cada 2.7s con slow-push cinematográfico visible detrás del cristal oscuro, destello anamórfico y tipografía metálica).
"""

import os
import re
import math
import subprocess
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

from modules.broll_smart import find_stock_clip, find_archive_image
from modules.cinematic import render_shot
from modules.graphics_pack import render_graphic
from modules.visual_fallback import smart_fit, cinematic_backdrop

ROOT = Path(__file__).resolve().parents[2]
FONTS_DIR = ROOT / "assets" / "fonts"
W, H = 1920, 1080
FPS = 24


def _get_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    for cand in (name, "Montserrat-Bold.ttf", "Montserrat.ttf", "BebasNeue.ttf", "Cinzel.ttf"):
        p = FONTS_DIR / cand
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                pass
    try:
        return ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", size)
    except Exception:
        return ImageFont.load_default()


def _load_real_rgb(path: Path | None) -> np.ndarray:
    """Carga una imagen real (o el fotograma central de un video real) y lo ajusta con smart_fit a 1920x1080 RGB."""
    if path and Path(path).exists():
        p = Path(path)
        try:
            if p.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv"):
                cap = cv2.VideoCapture(str(p))
                tf = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
                if tf > 4:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, tf // 2)
                ok, fr = cap.read()
                cap.release()
                if ok and fr is not None:
                    fitted = smart_fit(fr, W, H)
                    return cv2.cvtColor(fitted, cv2.COLOR_BGR2RGB)
            else:
                fr = cv2.imread(str(p))
                if fr is not None:
                    fitted = smart_fit(fr, W, H)
                    return cv2.cvtColor(fitted, cv2.COLOR_BGR2RGB)
        except Exception as _e:
            print(f"[cold_open] ⚠️ fr = cv2.imread(str(p)): {_e}")
    return cinematic_backdrop(W, H)


def _apply_trailer_grade(rgb: np.ndarray, darken: float = 0.82, contrast: float = 1.18) -> np.ndarray:
    """Aplica etalonaje de tráiler cinematográfico (contraste alto, sombras profundas teal/amber y viñeta óptica)."""
    arr = rgb.astype(np.float32)
    mean_v = np.mean(arr)
    arr = (arr - mean_v) * contrast + mean_v * darken
    # Sutil tinte cálido en luces y frío en sombras
    arr[..., 0] = np.clip(arr[..., 0] * 1.04, 0, 255)
    arr[..., 2] = np.clip(arr[..., 2] * 0.96, 0, 255)
    return np.clip(arr, 0, 255).astype(np.uint8)


def render_slam_text(text: str, out_mp4: Path, duration: float = 1.8,
                     sub_text: str = "", badge_text: str = "EXPEDIENTE HISTÓRICO",
                     bg_image: Path | None = None,
                     accent_color=(245, 195, 55)) -> Path:
    """Renderiza texto de impacto estilo tráiler de cine SOBRE una fotografía/video real en zoom dinámico."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    font_main = _get_font("BebasNeue.ttf", 140)
    font_sub = _get_font("Montserrat-Bold.ttf", 34)
    font_badge = _get_font("Montserrat-Bold.ttf", 22)

    raw_bg = _load_real_rgb(bg_image)
    graded_bg = _apply_trailer_grade(raw_bg, darken=0.48, contrast=1.22)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2)/(H/2))**2)
    vignette = np.clip(1.0 - r * 0.55, 0.35, 1.0)[..., None]

    words = text.strip().split()
    if len(text) > 18 and len(words) >= 2:
        mid = len(words) // 2
        lines = [" ".join(words[:mid]), " ".join(words[mid:])]
    else:
        lines = [text.strip()]

    for frame_idx in range(n_frames):
        t = frame_idx / float(FPS)
        prog = t / max(0.1, duration)

        # Zoom de cámara agresivo sobre la imagen real de fondo (1.0 -> 1.12)
        z_bg = 1.0 + 0.12 * prog
        cw, ch = int(W / z_bg), int(H / z_bg)
        x0 = (W - cw) // 2
        y0 = (H - ch) // 2
        bg_zoomed = cv2.resize(graded_bg[y0:y0+ch, x0:x0+cw], (W, H), interpolation=cv2.INTER_LINEAR)

        if t < 0.14:
            chroma_shift = int(max(0, (0.14 - t) / 0.14 * 9))
            flash = max(0.0, 1.0 - t / 0.10) * 0.42
        else:
            chroma_shift = 0
            flash = 0.0

        frame_arr = np.clip(bg_zoomed.astype(np.float32) * vignette + flash * 255.0, 0, 255).astype(np.uint8)
        img = Image.fromarray(frame_arr)
        draw = ImageDraw.Draw(img)

        # Barras y marcadores de visor de tráiler
        draw.rectangle([(0, int(H * 0.34)), (W, int(H * 0.68))], fill=None)
        draw.line([(160, int(H * 0.16)), (W - 160, int(H * 0.16))], fill=(200, 160, 50), width=2)
        draw.line([(160, int(H * 0.84)), (W - 160, int(H * 0.84))], fill=(200, 160, 50), width=2)

        full_badge = f"· {badge_text.upper()} ·"
        b_box = draw.textbbox((0, 0), full_badge, font=font_badge)
        bw = b_box[2] - b_box[0]
        draw.rectangle([(W//2 - bw//2 - 18, int(H * 0.18) - 6), (W//2 + bw//2 + 18, int(H * 0.18) + 30)], fill=(18, 20, 26))
        draw.text((W//2 - bw//2, int(H * 0.18)), full_badge, font=font_badge, fill=(245, 195, 55))

        line_height = 132
        total_text_h = len(lines) * line_height
        y_start = H // 2 - total_text_h // 2 - (20 if sub_text else 0)

        for l_idx, line in enumerate(lines):
            bbox = draw.textbbox((0, 0), line, font=font_main)
            tw = bbox[2] - bbox[0]
            cx = W // 2
            cy = y_start + l_idx * line_height

            for offset in [(-5, -5), (5, 5), (-5, 5), (5, -5), (0, 8)]:
                draw.text((cx - tw//2 + offset[0], cy + offset[1]), line, font=font_main, fill=(0, 0, 0))

            if chroma_shift > 0:
                draw.text((cx - tw//2 - chroma_shift, cy), line, font=font_main, fill=(255, 50, 50))
                draw.text((cx - tw//2 + chroma_shift, cy), line, font=font_main, fill=(50, 170, 255))

            draw.text((cx - tw//2, cy), line, font=font_main, fill=(255, 250, 240))

        if sub_text:
            s_bbox = draw.textbbox((0, 0), sub_text, font=font_sub)
            stw = s_bbox[2] - s_bbox[0]
            y_sub = y_start + total_text_h + 18
            draw.rectangle([(W//2 - stw//2 - 20, y_sub - 6), (W//2 + stw//2 + 20, y_sub + 44)], fill=(12, 14, 18))
            draw.text((W//2 - stw//2, y_sub), sub_text, font=font_sub, fill=accent_color)

        proc.stdin.write(np.array(img).tobytes())

    proc.stdin.close()
    proc.wait()
    return out_mp4


def render_trailer_photo_shot(img_path: Path, out_mp4: Path, duration: float = 1.8,
                              caption: str = "", tag: str = "ARCHIVO REAL",
                              motion: str = "push_in") -> Path:
    """Renderiza una fotografía histórica real a pantalla completa con movimiento de cámara de tráiler,
    flash óptico en el corte inicial y subtítulo documental limpio en el tercio inferior."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    base_rgb = _apply_trailer_grade(_load_real_rgb(img_path), darken=0.94, contrast=1.15)
    font_cap = _get_font("Montserrat-Bold.ttf", 30)
    font_tag = _get_font("Montserrat-Bold.ttf", 20)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2)/(H/2))**2)
    vignette = np.clip(1.0 - r * 0.42, 0.48, 1.0)[..., None]

    for frame_idx in range(n_frames):
        t = frame_idx / float(FPS)
        prog = 0.5 * (1.0 - math.cos(math.pi * (t / max(0.1, duration))))

        if motion == "zoom_out":
            z = 1.14 - 0.12 * prog
            dx, dy = 0, 0
        elif motion == "pan_left":
            z = 1.12
            dx = int((0.5 - prog) * (W * 0.06))
            dy = 0
        elif motion == "pan_right":
            z = 1.12
            dx = int((prog - 0.5) * (W * 0.06))
            dy = 0
        else:
            z = 1.02 + 0.12 * prog
            dx, dy = 0, 0

        cw, ch = int(W / z), int(H / z)
        x0 = max(0, min(W - cw, (W - cw) // 2 + dx))
        y0 = max(0, min(H - ch, (H - ch) // 2 + dy))
        cropped = cv2.resize(base_rgb[y0:y0+ch, x0:x0+cw], (W, H), interpolation=cv2.INTER_LINEAR)

        # Flash sutil de corte de tráiler en los primeros 3 fotogramas
        flash = max(0.0, 1.0 - t / 0.09) * 0.28 if t < 0.09 else 0.0
        frame_arr = np.clip(cropped.astype(np.float32) * vignette + flash * 255.0, 0, 255).astype(np.uint8)

        img = Image.fromarray(frame_arr)
        draw = ImageDraw.Draw(img)

        if caption:
            # Cinta inferior cinematográfica de tráiler
            bar_y = int(H * 0.80)
            draw.rectangle([(110, bar_y), (116, bar_y + 74)], fill=(235, 185, 45))
            draw.rectangle([(116, bar_y), (860, bar_y + 74)], fill=(12, 15, 22))
            draw.text((134, bar_y + 8), tag.upper(), font=font_tag, fill=(235, 185, 45))
            draw.text((134, bar_y + 34), caption.upper()[:42], font=font_cap, fill=(245, 245, 250))

        proc.stdin.write(np.array(img).tobytes())

    proc.stdin.close()
    proc.wait()
    return out_mp4


def render_trailer_split_clash(left_img: Path, right_img: Path, out_mp4: Path,
                               duration: float = 1.8, label_left: str = "", label_right: str = "") -> Path:
    """Renderiza un plano explosivo de DUELO EN PANTALLA DIVIDIDA (Split-Screen Clash) entre los dos protagonistas/marcas reales."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    rgb_l = _apply_trailer_grade(_load_real_rgb(left_img), darken=0.92, contrast=1.18)
    rgb_r = _apply_trailer_grade(_load_real_rgb(right_img), darken=0.92, contrast=1.18)
    font_vs = _get_font("BebasNeue.ttf", 110)
    font_lbl = _get_font("Montserrat-Bold.ttf", 32)

    half_w = W // 2

    for frame_idx in range(n_frames):
        t = frame_idx / float(FPS)
        prog = t / max(0.1, duration)
        z = 1.03 + 0.10 * prog

        cw, ch = int(W / z), int(H / z)
        x0, y0 = (W - cw) // 2, (H - ch) // 2
        zl = cv2.resize(rgb_l[y0:y0+ch, x0:x0+cw], (W, H), interpolation=cv2.INTER_LINEAR)
        zr = cv2.resize(rgb_r[y0:y0+ch, x0:x0+cw], (W, H), interpolation=cv2.INTER_LINEAR)

        canvas = np.zeros((H, W, 3), dtype=np.uint8)
        # Cada mitad toma el centro de su respectiva imagen real
        canvas[:, :half_w] = zl[:, W//4:W//4 + half_w]
        canvas[:, half_w:] = zr[:, W//4:W//4 + half_w]

        # Flash en t=0 y pulso luminoso final hacia el Title Card
        riser_glow = max(0.0, (prog - 0.72) / 0.28) * 0.35 if prog > 0.72 else 0.0
        flash = max(0.0, 1.0 - t / 0.10) * 0.35 if t < 0.10 else 0.0
        canvas = np.clip(canvas.astype(np.float32) + (flash + riser_glow) * 255.0, 0, 255).astype(np.uint8)

        img = Image.fromarray(canvas)
        draw = ImageDraw.Draw(img)

        # Línea divisoria energética dorada/roja central
        draw.line([(half_w, 0), (half_w, H)], fill=(245, 195, 55), width=6)

        # Emblema central VS
        draw.ellipse([(half_w - 68, H//2 - 68), (half_w + 68, H//2 + 68)], fill=(14, 16, 22), outline=(245, 195, 55), width=4)
        vbox = draw.textbbox((0, 0), "VS", font=font_vs)
        vw, vh = vbox[2] - vbox[0], vbox[3] - vbox[1]
        draw.text((half_w - vw//2, H//2 - vh//2 - 12), "VS", font=font_vs, fill=(245, 195, 55))

        if label_left:
            draw.rectangle([(60, int(H * 0.80)), (480, int(H * 0.80) + 56)], fill=(12, 14, 20))
            draw.text((80, int(H * 0.80) + 10), label_left.upper()[:22], font=font_lbl, fill=(255, 245, 230))
        if label_right:
            draw.rectangle([(W - 480, int(H * 0.80)), (W - 60, int(H * 0.80) + 56)], fill=(12, 14, 20))
            draw.text((W - 460, int(H * 0.80) + 10), label_right.upper()[:22], font=font_lbl, fill=(255, 245, 230))

        proc.stdin.write(np.array(img).tobytes())

    proc.stdin.close()
    proc.wait()
    return out_mp4


def render_cold_open_title_card(title: str, out_mp4: Path, duration: float = 6.5,
                                channel_name: str = "MONOPOLIO CERO",
                                bg_image: Path | None = None,
                                bg_gallery: list[Path] | None = None) -> Path:
    """Renderiza el Title Card Monumental estilo Tráiler de Película / Netflix:
    - El fondo NO es estático ni excesivamente borroso: muestra una secuencia viva de 3 fotografías/videos reales
      del tema en slow-motion con contraste cinematográfico nítido detrás de un velo óptico oscuro (55%),
      de modo que el espectador ve las máquinas/protagonistas reales mientras se proclama el título.
    """
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    font_badge = _get_font("Montserrat-Bold.ttf", 26)

    clean_title = re.sub(r'^(?:ESTO\s+ES|THIS\s+IS)\s*:\s*', '', title, flags=re.IGNORECASE).strip().rstrip('.')
    import textwrap
    lines = []
    if ":" in clean_title:
        main_p, sub_p = [p.strip().upper() for p in clean_title.split(":", 1)]
        lines.extend(textwrap.wrap(main_p, width=26) if len(main_p) > 28 else [main_p])
        lines.extend(textwrap.wrap(sub_p, width=32) if len(sub_p) > 34 else [sub_p])
    else:
        clean_upper = clean_title.upper()
        lines = textwrap.wrap(clean_upper, width=28) if len(clean_upper) > 26 else [clean_upper]

    MAX_ALLOWED_WIDTH = 1600
    title_size = 78 if len(lines) <= 2 else 62
    font_title = _get_font("Cinzel.ttf", title_size)
    dummy_img = Image.new("RGB", (W, H))
    d_test = ImageDraw.Draw(dummy_img)

    while title_size > 38:
        max_line_w = max(d_test.textbbox((0, 0), l, font=font_title)[2] - d_test.textbbox((0, 0), l, font=font_title)[0] for l in lines)
        if max_line_w <= MAX_ALLOWED_WIDTH:
            break
        title_size -= 2
        font_title = _get_font("Cinzel.ttf", title_size)

    line_step = int(title_size * 1.28)
    total_h = line_step * len(lines)

    # Cargar galería de hasta 3 fondos reales distintos para que el fondo cambie con dinamismo de tráiler
    candidates = []
    if bg_gallery:
        candidates.extend([Path(p) for p in bg_gallery if p and Path(p).exists()])
    if bg_image and Path(bg_image).exists() and Path(bg_image) not in candidates:
        candidates.insert(0, Path(bg_image))

    bg_plates = []
    for c_path in candidates[:3]:
        raw_p = _load_real_rgb(c_path)
        # Suavizado ligero (11x11) para mantener detalle real reconocible detrás del título
        soft_p = cv2.GaussianBlur(raw_p, (11, 11), 0)
        graded_p = _apply_trailer_grade(soft_p, darken=0.45, contrast=1.20)
        bg_plates.append(graded_p)

    if not bg_plates:
        bg_plates = [_apply_trailer_grade(cinematic_backdrop(W, H), darken=0.5, contrast=1.1)]

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2)/(H/2))**2)
    vignette = np.clip(1.0 - r * 0.60, 0.32, 1.0)[..., None]

    np.random.seed(99)
    n_dust = 35
    dust_x = np.random.uniform(50, W - 50, n_dust)
    dust_y = np.random.uniform(50, H - 50, n_dust)
    dust_speeds = np.random.uniform(0.4, 1.0, n_dust)

    n_plates = len(bg_plates)
    seg_dur = max(1.5, duration / float(n_plates))

    for frame_idx in range(n_frames):
        t = frame_idx / float(FPS)
        plate_idx = min(n_plates - 1, int(t / seg_dur))
        local_t = (t - plate_idx * seg_dur) / seg_dur
        active_plate = bg_plates[plate_idx]

        # Zoom progresivo sobre la placa real activa
        z = 1.02 + 0.09 * local_t
        cw, ch = int(W / z), int(H / z)
        x0, y0 = (W - cw) // 2, (H - ch) // 2
        bg_zoomed = cv2.resize(active_plate[y0:y0+ch, x0:x0+cw], (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)

        # Destello anamórfico horizontal detrás del título
        flare_x = int(W * 0.15 + (W * 0.7) * (t / max(0.1, duration)))
        flare_dist_x = np.abs(xx - flare_x) / 360.0
        flare_dist_y = np.abs(yy - H/2) / 65.0
        flare_beam = np.exp(-(flare_dist_x**2 + flare_dist_y**2)) * 68.0

        bg = bg_zoomed * vignette
        bg[..., 0] += flare_beam * 1.0
        bg[..., 1] += flare_beam * 0.82
        bg[..., 2] += flare_beam * 0.38
        if t < 0.12:
            bg += (1.0 - t / 0.12) * 85.0
        bg = np.clip(bg, 0, 255).astype(np.uint8)

        img = Image.fromarray(bg)
        draw = ImageDraw.Draw(img)

        # Banda central traslúcida oscura para contraste de lectura impecable
        box_top = max(60, H//2 - total_h//2 - 80)
        box_bot = min(H - 60, H//2 + total_h//2 + 65)
        draw.line([(200, box_top), (W - 200, box_top)], fill=(215, 170, 45), width=2)
        draw.line([(200, box_bot), (W - 200, box_bot)], fill=(215, 170, 45), width=2)

        for p_i in range(n_dust):
            px = int((dust_x[p_i] + np.sin(t * 0.8 + p_i) * 20) % W)
            py = int((dust_y[p_i] - t * dust_speeds[p_i] * 35) % H)
            p_rad = 1 + (p_i % 2)
            draw.ellipse([(px, py), (px + p_rad, py + p_rad)], fill=(235, 195, 95))

        badge_text = f"· {channel_name} · PRESENTACIÓN ESPECIAL ·"
        b_box = draw.textbbox((0, 0), badge_text, font=font_badge)
        bw = b_box[2] - b_box[0]
        badge_y = max(80, H//2 - (total_h // 2) - 58)
        draw.text((W//2 - bw//2, badge_y), badge_text, font=font_badge, fill=(245, 195, 55))

        y_cursor = H//2 - (total_h // 2) + 8
        for l_i, line in enumerate(lines):
            t_box = draw.textbbox((0, 0), line, font=font_title)
            tw = t_box[2] - t_box[0]
            for off in [(-5, -5), (5, 5), (-5, 5), (5, -5), (0, 7)]:
                draw.text((W//2 - tw//2 + off[0], y_cursor + off[1]), line, font=font_title, fill=(0, 0, 0))
            fill_col = (255, 248, 230) if l_i == 0 else (245, 200, 75)
            draw.text((W//2 - tw//2, y_cursor), line, font=font_title, fill=fill_col,
                      stroke_width=2, stroke_fill=(185, 140, 35))
            y_cursor += line_step

        line_len = int(min(760, 760 * min(1.0, t / 0.55)))
        x_left = W//2 - line_len//2
        x_right = W//2 + line_len//2
        y_line = y_cursor + 18
        draw.line([(x_left, y_line), (x_right, y_line)], fill=(245, 195, 55), width=3)
        if line_len > 40:
            draw.ellipse([(x_left - 5, y_line - 5), (x_left + 5, y_line + 5)], fill=(255, 240, 170))
            draw.ellipse([(x_right - 5, y_line - 5), (x_right + 5, y_line + 5)], fill=(255, 240, 170))

        proc.stdin.write(np.array(img).tobytes())

    proc.stdin.close()
    proc.wait()
    return out_mp4


def detect_title_timing_from_subtitles(work_dir: Path, topic_title: str, lang: str = "es") -> tuple[float, float]:
    """Detecta el segundo exacto en que la locución proclama 'Esto es: [Título]' / 'This is: [Title]' en los subtítulos."""
    is_en = (lang == "en") or any(w in f" {topic_title.lower()} " for w in (" the ", " that ", " how ", " why ", " created "))
    srt_order = ("SUBTITULOS_EN.srt", "subtitles_en.srt", "SUBTITULOS_ES.srt", "subtitles.srt") if is_en else ("SUBTITULOS_ES.srt", "subtitles_es.srt", "SUBTITULOS_EN.srt", "subtitles.srt")
    for srt_name in srt_order:
        srt_path = work_dir / srt_name
        if srt_path.exists():
            try:
                content = srt_path.read_text(encoding="utf-8", errors="replace")
                blocks = content.strip().split("\n\n")
                for idx, block in enumerate(blocks):
                    lines = block.strip().split("\n")
                    if len(lines) >= 3 and "-->" in lines[1]:
                        full_txt = " ".join(lines[2:]).lower()
                        if any(k in full_txt for k in ("esto es", "this is")):
                            m = re.search(r'([\d:,]+)\s*-->\s*([\d:,]+)', lines[1])
                            if not m:
                                continue
                            from modules.production.audio_pacer import parse_srt_time
                            block_start_s = parse_srt_time(m.group(1))
                            if block_start_s > 75.0:
                                continue

                            block_end_s = parse_srt_time(m.group(2))
                            kw_used = "esto es" if "esto es" in full_txt else "this is"
                            before_esto, after_esto = full_txt.split(kw_used, 1)
                            before_esto = before_esto.strip()
                            after_esto = after_esto.strip()

                            if len(before_esto) > 4 and len(full_txt) > 0:
                                char_ratio = len(before_esto) / float(len(full_txt))
                                start_s = block_start_s + (block_end_s - block_start_s) * char_ratio
                            else:
                                start_s = block_start_s

                            end_s = block_end_s
                            last_title_idx = idx
                            if after_esto.endswith((".", "!", "?")) and len(after_esto.split()) >= 4:
                                last_title_idx = idx
                            else:
                                accum_w = len(after_esto.split())
                                for j in range(idx + 1, min(idx + 5, len(blocks))):
                                    b_j = blocks[j]
                                    lines_j = b_j.strip().split('\n')
                                    if len(lines_j) >= 3:
                                        m_cand = re.search(r'([\d:,]+)\s*-->\s*([\d:,]+)', lines_j[1])
                                        txt_j = " ".join(lines_j[2:]).strip()
                                        accum_w += len(txt_j.split())
                                        if m_cand and (parse_srt_time(m_cand.group(2)) - start_s <= 14.0):
                                            last_title_idx = j
                                            end_s = parse_srt_time(m_cand.group(2))
                                            if txt_j.endswith((".", "!", "?")) and accum_w >= 4:
                                                break

                            if last_title_idx + 1 < len(blocks):
                                next_lines = blocks[last_title_idx + 1].strip().split('\n')
                                if len(next_lines) >= 2:
                                    m_next = re.search(r'([\d:,]+)\s*-->\s*([\d:,]+)', next_lines[1])
                                    if m_next:
                                        end_s = parse_srt_time(m_next.group(1))
                            else:
                                m_last = re.search(r'([\d:,]+)\s*-->\s*([\d:,]+)', blocks[last_title_idx].split('\n')[1])
                                if m_last:
                                    end_s = parse_srt_time(m_last.group(2)) + 2.0

                            dur = max(4.5, min(13.5, round(end_s - start_s, 2)))
                            return round(start_s, 2), dur
            except Exception as _e:
                print(f"[cold_open] ⚠️ operación: {_e}")
    return 20.3, 8.16


def _extract_caption_from_filename(p: Path, default_topic: str = "") -> str:
    """Convierte el nombre de archivo de Wikimedia Commons en un rótulo documental limpio (ej. '1965 LAMBORGHINI 350 GT')."""
    name = p.stem
    name = re.sub(r'^commons_real_\d+_File_', '', name, flags=re.IGNORECASE)
    name = re.sub(r'^portrait_\d+_', '', name, flags=re.IGNORECASE)
    name = re.sub(r'(_jpg|_png|_jpeg|_cropped|\bFile\b)', '', name, flags=re.IGNORECASE)
    name = re.sub(r'[_\-]+', ' ', name).strip()
    if len(name) < 4 or name.startswith("entity") or name.startswith("scene"):
        return default_topic.split(":")[0].strip().upper()
    return name.upper()[:38]


def build_cold_open_sequence(scenes: list[dict],
                             image_paths: list[Path],
                             work_dir: Path,
                             topic_title: str = "",
                             asset_pool: dict = None,
                             log_callback=print) -> list[dict]:
    """Construye un Tráiler Cinematográfico Explosivo (12 micro-planos de 1.5s-1.8s antes del título)
    utilizando 100% videos reales de archivo/acción y fotografías históricas reales del tema seleccionado."""
    shots = []

    target_title_start, target_title_dur = detect_title_timing_from_subtitles(work_dir, topic_title)
    if log_callback:
        log_callback(f"⏱️ [Cold Open Engine]: Título detectado en audio en t={target_title_start:.2f}s (duración {target_title_dur:.2f}s).")

    # Recopilar videos reales (priorizando metraje documental histórico doc_archive_* y stock automotriz/industrial)
    pool_vids = asset_pool.get("videos") if asset_pool and isinstance(asset_pool.get("videos"), list) else []
    pool_photos = asset_pool.get("photos") if asset_pool and isinstance(asset_pool.get("photos"), list) else []
    portraits_map = asset_pool.get("portraits") if asset_pool and isinstance(asset_pool.get("portraits"), dict) else {}

    # Seleccionar hasta 5 videos reales de alto impacto para el tráiler
    trailer_vids = []
    # Preferir primero clips documentales reales (doc_archive_002 F1 pit stop, doc_archive_021 Miura, doc_archive_027 Aventador, etc.)
    preferred_vid_order = sorted(
        [Path(v) for v in pool_vids if Path(v).exists() and Path(v).stat().st_size > 20000],
        key=lambda p: (0 if "doc_archive_002" in p.name or "doc_archive_021" in p.name or "doc_archive_027" in p.name or "stock_04" in p.name or "stock_18" in p.name else (1 if "doc_archive" in p.name else 2))
    )
    for v in preferred_vid_order:
        trailer_vids.append(v)
        if v in pool_vids:
            pool_vids.remove(v)
        if len(trailer_vids) >= 5:
            break

    # Seleccionar retratos reales de los protagonistas + fotos históricas reales icónicas del tema
    trailer_photos = []
    for _, port_p in portraits_map.items():
        if Path(port_p).exists() and Path(port_p) not in trailer_photos:
            trailer_photos.append(Path(port_p))

    # Priorizar fotos reales de las entidades principales (Ferrari 250 GTO, Lamborghini Miura/350 GT, Enzo Ferrari, Ferruccio Lamborghini)
    real_dir = work_dir / "real_assets" if work_dir else None
    all_cand_photos = [Path(p) for p in pool_photos if Path(p).exists()]
    if real_dir and real_dir.exists() and len(all_cand_photos) < 10:
        for rp in sorted(real_dir.glob("commons_real_*.*")):
            if rp not in all_cand_photos:
                all_cand_photos.append(rp)

    for p_cand in all_cand_photos:
        if p_cand not in trailer_photos:
            trailer_photos.append(p_cand)
            if p_cand in pool_photos:
                pool_photos.remove(p_cand)
            if len(trailer_photos) >= 12:
                break

    if not trailer_photos and image_paths:
        trailer_photos = [Path(p) for p in image_paths if p and Path(p).exists()]

    def _get_photo(idx: int) -> Path | None:
        if not trailer_photos:
            return image_paths[0] if image_paths else None
        return trailer_photos[idx % len(trailer_photos)]

    def _get_vid(idx: int) -> Path | None:
        if not trailer_vids:
            return None
        return trailer_vids[idx % len(trailer_vids)]

    cold_scenes = scenes[:3] if scenes else []
    t1 = cold_scenes[0].get("text_overlay") if len(cold_scenes) > 0 and cold_scenes[0].get("text_overlay") else "1963 · MARANello, ITALIA"
    t2 = cold_scenes[1].get("text_overlay") if len(cold_scenes) > 1 and cold_scenes[1].get("text_overlay") else "EL INSULTO QUE CAMBIÓ LA HISTORIA"

    # Extraer nombres de los 2 rivales si el título tiene 'vs'
    main_title_part = topic_title.split(":")[0].strip()
    if " vs " in main_title_part.lower():
        parts_vs = re.split(r'\bvs\.?\b', main_title_part, flags=re.IGNORECASE)
        rival_a = parts_vs[0].strip().upper()
        rival_b = parts_vs[1].strip().upper() if len(parts_vs) > 1 else "RIVAL"
    else:
        rival_a = main_title_part.upper()[:18]
        rival_b = "EL DESAFÍO"

    # Secuencia de Tráiler Cinematográfico (11 golpes visuales de ritmo rápido ~1.7s antes del Title Card en t=20.30s)
    pre_title_plan = [
        # 1. Apertura explosiva en movimiento real (Video Real #1: F1 / Supercar en acción)
        {
            "scene_id": 1,
            "type": "real_video" if _get_vid(0) else "trailer_photo",
            "video_file": _get_vid(0),
            "arch_file": _get_photo(0),
            "caption": rival_a,
            "tag": "ARCHIVO HISTÓRICO REAL",
            "motion": "push_in",
            "base_dur": 1.8,
            "sfx": "reveal"
        },
        # 2. Fotografía Real Protagonista 1 (Enzo Ferrari / Ferrari histórico)
        {
            "scene_id": 1,
            "type": "trailer_photo",
            "arch_file": _get_photo(0),
            "caption": _extract_caption_from_filename(_get_photo(0), rival_a),
            "tag": "PROTAGONISTA · ARCHIVO REAL",
            "motion": "push_in",
            "base_dur": 1.7,
            "sfx": "whoosh"
        },
        # 3. Video Real #2 (Ingeniería / Motor / Embrague / Taller en movimiento)
        {
            "scene_id": 1,
            "type": "real_video" if _get_vid(1) else "trailer_photo",
            "video_file": _get_vid(1),
            "arch_file": _get_photo(1),
            "caption": rival_b,
            "tag": "INGENIERÍA MECÁNICA",
            "motion": "pan_right",
            "base_dur": 1.8,
            "sfx": "whoosh"
        },
        # 4. Fotografía Real Protagonista 2 (Ferruccio Lamborghini / Lamborghini 350 GT)
        {
            "scene_id": 1,
            "type": "trailer_photo",
            "arch_file": _get_photo(1),
            "caption": _extract_caption_from_filename(_get_photo(1), rival_b),
            "tag": "EVIDENCIA DOCUMENTAL",
            "motion": "zoom_out",
            "base_dur": 1.7,
            "sfx": "camera_flash"
        },
        # 5. Golpe de Tráiler 1 (Slam Text SOBRE fotografía histórica real en zoom)
        {
            "scene_id": 2,
            "type": "slam_text",
            "text": str(t1).upper(),
            "sub": f"{rival_a} · EL DESPRECIO FATAL",
            "badge": "MOMENTO DE QUIEBRE",
            "img": _get_photo(2),
            "base_dur": 1.9,
            "sfx": "impact"
        },
        # 6. Video Real #3 (Lamborghini Miura / Velocidad pura)
        {
            "scene_id": 2,
            "type": "real_video" if _get_vid(2) else "trailer_photo",
            "video_file": _get_vid(2),
            "arch_file": _get_photo(3),
            "caption": _extract_caption_from_filename(_get_photo(3), main_title_part),
            "tag": "ARCHIVO AUTOMOTRIZ",
            "motion": "push_in",
            "base_dur": 1.9,
            "sfx": "whoosh"
        },
        # 7. Fotografía Real Máquina Icónica (Ferrari 250 GTO / Lamborghini Miura)
        {
            "scene_id": 2,
            "type": "trailer_photo",
            "arch_file": _get_photo(4),
            "caption": _extract_caption_from_filename(_get_photo(4), main_title_part),
            "tag": "LEYENDA INDUSTRIAL",
            "motion": "pan_left",
            "base_dur": 1.7,
            "sfx": "camera_flash"
        },
        # 8. Video Real #4 (Pista de carreras / Fuego de escape / Forja industrial)
        {
            "scene_id": 3,
            "type": "real_video" if _get_vid(3) else "trailer_photo",
            "video_file": _get_vid(3),
            "arch_file": _get_photo(5),
            "caption": "GUERRA EN EL ASFALTO",
            "tag": "RIVALIDAD HISTÓRICA",
            "motion": "push_in",
            "base_dur": 1.8,
            "sfx": "whoosh"
        },
        # 9. Golpe de Tráiler 2 (Slam Text SOBRE imagen real de archivo #5)
        {
            "scene_id": 3,
            "type": "slam_text",
            "text": str(t2).upper(),
            "sub": "LA GUERRA MÁS CARA DE LA HISTORIA",
            "badge": "EXPEDIENTE ESPECIAL",
            "img": _get_photo(5),
            "base_dur": 1.8,
            "sfx": "impact"
        },
        # 10. Ráfaga Estroboscópica de 6 Fotografías Reales (Stutter Burst 100% Real)
        {
            "scene_id": 3,
            "type": "stutter_burst",
            "images": [_get_photo(i) for i in range(6, 12) if _get_photo(i)],
            "base_dur": 1.5,
            "sfx": "camera_flash"
        },
        # 11. Duelo en Pantalla Dividida (Split-Screen Clash: Ferrari vs Lamborghini) justo antes del Título
        {
            "scene_id": 3,
            "type": "split_clash",
            "left_img": next((p for p in trailer_photos if rival_a.lower()[:5] in p.name.lower() or "enzo" in p.name.lower()), _get_photo(0)),
            "right_img": next((p for p in trailer_photos if rival_b.lower()[:5] in p.name.lower() or "ferruccio" in p.name.lower()), _get_photo(1)),
            "label_left": rival_a,
            "label_right": rival_b,
            "base_dur": 2.0,
            "sfx": "sub_drop"
        },
    ]

    available_pre_title = max(10.0, target_title_start)
    total_base = sum(p["base_dur"] for p in pre_title_plan)
    scale_factor = available_pre_title / total_base if total_base > 0 else 1.0

    current_time = 0.0
    for p in pre_title_plan:
        d = round(p["base_dur"] * scale_factor, 2)
        sh_entry = dict(p)
        sh_entry.pop("base_dur", None)
        sh_entry.update({
            "i": len(shots) + 1,
            "duration": d,
            "start": round(current_time, 2),
            "end": round(current_time + d, 2)
        })
        shots.append(sh_entry)
        current_time += d

    if shots and current_time < target_title_start:
        shots[-1]["duration"] = round(shots[-1]["duration"] + (target_title_start - current_time), 2)
        shots[-1]["end"] = round(target_title_start, 2)
        current_time = target_title_start
    elif current_time > target_title_start:
        target_title_start = current_time

    # Seleccionar 3 fotos horizontales icónicas (autos/escenas reales) para la galería del Title Card
    horiz_photos = []
    for cand_p in all_cand_photos:
        try:
            im_chk = cv2.imread(str(cand_p))
            if im_chk is not None and im_chk.shape[1] >= im_chk.shape[0] * 1.15:
                horiz_photos.append(cand_p)
        except Exception as _e:
            print(f"[cold_open] ⚠️ im_chk = cv2.imread(str(cand_p)): {_e}")
    title_gallery = horiz_photos[:3] if len(horiz_photos) >= 3 else [p for p in (_get_photo(4), _get_photo(6), _get_photo(8)) if p]

    # Plano 12: Title Card Monumental con Galería Dinámica de 3 fondos reales detrás del título
    shots.append({
        "i": len(shots) + 1,
        "scene_id": 999,
        "type": "title_card",
        "title": topic_title,
        "img": title_gallery[0] if title_gallery else _get_photo(2),
        "bg_gallery": title_gallery,
        "duration": target_title_dur,
        "start": round(target_title_start, 2),
        "end": round(target_title_start + target_title_dur, 2),
        "sfx": "braam"
    })
    current_time = round(target_title_start + target_title_dur, 2)

    if log_callback:
        log_callback(f"⚡ [Cold Open Engine]: Tráiler explosivo de {len(shots)} planos 100% REALES montado. Título monumental de t={target_title_start:.2f}s a {current_time:.2f}s.")

    return shots


def render_cold_open_shot(sh: dict, out_file: Path) -> Path | None:
    """Renderiza cada plano del Tráiler Cold Open con activos 100% reales."""
    if out_file.exists() and out_file.stat().st_size > 5000:
        return out_file

    stype = sh.get("type")
    dur = sh.get("duration", 1.8)

    if stype == "approved_demo_shot" and sh.get("approved_file"):
        import shutil
        shutil.copy2(str(sh["approved_file"]), str(out_file))
        return out_file

    if stype == "stutter_burst":
        from modules.production.vfx_engine import render_stutter_burst
        imgs = [Path(p) for p in sh.get("images", []) if p and Path(p).exists()]
        return render_stutter_burst(imgs, out_file, duration=dur)

    elif stype == "split_clash":
        return render_trailer_split_clash(
            left_img=sh.get("left_img"),
            right_img=sh.get("right_img"),
            out_mp4=out_file,
            duration=dur,
            label_left=sh.get("label_left", ""),
            label_right=sh.get("label_right", "")
        )

    elif stype == "trailer_photo":
        arch_p = sh.get("arch_file") or sh.get("img")
        return render_trailer_photo_shot(
            img_path=Path(arch_p) if arch_p else None,
            out_mp4=out_file,
            duration=dur,
            caption=sh.get("caption", ""),
            tag=sh.get("tag", "ARCHIVO REAL"),
            motion=sh.get("motion", "push_in")
        )

    elif stype == "slam_text":
        return render_slam_text(
            text=sh["text"],
            out_mp4=out_file,
            duration=dur,
            sub_text=sh.get("sub", ""),
            badge_text=sh.get("badge", "EXPEDIENTE HISTÓRICO"),
            bg_image=Path(sh["img"]) if sh.get("img") and Path(sh["img"]).exists() else None
        )

    elif stype == "title_card":
        bg_cand = sh.get("img") or sh.get("approved_file")
        return render_cold_open_title_card(
            title=sh.get("title", ""),
            out_mp4=out_file,
            duration=dur,
            channel_name="MONOPOLIO CERO",
            bg_image=Path(bg_cand) if bg_cand and Path(bg_cand).exists() else None,
            bg_gallery=sh.get("bg_gallery")
        )

    elif stype == "real_video":
        src_v = sh.get("video_file")
        if src_v and Path(src_v).exists():
            from modules.animate import _fit_duration
            if _fit_duration(Path(src_v), out_file, dur):
                return out_file
        if sh.get("arch_file") and Path(sh["arch_file"]).exists():
            return render_trailer_photo_shot(Path(sh["arch_file"]), out_file, duration=dur, caption=sh.get("caption", ""))

    elif stype == "archive_real":
        arch_p = sh.get("arch_file")
        if arch_p and Path(arch_p).exists():
            return render_trailer_photo_shot(Path(arch_p), out_file, duration=dur, caption=sh.get("caption", ""), motion=sh.get("motion", "push_in"))

    img = sh.get("img") or sh.get("arch_file")
    if img and Path(img).exists():
        return render_trailer_photo_shot(Path(img), out_file, duration=dur, motion=sh.get("motion", "push_in"))
    return None
