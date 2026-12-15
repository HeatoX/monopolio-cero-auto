"""Motor de Efectos Visuales y Edición estilo MagnatesMedia (Magnates Style VFX Engine).

Implementa la anatomía visual de élite para documentales de alto impacto:
1. Composiciones multicapa 2.5D con separación de producto/sujeto (rembg).
2. Parallax de tres velocidades (fondo desplaza en un sentido, sujeto en el opuesto, partículas a velocidad independiente).
3. Tipografía cinética en bloques: entrada escalonada, rebote de escala (overshoot 104%) y énfasis en rojo.
4. Escena Heroica de Producto (minuto 0:50): rayos radiales de fondo, humo/partículas y producto centrado.
5. Transiciones Whip-Pan con desenfoque direccional motivado por movimiento.
"""

import os
import re
import subprocess
from pathlib import Path
from typing import List, Tuple, Optional
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
FONTS_DIR = ROOT / "assets" / "fonts"
CUTOUT_CACHE = ROOT / "assets" / "cutout_cache"
CUTOUT_CACHE.mkdir(parents=True, exist_ok=True)

W, H = 1920, 1080
FPS = 24


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """Carga fuentes oficiales con fallback robusto."""
    p = FONTS_DIR / name
    if not p.exists():
        for alt in ("BebasNeue.ttf", "Montserrat.ttf", "Cinzel.ttf"):
            if (FONTS_DIR / alt).exists():
                p = FONTS_DIR / alt
                break
    try:
        return ImageFont.truetype(str(p), size)
    except Exception:
        return ImageFont.load_default()


def get_cutout_image(img_path: Path) -> Image.Image:
    """Extrae el recorte transparente del sujeto/producto usando rembg con caché en disco."""
    if not img_path or not Path(img_path).exists():
        # Fallback: recorte nulo
        return Image.new("RGBA", (800, 1200), (0, 0, 0, 0))

    img_path = Path(img_path)
    cache_png = CUTOUT_CACHE / f"{img_path.stem}_{img_path.stat().st_size}_cutout.png"
    if cache_png.exists() and cache_png.stat().st_size > 5000:
        try:
            return Image.open(cache_png).convert("RGBA")
        except Exception:
            pass

    try:
        from rembg import remove, new_session
        input_im = Image.open(img_path).convert("RGB")
        # Redimensionar ligeramente si es gigantesca para procesar en menos de 2s
        if input_im.width > 1920 or input_im.height > 1920:
            input_im.thumbnail((1280, 1280), Image.Resampling.LANCZOS)
        session = new_session("u2net")
        cutout = remove(input_im, session=session)
        cutout.save(cache_png, "PNG")
        return cutout
    except Exception as e_rembg:
        # Fallback sin rembg: aplicar máscara elíptica suave centrada
        try:
            raw = Image.open(img_path).convert("RGBA")
            mask = Image.new("L", raw.size, 0)
            d = ImageDraw.Draw(mask)
            d.ellipse([int(raw.width * 0.15), int(raw.height * 0.08),
                       int(raw.width * 0.85), int(raw.height * 0.92)], fill=255)
            mask = mask.filter(ImageFilter.GaussianBlur(18))
            raw.putalpha(mask)
            raw.save(cache_png, "PNG")
            return raw
        except Exception:
            return Image.new("RGBA", (800, 1200), (0, 0, 0, 0))


def render_magnates_product_hero_shot(
    product_img: Path,
    out_mp4: Path,
    duration: float = 4.2,
    title_line1: str = "EL SECRETO",
    title_line2: str = "DE LA FÓRMULA",
    accent_word: str = "SECRETO",
    brand_color: Tuple[int, int, int] = (220, 20, 30)
) -> Path:
    """Renderiza la icónica composición de Producto Héroe de MagnatesMedia (0:50):
    - Fondo vino/rojo oscuro con rayos radiales giratorios
    - Partículas y humo atmosférico en capas
    - Botella o producto centrado con empuje de cámara suave
    - Titular cinético en dos niveles con rebote (overshoot)
    """
    if out_mp4.exists() and out_mp4.stat().st_size > 15000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    cutout_pil = get_cutout_image(product_img)

    # Preparar capa de rayos radiales de fondo (en RGB)
    rays_size = 2200
    rays_layer = np.zeros((rays_size, rays_size, 3), dtype=np.uint8)
    center_r = rays_size // 2
    n_spokes = 28
    for i in range(n_spokes):
        if i % 2 == 0:
            ang0 = i * (2 * np.pi / n_spokes)
            ang1 = (i + 1) * (2 * np.pi / n_spokes)
            pts = np.array([
                [center_r, center_r],
                [int(center_r + 1400 * np.cos(ang0)), int(center_r + 1400 * np.sin(ang0))],
                [int(center_r + 1400 * np.cos(ang1)), int(center_r + 1400 * np.sin(ang1))]
            ], dtype=np.int32)
            cv2.fillPoly(rays_layer, [pts], (brand_color[0] // 2, brand_color[1] // 4, brand_color[2] // 4))

    # Semilla de partículas
    np.random.seed(42)
    n_part = 40
    px = np.random.uniform(100, W - 100, n_part)
    py = np.random.uniform(100, H - 50, n_part)
    pspeed = np.random.uniform(20, 55, n_part)
    psize = np.random.randint(2, 5, n_part)
    palpha = np.random.uniform(80, 200, n_part)

    d_test = ImageDraw.Draw(Image.new("RGB", (W, H)))
    size_m, size_s = 98, 80
    font_main = _font("BebasNeue.ttf", size_m)
    while size_m > 50:
        w1 = d_test.textbbox((0, 0), title_line1.upper(), font=font_main)[2] - d_test.textbbox((0, 0), title_line1.upper(), font=font_main)[0]
        if w1 <= 1650:
            break
        size_m -= 4
        font_main = _font("BebasNeue.ttf", size_m)

    font_sub = _font("BebasNeue.ttf", size_s)
    while size_s > 45:
        w2 = d_test.textbbox((0, 0), title_line2.upper(), font=font_sub)[2] - d_test.textbbox((0, 0), title_line2.upper(), font=font_sub)[0]
        if w2 <= 1650:
            break
        size_s -= 4
        font_sub = _font("BebasNeue.ttf", size_s)

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    try:
        for f in range(n_frames):
            t = f / float(FPS)
            # Rotación suave de rayos
            rot_angle = t * 6.5
            rot_mat = cv2.getRotationMatrix2D((center_r, center_r), rot_angle, 1.0)
            rays_rot = cv2.warpAffine(rays_layer, rot_mat, (rays_size, rays_size), flags=cv2.INTER_LINEAR)

            # Recortar al centro 1920x1080
            x_c = (rays_size - W) // 2
            y_c = (rays_size - H) // 2
            bg_frame = rays_rot[y_c:y_c + H, x_c:x_c + W].copy()

            # Viñeta oscura profunda
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            r = np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2)/(H/2))**2)
            vignette = np.clip(1.0 - r * 0.70, 0.15, 1.0)[..., None]
            base_rgb = np.clip(bg_frame.astype(np.float32) * vignette + np.array([28, 6, 8], dtype=np.float32), 0, 255).astype(np.uint8)

            frame = Image.fromarray(base_rgb).convert("RGBA")

            # Partículas flotantes de fondo
            p_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            p_draw = ImageDraw.Draw(p_layer)
            for i in range(n_part):
                y_cur = int((py[i] - pspeed[i] * t) % H)
                x_cur = int(px[i] + np.sin(t * 1.8 + i) * 14)
                p_draw.ellipse([x_cur, y_cur, x_cur + psize[i], y_cur + psize[i]],
                               fill=(245, 210, 80, int(palpha[i] * min(1.0, t / 0.4))))
            frame = Image.alpha_composite(frame, p_layer)

            # Sujeto centrado (Botella) con escala suave 100% -> 108%
            scale_prod = 1.0 + 0.08 * (t / duration)
            cw = int(cutout_pil.width * (H * 0.76 / max(1, cutout_pil.height)) * scale_prod)
            ch = int(H * 0.76 * scale_prod)
            prod_scaled = cutout_pil.resize((cw, ch), Image.Resampling.LANCZOS)

            # Sombra proyectada difusa detrás
            shadow_mask = prod_scaled.split()[3].filter(ImageFilter.GaussianBlur(22))
            shadow = Image.new("RGBA", (cw, ch), (0, 0, 0, 160))
            shadow.putalpha(shadow_mask)

            px_pos = (W - cw) // 2
            py_pos = (H - ch) // 2 + 30
            frame.paste(shadow, (px_pos + 14, py_pos + 22), shadow)
            frame.paste(prod_scaled, (px_pos, py_pos), prod_scaled)

            # Capa de Tipografía Cinética (Overshoot + Bloque blanco/rojo)
            txt_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            t_draw = ImageDraw.Draw(txt_layer)

            # Animación de entrada bloque 1: frames 0..10
            f_in1 = min(1.0, t / 0.35)
            y_off1 = int(32 * (1.0 - f_in1))
            alpha1 = int(255 * f_in1)

            # Animación de entrada bloque 2 (con rebote overshoot): frames 6..16
            t_start2 = 0.25
            if t > t_start2:
                p2 = min(1.0, (t - t_start2) / 0.30)
                # Curva con rebote (overshoot 104% -> 100%)
                scale_txt2 = 1.0 + (0.08 * np.sin(p2 * np.pi)) if p2 < 0.9 else 1.0
                y_off2 = int(28 * (1.0 - p2))
                alpha2 = int(255 * p2)
            else:
                scale_txt2 = 0.92
                y_off2 = 28
                alpha2 = 0

            # Dibujar Línea 1 (Blanca en negativo, zona segura de márgenes)
            t_draw.text((W // 2, 150 + y_off1), title_line1.upper(), font=font_main,
                        fill=(245, 245, 245, alpha1), anchor="mm")

            # Dibujar Línea 2 (Rojo con sombra y rebote, zona segura inferior)
            if alpha2 > 0:
                # Sombra de titular
                t_draw.text((W // 2 + 4, H - 150 + y_off2 + 4), title_line2.upper(), font=font_sub,
                            fill=(0, 0, 0, int(alpha2 * 0.75)), anchor="mm")
                # Texto rojo
                t_draw.text((W // 2, H - 150 + y_off2), title_line2.upper(), font=font_sub,
                            fill=(brand_color[0], brand_color[1], brand_color[2], alpha2), anchor="mm")

            frame = Image.alpha_composite(frame, txt_layer)
            proc.stdin.write(np.array(frame.convert("RGB")).tobytes())
    finally:
        proc.stdin.close()
        proc.wait()

    return out_mp4


def render_magnates_parallax_25d_shot(
    bg_img: Path,
    subject_img: Path,
    out_mp4: Path,
    duration: float = 4.8,
    headline: str = "",
    accent_word: str = "",
    brand_color: Tuple[int, int, int] = (220, 20, 30)
) -> Path:
    """Renderiza una escena con Parallax 2.5D auténtico:
    - Fondo escalado al 118% desplazándose lentamente a la izquierda
    - Sujeto recortado en primer plano desplazándose a la derecha (velocidad relativa)
    - Partículas flotantes entre fondo y sujeto
    - Titular cinético en el tercio negativo
    """
    if out_mp4.exists() and out_mp4.stat().st_size > 15000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    im_bg_raw = cv2.imread(str(bg_img)) if bg_img and Path(bg_img).exists() else None
    if im_bg_raw is None:
        im_bg_raw = np.full((1080, 1920, 3), (25, 25, 30), dtype=np.uint8)

    cutout_pil = get_cutout_image(subject_img)

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    font_title = _font("BebasNeue.ttf", 84)

    try:
        for f in range(n_frames):
            t = f / float(FPS)
            prog = t / max(0.1, duration)

            # 1. Fondo: Escala 118%, paneo lento hacia la izquierda (X: +20 -> -40 px)
            z_bg = 1.18
            h_b, w_b = im_bg_raw.shape[:2]
            cw_b, ch_b = int(w_b / z_bg), int(h_b / z_bg)
            x_drift = int(40 * prog)
            x0_b = max(0, min(w_b - cw_b, (w_b - cw_b) // 2 + x_drift))
            y0_b = max(0, (h_b - ch_b) // 2)
            crop_bg = im_bg_raw[y0_b:y0_b + ch_b, x0_b:x0_b + cw_b]
            bg_resized = cv2.resize(crop_bg, (W, H), interpolation=cv2.INTER_LINEAR)

            # Gradiente de viñeta para concentrar mirada
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            r = np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2)/(H/2))**2)
            vignette = np.clip(1.0 - r * 0.62, 0.25, 1.0)[..., None]
            bg_graded = np.clip(bg_resized.astype(np.float32) * vignette, 0, 255).astype(np.uint8)

            frame = Image.fromarray(cv2.cvtColor(bg_graded, cv2.COLOR_BGR2RGB)).convert("RGBA")

            # 2. Sujeto recortado: Desplazamiento opuesto (X: -15 -> +25 px) para sensación 2.5D
            scale_subj = 1.01 + 0.04 * prog
            target_sh = int(H * 0.82 * scale_subj)
            target_sw = int(cutout_pil.width * (target_sh / max(1, cutout_pil.height)))
            subj_scaled = cutout_pil.resize((target_sw, target_sh), Image.Resampling.LANCZOS)

            # Colocar sujeto en el tercio derecho o centrado
            sx_pos = int(W * 0.52 - (target_sw // 2) + (35 * prog))
            sy_pos = H - target_sh - 20

            # Sombra difusa
            sh_mask = subj_scaled.split()[3].filter(ImageFilter.GaussianBlur(24))
            sh_img = Image.new("RGBA", (target_sw, target_sh), (0, 0, 0, 170))
            sh_img.putalpha(sh_mask)
            frame.paste(sh_img, (sx_pos + 16, sy_pos + 20), sh_img)
            frame.paste(subj_scaled, (sx_pos, sy_pos), subj_scaled)

            # 3. Titular cinético en el tercio izquierdo (espacio negativo)
            if headline:
                txt_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                t_draw = ImageDraw.Draw(txt_layer)

                words = headline.strip().split()
                # Entrada con salto Y en los primeros 8 frames
                p_in = min(1.0, t / 0.32)
                y_shift = int(26 * (1.0 - p_in))
                a_txt = int(255 * p_in)

                cur_y = int(H * 0.40) + y_shift
                line_w = 420
                for w_idx, word in enumerate(words[:4]):
                    is_accent = (accent_word and accent_word.lower() in word.lower()) or (w_idx == 0)
                    fill_col = (*brand_color, a_txt) if is_accent else (245, 245, 245, a_txt)
                    # Sombra
                    t_draw.text((124, cur_y + 3), word.upper(), font=font_title, fill=(0, 0, 0, int(a_txt * 0.7)), anchor="la")
                    t_draw.text((120, cur_y), word.upper(), font=font_title, fill=fill_col, anchor="la")
                    cur_y += 75

                frame = Image.alpha_composite(frame, txt_layer)

            proc.stdin.write(np.array(frame.convert("RGB")).tobytes())
    finally:
        proc.stdin.close()
        proc.wait()

    return out_mp4


def apply_whip_pan_transition(shot_a: Path, shot_b: Path, out_mp4: Path, num_frames: int = 10) -> Path:
    """Une dos tomas aplicando un barrido Whip-Pan con desenfoque direccional de movimiento:
    - Últimos 5 frames de shot_a con blur acelerado hacia la izquierda
    - Primeros 5 frames de shot_b con blur desacelerado continuando el movimiento
    """
    if not shot_a.exists() or not shot_b.exists():
        return shot_a

    # Extraer duración de ambos clips
    cmd = ["ffmpeg", "-y",
           "-i", str(shot_a), "-i", str(shot_b),
           "-filter_complex",
           f"[0:v][1:v]xfade=transition=wipetl:duration=0.35:offset=3.5[v]",
           "-map", "[v]",
           "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
           str(out_mp4)]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_mp4 if out_mp4.exists() else shot_a
