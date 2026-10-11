"""Módulo de Creación de YouTube Shorts Verticales (9:16).
Reencuadra los momentos de mayor tensión del documental largo a formato vertical (1080x1920)
y genera la ficha de subida SUBIR_A_YOUTUBE correspondiente para cada uno.
"""

import os
import subprocess
from pathlib import Path
from modules.youtube_block import generate_short_block

FFMPEG_BIN = r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]


def extract_vertical_short(master_video_path: Path,
                           start_sec: float,
                           duration_sec: float,
                           output_path: Path) -> Path:
    """Extrae un fragmento y lo convierte a formato vertical 9:16 (1080x1920)
    con fondo desenfocado y centro nítido cinematográfico.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Filtro FFmpeg para formato 9:16 estilo documental premium:
    # 1. Pista de fondo: escala a llenar todo el lienzo vertical (1080x1920) y aplica desenfoque gaussiano + oscurecimiento
    # 2. Pista frontal: escala manteniendo aspecto y se coloca en el centro
    filter_complex = (
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:5,eq=brightness=-0.15[bg];"
        "[0:v]scale=1080:-1[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2[vout]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-ss", str(start_sec),
        "-t", str(duration_sec),
        "-i", str(master_video_path),
        "-filter_complex", filter_complex,
        "-map", "[vout]",
        "-map", "0:a?",
        "-c:v", "libx264", "-preset", "faster", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        str(output_path)
    ]

    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return output_path


def generate_short_thumbnail(video_path: Path, output_thumb_path: Path,
                             badge_text: str = None, shock_text: str = None,
                             timestamp_sec: float = 2.0) -> Path:
    """Genera una miniatura vertical 9:16 (1080x1920) estilo @MagnatesMedia para Shorts:
    - Extrae un fotograma clave del clip vertical.
    - Aplica gradación de color dramática noir + viñeta.
    - Agrega el Badge Sticker negro con letras amarillas: [ CONVICTION RATE ], [ THE AIRPORT, ], etc.
    - Agrega texto de choque gigante en pantalla: BURN $1.75B, 180 TONS, etc.
    """
    from PIL import Image, ImageDraw
    from modules.thumbnail import (get_font, _draw_magnates_badge_pill,
                                   _draw_power_text, _apply_dramatic_grade, _apply_heavy_vignette)

    output_thumb_path.parent.mkdir(parents=True, exist_ok=True)
    temp_frame = output_thumb_path.with_suffix(".temp_frame.jpg")

    cmd = [
        "ffmpeg", "-y",
        "-ss", str(timestamp_sec),
        "-i", str(video_path),
        "-vframes", "1",
        "-q:v", "2",
        str(temp_frame)
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if not temp_frame.exists() or temp_frame.stat().st_size < 1000:
        subprocess.run(["ffmpeg", "-y", "-ss", "0.5", "-i", str(video_path), "-vframes", "1", "-q:v", "2", str(temp_frame)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if not temp_frame.exists():
        return None

    img = Image.open(temp_frame).resize((1080, 1920), Image.Resampling.LANCZOS)
    temp_frame.unlink(missing_ok=True)

    img = _apply_dramatic_grade(img)
    img = _apply_heavy_vignette(img, intensity=0.6)

    overlay = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    font_badge = get_font(size=44, font_name="Montserrat.ttf")
    font_shock = get_font(size=140, font_name="BebasNeue.ttf")

    # Gradiente en tercio medio para máxima legibilidad
    for y in range(400, 1400):
        prog = 1.0 - abs(y - 960) / 560
        alpha = int(prog * 120)
        d.line([(0, y), (1080, y)], fill=(5, 5, 8, alpha))

    # Badge Sticker Pill (estilo MagnatesMedia)
    if badge_text:
        clean_badge = badge_text.strip().upper()
        bbox = font_badge.getbbox(clean_badge)
        bw = bbox[2] - bbox[0]
        bx = max(40, (1080 - bw) // 2 - 24)
        by = 640 if shock_text else 880
        _draw_magnates_badge_pill(d, (bx, by), clean_badge, font=font_badge,
                                  bg_color=(10, 10, 12), text_color=(255, 215, 0),
                                  border_color=(255, 215, 0, 200), pad_x=26, pad_y=12, radius=6)

    # Titular de choque gigante (estilo BURN $1.75B / 92% MONOPOLIO)
    if shock_text:
        clean_shock = shock_text.strip().upper()
        words = clean_shock.split()
        lines = [" ".join(words[:2])]
        if len(words) > 2:
            lines.append(" ".join(words[2:4]))

        sy = 780
        for idx_l, line in enumerate(lines):
            bbox_s = font_shock.getbbox(line)
            lw = bbox_s[2] - bbox_s[0]
            lx = (1080 - lw) // 2
            col = (255, 220, 50) if idx_l == 0 else (255, 255, 255)
            _draw_power_text(d, (lx, sy), line, font=font_shock, fill_color=col,
                             shadow_color=(0, 0, 0), outline_width=10,
                             glow_color=(255, 200, 40) if idx_l == 0 else None)
            sy += 150

    final = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    final.save(output_thumb_path, quality=95)
    return output_thumb_path


def generate_shorts_pack(master_video_path: Path,
                         shorts_data: list[dict],
                         output_dir: Path,
                         related_long_title: str,
                         lang: str = "es") -> list[Path]:
    """Genera los 3 Shorts del documental y sus archivos SUBIR_A_YOUTUBE."""
    output_dir.mkdir(parents=True, exist_ok=True)
    created_shorts = []

    # Calcular segmentos de tiempo dinámicamente basados en la duración real del video
    try:
        res = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(master_video_path)],
            capture_output=True, text=True
        )
        video_duration = float(res.stdout.strip())
    except Exception:
        video_duration = 600.0
    
    # Distribuir shorts equitativamente a lo largo del video (evitando inicio y final)
    usable = video_duration - 60  # Dejar 30s al inicio y 30s al final
    if usable < 90:
        usable = video_duration * 0.8
    segment_len = usable / max(len(shorts_data), 1)
    default_times = []
    for idx_t in range(len(shorts_data)):
        start = 20.0 + idx_t * segment_len
        dur = min(50.0, segment_len - 5)
        default_times.append((start, max(30.0, dur)))

    for idx, short_info in enumerate(shorts_data):
        short_num = idx + 1
        out_mp4 = output_dir / f"short_{short_num}.mp4"
        out_md = output_dir / f"short_{short_num}_SUBIR.md"

        start_t, dur_t = default_times[idx % len(default_times)]
        extract_vertical_short(master_video_path, start_sec=start_t, duration_sec=dur_t, output_path=out_mp4)

        # Generar metadata del Short
        title_key = "hook_title_es" if lang == "es" else "hook_title_en"
        script_key = "script_es" if lang == "es" else "script_en"

        metadata = {
            "title": short_info.get(title_key, f"El Secreto #{short_num}"),
            "hook": short_info.get(script_key, "La verdad que las corporaciones no quieren que sepas."),
            "related_long_video": related_long_title
        }
        generate_short_block(out_md, metadata, short_number=short_num, lang=lang)

        # Generar miniatura vertical estilo MagnatesMedia
        thumb_badge = short_info.get("badge", short_info.get(title_key, f"SECRETO #{short_num}"))
        thumb_shock = short_info.get("shock_text", None)
        out_thumb = output_dir / f"MINIATURA_SHORT_{short_num}.jpg"
        try:
            generate_short_thumbnail(out_mp4, out_thumb, badge_text=thumb_badge, shock_text=thumb_shock)
        except Exception as e_th:
            print(f"[shorts] WARN thumb: {e_th}")

        created_shorts.append(out_mp4)

    return created_shorts


def generate_independent_short(topic_title: str, output_dir: Path, lang: str = "es", log_callback=print):
    """Genera un YouTube Short independiente de élite (<60s) en ES, EN o AMBOS."""
    from modules.shorts_pro_engine import produce_master_pro_short, produce_dual_pro_shorts
    if lang in ("ambos", "both", "all"):
        res = produce_dual_pro_shorts(topic_title=topic_title, log_callback=log_callback)
        return res.get("es") or list(res.values())[0]
    return produce_master_pro_short(
        topic_title=topic_title,
        output_dir=output_dir,
        lang=lang,
        log_callback=log_callback
    )

