"""Generador del Outro Cinemático Oficial de Marca (Monopolio Cero).

Efecto de Élite:
- Lienzo Noir 1080p 24fps con viñeta profunda y partículas doradas atmosféricas en movimiento.
- Emblema 3D de Monopolio Cero con revelación áurea y empuje suave de cámara (0.94x a 1.0x).
- Tipografía monumental dorada Cinzel y Montserrat.
- Botón interactivo de suscripción ("SUSCRÍBETE Y ACTIVA LA CAMPANA").
- Diseño sonoro cinematográfico de impacto: Sub-drop + Impacto orquestal real con decrescendo suave.
"""

import os
import subprocess
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

FFMPEG_BIN = r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]

ROOT = Path(__file__).resolve().parents[1]
LOGOS_DIR = ROOT / "assets" / "logos"
FONTS_DIR = ROOT / "assets" / "fonts"
SFX_DIR = ROOT / "assets" / "sfx"

W, H = 1920, 1080
FPS = 24


def _get_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    p = FONTS_DIR / name
    if not p.exists():
        p = FONTS_DIR / "Montserrat.ttf"
    try:
        return ImageFont.truetype(str(p), size)
    except Exception:
        return ImageFont.load_default()


def create_outro_frame(lang: str = "es", output_path: Path = None) -> Path:
    """Genera un fotograma representativo del outro en 1920x1080."""
    if not output_path:
        output_path = LOGOS_DIR / f"outro_frame_{lang}.png"

    output_path.parent.mkdir(parents=True, exist_ok=True)

    font_brand = _get_font("Cinzel.ttf", 64)
    font_sub = _get_font("Montserrat.ttf", 24)
    font_cta = _get_font("Montserrat.ttf", 28)
    font_small = _get_font("Montserrat.ttf", 18)

    emblem_path = LOGOS_DIR / "emblem.png"
    emblem_img = Image.open(emblem_path).convert("RGBA") if emblem_path.exists() else None

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2)/(H/2))**2)
    vignette = np.clip(1.0 - r * 0.65, 0.25, 1.0)[..., None]
    bg = np.clip(np.ones((H, W, 3), dtype=np.float32) * 26.0 * vignette + 12.0, 0, 255).astype(np.uint8)

    frame = Image.fromarray(bg).convert("RGBA")
    draw = ImageDraw.Draw(frame)

    if emblem_img:
        ew, eh = 280, 250
        emb_scaled = emblem_img.resize((ew, eh), Image.Resampling.LANCZOS)
        ex = (W - ew) // 2
        ey = 240
        frame.paste(emb_scaled, (ex, ey), emb_scaled)

    brand_txt = "MONOPOLIO CERO"
    sub_txt = "INVESTIGACIONES SIN CENSURA" if lang == "es" else "UNRESTRICTED INVESTIGATIONS"
    cta_txt = "SUSCRÍBETE Y ACTIVA LA CAMPANA" if lang == "es" else "SUBSCRIBE & TURN ON NOTIFICATIONS"
    sec_txt = "NUEVA INVESTIGACIÓN CADA SEMANA" if lang == "es" else "NEW INVESTIGATIONS EVERY WEEK"

    draw.text((W//2, 540), brand_txt, font=font_brand, fill=(212, 160, 23, 255), anchor="mm")
    draw.text((W//2, 595), sub_txt, font=font_sub, fill=(242, 230, 200, 220), anchor="mm")

    lw = 240
    draw.line([(W//2 - lw - 100, 630), (W//2 - 60, 630)], fill=(212, 160, 23, 150), width=2)
    draw.line([(W//2 + 60, 630), (W//2 + lw + 100, 630)], fill=(212, 160, 23, 150), width=2)
    draw.text((W//2, 630), "◆", font=font_small, fill=(212, 160, 23, 180), anchor="mm")

    pill_w, pill_h = 620, 64
    px0, py0 = (W - pill_w)//2, 750
    draw.rounded_rectangle([px0, py0, px0 + pill_w, py0 + pill_h], radius=32, fill=(18, 22, 28, 210), outline=(212, 160, 23, 200), width=2)
    draw.text((W//2, py0 + pill_h//2), cta_txt, font=font_cta, fill=(255, 255, 255, 255), anchor="mm")
    draw.text((W//2, 845), sec_txt, font=font_small, fill=(180, 180, 180, 180), anchor="mm")

    frame.convert("RGB").save(output_path, quality=95)
    return output_path


def generate_outro_clip(lang: str = "es", output_mp4: Path = None, duration_sec: float = 5.0) -> Path:
    """Genera el clip de video cinematográfico del outro a 1080p 24fps con audio de impacto y partículas."""
    if not output_mp4:
        output_mp4 = LOGOS_DIR / f"outro_{lang}.mp4"

    # Si ya existe con tamaño coherente (> 400KB), reutilizarlo
    if output_mp4.exists() and output_mp4.stat().st_size > 400000:
        return output_mp4

    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = int(duration_sec * FPS)

    font_brand = _get_font("Cinzel.ttf", 64)
    font_sub = _get_font("Montserrat.ttf", 24)
    font_cta = _get_font("Montserrat.ttf", 28)
    font_small = _get_font("Montserrat.ttf", 18)

    emblem_path = LOGOS_DIR / "emblem.png"
    emblem_img = Image.open(emblem_path).convert("RGBA") if emblem_path.exists() else None

    brand_txt = "MONOPOLIO CERO"
    sub_txt = "INVESTIGACIONES SIN CENSURA" if lang == "es" else "UNRESTRICTED INVESTIGATIONS"
    cta_txt = "SUSCRÍBETE Y ACTIVA LA CAMPANA" if lang == "es" else "SUBSCRIBE & TURN ON NOTIFICATIONS"
    sec_txt = "NUEVA INVESTIGACIÓN CADA SEMANA" if lang == "es" else "NEW INVESTIGATIONS EVERY WEEK"

    # Generación de partículas doradas
    np.random.seed(42)
    n_part = 45
    px = np.random.uniform(100, W - 100, n_part)
    py = np.random.uniform(200, H - 100, n_part)
    pspeed = np.random.uniform(25, 60, n_part)
    psize = np.random.randint(2, 5, n_part)
    palpha = np.random.uniform(80, 180, n_part)

    temp_raw_video = output_mp4.with_suffix(".temp_raw.mp4")

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(temp_raw_video)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2)/(H/2))**2)
    vignette = np.clip(1.0 - r * 0.65, 0.25, 1.0)[..., None]

    try:
        for f in range(n_frames):
            t = f / float(FPS)
            fade_in = min(1.0, t / 0.6)
            fade_out = min(1.0, (duration_sec - t) / 0.8) if t > duration_sec - 0.8 else 1.0
            alpha = fade_in * fade_out

            bg = np.clip(np.ones((H, W, 3), dtype=np.float32) * 26.0 * vignette + 12.0, 0, 255).astype(np.uint8)
            frame = Image.fromarray(bg).convert("RGBA")
            draw = ImageDraw.Draw(frame)

            # Partículas en movimiento
            for i in range(n_part):
                y_cur = int((py[i] - pspeed[i] * t) % H)
                x_cur = int(px[i] + np.sin(t * 1.5 + i) * 15)
                part_a = int(palpha[i] * alpha)
                draw.ellipse([x_cur, y_cur, x_cur + psize[i], y_cur + psize[i]], fill=(212, 160, 23, part_a))

            # Emblema con empuje lento de cámara
            if emblem_img:
                scale = 0.94 + 0.06 * (t / duration_sec)
                ew, eh = int(280 * scale), int(250 * scale)
                emb_scaled = emblem_img.resize((ew, eh), Image.Resampling.LANCZOS)
                ex = (W - ew) // 2
                ey = int(240 - (eh - 250) // 2)

                # Resplandor dorado suave
                glow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                glow_draw = ImageDraw.Draw(glow_layer)
                glow_draw.ellipse([W//2 - 160, ey + eh//2 - 120, W//2 + 160, ey + eh//2 + 120], fill=(212, 160, 23, int(45 * alpha)))
                frame = Image.alpha_composite(frame, glow_layer)

                emb_with_a = emb_scaled.copy()
                r_c, g_c, b_c, a_c = emb_with_a.split()
                a_c = a_c.point(lambda p: int(p * alpha))
                emb_with_a.putalpha(a_c)
                frame.paste(emb_with_a, (ex, ey), emb_with_a)

            # Capa de tipografía
            text_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            t_draw = ImageDraw.Draw(text_layer)

            t_draw.text((W//2, 540), brand_txt, font=font_brand, fill=(212, 160, 23, int(255 * alpha)), anchor="mm")
            t_draw.text((W//2, 595), sub_txt, font=font_sub, fill=(242, 230, 200, int(220 * alpha)), anchor="mm")

            lw = 240
            t_draw.line([(W//2 - lw - 100, 630), (W//2 - 60, 630)], fill=(212, 160, 23, int(150 * alpha)), width=2)
            t_draw.line([(W//2 + 60, 630), (W//2 + lw + 100, 630)], fill=(212, 160, 23, int(150 * alpha)), width=2)
            t_draw.text((W//2, 630), "◆", font=font_small, fill=(212, 160, 23, int(180 * alpha)), anchor="mm")

            pill_w, pill_h = 620, 64
            px0, py0 = (W - pill_w)//2, 750
            t_draw.rounded_rectangle([px0, py0, px0 + pill_w, py0 + pill_h], radius=32, fill=(18, 22, 28, int(210 * alpha)), outline=(212, 160, 23, int(200 * alpha)), width=2)
            t_draw.text((W//2, py0 + pill_h//2), cta_txt, font=font_cta, fill=(255, 255, 255, int(255 * alpha)), anchor="mm")
            t_draw.text((W//2, 845), sec_txt, font=font_small, fill=(180, 180, 180, int(180 * alpha)), anchor="mm")

            frame = Image.alpha_composite(frame, text_layer)
            proc.stdin.write(np.array(frame.convert("RGB")).tobytes())
    finally:
        proc.stdin.close()
        proc.wait()

    # Generación y mezcla del audio cinemático de impacto (Sub-drop + Impacto orquestal)
    temp_audio = output_mp4.with_suffix(".temp_audio.wav")
    impact_file = SFX_DIR / "el_impact.mp3"
    sub_drop_file = SFX_DIR / "el_sub_drop.mp3"

    if impact_file.exists() and sub_drop_file.exists():
        cmd_audio = [
            "ffmpeg", "-y",
            "-i", str(impact_file),
            "-i", str(sub_drop_file),
            "-filter_complex",
            f"[0:a]volume=0.9[a0];[1:a]volume=1.2,adelay=100|100[a1];[a0][a1]amix=inputs=2:duration=longest,afade=t=out:st=3.2:d=1.8,atrim=0:{duration_sec}",
            "-c:a", "pcm_s16le", "-ar", "44100", "-ac", "2",
            str(temp_audio)
        ]
        subprocess.run(cmd_audio, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        # Fallback a tono suave si no están los archivos
        cmd_audio = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"sine=frequency=60:duration={duration_sec}",
            "-af", f"volume=0.3,afade=t=in:st=0:d=0.1,afade=t=out:st=2.5:d=2.5",
            "-c:a", "pcm_s16le", "-ar", "44100", "-ac", "2",
            str(temp_audio)
        ]
        subprocess.run(cmd_audio, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Mux final de video y audio garantizando especificaciones broadcast
    cmd_mux = [
        "ffmpeg", "-y",
        "-i", str(temp_raw_video),
        "-i", str(temp_audio),
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "256k", "-ar", "44100", "-ac", "2",
        "-t", str(duration_sec),
        "-shortest",
        str(output_mp4)
    ]
    subprocess.run(cmd_mux, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Limpieza de archivos temporales
    try:
        temp_raw_video.unlink(missing_ok=True)
        temp_audio.unlink(missing_ok=True)
    except Exception:
        pass

    return output_mp4
