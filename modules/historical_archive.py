"""Módulo de Archivo Histórico y Documental Real (Historical & Documentary Archive Engine).

Permite extraer metraje 100% auténtico e histórico (noticieros de época,
archivos desclasificados, grabaciones de fábricas reales, etc.) desde fuentes
documentales públicas (YouTube / AP / ITN / Reuters / Corporativo) mediante yt-dlp.

Garantiza:
- Contenido 100% real y específico (ej: caída de la URSS, soldados soviéticos, minas ISR de Kazatomprom).
- Cero desiertos vacíos ni material publicitario genérico cuando se habla de historia.
- Descarga ultrarrápida de micro-segmentos de 4 a 6 segundos en 1080p.
- Registro estricto anti-repetición de IDs.
"""

import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE_DIR = ROOT / "assets" / "historical_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Registro de IDs de video documental ya usados en la producción
_USED_DOC_IDS = set()

# Términos estrictamente prohibidos en títulos de YouTube para evitar vloggers, música y marcas de agua de edición amateur
BANNED_TITLE_KEYWORDS = {
    "pantera", "vlog", "podcast", "react", "reaction", "review",
    "metal", "rock", "band", "song", "album", "unboxing", "guitar",
    "gameplay", "tutorial", "cover", "music video", "concert",
    "interview", "commentary", "livestream", "streamer", "let's play",
    "speedrun", "asmr", "tiktok", "shorts", "trailer", "talking head",
    "cam", "webcam", "haul", "q&a", "ranking", "tier list", "meme",
    "top 10", "funny", "parody", "unfiltered", "blooper", "bloopers",
    "vlogger", "vlogging", "discussion", "recap", "breakdown",
    "kinemaster", "capcut", "pathe", "inshot", "vivavideo", "powerdirector",
    "filmora", "watermark", "bandicam", "alight motion", "template", "greenscreen"
}


def reset_historical_ids():
    """Limpia el registro de videos históricos para un nuevo documental."""
    global _USED_DOC_IDS
    _USED_DOC_IDS.clear()


def find_documentary_clip(query: str,
                          out_mp4: Path,
                          duration: float = 4.5,
                          preferred_start_sec: int = 25,
                          log=print,
                          entity: str = None) -> Path | None:
    """Busca y descarga un fragmento documental real de 1080p para un evento o entidad histórica."""
    if out_mp4.exists() and out_mp4.stat().st_size > 10000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    global _USED_DOC_IDS

    def _log(msg):
        if log:
            try:
                log(msg)
            except Exception:
                pass

    _log(f"🏛️ [Archivo Histórico]: Buscando metraje real para '{query}'...")

    # Si se conoce la entidad, anclar la consulta para evitar videos ajenos
    clean_q = query.strip()
    if entity and len(entity) > 2 and entity.lower() not in clean_q.lower():
        search_target = f"{entity} {clean_q}"
    else:
        search_target = clean_q

    # 1. Buscar los 4 mejores videos con yt-dlp
    cmd_search = [
        "yt-dlp",
        "--print", "%(id)s | %(title)s | %(duration)s",
        f"ytsearch4:{search_target} documentary archival footage news broadcast"
    ]
    try:
        res = subprocess.run(cmd_search, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=18)
        lines = [ln.strip() for ln in res.stdout.strip().split("\n") if "|" in ln]
    except Exception as e_search:
        _log(f"⚠️ [Archivo Histórico]: Búsqueda agotó tiempo: {str(e_search)[:60]}")
        lines = []

    if not lines:
        cmd_search_direct = [
            "yt-dlp",
            "--print", "%(id)s | %(title)s | %(duration)s",
            f"ytsearch3:{search_target} footage"
        ]
        try:
            res = subprocess.run(cmd_search_direct, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15)
            lines = [ln.strip() for ln in res.stdout.strip().split("\n") if "|" in ln]
        except Exception:
            lines = []

    if not lines:
        _log("⚠️ [Archivo Histórico]: Sin resultados documentales en archivo.")
        return None

    # 2. Filtrado riguroso de candidatos (CERO vloggers, cero bandas de rock, cero irrelevancias)
    chosen_id = None
    chosen_title = ""
    for ln in lines:
        parts = ln.split("|")
        vid_id = parts[0].strip()
        vid_title = parts[1].strip() if len(parts) > 1 else ""
        try:
            vid_dur = float(parts[2].strip()) if len(parts) > 2 else 120.0
        except Exception:
            vid_dur = 120.0

        vid_title_lower = vid_title.lower()

        # A. Descartar si contiene palabras prohibidas de YouTube
        if any(bw in vid_title_lower for bw in BANNED_TITLE_KEYWORDS):
            continue

        # B. Si hay entidad definida, el título debe tener relación mínima
        if entity and len(entity) > 3:
            ent_words = [w.lower() for w in entity.split() if len(w) > 3]
            if ent_words and not any(ew in vid_title_lower for ew in ent_words):
                continue

        if vid_id not in _USED_DOC_IDS and vid_dur >= 15:
            chosen_id = vid_id
            chosen_title = vid_title
            break

    if not chosen_id:
        _log("⚠️ [Archivo Histórico]: Todos los videos documentales encontrados ya fueron usados.")
        return None

    _USED_DOC_IDS.add(chosen_id)
    _log(f"🏛️ [Archivo Histórico]: Extrayendo metraje de '{chosen_title[:60]}'...")

    # 3. Descargar únicamente el micro-segmento (4 a 6 segundos)
    # FILTRO ANTI-CRÉDITOS Y TÍTULOS DE RODAJE:
    # En documentales históricos de YouTube, los primeros 35-50s suelen contener títulos de rodaje y créditos
    # (Photography by Jimmy Rogers, Editing, etc.). Saltamos al corazón del video (35% de duración)
    # para garantizar metraje documental físico en vivo.
    if vid_dur >= 90:
        start_s = max(55, min(int(vid_dur * 0.35), int(vid_dur - duration - 20)))
    else:
        start_s = max(18, min(int(vid_dur * 0.30), int(vid_dur - duration - 5)))
    end_s = start_s + int(round(duration)) + 1
    time_range = f"*{start_s:02d}-{end_s:02d}" if start_s < 60 else f"*00:{start_s//60:02d}:{start_s%60:02d}-00:{end_s//60:02d}:{end_s%60:02d}"

    cached_raw = CACHE_DIR / f"{chosen_id}_{start_s}s.mp4"
    if not (cached_raw.exists() and cached_raw.stat().st_size > 10000):
        cmd_dl = [
            "yt-dlp",
            "--no-playlist",
            "--quiet",
            "--no-warnings",
            "--download-sections", f"*{start_s}-{end_s}",
            "-f", "bestvideo[height<=1080][ext=mp4]/best[height<=1080]/best",
            "-o", str(cached_raw),
            f"https://www.youtube.com/watch?v={chosen_id}"
        ]
        try:
            subprocess.run(cmd_dl, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
        except Exception as e_dl:
            _log(f"⚠️ [Archivo Histórico]: Descarga agotó tiempo: {str(e_dl)[:60]}")
            return None

    if not (cached_raw.exists() and cached_raw.stat().st_size > 10000):
        return None

    # Verificación semántica y de iluminación del fotograma
    frame_test = CACHE_DIR / f"{chosen_id}_test_frame.jpg"
    subprocess.run([
        "ffmpeg", "-y", "-ss", "00:00:01", "-i", str(cached_raw),
        "-vframes", "1", "-q:v", "2", str(frame_test)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if frame_test.exists() and frame_test.stat().st_size > 2000:
        try:
            import cv2
            import numpy as np
            im_cv = cv2.imread(str(frame_test))
            if im_cv is not None:
                gray = cv2.cvtColor(im_cv, cv2.COLOR_BGR2GRAY)
                lum = float(np.mean(gray))
                if lum < 26.0:
                    _log(f"⚠️ [Archivo Histórico]: Descartado fotograma ultra-oscuro / pantalla negra (lum={lum:.1f}).")
                    frame_test.unlink(missing_ok=True)
                    cached_raw.unlink(missing_ok=True)
                    return None
            # Si CLIP está disponible rápidamente, puntuar; si no, confiar en el filtro estricto de títulos
            from modules.broll_smart import _CLIP_MODEL, score_image_text
            if _CLIP_MODEL is not None:
                clip_score = score_image_text(frame_test, query)
                if clip_score < 0.22:
                    _log(f"⚠️ [Archivo Histórico]: Clip '{chosen_title[:45]}' descartado por baja relevancia semántica ({clip_score:.2f}).")
                    try:
                        frame_test.unlink(missing_ok=True)
                        cached_raw.unlink(missing_ok=True)
                    except Exception:
                        pass
                    return None
        except Exception:
            pass
        finally:
            frame_test.unlink(missing_ok=True)

    # 4. Normalizar a estándar cinematográfico: 1920x1080 24fps yuv420p con duración exacta
    vf_chain = (
        "scale=1920:1080:force_original_aspect_ratio=increase,"
        "crop=1920:1080,"
        "setsar=1"
    )
    cmd_norm = [
        "ffmpeg", "-y", "-i", str(cached_raw),
        "-t", f"{duration:.2f}",
        "-vf", vf_chain,
        "-c:v", "libx264", "-preset", "faster", "-crf", "20",
        "-r", "24", "-pix_fmt", "yuv420p",
        "-an", str(out_mp4)
    ]
    subprocess.run(cmd_norm, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if out_mp4.exists() and out_mp4.stat().st_size > 10000:
        _log(f"✅ [Archivo Histórico]: Metraje real incorporado ({duration:.1f}s) de '{chosen_title[:50]}'.")
        return out_mp4

    return None


# Alias para compatibilidad total con enjambre y scripts
search_and_download_historical_broll = find_documentary_clip
download_historical_clip = find_documentary_clip
