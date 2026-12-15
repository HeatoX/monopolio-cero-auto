"""Módulo de Stock Footage — Descarga B-Roll real de Pexels y Pixabay.

Busca clips de video cortos (5-15s) relacionados con cada escena del documental.
Los mezcla con el Parallax 2.5D para replicar el estilo MagnatesMedia:
- Establishing shots (ciudades, fábricas, oficinas)
- B-roll temático (tecnología, dinero, tribunales, multitudes)
- Transiciones con footage real entre escenas de parallax

APIs utilizadas (GRATIS):
- Pexels Video API (200 req/hora, HD, sin atribución obligatoria)
- Pixabay Video API (respaldo, 100 req/min)
"""

import os
import requests
import subprocess
import time
from pathlib import Path
from modules.asset_tracker import tracker
from modules.resilience import retry_download

_USED_STOCK_URLS: set = set()

FFMPEG_BIN = r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]

CONFIG_DIR = Path(__file__).resolve().parents[1] / "config"


def _get_pexels_key() -> str:
    from dotenv import load_dotenv
    load_dotenv(CONFIG_DIR / ".env")
    return os.getenv("PEXELS_API_KEY", "")


def _get_pixabay_key() -> str:
    from dotenv import load_dotenv
    load_dotenv(CONFIG_DIR / ".env")
    return os.getenv("PIXABAY_API_KEY", "")


# ---------------------------------------------------------------
# Traducción de keywords de escena a queries de búsqueda en inglés
# ---------------------------------------------------------------

_KEYWORD_MAP = {
    "tecnología": "technology circuit board",
    "fábrica": "factory industrial",
    "oficina": "office corporate",
    "dinero": "money cash bills",
    "tribunal": "courtroom justice",
    "ciudad": "city skyline aerial",
    "multitud": "crowd people protest",
    "chip": "microchip semiconductor",
    "laboratorio": "laboratory science",
    "guerra": "military defense",
    "bolsa": "stock market trading",
    "computadora": "computer data center",
    "satélite": "satellite space",
    "explosión": "explosion fire",
    "reunión": "business meeting boardroom",
    "prensa": "press conference media",
    "manifestación": "protest demonstration",
    "noche": "night city lights",
    "lluvia": "rain dark moody",
    "vigilancia": "surveillance camera security",
}


def _build_search_query(scene: dict) -> str:
    """Construye una query de búsqueda en inglés a partir de la descripción visual de la escena."""
    visual = scene.get("visual_description", "") or scene.get("prompt_flux", "")
    stock_q = scene.get("stock_search_query", "")
    if stock_q:
        return stock_q

    # Extraer keywords del texto visual
    words = visual.lower().split()
    query_parts = []
    for esp, eng in _KEYWORD_MAP.items():
        if esp in visual.lower():
            query_parts.append(eng)
    if not query_parts:
        # Usar las primeras 4 palabras significativas
        skip = {"a", "an", "the", "de", "del", "la", "el", "en", "con", "y", "un", "una", "los", "las", "que", "por"}
        meaningful = [w for w in words if w not in skip and len(w) > 3][:4]
        query_parts = meaningful if meaningful else ["cinematic documentary"]

    return " ".join(query_parts[:3])


# ---------------------------------------------------------------
# Búsqueda y descarga de videos
# ---------------------------------------------------------------

_DOC_STOCK_FILLER = {
    "the", "and", "for", "with", "from", "into", "over", "under", "shot", "shots", "cinematic", "documentary",
    "dramatic", "footage", "video", "real", "scene", "aerial", "close", "wide", "dark", "moody", "view",
}
_DOC_STOCK_FORBIDDEN = {
    "selfie", "vlog", "vlogger", "fitness", "workout", "yoga", "wedding", "party", "dancing", "bikini",
    "beach", "vacation", "tourism", "cooking", "makeup", "fashion", "gamer", "petri", "cartoon", "meme",
}


def _score_stock_candidate(query: str, cand_text: str) -> tuple[int, bool]:
    """Evalúa cuántos términos reales (no relleno) coinciden y rechaza stock de estilo de vida genérico."""
    import re
    txt = str(cand_text or "").lower()
    q_terms = [w for w in re.findall(r"[a-zA-Z]{3,}", str(query or "").lower()) if w not in _DOC_STOCK_FILLER]
    if not q_terms:
        return 0, False
    if any(fw in txt and fw not in q_terms for fw in _DOC_STOCK_FORBIDDEN):
        return 0, False
    hits = sum(1 for t in q_terms if re.search(rf"\b{re.escape(t[:5])}", txt))
    min_req = 2 if len(q_terms) >= 2 else 1
    return hits, hits >= min_req


def search_pexels_video(query: str, min_duration: int = 5, max_duration: int = 30,
                        orientation: str = "landscape") -> dict | None:
    """Busca un video en Pexels estrictamente relevante para la escena (cero coincidencias de 1 palabra genérica)."""
    api_key = _get_pexels_key()
    if not api_key:
        return None

    try:
        resp = requests.get(
            "https://api.pexels.com/videos/search",
            headers={"Authorization": api_key},
            params={
                "query": query,
                "per_page": 15,
                "orientation": orientation,
                "size": "medium",
            },
            timeout=15
        )
        if resp.status_code != 200:
            print(f"[stock] Pexels error: {resp.status_code}")
            return None

        data = resp.json()
        videos = data.get("videos", [])

        scored = []
        for v in videos:
            vid_id = str(v.get("id"))
            if vid_id in _USED_STOCK_URLS or tracker.is_used(f"pexels_{vid_id}"):
                continue
            dur = v.get("duration", 0)
            if not (min_duration <= dur <= max_duration):
                continue
            slug = str(v.get("url", "")).lower().replace("-", " ")
            hits, ok = _score_stock_candidate(query, slug)
            if ok:
                scored.append((hits, v))

        if not scored:
            return None

        scored.sort(key=lambda x: x[0], reverse=True)
        video = scored[0][1]
        hd_files = [f for f in video.get("video_files", [])
                    if f.get("quality") == "hd" and f.get("width", 0) >= 1280]
        if not hd_files:
            hd_files = video.get("video_files", [])

        if not hd_files:
            return None

        # Preferir 1920x1080
        best = sorted(hd_files, key=lambda f: abs(f.get("width", 0) - 1920))
        chosen_url = best[0]["link"]
        _USED_STOCK_URLS.add(str(video.get("id")))
        _USED_STOCK_URLS.add(chosen_url)
        tracker.register(f"pexels_{video.get('id')}", 'stock_url')
        tracker.register_search(query, "stock")
        return {
            "url": chosen_url,
            "width": best[0].get("width", 1920),
            "height": best[0].get("height", 1080),
            "duration": video.get("duration", 10),
            "source": "pexels",
            "attribution": video.get("user", {}).get("name", "Pexels"),
            "query": query
        }
    except Exception as e:
        print(f"[stock] Pexels search error: {str(e)[:100]}")
        return None


def search_pixabay_video(query: str, min_duration: int = 5) -> dict | None:
    """Busca video en Pixabay como respaldo."""
    api_key = _get_pixabay_key()
    if not api_key:
        return None

    try:
        resp = requests.get(
            "https://pixabay.com/api/videos/",
            params={
                "key": api_key,
                "q": query,
                "per_page": 5,
                "video_type": "film",
            },
            timeout=15
        )
        if resp.status_code != 200:
            return None

        scored_hits = []
        for h in resp.json().get("hits", []):
            hid = str(h.get("id"))
            if hid in _USED_STOCK_URLS or tracker.is_used(f"pixabay_{hid}"):
                continue
            hits, ok = _score_stock_candidate(query, h.get("tags", ""))
            if ok:
                scored_hits.append((hits, h))
        if not scored_hits:
            return None
        scored_hits.sort(key=lambda x: x[0], reverse=True)
        video = scored_hits[0][1]
        large = video.get("videos", {}).get("large", {})
        if not large.get("url"):
            large = video.get("videos", {}).get("medium", {})

        chosen_url = large.get("url", "")
        _USED_STOCK_URLS.add(str(video.get("id")))
        _USED_STOCK_URLS.add(chosen_url)
        tracker.register(f"pixabay_{video.get('id')}", 'stock_url')

        return {
            "url": chosen_url,
            "width": large.get("width", 1920),
            "height": large.get("height", 1080),
            "duration": video.get("duration", 10),
            "source": "pixabay",
            "attribution": video.get("user", "Pixabay"),
            "query": query
        }
    except Exception as e:
        print(f"[stock] Pixabay error: {str(e)[:100]}")
        return None


@retry_download(attempts=3)
def download_and_trim(video_info: dict, output_path: Path,
                      target_duration: float = 5.0, start_offset: float = 0.0) -> bool:
    """Descarga un clip de stock y lo recorta/reformatea a 1920x1080 H.264."""
    url = video_info.get("url", "")
    if not url:
        return False

    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp_raw = output_path.with_suffix(".stock_raw.mp4")

    try:
        # Descargar
        r = requests.get(url, stream=True, timeout=60)
        if r.status_code != 200:
            print(f"[stock] ⚠️ Error HTTP {r.status_code} al descargar clip: {url}")
            return False
        with open(temp_raw, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)

        # Recortar y reformatear
        src_dur = video_info.get("duration", 30)
        # Empezar al 20% del clip para evitar intros aburridas
        ss = min(start_offset or src_dur * 0.2, max(0, src_dur - target_duration - 1))

        cmd = [
            "ffmpeg", "-y",
            "-ss", f"{ss:.1f}",
            "-i", str(temp_raw),
            "-t", f"{target_duration:.1f}",
            "-vf", (
                "scale=1920:1080:force_original_aspect_ratio=increase,"
                "crop=1920:1080,"
                "eq=contrast=1.1:brightness=-0.02:saturation=0.85,"
                "noise=alls=4:allf=t+u"
            ),
            "-c:v", "libx264", "-preset", "faster", "-crf", "20",
            "-r", "24", "-pix_fmt", "yuv420p",
            "-an",  # Sin audio (lo ponemos nosotros)
            str(output_path)
        ]
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)

        # Limpiar temporal
        try:
            temp_raw.unlink(missing_ok=True)
        except Exception:
            pass

        if res.returncode == 0 and output_path.exists() and output_path.stat().st_size > 5000:
            tracker.register(output_path, 'stock')
            print(f"[stock] ✅ B-roll descargado: {video_info['query']} ({video_info['source']}) → {target_duration:.0f}s")
            return True
        else:
            print(f"[stock] ⚠️ FFmpeg error: {res.stderr[:200]}")
            return False

    except (ConnectionError, TimeoutError, OSError) as e:
        print(f"[stock] ⚠️ Error de conexión descargando clip ({url}): {e}")
        raise
    except Exception as e:
        print(f"[stock] ⚠️ Error descargando/procesando clip: {str(e)[:150]}")
        return False


# ---------------------------------------------------------------
# Función principal: obtener B-roll para una escena
# ---------------------------------------------------------------

def get_broll_for_scene(scene: dict, output_path: Path,
                        target_duration: float = 5.0,
                        cache_dir: Path = None) -> Path | None:
    """Busca y descarga B-roll relevante para una escena del documental.

    Retorna el Path del clip descargado, o None si no se encontró nada.
    """
    query = _build_search_query(scene)

    # Cache check
    if cache_dir:
        cached = cache_dir / f"broll_{scene.get('id', 0):03d}.mp4"
        if cached.exists() and cached.stat().st_size > 5000:
            return cached
        output_path = cached
        output_path.parent.mkdir(parents=True, exist_ok=True)

    # Intentar Pexels primero; si no existe coincidencia estricta, intentar Pixabay.
    # PROHIBIDO reemplazar escenas únicas del documental por stock genérico ("corporate business", etc.)
    info = search_pexels_video(query)
    if not info:
        info = search_pixabay_video(query)

    if not info:
        return None

    # Descargar y recortar
    success = download_and_trim(info, output_path, target_duration=target_duration)
    return output_path if success else None


def fetch_broll_batch(scenes: list[dict], work_dir: Path,
                      duration_per_scene: float = 5.0,
                      max_broll: int = 5,
                      log_callback=None) -> dict[int, Path]:
    """Descarga B-roll REAL ÚNICAMENTE para escenas genuinamente filmables (entornos reales modernos),
    preservando intacto el Parallax 2.5D de Flux en escenas históricas, científicas, cósmicas o de protagonistas."""
    broll_dir = work_dir / "broll"
    broll_dir.mkdir(parents=True, exist_ok=True)

    # Términos que indican escenas que JAMÁS debe pisar stock genérico
    unique_blockers = (
        "ancient", "medieval", "century", "pharaoh", "roman", "black hole", "event horizon", "quantum",
        "atom", "molecule", "petrified", "calcified", "natron", "fossil", "dinosaur", "neutron", "supernova",
        "nebula", "big bang", "portrait", "scientist", "executive", "founder", "microscope", "virus", "dna",
        "antimatter", "spacecraft", "voyager", "james webb", "tomb", "artifact", "antiguo", "faraón", "átomo",
        "petrificado", "calcificado", "agujero negro", "célula", "neurona",
    )
    establishing_keywords = [
        "skyline", "aerial city", "factory interior", "assembly line", "trading floor",
        "server room", "data center", "cargo ship", "highway traffic", "volcano", "glacier",
        "ocean waves", "rainforest", "observatory dome", "laboratory robotics",
    ]
    priority_list = []
    for i, sc in enumerate(scenes):
        if i == 0:
            continue  # El plano 1 héroe conserva siempre su visual exacto
        visual = (sc.get("visual_description", "") + " " + sc.get("prompt_flux", "") + " " + sc.get("stock_search_query", "")).lower()
        if any(ub in visual for ub in unique_blockers):
            continue
        if sc.get("stock_search_query") or any(kw in visual for kw in establishing_keywords):
            priority_list.append(i)
        if len(priority_list) >= max_broll:
            break

    results = {}
    fetched = 0
    for idx in priority_list:
        if idx >= len(scenes):
            continue
        sc = scenes[idx]
        out = broll_dir / f"broll_{sc.get('id', idx+1):03d}.mp4"

        if out.exists() and out.stat().st_size > 5000:
            results[sc.get("id", idx + 1)] = out
            fetched += 1
            continue

        if log_callback and fetched % 3 == 0:
            log_callback(f"📹 Descargando B-roll real: escena {sc.get('id', idx+1)} ({fetched+1}/{len(priority_list)})...")

        clip = get_broll_for_scene(sc, out, target_duration=duration_per_scene, cache_dir=broll_dir)
        if clip:
            results[sc.get("id", idx + 1)] = clip
            fetched += 1

        # Rate limiting (200 req/hora = ~1 req cada 18s, pero ser conservador)
        time.sleep(2)

    if log_callback and fetched > 0:
        log_callback(f"📹 B-roll real descargado: {fetched} clips de stock footage (Pexels/Pixabay)")

    return results
