from modules.production.motif_director import classify_visual_motif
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


def _has_matching_duration(mp4_path: Path, expected_dur: float, tol: float = 0.12) -> bool:
    """Verifica que un clip en caché exista y tenga la duración exacta requerida (±0.12s)."""
    if not mp4_path or not mp4_path.exists() or mp4_path.stat().st_size < 5000:
        return False
    try:
        cmd = [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(mp4_path)
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
        if res.returncode == 0 and res.stdout.strip():
            actual = float(res.stdout.strip())
            return abs(actual - float(expected_dur)) <= tol
    except Exception:
        pass
    return False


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
    if _has_matching_duration(out_mp4, duration):
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    import textwrap
    raw_text = text.strip()
    words = raw_text.split()
    # Límite estricto anti-diapositiva: máximo 12 palabras
    if len(words) > 12:
        raw_text = " ".join(words[:12])
        words = words[:12]

    # Retícula segura: ancho máximo 1076 px (22% margen lateral a cada lado de 1920)
    MAX_TEXT_WIDTH = 1076
    MAX_TEXT_HEIGHT = 648

    if len(words) > 3 or len(raw_text) > 18:
        lines = textwrap.wrap(raw_text, width=20)
    else:
        lines = [raw_text]

    dummy_img = Image.new("RGB", (W, H))
    d_test = ImageDraw.Draw(dummy_img)

    font_size = 110 if len(lines) <= 2 else 80
    font_main = _get_font("BebasNeue.ttf", font_size)
    while font_size > 40:
        max_w = max(d_test.textbbox((0, 0), l, font=font_main)[2] - d_test.textbbox((0, 0), l, font=font_main)[0] for l in lines)
        total_h = len(lines) * int(font_size * 0.96)
        if max_w <= MAX_TEXT_WIDTH and total_h <= MAX_TEXT_HEIGHT:
            break
        font_size -= 4
        font_main = _get_font("BebasNeue.ttf", font_size)

    font_sub = _get_font("Montserrat-Bold.ttf", 26)
    font_badge = _get_font("Montserrat-Bold.ttf", 20)

    raw_bg = _load_real_rgb(bg_image)
    graded_bg = _apply_trailer_grade(raw_bg, darken=0.48, contrast=1.22)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2)/(H/2))**2)
    vignette = np.clip(1.0 - r * 0.55, 0.35, 1.0)[..., None]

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

        line_height = int(font_size * 0.96)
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
    if _has_matching_duration(out_mp4, duration):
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
            # Cinta documental elevada (H * 0.71) para dejar libre el tercio inferior a los subtítulos
            bar_y = int(H * 0.71)
            draw.rectangle([(96, bar_y), (104, bar_y + 74)], fill=(235, 185, 45))
            draw.rectangle([(104, bar_y), (880, bar_y + 74)], fill=(10, 13, 20))
            draw.text((124, bar_y + 8), tag.upper(), font=font_tag, fill=(235, 185, 45))
            draw.text((124, bar_y + 34), caption.upper()[:40], font=font_cap, fill=(245, 245, 250))

        proc.stdin.write(np.array(img).tobytes())

    proc.stdin.close()
    proc.wait()
    return out_mp4


def render_trailer_split_clash(left_img: Path, right_img: Path, out_mp4: Path,
                               duration: float = 1.8, label_left: str = "", label_right: str = "") -> Path:
    """Renderiza un plano explosivo de DUELO EN PANTALLA DIVIDIDA (Split-Screen Clash) entre los dos protagonistas/marcas reales."""
    if _has_matching_duration(out_mp4, duration):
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
    if _has_matching_duration(out_mp4, duration):
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    font_eyebrow = _get_font("Montserrat-Bold.ttf", 20)
    font_meta = _get_font("Montserrat-Regular.ttf", 15)

    clean_title = re.sub(r'^(?:ESTO\s+ES|THIS\s+IS)\s*:\s*', '', title, flags=re.IGNORECASE).strip().rstrip('.')
    import textwrap

    if ":" in clean_title:
        main_p, sub_p = [p.strip().upper() for p in clean_title.split(":", 1)]
    else:
        main_p, sub_p = clean_title.upper(), ""

    main_lines = textwrap.wrap(main_p, width=24) if len(main_p) > 26 else [main_p]
    sub_lines = (textwrap.wrap(sub_p, width=32) if len(sub_p) > 34 else [sub_p]) if sub_p else []

    dummy_img = Image.new("RGB", (W, H))
    d_test = ImageDraw.Draw(dummy_img)

    main_size = 120 if len(main_lines) == 1 else 95
    font_main = _get_font("BebasNeue.ttf", main_size)
    while main_size > 50:
        max_w = max(d_test.textbbox((0, 0), l, font=font_main)[2] - d_test.textbbox((0, 0), l, font=font_main)[0] for l in main_lines)
        if max_w <= 1650:
            break
        main_size -= 4
        font_main = _get_font("BebasNeue.ttf", main_size)

    sub_size = 72 if len(sub_lines) <= 1 else 56
    font_sub = _get_font("BebasNeue.ttf", sub_size)
    if sub_lines:
        while sub_size > 36:
            max_w = max(d_test.textbbox((0, 0), l, font=font_sub)[2] - d_test.textbbox((0, 0), l, font=font_sub)[0] for l in sub_lines)
            if max_w <= 1600:
                break
            sub_size -= 3
            font_sub = _get_font("BebasNeue.ttf", sub_size)

    # Cargar galería de hasta 3 fondos reales distintos para que el fondo cambie con dinamismo de tráiler
    candidates = []
    if bg_gallery:
        candidates.extend([Path(p) for p in bg_gallery if p and Path(p).exists()])
    if bg_image and Path(bg_image).exists() and Path(bg_image) not in candidates:
        candidates.insert(0, Path(bg_image))

    bg_plates = []
    for c_path in candidates[:3]:
        raw_p = _load_real_rgb(c_path)
        soft_p = cv2.GaussianBlur(raw_p, (9, 9), 0)
        graded_p = _apply_trailer_grade(soft_p, darken=0.36, contrast=1.28)
        bg_plates.append(graded_p)

    if not bg_plates:
        bg_plates = [_apply_trailer_grade(cinematic_backdrop(W, H), darken=0.45, contrast=1.2)]

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2)/(H/2))**2)
    vignette = np.clip(1.0 - r * 0.72, 0.18, 1.0)[..., None]

    n_plates = len(bg_plates)
    seg_dur = max(1.5, duration / float(n_plates))

    main_step = int(main_size * 1.08)
    sub_step = int(sub_size * 1.15) if sub_lines else 0
    total_block_h = len(main_lines) * main_step + (len(sub_lines) * sub_step + 30 if sub_lines else 0) + 90

    for frame_idx in range(n_frames):
        t = frame_idx / float(FPS)
        plate_idx = min(n_plates - 1, int(t / seg_dur))
        local_t = (t - plate_idx * seg_dur) / seg_dur
        active_plate = bg_plates[plate_idx]

        # Slow-push cinematográfico sobre la placa activa
        z = 1.02 + 0.07 * local_t
        cw, ch = int(W / z), int(H / z)
        x0, y0 = (W - cw) // 2, (H - ch) // 2
        bg_zoomed = cv2.resize(active_plate[y0:y0+ch, x0:x0+cw], (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)

        # Destello anamórfico sutil (streak horizontal cinematográfico azul/blanco)
        flare_x = int(W * 0.10 + (W * 0.8) * (t / max(0.1, duration)))
        flare_dist_x = np.abs(xx - flare_x) / 420.0
        flare_dist_y = np.abs(yy - H/2) / 45.0
        flare_beam = np.exp(-(flare_dist_x**2 + flare_dist_y**2)) * 48.0

        bg = bg_zoomed * vignette
        bg[..., 0] += flare_beam * 0.55
        bg[..., 1] += flare_beam * 0.75
        bg[..., 2] += flare_beam * 0.95
        if t < 0.12:
            bg += (1.0 - t / 0.12) * 75.0
        bg = np.clip(bg, 0, 255).astype(np.uint8)

        img = Image.fromarray(bg)
        draw = ImageDraw.Draw(img)

        # 1. Eyebrow superior elegante y espaciado
        ch_upper = channel_name.upper().strip()
        eyebrow_text = f"M O N O P O L I O   C E R O   ·   E X P E D I E N T E   E S P E C I A L"
        b_box = draw.textbbox((0, 0), eyebrow_text, font=font_eyebrow)
        bw = b_box[2] - b_box[0]
        y_cursor = max(180, H // 2 - total_block_h // 2)
        draw.text((W//2 - bw//2, y_cursor), eyebrow_text, font=font_eyebrow, fill=(185, 200, 220))
        y_cursor += 55

        # 2. Título principal monumental en blanco puro con micro-sombra óptica suave
        for line in main_lines:
            t_box = draw.textbbox((0, 0), line, font=font_main)
            tw = t_box[2] - t_box[0]
            for dx, dy in [(-3, 3), (3, 3), (0, 5), (0, 7)]:
                draw.text((W//2 - tw//2 + dx, y_cursor + dy), line, font=font_main, fill=(0, 0, 0))
            draw.text((W//2 - tw//2, y_cursor), line, font=font_main, fill=(255, 255, 255))
            y_cursor += main_step

        # 3. Subtítulo en rojo carmesí / platino de investigación
        if sub_lines:
            y_cursor += 15
            for s_line in sub_lines:
                s_box = draw.textbbox((0, 0), s_line, font=font_sub)
                sw = s_box[2] - s_box[0]
                for dx, dy in [(-2, 2), (2, 2), (0, 4), (0, 6)]:
                    draw.text((W//2 - sw//2 + dx, y_cursor + dy), s_line, font=font_sub, fill=(0, 0, 0))
                draw.text((W//2 - sw//2, y_cursor), s_line, font=font_sub, fill=(235, 48, 48))
                y_cursor += sub_step

        # 4. Micro-línea de acento y etiqueta de pie
        y_cursor += 20
        draw.line([(W//2 - 110, y_cursor), (W//2 + 110, y_cursor)], fill=(235, 48, 48), width=2)
        y_cursor += 18
        tag_text = "DOCUMENTAL DE INVESTIGACIÓN ORIGINAL"
        tb = draw.textbbox((0, 0), tag_text, font=font_meta)
        tw_tag = tb[2] - tb[0]
        draw.text((W//2 - tw_tag//2, y_cursor), tag_text, font=font_meta, fill=(160, 175, 195))

        proc.stdin.write(np.array(img).tobytes())

    proc.stdin.close()
    proc.wait()
    return out_mp4
    return out_mp4


def detect_title_timing_details(work_dir: Path, topic_title: str, lang: str = "es", srt_file: Path | None = None) -> dict:
    """Obtiene la sincronía exacta al milisegundo del Title Card:
    1. Prioridad 1 (Hardware-Locked): Lee title_timing_{lang}.json generado durante la síntesis vocal en voice.py,
       donde el bloque 'Esto es: [TÍTULO]' fue medido con ffprobe junto con su pausa dramática de 2.85s.
    2. Prioridad 2 (SRT Fallback): Detecta 'Esto es:' en SUBTITULOS y extiende la duración del Title Card
       hasta cubrir tanto la locución del título como la pausa de silencio previa al Acto 1.
    """
    import json
    lang_code = "en" if str(lang).lower().startswith("en") else "es"
    if work_dir and Path(work_dir).exists():
        for cand_json in (Path(work_dir) / f"title_timing_{lang_code}.json", Path(work_dir) / "title_timing.json"):
            if cand_json.exists():
                try:
                    t_meta = json.loads(cand_json.read_text(encoding="utf-8"))
                    t_start = float(t_meta.get("title_start_sec", 0.0))
                    t_card_dur = float(t_meta.get("title_card_dur_sec", 0.0))
                    t_speech_end = float(t_meta.get("title_speech_end_sec", t_start + max(3.0, t_card_dur - 2.85)))
                    t_pause = float(t_meta.get("post_title_pause_sec", 2.85))
                    if 4.0 <= t_start <= 95.0 and 4.0 <= t_card_dur <= 14.0:
                        return {
                            "start_sec": round(t_start, 2),
                            "card_dur_sec": round(t_card_dur, 2),
                            "speech_end_sec": round(t_speech_end, 2),
                            "post_pause_sec": round(t_pause, 2),
                            "source": cand_json.name
                        }
                except Exception:
                    pass

    candidates = []
    if srt_file and Path(srt_file).exists():
        candidates.append(Path(srt_file))

    dirs_to_check = [work_dir, work_dir.parent] if work_dir else []
    for d in dirs_to_check:
        if d and d.exists():
            for name in (f"SUBTITULOS_{lang_code.upper()}.srt", "SUBTITULOS.srt", "subtitles.srt", "SUBTITULOS_ES.srt", "SUBTITULOS_EN.srt"):
                cand = d / name
                if cand.exists() and cand not in candidates:
                    candidates.append(cand)

    for srt_path in candidates:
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
                        if block_start_s > 95.0:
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

                        speech_end_s = block_end_s
                        end_block_idx = idx
                        # Solo extender al bloque siguiente si el título aún no cerró en punto y no hay pausa intermedia
                        if not after_esto.endswith((".", "!", "?")) or len(after_esto.split()) < 3:
                            for j in range(idx + 1, min(idx + 3, len(blocks))):
                                lines_j = blocks[j].strip().split('\n')
                                if len(lines_j) >= 3:
                                    m_cand = re.search(r'([\d:,]+)\s*-->\s*([\d:,]+)', lines_j[1])
                                    txt_j = " ".join(lines_j[2:]).strip()
                                    if m_cand:
                                        s_j = parse_srt_time(m_cand.group(1))
                                        e_j = parse_srt_time(m_cand.group(2))
                                        if (s_j - speech_end_s) < 0.8 and (e_j - start_s) <= 8.0:
                                            speech_end_s = e_j
                                            end_block_idx = j
                                            if txt_j.endswith((".", "!", "?")):
                                                break
                                        else:
                                            break

                        # Incluir la pausa dramática post-título dentro de la duración en pantalla del Title Card
                        card_end_s = speech_end_s + 2.80
                        if end_block_idx + 1 < len(blocks):
                            lines_next = blocks[end_block_idx + 1].strip().split('\n')
                            if len(lines_next) >= 2:
                                m_next = re.search(r'([\d:,]+)\s*-->\s*([\d:,]+)', lines_next[1])
                                if m_next:
                                    next_start_s = parse_srt_time(m_next.group(1))
                                    if next_start_s > speech_end_s + 0.5:
                                        card_end_s = min(speech_end_s + 4.0, max(speech_end_s + 1.5, next_start_s - 0.08))

                        dur = max(4.8, min(11.5, round(card_end_s - start_s, 2)))
                        return {
                            "start_sec": round(start_s, 2),
                            "card_dur_sec": dur,
                            "speech_end_sec": round(speech_end_s, 2),
                            "post_pause_sec": round(max(1.5, dur - (speech_end_s - start_s)), 2),
                            "source": srt_path.name
                        }
        except Exception as _e:
            print(f"[cold_open] ⚠️ Error analizando subtítulos para título: {_e}")

    return {
        "start_sec": 20.3,
        "card_dur_sec": 7.5,
        "speech_end_sec": 24.8,
        "post_pause_sec": 2.7,
        "source": "default_fallback"
    }


def detect_title_timing_from_subtitles(work_dir: Path, topic_title: str, lang: str = "es", srt_file: Path | None = None) -> tuple[float, float]:
    """Detecta el segundo exacto en que la locución proclama 'Esto es: [Título]' y la duración total del Title Card + Pausa."""
    details = detect_title_timing_details(work_dir, topic_title, lang=lang, srt_file=srt_file)
    return details["start_sec"], details["card_dur_sec"]


def _extract_caption_from_filename(p: Path | None, default_topic: str = "") -> str:
    """Convierte el nombre de archivo de Wikimedia Commons en un rótulo documental limpio y humano
    (eliminando prefijos técnicos como 'wiki_real_06_File_641' o códigos crípticos)."""
    fallback_clean = (default_topic.split(":")[0].strip() if default_topic else "EXPEDIENTE").upper()
    if not p:
        return f"{fallback_clean} · ARCHIVO OFICIAL"
    name = p.stem
    name = re.sub(r'^(?:commons_real|wiki_real|portrait|entity|scene)_\d+_(?:File_)?', '', name, flags=re.IGNORECASE)
    name = re.sub(r'^(?:commons_real|wiki_real|portrait|entity|scene)_?', '', name, flags=re.IGNORECASE)
    name = re.sub(r'\b(?:File|Archivo|Image| Wiki |Real)\b', '', name, flags=re.IGNORECASE)
    name = re.sub(r'(_jpg|_png|_jpeg|_svg|_cropped|_edit)', '', name, flags=re.IGNORECASE)
    name = re.sub(r'[_\-]+', ' ', name).strip()
    # Eliminar códigos numéricos sueltos o siglas técnicas ilegibles al inicio
    tokens = [t for t in name.split() if len(t) >= 3 and not t.isdigit() and not re.match(r'^\d+[a-zA-Z]+$', t)]
    clean_label = " ".join(tokens).strip()
    if len(clean_label) < 5 or any(k in clean_label.lower() for k in ("wiki", "entity", "scene", "commons", "default", "stock")):
        return f"{fallback_clean} · EVIDENCIA HISTÓRICA"
    return clean_label.upper()[:36]


def build_cold_open_sequence(scenes: list[dict],
                             image_paths: list[Path],
                             work_dir: Path,
                             topic_title: str = "",
                             asset_pool: dict = None,
                             log_callback=print,
                             subtitles_srt: Path | None = None,
                             lang: str = "es") -> list[dict]:
    """Construye un Tráiler Cinematográfico Explosivo (11 micro-planos antes del título + Title Card sincronizado al milisegundo)
    utilizando 100% videos reales de archivo/acción y fotografías históricas reales del tema seleccionado."""
    shots = []

    title_details = detect_title_timing_details(work_dir, topic_title, lang=lang, srt_file=subtitles_srt)
    target_title_start = title_details["start_sec"]
    target_title_dur = title_details["card_dur_sec"]
    target_speech_end = title_details["speech_end_sec"]
    target_post_pause = title_details["post_pause_sec"]
    if log_callback:
        log_callback(
            f"⏱️ [Cold Open Engine]: Título sincronizado ({title_details['source']}) en t={target_title_start:.2f}s "
            f"(voz hasta {target_speech_end:.2f}s + pausa dramática {target_post_pause:.2f}s -> Title Card {target_title_dur:.2f}s)."
        )

    # Recopilar videos reales (priorizando metraje documental histórico doc_archive_* y stock automotriz/industrial)
    pool_vids = asset_pool.get("videos") if asset_pool and isinstance(asset_pool.get("videos"), list) else []
    pool_photos = asset_pool.get("photos") if asset_pool and isinstance(asset_pool.get("photos"), list) else []
    portraits_map = asset_pool.get("portraits") if asset_pool and isinstance(asset_pool.get("portraits"), dict) else {}

    # Seleccionar hasta 5 videos reales de alto impacto para el tráiler
    trailer_vids = []
    # Puntuación semántica por relevancia con la entidad y proceso industrial/histórico
    title_words = set(re.findall(r'[a-zA-Z0-9]{3,}', topic_title.lower()))
    industry_keywords = {"factory", "plant", "bottling", "machinery", "assembly", "archive", "vintage", "commercial", "headquarters", "conveyor", "industrial", "historic", "origin"}

    def _vid_path(v) -> Path:
        if isinstance(v, dict):
            return Path(v.get("video_file"))
        return Path(v)

    def _score_vid_relevance(v) -> int:
        p = _vid_path(v)
        name_l = p.name.lower()
        score = 0
        if any(w in name_l for w in title_words):
            score += 20
        if any(w in name_l for w in industry_keywords):
            score += 10
        if "doc_archive" in name_l:
            score += 5
        if any(bw in name_l for bw in ("samoa", "pollution", "vlog", "unrelated", "reaction")):
            score -= 100
        return score

    from modules.historical_archive import _verify_documentary_visual_asset

    preferred_vid_order = sorted(
        [v for v in pool_vids if _vid_path(v).exists() and _vid_path(v).stat().st_size > 20000],
        key=_score_vid_relevance,
        reverse=True
    )
    cat_items = (asset_pool.get("semantic_catalog", {}) or {}).get("items", {}) if asset_pool else {}
    cold_bridge_vids = 0
    cold_river_vids = 0
    for v in preferred_vid_order:
        vp = _vid_path(v)
        v_motif = classify_visual_motif(vp, catalog=cat_items)
        if v_motif == "nature_forest":
            continue
        if v_motif == "bridge":
            if cold_bridge_vids >= 1:
                continue
            cold_bridge_vids += 1
        elif v_motif == "river_water":
            if cold_river_vids >= 1:
                continue
            cold_river_vids += 1
        if _verify_documentary_visual_asset(vp, topic_title, "Secuencia de Alto Impacto Inicial"):
            trailer_vids.append(v)
            if v in pool_vids:
                pool_vids.remove(v)
            if len(trailer_vids) >= 5:
                break

    # Helper para descartar imágenes oscuras, gráficos blancos o iconos PNG planos
    def _is_safe_photo_lum(p: Path) -> bool:
        try:
            fn_l = p.name.lower()
            if any(b in fn_l for b in ("diagram", "chart", "graph", "scatter", "plot", "_png", "_svg", "logo", "icon", "aviacionavion")):
                return False
            im = cv2.imread(str(p))
            if im is None or im.size == 0:
                return False
            white_ratio = float(np.mean((im[..., 0] > 222) & (im[..., 1] > 222) & (im[..., 2] > 222)))
            if white_ratio > 0.34:
                return False
            m = float(np.mean(im))
            s = float(np.std(im))
            return 22.0 <= m <= 212.0 and s >= 14.0
        except Exception:
            return False

    # Priorizar SIEMPRE las fotografías reales de la marca (fachada, logo, producto, sede) en los primeros 3 lugares (0, 1, 2)
    # y colocar los retratos de fundadores/CEOs a partir de la posición 3 para que el espectador identifique la marca al instante (0:00s)
    trailer_photos = []
    real_dir = work_dir / "real_assets" if work_dir else None
    all_cand_photos = [Path(p) for p in pool_photos if Path(p).exists() and _is_safe_photo_lum(Path(p))]
    if real_dir and real_dir.exists() and len(all_cand_photos) < 15:
        for rp in [Path(p) for p in (image_paths or []) if p and Path(p).exists()]:
            if rp not in all_cand_photos and _is_safe_photo_lum(rp):
                all_cand_photos.append(rp)

    # 1. Primeras fotos con cuota estricta de motivo (máximo 1 foto de puente/río en el tráiler)
    cold_bridge_photos = 0
    cold_river_photos = 0
    for p_cand in all_cand_photos:
        p_motif = classify_visual_motif(p_cand, catalog=cat_items)
        if p_motif in ("bridge", "river_water"):
            if cold_bridge_photos >= 1:
                continue
            cold_bridge_photos += 1
        if p_cand not in trailer_photos:
            trailer_photos.append(p_cand)
            if p_cand in pool_photos:
                pool_photos.remove(p_cand)
            if len(trailer_photos) >= 3:
                break

    # 2. Retratos reales de fundadores / CEOs en posiciones 3+
    for _, port_p in portraits_map.items():
        if Path(port_p).exists() and Path(port_p) not in trailer_photos and _is_safe_photo_lum(Path(port_p)):
            trailer_photos.append(Path(port_p))

    # 3. Resto de fotos reales del archivo histórico (respetando cuota estricta de motivos)
    for p_cand in all_cand_photos:
        if p_cand in trailer_photos:
            continue
        p_motif = classify_visual_motif(p_cand, catalog=cat_items)
        if p_motif in ("bridge", "river_water"):
            if cold_bridge_photos >= 1:
                continue
            cold_bridge_photos += 1
        trailer_photos.append(p_cand)
        if p_cand in pool_photos:
            pool_photos.remove(p_cand)
        if len(trailer_photos) >= 12:
            break

    if not trailer_photos and image_paths:
        trailer_photos = [Path(p) for p in image_paths if p and Path(p).exists() and _is_safe_photo_lum(Path(p))]

    def _get_photo(idx: int) -> Path | None:
        if not trailer_photos:
            return image_paths[0] if image_paths else None
        return trailer_photos[idx % len(trailer_photos)]

    def _get_vid(idx: int) -> Path | None:
        if not trailer_vids:
            return None
        v = trailer_vids[idx % len(trailer_vids)]
        return _vid_path(v)

    def _get_vid_offset(idx: int) -> float:
        if not trailer_vids:
            return 0.0
        v = trailer_vids[idx % len(trailer_vids)]
        if isinstance(v, dict):
            return float(v.get("start_offset", 0.0))
        return 0.0

    cold_scenes = scenes[:3] if scenes else []

    # Extraer nombres si el título tiene rivalidad 'vs' o entidad corporativa exacta
    main_title_part = topic_title.split(":")[0].strip()
    is_vs = bool(re.search(r'\b(?:vs\.?|contra)\b', main_title_part, flags=re.IGNORECASE))
    if is_vs:
        parts_vs = re.split(r'\b(?:vs\.?|contra)\b', main_title_part, flags=re.IGNORECASE)
        rival_a = parts_vs[0].strip().upper()
        rival_b = parts_vs[1].strip().upper() if len(parts_vs) > 1 else "EL RIVAL"
    else:
        try:
            from modules.shorts_pro_engine import _extract_company_from_title
            exact_brand = _extract_company_from_title(topic_title)
        except Exception:
            exact_brand = ""
        rival_a = (exact_brand.upper() if (exact_brand and exact_brand != "Monopolio") else main_title_part.upper())[:22]
        rival_b = "EL IMPERIO" if "monopolio" not in topic_title.lower() else "EL MONOPOLIO"

    # Generación dinámica de fechas y titulares de apertura
    t1_raw = cold_scenes[0].get("text_overlay") if len(cold_scenes) > 0 and cold_scenes[0].get("text_overlay") else None
    if not t1_raw or "maranello" in str(t1_raw).lower():
        sc0_narr = cold_scenes[0].get("narration_cue", "") if cold_scenes else ""
        m_yr = re.search(r'\b(1[89]\d{2}|20\d{2})\b', sc0_narr)
        yr_val = m_yr.group(1) if m_yr else "EL ORIGEN"
        t1 = f"{yr_val} · {rival_a}"
    else:
        t1 = str(t1_raw).upper()

    t2_raw = cold_scenes[1].get("text_overlay") if len(cold_scenes) > 1 and cold_scenes[1].get("text_overlay") else None
    if not t2_raw or "insulto" in str(t2_raw).lower():
        t2 = "EL NACIMIENTO DEL MONOPOLIO" if not is_vs else f"{rival_a} VS {rival_b}"
    else:
        t2 = str(t2_raw).upper()

    # Secuencia de Tráiler Cinematográfico Dinámica y Adaptativa al Tema (Brand-First Hook desde 0.0s)
    pre_title_plan = [
        # 1. GANCHO INMEDIATO DE MARCA (0.0s - 1.8s): Fotografía Real Verificada #1 (Fachada / Logo / Producto oficial de la marca)
        {
            "scene_id": 1,
            "type": "trailer_photo",
            "arch_file": _get_photo(0),
            "caption": rival_a,
            "tag": "ARCHIVO HISTÓRICO REAL",
            "motion": "push_in",
            "base_dur": 1.8,
            "sfx": "reveal"
        },
        # 2. EVIDENCIA REAL DE MARCA #2 (1.8s - 3.5s): Segunda fotografía real verificada de la marca/sede/producto
        {
            "scene_id": 1,
            "type": "trailer_photo",
            "arch_file": _get_photo(1),
            "caption": _extract_caption_from_filename(_get_photo(1), rival_a),
            "tag": "EVIDENCIA DOCUMENTAL · ARCHIVO REAL",
            "motion": "zoom_out",
            "base_dur": 1.7,
            "sfx": "whoosh"
        },
        # 3. Video Real en movimiento (Producción / Operaciones / Archivo en movimiento)
        {
            "scene_id": 1,
            "type": "real_video" if _get_vid(0) else "trailer_photo",
            "video_file": _get_vid(0),
            "start_offset": _get_vid_offset(0),
            "arch_file": _get_photo(2),
            "caption": rival_b if is_vs else f"{rival_a} · OPERACIONES",
            "tag": "INGENIERÍA MECÁNICA" if is_vs else "EXPANSIÓN GLOBAL",
            "motion": "pan_right",
            "base_dur": 1.8,
            "sfx": "whoosh"
        },
        # 4. Fotografía Real Protagonista / Fundador / CEO
        {
            "scene_id": 1,
            "type": "trailer_photo",
            "arch_file": _get_photo(3),
            "caption": _extract_caption_from_filename(_get_photo(3), rival_b if is_vs else rival_a),
            "tag": "PROTAGONISTA · ARCHIVO REAL",
            "motion": "push_in",
            "base_dur": 1.7,
            "sfx": "camera_flash"
        },
        # 5. Golpe de Tráiler 1 (Slam Text SOBRE fotografía histórica real en zoom)
        {
            "scene_id": 2,
            "type": "slam_text",
            "text": str(t1).upper(),
            "sub": f"{rival_a} · EL PUNTO DE QUIEBRE" if not is_vs else f"{rival_a} · EL DESAFÍO",
            "badge": "MOMENTO HISTÓRICO",
            "img": _get_photo(2),
            "base_dur": 1.9,
            "sfx": "impact"
        },
        # 6. Video Real #3 (Expansión masiva / Fábrica / Mercado)
        {
            "scene_id": 2,
            "type": "real_video" if _get_vid(2) else "trailer_photo",
            "video_file": _get_vid(2),
            "start_offset": _get_vid_offset(2),
            "arch_file": _get_photo(3),
            "caption": _extract_caption_from_filename(_get_photo(3), main_title_part),
            "tag": "PRODUCCIÓN A GRAN ESCALA" if not is_vs else "ARCHIVO HISTÓRICO",
            "motion": "push_in",
            "base_dur": 1.9,
            "sfx": "whoosh"
        },
        # 7. Fotografía Real Máquina / Producto Icónico
        {
            "scene_id": 2,
            "type": "trailer_photo",
            "arch_file": _get_photo(4),
            "caption": _extract_caption_from_filename(_get_photo(4), main_title_part),
            "tag": "IMPERIO COMERCIAL" if not is_vs else "LEYENDA INDUSTRIAL",
            "motion": "pan_left",
            "base_dur": 1.7,
            "sfx": "camera_flash"
        },
        # 8. Video Real #4 (Distribución global / Fuerza de mercado)
        {
            "scene_id": 3,
            "type": "real_video" if _get_vid(3) else "trailer_photo",
            "video_file": _get_vid(3),
            "start_offset": _get_vid_offset(3),
            "arch_file": _get_photo(5),
            "caption": "DOMINIO GLOBAL" if not is_vs else "RIVALIDAD HISTÓRICA",
            "tag": "PODER DE MERCADO",
            "motion": "push_in",
            "base_dur": 1.8,
            "sfx": "whoosh"
        },
        # 9. Golpe de Tráiler 2 (Slam Text SOBRE imagen real de archivo)
        {
            "scene_id": 3,
            "type": "slam_text",
            "text": str(t2).upper(),
            "sub": "EL CONTROL TOTAL DEL RECURSO" if not is_vs else "LA GUERRA MÁS CARA DE LA HISTORIA",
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
        # 11. Duelo en Pantalla Dividida (Split Clash) si es versus, o Slow-Push Épico a Sede si es monopolio único
        {
            "scene_id": 3,
            "type": "split_clash" if is_vs else "trailer_photo",
            "left_img": next((p for p in trailer_photos if rival_a.lower()[:4] in p.name.lower()), _get_photo(0)),
            "right_img": next((p for p in trailer_photos if rival_b.lower()[:4] in p.name.lower()), _get_photo(1)),
            "arch_file": _get_photo(0),
            "label_left": rival_a,
            "label_right": rival_b,
            "caption": f"EL IMPERIO DE {rival_a}" if not is_vs else rival_a,
            "tag": "PODER ABSOLUTO" if not is_vs else "RIVALIDAD",
            "motion": "macro_push",
            "base_dur": 2.0,
            "sfx": "sub_drop"
        },
    ]

    available_pre_title = max(10.0, target_title_start)
    total_base = sum(p["base_dur"] for p in pre_title_plan)
    scale_factor = available_pre_title / total_base if total_base > 0 else 1.0

    current_time = 0.0
    for idx_p, p in enumerate(pre_title_plan):
        if idx_p == len(pre_title_plan) - 1:
            # El último plano antes del título absorbe exactamente el resto hasta target_title_start
            d = round(max(1.0, target_title_start - current_time), 2)
        else:
            d = round(max(1.2, p["base_dur"] * scale_factor), 2)
        sh_entry = dict(p)
        sh_entry.pop("base_dur", None)
        sh_entry.update({
            "i": len(shots) + 1,
            "duration": d,
            "start": round(current_time, 2),
            "end": round(current_time + d, 2)
        })
        shots.append(sh_entry)
        current_time = round(current_time + d, 2)

    # Forzar el límite exacto del Title Card
    current_time = round(target_title_start, 2)

    # Seleccionar hasta 3 fotos horizontales icónicas reales con prioridad semántica a la entidad
    horiz_photos = []
    entity_stem = rival_a.lower()[:5]
    all_cand_photos_sorted = sorted(
        all_cand_photos,
        key=lambda p: (0 if entity_stem in p.name.lower() or "commons_real" in p.name.lower() else 1)
    )
    for cand_p in all_cand_photos_sorted:
        try:
            im_chk = cv2.imread(str(cand_p))
            if im_chk is not None and im_chk.shape[1] >= im_chk.shape[0] * 1.12:
                m_lum = float(np.mean(im_chk))
                if 22.0 <= m_lum <= 245.0 and float(np.std(im_chk)) >= 8.0:
                    horiz_photos.append(cand_p)
        except Exception as _e:
            print(f"[cold_open] ⚠️ im_chk = cv2.imread(str(cand_p)): {_e}")
    title_gallery = horiz_photos[:3] if len(horiz_photos) >= 3 else [p for p in (_get_photo(4), _get_photo(6), _get_photo(8)) if p]

    # Plano 12: Title Card Monumental sincronizado al milisegundo con 'Esto es: [TÍTULO]' + Pausa Dramática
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
        "title_speech_end": round(target_speech_end, 2),
        "post_title_pause": round(target_post_pause, 2),
        "sfx": "reveal"
    })
    current_time = round(target_title_start + target_title_dur, 2)

    if log_callback:
        log_callback(f"⚡ [Cold Open Engine]: Tráiler explosivo de {len(shots)} planos 100% REALES montado. Título monumental de t={target_title_start:.2f}s a {current_time:.2f}s.")

    return shots


def render_cold_open_shot(sh: dict, out_file: Path) -> Path | None:
    """Renderiza cada plano del Tráiler Cold Open con activos 100% reales y verificación estricta de duración."""
    stype = sh.get("type")
    dur = sh.get("duration", 1.8)
    if _has_matching_duration(out_file, dur):
        return out_file
    elif out_file.exists():
        out_file.unlink(missing_ok=True)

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
