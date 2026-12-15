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
    con ventana cinematográfica vertical inmersiva (1040x1180), borde dorado y audio 256k.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Filtro FFmpeg para formato 9:16 inmersivo (ventana vertical grande en vez de franja horizontal pequeña):
    filter_complex = (
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=25:5,eq=brightness=-0.24:contrast=1.10[bg];"
        "[0:v]scale=-2:1160:force_original_aspect_ratio=increase,crop=1024:1160,pad=1032:1168:4:4:color=0xc8a951@0.80[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2-40[vout]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-ss", f"{start_sec:.2f}",
        "-t", f"{duration_sec:.2f}",
        "-i", str(master_video_path),
        "-filter_complex", filter_complex,
        "-map", "[vout]",
        "-map", "0:a?",
        "-c:v", "libx264", "-preset", "faster", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "256k",
        str(output_path)
    ]

    try:
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, errors="replace", timeout=180)
        if res.returncode != 0:
            print(f"[shorts] ⚠️ FFmpeg extract_vertical_short error: {(res.stderr or '')[-180:]}")
    except subprocess.TimeoutExpired:
        print("[shorts] ⚠️ FFmpeg extract_vertical_short TIMEOUT (>180s)")
    except Exception as _e:
        print(f"[shorts] ⚠️ FFmpeg extract_vertical_short fallo: {_e}")
    return output_path


def _snap_to_srt_boundaries(srt_path: Path, target_start: float, target_dur: float) -> tuple[float, float]:
    """Ajusta el inicio y duración del Short a inicios y finales exactos de oración en el archivo SRT
    para que nunca corte al narrador a mitad de palabra."""
    if not srt_path or not srt_path.exists():
        return target_start, target_dur
    try:
        import re
        raw = srt_path.read_text(encoding="utf-8", errors="ignore")
        pattern = re.compile(r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})")
        intervals = []
        for m in pattern.finditer(raw):
            s = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) + int(m.group(4)) / 1000.0
            e = int(m.group(5)) * 3600 + int(m.group(6)) * 60 + int(m.group(7)) + int(m.group(8)) / 1000.0
            intervals.append((s, e))
        if not intervals:
            return target_start, target_dur
        best_s = min(intervals, key=lambda iv: abs(iv[0] - target_start))[0]
        raw_end = best_s + target_dur
        best_e = min(intervals, key=lambda iv: abs(iv[1] - raw_end))[1]
        snapped_dur = max(32.0, min(56.0, round(best_e - best_s + 0.25, 2)))
        return round(best_s, 2), snapped_dur
    except Exception:
        return target_start, target_dur


def generate_short_thumbnail(video_path: Path, output_thumb_path: Path,
                             badge_text: str = None, shock_text: str = None,
                             timestamp_sec: float = 2.0) -> Path:
    """Genera una miniatura vertical 9:16 (1080x1920) estilo @MagnatesMedia para Shorts:
    - Extrae un fotograma clave del clip vertical.
    - Aplica gradación de color dramática noir + viñeta.
    - Agrega el Badge Sticker negro con letras amarillas.
    - Agrega texto de choque gigante en pantalla.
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
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
    except Exception:
        pass

    if not temp_frame.exists() or temp_frame.stat().st_size < 1000:
        try:
            subprocess.run(["ffmpeg", "-y", "-ss", "0.5", "-i", str(video_path), "-vframes", "1", "-q:v", "2", str(temp_frame)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
        except Exception:
            pass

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
    """Genera los 3 Shorts del documental alineados a frases exactas del SRT y sus archivos SUBIR_A_YOUTUBE."""
    output_dir.mkdir(parents=True, exist_ok=True)
    created_shorts = []

    try:
        res = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(master_video_path)],
            capture_output=True, text=True, timeout=20
        )
        video_duration = float(res.stdout.strip())
    except Exception:
        video_duration = 600.0

    # Buscar archivo SRT para alinear los cortes a inicios/finales exactos de frase
    srt_candidate = master_video_path.parent / "SUBTITULOS.srt"
    if not srt_candidate.exists():
        srt_candidate = master_video_path.parent / f"SUBTITULOS_{lang.upper()}.srt"

    # Distribuir shorts equitativamente a lo largo del video (evitando inicio y final)
    usable = video_duration - 60
    if usable < 90:
        usable = video_duration * 0.8
    segment_len = usable / max(len(shorts_data), 1)
    default_times = []
    for idx_t in range(len(shorts_data)):
        raw_start = 24.0 + idx_t * segment_len
        raw_dur = min(48.0, max(35.0, segment_len - 5))
        snapped_s, snapped_d = _snap_to_srt_boundaries(srt_candidate, raw_start, raw_dur)
        default_times.append((snapped_s, snapped_d))

    for idx, short_info in enumerate(shorts_data):
        short_num = idx + 1
        out_mp4 = output_dir / f"short_{short_num}.mp4"
        out_md = output_dir / f"short_{short_num}_SUBIR.md"

        n_times = max(1, len(default_times))
        start_t, dur_t = default_times[idx % n_times] if default_times else (24.0 + idx * 35.0, 42.0)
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

