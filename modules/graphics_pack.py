"""Módulo de Gráficos Cinematográficos Animados (Motion Graphics Pack).

Estilo MagnatesMedia:
- `stat`: Contador gigante animado con slam metálico y glow (ej: 92%, $1.75B).
- `headline`: Recorte de periódico de época con barrido de marcador amarillo/dorado.
- `date`: Estampado cronológico con reveal de máquina de escribir (ej: 1984 · VELDHOVEN).
- `quote`: Cita textual con comillas doradas flotantes.
- `person`: Ficha de personaje o directivo con marco dorado.
- `location`: Radar / cuadrícula cartográfica con punto pulsante de coordenadas.
- `compare`: Gráfico comparativo de barras enfrentadas (A vs B).

Salida: 1920x1080 24fps, H.264, sin audio, duración exacta.
"""

import math
import re
import subprocess
import textwrap
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from modules.asset_tracker import tracker

ROOT = Path(__file__).resolve().parents[1]
FONTS_DIR = ROOT / "assets" / "fonts"

W, H = 1920, 1080
FPS = 24
GOLD = np.array([212, 160, 23], dtype=np.float32)
CREAM = np.array([242, 230, 200], dtype=np.float32)

_STATIC_CANVAS_BASE = None
_GRAIN_CACHE = None


def _get_static_canvas_base() -> np.ndarray:
    global _STATIC_CANVAS_BASE, _GRAIN_CACHE
    if _STATIC_CANVAS_BASE is not None:
        return _STATIC_CANVAS_BASE

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    norm_y = yy / float(H)
    norm_x = (xx - W * 0.5) / float(W * 0.5)
    dist = np.sqrt(norm_x**2 * 0.6 + (norm_y - 0.4)**2)
    dist = np.clip(dist / 1.15, 0.0, 1.0)

    # Gradiente cinematográfico: centro navy/slate claro (42, 50, 68) a bordes carbón slate (28, 34, 48)
    c_center = np.array([42.0, 50.0, 68.0], dtype=np.float32)
    c_edge = np.array([28.0, 34.0, 48.0], dtype=np.float32)
    base = c_center * (1.0 - dist[..., None]) + c_edge * dist[..., None]

    # Cuadrícula blueprint / isométrica técnica sutil
    grid_mask = ((xx.astype(np.int32) % 120 == 0) | (yy.astype(np.int32) % 120 == 0))
    base += np.array([4.0, 6.0, 9.0], dtype=np.float32) * grid_mask[..., None]
    dots_mask = ((xx.astype(np.int32) % 120 == 0) & (yy.astype(np.int32) % 120 == 0))
    base += np.array([8.0, 11.0, 16.0], dtype=np.float32) * dots_mask[..., None]

    # Filetes arquitectónicos de encuadre superior e inferior
    rule_mask = (yy.astype(np.int32) == 120) | (yy.astype(np.int32) == H - 120)
    base += np.array([6.0, 8.0, 12.0], dtype=np.float32) * rule_mask[..., None]

    np.random.seed(42)
    _GRAIN_CACHE = [np.random.normal(0, 1.4, (H, W, 1)).astype(np.float32) for _ in range(8)]
    _STATIC_CANVAS_BASE = base
    return _STATIC_CANVAS_BASE


from modules.font_loader import load_font

def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return load_font(name, size)



def _encoder(out: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


def _ease_out(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def _base_canvas(bg_image: Path | None, t: float, duration: float) -> np.ndarray:
    """Crea el fondo cinematográfico de alto presupuesto estilo Netflix/MagnatesMedia.

    Cuando bg_image es None o tiene luminancia media < 20, genera un fondo enriquecido con
    gradiente navy/slate (RGB ~24, 28, 38 a 14, 16, 22), barrido de luz dorada ambiental,
    grano fílmico sutil de 35mm y líneas de cuadrícula blueprint geométrica.
    Nunca produce una pantalla negra ni valores cercanos a RGB(4, 4, 6).
    """
    static_base = _get_static_canvas_base()

    # 1. Barrido de luz ambiental dorada cálida en movimiento continuo
    p = t / max(0.1, duration)
    sw_w, sw_h = 320, 180
    xs = np.linspace(0, 1, sw_w, dtype=np.float32)
    ys = np.linspace(0, 1, sw_h, dtype=np.float32)[:, None]
    glow_small = np.exp(-(((xs - (0.2 + 0.6 * p)) / 0.5)**2 + ((ys - 0.4) / 0.5)**2) * 2.0)
    glow_full = cv2.resize(glow_small, (W, H)) * 28.0
    gold_rgb = np.array([212.0, 160.0, 30.0], dtype=np.float32) / 255.0

    global _GRAIN_CACHE
    f_idx = int(t * FPS)
    grain = _GRAIN_CACHE[f_idx % len(_GRAIN_CACHE)] if _GRAIN_CACHE else 0.0

    procedural = static_base + (gold_rgb * glow_full[..., None]) + grain
    procedural = np.clip(procedural, 36.0, 255.0)

    # 2. Si hay imagen de fondo y tiene luminancia adecuada (>= 20)
    if bg_image and Path(bg_image).exists():
        try:
            im = cv2.imread(str(bg_image))
            if im is not None:
                gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
                mean_lum = float(np.mean(gray))
                if mean_lum >= 20.0:
                    im_rgb = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
                    scale = 1.12 + 0.18 * (t / max(0.1, duration))
                    h, w = im_rgb.shape[:2]
                    cw, ch = max(64, int(w / scale)), max(64, int(h / scale))
                    x0, y0 = int(max(0, w - cw) * (t / max(0.1, duration))), max(0, (h - ch) // 2)
                    crop = im_rgb[y0:y0+ch, x0:x0+cw]
                    frame = cv2.resize(crop, (W, H), interpolation=cv2.INTER_LINEAR)
                    frame = cv2.GaussianBlur(frame, (13, 13), 0).astype(np.float32) * 0.72
                    # Se mezcla con el fondo procedural para garantizar contraste sin caer a negro
                    return np.maximum(procedural, frame)
        except Exception:
            pass

    return procedural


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


def _render_magnates_newspaper(spec: dict, out_mp4: Path, duration: float = 4.5,
                               bg_image: Path | None = None) -> Path | None:
    """Renderiza un auténtico periódico de prensa de época estilo documental MagnatesMedia:
    - Textura fotorrealista de papel prensa con fibras, envejecimiento sepia y pliegue central.
    - Cabecera gótica 'The Financial Chronicle' o cabecera oficial con filetes dobles y metadatos.
    - 3 columnas densas de periodismo de investigación con filetes divisorios.
    - Fotografía de archivo halftone B&W de la escena con pie de foto de época.
    - Titular en tipografía de prensa bold oscura con barrido fluido de marcador fluorescente translúcido.
    - Sello oficial 'CONFIDENTIAL' en tinta roja envejecida.
    - Rotación 3D leve (-2.2°), sombra suave multicapa y zoom cinematográfico lento en push-in.
    """
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    gfx = spec.get("graphic", {}) if isinstance(spec.get("graphic"), dict) else {}
    raw_text = str(gfx.get("text") or spec.get("headline") or spec.get("text") or "").strip()
    sub_text = str(gfx.get("sub") or spec.get("sub") or "ARCHIVO HISTÓRICO").strip()
    entity = str(spec.get("entity") or gfx.get("entity") or spec.get("topic_subject") or "EL MONOPOLIO").upper().strip()

    # Si el titular está vacío o es genérico, generar un titular periodístico de impacto
    cleaned_hl = raw_text.strip(' "\'“”«»`').strip()
    if not cleaned_hl or len(cleaned_hl) < 4 or cleaned_hl.lower() in ("none", "null", "expediente", "headline", "expediente investigativo"):
        raw_text = f"REVELAN EL ACUERDO CONFIDENCIAL DE {entity}"
    else:
        raw_text = cleaned_hl

    pw, ph = 1420, 840
    n_frames = max(12, int(duration * FPS))

    # 1. Textura base de papel de prensa envejecido con micro-fibras
    np.random.seed(42)
    paper = np.full((ph, pw, 3), [236, 230, 214], dtype=np.float32)
    noise = np.random.normal(0, 3.2, (ph, pw, 3)).astype(np.float32)
    paper += noise

    # Viñeta de bordes (papel oxidado/amarillento en extremos)
    yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)
    dist_edge_x = np.minimum(xx, pw - xx) / (pw * 0.5)
    dist_edge_y = np.minimum(yy, ph - yy) / (ph * 0.5)
    dist_edge = np.minimum(dist_edge_x, dist_edge_y)
    edge_aging = np.clip(dist_edge / 0.16, 0.0, 1.0)
    paper = paper * (0.91 + 0.09 * edge_aging[..., None])

    # Pliegue sutil en el centro
    fold_dist = np.abs(xx - pw * 0.5)
    fold_shadow = np.exp(-((fold_dist - 2) ** 2) / 18.0) * 0.07
    fold_highlight = np.exp(-((fold_dist + 2) ** 2) / 18.0) * 0.05
    paper = paper * (1.0 - fold_shadow[..., None]) + (fold_highlight[..., None] * 255.0)
    paper = np.clip(paper, 0, 255).astype(np.uint8)
    paper_base = Image.fromarray(paper)

    # Fuentes
    f_masthead = _newspaper_font("OLDENGL.TTF", 62)
    f_meta = _newspaper_font("georgia.ttf", 11)
    f_subhl = _newspaper_font("timesi.ttf", 16)
    f_body = _newspaper_font("times.ttf", 11)
    f_body_bold = _newspaper_font("timesbd.ttf", 12)
    f_caption = _newspaper_font("timesi.ttf", 10)
    f_stamp = _font("Montserrat.ttf", 20)

    draw_b = ImageDraw.Draw(paper_base)

    # Cabecera superior
    draw_b.text((45, 24), "EDICIÓN ESPECIAL INVESTIGATIVA · ARCHIVO HISTÓRICO", font=f_meta, fill=(75, 70, 65))
    draw_b.text((pw - 45, 24), "DOCUMENTO JUDICIAL CLASIFICADO", font=f_meta, fill=(75, 70, 65), anchor="ra")

    # Nombre de cabecera
    masthead_title = "The Financial Chronicle" if "financial" in sub_text.lower() or "mercado" in raw_text.lower() else "The Daily Investigation"
    draw_b.text((pw // 2, 70), masthead_title, font=f_masthead, fill=(28, 26, 24), anchor="mm")

    # Filetes dobles ornamentales
    draw_b.line([(45, 110), (pw - 45, 110)], fill=(35, 32, 30), width=2)
    draw_b.line([(45, 114), (pw - 45, 114)], fill=(70, 65, 60), width=1)

    # Metadatos de edición
    draw_b.text((48, 126), "VOL. CLXXXII NO. 49", font=f_meta, fill=(65, 60, 55))
    meta_center = f"INVESTIGACIÓN ESPECIAL · {sub_text.upper()} · ARCHIVO DOCUMENTAL"
    draw_b.text((pw // 2, 126), meta_center[:70], font=f_meta, fill=(50, 45, 40), anchor="ma")
    draw_b.text((pw - 48, 126), "OCTUBRE 1998 · ARCHIVO JUDICIAL", font=f_meta, fill=(65, 60, 55), anchor="ra")
    draw_b.line([(45, 138), (pw - 45, 138)], fill=(35, 32, 30), width=1)

    # Titular formateado
    hl_text = raw_text.upper()
    font_size = 44 if len(hl_text) < 42 else (36 if len(hl_text) < 68 else 30)
    f_hl = _newspaper_font("timesbd.ttf", font_size)

    # Subtitular de contexto
    sub_hl = "Documentos desclasificados y expedientes confidenciales revelan la monopolización sistemática de redes críticas."
    draw_b.text((pw // 2, 210), sub_hl, font=f_subhl, fill=(60, 55, 50), anchor="mm")
    draw_b.line([(45, 228), (pw - 45, 228)], fill=(120, 115, 105), width=1)

    # Columnas
    col_w = (pw - 90 - 40) // 3
    col_x = [45, 45 + col_w + 20, 45 + (col_w + 20) * 2]
    top_y = 238
    bot_y = ph - 35
    draw_b.line([(col_x[1] - 10, top_y), (col_x[1] - 10, bot_y)], fill=(185, 178, 165), width=1)
    draw_b.line([(col_x[2] - 10, top_y), (col_x[2] - 10, bot_y)], fill=(185, 178, 165), width=1)

    # Columna 1: Fotografía de archivo Halftone B&W
    photo_h = 220
    photo_pasted = False
    if bg_image and Path(bg_image).exists():
        try:
            im_cv = cv2.imread(str(bg_image))
            if im_cv is not None:
                gray = cv2.cvtColor(im_cv, cv2.COLOR_BGR2GRAY)
                clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
                gray = clahe.apply(gray)
                ih, iw = gray.shape
                aspect = col_w / float(photo_h)
                if iw / float(ih) > aspect:
                    cw = int(ih * aspect)
                    x0 = (iw - cw) // 2
                    crop = gray[:, x0:x0+cw]
                else:
                    ch = int(iw / aspect)
                    y0 = (ih - ch) // 2
                    crop = gray[y0:y0+ch, :]
                resized = cv2.resize(crop, (col_w, photo_h))
                # Trama de semitono
                for py in range(photo_h):
                    if py % 3 == 0:
                        resized[py, :] = np.clip(resized[py, :].astype(np.int16) - 18, 0, 255).astype(np.uint8)
                photo_rgb = cv2.cvtColor(resized, cv2.COLOR_GRAY2RGB)
                paper_base.paste(Image.fromarray(photo_rgb), (col_x[0], top_y))
                photo_pasted = True
        except Exception:
            pass

    if not photo_pasted:
        photo_arr = np.zeros((photo_h, col_w, 3), dtype=np.uint8)
        for py in range(photo_h):
            for pxx in range(col_w):
                val = int(128 + 55 * np.sin(pxx * 0.04) * np.cos(py * 0.05) + np.random.normal(0, 15))
                photo_arr[py, pxx] = [val, val, val]
        paper_base.paste(Image.fromarray(photo_arr), (col_x[0], top_y))

    draw_b.rectangle([col_x[0], top_y, col_x[0] + col_w, top_y + photo_h], outline=(40, 38, 35), width=1)
    draw_b.text((col_x[0], top_y + photo_h + 8), "Fig. 1 — Registros y operaciones confidenciales del sector investigado.", font=f_caption, fill=(70, 65, 60))

    # Párrafos de texto periodístico denso
    body_paragraphs = [
        "Un informe de inteligencia clasificado obtenido por esta publicación detalla la extraordinaria concentración de activos estratégicos en rutas marítimas clave.",
        "Sindicatos financieros y consorcios comerciales aseguraron concesiones exclusivas a través de tres continentes, consolidando un monopolio indiscutible.",
        "Autoridades regulatorias de Europa y América del Norte no anticiparon el riesgo sistémico derivado del control privado de las cadenas mundiales de suministro.",
        "Según manifiestos operativos confidenciales, la infraestructura crítica permanece bajo el dominio férreo de una alianza corporativa restringida.",
        "Comunicaciones desclasificadas revelan que los organismos de supervisión recibieron reiteradas alertas sobre estos estrangulamientos sin tomar medidas.",
        "Analistas del sector califican los esquemas tarifarios como un engranaje hermético que bloquea competidores y blinda a los operadores dominantes."
    ]

    curr_y = top_y + photo_h + 26
    for p in body_paragraphs[:2]:
        for line in textwrap.wrap(p, width=42):
            if curr_y < bot_y - 12:
                draw_b.text((col_x[0], curr_y), line, font=f_body, fill=(45, 42, 38))
                curr_y += 14
        curr_y += 6

    curr_y = top_y
    draw_b.text((col_x[1], curr_y), "LA ESTRUCTURA DEL PODER", font=f_body_bold, fill=(30, 28, 25))
    curr_y += 18
    for p in body_paragraphs[1:5]:
        for line in textwrap.wrap(p, width=42):
            if curr_y < bot_y - 12:
                draw_b.text((col_x[1], curr_y), line, font=f_body, fill=(45, 42, 38))
                curr_y += 14
        curr_y += 6

    curr_y = top_y
    draw_b.text((col_x[2], curr_y), "ACUERDO CONFIDENCIAL DE CÁRTEL", font=f_body_bold, fill=(30, 28, 25))
    curr_y += 18
    for p in body_paragraphs[3:]:
        for line in textwrap.wrap(p, width=42):
            if curr_y < bot_y - 12:
                draw_b.text((col_x[2], curr_y), line, font=f_body, fill=(45, 42, 38))
                curr_y += 14
        curr_y += 6

    # Sello rojo 'CONFIDENCIAL' de época
    stamp_img = Image.new("RGBA", (220, 56), (0, 0, 0, 0))
    d_st = ImageDraw.Draw(stamp_img)
    d_st.rounded_rectangle([3, 3, 217, 53], radius=4, outline=(175, 40, 35, 175), width=3)
    d_st.text((110, 28), "CONFIDENCIAL", font=f_stamp, fill=(175, 40, 35, 175), anchor="mm")
    stamp_rot = stamp_img.rotate(14, expand=True, resample=Image.Resampling.BICUBIC)
    paper_base.paste(stamp_rot, (pw - 250, 145), stamp_rot)

    # Pre-calcular sombra 3D fija y canvas estático
    angle = -2.2
    shadow_img = Image.new("RGBA", (pw, ph), (0, 0, 0, 160))
    shadow_rot = shadow_img.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True).filter(ImageFilter.GaussianBlur(16))
    shadow_w, shadow_h = shadow_rot.size

    paste_x = (W - shadow_w) // 2
    paste_y = (H - shadow_h) // 2
    base_frame = _base_canvas(bg_image, 0.0, duration)
    static_canvas = Image.fromarray(np.clip(base_frame, 0, 255).astype(np.uint8))
    static_canvas.paste(shadow_rot, (paste_x + 10, paste_y + 14), shadow_rot)

    # Medir titular
    bbox_full = draw_b.textbbox((pw // 2, 175), hl_text, font=f_hl, anchor="mm")
    hl_total_w = bbox_full[2] - bbox_full[0]
    hl_x1 = bbox_full[0] - 6
    hl_y1 = bbox_full[1] - 4
    hl_y2 = bbox_full[3] + 4

    enc = _encoder(out_mp4)
    try:
        for f in range(n_frames):
            t = f / float(FPS)
            p_frame = paper_base.copy()

            # Barrido fluido de marcador fluorescente
            if t > 0.4:
                hl_prog = min(1.0, (t - 0.4) / 0.85)
                cur_w = int(hl_total_w * hl_prog)
                if cur_w > 0:
                    hl_overlay = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
                    d_hl = ImageDraw.Draw(hl_overlay)
                    d_hl.rounded_rectangle([hl_x1, hl_y1, hl_x1 + cur_w + 10, hl_y2], radius=4, fill=(255, 238, 50, 165))
                    p_rgba = p_frame.convert("RGBA")
                    p_frame = Image.alpha_composite(p_rgba, hl_overlay).convert("RGB")

            # Titular impreso nítido encima del marcador
            d_top = ImageDraw.Draw(p_frame)
            d_top.text((pw // 2, 175), hl_text, font=f_hl, fill=(20, 18, 16), anchor="mm")

            # Rotar hoja de periódico
            paper_rot = p_frame.rotate(angle, resample=Image.Resampling.BILINEAR, expand=True)

            frame_canvas = static_canvas.copy()
            frame_canvas.paste(paper_rot, (paste_x, paste_y))

            # Push-in lento y continuo de cámara
            zoom = 1.0 + 0.045 * (t / max(0.1, duration))
            if zoom > 1.002:
                cw, ch = int(W / zoom), int(H / zoom)
                cx, cy = (W - cw) // 2, (H - ch) // 2
                frame_canvas = frame_canvas.crop((cx, cy, cx + cw, cy + ch)).resize((W, H), Image.Resampling.BILINEAR)

            enc.stdin.write(np.array(frame_canvas).tobytes())
    finally:
        enc.stdin.close()
        enc.wait()

    return out_mp4 if out_mp4.exists() and out_mp4.stat().st_size > 5000 else None


def _render_character_card(spec: dict, out_mp4: Path, duration: float = 4.5,
                           bg_image: Path | None = None) -> Path | None:
    """Ficha o dossier de personaje/fundador estilo MagnatesMedia."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    gfx = spec.get("graphic", {}) if isinstance(spec.get("graphic"), dict) else {}
    name = str(gfx.get("name") or spec.get("name") or "").upper().strip()
    if not name or len(name) < 3 or name in ("NONE", "NULL", "PERSON", "CHARACTER", "WILLIAM W. CARGILL"):
        name = str(spec.get("entity") or gfx.get("entity") or spec.get("topic_subject") or "LIDERAZGO CORPORATIVO").upper().strip()
    role = str(gfx.get("role") or spec.get("role") or "PATRIARCA & FUNDADOR").upper().strip()
    sub = str(gfx.get("sub") or spec.get("sub") or spec.get("topic_subject") or "EXPEDIENTE INVESTIGATIVO").upper().strip()
    badge = str(gfx.get("badge") or spec.get("badge") or "DOSSIER #01 · CONFIDENCIAL").upper().strip()
    meta_lines = gfx.get("meta") or spec.get("meta") or [
        f"CORPORACIÓN: {sub}",
        "ESTATUS: ALTO MANDO / CONGLOMERADO PRIVADO",
        "INFORME: EXPEDIENTE CLASIFICADO BAJO INVESTIGACIÓN"
    ]

    portrait_path = gfx.get("portrait") or spec.get("portrait") or bg_image
    portrait_img = None
    if portrait_path and Path(portrait_path).exists():
        try:
            p_raw = Image.open(portrait_path).convert("RGB")
            # Crop to 520x760
            pw_target, ph_target = 520, 760
            w, h = p_raw.size
            aspect = w / float(h)
            target_aspect = pw_target / float(ph_target)
            if aspect > target_aspect:
                new_w = int(h * target_aspect)
                left = (w - new_w) // 2
                crop = p_raw.crop((left, 0, left + new_w, h))
            else:
                new_h = int(w / target_aspect)
                top = (h - new_h) // 2
                crop = p_raw.crop((0, top, w, top + new_h))
            portrait_img = crop.resize((pw_target, ph_target), Image.Resampling.LANCZOS)
        except Exception:
            portrait_img = None

    n_frames = max(12, int(duration * FPS))
    enc = _encoder(out_mp4)

    f_name = _font("Cinzel.ttf" if len(name) < 26 else "Montserrat-Bold.ttf", 50 if len(name) < 22 else 38)
    f_role = _font("Montserrat-Bold.ttf", 28)
    f_sub = _font("Montserrat-Bold.ttf", 24)
    f_badge = _font("Montserrat-Bold.ttf", 18)
    f_card_title = _font("Montserrat-Bold.ttf", 20)
    f_key = _font("Montserrat-Bold.ttf", 24)
    f_val = _font("Montserrat-Bold.ttf", 24)

    try:
        for f in range(n_frames):
            t = f / float(FPS)
            p_in = _ease_out(t / 0.8)
            frame = _base_canvas(bg_image, t, duration)
            img_pil = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).convert("RGBA")
            overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)

            # 1. Marco de Retrato a la izquierda (X: 160..720, Y: 140..940)
            lx0, ly0, lx1, ly1 = 160, 140, 720, 940
            draw.rectangle([lx0, ly0, lx1, ly1], fill=(14, 16, 22, 240), outline=(212, 160, 23, 240), width=2)
            draw.rectangle([lx0 + 8, ly0 + 8, lx1 - 8, ly1 - 8], outline=(140, 105, 18, 180), width=1)
            # Esquineros ornamentales
            for cx, cy in [(lx0, ly0), (lx1, ly0), (lx0, ly1), (lx1, ly1)]:
                dx = 16 if cx == lx0 else -16
                dy = 16 if cy == ly0 else -16
                draw.line([(cx, cy), (cx + dx, cy)], fill=(242, 230, 200, 255), width=2)
                draw.line([(cx, cy), (cx, cy + dy)], fill=(242, 230, 200, 255), width=2)

            # Insertar retrato con zoom push-in sutil
            if portrait_img:
                pz = 1.0 + 0.03 * (t / max(0.1, duration))
                pw_cur = int(520 * pz)
                ph_cur = int(720 * pz)
                p_zoom = portrait_img.resize((pw_cur, ph_cur), Image.Resampling.BILINEAR)
                x_off = (pw_cur - 520) // 2
                y_off = (ph_cur - 720) // 2
                p_crop = p_zoom.crop((x_off, y_off, x_off + 520, y_off + 720)).convert("RGBA")
                overlay.paste(p_crop, (lx0 + 20, ly0 + 20))
            else:
                draw.rectangle([lx0 + 20, ly0 + 20, lx1 - 20, ly1 - 60], fill=(20, 24, 32, 255), outline=(75, 60, 25, 180), width=1)
                for p_gx in range(lx0 + 40, lx1 - 20, 40):
                    draw.line([(p_gx, ly0 + 20), (p_gx, ly1 - 60)], fill=(28, 34, 46, 140), width=1)
                for p_gy in range(ly0 + 40, ly1 - 60, 40):
                    draw.line([(lx0 + 20, p_gy), (lx1 - 20, p_gy)], fill=(28, 34, 46, 140), width=1)
                draw.ellipse([(lx0+lx1)//2 - 60, (ly0+ly1)//2 - 80, (lx0+lx1)//2 + 60, (ly0+ly1)//2 + 40], outline=(212, 160, 23, 140), width=2)
                draw.text(((lx0 + lx1)//2, (ly0 + ly1)//2 - 20), "RETRATO CLASIFICADO\nEXPEDIENTE OFICIAL", font=_font("Cinzel.ttf", 26), fill=(212, 160, 23, 200), anchor="mm", align="center")

            # Placa de archivo al pie del retrato con alto contraste
            draw.rectangle([lx0 + 20, ly1 - 50, lx1 - 20, ly1 - 16], fill=(22, 26, 36, 255), outline=(212, 160, 23, 220), width=1)
            draw.text(((lx0 + lx1)//2, ly1 - 33), "ARCHIVO OFICIAL CERTIFICADO", font=f_badge, fill=(255, 215, 60, 255), anchor="mm")

            # 2. Área de Dossier a la derecha (X: 800..1760)
            rx = 800
            # Pastilla superior de clasificación
            badge_clean = badge.strip("●· ").strip()
            draw.rounded_rectangle([rx, 145, rx + 410, 190], radius=6, fill=(80, 18, 18, 250), outline=(240, 60, 60, 255), width=2)
            draw.ellipse([rx + 20, 163, rx + 28, 171], fill=(255, 80, 80, 255))
            draw.text((rx + 38, 167), badge_clean, font=f_badge, fill=(255, 220, 220, 255), anchor="lm")

            # Nombre monumental
            draw.text((rx, 215), name, font=f_name, fill=(255, 245, 220, 255))

            # Filete dorado horizontal expansivo
            line_w = int(950 * p_in)
            draw.line([(rx, 285), (rx + line_w, 285)], fill=(212, 160, 23, 240), width=2)
            draw.polygon([(rx, 285), (rx + 10, 280), (rx + 20, 285), (rx + 10, 290)], fill=(255, 245, 220, 255))

            # Cargo y Organización en oro y platino de alto brillo
            draw.text((rx, 305), role, font=f_role, fill=(255, 215, 60, 255))
            draw.text((rx, 350), f"CORPORACIÓN: {sub}", font=f_sub, fill=(240, 245, 255, 255))

            # Tarjeta de metadatos forenses de alta visibilidad
            box_y0 = 405
            box_w = 950
            draw.rounded_rectangle([rx, box_y0, rx + box_w, box_y0 + 375], radius=8, fill=(16, 20, 30, 245), outline=(190, 150, 45, 240), width=2)
            # Cabecera de la tarjeta
            draw.rounded_rectangle([rx, box_y0, rx + box_w, box_y0 + 50], radius=8, fill=(28, 34, 48, 255))
            draw.line([(rx, box_y0 + 50), (rx + box_w, box_y0 + 50)], fill=(212, 160, 23, 255), width=2)
            draw.text((rx + 30, box_y0 + 25), "HOJA DE INTELIGENCIA CORPORATIVA", font=f_card_title, fill=(255, 215, 60, 255), anchor="lm")

            curr_my = box_y0 + 74
            for ml in meta_lines[:4]:
                s_line = str(ml).strip()
                # Rombo viñeta dorada
                cx, cy = rx + 36, curr_my + 12
                draw.polygon([(cx, cy - 6), (cx + 6, cy), (cx, cy + 6), (cx - 6, cy)], fill=(255, 215, 60, 255))
                if ":" in s_line:
                    k, v = s_line.split(":", 1)
                    k_str = k.strip() + ":"
                    v_str = v.strip()
                    # Clave en dorado radiante
                    draw.text((rx + 56, curr_my), k_str, font=f_key, fill=(255, 215, 60, 255))
                    kw = f_key.getbbox(k_str)[2] - f_key.getbbox(k_str)[0] + 12
                    # Valor en blanco puro ultra-nítido con ajuste de ancho
                    max_vw = box_w - 76 - kw
                    while v_str and (f_val.getbbox(v_str)[2] - f_val.getbbox(v_str)[0]) > max_vw:
                        v_str = v_str[:-4] + "..." if not v_str.endswith("...") else v_str[:-4] + "..."
                    draw.text((rx + 56 + kw, curr_my), v_str, font=f_val, fill=(255, 255, 255, 255))
                else:
                    max_vw = box_w - 76
                    while s_line and (f_val.getbbox(s_line)[2] - f_val.getbbox(s_line)[0]) > max_vw:
                        s_line = s_line[:-4] + "..." if not s_line.endswith("...") else s_line[:-4] + "..."
                    draw.text((rx + 56, curr_my), s_line, font=f_val, fill=(255, 255, 255, 255))
                curr_my += 56

            # Sello 'EXPEDIENTE CLASIFICADO' en rojo carmesí brillante
            stamp_w, stamp_h = 260, 48
            stamp_x = rx + box_w - stamp_w - 25
            stamp_y = box_y0 + 310
            draw.rounded_rectangle([stamp_x, stamp_y, stamp_x + stamp_w, stamp_y + stamp_h], radius=4, fill=(65, 15, 15, 240), outline=(240, 50, 50, 255), width=2)
            draw.text((stamp_x + stamp_w // 2, stamp_y + stamp_h // 2), "EXPEDIENTE CLASIFICADO", font=f_badge, fill=(255, 100, 100, 255), anchor="mm")

            final_img = Image.alpha_composite(img_pil, overlay).convert("RGB")
            enc.stdin.write(np.array(final_img).tobytes())
    finally:
        enc.stdin.close()
        enc.wait()

    return out_mp4 if out_mp4.exists() and out_mp4.stat().st_size > 5000 else None


def _render_callout(spec: dict, out_mp4: Path, duration: float = 4.5,
                    bg_image: Path | None = None) -> Path | None:
    """Destacado cinético de frase explosiva con subrayado de marcador dorado estilo MagnatesMedia."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    gfx = spec.get("graphic", {}) if isinstance(spec.get("graphic"), dict) else {}
    text = str(gfx.get("text") or spec.get("callout_text") or spec.get("text") or "").upper().strip()
    highlight = str(gfx.get("highlight") or spec.get("highlight_words") or "").upper().strip()
    sub = str(gfx.get("sub") or spec.get("sub") or "EXPEDIENTE INVESTIGATIVO · REVELACIÓN DOCUMENTAL").upper().strip()
    entity = str(spec.get("entity") or gfx.get("entity") or spec.get("topic_subject") or "EL MONOPOLIO").upper().strip()

    cleaned_callout = text.strip(' "\'“”«»`').strip()
    if not cleaned_callout or len(cleaned_callout) < 4 or cleaned_callout.lower() in ("none", "null", '""'):
        try:
            from modules.topic_profiler import get_or_create_topic_profile
            profile = get_or_create_topic_profile(entity)
            if profile and profile.quotes:
                text = profile.quotes[0].upper()
            else:
                text = f"EL PODER REAL DE {entity} DECIDE LAS REGLAS DEL MERCADO GLOBAL"
        except Exception:
            text = f"EL PODER REAL DE {entity} DECIDE LAS REGLAS DEL MERCADO GLOBAL"
    else:
        text = cleaned_callout
    if not highlight:
        # Extraer las palabras intermedias más potentes
        words = text.split()
        if len(words) > 3:
            highlight = " ".join(words[1:min(6, len(words))])
        else:
            highlight = text

    # Límite de palabras estricto anti-diapositiva
    words_c = text.split()
    if len(words_c) > 12:
        text = " ".join(words_c[:12])

    lines = textwrap.wrap(text, width=28)
    n_frames = max(12, int(duration * FPS))
    enc = _encoder(out_mp4)

    f_quotes = _font("Cinzel.ttf", 100)
    f_text = _font("Montserrat.ttf", 40 if len(lines) <= 2 else 32)
    f_sub = _font("Montserrat.ttf", 18)

    try:
        for f in range(n_frames):
            t = f / float(FPS)
            frame = _base_canvas(bg_image, t, duration)
            img_pil = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).convert("RGBA")
            overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)

            # Tarjeta de lectura central con márgenes seguros (>22% X, >20% Y: 1120 x 580 px)
            cw, ch = 1120, 560
            cx0, cy0 = (W - cw) // 2, (H - ch) // 2
            draw.rounded_rectangle([cx0, cy0, cx0 + cw, cy0 + ch], radius=8, fill=(12, 14, 18, 235), outline=(65, 52, 22, 190), width=2)
            draw.rounded_rectangle([cx0 + 10, cy0 + 10, cx0 + cw - 10, cy0 + ch - 10], radius=6, outline=(140, 105, 18, 90), width=1)

            # Comillas gigantes doradas
            draw.text((cx0 + 80, cy0 + 30), "“", font=f_quotes, fill=(212, 160, 23, 120))

            # Posición de líneas
            line_h = 64 if len(lines) <= 3 else 52
            total_text_h = len(lines) * line_h
            start_y = cy0 + (ch - total_text_h) // 2 - 20

            # Barrido del marcador fluorescente dorado (a partir de t = 0.35s)
            hl_prog = min(1.0, max(0.0, (t - 0.35) / 0.85)) if t > 0.35 else 0.0

            curr_y = start_y
            for line_idx, line in enumerate(lines):
                # Medir línea
                bbox = draw.textbbox((W // 2, curr_y), line, font=f_text, anchor="mm")
                lw = bbox[2] - bbox[0]
                lx1, ly1, lx2, ly2 = bbox[0] - 12, bbox[1] - 4, bbox[2] + 12, bbox[3] + 4

                # Si esta línea contiene la frase de destaque y el marcador está activo
                if hl_prog > 0 and any(w in line for w in highlight.split() if len(w) > 3):
                    cur_hl_w = int((lx2 - lx1) * hl_prog)
                    draw.rounded_rectangle([lx1, ly1, lx1 + cur_hl_w, ly2], radius=4, fill=(240, 185, 25, 140))

                # Texto impreso en marfil nítido
                draw.text((W // 2, curr_y), line, font=f_text, fill=(242, 230, 200, 255), anchor="mm")
                curr_y += line_h

            # Línea inferior y subtítulo
            div_y = cy0 + ch - 80
            draw.line([(cx0 + 160, div_y), (cx0 + cw - 160, div_y)], fill=(120, 95, 20, 160), width=1)
            draw.text((W // 2, div_y + 36), f"· {sub} ·", font=f_sub, fill=(212, 160, 23, 230), anchor="mm")

            final_img = Image.alpha_composite(img_pil, overlay).convert("RGB")
            # Push-in lento
            zoom = 1.0 + 0.03 * (t / max(0.1, duration))
            if zoom > 1.002:
                cw_z, ch_z = int(W / zoom), int(H / zoom)
                cx_z, cy_z = (W - cw_z) // 2, (H - ch_z) // 2
                final_img = final_img.crop((cx_z, cy_z, cx_z + cw_z, cy_z + ch_z)).resize((W, H), Image.Resampling.BILINEAR)

            enc.stdin.write(np.array(final_img).tobytes())
    finally:
        enc.stdin.close()
        enc.wait()

    return out_mp4 if out_mp4.exists() and out_mp4.stat().st_size > 5000 else None


def _render_network_tree(spec: dict, out_mp4: Path, duration: float = 4.5,
                         bg_image: Path | None = None) -> Path | None:
    """Árbol jerárquico de monopolio / cartel corporativo estilo MagnatesMedia."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    gfx = spec.get("graphic", {}) if isinstance(spec.get("graphic"), dict) else {}
    entity = str(gfx.get("entity") or spec.get("entity") or spec.get("topic_subject") or "HOLDING MATRIZ").upper().strip()
    sub = str(gfx.get("sub") or spec.get("sub") or "ARQUITECTURA DE DOMINIO Y CONTROL PRIVADO").upper().strip()
    nodes = gfx.get("nodes") or spec.get("nodes")
    if not nodes or not isinstance(nodes, list):
        nodes = [
            {"title": "CONGLOMERADO CENTRAL", "desc": "Control patrimonial sin rendición de cuentas pública ni supervisión.", "stat": "88% PRIVADO"},
            {"title": "INFRAESTRUCTURA CLAVE", "desc": "Dominio estratégico de rutas críticas y terminales logísticas.", "stat": "CONTROL TOTAL"},
            {"title": "RED DE INFLUENCIA", "desc": "Pactos de fijación de tarifas y blindaje ante nuevos competidores.", "stat": "HEGEMONÍA"}
        ]

    n_frames = max(12, int(duration * FPS))
    enc = _encoder(out_mp4)

    f_root = _font("BebasNeue.ttf", 46)
    f_sub = _font("Montserrat.ttf", 15)
    f_node_t = _font("BebasNeue.ttf", 36)
    f_node_d = _font("Montserrat.ttf", 17)
    f_badge = _font("Montserrat.ttf", 14)

    try:
        for f in range(n_frames):
            t = f / float(FPS)
            frame = _base_canvas(bg_image, t, duration)
            img_pil = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).convert("RGBA")
            overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)

            # 1. Nodo Raíz Central (Y: 125..240, margen de seguridad superior)
            ent_bbox = draw.textbbox((0, 0), entity, font=f_root)
            ent_w = ent_bbox[2] - ent_bbox[0]
            rw = max(780, min(W - 180, ent_w + 140))
            rh = 115
            rx0, ry0 = (W - rw) // 2, 125
            draw.rounded_rectangle([rx0, ry0, rx0 + rw, ry0 + rh], radius=6, fill=(16, 19, 26, 240), outline=(212, 160, 23, 230), width=2)
            draw.text((W // 2, ry0 + 38), entity, font=f_root, fill=(242, 230, 200, 255), anchor="mm")
            draw.text((W // 2, ry0 + 78), f"· {sub} ·", font=f_sub, fill=(212, 160, 23, 220), anchor="mm")

            # Conexión descendente
            junction_y = 290
            draw.line([(W // 2, ry0 + rh), (W // 2, junction_y)], fill=(212, 160, 23, 200), width=3)

            # 2. Ramificaciones a los 3 nodos hijos
            child_xs = [360, W // 2, W - 360]
            child_w, child_h = 500, 480
            child_y0 = 360

            # Línea horizontal colectora
            draw.line([(child_xs[0], junction_y), (child_xs[-1], junction_y)], fill=(180, 135, 20, 180), width=2)
            for cx in child_xs:
                draw.line([(cx, junction_y), (cx, child_y0)], fill=(180, 135, 20, 180), width=2)
                # Pulso de luz viajero
                pulse_y = junction_y + int((child_y0 - junction_y) * ((t * 1.5) % 1.0))
                draw.ellipse([cx - 4, pulse_y - 4, cx + 4, pulse_y + 4], fill=(255, 235, 120, 255))

            # 3. Dibujar cada Nodo Hijo
            for idx, (cx, node) in enumerate(zip(child_xs, nodes[:3])):
                # Entrada escalonada
                reveal_t = 0.2 + idx * 0.25
                p_child = _ease_out((t - reveal_t) / 0.6) if t > reveal_t else 0.0
                if p_child <= 0.0:
                    continue

                nx0, nx1 = cx - child_w // 2, cx + child_w // 2
                ny0 = int(child_y0 + 20 * (1 - p_child))
                ny1 = ny0 + child_h

                alpha = int(p_child * 240)
                draw.rounded_rectangle([nx0, ny0, nx1, ny1], radius=8, fill=(13, 15, 21, alpha), outline=(180, 135, 20, int(p_child * 200)), width=2)
                draw.rounded_rectangle([nx0 + 6, ny0 + 6, nx1 - 6, ny1 - 6], radius=6, outline=(55, 45, 20, int(p_child * 140)), width=1)

                # Insignia de índice
                draw.rectangle([nx0 + 25, ny0 + 24, nx0 + 130, ny0 + 56], fill=(26, 22, 16, alpha), outline=(212, 160, 23, alpha), width=1)
                draw.text((nx0 + 77, ny0 + 40), f"RAMA 0{idx+1}", font=f_badge, fill=(212, 160, 23, alpha), anchor="mm")

                # Título
                draw.text((nx0 + 25, ny0 + 85), str(node.get("title", "")).upper(), font=f_node_t, fill=(242, 230, 200, alpha))
                draw.line([(nx0 + 25, ny0 + 130), (nx1 - 25, ny0 + 130)], fill=(75, 60, 25, alpha), width=1)

                # Descripción
                desc_lines = textwrap.wrap(str(node.get("desc", "")), width=34)
                cy_cur = ny0 + 155
                for dl in desc_lines[:6]:
                    draw.text((nx0 + 25, cy_cur), dl, font=f_node_d, fill=(185, 185, 195, alpha))
                    cy_cur += 28

                # Insignia de métrica al pie
                stat_val = str(node.get("stat", "CONTROL TOTAL")).upper()
                draw.rounded_rectangle([nx0 + 25, ny1 - 65, nx1 - 25, ny1 - 20], radius=4, fill=(35, 26, 12, alpha), outline=(212, 160, 23, alpha), width=1)
                draw.text((cx, ny1 - 42), f"· {stat_val} ·", font=f_badge, fill=(240, 215, 110, alpha), anchor="mm")

            final_img = Image.alpha_composite(img_pil, overlay).convert("RGB")
            enc.stdin.write(np.array(final_img).tobytes())
    finally:
        enc.stdin.close()
        enc.wait()

    return out_mp4 if out_mp4.exists() and out_mp4.stat().st_size > 5000 else None


def _render_money_counter(spec: dict, out_mp4: Path, duration: float = 4.5,
                          bg_image: Path | None = None) -> Path | None:
    """Odómetro financiero / contador de riqueza estilo MagnatesMedia."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    gfx = spec.get("graphic", {}) if isinstance(spec.get("graphic"), dict) else {}
    raw_val = gfx.get("value") or spec.get("value")
    if raw_val is None or raw_val == "":
        raw_val = 177
    display_val = str(gfx.get("display_val") or spec.get("display_val") or "").upper()
    label = str(gfx.get("label") or spec.get("label") or "INGRESOS PRIVADOS ANUALES").upper().strip()
    sub = str(gfx.get("sub") or spec.get("sub") or "SUPERIOR AL PIB DE MÁS DE 100 NACIONES COMBINADAS").upper().strip()
    daily = str(gfx.get("daily") or spec.get("daily") or "+$485 MILLONES AL DÍA").upper().strip()

    n_frames = max(12, int(duration * FPS))
    enc = _encoder(out_mp4)

    f_label = _font("Montserrat.ttf", 26)
    f_num = _font("BebasNeue.ttf", 150)
    f_sub = _font("Montserrat.ttf", 22)
    f_badge = _font("Montserrat.ttf", 18)

    try:
        for f in range(n_frames):
            t = f / float(FPS)
            p_cnt = _ease_out(t / 1.3)
            frame = _base_canvas(bg_image, t, duration)
            img_pil = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).convert("RGBA")
            overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)

            # Etiqueta superior
            draw.text((W // 2, 280), f"· {label} ·", font=f_label, fill=(212, 160, 23, 230), anchor="mm")

            # Conteo numérico
            if display_val and "BILLON" in display_val:
                try:
                    num_part = int(re.search(r'\d+', display_val).group())
                    cur_num = int(num_part * p_cnt)
                    val_str = f"${cur_num} BILLONES"
                except Exception:
                    val_str = display_val if p_cnt > 0.8 else f"${int(177 * p_cnt)} BILLONES"
            elif isinstance(raw_val, (int, float)) and raw_val > 1000:
                cur_num = int(raw_val * p_cnt)
                val_str = f"$ {cur_num:,}".replace(",", ".")
            else:
                val_str = f"${int(float(raw_val) * p_cnt)}B"

            # Efecto glow en el número
            y_num = 450
            for off in [(-3, -3), (3, 3), (-3, 3), (3, -3)]:
                draw.text((W // 2 + off[0], y_num + off[1]), val_str, font=f_num, fill=(0, 0, 0, 200), anchor="mm")
            draw.text((W // 2, y_num), val_str, font=f_num, fill=(245, 235, 195, 255), anchor="mm")

            # Filete horizontal con diamante central
            div_y = 570
            line_w = int(780 * min(1.0, t / 0.9))
            draw.line([(W // 2 - line_w // 2, div_y), (W // 2 + line_w // 2, div_y)], fill=(212, 160, 23, 220), width=2)
            draw.polygon([(W // 2, div_y - 6), (W // 2 + 8, div_y), (W // 2, div_y + 6), (W // 2 - 8, div_y)], fill=(242, 230, 200, 255))

            # Insignia de acumulación diaria (verde esmeralda / dorado)
            if daily:
                draw.rounded_rectangle([W // 2 - 220, 620, W // 2 + 220, 672], radius=6, fill=(16, 32, 22, 220), outline=(46, 175, 95, 220), width=1)
                # Punto verde pulsante
                pulse = int(5 + 3 * math.sin(t * 8.0))
                draw.ellipse([W // 2 - 180 - pulse, 646 - pulse, W // 2 - 180 + pulse, 646 + pulse], fill=(52, 211, 153, 240))
                draw.text((W // 2 + 10, 646), daily, font=f_badge, fill=(52, 211, 153, 240), anchor="mm")

            # Subtítulo explicativo
            draw.text((W // 2, 730), sub, font=f_sub, fill=(225, 230, 240, 255), anchor="mm")

            final_img = Image.alpha_composite(img_pil, overlay).convert("RGB")
            enc.stdin.write(np.array(final_img).tobytes())
    finally:
        enc.stdin.close()
        enc.wait()

    return out_mp4 if out_mp4.exists() and out_mp4.stat().st_size > 5000 else None


def _render_compare_card(spec: dict, out_mp4: Path, duration: float = 4.5,
                         bg_image: Path | None = None) -> Path | None:
    """Comparativa de mercado o versus financiero estilo MagnatesMedia."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    gfx = spec.get("graphic", {}) if isinstance(spec.get("graphic"), dict) else {}
    title = str(gfx.get("title") or spec.get("title") or "COMPARATIVA DE PODER FINANCIERO").upper().strip()
    label_a = str(gfx.get("label_a") or spec.get("label_a") or "MONOPOLIO").upper().strip()
    val_a = str(gfx.get("val_a") or spec.get("val_a") or "90%").upper().strip()
    pct_a = float(gfx.get("pct_a", 0.90))
    label_b = str(gfx.get("label_b") or spec.get("label_b") or "COMPETIDORES").upper().strip()
    val_b = str(gfx.get("val_b") or spec.get("val_b") or "10%").upper().strip()
    pct_b = float(gfx.get("pct_b", 0.35))
    sub = str(gfx.get("sub") or spec.get("sub") or "DOMINIO ABSOLUTO DEL MERCADO").upper().strip()

    n_frames = max(12, int(duration * FPS))
    enc = _encoder(out_mp4)

    f_title = _font("Montserrat.ttf", 28)
    f_label = _font("BebasNeue.ttf", 44)
    f_val = _font("BebasNeue.ttf", 46)
    f_sub = _font("Montserrat.ttf", 20)
    f_vs = _font("BebasNeue.ttf", 36)

    try:
        for f in range(n_frames):
            t = f / float(FPS)
            p_bar = _ease_out(t / 1.0)
            frame = _base_canvas(bg_image, t, duration)
            img_pil = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).convert("RGBA")
            overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)

            # Tarjeta de fondo
            cw, ch = 1460, 680
            cx0, cy0 = (W - cw) // 2, (H - ch) // 2
            draw.rounded_rectangle([cx0, cy0, cx0 + cw, cy0 + ch], radius=8, fill=(12, 14, 20, 235), outline=(65, 52, 22, 190), width=2)
            draw.text((W // 2, cy0 + 55), f"· {title} ·", font=f_title, fill=(212, 160, 23, 230), anchor="mm")

            max_bar_w = 980
            bx0 = cx0 + 80

            # Barra A (Monopolio / Dorado)
            by_a = cy0 + 130
            draw.text((bx0, by_a), label_a, font=f_label, fill=(242, 230, 200, 255))
            cur_wa = int(max_bar_w * pct_a * p_bar)
            draw.rounded_rectangle([bx0, by_a + 50, bx0 + max_bar_w, by_a + 95], radius=4, fill=(24, 26, 34, 220))
            if cur_wa > 0:
                draw.rounded_rectangle([bx0, by_a + 50, bx0 + cur_wa, by_a + 95], radius=4, fill=(212, 160, 23, 255))
            draw.text((bx0 + cur_wa + 25, by_a + 72), val_a, font=f_val, fill=(212, 160, 23, 255), anchor="lm")

            # Insignia Central VS
            vs_y = cy0 + 330
            draw.line([(bx0, vs_y), (cx0 + cw - 80, vs_y)], fill=(45, 48, 60, 160), width=1)
            draw.ellipse([W // 2 - 36, vs_y - 36, W // 2 + 36, vs_y + 36], fill=(22, 20, 16, 255), outline=(212, 160, 23, 230), width=2)
            draw.text((W // 2, vs_y), "VS", font=f_vs, fill=(212, 160, 23, 255), anchor="mm")

            # Barra B (Competencia / Acero)
            by_b = cy0 + 390
            draw.text((bx0, by_b), label_b, font=f_label, fill=(155, 160, 172, 240))
            cur_wb = int(max_bar_w * pct_b * p_bar)
            draw.rounded_rectangle([bx0, by_b + 50, bx0 + max_bar_w, by_b + 95], radius=4, fill=(24, 26, 34, 220))
            if cur_wb > 0:
                draw.rounded_rectangle([bx0, by_b + 50, bx0 + cur_wb, by_b + 95], radius=4, fill=(75, 82, 95, 255))
            draw.text((bx0 + cur_wb + 25, by_b + 72), val_b, font=f_val, fill=(160, 165, 175, 240), anchor="lm")

            # Veredicto al pie
            draw.rounded_rectangle([cx0 + 160, cy0 + ch - 80, cx0 + cw - 160, cy0 + ch - 30], radius=4, fill=(32, 24, 12, 220), outline=(212, 160, 23, 200), width=1)
            draw.text((W // 2, cy0 + ch - 55), sub, font=f_sub, fill=(240, 220, 130, 240), anchor="mm")

            final_img = Image.alpha_composite(img_pil, overlay).convert("RGB")
            enc.stdin.write(np.array(final_img).tobytes())
    finally:
        enc.stdin.close()
        enc.wait()

    return out_mp4 if out_mp4.exists() and out_mp4.stat().st_size > 5000 else None


def _resolve_editorial_quote(spec: dict) -> tuple[str, str, str]:
    """Resuelve o auto-extrae una cita editorial contundente e impactante.
    Evita tajantemente cadenas vacías, comillas vacías '' o textos triviales.
    """
    gfx = spec.get("graphic", {}) if isinstance(spec.get("graphic"), dict) else {}
    raw_text = str(gfx.get("text") or gfx.get("quote") or spec.get("quote_text") or spec.get("text") or "").strip()
    raw_author = str(gfx.get("author") or spec.get("author") or "").strip()
    raw_sub = str(gfx.get("sub") or spec.get("sub") or "").strip()

    # Extraer metadatos de contexto
    entity = str(spec.get("entity") or gfx.get("entity") or spec.get("topic_subject") or "").strip()
    context = str(spec.get("desc") or spec.get("headline") or gfx.get("context") or "").strip()
    if isinstance(spec.get("scene_obj"), dict):
        sc_narration = str(spec["scene_obj"].get("narration_es", "")).strip()
        if sc_narration:
            context = f"{context} {sc_narration}".strip()

    # Limpiar comillas iniciales y finales
    cleaned = raw_text.strip(' "\'“”«»`').strip()

    # Validar si el texto actual es una cita real válida
    is_valid = (
        len(cleaned) >= 8 and
        cleaned.lower() not in ("none", "null", "undefined", "expediente", "informe", "quote", "cita", "test", "expediente investigativo")
    )

    quote_text = cleaned
    if not is_valid:
        # Intentar extraer una frase potente del contexto o narración
        extracted = None
        if context:
            sentences = re.split(r'[.!?]\s+', context)
            for s in sentences:
                s_clean = s.strip(' "\'“”«»').strip()
                if 25 <= len(s_clean) <= 90 and any(w in s_clean.lower() for w in ("monopolio", "control", "poder", "mundo", "puerto", "grano", "precio", "secreto", "cártel", "cadena", "mercado")):
                    extracted = s_clean.upper()
                    break

        if extracted:
            quote_text = extracted
        else:
            # 1. Intentar obtener cita lapidaria desde TopicProfile dinámico
            resolved_quote = None
            try:
                from modules.topic_profiler import get_or_create_topic_profile
                work_dir = spec.get("work_dir")
                profile = get_or_create_topic_profile(entity, work_dir=Path(work_dir) if work_dir else None)
                if profile and profile.quotes:
                    resolved_quote = profile.quotes[0].upper()
            except Exception:
                pass

            if resolved_quote:
                quote_text = resolved_quote
            elif entity:
                quote_text = f"EL VERDADERO PODER DE {entity.upper()} NO COMPITE: BORRA LA COMPETENCIA."
            else:
                quote_text = "QUIEN CONTROLA LA INFRAESTRUCTURA INVISIBLE, CONTROLA LA ECONOMÍA MUNDIAL."

    # Resolver Autor y Subtítulo con autoridad documental
    author = raw_author
    if not author or author.upper() in ("INFORME CONFIDENCIAL", "NONE", "NULL", ""):
        if entity:
            author = f"EXPEDIENTE CLASIFICADO · {entity.upper()}"
        else:
            author = "INFORME CONFIDENCIAL DE INVESTIGACIÓN"
    else:
        author = author.upper()

    sub = raw_sub
    if not sub or sub.upper() in ("ARCHIVO HISTÓRICO", "NONE", "NULL", ""):
        sub = "ARCHIVO CONFIDENCIAL · MONOPOLIO CERO"
    else:
        sub = sub.upper()

    return quote_text.upper(), author, sub


def _render_quote_card(spec: dict, out_mp4: Path, duration: float = 4.5,
                       bg_image: Path | None = None) -> Path | None:
    """Tarjeta de cita textual de investigación estilo MagnatesMedia."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    text, author, sub = _resolve_editorial_quote(spec)

    clean_text = text.strip(' "\'“”«»')
    quote_display = f'"{clean_text}"'

    if len(clean_text) <= 55:
        wrap_w = 32
        font_size = 40
        line_h = 58
    elif len(clean_text) <= 90:
        wrap_w = 38
        font_size = 34
        line_h = 50
    else:
        wrap_w = 44
        font_size = 30
        line_h = 44

    lines = textwrap.wrap(quote_display, width=wrap_w)
    n_frames = max(12, int(duration * FPS))
    enc = _encoder(out_mp4)

    f_quotes = _font("Cinzel.ttf", 120)
    f_text = _font("Cinzel.ttf" if len(lines) <= 3 else "Montserrat.ttf", font_size)
    f_author = _font("Montserrat.ttf", 22)
    f_sub = _font("Montserrat.ttf", 16)
    f_badge = _font("Montserrat.ttf", 13)

    try:
        for f in range(n_frames):
            t = f / float(FPS)
            p_in = _ease_out(t / 0.8)
            frame = _base_canvas(bg_image, t, duration)
            img_pil = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).convert("RGBA")
            overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)

            # Tarjeta de lectura oscura con filete dorado
            cw, ch = 1480, 640
            cx0, cy0 = (W - cw) // 2, (H - ch) // 2
            draw.rounded_rectangle([cx0, cy0, cx0 + cw, cy0 + ch], radius=8, fill=(13, 16, 22, 235), outline=(180, 140, 30, 200), width=2)
            draw.rounded_rectangle([cx0 + 8, cy0 + 8, cx0 + cw - 8, cy0 + ch - 8], radius=6, outline=(140, 105, 18, 90), width=1)

            # Esquineros ornamentales
            for cx, cy in [(cx0, cy0), (cx0 + cw, cy0), (cx0, cy0 + ch), (cx0 + cw, cy0 + ch)]:
                dx = 16 if cx == cx0 else -16
                dy = 16 if cy == cy0 else -16
                draw.line([(cx, cy), (cx + dx, cy)], fill=(242, 230, 200, 240), width=2)
                draw.line([(cx, cy), (cx, cy + dy)], fill=(242, 230, 200, 240), width=2)

            # Pastilla superior de clasificación
            badge_w = 300
            draw.rounded_rectangle([W // 2 - badge_w // 2, cy0 + 20, W // 2 + badge_w // 2, cy0 + 52], radius=4, fill=(28, 22, 14, 220), outline=(212, 160, 23, 180), width=1)
            draw.ellipse([W // 2 - badge_w // 2 + 16, cy0 + 36 - 3, W // 2 - badge_w // 2 + 22, cy0 + 36 + 3], fill=(212, 160, 23, 240))
            draw.text((W // 2, cy0 + 36), "TESTIMONIO / DECLARACIÓN", font=f_badge, fill=(212, 160, 23, 240), anchor="mm")
            draw.ellipse([W // 2 + badge_w // 2 - 22, cy0 + 36 - 3, W // 2 + badge_w // 2 - 16, cy0 + 36 + 3], fill=(212, 160, 23, 240))

            # Comillas gigantes doradas flotantes en la esquina superior izquierda
            draw.text((cx0 + 90, cy0 + 65), "“", font=f_quotes, fill=(212, 160, 23, 130), anchor="mm")

            total_h = len(lines) * line_h
            start_y = cy0 + 175 + max(0, (ch - 300 - total_h) // 2)
            curr_y = start_y
            for line in lines[:5]:
                # Sombra suave
                draw.text((W // 2 + 1, curr_y + 1), line, font=f_text, fill=(0, 0, 0, 180), anchor="mm")
                draw.text((W // 2, curr_y), line, font=f_text, fill=(245, 238, 220, 255), anchor="mm")
                curr_y += line_h

            # Línea divisoria y Autor
            div_y = cy0 + ch - 105
            line_w = int((cw - 400) * p_in)
            draw.line([(W // 2 - line_w // 2, div_y), (W // 2 + line_w // 2, div_y)], fill=(160, 125, 25, 180), width=1)
            draw.polygon([(W // 2, div_y - 4), (W // 2 + 6, div_y), (W // 2, div_y + 4), (W // 2 - 6, div_y)], fill=(212, 160, 23, 240))

            draw.text((W // 2, div_y + 32), author, font=f_author, fill=(245, 200, 65, 255), anchor="mm")
            draw.text((W // 2, div_y + 64), sub, font=f_sub, fill=(200, 205, 215, 240), anchor="mm")

            final_img = Image.alpha_composite(img_pil, overlay).convert("RGB")
            enc.stdin.write(np.array(final_img).tobytes())
    finally:
        enc.stdin.close()
        enc.wait()

    return out_mp4 if out_mp4.exists() and out_mp4.stat().st_size > 5000 else None


def _resolve_timeline_date(spec: dict) -> tuple[str, str, str]:
    """Resuelve un hito cronológico real auténtico.
    Evita tajantemente 'EXPEDIENTE HISTÓRICO' o textos no cronológicos.
    Retorna: (year_str, milestone_title, subtitle)
    """
    gfx = spec.get("graphic", {}) if isinstance(spec.get("graphic"), dict) else {}
    raw_text = str(gfx.get("text") or spec.get("overlay_text") or spec.get("text") or "").strip()
    raw_sub = str(gfx.get("sub") or spec.get("sub") or "").strip()

    entity = str(spec.get("entity") or gfx.get("entity") or spec.get("topic_subject") or "").strip()
    context = str(spec.get("desc") or spec.get("headline") or gfx.get("context") or "").strip()
    if isinstance(spec.get("scene_obj"), dict):
        sc_narration = str(spec["scene_obj"].get("narration_es", "")).strip()
        if sc_narration:
            context = f"{context} {sc_narration}".strip()

    m_year = re.search(r'\b(1[789]\d{2}|20\d{2})\b', raw_text)
    is_non_date = any(w in raw_text.upper() for w in ("EXPEDIENTE", "HISTÓRICO", "HISTORICO", "INVESTIGATIVO", "REGISTRO", "INFORME"))

    if m_year and not is_non_date:
        year_str = m_year.group(1)
        rem = raw_text.replace(year_str, "").strip(' ·-:,').strip()
        milestone = rem.upper() if len(rem) >= 3 else (raw_sub.upper() if raw_sub else "HITO HISTÓRICO FUNDACIONAL")
        sub_title = raw_sub.upper() if (raw_sub and raw_sub.upper() != milestone) else (f"EXPEDIENTE CRONOLÓGICO: {entity.upper()}" if entity else "REGISTRO DOCUMENTAL")
        return year_str, milestone, sub_title

    m_ctx_years = re.findall(r'\b(1[789]\d{2}|20\d{2})\b', context)
    if m_ctx_years:
        found_year = m_ctx_years[0]
        milestone_title = "PUNTO DE INFLEXIÓN HISTÓRICO"
        for s in re.split(r'[.!?]\s+', context):
            if found_year in s:
                clean_s = re.sub(r'\b(1[789]\d{2}|20\d{2})\b', '', s).strip(' ,-:;()').strip()
                words = [w for w in clean_s.split() if len(w) > 3 and w.lower() not in ("cuando", "entonces", "durante", "después", "desde")]
                if words:
                    milestone_title = " · ".join(words[:4]).upper()
                break
        sub_title = f"EXPEDIENTE: {entity.upper()}" if entity else "ARCHIVO CRONOLÓGICO"
        return found_year, milestone_title, sub_title

    entity_lower = entity.lower()
    context_lower = context.lower()
    scene_id = spec.get("scene_id") or (spec.get("scene_obj", {}).get("id") if isinstance(spec.get("scene_obj"), dict) else 1) or 1
    idx = (int(scene_id) - 1)

    catalog = []
    try:
        from modules.topic_profiler import get_or_create_topic_profile
        work_dir = spec.get("work_dir")
        profile = get_or_create_topic_profile(entity, work_dir=Path(work_dir) if work_dir else None)
        if profile and profile.timeline_milestones:
            for m in profile.timeline_milestones:
                y = str(m.get("year", "1990"))
                t = str(m.get("title", f"EXPEDIENTE {y}")).upper()
                d = str(m.get("desc", f"OPERACIONES DE {entity.upper()}")).upper()
                catalog.append((y, t, d))
    except Exception:
        pass

    if not catalog:
        # Fallback universal si no hay perfil
        catalog = [
            ("1985", "ORIGEN DEL MONOPOLIO", f"INICIO DE OPERACIONES Y EXPANSIÓN DE {entity.upper()}"),
            ("2000", "CONSOLIDACIÓN DE PODER", f"CONTROL DEL MERCADO Y BARRERAS DE ENTRADA"),
            ("2015", "CÉNIT HEGEMÓNICO", f"DOMINIO GLOBAL DE LA INDUSTRIA"),
            ("2024", "EXPEDIENTE ABIERTO", f"LITIGIOS Y AUDITORÍA DE MONOPOLIO")
        ]

    entry = catalog[idx % len(catalog)]
    return entry[0], entry[1], entry[2]


def _render_timeline_date(spec: dict, out_mp4: Path, duration: float = 4.5,
                          bg_image: Path | None = None) -> Path | None:
    """Hito cronológico con línea temporal animada."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    year_str, milestone, sub = _resolve_timeline_date(spec)

    n_frames = max(12, int(duration * FPS))
    enc = _encoder(out_mp4)

    f_badge = _font("Montserrat.ttf", 16)
    f_year = _font("BebasNeue.ttf", 160)
    f_milestone = _font("Cinzel.ttf" if len(milestone) <= 28 else "Montserrat.ttf", 44 if len(milestone) <= 28 else 36)
    f_sub = _font("Montserrat.ttf", 22)
    f_footer = _font("Montserrat.ttf", 14)

    try:
        for f in range(n_frames):
            t = f / float(FPS)
            p_in = _ease_out(t / 0.8)
            frame = _base_canvas(bg_image, t, duration)
            img_pil = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).convert("RGBA")
            overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)

            # Tarjeta de fondo sutil
            card_w, card_h = 1440, 560
            cx0, cy0 = (W - card_w) // 2, (H - card_h) // 2
            draw.rounded_rectangle([cx0, cy0, cx0 + card_w, cy0 + card_h], radius=8, fill=(12, 15, 20, 220), outline=(65, 52, 22, 180), width=1)
            draw.rounded_rectangle([cx0 + 8, cy0 + 8, cx0 + card_w - 8, cy0 + card_h - 8], radius=6, outline=(140, 105, 18, 70), width=1)

            # Insignia superior
            badge_w = 340
            draw.rounded_rectangle([W // 2 - badge_w // 2, cy0 + 35, W // 2 + badge_w // 2, cy0 + 73], radius=4, fill=(35, 26, 12, 220), outline=(212, 160, 23, 200), width=1)
            draw.ellipse([W // 2 - badge_w // 2 + 18, cy0 + 54 - 3, W // 2 - badge_w // 2 + 24, cy0 + 54 + 3], fill=(212, 160, 23, 240))
            draw.text((W // 2, cy0 + 54), "REGISTRO CRONOLÓGICO · HITO", font=f_badge, fill=(212, 160, 23, 240), anchor="mm")
            draw.ellipse([W // 2 + badge_w // 2 - 24, cy0 + 54 - 3, W // 2 + badge_w // 2 - 18, cy0 + 54 + 3], fill=(212, 160, 23, 240))

            # Año monumental gigante
            y_year = cy0 + 175
            for off in [(-2, -2), (2, 2), (-2, 2), (2, -2)]:
                draw.text((W // 2 + off[0], y_year + off[1]), year_str, font=f_year, fill=(0, 0, 0, 220), anchor="mm")
            draw.text((W // 2, y_year), year_str, font=f_year, fill=(248, 240, 210, 255), anchor="mm")

            # Título del hito histórico
            y_ms = cy0 + 295
            draw.text((W // 2, y_ms), milestone, font=f_milestone, fill=(235, 185, 50, 255), anchor="mm")

            # Barra temporal animada
            line_len = int(820 * p_in)
            ly = cy0 + 365
            draw.line([(W // 2 - line_len // 2, ly), (W // 2 + line_len // 2, ly)], fill=(212, 160, 23, 240), width=3)
            # Nodo central brillante
            pulse = int(2 * math.sin(t * 6.0))
            draw.ellipse([W // 2 - 7 - pulse, ly - 7 - pulse, W // 2 + 7 + pulse, ly + 7 + pulse], fill=(245, 235, 200, 255))
            draw.ellipse([W // 2 - 12 - pulse, ly - 12 - pulse, W // 2 + 12 + pulse, ly + 12 + pulse], outline=(212, 160, 23, 160), width=1)

            # Subtítulo explicativo
            y_sub = cy0 + 425
            draw.text((W // 2, y_sub), sub, font=f_sub, fill=(215, 220, 230, 245), anchor="mm")

            # Pie de verificación documental
            draw.text((W // 2, cy0 + card_h - 35), "EXPEDIENTE CRONOLÓGICO VERIFICADO · ARCHIVO DOCUMENTAL", font=f_footer, fill=(145, 150, 160, 200), anchor="mm")

            final_img = Image.alpha_composite(img_pil, overlay).convert("RGB")
            enc.stdin.write(np.array(final_img).tobytes())
    finally:
        enc.stdin.close()
        enc.wait()

    return out_mp4 if out_mp4.exists() and out_mp4.stat().st_size > 5000 else None


def _render_location_card(spec: dict, out_mp4: Path, duration: float = 4.5,
                          bg_image: Path | None = None) -> Path | None:
    """Mapa oscuro procedural y coordenadas tácticas."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    gfx = spec.get("graphic", {}) if isinstance(spec.get("graphic"), dict) else {}
    text = str(gfx.get("text") or spec.get("text") or spec.get("entity") or "UBICACIÓN CLAVE").upper().strip()
    if not text or len(text) < 3 or text in ("NONE", "NULL"):
        text = str(spec.get("entity") or spec.get("topic_subject") or "CENTRO ESTRATÉGICO DE OPERACIONES").upper()
    coords = str(gfx.get("coords") or spec.get("coords") or "N 55° 40' · E 12° 34'").strip()
    sub = str(gfx.get("sub") or spec.get("sub") or "CENTRO DE OPERACIONES").upper().strip()

    n_frames = max(12, int(duration * FPS))
    enc = _encoder(out_mp4)

    try:
        for f in range(n_frames):
            t = f / float(FPS)
            frame = _base_canvas(bg_image, t, duration)
            img_pil = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).convert("RGBA")
            overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)

            card_w, card_h = 1200, 520
            x0, y0 = (W - card_w) // 2, (H - card_h) // 2
            draw.rectangle([x0, y0, x0 + card_w, y0 + card_h], fill=(22, 28, 40, 235), outline=(90, 75, 45, 220), width=2)

            for gx in range(x0 + 60, x0 + card_w - 60, 50):
                for gy in range(y0 + 60, y0 + card_h - 60, 50):
                    draw.point((gx, gy), fill=(75, 95, 130, 210))

            pulse_r = int(18 + 14 * math.sin(t * 8.0))
            target_cx, target_cy = W // 2, H // 2 - 20
            draw.ellipse([target_cx - pulse_r, target_cy - pulse_r, target_cx + pulse_r, target_cy + pulse_r], outline=(212, 160, 23, 200), width=2)
            draw.ellipse([target_cx - 6, target_cy - 6, target_cx + 6, target_cy + 6], fill=(212, 160, 23, 255))

            draw.text((W // 2, target_cy + 70), text, font=_font("BebasNeue.ttf", 76), fill=(242, 230, 200, 255), anchor="mm")
            draw.text((W // 2, target_cy + 130), f"COORDENADAS: {coords}", font=_font("Montserrat.ttf", 24), fill=(212, 160, 23, 240), anchor="mm")
            if sub:
                draw.text((W // 2, target_cy + 165), sub, font=_font("Montserrat.ttf", 20), fill=(160, 165, 175, 200), anchor="mm")

            final_img = Image.alpha_composite(img_pil, overlay).convert("RGB")
            enc.stdin.write(np.array(final_img).tobytes())
    finally:
        enc.stdin.close()
        enc.wait()

    return out_mp4 if out_mp4.exists() and out_mp4.stat().st_size > 5000 else None


def _render_stat_card(spec: dict, out_mp4: Path, duration: float = 4.5,
                      bg_image: Path | None = None) -> Path | None:
    """Contador gigante animado de métrica o porcentaje clave."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    gfx = spec.get("graphic", {}) if isinstance(spec.get("graphic"), dict) else {}
    val_target = gfx.get("value") or spec.get("value")
    if val_target is None or val_target == "":
        val_target = 88
    unit = str(gfx.get("unit") or spec.get("unit") or ("%" if isinstance(val_target, (int, float)) and val_target <= 100 else ""))
    sub = str(gfx.get("sub") or gfx.get("text") or spec.get("text") or "CUOTA DE CONTROL DE MERCADO GLOBAL").upper().strip()
    if not sub or len(sub) < 3 or sub in ("NONE", "NULL", "MÉTRICA CLAVE"):
        sub = "CUOTA DE CONTROL DE MERCADO GLOBAL"

    n_frames = max(12, int(duration * FPS))
    enc = _encoder(out_mp4)

    font_huge = _font("BebasNeue.ttf", 180)
    font_sub = _font("Montserrat.ttf", 36)

    try:
        for f in range(n_frames):
            t = f / float(FPS)
            p_in = _ease_out(t / 0.8)
            frame = _base_canvas(bg_image, t, duration)
            img_pil = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).convert("RGBA")
            overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)

            cur_val = int(val_target * min(1.0, t / 1.2)) if isinstance(val_target, (int, float)) else str(val_target)
            main_txt = f"{cur_val}{unit}" if isinstance(val_target, (int, float)) else str(val_target)

            y_pos = int(H * 0.40 - 20 * (1 - p_in))
            draw.text((W // 2, y_pos), main_txt, font=font_huge, fill=(242, 230, 200, 255), anchor="mm")
            draw.text((W // 2, y_pos + 130), sub, font=font_sub, fill=(212, 160, 23, 240), anchor="mm")

            final_img = Image.alpha_composite(img_pil, overlay).convert("RGB")
            enc.stdin.write(np.array(final_img).tobytes())
    finally:
        enc.stdin.close()
        enc.wait()

    return out_mp4 if out_mp4.exists() and out_mp4.stat().st_size > 5000 else None


def render_graphic(spec: dict, out_mp4: Path, duration: float = 4.5,
                   bg_image: Path | None = None) -> Path | None:
    """Renderiza una tarjeta gráfica cinematográfica según su especificación (Estilo MagnatesMedia)."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        tracker.register(out_mp4, 'graphic')
        return out_mp4

    gfx = spec.get("graphic", {})
    kind = str(gfx.get("kind", "stat")).lower().strip()

    res = None
    if kind in ("headline", "newspaper"):
        res = _render_magnates_newspaper(spec, out_mp4, duration=duration, bg_image=bg_image)
    elif kind in ("person", "character_card", "character", "dossier"):
        res = _render_character_card(spec, out_mp4, duration=duration, bg_image=bg_image)
    elif kind in ("callout", "highlighter", "spoken_quote"):
        res = _render_callout(spec, out_mp4, duration=duration, bg_image=bg_image)
    elif kind in ("network_tree", "hierarchy", "cartel_tree"):
        res = _render_network_tree(spec, out_mp4, duration=duration, bg_image=bg_image)
    elif kind in ("money_counter", "money", "ticker"):
        res = _render_money_counter(spec, out_mp4, duration=duration, bg_image=bg_image)
    elif kind in ("compare", "versus"):
        res = _render_compare_card(spec, out_mp4, duration=duration, bg_image=bg_image)
    elif kind in ("quote", "quote_card"):
        res = _render_quote_card(spec, out_mp4, duration=duration, bg_image=bg_image)
    elif kind in ("date", "timeline_date", "timeline"):
        res = _render_timeline_date(spec, out_mp4, duration=duration, bg_image=bg_image)
    elif kind in ("location", "map_route"):
        res = _render_location_card(spec, out_mp4, duration=duration, bg_image=bg_image)
    else:
        res = _render_stat_card(spec, out_mp4, duration=duration, bg_image=bg_image)

    if res and Path(res).exists() and Path(res).stat().st_size > 5000:
        tracker.register(Path(res), 'graphic')
    return res

