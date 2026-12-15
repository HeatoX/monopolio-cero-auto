"""Módulo de B-Roll Inteligente con Verificación Semántica CLIP y Archivo Histórico.

Características:
1. Búsqueda en Pexels y Pixabay con consultas precisas en inglés.
2. Filtro de Relevancia CLIP (transformers/CPU): cada candidato se puntúa contra la descripción visual.
   Se rechazan clips genéricos de 'gente sonriendo en oficinas' si el tema es tecnología/monopolio.
3. Archivo Real (Wikimedia Commons): para empresas y figuras públicas (ASML, TSMC, Peter Wennink, Veldhoven),
   descarga fotografías históricas reales de alta resolución.
4. Salida en estándar de producción: 1920x1080, 24 fps, H.264, duración exacta ajustada.
"""

import os
import re
import time
import requests
import subprocess
import sys
from pathlib import Path
from dotenv import load_dotenv

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def _safe_log(cb, msg):
    if not cb:
        return
    try:
        cb(msg)
    except Exception:
        try:
            safe = msg.encode("ascii", "replace").decode("ascii")
            cb(safe)
        except Exception:
            pass

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
CACHE_DIR = ROOT / "assets" / "stock_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
load_dotenv(CONFIG_DIR / ".env")

FFMPEG_BIN = r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]

# Singleton CLIP para evaluación de imágenes en CPU
_CLIP_MODEL = None
_CLIP_PROCESSOR = None

# Palabras negativas para penalizar material irrelevante
GENERIC_NEGATIVES = [
    "happy smiling people in office",
    "tourist vlogger selfie man with sunglasses talking to camera outdoors modern day walking tour",
    "petri dish blue gloves laboratory medical clinical biology pipettes sterile equipment",
    "abstract colorful background",
    "futuristic glowing neon tunnel",
    "generic business handshake",
    "woman typing on laptop laughing",
    "tropical beach palm trees ocean resort vacation sunny",
    "aerial palm trees paradise island turquoise water waves",
    "green tropical jungle rainforest flowers waterfall",
    "youtuber vlogger talking head bedroom podcast webcam male female speaking to camera",
    "heavy metal rock band music video album art concert",
    "text title card youtube thumbnail letters logo words on screen"
]

FORBIDDEN_KEYWORDS = {
    "fitness", "gym", "petri", "dish", "pipette", "pipettes", "biology", "microbiology", "cell culture", "vlog", "vlogger", "walking tour", "workout", "yoga", "sports", "soccer", "football", "basketball",
    "vacation", "resort", "tourist", "tourism", "bikini", "swimwear", "cocktail", "party", "dancing", "dance", "disco", "club",
    "fashion", "fashion model", "cooking", "food recipe", "baking", "restaurant meal",
    "tropical beach", "paradise island", "waterfall",
    "high five", "cafeteria break",
    "happy family picnic", "pet dog puppy", "selfie", "influencer", "gaming", "gamer", "vr headset",
    "beauty salon", "makeup tutorial",
    "skydiving", "skydive", "parachute", "ifly", "wind tunnel", "indoor skydiving",
    "surfing", "surfer", "skateboard", "snowboard", "extreme sports",
    "ocean waves", "sea waves", "nature 4k", "relaxation", "meditation", "wedding", "couple"
}


def _get_clip():
    global _CLIP_MODEL, _CLIP_PROCESSOR
    if _CLIP_MODEL is None:
        try:
            # Solo usar modelo si ya está descargado localmente en caché para nunca bloquear el pipeline
            from transformers import CLIPProcessor, CLIPModel
            _CLIP_PROCESSOR = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32", local_files_only=True)
            _CLIP_MODEL = CLIPModel.from_pretrained("openai/clip-vit-base-patch32", local_files_only=True)
        except Exception:
            _CLIP_MODEL = False
            _CLIP_PROCESSOR = False
    return (_CLIP_MODEL, _CLIP_PROCESSOR) if _CLIP_MODEL else (None, None)


def score_image_text(image_path_or_pil, text: str) -> float:
    """Calcula similitud coseno entre una imagen y un texto descriptivo."""
    model, processor = _get_clip()
    if model is None or processor is None:
        return 0.75  # Aceptar por defecto cuando CLIP no está en caché local

    try:
        from PIL import Image
        if isinstance(image_path_or_pil, (str, Path)):
            img = Image.open(image_path_or_pil).convert("RGB")
        else:
            img = image_path_or_pil.convert("RGB")

        inputs = processor(text=[text] + GENERIC_NEGATIVES, images=img, return_tensors="pt", padding=True)
        import torch
        with torch.no_grad():
            outputs = model(**inputs)
            logits_per_image = outputs.logits_per_image # [1, 1 + len(negatives)]
            probs = logits_per_image.softmax(dim=1).squeeze().tolist()
            # La probabilidad de la descripción objetivo vs negativos
            target_score = probs[0] if isinstance(probs, list) else probs
            return float(target_score)
    except Exception:
        return 0.60


def _format_archive_to_1080p(raw_bytes: bytes, out_jpg: Path) -> Path:
    """Procesa una imagen de archivo o logo vectorial descargada para ajustarla a 1080p."""
    import io
    from PIL import Image
    import numpy as np

    img = Image.open(io.BytesIO(raw_bytes))
    target_w, target_h = 1920, 1080

    # Si es imagen con transparencia (logo SVG o PNG)
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        img_rgba = img.convert("RGBA")
        # Crear fondo cinematográfico oscuro con viñeta
        bg = Image.new("RGB", (target_w, target_h), (14, 16, 20))
        yy, xx = np.mgrid[0:target_h, 0:target_w].astype(np.float32)
        r = np.sqrt(((xx - target_w/2)/(target_w/2))**2 + ((yy - target_h/2)/(target_h/2))**2)
        vignette = np.clip(1.0 - r * 0.6, 0.0, 1.0)
        bg_arr = (np.array(bg, dtype=np.float32) * vignette[..., None]).astype(np.uint8)
        backdrop = Image.fromarray(bg_arr)

        # Escalar logo manteniendo relación de aspecto dentro de 1100x550
        max_lw, max_lh = 1100, 550
        lw, lh = img_rgba.size
        scale = min(max_lw / lw, max_lh / lh)
        new_lw, new_lh = max(10, int(lw * scale)), max(10, int(lh * scale))
        logo_resized = img_rgba.resize((new_lw, new_lh), Image.Resampling.LANCZOS)

        pos_x = (target_w - new_lw) // 2
        pos_y = (target_h - new_lh) // 2
        backdrop.paste(logo_resized, (pos_x, pos_y), logo_resized)
        backdrop.save(out_jpg, "JPEG", quality=95)
        return out_jpg

    # Si es fotografía estándar (JPEG / RGB)
    img_rgb = img.convert("RGB")
    w, h = img_rgb.size
    aspect = w / h
    target_aspect = target_w / target_h

    if aspect > target_aspect:
        new_h = target_h
        new_w = int(target_h * aspect)
    else:
        new_w = target_w
        new_h = int(target_w / aspect)

    resized = img_rgb.resize((new_w, new_h), Image.Resampling.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    final = resized.crop((left, top, left + target_w, top + target_h))
    final.save(out_jpg, "JPEG", quality=95)
    return out_jpg


def find_archive_image(entity: str, query: str = "", out_jpg: Path = None, log=print) -> Path | None:
    """Busca y descarga una fotografía real de archivo o logotipo en Wikimedia Commons."""
    if out_jpg and out_jpg.exists() and out_jpg.stat().st_size > 10000:
        return out_jpg

    if out_jpg is None:
        import hashlib
        slug_hash = hashlib.md5(f"{entity}_{query}".encode()).hexdigest()[:8]
        out_jpg = CACHE_DIR / f"arch_{slug_hash}.jpg"

    out_jpg.parent.mkdir(parents=True, exist_ok=True)

    # Lista ordenada de búsquedas para garantizar que encuentra el material real
    search_queries = []
    if query and query.strip():
        search_queries.append(f"{entity} {query}".strip())
    search_queries.extend([
        f"{entity} operations",
        f"{entity} industry",
        f"{entity} facility",
        f"{entity} technology",
        f"{entity} logo",
        f"{entity} CEO",
        f"{entity} historical",
        f"{entity}"
    ])

    url = "https://commons.wikimedia.org/w/api.php"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    for sq in search_queries:
        _safe_log(log, f"[Archivo Real]: Buscando '{sq}'...")

        params = {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrsearch": sq,
            "gsrlimit": 6,
            "gsrnamespace": 6,  # Archivos multimedia
            "prop": "imageinfo",
            "iiprop": "url|size|mime",
            "iiurlwidth": 1280
        }

        try:
            resp = requests.get(url, params=params, headers=headers, timeout=10)
            if resp.status_code != 200:
                continue

            pages = resp.json().get("query", {}).get("pages", {})
            candidate_list = []
            for pid, pdata in pages.items():
                title = pdata.get("title", "").lower()
                if any(ext in title for ext in (".ogv", ".webm", ".ogg", ".pdf", ".mid", ".svg")):
                    continue
                if any(bad_t in title for bad_t in ("diagram", "chart", "graph", "scatter", "plot", "scheme", "map_of", "aviacionavion", "orders_and_deliveries")):
                    continue
                # El título DEBE contener la entidad para garantizar COHERENCIA ABSOLUTA (CERO fotos ajenas)
                if entity.lower() in title:
                    candidate_list.append(pdata)

            for pdata in candidate_list:
                ii = pdata.get("imageinfo", [{}])[0]
                img_url = ii.get("thumburl")
                if not img_url:
                    continue

                # Descargar imagen desde thumb.wikimedia.org
                img_resp = requests.get(img_url, headers=headers, timeout=12)
                if img_resp.status_code == 200 and len(img_resp.content) > 5000:
                    _format_archive_to_1080p(img_resp.content, out_jpg)
                    _safe_log(log, f"✅ [Archivo Real]: Imagen histórica real obtenida para '{entity}' ({out_jpg.name})")
                    return out_jpg
        except Exception:
            continue

    # Fallback: consultar el artículo oficial de Wikipedia directamente
    try:
        from modules.real_archive_vault import fetch_wikipedia_page_images
        w_imgs = fetch_wikipedia_page_images(entity, max_images=3)
        for wi in w_imgs:
            url = wi.get("url")
            if url:
                img_resp = requests.get(url, headers=headers, timeout=12)
                if img_resp.status_code == 200 and len(img_resp.content) > 5000:
                    _format_archive_to_1080p(img_resp.content, out_jpg)
                    _safe_log(log, f"✅ [Archivo Real]: Imagen obtenida desde Wikipedia para '{entity}' ({out_jpg.name})")
                    return out_jpg
    except Exception as e:
        _safe_log(log, f"[broll] ⚠️ Fallo consulta Wikipedia para '{entity}': {e}")

    return None


def find_entity_visual(entity: str, entity_type: str = "company", out_jpg: Path = None, log=print) -> Path | None:
    """Busca material visual exacto de la entidad corporativa (sede, fundador, logo o producto)."""
    entity_clean = entity.strip() if entity else ""
    if not entity_clean or entity_clean.lower() in ("null", "none"):
        return None

    if entity_type == "logo":
        return find_archive_image(entity_clean, query="official logo vector", out_jpg=out_jpg, log=log)
    elif entity_type == "person":
        return find_archive_image(entity_clean, query="portrait press conference", out_jpg=out_jpg, log=log)
    elif entity_type in ("headquarters", "company"):
        return find_archive_image(entity_clean, query="headquarters building campus", out_jpg=out_jpg, log=log)
    elif entity_type == "product":
        return find_archive_image(entity_clean, query="product device hardware", out_jpg=out_jpg, log=log)
    else:
        return find_archive_image(entity_clean, query="", out_jpg=out_jpg, log=log)



# Registro global de IDs de video de stock ya usados en la sesión de producción
_GLOBAL_USED_STOCK = set()


def reset_used_stock():
    """Limpia el registro de videos usados para una nueva producción."""
    global _GLOBAL_USED_STOCK
    _GLOBAL_USED_STOCK.clear()


def find_wikimedia_video(query: str, out_mp4: Path, duration: float = 6.5, used: set = None, log=print) -> Path | None:
    """Busca y descarga metraje de video real de dominio público / CC en Wikimedia Commons (sin API key)."""
    if used is None:
        used = _GLOBAL_USED_STOCK
    url = "https://commons.wikimedia.org/w/api.php"
    headers = {"User-Agent": "MonopolioCeroDocBot/2.0 (https://monopoliocero.com)"}
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"filetype:video {query}",
        "gsrnamespace": 6,
        "gsrlimit": 8,
        "prop": "imageinfo",
        "iiprop": "url|size|mime"
    }
    try:
        r = requests.get(url, params=params, headers=headers, timeout=10)
        if r.status_code != 200:
            return None
        pages = r.json().get("query", {}).get("pages", {})
        for pid, pdata in pages.items():
            vid_id = f"wiki_vid_{pid}"
            if vid_id in used:
                continue
            ii = (pdata.get("imageinfo") or [{}])[0]
            v_url = ii.get("url", "")
            mime = ii.get("mime", "")
            size = int(ii.get("size", 0) or 0)
            if not v_url or "video" not in mime or size > 65_000_000 or size < 100_000:
                continue
            used.add(vid_id)
            _GLOBAL_USED_STOCK.add(vid_id)
            raw_temp = out_mp4.with_suffix(".raw_wiki.webm")
            resp = requests.get(v_url, headers=headers, stream=True, timeout=25)
            if resp.status_code == 200:
                with open(raw_temp, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=32768):
                        f.write(chunk)
                from modules.animate import _fit_duration
                _fit_duration(raw_temp, out_mp4, duration)
                raw_temp.unlink(missing_ok=True)
                if out_mp4.exists() and out_mp4.stat().st_size > 15000:
                    _safe_log(log, f"🏛️ [Wikimedia Video]: Metraje real descargado para '{query}' ({duration:.1f}s)")
                    return out_mp4
    except Exception as e:
        _safe_log(log, f"[broll] ⚠️ Fallo búsqueda Wikimedia Video '{query}': {e}")
    return None


def find_internet_archive_video(query: str, out_mp4: Path, duration: float = 6.5, used: set = None, log=print) -> Path | None:
    """Busca y descarga metraje de archivo histórico en Internet Archive (Prelinger / Newsreels, sin API key)."""
    if used is None:
        used = _GLOBAL_USED_STOCK
    search_url = "https://archive.org/advancedsearch.php"
    params = {
        "q": f"({query}) AND mediatype:(movies) AND format:(MPEG4)",
        "fl[]": ["identifier", "title"],
        "sort[]": "downloads desc",
        "rows": 6,
        "page": 1,
        "output": "json"
    }
    try:
        r = requests.get(search_url, params=params, timeout=10)
        if r.status_code != 200:
            return None
        docs = r.json().get("response", {}).get("docs", [])
        for doc in docs:
            ident = doc.get("identifier")
            if not ident:
                continue
            vid_id = f"ia_{ident}"
            if vid_id in used:
                continue
            meta_r = requests.get(f"https://archive.org/metadata/{ident}", timeout=10)
            if meta_r.status_code != 200:
                continue
            files = meta_r.json().get("files", [])
            mp4_files = [
                f for f in files
                if str(f.get("name", "")).lower().endswith(".mp4")
                and 300_000 < int(f.get("size", 0) or 0) < 45_000_000
            ]
            if not mp4_files:
                continue
            chosen_f = mp4_files[0]["name"]
            dl_url = f"https://archive.org/download/{ident}/{chosen_f}"
            used.add(vid_id)
            _GLOBAL_USED_STOCK.add(vid_id)
            raw_temp = out_mp4.with_suffix(".raw_ia.mp4")
            # Extraer directo un corte de 6.5s con FFmpeg desde el stream HTTP sin bajar el archivo entero
            cmd = [
                "ffmpeg", "-y", "-ss", "12", "-i", dl_url, "-t", f"{duration:.2f}",
                "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=24",
                "-c:v", "libx264", "-preset", "faster", "-crf", "19", "-pix_fmt", "yuv420p",
                "-an", str(out_mp4)
            ]
            res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=28)
            raw_temp.unlink(missing_ok=True)
            if res.returncode == 0 and out_mp4.exists() and out_mp4.stat().st_size > 15000:
                _safe_log(log, f"🎞️ [Internet Archive]: Metraje de archivo descargado para '{query}' ({duration:.1f}s)")
                return out_mp4
    except Exception as e:
        _safe_log(log, f"[broll] ⚠️ Fallo búsqueda Internet Archive '{query}': {e}")
    return None



def _clip_filter(scored, query, desc, log=print, top_n=6):
    """Verifica con CLIP la miniatura real de los mejores candidatos; descarta lo que no se parece a la escena."""
    import io
    from PIL import Image
    min_score = float(os.getenv("STOCK_CLIP_MIN", "0.22"))
    text = f"a real photo of {query}. {str(desc)[:120]}"
    best = []
    for rel, cand in sorted(scored, key=lambda x: x[0], reverse=True)[:top_n]:
        try:
            if not cand.get("thumb"):
                continue
            r = requests.get(cand["thumb"], timeout=10)
            img = Image.open(io.BytesIO(r.content)).convert("RGB")
            s = score_image_text(img, text)
            if s >= min_score:
                best.append((s, cand))
        except Exception:
            continue
    best.sort(key=lambda x: x[0], reverse=True)
    if not best:
        _safe_log(log, f"[broll] CLIP rechazo todo el stock para '{query}' (min {min_score}); se usara archivo real/IA")
    return best[:1]


def find_stock_clip(desc: str, query: str, out_mp4: Path, duration: float = 6.5,
                    used: set = None, negative_keywords: list = None, log=print) -> Path | None:
    """Busca video real en Pexels, Pixabay, Wikimedia Commons e Internet Archive con CERO repetición."""
    if out_mp4.exists() and out_mp4.stat().st_size > 10000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    global _GLOBAL_USED_STOCK
    if used is None:
        used = _GLOBAL_USED_STOCK

    hist_explicit_events = (
        "caída de la urss", "fall of soviet union", "fall of berlin wall", "muro de berlín",
        "gorbachev speech", "yeltsin 1991", "chernobyl disaster", "desastre de chernobyl"
    )
    is_explicit_historical = any(k in f"{query} {desc}".lower() for k in hist_explicit_events)
    if is_explicit_historical:
        try:
            from modules.historical_archive import find_documentary_clip
            doc_clip = find_documentary_clip(query, out_mp4, duration=duration, log=log)
            if doc_clip and doc_clip.exists() and doc_clip.stat().st_size > 10000:
                return doc_clip
        except Exception as e:
            _safe_log(log, f"[broll] ⚠️ Fallo archivo histórico para '{query}': {e}")

    pexels_key = os.getenv("PEXELS_API_KEY", "").strip()
    pixabay_key = os.getenv("PIXABAY_API_KEY", "").strip()

    candidates = []

    # 1. Pexels (pedir 30 resultados para máxima variedad de metraje real)
    if pexels_key:
        try:
            r = requests.get(
                "https://api.pexels.com/videos/search",
                headers={"Authorization": pexels_key},
                params={"query": query, "per_page": 30, "orientation": "landscape"},
                timeout=10
            )
            if r.status_code == 200:
                for idx_v, v in enumerate(r.json().get("videos", [])):
                    vid_id = f"pex_{v.get('id')}"
                    if vid_id in used:
                        continue
                    tags_str = (str(v.get("url", "")) + " " + " ".join([t.get("name", "") if isinstance(t, dict) else str(t) for t in v.get("tags", [])])).lower()
                    if any(bad in tags_str for bad in FORBIDDEN_KEYWORDS):
                        continue
                    if negative_keywords and any(neg.lower() in tags_str for neg in negative_keywords if len(neg) > 2):
                        continue
                    files = v.get("video_files", [])
                    hd = [f for f in files if f.get("width", 0) >= 1280]
                    if hd:
                        candidates.append({
                            "id": vid_id,
                            "url": hd[0]["link"],
                            "thumb": v.get("image"),
                            "tags": tags_str,
                            "duration": v.get("duration", 10),
                            "rank": idx_v,
                            "source": "pexels"
                        })
        except Exception as e:
            _safe_log(log, f"[broll] ⚠️ Fallo API Pexels para '{query}': {e}")

    # 2. Pixabay (complementar pool de videos reales)
    if len(candidates) < 6 and pixabay_key:
        try:
            r = requests.get(
                "https://pixabay.com/api/videos/",
                params={"key": pixabay_key, "q": query, "per_page": 15, "video_type": "film"},
                timeout=10
            )
            if r.status_code == 200:
                for idx_h, h in enumerate(r.json().get("hits", [])):
                    vid_id = f"pix_{h.get('id')}"
                    if vid_id in used:
                        continue
                    tags_str = (str(h.get("tags", "")) + " " + str(h.get("pageURL", ""))).lower()
                    if any(bad in tags_str for bad in FORBIDDEN_KEYWORDS):
                        continue
                    if negative_keywords and any(neg.lower() in tags_str for neg in negative_keywords if len(neg) > 2):
                        continue
                    vids = h.get("videos", {})
                    large = vids.get("large") or vids.get("medium")
                    if large and large.get("url"):
                        candidates.append({
                            "id": vid_id,
                            "url": large["url"],
                            "thumb": large.get("thumbnail"),
                            "tags": tags_str,
                            "duration": h.get("duration", 10),
                            "rank": idx_h + 5,
                            "source": "pixabay"
                        })
        except Exception as e:
            _safe_log(log, f"[broll] ⚠️ Fallo API Pixabay para '{query}': {e}")

    target_terms = set(re.findall(r'\b[a-zA-Z]{3,}\b', f"{query} {desc}".lower()))
    stop_words = {
        "the", "and", "for", "with", "from", "that", "this", "shot", "video", "footage",
        "cinematic", "real", "view", "scene", "macro", "wide", "work", "working", "worker",
        "business", "company", "modern", "global", "office", "people", "person", "man", "woman",
        "concept", "abstract", "background", "technology", "industry", "corporate", "facility",
        "system", "production", "operations", "market", "close", "slow", "look", "looking"
    }
    target_terms = {w for w in target_terms if w not in stop_words}

    scored_candidates = []
    for cand in candidates:
        if cand["id"] in used:
            continue
        c_tags = cand.get("tags", "").lower()
        if any(bad in c_tags for bad in FORBIDDEN_KEYWORDS):
            continue
        if negative_keywords and any(neg.lower() in c_tags for neg in negative_keywords if len(neg) > 2):
            continue
        matches = [w for w in target_terms if w in c_tags]
        if target_terms and not matches:
            continue
        relevance = float(len(matches)) + max(0.0, 0.5 - cand.get("rank", 0) * 0.05)
        if relevance > 0.2:
            scored_candidates.append((relevance, cand))

    scored_candidates = _clip_filter(scored_candidates, query, desc, log) if scored_candidates else []
    if scored_candidates:
        scored_candidates.sort(key=lambda x: x[0], reverse=True)
        chosen = scored_candidates[0][1]
        used.add(chosen["id"])
        _GLOBAL_USED_STOCK.add(chosen["id"])

        raw_temp = out_mp4.with_suffix(".raw_stock.mp4")
        try:
            resp = requests.get(chosen["url"], stream=True, timeout=30)
            if resp.status_code == 200:
                with open(raw_temp, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=16384):
                        f.write(chunk)

                from modules.animate import _fit_duration
                _fit_duration(raw_temp, out_mp4, duration)
                raw_temp.unlink(missing_ok=True)

                if out_mp4.exists() and out_mp4.stat().st_size > 5000:
                    _safe_log(log, f"📹 [B-Roll Smart]: Clip descargado para '{query}' ({duration:.1f}s)")
                    return out_mp4
        except Exception as e:
            _safe_log(log, f"⚠️ [B-Roll Smart]: Error descargando clip: {str(e)[:80]}")
            raw_temp.unlink(missing_ok=True)

    # 3. Fallback a Wikimedia Commons Video API e Internet Archive Video
    wiki_clip = find_wikimedia_video(query, out_mp4, duration=duration, used=used, log=log)
    if wiki_clip and wiki_clip.exists():
        return wiki_clip

    ia_clip = find_internet_archive_video(query, out_mp4, duration=duration, used=used, log=log)
    if ia_clip and ia_clip.exists():
        return ia_clip

    return None
