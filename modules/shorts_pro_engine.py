"""Suite de Producción Profesional de YouTube Shorts (9:16) — MONOPOLIO CERO.

Arquitectura de Alta Retención:
1. Duración estricta de 45 a 52 segundos (< 60s garantizado).
2. Pacing de micro-cortes hiper-dinámico: 14 a 18 planos (2.0s a 3.5s por corte).
3. Visuales nativos verticales (1080x1920):
   - Planos cinematográficos 9:16 (Flux / Archivo histórico).
   - Tarjetas de Prensa Vertical 3D con resaltador amarillo animado.
   - Dossiers Forenses Confidenciales con barras de censura.
   - Contadores numéricos gigantes animados (Stat Slams).
   - Badges adhesivos MagnatesMedia con tipografía de impacto.
4. Subtítulos dinámicos en la 'Zona Segura' (Safe Zone: libre de interfaz de YouTube Shorts).
5. Diseño sonoro Foley profesional: Braams, Whooshes, Teletipos, Papel y Sub-drops.
6. Banda sonora tensa con sidechain ducking bajo la locución (-14 LUFS).
7. Kit de Entrega Completo:
   - SHORT.mp4 (1080x1920)
   - MINIATURA_SHORT.jpg (1080x1920)
   - FICHA_YOUTUBE_COPIAR.txt
   - SUBIR_A_YOUTUBE.md
   - SUBTITULOS_SHORT.srt
   - GUION_SHORT.txt
"""

import os
import re
import sys
import json
import time
import shutil
import random
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageOps
import numpy as np

from modules.editorial_integrity import sanitize_press_item, HOUSE_MASTHEAD

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parents[1]
FONTS_DIR = ROOT / "assets" / "fonts"
WIN_FONTS_DIR = Path("C:/Windows/Fonts")
SFX_DIR = ROOT / "assets" / "sfx"
MUSIC_DIR = ROOT / "assets" / "music_library"

W, H = 1080, 1920
FPS = 30


def _get_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        FONTS_DIR / name,
        WIN_FONTS_DIR / name,
        FONTS_DIR / "Montserrat-Bold.ttf",
        FONTS_DIR / "BebasNeue.ttf",
        FONTS_DIR / "Montserrat.ttf",
        FONTS_DIR / "Montserrat-Regular.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        WIN_FONTS_DIR / "arialbd.ttf",
        WIN_FONTS_DIR / "arial.ttf",
        WIN_FONTS_DIR / "segoeuib.ttf",
        WIN_FONTS_DIR / "segoeui.ttf",
        WIN_FONTS_DIR / "calibrib.ttf",
        WIN_FONTS_DIR / "calibri.ttf",
    ]
    for c in candidates:
        if c.exists():
            try:
                return ImageFont.truetype(str(c), size)
            except Exception:
                continue
    try:
        return ImageFont.truetype("arial.ttf", size)
    except Exception:
        pass
    return ImageFont.load_default()


def _log(cb, msg, pct=None):
    if not cb:
        return
    try:
        if pct is not None:
            try:
                cb(msg, pct)
            except TypeError:
                cb(msg)
        else:
            cb(msg)
    except Exception:
        try:
            safe = msg.encode("ascii", "replace").decode("ascii")
            if pct is not None:
                cb(safe, pct)
            else:
                cb(safe)
        except Exception as _e:
            print(f"[shorts] Error: {_e}")


def _prepare_bg_image(bg_source=None, darken=0.38, blur_radius=0) -> Image.Image:
    """Prepara un lienzo vertical HD 1080x1920 cinematográfico a partir de una foto de archivo,
    un fotograma de video real o un gradiente enriquecido con textura. GARANTÍA DE CERO NEGRO PLANO."""
    img = None
    if bg_source and Path(bg_source).exists():
        p = Path(bg_source)
        if p.suffix.lower() in ('.mp4', '.mov', '.webm', '.mkv'):
            tmp_frame = p.with_suffix(f".tmp_bg_{os.getpid()}_{random.randint(100,999)}.jpg")
            cmd = ['ffmpeg', '-y', '-ss', '00:00:01', '-i', str(p), '-vframes', '1', '-q:v', '2', str(tmp_frame)]
            try:
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
            except Exception as _e:
                print(f"[shorts] Warning: frame extract timeout or error: {_e}")
            if tmp_frame.exists():
                try:
                    img = Image.open(tmp_frame).convert('RGB')
                except Exception as _e:
                    print(f"[shorts] Error: {_e}")
                finally:
                    tmp_frame.unlink(missing_ok=True)
        elif p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp'):
            try:
                img = Image.open(p).convert('RGB')
            except Exception:
                img = None

    if img is None:
        # Fondo noir cinematográfico con textura (NO negro plano vacío)
        base = Image.new('RGB', (W, H), (20, 24, 32))
        img = base

    # Reencuadre vertical inteligente (Fill & Center Crop a 1080x1920)
    w, h = img.size
    aspect = w / h
    target_aspect = W / H
    if aspect > target_aspect:
        new_h = H
        new_w = max(W, int(H * aspect))
    else:
        new_w = W
        new_h = max(H, int(W / aspect))

    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    left = (new_w - W) // 2
    top = (new_h - H) // 2
    cropped = resized.crop((left, top, left + W, top + H))

    if blur_radius > 0:
        cropped = cropped.filter(ImageFilter.GaussianBlur(blur_radius))

    # Viñeta radial profunda para centrar el contraste
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2)/(H/2))**2)
    vignette = np.clip(1.0 - r * 0.55, 0.20, 1.0)[..., None]

    arr = (np.array(cropped, dtype=np.float32) * darken * vignette).astype(np.uint8)
    return Image.fromarray(arr)


def render_vertical_stock_clip(video_path: Path, out_mp4: Path, duration: float) -> Path:
    """Adapta un video de stock real a formato vertical 9:16 (1080x1920) con recorte inteligente y color grading."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    vf = (
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920:(iw-1080)/2:(ih-1920)/2,"
        "eq=contrast=1.12:brightness=-0.02:saturation=0.92"
    )
    cmd = [
        "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(video_path),
        "-vf", vf, "-t", f"{duration:.2f}",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "19",
        "-pix_fmt", "yuv420p", "-r", "24", "-an",
        str(out_mp4)
    ]
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=max(60, int(duration * 20)))
    except Exception as _e:
        print(f"[shorts] Warning: render_vertical_stock_clip timeout/error: {_e}")
    return out_mp4


# ═════════════════════════════════════════════════════════════════════════════
# MOTOR DE MOVIMIENTO REAL PARA SHORTS
# Prioridad por plano real_video:
#   Gancho (plano 1): Runway imagen->video de la escena exacta -> stock específico -> Ken Burns
#   Resto:            stock específico de la escena (Pexels/Pixabay, vertical) -> Runway -> Ken Burns
# Registro persistente de clips usados: ningún clip de stock se repite entre Shorts.
# ═════════════════════════════════════════════════════════════════════════════
_SHORTS_STOCK_REGISTRY = Path(__file__).resolve().parents[1] / "work" / "shorts_used_stock.json"
_RUNWAY_RUNTIME_DISABLED = {"flag": False}

_STOCK_FILLER = {
    "the", "and", "for", "with", "from", "that", "this", "into", "onto", "over", "under", "inside", "showing",
    "shot", "shots", "video", "footage", "cinematic", "dramatic", "dynamic", "real", "realistic", "view", "scene",
    "macro", "close", "closeup", "extreme", "wide", "angle", "slow", "motion", "high", "impact", "opening", "hook",
    "photo", "photograph", "archival", "official", "verified", "floating", "card", "layout", "sleek", "analytical",
    "dark", "moody", "lighting", "light", "style", "shadows", "background", "concept", "abstract", "vertical",
    "documentary", "film", "still", "broll", "roll", "heavily", "very", "huge", "massive", "secret", "hidden",
}


def _load_shorts_stock_registry() -> set:
    try:
        if _SHORTS_STOCK_REGISTRY.exists():
            return set(json.loads(_SHORTS_STOCK_REGISTRY.read_text(encoding="utf-8")))
    except Exception:
        pass
    return set()


def _save_shorts_stock_registry(used: set) -> None:
    try:
        _SHORTS_STOCK_REGISTRY.parent.mkdir(parents=True, exist_ok=True)
        _SHORTS_STOCK_REGISTRY.write_text(json.dumps(sorted(used)), encoding="utf-8")
    except Exception:
        pass


def _heuristic_stock_queries(desc: str) -> list:
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z\-]{2,}", str(desc or "")) if w.lower() not in _STOCK_FILLER]
    qs = []
    if len(words) >= 2:
        qs.append(" ".join(words[-2:]))
        qs.append(" ".join(words[:2]))
    if words:
        qs.append(words[-1])
    seen, out = set(), []
    for q in qs:
        if q.lower() not in seen:
            seen.add(q.lower())
            out.append(q)
    return out


def _ensure_stock_queries(short_data: dict, topic_title: str, log_callback=None) -> bool:
    """Asigna a cada plano real_video 3 búsquedas de stock concretas y filmables (cacheadas en short_data.json)."""
    shots = short_data.get("shots") or []
    need = [s for s in shots if isinstance(s, dict) and not s.get("stock_queries")
            and s.get("type") in ("real_video", "stock_vertical", None)]
    if not need:
        return False
    mapping = {}
    try:
        from modules.script import generate_gemini_content, safe_json_loads
        listing = "\n".join(f'{s.get("i")}: {s.get("desc", "")}' for s in need)
        prompt = f"""You are a stock-footage researcher for a vertical YouTube Short about: "{topic_title}".
For EACH shot below, write 3 Pexels video search queries (1 to 3 English words each).
Rules:
- Describe CONCRETE, FILMABLE physical things that would be visible in that exact scene (objects, places, actions).
- NO brand names, NO person names, NO abstract words (power, secret, empire, conspiracy).
- Order from most specific to most generic, all still matching the scene.
Shots:
{listing}
Return ONLY JSON: {{"shots": [{{"i": 1, "queries": ["bank vault door", "diamonds", "security laser"]}}]}}"""
        resp = generate_gemini_content(contents=prompt, json_mode=True, temperature=0.3)
        data = safe_json_loads(resp.text)
        items = data.get("shots", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
        for it in items:
            try:
                mapping[int(it.get("i"))] = [str(q).strip() for q in it.get("queries", []) if str(q).strip()]
            except Exception:
                continue
    except Exception as e:
        _log(log_callback, f"⚠️ [Motion]: Gemini no generó búsquedas de stock ({str(e)[:80]}); uso heurística.")
    for s in need:
        try:
            key = int(s.get("i"))
        except Exception:
            key = -1
        s["stock_queries"] = (mapping.get(key) or _heuristic_stock_queries(s.get("desc", "")))[:3]
    return True


def _probe_media_duration(p: Path) -> float:
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                            "-of", "default=noprint_wrappers=1:nokey=1", str(p)],
                           capture_output=True, text=True, timeout=15)
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def _fit_vertical_motion(src: Path, dst: Path, duration: float) -> bool:
    """Adapta un clip de video real a 1080x1920 con la duración exacta del plano (sin bucles visibles)."""
    src_d = _probe_media_duration(src)
    if src_d <= 0.5:
        return False
    grade = ("scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
             "eq=contrast=1.11:brightness=-0.02:saturation=1.10,unsharp=5:5:0.70,vignette=PI/6")
    pre = []
    if src_d >= duration - 0.05:
        offset = min(1.2, max(0.0, (src_d - duration) * 0.25))
        pre = ["-ss", f"{offset:.2f}"]
        vf = grade
    else:
        k = min(1.45, duration / src_d)
        pad = max(0.0, duration - src_d * k)
        vf = f"setpts={k:.4f}*PTS,{grade}"
        if pad > 0.01:
            vf += f",tpad=stop_mode=clone:stop_duration={pad:.3f}"
    cmd = ["ffmpeg", "-y", *pre, "-i", str(src), "-vf", vf, "-t", f"{duration:.3f}",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), "-an", str(dst)]
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=max(45, int(duration * 15)))
    except Exception as _e:
        print(f"[shorts] Warning: _fit_vertical_motion timeout/error: {_e}")
    return dst.exists() and dst.stat().st_size > 10000


def _term_hit(term: str, text: str) -> bool:
    t = term.lower()
    stem = t[:-1] if t.endswith("s") and len(t) > 4 else t
    return stem in text


_EXACT_AI_VISUAL_TRIGGERS = (
    "lake natron", "lago natron", "petrified", "petrificado", "calcified", "calcificado", "mummified",
    "blood-red", "blood red", "sodium carbonate", "nick brandt", "calcified feathers", "dead bird",
    "skeletal remains", "black hole", "event horizon", "antimatter", "quantum", "angstrom", "subatomic",
    "atom ", "atoms", "molecule", "molecular", "graphene", "neutron star", "supernova", "nebula",
    "big bang", "exoplanet", "dark matter", "wormhole", "relativity", "time dilation", "dinosaur",
    "fossil", "mariana trench", "bioluminescent", "superconductor", "levitat", "magma chamber",
    "nanobot", "virus", "neuron", "synapse", "pyramid interior", "pharaoh", "ancient roman", "medieval",
    "soviet experiment", "chernobyl core", "spacecraft", "voyager probe", "james webb", "asteroid",
)

_STOCK_OFFTOPIC_WORDS = {
    "selfie", "vlog", "vlogger", "fitness", "workout", "yoga", "wedding", "party", "dancing", "bikini",
    "vacation", "tourism", "cooking", "makeup", "fashion", "gamer", "smiling woman", "smiling man",
    "happy family", "pet dog", "puppy", "cocktail", "resort", "cartoon", "anime", "illustration",
}


def _needs_exact_ai_visual(scene_desc: str, topic_title: str = "", sh: dict = None) -> bool:
    """Detecta si el plano exige una escena específica/imposible/científica o única que NUNCA existe en stock libre."""
    if isinstance(sh, dict) and str(sh.get("visual_mode") or "").lower() == "ai_exact":
        return True
    blob = f"{scene_desc} {topic_title}".lower()
    if any(k in blob for k in _EXACT_AI_VISUAL_TRIGGERS):
        return True
    if isinstance(sh, dict):
        sq = " ".join(str(x) for x in (sh.get("stock_queries") or [])).lower()
        if any(k in sq for k in _EXACT_AI_VISUAL_TRIGGERS):
            return True
    return False


def fetch_vertical_stock_source(queries: list, out_src: Path, used: set, log_callback=None) -> str | None:
    """Descarga un clip de stock REAL estrictamente relevante (mínimo 2 términos coincidentes en consultas
    compuestas y rechazo de videos de relleno/estilo de vida). Si no hay coincidencia real, devuelve None."""
    import requests
    pexels_key = os.getenv("PEXELS_API_KEY", "").strip()
    pixabay_key = os.getenv("PIXABAY_API_KEY", "").strip()
    for q in queries or []:
        q_terms = [w for w in re.findall(r"[a-zA-Z]{3,}", q.lower()) if w not in _STOCK_FILLER]
        if not q_terms:
            continue
        min_required_hits = 2 if len(q_terms) >= 2 else 1
        cands = []
        if pexels_key:
            for orient in ("portrait", "landscape"):
                try:
                    r = requests.get("https://api.pexels.com/videos/search", headers={"Authorization": pexels_key},
                                     params={"query": q, "per_page": 20, "orientation": orient}, timeout=12)
                    if r.status_code != 200:
                        continue
                    for rank, v in enumerate(r.json().get("videos", [])):
                        vid = f"pex_{v.get('id')}"
                        if vid in used or float(v.get("duration") or 0) < 3:
                            continue
                        files = [f for f in v.get("video_files", []) if f.get("link")
                                 and max(f.get("width") or 0, f.get("height") or 0) >= 1280]
                        if not files:
                            continue
                        files.sort(key=lambda f: abs(max(f.get("width") or 0, f.get("height") or 0) - 1920))
                        text = str(v.get("url", "")).lower().replace("-", " ")
                        cands.append({"id": vid, "url": files[0]["link"], "text": text, "rank": rank,
                                      "portrait": orient == "portrait"})
                except Exception:
                    continue
                if sum(1 for c in cands if c["portrait"]) >= 4:
                    break
        if pixabay_key and len(cands) < 6:
            try:
                r = requests.get("https://pixabay.com/api/videos/",
                                 params={"key": pixabay_key, "q": q, "per_page": 15, "video_type": "film"}, timeout=12)
                if r.status_code == 200:
                    for rank, h in enumerate(r.json().get("hits", [])):
                        vid = f"pix_{h.get('id')}"
                        if vid in used:
                            continue
                        vids = h.get("videos", {})
                        big = vids.get("large") or vids.get("medium") or {}
                        if not big.get("url"):
                            continue
                        cands.append({"id": vid, "url": big["url"], "text": str(h.get("tags", "")).lower(),
                                      "rank": rank + 3, "portrait": (big.get("height") or 0) > (big.get("width") or 0)})
            except Exception:
                pass
        scored = []
        for c in cands:
            c_txt = c["text"]
            if any(bw in c_txt and bw not in q.lower() for bw in _STOCK_OFFTOPIC_WORDS):
                continue
            hits = sum(1 for t in q_terms if _term_hit(t, c_txt))
            if hits < min_required_hits:
                continue  # Exigir coincidencia real múltiple: cero clips genéricos por 1 palabra aislada
            scored.append((hits * 3 + (1.5 if c["portrait"] else 0) + max(0.0, 1 - c["rank"] * 0.08), c))
        scored.sort(key=lambda x: x[0], reverse=True)
        for _, c in scored[:3]:
            try:
                resp = requests.get(c["url"], stream=True, timeout=45)
                if resp.status_code != 200:
                    continue
                tmp = out_src.with_suffix(".part")
                with open(tmp, "wb") as fh:
                    for chunk in resp.iter_content(65536):
                        fh.write(chunk)
                if tmp.stat().st_size < 60000:
                    tmp.unlink(missing_ok=True)
                    continue
                tmp.replace(out_src)
                used.add(c["id"])
                _log(log_callback, f"   📹 [Video Real]: '{q}' -> {c['id']} ({'vertical' if c['portrait'] else 'horizontal'})")
                return c["id"]
            except Exception:
                continue
    return None


def _runway_vertical_clip(image_path: Path, out_src: Path, scene_desc: str, log_callback=None) -> bool:
    """Anima la imagen exacta de la escena con Runway Gen-4 Turbo en formato vertical 720x1280 (5s)."""
    if _RUNWAY_RUNTIME_DISABLED["flag"]:
        return False
    api_key = os.getenv("RUNWAY_API_KEY", "").strip()
    if not api_key or not image_path or not Path(image_path).exists():
        return False
    try:
        import requests
        from runwayml import RunwayML
        from modules.animate import _upload_image_as_data_uri
        client = RunwayML(api_key=api_key)
        motion_prompt = (f"Cinematic documentary shot, slow realistic camera push-in, subtle natural motion, "
                         f"no text. {scene_desc}")[:900]
        _log(log_callback, "   🎬 [Runway Gen-4]: animando la escena exacta del gancho (imagen -> video)...")
        task = client.image_to_video.create(model="gen4_turbo", prompt_image=_upload_image_as_data_uri(Path(image_path)),
                                            prompt_text=motion_prompt, ratio="720:1280", duration=5)
        result = task.wait_for_task_output()
        if getattr(result, "status", "") != "SUCCEEDED" or not getattr(result, "output", None):
            _log(log_callback, f"   ⚠️ [Runway]: tarea sin resultado ({getattr(result, 'status', '?')}).")
            return False
        url = result.output[0] if isinstance(result.output, list) else str(result.output)
        resp = requests.get(url, stream=True, timeout=90)
        if resp.status_code != 200:
            return False
        with open(out_src, "wb") as fh:
            for chunk in resp.iter_content(65536):
                fh.write(chunk)
        ok = out_src.exists() and out_src.stat().st_size > 50000
        if ok:
            _log(log_callback, "   ✅ [Runway Gen-4]: clip en movimiento generado.")
        return ok
    except Exception as e:
        msg = str(e)
        if any(k in msg.lower() for k in ("credit", "quota", "insufficient", "401", "unauthorized", "billing")):
            _RUNWAY_RUNTIME_DISABLED["flag"] = True
        _log(log_callback, f"   ⚠️ [Runway]: {msg[:140]}")
        return False


def _ensure_scene_image_916(sh: dict, img_out: Path, output_dir: Path, topic_title: str, idx: int,
                            available_photos: list, card_bg_photo, style: str = "monopolio", force_regen: bool = False) -> bool:
    """Garantiza la imagen de escena (reutiliza la del idioma hermano o la genera con Flux a medida de sh['desc'])."""
    if not force_regen and img_out.exists() and img_out.stat().st_size > 15000:
        return True
    if not force_regen:
        for lang_dir in ("ES", "EN"):
            alt_scene = ROOT / "LISTOS_PARA_SUBIR" / lang_dir / output_dir.name / "shots_916" / img_out.name
            if alt_scene.exists() and alt_scene.stat().st_size > 20000 and alt_scene.resolve() != img_out.resolve():
                try:
                    shutil.copy2(str(alt_scene), str(img_out))
                    return True
                except Exception:
                    pass
    from modules.images import generate_flux_image
    scene_desc = str(sh.get("desc") or sh.get("prompt_flux") or "").strip()
    if len(scene_desc) < 15:
        scene_desc = f"Dramatic investigative documentary scene illustrating {topic_title}, cinematic angle {idx+1}"
    if str(style or "").lower() == "sapiens":
        p_flux = (f"Ultra-photorealistic 8k vertical 9:16 IMAX science documentary photograph: {scene_desc}. "
                  f"Razor-sharp scientific texture, dramatic atmospheric lighting, rich natural colors, crisp focal depth, strictly no text, no letters, no watermark.")
    else:
        p_flux = (f"Ultra-photorealistic vertical 9:16 documentary film still: {scene_desc}. "
                  f"Dramatic cinematic lighting, rich realistic detail, high contrast, strictly no text, no letters, no watermark.")
    if "aerial" in scene_desc.lower() and not any(k in scene_desc.lower() for k in ("airplane", "aircraft", "plane", "boeing", "jet")):
        p_flux += ", bird's-eye terrain perspective, no airplanes, no aircraft"
    try:
        generate_flux_image(p_flux, img_out, aspect_ratio="9:16")
    except Exception as _ef:
        print(f"[shorts-scene] Fallback en {img_out.name}: {_ef}")
        if available_photos:
            shutil.copy2(str(available_photos.pop(0)), str(img_out))
        elif card_bg_photo is not None:
            _prepare_bg_image(card_bg_photo, darken=0.80).save(img_out)
    return img_out.exists()


def _extract_company_from_title(title: str) -> str:
    """Extrae el nombre exacto de la marca, corporación o protagonista del título (incluyendo la primera palabra y marcas compuestas)."""
    if not title:
        return "Corporation"

    known_brands = [
        "Red Bull", "Coca-Cola", "Coca Cola", "De Beers", "McDonald's", "McDonalds",
        "Louis Vuitton", "LVMH", "JP Morgan", "JPMorgan", "Goldman Sachs", "Morgan Stanley",
        "BlackRock", "Vanguard", "Saudi Aramco", "Standard Oil", "Burger King", "John Deere",
        "Lockheed Martin", "General Electric", "General Motors", "Philip Morris", "Novo Nordisk",
        "Lehman Brothers", "Credit Suisse", "Wall Street", "Federal Reserve", "United Fruit",
        "Ticketmaster", "Live Nation", "Purdue Pharma", "Patek Philippe", " Rolls-Royce",
        "Rolls Royce", "Aston Martin", "Mercedes-Benz", "Harley-Davidson", "Victoria's Secret",
        "Starbucks", "Rolex", "Tesla", "Nike", "Adidas", "Puma", "Apple", "Nvidia", "Microsoft",
        "Amazon", "Google", "Meta", "Facebook", "Instagram", "WhatsApp", "TikTok", "YouTube",
        "Netflix", "Spotify", "Disney", "Marvel", "Pixar", "Sony", "Nintendo", "PlayStation",
        "Samsung", "Huawei", "Xiaomi", "TSMC", "ASML", "Intel", "AMD", "OpenAI", "SpaceX",
        "Ferrari", "Lamborghini", "Porsche", "Bugatti", "Toyota", "Volkswagen", "Ford", "BYD",
        "Cartier", "Hermès", "Hermes", "Chanel", "Gucci", "Prada", "Balenciaga", "Dior",
        "Luxottica", "Ray-Ban", "Zara", "Inditex", "Shein", "Temu", "IKEA", "Walmart", "Costco",
        "Carrefour", "Mercadona", "Nestlé", "Nestle", "Pepsi", "PepsiCo", "Ferrero", "Nutella",
        "Mars", "Mondelez", "Kellogg's", "Monster", "Tinder", "Uber", "Airbnb", "Booking",
        "Visa", "Mastercard", "PayPal", "Stripe", "WeWork", "Theranos", "FTX", "Enron",
        "Boeing", "Airbus", "Monsanto", "Bayer", "Pfizer", "Ozempic", "Gillette", "Lego", "Mattel",
        "Xbox", "Sega", "Activision", "Blockbuster", "Nokia", "BlackBerry", "Kodak", "Vine", "Twitter",
        "Sysco", "Oracle", "IBM", "Alibaba", "Tencent", "Gazprom", "ExxonMobil", "Exxon", "Chevron"
    ]
    title_clean = str(title).strip()
    for kb in known_brands:
        kb_s = kb.strip()
        if re.search(rf"(?<!\w){re.escape(kb_s)}(?!\w)", title_clean, flags=re.IGNORECASE):
            return kb_s

    stopwords = {
        'por', 'que', 'qué', 'como', 'cómo', 'cuando', 'cuándo', 'donde', 'dónde', 'quien', 'quién',
        'el', 'la', 'los', 'las', 'un', 'una', 'unos', 'unas', 'de', 'del', 'en', 'para', 'con',
        'sin', 'sobre', 'entre', 'tras', 'ante', 'bajo', 'hacia', 'hasta', 'desde', 'contra',
        'esta', 'está', 'están', 'este', 'estos', 'estas', 'ese', 'esa', 'esos', 'esas',
        'su', 'sus', 'tu', 'tus', 'mi', 'mis', 'nuestro', 'nuestra', 'todo', 'toda', 'todos', 'todas',
        'nada', 'nadie', 'alguien', 'algo', 'otro', 'otra', 'otros', 'otras', 'mismo', 'misma',
        'mas', 'más', 'menos', 'muy', 'tan', 'tanto', 'tanta', 'solo', 'sólo', 'ya', 'no', 'si', 'sí',
        'historia', 'caso', 'caida', 'caída', 'secreto', 'secretos', 'oscuro', 'oscura', 'imperio',
        'gran', 'grande', 'grandes', 'nuevo', 'nueva', 'nuevos', 'nuevas', 'verdadero', 'verdadera',
        'muerte', 'fin', 'guerra', 'batalla', 'crisis', 'colapso', 'fraude', 'escandalo', 'escándalo',
        'trampa', 'estafa', 'mentira', 'verdad', 'misterio', 'jugada', 'estrategia', 'monopolio',
        'cafeteria', 'cafetería', 'tienda', 'tiendas', 'empresa', 'empresas', 'marca', 'marcas',
        'compañia', 'compañía', 'corporacion', 'corporación', 'fabrica', 'fábrica', 'fabricas', 'fábricas',
        'banco', 'bancos', 'sector', 'mercado', 'mundo', 'pais', 'país', 'ciudad', 'imperios',
        'agua', 'azucar', 'azúcar', 'cafe', 'café', 'oro', 'dinero', 'dolares', 'dólares', 'millones',
        'billones', 'cobra', 'cobran', 'gana', 'ganan', 'vende', 'venden', 'vale', 'valen', 'cuesta',
        'cuestan', 'paga', 'pagan', 'hace', 'hacen', 'creo', 'creó', 'controla', 'controlan', 'domina',
        'dueño', 'dueno', 'dueña', 'dueños', 'comprar', 'comprando', 'vender', 'fabricar', 'juntos',
        'the', 'why', 'how', 'what', 'when', 'where', 'who', 'secret', 'truth', 'scam', 'fraud',
        'empire', 'monopoly', 'company', 'brand', 'store', 'coffee', 'shop', 'bank', 'world', 'money'
    }

    # Si hay ":", priorizar el segmento antes de ":" (ej. "Starbucks: La Cafetería..." -> "Starbucks")
    segments = [title_clean.split(":")[0].strip(), title_clean] if ":" in title_clean else [title_clean]
    for seg in segments:
        words = seg.split()
        for w in words:
            clean = re.sub(r"[^a-zA-Z0-9áéíóúÁÉÍÓÚñÑ'\-]", "", w).strip("-'")
            if not clean or len(clean) < 2 or clean[0].isdigit():
                continue
            if clean.lower() not in stopwords and clean[0].isupper():
                return clean
        for w in words:
            clean = re.sub(r"[^a-zA-Z0-9áéíóúÁÉÍÓÚñÑ'\-]", "", w).strip("-'")
            if clean and len(clean) > 2 and not clean[0].isdigit() and clean.lower() not in stopwords:
                return clean

    return "Corporation"


def _extract_entities_from_title(title: str, max_entities: int = 2) -> list:
    """Hasta 2 marcas del título (ej. 'PlayStation vs Xbox' -> ['PlayStation', 'Xbox'])."""
    title_clean = str(title or "").strip()
    head = title_clean.split(":")[0]
    parts = [p.strip() for p in re.split(r"\s+(?:vs\.?|versus|contra|y|and|&)\s+|,", head, flags=re.IGNORECASE) if p.strip()]
    main = _extract_company_from_title(title_clean)
    entities = [main] if main and main != "Corporation" else []
    if len(parts) >= 2:
        for p in parts:
            ent = _extract_company_from_title(p)
            if ent and ent != "Corporation" and ent.lower() not in [e.lower() for e in entities]:
                entities.append(ent)
    return entities[:max_entities] or [main or "Corporation"]


def _is_cutout_on_plain_background(img_path: Path) -> bool:
    """Foto de producto recortada sobre fondo blanco/plano (se ve barata en un Short)."""
    try:
        im = np.array(Image.open(img_path).convert("L").resize((200, 200)), dtype=np.float32)
        border = np.concatenate([im[:12].ravel(), im[-12:].ravel(), im[:, :12].ravel(), im[:, -12:].ravel()])
        return float(np.mean(border > 232)) > 0.80 or float(np.std(border)) < 6.0
    except Exception:
        return False


def _vision_filter_short_assets(candidates: list, entities: list, topic_title: str, log_callback=None) -> list:
    """UNA sola llamada a Gemini Vision con miniaturas de todos los candidatos. Descarta marca equivocada,
    objetos irrelevantes, texto de IA y baja calidad, y ordena de mejor a peor. Si falla, no cambia nada."""
    if len(candidates) < 2:
        return candidates
    try:
        import cv2
        from modules.script import generate_gemini_content, safe_json_loads
        evald = candidates[:16]
        thumbs, idx_map = [], []
        for i, p in enumerate(evald):
            try:
                if p.suffix.lower() in (".mp4", ".mov", ".webm"):
                    cap = cv2.VideoCapture(str(p))
                    nf = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
                    if nf > 4:
                        cap.set(cv2.CAP_PROP_POS_FRAMES, int(nf * 0.4))
                    ok, fr = cap.read()
                    cap.release()
                    if not ok:
                        continue
                    im = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
                else:
                    im = Image.open(p).convert("RGB")
                im.thumbnail((384, 384))
                thumbs.append(im)
                idx_map.append(i)
            except Exception:
                continue
        if len(thumbs) < 2:
            return candidates
        ents = ", ".join(entities)
        prompt = (
            f"Eres el editor visual de un Short documental sobre: '{topic_title}'. Sujetos clave: {ents}.\n"
            f"Te envío {len(thumbs)} imágenes numeradas desde 0 en el orden recibido. Aprueba SOLO las que muestren claramente "
            f"evidencia visual auténtica de '{topic_title}' ({ents}): el fenómeno real, lugar exacto, espécimen, laboratorio, edificio, logo, producto oficial o protagonista histórico.\n"
            "RECHAZA: lugares/marcas ajenas, objetos genéricos sin relación, mapas, gráficas esquemáticas, texto ilegible o imágenes borrosas/pixeladas.\n"
            'Responde SOLO JSON: {"approved": [índices ordenados de mejor a peor]}'
        )
        resp = generate_gemini_content(contents=[prompt] + thumbs, json_mode=True, temperature=0.1, preferred_model="gemini-3.5-flash-lite", timeout=35.0)
        data = safe_json_loads(resp.text) or {}
        raw = data.get("approved") if isinstance(data, dict) else data
        kept = []
        for v in (raw or []):
            try:
                j = int(v)
            except Exception:
                continue
            if 0 <= j < len(idx_map) and evald[idx_map[j]] not in kept:
                kept.append(evald[idx_map[j]])
        if len(kept) == 0:
            _log(log_callback, "   👁️ [Visión Gemini]: 0 aprobadas en lote, conservando solo las 2 primeras verificadas.")
            return candidates[:2]
        rejected = [c for c in evald if c not in kept]
        _log(log_callback, f"   👁️ [Visión Gemini]: {len(kept)} aprobadas / {len(rejected)} descartadas (marca equivocada, irrelevante o baja calidad).")
        return kept + list(candidates[16:])
    except Exception as e_vis:
        print(f"[shorts] Aviso filtro de visión (se conserva todo): {e_vis}")
        return candidates


def _vision_audit_short_shots(audit_items: list, shots_dir: Path, output_dir: Path, topic_title: str,
                              style: str, card_bg_photo, log_callback=None) -> int:
    """Auditoría por Visión IA en UNA sola llamada batch sobre los cortes que usaron stock o archivo.
    Si un clip de stock/foto NO coincide visualmente con su descripción exacta (sh['desc']),
    lo descarta al instante y lo regenera con Flux 9:16 + movimiento cinematográfico exacto."""
    if not audit_items:
        return 0
    replaced = 0
    try:
        import cv2
        from modules.script import generate_gemini_content, safe_json_loads
        eval_items = audit_items[:12]
        thumbs, desc_lines, valid_items = [], [], []
        for pos, item in enumerate(eval_items):
            sf = item["shot_f"]
            if not sf.exists() or sf.stat().st_size < 10000:
                continue
            cap = cv2.VideoCapture(str(sf))
            nf = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            if nf > 4:
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(nf * 0.45))
            ok, fr = cap.read()
            cap.release()
            if not ok or fr is None:
                continue
            im = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
            im.thumbnail((384, 384))
            idx_thumb = len(thumbs)
            thumbs.append(im)
            valid_items.append(item)
            desc_lines.append(f"[{idx_thumb}] Plano {item['idx']+1}: DEBE MOSTRAR -> {item['desc']}")

        if not thumbs:
            return 0

        prompt = (
            f"Eres el Director de Fotografía y Continuidad del Short documental '{topic_title}'.\n"
            f"Evalúa estas {len(thumbs)} capturas (numeradas 0..{len(thumbs)-1}). Para cada una te indico exactamente lo que DEBE mostrar según el narrador:\n"
            + "\n".join(desc_lines) + "\n\n"
            "REGLA ESTRICTA ANTI-STOCK GENÉRICO:\n"
            "- Marca en 'rejected' TODA captura que parezca stock genérico desconectado o muestre algo distinto a su descripción.\n"
            "- Ejemplos de RECHAZO obligatorio: si pide agua rojo sangre del Lago Natron y muestra agua azul/verde normal; si pide ave petrificada o calcificada y muestra un ave viva o una estatua de mármol clásica; si pide cristales/sal/lava y muestra gente en oficinas o bosques verdes; si tiene texto ajeno/marca errónea.\n"
            '- Responde SOLO JSON válido: {"rejected": [lista de índices rechazados, ej: [0, 3]]}'
        )
        resp = generate_gemini_content(
            contents=[prompt] + thumbs,
            json_mode=True,
            temperature=0.1,
            preferred_model="gemini-3.5-flash-lite",
            timeout=35.0
        )
        data = safe_json_loads(resp.text) or {}
        rej_list = data.get("rejected", []) if isinstance(data, dict) else []
        for raw_pos in rej_list:
            try:
                pos = int(raw_pos)
            except Exception:
                continue
            if not (0 <= pos < len(valid_items)):
                continue
            item = valid_items[pos]
            idx_s = item["idx"]
            sh = item["sh"]
            sf = item["shot_f"]
            dur_s = item["dur"]
            img_exact = shots_dir / f"scene_916_{idx_s+1:03d}.jpg"
            _log(log_callback, f"   🎯 [Visión IA]: Corte {idx_s+1} rechazado (stock genérico no coincide con '{item['desc'][:48]}...') -> regenerando escena exacta Flux ✅")
            if _ensure_scene_image_916(sh, img_exact, output_dir, topic_title, idx_s, [], card_bg_photo, style=style, force_regen=True):
                render_vertical_cinematic_clip(img_exact, sf, duration=dur_s, motion_idx=idx_s)
                replaced += 1
        if replaced == 0:
            _log(log_callback, f"   👁️ [Visión IA]: {len(thumbs)} cortes de archivo/stock verificados 100% coherentes con el guion.")
    except Exception as e_audit:
        print(f"[shorts] Aviso auditoría visual (sin cambios): {e_audit}")
    return replaced


def _verify_short_visual_asset(asset_path: Path, topic_title: str, expected_desc: str = "", require_brand: bool = False, fast_mode: bool = True) -> bool:
    """Verifica con OpenCV (y opcionalmente Gemini Vision) que el archivo visual sea 100% nítido y relevante."""
    if not asset_path or not asset_path.exists() or asset_path.stat().st_size < 8000:
        return False
    try:
        import cv2
        frame_bgr = None
        if asset_path.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv"):
            cap = cv2.VideoCapture(str(asset_path))
            nf = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            if nf > 4:
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(nf * 0.35))
            ok, f = cap.read()
            cap.release()
            if ok and f is not None:
                frame_bgr = f
        else:
            pil_im = Image.open(asset_path).convert("RGB")
            frame_bgr = cv2.cvtColor(np.array(pil_im), cv2.COLOR_RGB2BGR)

        if frame_bgr is None or frame_bgr.size == 0:
            return False

        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
        mean_lum = float(np.mean(gray))
        std_con = float(np.std(gray))
        if mean_lum < 18.0 or mean_lum > 244.0 or std_con < 16.0:
            return False

        # En fast_mode (para archivos de Wikipedia/Wikimedia ya filtrados por título exacto de marca),
        # evitar llamadas bloqueantes de red por cada imagen para producir el Short en segundos.
        if fast_mode:
            return True

        core_co = _extract_company_from_title(topic_title)
        try:
            from modules.script import generate_gemini_content, safe_json_loads
            rgb_small = cv2.cvtColor(cv2.resize(frame_bgr, (512, 512)), cv2.COLOR_BGR2RGB)
            pil_check = Image.fromarray(rgb_small)
            v_prompt = (
                f"Evalúa si esta imagen sirve para un documental sobre la marca '{core_co}' ('{topic_title}'). "
                "Rechaza (valid: false) si tiene texto de IA mal escrito (ej. 'Caferia') o muestra otra marca ajena. "
                "Responde SOLO JSON: {\"valid\": true/false}"
            )
            resp = generate_gemini_content(contents=[v_prompt, pil_check], json_mode=True, temperature=0.1)
            v_data = safe_json_loads(resp.text)
            if isinstance(v_data, dict) and v_data.get("valid") is False:
                return False
        except Exception:
            pass

        return True
    except Exception:
        return False


def _save_short_brand_photo(raw_bytes: bytes, out_jpg: Path) -> Path | None:
    """Formatea una fotografía real de la marca para YouTube Shorts preservando el 100% de los letreros y logotipos
    (sin recortar palabras en los bordes laterales) con resolución óptima para el encuadre vertical."""
    import io
    try:
        img = Image.open(io.BytesIO(raw_bytes))
        out_jpg.parent.mkdir(parents=True, exist_ok=True)

        # Si es logo PNG/SVG con transparencia, montar sobre tarjeta obsidian de lujo (1080x1080)
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            img_rgba = img.convert("RGBA")
            tw, th = 1080, 1080
            bg = Image.new("RGB", (tw, th), (16, 20, 28))
            yy, xx = np.mgrid[0:th, 0:tw].astype(np.float32)
            r = np.sqrt(((xx - tw / 2) / (tw / 2)) ** 2 + ((yy - th / 2) / (th / 2)) ** 2)
            vig = np.clip(1.0 - r * 0.50, 0.25, 1.0)[..., None]
            backdrop = Image.fromarray((np.array(bg, dtype=np.float32) * vig).astype(np.uint8))

            max_lw, max_lh = 860, 860
            lw, lh = img_rgba.size
            scale = min(max_lw / max(1, lw), max_lh / max(1, lh))
            nlw, nlh = max(10, int(lw * scale)), max(10, int(lh * scale))
            logo_res = img_rgba.resize((nlw, nlh), Image.Resampling.LANCZOS)
            backdrop.paste(logo_res, ((tw - nlw) // 2, (th - nlh) // 2), logo_res)
            backdrop.save(out_jpg, "JPEG", quality=95)
            return out_jpg

        img_rgb = img.convert("RGB")
        w, h = img_rgb.size
        if w < 250 or h < 220:
            return None

        # Preservar la composición horizontal completa (para nunca cortar letras de "STARBUCKS COFFEE" en fachadas)
        # escalando el lado mayor a 1280px con máxima nitidez.
        max_dim = 1280
        if max(w, h) > max_dim or max(w, h) < 900:
            scale = max_dim / float(max(w, h))
            nw, nh = max(200, int(round(w * scale))), max(200, int(round(h * scale)))
            img_rgb = img_rgb.resize((nw, nh), Image.Resampling.LANCZOS)

        img_rgb.save(out_jpg, "JPEG", quality=95)
        return out_jpg
    except Exception as e:
        print(f"[shorts] Error formateando foto de marca {out_jpg.name}: {e}")
        return None


def acquire_real_shorts_assets(topic_title: str, script_text: str, work_dir: Path, plan: dict = None, log_callback=None) -> dict:
    """Adquiere el arsenal de material visual 100% REAL, VERIFICADO Y DE ALTA CALIDAD.
    
    Utiliza smart_visual_director para resolver exactamente qué entidades, sedes, fábricas,
    productos y figuras históricas buscar, sin adivinanzas ni errores de traducción.
    """
    import hashlib
    import requests
    from modules.broll_smart import find_stock_clip
    from modules.smart_visual_director import resolve_topic_visual_brief
    work_dir.mkdir(parents=True, exist_ok=True)

    brief = resolve_topic_visual_brief(topic_title)
    entities = brief.get("entities", []) or _extract_entities_from_title(topic_title)
    core_co = entities[0]
    _log(log_callback, f"🔎 [Director Visual Shorts]: Adquiriendo arsenal 100% REAL de {', '.join(entities)} para '{topic_title}'...")

    assets_pool = {"videos": [], "photos": [], "plan": plan or {}, "core_company": core_co, "entities": entities}
    used_stock_ids = set()
    seen_photo_hashes = set()
    seen_video_hashes = set()
    seen_urls = set()

    # Tokens válidos en inglés y español para validar que la foto es del tema
    all_tokens = set()
    for e in entities:
        for tok in re.split(r"[^a-zA-Z0-9]+", e):
            if len(tok) >= 3:
                all_tokens.add(tok.lower())
    for wt in brief.get("wiki_targets", []):
        for tok in re.split(r"[^a-zA-Z0-9]+", wt):
            if len(tok) >= 3:
                all_tokens.add(tok.lower())
    for cq in brief.get("commons_queries", []):
        for tok in re.split(r"[^a-zA-Z0-9]+", cq):
            if len(tok) >= 4:
                all_tokens.add(tok.lower())

    headers = {
        "User-Agent": "MonopolioCeroEditorialBot/2.0 (https://youtube.com/@MONOPOLIOCERO; editorial@monopoliocero.local) Python-Requests"
    }

    brand_Lock_photos = []
    portrait_photos = []

    banned_words = set(list(brief.get("banned_terms", [])) + [
        "protest", "demonstration", "boycott", "strike", "riot", "picketing", "vandalism",
        "burn", "fire", "flame", "trash", "garbage", "litter", "waste", "broken", "damaged",
        "receipt", "ticket", "screen", "touchscreen", "kiosk", "meme", "parody",
        "map", "locator", "chart", "graph", "diagram", "signature", "autograph", "flag of",
        "coat of arms", "icon", "symbol", "disambig", "commons-logo", "padlock", "pdf", ".svg", ".ogv", ".webm", ".tif"
    ])

    wiki_api = "https://en.wikipedia.org/w/api.php"
    commons_api = "https://commons.wikimedia.org/w/api.php"

    # PASO 1: Páginas de Wikipedia curadas para este tema exacto (máximo 3-4 fotos para no sobrecargar de imágenes fijas)
    wiki_targets = brief.get("wiki_targets", []) or [core_co, f"{core_co} (company)"]
    per_target_wiki = 2
    for wt in wiki_targets:
        if len(brand_Lock_photos) >= 4:
            break
        try:
            r_wp = requests.get(wiki_api, params={
                "action": "query", "titles": wt, "prop": "images",
                "imlimit": 30, "format": "json"
            }, headers=headers, timeout=8)
            if r_wp.status_code != 200:
                continue
            pages = r_wp.json().get("query", {}).get("pages", {})
            file_titles = []
            for pdata in pages.values():
                for im in pdata.get("images", []):
                    ft = str(im.get("title", ""))
                    ft_low = ft.lower()
                    if any(bw in ft_low for bw in banned_words):
                        continue
                    if any(tk in ft_low for tk in all_tokens):
                        file_titles.append(ft)
            if file_titles:
                r_info = requests.get(wiki_api, params={
                    "action": "query", "titles": "|".join(file_titles[:10]),
                    "prop": "imageinfo", "iiprop": "url|size|mime", "iiurlwidth": 1280, "format": "json"
                }, headers=headers, timeout=8)
                if r_info.status_code == 200:
                    for ip in r_info.json().get("query", {}).get("pages", {}).values():
                        if len(brand_Lock_photos) >= 4:
                            break
                        ii = ip.get("imageinfo", [{}])[0]
                        if max(int(ii.get("width") or 0), int(ii.get("height") or 0)) < 700:
                            continue
                        img_url = ii.get("thumburl") or ii.get("url")
                        if not img_url or img_url in seen_urls:
                            continue
                        seen_urls.add(img_url)
                        ir = requests.get(img_url, headers=headers, timeout=10)
                        if ir.status_code == 200 and len(ir.content) > 12000:
                            safe_tag = re.sub(r"[^a-zA-Z0-9]", "_", ip.get("title", "").replace("File:", ""))[:24]
                            idx_num = len(brand_Lock_photos) + 1
                            out_p = work_dir / f"brand_wiki_{idx_num:02d}_{safe_tag}.jpg"
                            saved = _save_short_brand_photo(ir.content, out_p)
                            if saved and saved.exists():
                                h_val = hashlib.md5(saved.read_bytes()).hexdigest()
                                if h_val not in seen_photo_hashes:
                                    seen_photo_hashes.add(h_val)
                                    brand_Lock_photos.append(saved)
                                    _log(log_callback, f"   🏛️ [Wikipedia Oficial]: Foto verificada ({saved.name})")
                                else:
                                    saved.unlink(missing_ok=True)
        except Exception as e_wp:
            print(f"[shorts] Aviso Wikipedia '{wt}': {e_wp}")

    # PASO 2: Búsquedas dirigidas de alta precisión en Wikimedia Commons
    commons_queries = list(brief.get("commons_queries") or brief.get("wikimedia_queries") or [])
    if not commons_queries:
        for ent in entities:
            for suf in ("headquarters", "official", "product", "factory", "logo"):
                commons_queries.append(f"{ent} {suf}".strip())

    max_total = 4  # Reducido de 12 a 4: fotos de prueba clave, evitando efecto diapositiva
    n_ent = max(1, len(entities))
    per_ent_cap = max_total if n_ent == 1 else max(2, max_total // n_ent)

    for cq in commons_queries:
        if len(brand_Lock_photos) >= max_total:
            break
        # Identificar a qué entidad pertenece esta query si hay varias
        default_ent = entities[0] if entities else (topic_title or "Brand")
        matched_ent = next((e for e in entities if any(tk in cq.lower() for tk in re.split(r"[^a-zA-Z0-9]+", e.lower()) if len(tk) >= 3)), default_ent)
        ent_count = sum(1 for p in brand_Lock_photos if any(tk in p.name.lower() for tk in re.split(r"[^a-zA-Z0-9]+", matched_ent.lower()) if len(tk) >= 3))
        if ent_count >= per_ent_cap:
            continue

        params = {
            "action": "query", "format": "json", "generator": "search",
            "gsrsearch": cq, "gsrlimit": 6, "gsrnamespace": 6,
            "prop": "imageinfo", "iiprop": "url|size|mime", "iiurlwidth": 1280
        }
        try:
            resp = requests.get(commons_api, params=params, headers=headers, timeout=8)
            if resp.status_code != 200:
                continue
            pages = resp.json().get("query", {}).get("pages", {})
            for pid, pdata in pages.items():
                if len(brand_Lock_photos) >= max_total:
                    break
                title = str(pdata.get("title", ""))
                t_low = title.lower()
                if any(bw in t_low for bw in banned_words):
                    continue
                # El título debe contener al menos un token relevante del tema
                if not any(tk in t_low for tk in all_tokens):
                    continue

                ii = pdata.get("imageinfo", [{}])[0]
                if max(int(ii.get("width") or 0), int(ii.get("height") or 0)) < 700:
                    continue
                img_url = ii.get("thumburl") or ii.get("url")
                if not img_url or img_url in seen_urls:
                    continue
                seen_urls.add(img_url)

                img_resp = requests.get(img_url, headers=headers, timeout=10)
                if img_resp.status_code == 200 and len(img_resp.content) > 12000:
                    safe_tag = re.sub(r"[^a-zA-Z0-9]", "_", title.replace("File:", ""))[:24]
                    idx_num = len(brand_Lock_photos) + 1
                    ent_tag = re.sub(r"[^a-zA-Z0-9]", "_", matched_ent.lower())[:10]
                    out_p = work_dir / f"brand_commons_{idx_num:02d}_{ent_tag}_{safe_tag}.jpg"
                    saved = _save_short_brand_photo(img_resp.content, out_p)
                    if saved and saved.exists():
                        h_val = hashlib.md5(saved.read_bytes()).hexdigest()
                        if h_val not in seen_photo_hashes:
                            seen_photo_hashes.add(h_val)
                            brand_Lock_photos.append(saved)
                            _log(log_callback, f"   ✅ [Wikimedia Real]: Imagen verificada ({saved.name})")
                        else:
                            saved.unlink(missing_ok=True)
        except Exception:
            continue

    # PASO 3: Ordenar fotos para máxima calidad cinematográfica
    # Separar fotos escénicas/contextuales de fotos recortadas sobre fondo plano
    scenic = [p for p in brand_Lock_photos if not _is_cutout_on_plain_background(p)]
    cutouts = [p for p in brand_Lock_photos if p not in scenic]
    brand_Lock_photos = scenic + cutouts
    assets_pool["photos"] = list(brand_Lock_photos)

    # PASO 4: CERO VIDEOS DE STOCK GENÉRICOS REPETIDOS.
    # Eliminados los default_fallbacks de Pexels ('federal reserve', 'corporate boardroom', 'hands counting bills')
    # que metían videos sin relación con la historia y se repetían entre Shorts.
    # Ahora cada plano narrativo se genera específicamente a partir de la descripción exacta de la escena (sh['desc']).
    assets_pool["videos"] = []

    _log(log_callback, f"✅ [Director Visual Shorts]: Arsenal real completado ({len(assets_pool['photos'])} fotos oficiales de marca, {len(assets_pool['videos'])} clips de stock).")
    return assets_pool


# ═════════════════════════════════════════════════════════════════════════════
# 1. GENERADOR DE GUION Y ESTRUCTURA DE SHORTS (< 60s, ALTA RETENCIÓN + CTA)
# ═════════════════════════════════════════════════════════════════════════════

_DANGLING_END_WORDS_ES = {
    "al", "del", "el", "la", "los", "las", "un", "una", "unos", "unas",
    "de", "en", "a", "con", "por", "para", "sin", "sobre", "entre", "hacia",
    "hasta", "contra", "según", "segun", "tras", "mediante", "durante",
    "que", "qué", "como", "cómo", "cuando", "cuándo", "donde", "dónde",
    "quien", "quién", "cuyo", "cuya", "cuyos", "cuyas",
    "y", "e", "o", "u", "pero", "mas", "sino", "porque", "aunque", "mientras",
    "si", "ni", "pues", "como", "cuando",
    "su", "sus", "mi", "mis", "tu", "tus", "nuestro", "nuestra",
    "este", "esta", "estos", "estas", "ese", "esa", "esos", "esas", "aquel", "aquella",
    "fue", "era", "eran", "son", "es", "está", "esta", "estaba", "estaban",
    "ha", "han", "había", "habia", "habían", "ser", "estar", "tener", "hacer", "poder",
    "muy", "tan", "más", "mas", "menos", "casi", "solo", "sólo", "también", "tambien",
}

_DANGLING_END_WORDS_EN = {
    "the", "a", "an", "to", "of", "in", "on", "at", "for", "with", "by", "from",
    "into", "onto", "upon", "about", "through", "between", "against", "without", "within",
    "that", "which", "who", "whom", "whose", "how", "why", "when", "where", "what",
    "and", "or", "but", "because", "if", "while", "although", "since", "until", "unless",
    "was", "were", "is", "are", "be", "been", "being", "had", "has", "have", "having",
    "do", "does", "did", "will", "would", "could", "should", "can", "may", "might", "must",
    "their", "his", "her", "its", "our", "your", "this", "these", "those",
    "very", "so", "too", "quite", "completely", "entirely", "totally", "just", "only",
}


def _ends_with_dangling_word(sentence: str, lang: str = "es") -> bool:
    """Detecta si una oración termina en una preposición, artículo, conjunción o palabra truncada ('...vulnerar al', '...baffled by how')."""
    clean = re.sub(r"[^a-záéíóúñüA-ZÁÉÍÓÚÑÜ0-9\s]", "", str(sentence or "")).strip()
    if not clean:
        return True
    last_w = clean.split()[-1].lower()
    dangling_set = _DANGLING_END_WORDS_ES if lang.startswith("es") else (_DANGLING_END_WORDS_EN | _DANGLING_END_WORDS_ES)
    return last_w in dangling_set


def _deduplicate_script_sentences(txt: str) -> str:
    """Elimina frases redundantes o títulos duplicados al inicio del guion con bucle de seguridad."""
    if not txt:
        return ""
    # Normalizar iniciales con puntos (D.B. -> DB) para evitar falsos cortes de oraciones
    txt_clean = re.sub(r'\b([A-Z])\.\s*([A-Z])\.\s*', r'\1\2 ', txt.strip())
    sents = [s.strip() for s in re.split(r'(?<=[.!?])\s+', txt_clean) if s.strip()]
    if len(sents) < 2:
        return txt_clean

    changed = True
    while changed and len(sents) >= 2:
        changed = False
        words0 = [w.lower() for w in re.findall(r"[a-záéíóúñA-ZÁÉÍÓÚÑ0-9]+", sents[0])]
        words1 = [w.lower() for w in re.findall(r"[a-záéíóúñA-ZÁÉÍÓÚÑ0-9]+", sents[1])]
        if len(words0) >= 2 and len(words1) >= 2:
            # Coincidencia de las primeras 2 palabras o mismo protagonista inicial
            if words0[:2] == words1[:2]:
                sents.pop(0)
                changed = True
                continue
            set0 = set(w for w in words0 if len(w) >= 3)
            set1 = set(w for w in words1 if len(w) >= 3)
            if set0 and set1 and (len(set0 & set1) / min(len(set0), len(set1))) >= 0.50:
                sents.pop(0)
                changed = True
                continue

    return " ".join(sents)


def _ensure_spoken_title_opening(script: str, topic_title: str = "", lang: str = "es") -> str:
    """Garantiza que el Short comience con una premisa magnética y sin repeticiones de título."""
    if not script:
        return ""
    txt = _deduplicate_script_sentences(script.strip())
    if not topic_title:
        return txt

    clean_t = re.sub(r"[\U00010000-\U0010ffff\u2600-\u27bf\ufe00-\ufe0f]", "", str(topic_title)).strip()
    clean_t = re.sub(r"\s*\([^)]*\)", "", clean_t)
    clean_t = re.sub(r"\s+", " ", clean_t).strip(" .-:")
    if not clean_t:
        return txt

    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", txt) if s.strip()]
    if not sents:
        return txt
    first_s = sents[0].lower()

    t_words = [w.lower() for w in re.findall(r"[a-záéíóúñA-ZÁÉÍÓÚÑ0-9]+", clean_t) if len(w) >= 4]
    matches = sum(1 for w in t_words[:5] if w in first_s)

    # Solo si la primera frase no contiene el tema central en absoluto
    needs_title_lead = (matches < 1) and first_s.startswith(("el centro ", "existe una ", "en un ", "durante "))
    if needs_title_lead and lang.startswith("es"):
        lead = clean_t
        if ":" in lead:
            parts = [p.strip() for p in lead.split(":", 1)]
            lead = f"{parts[0]}: {parts[1][0].lower() + parts[1][1:]}" if len(parts[1]) > 1 else lead
        if not lead.endswith((".", "!", "?")):
            lead += "."
        if lead[:18].lower() not in first_s:
            txt = f"{lead} {txt}"

    return _deduplicate_script_sentences(txt)

def _sanitize_script_conclusion(script: str, topic_title: str = "", lang: str = "es") -> str:
    """Garantiza que la narración del Short o Documental:
    1) JAMÁS quede mocha o cortada a mitad de frase (elimina o repara cualquier cláusula final que termine en preposición/artículo como 'al', 'del', 'de', 'que', 'by how', 'to the').
    2) Termine con una oración 100% cerrada, contundente y gramaticalmente completa."""
    if not script:
        return ""
    txt = _ensure_spoken_title_opening(script.strip(), topic_title=topic_title, lang=lang)
    txt = re.sub(r"\bvs\.?\b", "versus", txt, flags=re.IGNORECASE)

    # 1. Eliminar puntos suspensivos y signos finales rotos
    txt = re.sub(r"[\s\.\,\;\:\-…]+$", "", txt).strip()

    # 2. Eliminar cláusulas inconclusas conocidas al final
    dangling_patterns = [
        r"\s+(y|and)\s+(si\s+|if\s+).*$",
        r"\s+(y|and)\s+(ellos|they|las\s+empresas|corporaciones)?\s*(poseen|tienen|controlan|own|control)\s*$",
        r"\s+(lo\s+que\s+nadie|what\s+nobody|porque\s+al\s+final|because\s+in\s+the\s+end).*$",
        r"\s+(y\s+el\s+mundo|and\s+the\s+world|dejándonos\s+a\s+todos|leaving\s+us\s+all).*$",
        r"\s+(es\s+decir\s+que|which\s+means\s+that).*$",
    ]
    for pat in dangling_patterns:
        txt = re.sub(pat, "", txt, flags=re.IGNORECASE).strip()

    # 3. Eliminar muletillas de "Suscríbete" si quedaron al final
    txt = re.sub(r"\s*¿?Jugada maestra o monopolio\??\s*Suscríbete\.?\s*$", "", txt, flags=re.IGNORECASE).strip()
    txt = re.sub(r"\s*Masterstroke or monopoly\??\s*Subscribe\.?\s*$", "", txt, flags=re.IGNORECASE).strip()
    txt = re.sub(r"\s*(Suscríbete|Suscribete|Subscribe|Síguenos para más)\.?$", "", txt, flags=re.IGNORECASE).strip()

    # 4. GUARDIÁN GRAMATICAL ANTI-FRASES MOCHAS:
    # Si el texto termina en una palabra colgada (ej: "...vulnerar al", "...baffled by how"),
    # primero intentar cortar en la última coma/punto y coma de la última oración si la primera parte tiene sentido completo;
    # si sigue colgada, retroceder hasta la última oración completa.
    max_iters = 6
    while txt and _ends_with_dangling_word(txt, lang=lang) and max_iters > 0:
        max_iters -= 1
        # Dividir en oraciones por punto
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", txt) if s.strip()]
        if not sents:
            break
        last_sent = re.sub(r"[.!?]+$", "", sents[-1]).strip()
        # Si la última oración tiene una coma (ej. "Ninguna alarma sonó y el botín jamás apareció, demostrando lo fácil que era vulnerar al")
        if "," in last_sent:
            before_comma = last_sent.rsplit(",", 1)[0].strip()
            if len(before_comma.split()) >= 4 and not _ends_with_dangling_word(before_comma, lang=lang):
                sents[-1] = before_comma + "."
                txt = " ".join(sents)
                break
        # Si no tiene coma o la parte anterior también queda colgada, quitar la última palabra colgada o la oración rota
        if len(sents) > 1:
            sents.pop()
            txt = " ".join(sents)
        else:
            words = last_sent.split()
            while words and _ends_with_dangling_word(" ".join(words), lang=lang):
                words.pop()
            txt = " ".join(words) + "."
            break

    txt = re.sub(r"[\s\,\;\:\-]+$", "", txt).strip()
    if txt and not txt.endswith((".", "!", "?")):
        txt += "."
    return txt


def generate_short_script_and_shotlist(topic_title: str, lang: str = "es", log_callback=None, bridge_to_long: bool = False, style: str = "monopolio") -> dict:
    """Genera un guion viral de 34-38 segundos estructurado en 4 fases con Escudo Anti-Delirio y Bucle Infinito (>100% retención)."""
    from modules.script import generate_gemini_content, safe_json_loads
    from modules.smart_visual_director import fetch_verified_topic_dossier

    _log(log_callback, f"📝 [Shorts Pro]: Verificando dossier fáctico real y redactando guion Bucle Infinito para '{topic_title}'...")
    ground_truth_dossier = fetch_verified_topic_dossier(topic_title)

    from modules.channel_profiles import normalize_style, get_style_profile
    style = normalize_style(style)
    style_prof = get_style_profile(style)
    _gb_block = ""
    try:
        _gb_p = Path(__file__).resolve().parents[1] / "brain" / "growth_brain.json"
        if _gb_p.is_file():
            _gb = json.loads(_gb_p.read_text(encoding="utf-8")).get("ai_recommendations") or {}
            if _gb:
                _gb_block = (
                    "\nINTELIGENCIA DIARIA DE AUDIENCIA REAL (APLICAR EN TÍTULO Y GANCHO):\n"
                    f"- Fórmulas ganadoras: {_gb.get('winning_title_formulas', [])}\n"
                    f"- Ángulos a evitar: {_gb.get('angles_to_avoid', [])}\n"
                )
    except Exception:
        pass

    if style == "sapiens":
        prompt = f"""Eres el DIRECTOR CREATIVO DE SHORTS CIENTÍFICOS Y DE TECNOLOGÍA IMPOSIBLE de 'MONOPOLIO CERO' (fusión de @Sapiens360-w4d, @Veritasium y @LEMMiNO).
{ground_truth_dossier}{_gb_block}
Debes crear un YouTube Short VERTICAL MICRO-DOCUMENTAL (65 A 75 SEGUNDOS) sobre: '{topic_title}'.

REGLAS SAGRADAS DE VIRALIDAD ESTILO SAPIENS 360° PRO (65–75 SEGUNDOS):
1. TÍTULO DE ASOMBRO CON EL OBJETO/FENÓMENO CONCRETO:
   - Afirmación directa de asombro verificable (PROHIBIDO preguntas pasivas como '¿Por qué...?' o '¿Cómo...?').
   - Ejemplos ganadores: "El Motor Alienígena Que Diseñó una IA Ya Funciona 🚀", "Este Robot Líquido Atraviesa Barrotes Reales 🫧", "La Cascada Bajo el Mar Que NO Es Agua 🌊".
   - Máximo 58 chars + 1 emoji relevante al final.
2. DURACIÓN Y EXTENSIÓN EXACTA (65 A 75 SEGUNDOS REALES):
   - Longitud estricta de 'script_es': entre **148 y 172 PALABRAS** habladas continuas (ni menos de 145 ni más de 178 para clavar 65–75s con voz Gemini Orus).
   - PROHIBIDO empezar lento: las primeras 8 palabras deben describir el fenómeno u objeto visual imposible en el segundo cero.
3. ESTRUCTURA MICRO-DOCUMENTAL EN 4 FASES (RETENCIÓN DE +60 SEGUNDOS):
   - FASE 1 (0–4s): GANCHO VISUAL DE OBJETO IMPOSIBLE + PREMISA ("Parece sacado de una película de ciencia ficción, pero...").
   - FASE 2 (4–32s): CÓMO FUNCIONA DE VERDAD. Usa una analogía cotidiana brillante ("del tamaño de tu uña", "diez veces más caliente que el Sol") sin tecnicismos vacíos.
   - FASE 3 (32–56s): LA PRUEBA REAL Y ESCALA MONUMENTAL. Cita la universidad, laboratorio o agencia real (NASA, MIT, CERN, Nature, JAXA) y la cifra exacta.
   - FASE 4 (56–72s): GIRO PARADIGMÁTICO Y PREGUNTA DE DEBATE. Plantea lo que esto cambia para el futuro humano e invita a opinar en comentarios (PROHIBIDO decir "Suscríbete" en el audio).
4. PLAN DE 16 MICRO-CORTES DINÁMICOS (~4.3s POR PLANO):
   - Genera EXACTAMENTE 16 planos variados combinando: `real_video`, `real_photo`, `press_vertical` (en plano 5: tarjeta de paper científico `ARCHIVO CIENTÍFICO · MONOPOLIO CERO`), `stat_slam` (en planos 9 y 13: cifras científicas enormes).
   - Para planos con fenómenos únicos/imposibles/específicos del tema (ej: agua rojo sangre de Lake Natron, aves petrificadas, agujero negro, partículas cuánticas, interior de volcán, fósiles exactos), añade `"visual_mode": "ai_exact"` y escribe en `"desc"` una descripción visual fotorrealista ultra-específica en INGLÉS de lo que se ve en ese segundo de narración. Solo usa `"visual_mode": "stock"` cuando un paisaje o escena filmable común en Pexels represente exactamente la frase (ej: flamencos volando, cráter volcánico humoso, laboratorio limpio).
5. EMPAQUETADO VISUAL PARA MINIATURA ÚNICA:
   - Define `left_pill_es`, `right_pill_es`, `context_badge_es` (2-3 palabras) y `hook_punchline_es` (2-4 palabras impactantes sobre el fenómeno real).

Responde ÚNICAMENTE con un JSON válido:
{{
  "title_es": "Título viral ES de asombro real (máx 58 chars + 1 emoji)",
  "title_en": "Viral EN science wonder title (max 58 chars + 1 emoji)",
  "left_pill_es": "SUJETO / TECNOLOGÍA (máx 14 chars)",
  "right_pill_es": "DATO / CONCEPTO (máx 14 chars)",
  "context_badge_es": "Contexto científico corto (2-4 palabras)",
  "hook_punchline_es": "Titular 3D gigante (2-4 palabras)",
  "badge_sticker_es": "ARCHIVO CIENTÍFICO",
  "thumbnail_prompt_916": "Ultra-photorealistic 8k vertical 9:16 IMAX science macro photograph of the impossible object/phenomenon in '{topic_title}', deep space navy background with luminous quantum cyan and solar amber rim light, no text",
  "thumbnail_prompt_a": "Ultra-photorealistic 8k vertical 9:16 IMAX science poster of '{topic_title}', dramatic chiaroscuro quantum cyan laboratory/cosmic lighting, razor-sharp subject, no text",
  "script_es": "Guion continuo en español de 148 a 172 palabras exactas (65-75 segundos reales), tono de asombro científico fluido, sin puntos suspensivos ni saludos, cerrando con pregunta paradigmática de debate.",
  "script_en": "",
  "shots": [
    {{"i": 1, "type": "real_video", "visual_mode": "ai_exact", "desc": "Visual opening shock shot of the impossible technology/phenomenon in '{topic_title}'", "stock_queries": ["specific concrete visual subject"], "sfx": "braam"}},
    {{"i": 5, "type": "press_vertical", "outlet": "ARCHIVO CIENTÍFICO · MONOPOLIO CERO", "headline": "TITULAR CIENTÍFICO REAL DEL HALLAZGO (6-8 PALABRAS)", "highlight": "PALABRA CLAVE", "sub": "Fuente real (ej. Nature / MIT / NASA) confirma resultados verificados.", "sfx": "paper_shuffle"}},
    {{"i": 9, "type": "stat_slam", "value": "CIFRA REAL", "label": "ETIQUETA CIENTÍFICA", "sub": "DATO VERIFICADO", "badge": "CIENCIA REAL", "sfx": "impact"}},
    {{"i": 13, "type": "stat_slam", "value": "2DA CIFRA REAL", "label": "ESCALA REAL", "sub": "COMPARATIVA", "badge": "DATO CLAVE", "sfx": "impact"}}
  ],
  "youtube_metadata_es": {{
    "title_options": [
      "Fórmula A (Asombro Directo): HECHO IMPOSIBLE + OBJETO REAL + EMOJI",
      "Fórmula B (Escala Brutal): CIFRA CÓSMICA/CUÁNTICA + LO QUE LOGRA + EMOJI",
      "Fórmula C (Contraste): PARECE SCI-FI PERO ES REAL + DETALLE + EMOJI"
    ],
    "description": "Descripción limpia SEO de 5 párrafos cortos en español (SIN escribir 'LÍNEA 1'): Gancho del fenómeno, dato científico extra de NASA/MIT/Nature, 🔴 SUSCRÍBETE a Monopolio Cero para descubrir la ciencia más extrema del planeta, 💬 Comenta qué misterio o invento analizamos después, #Shorts #MonopolioCero #Ciencia #Tecnologia #IA #Espacio #Curiosidades",
    "pinned_comment": "📌 Dato extra fascinante + pregunta de debate científico + CTA a comentar.",
    "tags": ["Shorts", "Monopolio Cero", "Ciencia", "Tecnologia", "Inteligencia Artificial", "Espacio", "Curiosidades", "Documental", "Ingenieria", "Fisica", "Astronomia", "Futuro", "Sapiens", "Datos Curiosos", "Innovacion"]
  }}
}}"""
    else:
        prompt = f"""Eres el DIRECTOR CREATIVO DE YOUTUBE SHORTS VIRALES de 'MONOPOLIO CERO' (fusión de @fern-tv, @Simplicissimus, @LEMMiNO y @MagnatesMedia).
    {ground_truth_dossier}
    Debes crear un YouTube Short VERTICAL DE MÁXIMA RETENCIÓN Y ALTO CTR sobre: '{topic_title}'.

    REGLAS SAGRADAS DE VIRALIDAD Y RETENCIÓN (BASADAS EN ANALÍTICA REAL DEL CANAL):
    1. TÍTULO B2C CON MARCA FAMOSA + PARADOJA CONCRETA:
       - PROHIBIDO hacer títulos "adivinanza" que oculten el nombre de la marca (ej. MAL: "El Fraude de $35.000M Que Cambió Tu Salud"). El título DEBE incluir el nombre de la marca o personaje famoso en las primeras palabras.
       - PROHIBIDO usar rellenos vacíos como "El Secreto Que NO Quiere Que Sepas". Di SIEMPRE el hecho concreto o paradoja:
         * BIEN: "Tesla Vale MÁS que TODO el Sector Auto Juntos 🤯"
         * BIEN: "El Secreto de Red Bull: Ganan $10.000M Sin Fabricar Nada 🥤"
         * BIEN: "La Oscura Estrategia de Escasez de Rolex ⌚"
         * BIEN: "Adidas vs Puma: Los Dos Hermanos Que Dividieron un País 👟"
       - FORMATO: Máximo 55 chars + 1 emoji al final. Genera 3 opciones distintas para ES y EN.
    2. DURACIÓN ÓPTIMA DE RETENCIÓN (34 A 37 SEGUNDOS ESTRICTOS — ESTÁNDAR LARRY ELLISON):
       - Longitud estricta: entre 66 y 76 PALABRAS totales (nunca pases de 76 palabras para que el audio dure exactamente 34-37 segundos y logre >95% de retención).
       - PROHIBIDO empezar el guion con 'Existe una...', 'En el año...' o introducciones lentas: las primeras 7 palabras deben soltar la paradoja financiera o pregunta directa.
    3. ESTRUCTURA EN 4 FASES CON LOOP PERFECTO Y CIERRE DE DEBATE VIRAL:
       - FASE 1 (0-3.2s): PROCLAMACIÓN DEL TÍTULO Y PREMISA CENTRAL. La primera oración DEBE explicar claramente DE QUÉ TRATA EL VIDEO diciendo su título o premisa completa en voz alta (ej: 'Así abrieron la bóveda de diamantes más segura del mundo usando una laca de 3 dólares.' o 'La bombilla que lleva 120 años encendida y el pacto secreto en Suiza para que todo se rompa.'). El espectador que NO lee el título abajo debe saber en los primeros 3 segundos exactamente qué historia le vas a contar.
       - FASE 2 (3.0-16s): EL MECANISMO OCULTO. Cómo funciona exactamente la jugada, el robo o el monopolio.
       - FASE 3 (16-28s): LA PRUEBA Y CIFRA MONUMENTAL. El número financiero exacto o consecuencia que lo demuestra.
       - FASE 4 (28-36s): CIERRE DE ENIGMA POLÉMICO Y LLAMADO AL DEBATE (MÁXIMA VIRALIDAD EN COMENTARIOS):
         * La última oración (últimas 12-18 palabras) DEBE plantear un ENIGMA SIN RESOLVER, DILEMA MORAL o PREGUNTA DIRECTA al espectador sobre el botín perdido, el destino del dinero o la impunidad del protagonista, rematando con una invitación irresistible a debatir en los comentarios.
         * Ejemplos de impacto que disparan comentarios:
           - Para robos/tesoros: "El botín de 100 millones jamás apareció. ¿Crees que siguen enterrados o ya se los gastó? Deja tu teoría en los comentarios."
           - Para monopolios/marcas: "Hoy controlan el 90% del mercado en secreto. ¿Genio empresarial o monopolio abusivo? Comenta tu opinión abajo."
           - Para misterios/decisiones: "La fortuna desapareció sin dejar rastro. ¿Tú qué habrías hecho con ese botín? Déjalo en los comentarios."
           - Para inglés: "The $100M in diamonds were never found. Do you think they are still buried, or already spent? Drop your theory in the comments."
         * REGLAS SAGRADAS:
           1. PROHIBIDO TERMINANTEMENTE decir "Suscríbete" en la narración de audio (la suscripción se pide únicamente en la descripción y comentario fijado).
           2. PROHIBIDO dejar la última frase a medias o truncada (NUNCA termines en preposiciones o conjunciones colgantes).
           3. El objetivo es que el espectador abra la caja de comentarios a debatir mientras el video se reproduce en bucle infinito en segundo plano, disparando la retención al 130-150%.
    4. EMPAQUETADO DE MINIATURA ESTILO DOCUMENTAL DE ÉLITE (DUELO / CONFRONTACIÓN MODERNA):
       - Define las etiquetas superiores de rivalidad/confrontación (`left_pill_es`, `right_pill_es`, `left_pill_en`, `right_pill_en`), la etiqueta de contexto (`context_badge_es`, `context_badge_en`) y el titular gigante 3D de 2 a 4 palabras (`hook_punchline_es`, `hook_punchline_en`).

    Responde ÚNICAMENTE con un JSON válido con este formato:
    {{
      "title_es": "Título viral ES con MARCA FAMOSA + DATO/PARADOJA CONCRETA (máx 55 chars + 1 emoji)",
      "title_en": "Viral EN title with FAMOUS BRAND + CONCRETE PARADOX/FACT (max 55 chars + 1 emoji)",
      "left_pill_es": "MARCA O SUJETO A (ej: ROLEX, TESLA, RED BULL)",
      "right_pill_es": "RIVAL O CONTRAPARTE B (ej: ESCASEZ, WALL STREET, CERO FÁBRICAS)",
      "left_pill_en": "BRAND OR SUBJECT A (e.g. ROLEX, TESLA, RED BULL)",
      "right_pill_en": "RIVAL OR COUNTERPART B (e.g. SCARCITY, WALL STREET, ZERO FACTORIES)",
      "context_badge_es": "Subtítulo de contexto para miniatura en español (3-5 palabras)",
      "context_badge_en": "Context badge for thumbnail in English (3-5 words)",
      "hook_punchline_es": "Titular gigante 3D para miniatura en español (2-4 palabras impactantes)",
      "hook_punchline_en": "Giant 3D shock headline in English (2-4 punchy words)",
      "badge_sticker_es": "Etiqueta corta en español (ej: CASO REAL, MONOPOLIO)",
      "badge_sticker_en": "Short badge in English (e.g. REAL CASE, MONOPOLY)",
      "thumbnail_prompt_916": "Hyper-realistic vertical 9:16 modern commercial photography of the main subject/confrontation, vibrant colors, 8k photorealistic, no text",
      "thumbnail_prompt_a": "Ultra-photorealistic vertical 9:16 cinematic documentary poster of the central machine, product, vehicle, or crisis (STRICTLY NO SILHOUETTES OR GENERIC MEN IN RED LIGHT), 8k, no text",
      "thumbnail_prompt_b": "Ultra-photorealistic vertical 9:16 extreme forensic macro or action shot of the smoking gun, key mechanism, or crucial evidence, 8k, no text",
      "thumbnail_prompt_c": "Ultra-photorealistic vertical 9:16 colossal scale global empire, tactical radar room, vault, or aftermath, 8k, no text",
      "script_es": "Guion continuo en español (70-76 palabras exactas, 100% basado en el dossier real) iniciando con la proclamación del título en 0-3s y cerrando con el Enigma Polémico y llamado a comentar (PROHIBIDO decir Suscríbete).",
      "script_en": "Continuous English script (70-76 exact words, 100% factual) starting with spoken title hook in 0-3s and ending with the Controversial Enigma question prompting viewers to comment (NEVER say Subscribe).",
      "shots": [
        {{"i": 1, "type": "real_video", "visual_mode": "stock", "desc": "Specific visual opening hook showing operations, money, or iconic product/facility of '{topic_title}'", "stock_queries": ["specific concrete 2-3 word scene query"], "sfx": "braam"}},
        {{"i": 2, "type": "real_photo", "desc": "Iconic real photograph of the official brand founder, CEO, or flagship storefront of '{topic_title}' in floating card", "sfx": null}},
        {{"i": 3, "type": "real_video", "visual_mode": "stock", "desc": "Dynamic real footage of physical operations, machinery, or specific location", "stock_queries": ["specific physical mechanism query"], "sfx": null}},
        {{"i": 4, "type": "press_vertical", "outlet": "EXPEDIENTE MONOPOLIO CERO", "outlet_en": "MONOPOLY ZERO DOSSIER", "headline": "TITULAR ESPECÍFICO EN ESPAÑOL CON EL NOMBRE DE LA MARCA Y LA CIFRA DEL ESCÁNDALO", "headline_en": "SPECIFIC ENGLISH HEADLINE WITH BRAND NAME AND SCANDAL FIGURE", "highlight": "CIFRA O MARCA CLAVE", "highlight_en": "KEY FIGURE OR BRAND", "sfx": "paper_shuffle"}},
        {{"i": 5, "type": "real_video", "visual_mode": "ai_exact", "desc": "Ultra-specific documentary scene of the secret mechanism, contract, laboratory or iconic moment of '{topic_title}'", "stock_queries": ["specific concrete scene query"], "sfx": null}},
        {{"i": 6, "type": "real_photo", "desc": "Real verified photograph of official product, headquarters, or court document in floating card", "sfx": null}},
        {{"i": 7, "type": "real_video", "visual_mode": "stock", "desc": "High-impact real video of corporate dominance, courtroom, or market monopoly", "stock_queries": ["specific industrial courtroom query"], "sfx": null}},
        {{"i": 8, "type": "stat_slam", "value": "CIFRA REAL (ej. $1.7B, 90%)", "label": "ETIQUETA EN ESPAÑOL", "label_en": "ENGLISH LABEL", "sub": "DATO CLAVE ES", "sub_en": "KEY FACT EN", "badge": "CASO REAL", "badge_en": "REAL CASE", "sfx": "impact"}},
        {{"i": 9, "type": "real_video", "visual_mode": "stock", "desc": "Dynamic motion video of the broader economic aftermath or public impact", "stock_queries": ["specific aftermath consumer scene"], "sfx": null}},
        {{"i": 10, "type": "real_video", "visual_mode": "ai_exact", "desc": "Dramatic closing cinematic visual directly illustrating the final enigma of '{topic_title}'", "stock_queries": ["dramatic final scene"], "sfx": "sub_drop"}}
      ],
      "youtube_metadata_es": {{
        "title_options": [
          "Fórmula A (Impacto Directo Boeing/Xbox): CIFRA O HECHO DE CHOQUE + MARCA + VERBO ACTIVO (ej: '346 VIDAS Perdidas: El SECRETO de Boeing ✈️', 'Xbox Pagó $69.000M Para Destruir a PlayStation 🎮', 'Google Paga $20.000M al Año a Apple por Este Botón 📱').",
          "Fórmula B (La Revelación Prohibida): AFIRMACIÓN DIRECTA + SECRETO DESTAPADO (ej: 'La Empresa Suiza que Vendió a 120 Países a la CIA 🕵️', 'DuPont Ocultó este Químico en el 99% de los Humanos 🧪', 'Tus Gafas de $300 Cuestan $15 Fabricarlas 🕶️') — ESTRICTAMENTE PROHIBIDO iniciar con preguntas pasivas como '¿Por qué...?', '¿Cómo...?' o '¿Sabías que...?'.",
          "Fórmula C (La Trampa del Monopolio): ENTIDAD + VERBO DE PODER + IMPACTO EN EL ESPECTADOR (ej: 'El Algoritmo Secreto que Disparó Tu Alquiler 🏢', 'Costco Amenazó de Muerte por Subir su Hot Dog a $1.50 🌭', 'Red Bull Gana $10.000M Sin Fabricar NADA 🥤')."
        ],
        "description": "Escribe la descripción ultra-SEO en español de 5 párrafos cortos SIN escribir jamás las palabras 'LÍNEA 1' ni numeración (texto 100% limpio listo para pegar). Párrafo 1: Gancho de 1 oración con la paradoja financiera. Párrafo 2: Dato adicional impactante. Párrafo 3: 🔴 SUSCRÍBETE a Monopolio Cero para más investigaciones como esta. Párrafo 4: 💬 Comenta qué empresa, marca o millonario quieres que destapemos. Párrafo 5: #Shorts #MonopolioCero #Finanzas #Negocios #Documental #Economia (IMPORTANTE: Usa vocabulario seguro para anunciantes en título y descripción; evita palabras como 'tráfico de armas', 'hackeo', 'drogas' o 'falsificación' que limitan el alcance en el Shorts Feed).",
        "pinned_comment": "📌 Escribe un comentario fijado POLÉMICO que divida opiniones y genere debate. Formato: Dato extra + pregunta divisiva + CTA. Ejemplo: 'Red Bull gasta más en marketing que en ingredientes. ¿Genio del negocio o estafa legal? 👇 Comenta y suscríbete para el próximo caso.'",
        "tags": ["Genera 25-30 tags SEO relevantes incluyendo: nombre de marca, nombre corporativo, industria, país, CEO si aplica, sinónimos, términos relacionados, competidores, conceptos clave. Ejemplo para Red Bull: Shorts, Monopolio Cero, Red Bull, Dietrich Mateschitz, bebidas energéticas, energy drinks, marketing, monopolio, Austria, empresa sin fábricas, publicidad extrema, Fórmula 1, Red Bull Racing, Felix Baumgartner, negocios, finanzas, documental, economía, estrategia empresarial, imperio empresarial, marca de lujo, billonarios, corporaciones, capitalismo, poder corporativo"]
      }},
      "youtube_metadata_en": {{
        "title_options": [
          "Formula A: SHOCKING NUMBER + FAMOUS BRAND + REVEAL (e.g. 'Red Bull Makes $10B Without Making ANYTHING 🤯', 'Nike Pays $2 For $200 Shoes 💀')",
          "Formula B: FORBIDDEN QUESTION + EMOJI (e.g. 'Why NOBODY Can Buy a Rolex? 🚫', 'Did You Know YOUR Beer Has ONE Single Owner? 🍺')",
          "Formula C: SECRET/TRAP + CONSEQUENCE (e.g. 'Tinder's Hidden Fee You Never Knew About 💔', 'The $65B Fraud Wall Street MISSED 💰')"
        ],
        "description": "Write 5 short paragraphs in English of ultra-SEO description WITHOUT EVER writing the words 'LINE 1' or numbers (100% clean copy-paste text). Paragraph 1: 1-sentence hook expanding the title revelation. Paragraph 2: Additional shocking fact NOT in the video. Paragraph 3: 🔴 SUBSCRIBE to Monopoly Zero for more investigations like this one. Paragraph 4: 💬 Comment which company, brand, or billionaire you want us to expose next. Paragraph 5: Block of 8-10 strategic hashtags: #Shorts #MonopolyZero #[FamousBrand] #[Industry] #Finance #Business #Documentary #Monopoly",
        "pinned_comment": "📌 Write a CONTROVERSIAL pinned comment that splits opinions and drives debate. Format: Extra fact + divisive question + CTA. Example: 'Red Bull spends more on marketing than ingredients. Business genius or legal scam? 👇 Comment and subscribe for the next case.'",
        "tags": ["Generate 25-30 relevant SEO tags including: brand name, corporate name, industry, country, CEO if applicable, synonyms, related terms, competitors, key concepts. Same depth as the Spanish tags."]
      }}
    }}"""

    data = None
    last_json_err: Exception | None = None
    retry_plan = [
        (0.7, None),
        (0.45, "gemini-flash-latest"),
        (0.35, "gemini-2.5-flash"),
    ]
    for attempt_idx, (temp_val, pref_model) in enumerate(retry_plan, 1):
        try:
            resp = generate_gemini_content(
                contents=prompt,
                json_mode=True,
                temperature=temp_val,
                preferred_model=pref_model,
            )
            parsed = safe_json_loads(resp.text)
            if not isinstance(parsed, dict):
                raise ValueError("Error decodificando estructura del Short desde Gemini.")
            data = parsed
            break
        except (json.JSONDecodeError, ValueError, Exception) as exc:
            last_json_err = exc
            if log_callback:
                log_callback(f"  [script] Reintento JSON {attempt_idx}/{len(retry_plan)} tras error: {str(exc)[:140]}")
            if attempt_idx < len(retry_plan):
                time.sleep(2 * attempt_idx)
    if not isinstance(data, dict):
        raise ValueError(f"Error decodificando estructura del Short tras {len(retry_plan)} intentos: {last_json_err}")

    if data.get("script_es"):
        data["script_es"] = _sanitize_script_conclusion(data["script_es"], topic_title=topic_title, lang="es")
    if data.get("script_en"):
        data["script_en"] = _sanitize_script_conclusion(data["script_en"], topic_title=topic_title, lang="en")

    # Blindaje central Ad-Safe para títulos, descripciones y tags de Shorts
    from modules.viral_title_engine import sanitize_viral_text, sanitize_viral_tags
    if data.get("title_es"):
        data["title_es"] = sanitize_viral_text(data["title_es"], lang="es")
    if data.get("title_en"):
        data["title_en"] = sanitize_viral_text(data["title_en"], lang="en")
    for m_key, m_lang in (("youtube_metadata_es", "es"), ("youtube_metadata_en", "en")):
        ym = data.get(m_key)
        if isinstance(ym, dict):
            if isinstance(ym.get("title_options"), list):
                ym["title_options"] = [sanitize_viral_text(t, lang=m_lang) for t in ym["title_options"]]
            if ym.get("description"):
                ym["description"] = sanitize_viral_text(ym["description"], lang=m_lang)
            if ym.get("pinned_comment"):
                ym["pinned_comment"] = sanitize_viral_text(ym["pinned_comment"], lang=m_lang)
            if isinstance(ym.get("tags"), list):
                ym["tags"] = sanitize_viral_tags(ym["tags"], lang=m_lang)

    data["style"] = style
    data["shots"] = sanitize_shorts_plan(data.get("shots", []), topic_title=topic_title, style=style)
    return data


def sanitize_shorts_plan(shots: list[dict], topic_title: str = "", style: str = "monopolio") -> list[dict]:
    """Garantiza el estándar documental broadcast de Monopolio Cero (Estándar Warner / Batgirl):
    1. DOMINANCIA DE MOVIMIENTO CONTINUO (65%+ VIDEO REAL):
       - 6 a 7 planos son VIDEOS REALES en movimiento (B-roll de stock auténtico: máquinas, dinero, oficinas, calles, servidores).
       - Evita terminantemente convertir el Short en diapositivas o fotos fijas consecutivas.
    2. PRUEBAS FOTOGRÁFICAS PRECISAS (2 FOTOS MÁXIMO):
       - Solo 2 planos usan fotografía real verificada (el rostro del CEO/fundador y la sede/edificio emblemático),
         presentadas en tarjeta flotante elegante con fondo difuminado cinemático.
    3. DOCUMENTO Y CIFRA IMPACTO (2 TARJETAS):
       - 1 titular periodístico EXPEDIENTE MONOPOLIO CERO (Plano 4) y 1 tarjeta STAT SLAM de cifra récord (Plano 8).
    4. RITMO RESPIRADO: 10 planos de 3.8s a 4.6s cada uno, permitiendo apreciar el movimiento real sin cortes epilépticos.
    """
    if shots is None:
        shots = []

    core_co = _extract_company_from_title(topic_title)
    
    from modules.channel_profiles import normalize_style
    if normalize_style(style) == "sapiens":
        # Estructura Micro-Documental de 16 planos (~4.2s-4.6s por plano = 65-75s totales)
        cadence_types = [
            "real_video",      # 1: Objeto/fenómeno imposible (0-3s)
            "real_video",      # 2: Escala visual inmersiva
            "real_photo",      # 3: Foto real verificada de laboratorio / telescópio / prototipo
            "real_video",      # 4: Mecanismo en acción
            "press_vertical",  # 5: Paper / Archivo Científico (MIT / Nature / NASA)
            "real_video",      # 6: Analogía cotidiana en movimiento
            "real_photo",      # 7: Evidencia fotográfica científica 2
            "real_video",      # 8: Demostración técnica
            "stat_slam",       # 9: 1ra cifra de impacto real
            "real_video",      # 10: Profundización científica
            "real_photo",      # 11: Foto real 3 (investigador / satélite / microscopio)
            "real_video",      # 12: Consecuencia en el mundo real
            "stat_slam",       # 13: 2da cifra o escala comparativa
            "real_video",      # 14: Implicación futura
            "real_video",      # 15: Clímax visual
            "real_video",      # 16: Cierre paradigmático y debate
        ]
    else:
        # Estructura cinematográfica fija de 10 planos garantizada
        cadence_types = [
            "real_video",      # 1: Gancho apertura con movimiento real + Title Card
            "real_photo",      # 2: Fotografía oficial del CEO / Fachada en tarjeta flotante
            "real_video",      # 3: Video de la operación / dinero / conflicto
            "press_vertical",  # 4: Expediente Monopolio Cero
            "real_video",      # 5: Video de maquinaria / fábrica / flujo financiero
            "real_photo",      # 6: Segunda fotografía oficial verificada
            "real_video",      # 7: Video de impacto / dominancia de mercado
            "stat_slam",       # 8: Cifra récord gigante ($ / %)
            "real_video",      # 9: Consecuencia / impacto económico
            "real_video"       # 10: Clímax final antes del loop / llamada a comentar
        ]

    sanitized = []
    for idx, target_type in enumerate(cadence_types):
        if idx < len(shots):
            s_data = dict(shots[idx])
        else:
            s_data = {"i": idx + 1, "desc": f"Cinematic scene {idx+1} for {core_co}"}
        
        s_data["type"] = target_type

        if target_type == "press_vertical":
            hl = str(s_data.get("headline", "")).strip()
            if not hl or "CONFIDENTIAL INVESTIGATION" in hl.upper() or "DETRÁS DE ABRIERON" in hl.upper() or "DETRÁS DE HABITACIÓN" in hl.upper() or "DETRÁS DE CÓMO" in hl.upper():
                clean_subj = re.sub(r"^(?:cómo|como|por qué|el|la|los|las)\s+", "", str(topic_title).split(":")[0], flags=re.IGNORECASE).strip().upper()[:28]
                s_data["headline"] = f"EXPEDIENTE SECRETO: {clean_subj}"
                s_data["highlight"] = clean_subj.split()[-1] if clean_subj else "SECRETO"
            hl_en = str(s_data.get("headline_en", "")).strip()
            if not hl_en or "BEHIND ABRIERON" in hl_en.upper() or "BEHIND HABITACIÓN" in hl_en.upper():
                clean_subj_en = str(topic_title).split(":")[0].strip().upper()[:28]
                s_data["headline_en"] = f"CLASSIFIED FILE: {clean_subj_en}"
                s_data["highlight_en"] = clean_subj_en.split()[-1] if clean_subj_en else "SECRET"
        elif target_type == "stat_slam":
            if not s_data.get("value"):
                s_data["value"] = "90%"
                s_data["label"] = f"CONTROL TOTAL DE {core_co.upper()}"
                s_data["sub"] = "CIENCIA VERIFICADA" if normalize_style(style) == "sapiens" else "MONOPOLIO FINANCIERO"

        sanitized.append(s_data)

    shots = sanitized[:len(cadence_types)]


    # Tercera pasada: DISEÑO SONORO MINIMALISTA (Máximo 3 a 4 SFX selectivos en todo el Short)
    has_press_sfx = False
    has_stat_sfx = False
    for i, s_data in enumerate(sanitized):
        if i == 0:
            s_data["sfx"] = "braam"
        elif s_data.get("type") in ("press_vertical", "dossier_vertical") and not has_press_sfx:
            s_data["sfx"] = "paper_shuffle"
            has_press_sfx = True
        elif s_data.get("type") == "stat_slam" and not has_stat_sfx:
            s_data["sfx"] = "impact"
            has_stat_sfx = True
        elif i == len(sanitized) - 3:
            s_data["sfx"] = "sub_drop"
        else:
            s_data["sfx"] = None

    return sanitized


# ═════════════════════════════════════════════════════════════════════════════
# 2. LOCUCIÓN Y CALIBRACIÓN DE TIEMPO (< 60s GARANTIZADO)
# ═════════════════════════════════════════════════════════════════════════════

_TRANSLATION_MAP_ES_TO_EN = {
    "ENERGÍA PRIVADA": "PRIVATE ENERGY",
    "LA VERDAD SOBRE MICROSOFT": "THE TRUTH ABOUT MICROSOFT",
    "REVELADO": "REVEALED",
    "CONTROL ENERGÉTICO": "ENERGY CONTROL",
    "IA SIN LÍMITES": "UNCHECKED AI",
    "CASO REAL": "REAL CASE",
    "PROYECTO ATÓMICO": "ATOMIC PROJECT",
    "DOMINIO TOTAL DE DATOS": "DATA DOMINANCE",
    "INVERSIÓN OCULTA": "HIDDEN INVESTMENT",
    "PARA DOMINAR LA RED": "GRID DOMINANCE",
    "FORTUNA INVISIBLE": "INVISIBLE FORTUNE",
    "SIN ESCAPATORIA": "NO ESCAPE",
    "EL FUTURO ES SUYO": "THE FUTURE IS THEIRS",
    "PUNTO DE QUIEBRE": "BREAKING POINT",
    "FECHA FINAL": "DEADLINE",
    "EL MONOPOLIO SE CONSOLIDA": "MONOPOLY LOCKED",
    "IMPACTO MASIVO": "MASSIVE IMPACT",
    "CONTROL TOTAL": "TOTAL CONTROL",
    "CONFIDENCIAL": "CONFIDENTIAL",
    "EXPEDIENTE CLASIFICADO": "CLASSIFIED DOSSIER",
    "MONOPOLIO TOTAL": "TOTAL MONOPOLY",
    "EL ROBO DEL SIGLO": "HEIST OF THE CENTURY",
    "PODER OCULTO": "HIDDEN POWER",
    "NUCLEARES PARA IA": "NUKES FOR AI",
    "MARGEN OPERATIVO": "OPERATING MARGIN",
    "RÉCORD EN LA INDUSTRIA": "INDUSTRY RECORD",
    "RECORD EN LA INDUSTRIA": "INDUSTRY RECORD",
    "MONOPOLIO DE LUJO": "LUXURY MONOPOLY",
    "EXPEDIENTE MONOPOLIO CERO": "MONOPOLY ZERO DOSSIER",
    "DEL MERCADO GLOBAL": "OF THE GLOBAL MARKET",
    "DEL MERCADO": "OF THE MARKET",
    "UNA SOLA CORPORACIÓN": "A SINGLE CORPORATION",
    "UNA SOLA EMPRESA": "ONE SINGLE COMPANY",
    "CONTROL ABSOLUTO": "ABSOLUTE CONTROL",
    "INVESTIGACIÓN": "INVESTIGATION",
    "INVESTIGACION": "INVESTIGATION",
    "ESTAFA TOTAL": "MASSIVE SCAM",
    "FRAUDE TOTAL": "MASSIVE FRAUD",
    "FRAUDE CORPORATIVO": "CORPORATE FRAUD",
    "SECRETO OCULTO": "HIDDEN SECRET",
    "LISTA NEGRA": "BLACKLISTED",
    "BENEFICIOS HISTÓRICOS": "RECORD PROFITS",
    "MILLONES EN JUEGO": "BILLIONS AT STAKE",
    "IMPERIO OCULTO": "HIDDEN EMPIRE",
    "PODER EN LA SOMBRA": "SHADOW POWER",
    "GUERRA COMERCIAL": "TRADE WAR",
    "MUERTE Y CODICIA": "GREED & DEATH",
    "ESCÁNDALO HISTÓRICO": "HISTORIC SCANDAL",
    "CODICIA CORPORATIVA": "CORPORATE GREED",
    "NEGLIGENCIA CRIMINAL": "CRIMINAL NEGLIGENCE",
}

_WORD_REPLACEMENTS_ES_TO_EN = [
    ("MONOPOLIO", "MONOPOLY"),
    ("MERCADO", "MARKET"),
    ("EMPRESA", "COMPANY"),
    ("CORPORACIÓN", "CORPORATION"),
    ("CORPORACION", "CORPORATION"),
    ("SECRETO", "SECRET"),
    ("OCULTO", "HIDDEN"),
    ("ESTAFA", "SCAM"),
    ("FRAUDE", "FRAUD"),
    ("MILLONES", "BILLIONS"),
    ("BENEFICIOS", "PROFITS"),
    ("GANANCIAS", "EARNINGS"),
    ("HISTORIA", "HISTORY"),
    ("VERDAD", "TRUTH"),
    ("PODER", "POWER"),
    ("CONTROL", "CONTROL"),
    ("INVESTIGACIÓN", "INVESTIGATION"),
    ("INVESTIGACION", "INVESTIGATION"),
    ("EXPEDIENTE", "DOSSIER"),
    ("CLASIFICADO", "CLASSIFIED"),
    ("CONFIDENCIAL", "CONFIDENTIAL"),
    ("GOBIERNO", "GOVERNMENT"),
    ("GUERRA", "WAR"),
    ("REGULADORES", "REGULATORS"),
    ("SEGURIDAD", "SAFETY"),
]


def _translate_shot_text_en(text: str) -> str:
    """Traduce dinámicamente cualquier texto de un shot en español al inglés."""
    if not text or not isinstance(text, str):
        return text
    txt_up = text.strip().upper()
    if txt_up in _TRANSLATION_MAP_ES_TO_EN:
        return _TRANSLATION_MAP_ES_TO_EN[txt_up]
    res = txt_up
    for es_w, en_w in _WORD_REPLACEMENTS_ES_TO_EN:
        res = re.sub(r'\b' + es_w + r'\b', en_w, res)
    return res


def _localize_shot(sh: dict, lang: str = "es") -> dict:
    """Adapta los textos del plano (badges, estadísticas, prensa, dossiers) al idioma solicitado."""
    if lang == "es":
        res = dict(sh)
        res["lang"] = "es"
        return res
    
    localized = dict(sh)
    localized["lang"] = lang
    for field in ("text", "sub", "badge", "label", "clause", "title", "headline", "highlight", "outlet", "stamp", "stamp_text"):
        en_key = f"{field}_en"
        if en_key in sh and sh[en_key]:
            localized[field] = sh[en_key]
        elif field in sh and sh[field]:
            val = str(sh[field]).strip()
            val_up = val.upper()
            if val_up in _TRANSLATION_MAP_ES_TO_EN:
                localized[field] = _TRANSLATION_MAP_ES_TO_EN[val_up]
            else:
                localized[field] = _translate_shot_text_en(val)
    return localized


# ── VOZ CON EMOCIÓN DINÁMICA (3 segmentos: gancho/cuerpo/remate) ──
def _generate_emotional_voice(clean_text: str, out_voice: Path, voice_id: str, lang: str, log_callback=None) -> bool:
    """Genera voz en 3 segmentos emocionales (gancho, cuerpo, remate).
    Soporta ElevenLabs nativo y conmutación automática al respaldo de estudio afinado acústicamente
    si la cuota de ElevenLabs está agotada.
    """
    import os, re, tempfile, shutil, json
    from pathlib import Path
    import subprocess
    
    from modules.voice import (
        _synthesize_single_chunk,
        clean_narration_text,
        ElevenLabsQuotaManager,
        ElevenLabsQuotaExceededError,
        master_studio_fallback_audio,
    )
    
    from modules.config import USE_ELEVENLABS as _USE_EL
    api_key = os.getenv("ELEVENLABS_API_KEY") if _USE_EL else None
    
    # Dividir en oraciones
    sentences = re.split(r'(?<=[.!?])\s+', clean_text.strip())
    if len(sentences) < 5:
        return False
    
    # 3 segmentos emocionales
    hook = " ".join(sentences[:2])       # Primeras 2 oraciones: más expresivo
    body = " ".join(sentences[2:-2])     # Medio: informativo
    punch = " ".join(sentences[-2:])     # Últimas 2: urgente/emocional
    
    # MODO 1: ElevenLabs (si hay créditos y no está en cooldown de cuota agotada)
    if api_key and not ElevenLabsQuotaManager.is_quota_exceeded():
        segments = [
            ("GANCHO", hook,  0.55, 0.80, 0.03, 0.96),
            ("CUERPO", body,  0.58, 0.78, 0.02, 0.96),
            ("REMATE", punch, 0.55, 0.82, 0.03, 0.95),
        ]
        temp_dir = out_voice.parent / "temp_emotional_voice"
        temp_dir.mkdir(parents=True, exist_ok=True)
        segment_files = []
        try:
            for i, (name, text, stab, sim, style, speed) in enumerate(segments):
                if not text.strip():
                    continue
                seg_file = temp_dir / f"emo_seg_{i}_{name.lower()}.mp3"
                _log(log_callback, f"  🎭 [ElevenLabs {name}] {len(text)} chars | stability={stab} similarity={sim} speed={speed}")
                chars = _synthesize_single_chunk(
                    text, seg_file, voice_id, "eleven_multilingual_v2", api_key,
                    stability=stab, similarity_boost=sim, style=style, speed=speed,
                    previous_text=segments[i-1][1][-200:] if i > 0 else None,
                    next_text=segments[i+1][1][:200] if i < len(segments)-1 else None,
                )
                if not seg_file.exists() or seg_file.stat().st_size < 2000:
                    segment_files = []
                    break
                wav_file = temp_dir / f"emo_seg_{i}.wav"
                pad_filter = "apad=pad_dur=0.12" if i < len(segments) - 1 else "anull"
                try:
                    subprocess.run(
                        ["ffmpeg", "-y", "-i", str(seg_file), "-af", pad_filter, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(wav_file)],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30
                    )
                except Exception as _e_pad:
                    print(f"[shorts-voice] Error padding wav: {_e_pad}")
                if wav_file.exists() and wav_file.stat().st_size > 1000:
                    segment_files.append(wav_file)
                else:
                    segment_files.append(seg_file)
            
            if len(segment_files) >= 2:
                concat_list = temp_dir / "concat_list.txt"
                with open(concat_list, "w", encoding="utf-8") as f:
                    for sf in segment_files:
                        f.write(f"file '{sf.resolve().as_posix()}'\n")
                concat_wav = temp_dir / "emotional_full.wav"
                try:
                    subprocess.run([
                        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
                        "-c:a", "pcm_s16le", "-ar", "48000", str(concat_wav)
                    ], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=45)
                except Exception as _e_cat:
                    print(f"[shorts-voice] Error concat wav: {_e_cat}")
                if concat_wav.exists() and concat_wav.stat().st_size > 5000:
                    try:
                        subprocess.run([
                            "ffmpeg", "-y", "-i", str(concat_wav),
                            "-codec:a", "libmp3lame", "-b:a", "256k", str(out_voice)
                            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45)
                    except Exception as _e_enc:
                        print(f"[shorts-voice] Error encoding mp3: {_e_enc}")
                    shutil.rmtree(temp_dir, ignore_errors=True)
                    if out_voice.exists() and out_voice.stat().st_size > 5000:
                        _log(log_callback, f"  ✅ Voz emocional ElevenLabs (3 segmentos) generada OK.")
                        return True
        except (ElevenLabsQuotaExceededError, Exception) as e_emo:
            shutil.rmtree(temp_dir, ignore_errors=True)
            err_str = str(e_emo)
            if isinstance(e_emo, ElevenLabsQuotaExceededError) or any(x in err_str.lower() for x in ("quota_exceeded", "exceeds your quota", "insufficient_credits", "credits remaining", "payment_required", "payment_issue", "payment", "failed or incomplete payment", "invoice", "unauthorized", "subscription", "401", "402", "403", "429")):
                ElevenLabsQuotaManager.mark_quota_exceeded(err_str)
                _log(log_callback, "  ⚠️ [ElevenLabs]: Créditos agotados. Conmutando a voz emocional de estudio gratuita...")
            else:
                _log(log_callback, f"  ⚠️ Voz emocional ElevenLabs falló: {e_emo}, activando respaldo de estudio...")
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    # MODO 1.5: VOZ HUMANA GENERATIVA GRATUITA (Gemini 2.5 Flash TTS 'Orus' - Fluidez Humana Real $0.00)
    try:
        from modules.voice import _synthesize_gemini_tts_chunk
        _log(log_callback, "  🎙️ [Respaldo Generativo Humano Nivel 2]: Sintetizando locución con Gemini 2.5 Flash TTS ('Orus')...")
        temp_gdir = out_voice.parent / "temp_gemini_short_tts"
        temp_gdir.mkdir(parents=True, exist_ok=True)
        g_wav = temp_gdir / "gemini_short_raw.wav"
        if _synthesize_gemini_tts_chunk(clean_text, g_wav, voice_name="Orus", lang=lang, is_short=True):
            master_studio_fallback_audio(g_wav, out_voice, is_short=True)
            shutil.rmtree(temp_gdir, ignore_errors=True)
            if out_voice.exists() and out_voice.stat().st_size > 5000:
                _log(log_callback, "  ✅ Voz humana generativa (Gemini 2.5 Flash TTS 'Orus' + EQ Broadcast) generada OK.")
                try:
                    rep_f = out_voice.parent / "voice_casting_report.json"
                    rep_data = {
                        "key": "predeterminada",
                        "voice_id": "N2HSRirbsHTZ8DE2WqjB",
                        "base_voice": "N2HSRirbsHTZ8DE2WqjB",
                        "fallback_active": True,
                        "fallback_provider": "gemini_2_5_flash_human_tts",
                        "fallback_voice": "Orus",
                        "name": "Voz Oficial Monopolio Cero (Gemini 2.5 Flash Human TTS - Orus)",
                        "status": "fallback_active"
                    }
                    rep_f.write_text(json.dumps(rep_data, indent=2, ensure_ascii=False), encoding="utf-8")
                except Exception:
                    pass
                return True
        shutil.rmtree(temp_gdir, ignore_errors=True)
    except Exception as e_gshort:
        _log(log_callback, f"  ⚠️ Aviso Gemini 2.5 TTS Short: {e_gshort}")

    # MODO 2: RESPALDO DE ESTUDIO ACÚSTICO SECUNDARIO (Edge-TTS Afinada con Modulación Emocional en 3 Segmentos)
    try:
        import asyncio, edge_tts
        is_es = lang.lower().startswith("es")
        fallback_voice = "es-MX-JorgeNeural" if is_es else "en-US-ChristopherNeural"
        _log(log_callback, f"  🎙️ [Respaldo Acústico Oficial]: Generando 3 segmentos emocionales con {fallback_voice}...")

        fb_segments = [
            ("GANCHO", hook, "+2%", "+1Hz"),
            ("CUERPO", body, "-3%", "-1Hz"),
            ("REMATE", punch, "+0%", "+0Hz"),
        ]

        temp_dir = out_voice.parent / "temp_emotional_fallback"
        temp_dir.mkdir(parents=True, exist_ok=True)
        segment_files = []

        async def _synth_seg(txt, out_p, r, p):
            comm = edge_tts.Communicate(txt, fallback_voice, rate=r, pitch=p)
            await comm.save(str(out_p))

        for i, (name, txt, r, p) in enumerate(fb_segments):
            if not txt.strip():
                continue
            seg_mp3 = temp_dir / f"fb_seg_{i}.mp3"
            asyncio.run(_synth_seg(txt, seg_mp3, r, p))
            seg_wav = temp_dir / f"fb_seg_{i}.wav"
            try:
                subprocess.run(
                    ["ffmpeg", "-y", "-i", str(seg_mp3), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(seg_wav)],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30
                )
            except Exception:
                pass
            if seg_wav.exists() and seg_wav.stat().st_size > 1000:
                segment_files.append(seg_wav)

        if len(segment_files) >= 2:
            concat_list = temp_dir / "concat_list.txt"
            with open(concat_list, "w", encoding="utf-8") as f:
                for sf in segment_files:
                    f.write(f"file '{sf.resolve().as_posix()}'\n")

            concat_wav = temp_dir / "concat_merged.wav"
            try:
                subprocess.run([
                    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
                    "-c:a", "pcm_s16le", "-ar", "48000", str(concat_wav)
                ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45)
            except Exception:
                pass

            if concat_wav.exists() and concat_wav.stat().st_size > 5000:
                master_studio_fallback_audio(concat_wav, out_voice, is_short=True)
                shutil.rmtree(temp_dir, ignore_errors=True)

                if out_voice.exists() and out_voice.stat().st_size > 5000:
                    _log(log_callback, f"  ✅ Voz emocional de estudio (3-segmentos + EQ broadcast) generada OK.")
                    try:
                        rep_f = out_voice.parent / "voice_casting_report.json"
                        rep_data = {
                            "key": "predeterminada",
                            "voice_id": "N2HSRirbsHTZ8DE2WqjB",
                            "base_voice": "N2HSRirbsHTZ8DE2WqjB",
                            "fallback_active": True,
                            "fallback_provider": "edge_tts_studio_match",
                            "fallback_voice": fallback_voice,
                            "name": f"Voz Oficial Monopolio Cero ({fallback_voice} Emotional Studio)",
                            "status": "fallback_active"
                        }
                        rep_f.write_text(json.dumps(rep_data, indent=2, ensure_ascii=False), encoding="utf-8")
                    except Exception:
                        pass
                    return True
        shutil.rmtree(temp_dir, ignore_errors=True)
    except Exception as e_fb:
        _log(log_callback, f"  ⚠️ Fallback emocional de estudio falló: {e_fb}")
        shutil.rmtree(temp_dir, ignore_errors=True)

    return False



def generate_short_audio(script_text: str, out_voice: Path, lang: str = "es", log_callback=None) -> tuple[Path, float]:
    """Genera la locución profesional en TOMA MAESTRA CONTINUA (Single Master Take) con máxima fluidez y cero repetición."""
    out_voice.parent.mkdir(parents=True, exist_ok=True)
    from modules.voice import clean_narration_text, generate_voice_elevenlabs
    OFFICIAL_VOICE_ID = "N2HSRirbsHTZ8DE2WqjB"

    # Limpieza fonética broadcast según idioma y deduplicación
    clean_text = clean_narration_text(script_text, lang=lang)
    clean_text = _deduplicate_script_sentences(clean_text)
    clean_text = re.sub(r"\bvs\.?\b", "versus", clean_text, flags=re.IGNORECASE)

    _log(log_callback, f"🎙️ [Shorts Pro Master Take]: Generando locución [{lang.upper()}] continua ({len(clean_text)} caracteres)...")

    # Sintetizar en UNA SOLA TOMA CONTINUA para prosodia humana perfecta sin cortes ni costuras
    success = False
    try:
        generate_voice_elevenlabs(clean_text, out_voice, voice_id=OFFICIAL_VOICE_ID, log_callback=log_callback, is_short=True)
        if out_voice.exists() and out_voice.stat().st_size > 5000:
            success = True
            _log(log_callback, f"✅ [Shorts Pro]: Locución maestra [{lang.upper()}] generada con éxito.")
    except Exception as e_gen:
        _log(log_callback, f"⚠️ [Shorts Pro]: Error en generador de voz: {e_gen}")

    if not success or not out_voice.exists() or out_voice.stat().st_size <= 5000:
        raise RuntimeError(f"Fallo crítico generando audio de Short para '{out_voice.name}'")

    # Audio Polish: Aplicar micro fade-in de 15ms para eliminar cualquier pop/clic inicial del transitorio
    temp_polish = out_voice.with_suffix(".temp_polish.mp3")
    try:
        cmd_polish = [
            "ffmpeg", "-y", "-i", str(out_voice),
            "-filter:a", "afade=t=in:ss=0:d=0.015",
            "-codec:a", "libmp3lame", "-b:a", "256k",
            str(temp_polish)
        ]
        res_pol = subprocess.run(cmd_polish, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=25)
        if res_pol.returncode == 0 and temp_polish.exists() and temp_polish.stat().st_size > 5000:
            temp_polish.replace(out_voice)
        else:
            temp_polish.unlink(missing_ok=True)
    except Exception:
        temp_polish.unlink(missing_ok=True)

    # Medir duración real con ffprobe
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
           "-of", "default=noprint_wrappers=1:nokey=1", str(out_voice)]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    except Exception:
        res = subprocess.CompletedProcess(args=cmd, returncode=1, stdout="")
    raw_dur = float(res.stdout.strip()) if res.returncode == 0 and res.stdout.strip() else 42.0

    _log(log_callback, f"⏱️ [Shorts Pro]: Duración final de locución [{lang.upper()}]: {raw_dur:.2f}s.")

    # Calibrar rigurosamente a < 53 segundos
    if raw_dur > 53.0:
        speed_ratio = min(1.14, raw_dur / 51.0)
        _log(log_callback, f"⚡ [Shorts Pro]: Ajustando cadencia dinámica x{speed_ratio:.2f} (<52s)...")
        temp_voice = out_voice.with_suffix(".temp_orig.mp3")
        out_voice.rename(temp_voice)
        cmd_speed = [
            "ffmpeg", "-y", "-i", str(temp_voice),
            "-filter:a", f"atempo={speed_ratio:.3f}",
            "-codec:a", "libmp3lame", "-b:a", "256k",
            str(out_voice)
        ]
        try:
            _res_speed = subprocess.run(cmd_speed, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace', timeout=60)
        except Exception:
            _res_speed = subprocess.CompletedProcess(args=cmd_speed, returncode=1, stderr="timeout")
        temp_voice.unlink(missing_ok=True)
        raw_dur = raw_dur / speed_ratio

    return out_voice, raw_dur
# ═════════════════════════════════════════════════════════════════════════════
# 3. RENDERIZADORES DE PLANOS CINEMATOGRÁFICOS 9:16 (1080x1920)
# ═════════════════════════════════════════════════════════════════════════════

def _wrap_text_lines(txt: str, font: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    """Divide un texto en líneas para que ninguna sobrepase el ancho máximo especificado."""
    words = txt.split()
    if not words:
        return []
    lines = []
    cur = ""
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    for w in words:
        cand = (cur + " " + w).strip()
        bb = dummy.textbbox((0, 0), cand, font=font)
        if (bb[2] - bb[0]) <= max_w:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render_vertical_stat_slam(spec: dict, out_mp4: Path, duration: float, bg_source=None) -> Path:
    """Renderiza un impacto numérico gigante en 9:16 con contador o valor llamativo sobre fondo real.
    Diseñado con placa de cristal noir obsidian, tipografía autoritaria de alto contraste (blanco puro y oro brillante)
    y sombras 3D para garantizar legibilidad 100% nítida en pantallas móviles."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    val_text = str(spec.get("value", "90%")).strip().upper()
    label_text = str(spec.get("label", "DEL MERCADO GLOBAL")).strip().upper()
    sub_text = str(spec.get("sub", "UNA SOLA CORPORACIÓN")).strip().upper()
    badge_text = str(spec.get("badge", "CONTROL ABSOLUTO")).strip().upper()

    # Tipografía de impacto
    f_bdg = _get_font("segoeuib.ttf", 30)
    v_len = len(val_text)
    v_size = 210 if v_len <= 5 else (180 if v_len <= 11 else 150)
    f_val = _get_font("BebasNeue.ttf", v_size)
    f_lbl = _get_font("segoeuib.ttf", 60)
    f_sub = _get_font("segoeuib.ttf", 42)

    # 1. Preparar lienzo de tarjeta con sombra
    card_canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dummy = ImageDraw.Draw(card_canvas)

    lbl_lines = _wrap_text_lines(label_text, f_lbl, 820)
    sub_lines = _wrap_text_lines(sub_text, f_sub, 820) if sub_text else []

    vb = dummy.textbbox((0, 0), val_text, font=f_val)
    val_h = vb[3] - vb[1]
    lbl_h = len(lbl_lines) * 72
    sub_h = len(sub_lines) * 52 if sub_lines else 0

    card_w = 940
    card_h = 40 + (50 if badge_text else 0) + 20 + val_h + 24 + 3 + 24 + lbl_h + (16 + sub_h if sub_lines else 0) + 36
    card_x0 = (W - card_w) // 2
    card_x1 = card_x0 + card_w
    card_cy = H // 2 - 40
    card_y0 = card_cy - (card_h // 2)
    card_y1 = card_y0 + card_h

    # Sombra profunda difusa
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    s_draw.rounded_rectangle([card_x0 - 8, card_y0 - 4, card_x1 + 8, card_y1 + 16], radius=28, fill=(0, 0, 0, 190))
    shadow = shadow.filter(ImageFilter.GaussianBlur(24))
    card_canvas = Image.alpha_composite(card_canvas, shadow)

    draw = ImageDraw.Draw(card_canvas, "RGBA")
    # Placa base de cristal noir obsidian
    draw.rounded_rectangle([card_x0, card_y0, card_x1, card_y1], radius=24, fill=(11, 13, 18, 240), outline=(212, 160, 23, 210), width=3)
    # Filete superior de acento dorado
    draw.rounded_rectangle([card_x0 + 40, card_y0 + 2, card_x1 - 40, card_y0 + 6], radius=2, fill=(255, 215, 0, 240))

    cur_y = card_y0 + 36
    # 1. Badge Pill
    if badge_text:
        b_str = f"[ {badge_text} ]"
        bb = draw.textbbox((0, 0), b_str, font=f_bdg)
        bw = bb[2] - bb[0]
        bh = bb[3] - bb[1]
        pill_w = bw + 44
        pill_h = bh + 18
        px0 = W // 2 - pill_w // 2
        draw.rounded_rectangle([px0, cur_y, px0 + pill_w, cur_y + pill_h], radius=10, fill=(24, 26, 36, 255), outline=(255, 204, 0, 230), width=2)
        draw.text((W // 2 - bw // 2, cur_y + 8), b_str, font=f_bdg, fill=(255, 215, 0, 255))
        cur_y += pill_h + 24

    # 2. Número gigante
    vb = draw.textbbox((0, 0), val_text, font=f_val)
    vw = vb[2] - vb[0]
    val_draw_y = cur_y - vb[1]
    for ox, oy in [(-5, -5), (5, 5), (-5, 5), (5, -5), (0, 7), (0, -7), (7, 0), (-7, 0)]:
        draw.text((W // 2 - vw // 2 + ox, val_draw_y + oy), val_text, font=f_val, fill=(0, 0, 0, 255))
    draw.text((W // 2 - vw // 2, val_draw_y), val_text, font=f_val, fill=(255, 222, 45, 255))
    cur_y += val_h + 28

    # 3. Línea divisoria dorada con diamante
    rule_w = 480
    draw.line([(W // 2 - rule_w // 2, cur_y), (W // 2 + rule_w // 2, cur_y)], fill=(212, 160, 23, 230), width=3)
    draw.polygon([(W // 2 - 7, cur_y), (W // 2, cur_y - 7), (W // 2 + 7, cur_y), (W // 2, cur_y + 7)], fill=(255, 222, 45, 255))
    cur_y += 28

    # 4. Etiqueta principal (Blanco puro, negrita 60px con sombra)
    for line in lbl_lines:
        lb = draw.textbbox((0, 0), line, font=f_lbl)
        lw = lb[2] - lb[0]
        ly = cur_y - lb[1]
        for ox, oy in [(-4, -4), (4, 4), (-4, 4), (4, -4), (0, 5), (0, -5), (5, 0), (-5, 0)]:
            draw.text((W // 2 - lw // 2 + ox, ly + oy), line, font=f_lbl, fill=(0, 0, 0, 255))
        draw.text((W // 2 - lw // 2, ly), line, font=f_lbl, fill=(255, 255, 255, 255))
        cur_y += 72

    cur_y += 8

    # 5. Subtexto complementario (Oro eléctrico 42px con sombra)
    if sub_lines:
        for line in sub_lines:
            sb = draw.textbbox((0, 0), line, font=f_sub)
            sw = sb[2] - sb[0]
            sy = cur_y - sb[1]
            for ox, oy in [(-3, -3), (3, 3), (-3, 3), (3, -3), (0, 4), (0, -4), (4, 0), (-4, 0)]:
                draw.text((W // 2 - sw // 2 + ox, sy + oy), line, font=f_sub, fill=(0, 0, 0, 255))
            draw.text((W // 2 - sw // 2, sy), line, font=f_sub, fill=(255, 215, 0, 255))
            cur_y += 52

    # Recorte con margen de la tarjeta para escalado eficiente
    crop_margin = 40
    crop_y0 = max(0, card_y0 - crop_margin)
    crop_y1 = min(H, card_y1 + crop_margin)
    crop_x0 = max(0, card_x0 - crop_margin)
    crop_x1 = min(W, card_x1 + crop_margin)
    card_cropped = card_canvas.crop((crop_x0, crop_y0, crop_x1, crop_y1))
    cropped_w, cropped_h = card_cropped.size
    cx_center = crop_x0 + cropped_w // 2
    cy_center = crop_y0 + cropped_h // 2

    bg_pil = _prepare_bg_image(bg_source, darken=0.45)

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    for f_idx in range(n_frames):
        t = f_idx / float(FPS)
        if t < 0.15:
            slam = 1.0 + 0.06 * ((0.15 - t) / 0.15)**2
            alpha = t / 0.15
        else:
            slam = 1.0
            alpha = 1.0

        zoom = 1.0 + (t / max(1.0, duration)) * 0.04
        scale = slam * zoom

        nw = int(cropped_w * scale)
        nh = int(cropped_h * scale)
        scaled_card = card_cropped.resize((nw, nh), Image.Resampling.BILINEAR)

        if alpha < 1.0:
            a_arr = np.array(scaled_card)
            a_arr[:, :, 3] = (a_arr[:, :, 3].astype(float) * alpha).astype("uint8")
            scaled_card = Image.fromarray(a_arr)

        pos_x = cx_center - nw // 2
        pos_y = cy_center - nh // 2

        frame = bg_pil.copy()
        frame.paste(scaled_card, (pos_x, pos_y), scaled_card)
        proc.stdin.write(np.array(frame).tobytes())

    proc.stdin.close()
    try:
        proc.wait(timeout=max(60, int(duration * 20)))
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)
    return out_mp4



def render_vertical_press_card(spec: dict, out_mp4: Path, duration: float, bg_source=None) -> Path:
    """Renderiza un recorte de periódico de investigación master-grade en 9:16:
    - Tipografía masiva de titular periodístico (Times New Roman Bold 48-66px), 100% legible en móviles.
    - Barrido dinámico de resaltador amarillo neón que dibuja bajo tinta negra pura (cero texto turbio).
    - Cabecera auténtica con filetes dobles ornamentales y metadatos de edición exclusiva localizados.
    - Fotografía de archivo/evidencia judicial real integrada con pie de foto de prensa y estilo fotoperiodístico.
    - Columnas densas de micro-texto periodístico auténtico y sello rojo (EXPEDIENTE // CLASIFICADO o CONFIDENTIAL // EXHIBIT A) sin truncar.
    - Cámara lenta cinematográfica en push-in hacia el titular.
    """
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    lang = str(spec.get("lang", "es")).strip().lower()
    is_es = (lang == "es")

    # ── Integridad editorial: no imitar medios reales sin fuente verificada ──
    _safe = sanitize_press_item(spec, context="shorts_vertical_press_card")
    default_mast = HOUSE_MASTHEAD.get("es", "ARCHIVOS MONOPOLIO CERO") if is_es else HOUSE_MASTHEAD.get("en", "MONOPOLY ZERO FILES")
    outlet = str(_safe.get("outlet", default_mast)).strip().upper()

    default_headline = "INVESTIGACIÓN CONFIDENCIAL REVELA MONOPOLIO" if is_es else "CONFIDENTIAL INVESTIGATION REVEALS MONOPOLY"
    headline = str(_safe.get("headline", default_headline)).strip()

    default_sub = (
        "Las autoridades antimonopolio abren una investigación formal tras revelarse documentos internos confidenciales."
        if is_es else
        "Antitrust regulatory agencies launch formal probe following unsealed internal corporate filings."
    )
    sub_raw = str(_safe.get("sub", _safe.get("subheadline", default_sub))).strip()

    # Tipografías especializadas de prensa
    font_mast = _get_font("timesbd.ttf", 58)
    font_meta = _get_font("georgia.ttf", 16)
    font_sub = _get_font("timesi.ttf", 25)
    font_caption = _get_font("timesi.ttf", 14)
    font_body = _get_font("times.ttf", 11)
    font_stamp = _get_font("BebasNeue.ttf", 46)

    # Calibrar tamaño de fuente del titular según su extensión para máximo impacto y legibilidad
    hl_len = len(headline)
    if hl_len < 36:
        head_size = 66
    elif hl_len < 62:
        head_size = 60
    elif hl_len < 90:
        head_size = 54
    else:
        head_size = 48
    font_head = _get_font("timesbd.ttf", head_size)

    # Hoja de periódico vertical de alta fidelidad
    card_w, card_h = 980, 1420

    # 1. Textura de papel prensa envejecido con micro-fibras
    np.random.seed(42)
    paper_arr = np.full((card_h, card_w, 3), [246, 242, 232], dtype=np.float32)
    noise = np.random.normal(0, 3.2, (card_h, card_w, 3)).astype(np.float32)
    paper_arr += noise

    # Viñeta de bordes y envejecimiento de extremos
    yy, xx = np.mgrid[0:card_h, 0:card_w].astype(np.float32)
    dx = np.minimum(xx, card_w - xx) / (card_w * 0.5)
    dy = np.minimum(yy, card_h - yy) / (card_h * 0.5)
    aging = np.clip(np.minimum(dx, dy) / 0.12, 0.0, 1.0)
    paper_arr = paper_arr * (0.93 + 0.07 * aging[..., None])

    # Pliegue central sutil
    fold_dist = np.abs(xx - card_w * 0.5)
    fold_shadow = np.exp(-((fold_dist - 2) ** 2) / 26.0) * 0.05
    paper_arr = paper_arr * (1.0 - fold_shadow[..., None])
    paper_arr = np.clip(paper_arr, 0, 255).astype(np.uint8)

    base_sheet = Image.fromarray(paper_arr).convert("RGBA")
    sd_b = ImageDraw.Draw(base_sheet)

    # Cabecera periodística
    sd_b.line([(50, 48), (card_w - 50, 48)], fill=(20, 20, 20), width=4)
    mb = sd_b.textbbox((0, 0), outlet, font=font_mast)
    sd_b.text(((card_w - (mb[2]-mb[0])) // 2, 60), outlet, font=font_mast, fill=(15, 15, 15))
    sd_b.line([(50, 134), (card_w - 50, 134)], fill=(30, 30, 30), width=2)

    # Metadatos de edición localizados
    meta_vol = "VOL. CLXVI NO. 48"
    meta_mid = "INVESTIGACIÓN FINANCIERA · INFORME ESPECIAL · ARCHIVO" if is_es else "FINANCIAL INVESTIGATION · SPECIAL REPORT · ARCHIVE"
    meta_date = "OCTUBRE 2026 · $2.50" if is_es else "OCTOBER 2026 · $2.50"

    sd_b.text((55, 144), meta_vol, font=font_meta, fill=(70, 70, 70))
    mb_mid = sd_b.textbbox((0, 0), meta_mid, font=font_meta)
    sd_b.text(((card_w - (mb_mid[2]-mb_mid[0])) // 2, 144), meta_mid, font=font_meta, fill=(50, 50, 50))
    sd_b.text((card_w - 55, 144), meta_date, font=font_meta, fill=(70, 70, 70), anchor="ra")
    sd_b.line([(50, 172), (card_w - 50, 172)], fill=(25, 25, 25), width=1)

    # Helper de ajuste de línea
    def _wrap_headline(txt, fnt, max_w):
        words = txt.split()
        res = []
        cur = ""
        for w in words:
            cand = (cur + " " + w).strip()
            bb = sd_b.textbbox((0, 0), cand, font=fnt)
            if (bb[2] - bb[0]) <= max_w:
                cur = cand
            else:
                if cur:
                    res.append(cur)
                cur = w
        if cur:
            res.append(cur)
        return res

    lines = _wrap_headline(headline, font_head, card_w - 120)

    # Calcular posiciones y cajas de cada línea del titular
    ty = 202
    line_sp = int(head_size * 1.22)
    line_boxes = []
    for l in lines[:3]:
        bb = sd_b.textbbox((0, 0), l, font=font_head)
        lw = bb[2] - bb[0]
        line_boxes.append((58, ty, lw, l))
        ty += line_sp

    # Subtitular de contexto
    ty += 14
    sub_lines = _wrap_headline(sub_raw, font_sub, card_w - 120)
    for sl in sub_lines[:2]:
        sd_b.text((58, ty), sl, font=font_sub, fill=(65, 60, 55, 255))
        ty += 34

    sd_b.line([(50, ty + 16), (card_w - 50, ty + 16)], fill=(120, 115, 105), width=1)
    ty += 36

    # Sección intermedia: Fotografía de archivo a la derecha
    photo_w, photo_h = 380, 250
    photo_x = card_w - 55 - photo_w
    photo_y = ty
    inner_w = photo_w - 4
    inner_h = photo_h - 4

    photo_loaded = None
    candidate_sources = [bg_source, spec.get("image_path"), spec.get("photo_path"), spec.get("asset_path")]
    assets_dir = out_mp4.parent / "assets"
    if assets_dir.exists():
        candidate_sources.extend(sorted(list(assets_dir.glob("*.jpg")) + list(assets_dir.glob("*.png")) + list(assets_dir.glob("*.jpeg"))))
    parent_assets = out_mp4.parent.parent / "assets"
    if parent_assets.exists():
        candidate_sources.extend(sorted(list(parent_assets.glob("*.jpg")) + list(parent_assets.glob("*.png")) + list(parent_assets.glob("*.jpeg"))))

    for cand in candidate_sources:
        if not cand:
            continue
        try:
            if isinstance(cand, (str, Path)):
                cp = Path(cand)
                if cp.exists() and cp.is_file():
                    if cp.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp'):
                        photo_loaded = Image.open(str(cp)).convert("RGB")
                        break
                    elif cp.suffix.lower() in ('.mp4', '.mov', '.webm'):
                        tmp_pf = out_mp4.parent / f"_tmp_press_p_{os.getpid()}_{np.random.randint(100, 999)}.jpg"
                        try:
                            subprocess.run(['ffmpeg', '-y', '-ss', '00:00:01', '-i', str(cp), '-vframes', '1', '-q:v', '2', str(tmp_pf)],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
                        except Exception:
                            pass
                        if tmp_pf.exists():
                            photo_loaded = Image.open(str(tmp_pf)).convert("RGB")
                            tmp_pf.unlink(missing_ok=True)
                            break
            elif isinstance(cand, Image.Image):
                photo_loaded = cand.convert("RGB")
                break
        except Exception:
            continue

    if photo_loaded is not None:
        p_fit = ImageOps.fit(photo_loaded, (inner_w, inner_h), method=Image.Resampling.LANCZOS)
        p_gray = ImageOps.grayscale(p_fit)
        p_contrast = ImageEnhance.Contrast(p_gray).enhance(1.4)
        p_sharp = ImageEnhance.Sharpness(p_contrast).enhance(1.3)
        p_tinted = ImageOps.colorize(p_sharp, black=(24, 22, 20), white=(242, 238, 228))
        arr_p = np.array(p_tinted, dtype=np.float32)
        np.random.seed(101)
        p_grain = np.random.normal(0, 4.5, arr_p.shape)
        arr_p = np.clip(arr_p + p_grain, 0, 255).astype(np.uint8)
        photo_img = Image.fromarray(arr_p)
    else:
        # Fallback forense de alta fidelidad: placa de expediente judicial con marcas y sellos auténticos (NUNCA rectángulo gris vacío)
        p_bg = np.full((inner_h, inner_w, 3), [228, 222, 210], dtype=np.float32)
        np.random.seed(42)
        p_bg += np.random.normal(0, 3.0, (inner_h, inner_w, 3)).astype(np.float32)
        p_bg = np.clip(p_bg, 0, 255).astype(np.uint8)
        photo_img = Image.fromarray(p_bg)
        p_draw = ImageDraw.Draw(photo_img)
        p_draw.rectangle([8, 8, inner_w - 8, inner_h - 8], outline=(120, 115, 105), width=1)
        p_draw.rectangle([12, 12, inner_w - 12, inner_h - 12], outline=(150, 145, 135), width=1)
        p_draw.ellipse([inner_w // 2 - 50, inner_h // 2 - 50, inner_w // 2 + 50, inner_h // 2 + 50], outline=(175, 45, 45, 180), width=2)
        p_draw.ellipse([inner_w // 2 - 42, inner_h // 2 - 42, inner_w // 2 + 42, inner_h // 2 + 42], outline=(175, 45, 45, 140), width=1)
        f_fol = _get_font("timesbd.ttf", 15)
        f_fol_sub = _get_font("georgia.ttf", 11)
        hdr = "ARCHIVE EVIDENCE DOSSIER" if not is_es else "EXPEDIENTE DE EVIDENCIA JUDICIAL"
        sub_d = "ANTITRUST REGULATORY TRIBUNAL"
        hb = p_draw.textbbox((0, 0), hdr, font=f_fol)
        p_draw.text(((inner_w - (hb[2] - hb[0])) // 2, 35), hdr, font=f_fol, fill=(40, 35, 30))
        sb = p_draw.textbbox((0, 0), sub_d, font=f_fol_sub)
        p_draw.text(((inner_w - (sb[2] - sb[0])) // 2, 58), sub_d, font=f_fol_sub, fill=(90, 85, 75))
        f_seal = _get_font("BebasNeue.ttf", 18)
        s_txt = "VERIFIED" if not is_es else "OFICIAL"
        stb = p_draw.textbbox((0, 0), s_txt, font=f_seal)
        p_draw.text(((inner_w - (stb[2] - stb[0])) // 2, inner_h // 2 - 10), s_txt, font=f_seal, fill=(175, 45, 45))
        docket_txt = "DOCKET #9401-CR // EXHIBIT A-1"
        db = p_draw.textbbox((0, 0), docket_txt, font=f_fol_sub)
        p_draw.text(((inner_w - (db[2] - db[0])) // 2, inner_h - 40), docket_txt, font=f_fol_sub, fill=(80, 75, 70))

    base_sheet.paste(photo_img, (photo_x + 2, photo_y + 2))
    sd_b.rectangle([photo_x, photo_y, photo_x + photo_w, photo_y + photo_h], outline=(30, 30, 30), width=2)
    caption_txt = "FIG. 1 — EXPEDIENTE DE INVESTIGACIÓN JUDICIAL" if is_es else "FIG. 1 — OFFICIAL INVESTIGATION DOSSIER"
    sd_b.text((photo_x, photo_y + photo_h + 8), caption_txt, font=font_caption, fill=(75, 70, 65))

    # Textos periodísticos auténticos para columnas (cero barras grises de placeholder)
    line_h = 15
    if is_es:
        body_side = (
            "La comisión antimonopolio confirmó la apertura de diligencias judiciales tras la filtración "
            "de acuerdos de exclusividad y memorandos internos confidenciales. Economistas forenses testificaron "
            "bajo juramento que la concentración del mercado eliminó sistemáticamente la competencia mediante "
            "absorciones deliberadas. Representantes legales exigen medidas cautelares y auditoría integral."
        )
        col_texts = [
            "Los expedientes desclasificados revelan un esquema de cuotas obligatorias que asfixió a proveedores independientes. "
            "La fiscalía sostiene que la empresa matriz manipuló contratos de suministro y fijó umbrales mínimos de precios "
            "para consolidar una barrera comercial infranqueable.",
            "Auditorías financieras independientes documentan transferencias cruzadas que ocultaron márgenes operativos reales "
            "superiores al trescientos por ciento. Múltiples distribuidores mayoristas declararon presiones directas y "
            "amenazas inmediatas de rescisión contractual.",
            "El tribunal mercantil ha fijado un plazo perentorio para la entrega de los libros contables completos. "
            "Asociaciones de consumidores reclaman la desinversión total en filiales estratégicas y compensaciones "
            "ejemplares por prácticas anticompetitivas."
        ]
    else:
        body_side = (
            "Antitrust regulatory authorities confirmed formal proceedings following leaked internal correspondence "
            "and confidential exclusivity covenants. Economic witnesses testified under oath that aggressive consolidation "
            "neutralized regional competition through strategic acquisitions. Legal counsel demands immediate structural "
            "injunctions and punitive oversight."
        )
        col_texts = [
            "Declassified documents outline an enforcement apparatus that penalized non-compliant vendors. "
            "Federal prosecutors argue that parent holding firms rigged supply agreements to maintain insurmountable "
            "market concentration across critical distribution networks.",
            "Independent forensic audits identified systematic intercompany transactions disguising operative margins "
            "surpassing three hundred percent. Wholesale trade groups confirmed direct coercion under threat of termination.",
            "The judicial hearing will review structural remedies, including mandatory divestiture of strategic assets "
            "and remedial restitution for affected consumer markets across the nation."
        ]

    # Columna izquierda junto a la foto
    left_w = photo_x - 55 - 35
    side_lines = _wrap_text_lines(body_side, font_body, left_w)
    cy = ty
    max_side_y = photo_y + photo_h
    for sl in side_lines:
        if cy + line_h > max_side_y:
            break
        sd_b.text((55, cy), sl, font=font_body, fill=(40, 35, 30, 230))
        cy += line_h

    # Sección inferior: 3 columnas densas de texto auténtico
    ty_bot = max(cy, photo_y + photo_h + 38) + 15
    sd_b.line([(50, ty_bot - 10), (card_w - 50, ty_bot - 10)], fill=(140, 135, 125), width=1)
    if not col_texts:
        col_texts = ["El expediente completo permanece clasificado en los archivos confidenciales."]
    c3_w = (card_w - 110 - 50) // 3
    n_col = max(1, len(col_texts))
    for ci in range(3):
        cx = 55 + ci * (c3_w + 25)
        cy_col = ty_bot
        c_lines = _wrap_text_lines(col_texts[ci % n_col], font_body, c3_w)
        for cl in c_lines:
            if cy_col + line_h > card_h - 75:
                break
            sd_b.text((cx, cy_col), cl, font=font_body, fill=(42, 37, 32, 230))
            cy_col += line_h

    # Sello rojo de evidencia dinámico (EXPEDIENTE // CLASIFICADO o CONFIDENTIAL // EXHIBIT A) sin truncamiento
    stamp_txt = str(spec.get("stamp_text", spec.get("stamp", "EXPEDIENTE // CLASIFICADO" if is_es else "CONFIDENTIAL // EXHIBIT A"))).strip().upper()
    tb_st = sd_b.textbbox((0, 0), stamp_txt, font=font_stamp)
    tw_st = tb_st[2] - tb_st[0]
    th_st = tb_st[3] - tb_st[1]
    stamp_w = tw_st + 48
    stamp_h = th_st + 34

    stamp_img = Image.new("RGBA", (stamp_w, stamp_h), (0, 0, 0, 0))
    std = ImageDraw.Draw(stamp_img)
    std.rounded_rectangle([2, 2, stamp_w - 2, stamp_h - 2], radius=7, outline=(195, 25, 25, 240), width=4)
    std.rounded_rectangle([7, 7, stamp_w - 7, stamp_h - 7], radius=4, outline=(195, 25, 25, 130), width=1)
    tx_st = (stamp_w - tw_st) // 2
    ty_st = (stamp_h - th_st) // 2 - 2
    std.text((tx_st, ty_st), stamp_txt, font=font_stamp, fill=(195, 25, 25, 245))

    arr_st = np.array(stamp_img)
    np.random.seed(42)
    noise_st = np.random.uniform(0.88, 1.0, (stamp_h, stamp_w))
    arr_st[:, :, 3] = np.clip(arr_st[:, :, 3] * noise_st, 0, 255).astype(np.uint8)
    stamp_img = Image.fromarray(arr_st)
    stamp_rot = stamp_img.rotate(-7, resample=Image.BICUBIC, expand=True)

    # Preparar fondo con desenfoque cinematográfico
    bg_pil = _prepare_bg_image(bg_source, darken=0.48, blur_radius=10)

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    for f_idx in range(n_frames):
        t = f_idx / float(FPS)
        # Acercamiento lento y majestuoso en push-in (escala 1.0 a 1.05)
        scale = 1.0 + 0.05 * (f_idx / float(n_frames))
        cur_w = int(card_w * scale)
        cur_h = int(card_h * scale)

        cur_sheet = base_sheet.copy()
        sdd = ImageDraw.Draw(cur_sheet)

        # Animación de barrido del resaltador amarillo neón (de t=0.2s a t=1.0s)
        high_prog = min(1.0, max(0.0, (t - 0.2) / 0.8))
        n_lines = len(line_boxes)
        for idx_l, (lx, ly, lw, ltxt) in enumerate(line_boxes):
            l_start = idx_l / float(n_lines)
            l_end = (idx_l + 1) / float(n_lines)
            if high_prog > l_start:
                p_line = min(1.0, (high_prog - l_start) / (l_end - l_start))
                cur_hl_w = int((lw + 22) * p_line)
                if cur_hl_w > 4:
                    sdd.rounded_rectangle([lx - 8, ly - 6, lx - 8 + cur_hl_w, ly + head_size + 4],
                                          radius=8, fill=(255, 238, 25, 245))
            # Dibujar el texto en negro sólido azabache SIEMPRE SOBRE el resaltador (cero mezcla turbia)
            sdd.text((lx, ly), ltxt, font=font_head, fill=(10, 10, 10, 255))

        # Sello de evidencia cae con impacto a los 0.8s
        if t > 0.8:
            sx = card_w - stamp_rot.width - 70
            sy = card_h - stamp_rot.height - 70
            cur_sheet.paste(stamp_rot, (sx, sy), stamp_rot)

        # Redimensionar hoja si hay zoom activo
        if scale != 1.0:
            cur_card = cur_sheet.resize((cur_w, cur_h), resample=Image.BILINEAR)
        else:
            cur_card = cur_sheet

        pos_x = (W - cur_w) // 2
        pos_y = (H - cur_h) // 2 - 30

        frame = bg_pil.copy().convert("RGBA")
        # Sombra suave multicapa fotorrealista
        shd_img = Image.new("RGBA", (cur_w + 60, cur_h + 60), (0, 0, 0, 0))
        ImageDraw.Draw(shd_img).rounded_rectangle([20, 20, cur_w + 40, cur_h + 40], radius=20, fill=(0, 0, 0, 220))
        shd_img = shd_img.filter(ImageFilter.GaussianBlur(18))
        frame.paste(shd_img, (pos_x - 20, pos_y - 20), shd_img)
        frame.paste(cur_card, (pos_x, pos_y), cur_card)

        proc.stdin.write(np.array(frame.convert("RGB")).tobytes())

    proc.stdin.close()
    try:
        proc.wait(timeout=max(60, int(duration * 20)))
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)
    return out_mp4


def render_vertical_dossier(spec: dict, out_mp4: Path, duration: float, bg_source=None) -> Path:
    """Renderiza un expediente confidencial desclasificado en 9:16 de alto contraste."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    lang = str(spec.get("lang", "es")).strip().lower()
    is_es = (lang == "es")

    default_title = "EXPEDIENTE JUDICIAL #9401" if is_es else "JUDICIAL DOSSIER #9401"
    default_clause = "CONTRATO EXCLUSIVO Y TRANSFERENCIAS SECRETAS" if is_es else "EXCLUSIVE COVENANT & CONFIDENTIAL TRANSFERS"

    title_txt = str(spec.get("title", default_title)).strip().upper()
    clause_txt = str(spec.get("clause", default_clause)).strip().upper()

    font_agency = _get_font("georgia.ttf", 20)
    font_title = _get_font("timesbd.ttf", 52)
    font_clause = _get_font("timesbd.ttf", 36)
    font_stamp = _get_font("BebasNeue.ttf", 64)
    font_meta = _get_font("Montserrat.ttf", 20)

    card_w, card_h = 960, 1360
    folder = Image.new("RGBA", (card_w, card_h), (234, 228, 210, 255))
    fd = ImageDraw.Draw(folder)

    # Cabecera del expediente localizada
    agency_txt = "COMISIÓN REGULADORA ANTIMONOPOLIO // EXPEDIENTE RESTRINGIDO" if is_es else "ANTITRUST REGULATORY COMMISSION // RESTRICTED DOSSIER"
    fd.text((60, 60), agency_txt, font=font_agency, fill=(70, 70, 70))
    fd.line([(60, 95), (card_w - 60, 95)], fill=(40, 40, 40), width=3)
    fd.text((60, 120), title_txt, font=font_title, fill=(15, 15, 15))
    fd.line([(60, 185), (card_w - 60, 185)], fill=(130, 130, 130), width=1)

    # Cláusula y censura localizadas
    label_txt = "DOCUMENTO CLASIFICADO — CLÁUSULA INVESTIGADA:" if is_es else "CLASSIFIED RECORD — INVESTIGATED CLAUSE:"
    fd.text((60, 225), label_txt, font=font_meta, fill=(90, 85, 80))
    fd.text((60, 265), clause_txt, font=font_clause, fill=(20, 20, 20))

    # Barras de censura negras
    fd.rectangle([60, 360, card_w - 180, 400], fill=(15, 15, 15))
    fd.rectangle([60, 430, card_w - 80, 470], fill=(15, 15, 15))
    fd.rectangle([60, 500, card_w - 280, 540], fill=(15, 15, 15))

    # Sello rojo TOP SECRET
    stamp_w, stamp_h = 320, 85
    st_img = Image.new("RGBA", (stamp_w, stamp_h), (0, 0, 0, 0))
    st_d = ImageDraw.Draw(st_img)
    st_d.rounded_rectangle([4, 4, stamp_w - 4, stamp_h - 4], radius=6, outline=(200, 25, 25, 240), width=5)
    st_d.text((25, 12), "TOP SECRET", font=font_stamp, fill=(200, 25, 25, 240))
    st_rot = st_img.rotate(-10, resample=Image.BICUBIC, expand=True)
    folder.paste(st_rot, (card_w - st_rot.width - 60, 180), st_rot)

    bg_pil = _prepare_bg_image(bg_source, darken=0.48, blur_radius=10)

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    for f_idx in range(n_frames):
        frame_img = bg_pil.copy().convert("RGBA")
        pos_x = (W - card_w) // 2
        pos_y = (H - card_h) // 2 - 30
        f_draw = ImageDraw.Draw(frame_img, "RGBA")
        f_draw.rounded_rectangle([pos_x - 18, pos_y - 18, pos_x + card_w + 18, pos_y + card_h + 18],
                                 radius=20, fill=(0, 0, 0, 220))
        frame_img.paste(folder, (pos_x, pos_y), folder)
        proc.stdin.write(np.array(frame_img.convert("RGB")).tobytes())

    proc.stdin.close()
    try:
        proc.wait(timeout=max(60, int(duration * 20)))
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)
    return out_mp4


def render_vertical_badge_text(spec: dict, out_mp4: Path, duration: float, bg_source=None) -> Path:
    """Renderiza una tarjeta de texto cinematográfico con sticker MagnatesMedia sobre metraje real.
    Diseñado con placa glassmorphism noir, tipografía autoritaria de alto impacto y sombras 3D garantizadas."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    main_text = str(spec.get("text", "MONOPOLIO TOTAL")).strip().upper()
    sub_text = str(spec.get("sub", "UNA SOLA FUENTE EN EL PLANETA")).strip().upper()
    badge_text = str(spec.get("badge", "CASO REAL")).strip().upper()

    f_bdg = _get_font("segoeuib.ttf", 30)
    m_len = len(main_text)
    m_size = 135 if m_len <= 16 else (115 if m_len <= 26 else 95)
    f_main = _get_font("BebasNeue.ttf", m_size)
    f_sub = _get_font("segoeuib.ttf", 44)

    card_canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dummy = ImageDraw.Draw(card_canvas)

    main_lines = _wrap_text_lines(main_text, f_main, 820)
    sub_lines = _wrap_text_lines(sub_text, f_sub, 820) if sub_text else []

    main_h = len(main_lines) * int(m_size * 0.95)
    sub_h = len(sub_lines) * 54 if sub_lines else 0

    card_w = 940
    card_h = 40 + (50 if badge_text else 0) + 20 + main_h + 24 + 3 + 24 + (sub_h if sub_lines else 0) + 36
    card_x0 = (W - card_w) // 2
    card_x1 = card_x0 + card_w
    card_cy = H // 2 - 40
    card_y0 = card_cy - (card_h // 2)
    card_y1 = card_y0 + card_h

    # Sombra difusa
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    s_draw.rounded_rectangle([card_x0 - 8, card_y0 - 4, card_x1 + 8, card_y1 + 16], radius=28, fill=(0, 0, 0, 190))
    shadow = shadow.filter(ImageFilter.GaussianBlur(24))
    card_canvas = Image.alpha_composite(card_canvas, shadow)

    draw = ImageDraw.Draw(card_canvas, "RGBA")
    draw.rounded_rectangle([card_x0, card_y0, card_x1, card_y1], radius=24, fill=(11, 13, 18, 240), outline=(212, 160, 23, 210), width=3)
    draw.rounded_rectangle([card_x0 + 40, card_y0 + 2, card_x1 - 40, card_y0 + 6], radius=2, fill=(255, 215, 0, 240))

    cur_y = card_y0 + 36
    if badge_text:
        b_str = f"[ {badge_text} ]"
        bb = draw.textbbox((0, 0), b_str, font=f_bdg)
        bw = bb[2] - bb[0]
        bh = bb[3] - bb[1]
        pill_w = bw + 44
        pill_h = bh + 18
        px0 = W // 2 - pill_w // 2
        draw.rounded_rectangle([px0, cur_y, px0 + pill_w, cur_y + pill_h], radius=10, fill=(24, 26, 36, 255), outline=(255, 204, 0, 230), width=2)
        draw.text((W // 2 - bw // 2, cur_y + 8), b_str, font=f_bdg, fill=(255, 215, 0, 255))
        cur_y += pill_h + 24

    for line in main_lines:
        mb = draw.textbbox((0, 0), line, font=f_main)
        mw = mb[2] - mb[0]
        ly = cur_y - mb[1]
        for ox, oy in [(-5, -5), (5, 5), (-5, 5), (5, -5), (0, 7), (0, -7), (7, 0), (-7, 0)]:
            draw.text((W // 2 - mw // 2 + ox, ly + oy), line, font=f_main, fill=(0, 0, 0, 255))
        draw.text((W // 2 - mw // 2, ly), line, font=f_main, fill=(255, 255, 255, 255))
        cur_y += int(m_size * 0.95)

    cur_y += 16
    rule_w = 480
    draw.line([(W // 2 - rule_w // 2, cur_y), (W // 2 + rule_w // 2, cur_y)], fill=(212, 160, 23, 230), width=3)
    draw.polygon([(W // 2 - 7, cur_y), (W // 2, cur_y - 7), (W // 2 + 7, cur_y), (W // 2, cur_y + 7)], fill=(255, 222, 45, 255))
    cur_y += 28

    if sub_lines:
        for line in sub_lines:
            sb = draw.textbbox((0, 0), line, font=f_sub)
            sw = sb[2] - sb[0]
            sy = cur_y - sb[1]
            for ox, oy in [(-3, -3), (3, 3), (-3, 3), (3, -3), (0, 4), (0, -4), (4, 0), (-4, 0)]:
                draw.text((W // 2 - sw // 2 + ox, sy + oy), line, font=f_sub, fill=(0, 0, 0, 255))
            draw.text((W // 2 - sw // 2, sy), line, font=f_sub, fill=(255, 215, 0, 255))
            cur_y += 54

    crop_margin = 40
    crop_y0 = max(0, card_y0 - crop_margin)
    crop_y1 = min(H, card_y1 + crop_margin)
    crop_x0 = max(0, card_x0 - crop_margin)
    crop_x1 = min(W, card_x1 + crop_margin)
    card_cropped = card_canvas.crop((crop_x0, crop_y0, crop_x1, crop_y1))
    cropped_w, cropped_h = card_cropped.size
    cx_center = crop_x0 + cropped_w // 2
    cy_center = crop_y0 + cropped_h // 2

    bg_pil = _prepare_bg_image(bg_source, darken=0.45)

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    for f_idx in range(n_frames):
        t = f_idx / float(FPS)
        if t < 0.15:
            slam = 1.0 + 0.06 * ((0.15 - t) / 0.15)**2
            alpha = t / 0.15
        else:
            slam = 1.0
            alpha = 1.0

        zoom = 1.0 + (t / max(1.0, duration)) * 0.04
        scale = slam * zoom

        nw = int(cropped_w * scale)
        nh = int(cropped_h * scale)
        scaled_card = card_cropped.resize((nw, nh), Image.Resampling.BILINEAR)

        if alpha < 1.0:
            a_arr = np.array(scaled_card)
            a_arr[:, :, 3] = (a_arr[:, :, 3].astype(float) * alpha).astype("uint8")
            scaled_card = Image.fromarray(a_arr)

        pos_x = cx_center - nw // 2
        pos_y = cy_center - nh // 2

        frame = bg_pil.copy()
        frame.paste(scaled_card, (pos_x, pos_y), scaled_card)
        proc.stdin.write(np.array(frame).tobytes())

    proc.stdin.close()
    try:
        proc.wait(timeout=max(60, int(duration * 20)))
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)
    return out_mp4


def render_vertical_opening_title_overlay(
    title: str,
    out_png: Path,
    kicker: str = "MONOPOLIO CERO",
    lang: str = "es"
) -> Path:
    """Genera una tarjeta de título cinematográfica en formato RGBA (1080x1920) para la apertura del Short.
    Ubicada en la Zona Segura Superior (Y = 315..530), completamente libre de la interfaz de YouTube Shorts
    y de los subtítulos inferiores, con estética glassmorphism noir y acento dorado en la última frase."""
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # 1. Limpieza exhaustiva de emojis y símbolos BMP/suplementarios (ej. ☕ \u2615, ⌚ \u231a) que rompen BebasNeue.ttf con un cuadro ☒
    clean_t = re.sub(r'[\u2190-\u2bff\u2600-\u27bf\ufe00-\ufe0f\u200d\U00010000-\U0010ffff]', '', str(title or ""))
    clean_t = re.sub(r'[☢️🔥⚡🚨💥👁️💰⚠️☕⌚✈️⚽]', '', clean_t).strip().upper()
    if not clean_t:
        clean_t = "MONOPOLIO CERO"

    kicker_clean = str(kicker or "MONOPOLIO CERO").strip().upper()

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dummy = ImageDraw.Draw(overlay)

    # 2. Fuentes
    font_kicker = _get_font("segoeuib.ttf", 22)
    font_title = _get_font("BebasNeue.ttf", 72)

    # 3. Ajuste de líneas de texto (máximo 880px de ancho)
    max_w = 880
    words = clean_t.split()
    lines = []
    curr = []
    for w in words:
        test = " ".join(curr + [w])
        bbox = dummy.textbbox((0, 0), test, font=font_title)
        if (bbox[2] - bbox[0]) <= max_w or not curr:
            curr.append(w)
        else:
            lines.append(" ".join(curr))
            curr = [w]
    if curr:
        lines.append(" ".join(curr))

    # Si excede 3 líneas, reducir tamaño de fuente
    if len(lines) > 3:
        font_title = _get_font("BebasNeue.ttf", 56)
        lines = []
        curr = []
        for w in words:
            test = " ".join(curr + [w])
            bbox = dummy.textbbox((0, 0), test, font=font_title)
            if (bbox[2] - bbox[0]) <= max_w or not curr:
                curr.append(w)
            else:
                lines.append(" ".join(curr))
                curr = [w]
        if curr:
            lines.append(" ".join(curr))

    # 4. Dimensiones de la píldora superior (kicker)
    k_bbox = dummy.textbbox((0, 0), kicker_clean, font=font_kicker)
    kw = k_bbox[2] - k_bbox[0]
    kh = k_bbox[3] - k_bbox[1]

    line_bboxes = [dummy.textbbox((0, 0), l, font=font_title) for l in lines]
    line_hs = [bb[3] - bb[1] for bb in line_bboxes]

    line_spacing = 8
    pad_x = 42
    pad_y = 24

    pill_w = kw + 40
    pill_h = kh + 16
    pill_x0 = (W - pill_w) // 2
    pill_y0 = 315
    pill_x1 = pill_x0 + pill_w
    pill_y1 = pill_y0 + pill_h

    # 5. Dimensiones de la tarjeta de título
    max_line_w = max(bb[2] - bb[0] for bb in line_bboxes)
    card_w = min(W - 80, max_line_w + pad_x * 2)
    card_h = pad_y * 2 + sum(line_hs) + line_spacing * (len(lines) - 1)

    card_x0 = (W - card_w) // 2
    card_y0 = pill_y1 + 10
    card_x1 = card_x0 + card_w
    card_y1 = card_y0 + card_h

    # 6. Sombra suave para separar de fondos claros
    s_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(s_layer)
    s_draw.rounded_rectangle([pill_x0, pill_y0 + 6, pill_x1, pill_y1 + 6], radius=pill_h//2, fill=(0, 0, 0, 150))
    s_draw.rounded_rectangle([card_x0 + 4, card_y0 + 8, card_x1 + 4, card_y1 + 8], radius=16, fill=(0, 0, 0, 180))
    s_layer = s_layer.filter(ImageFilter.GaussianBlur(14))
    overlay = Image.alpha_composite(overlay, s_layer)

    # 7. Fondo de la píldora y tarjeta
    c_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    c_draw = ImageDraw.Draw(c_layer)
    # Píldora dorada sólida
    c_draw.rounded_rectangle([pill_x0, pill_y0, pill_x1, pill_y1], radius=pill_h//2, fill=(234, 179, 8, 245))
    # Texto negro en píldora
    c_draw.text((pill_x0 + 20, pill_y0 + 7), kicker_clean, font=font_kicker, fill=(10, 14, 22, 255))

    # Tarjeta noir glassmorphic
    c_draw.rounded_rectangle(
        [card_x0, card_y0, card_x1, card_y1],
        radius=16,
        fill=(8, 12, 18, 235),
        outline=(255, 255, 255, 42),
        width=1
    )
    overlay = Image.alpha_composite(overlay, c_layer)

    # 8. Dibujar líneas de texto del título con sombras
    draw = ImageDraw.Draw(overlay)
    cy = card_y0 + pad_y
    for idx, l in enumerate(lines):
        bb = line_bboxes[idx]
        lw = bb[2] - bb[0]
        lx = (W - lw) // 2
        # Sombra de texto
        draw.text((lx + 2, cy + 2), l, font=font_title, fill=(0, 0, 0, 240))
        # Color: última línea en oro brillante (#FDE047), anteriores en blanco
        col = (255, 255, 255, 255) if idx < len(lines) - 1 else (253, 224, 71, 255)
        draw.text((lx, cy), l, font=font_title, fill=col)
        cy += line_hs[idx] + line_spacing

    overlay.save(out_png, "PNG")
    return out_png


def render_vertical_closing_cta_overlay(
    out_png: Path,
    lang: str = "es",
) -> Path:
    """Genera el widget interactivo de cierre (últimos 3.8s del Short) en RGBA 1080x1920:
    - Píldora Roja de Suscripción con punto indicador luminoso: [ ● SUSCRÍBETE A MONOPOLIO CERO ]
    - Tarjeta Glassmorphism Noir & Gold:
      'PRÓXIMA INVESTIGACIÓN · TÚ DECIDES'
      '¿QUÉ OTRA EMPRESA DESTAPAMOS?'
      '💬 DÉJALO EN LOS COMENTARIOS 👇'
    Ubicado en la Zona Segura (Y = 330..790) para no chocar con subtítulos ni con la interfaz de Shorts."""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    is_en = (lang == "en")

    sub_pill_txt = "SUBSCRIBE TO MONOPOLY ZERO" if is_en else "SUSCRÍBETE A MONOPOLIO CERO"
    kicker_txt = "NEXT INVESTIGATION · YOU DECIDE" if is_en else "PRÓXIMA INVESTIGACIÓN · TÚ DECIDES"
    line1_txt = "WHICH EMPIRE SHOULD" if is_en else "¿QUÉ OTRA EMPRESA"
    line2_txt = "WE EXPOSE NEXT?" if is_en else "QUIERES QUE DESTAPEMOS?"
    bottom_cta_txt = "DROP IT IN THE COMMENTS BELOW" if is_en else "DÉJALO EN LOS COMENTARIOS ABAJO"

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dummy = ImageDraw.Draw(overlay)

    f_sub = _get_font("Montserrat-Bold.ttf", 30)
    f_kick = _get_font("Montserrat-Bold.ttf", 24)
    f_head = _get_font("BebasNeue.ttf", 84)
    f_bot = _get_font("Montserrat-Bold.ttf", 28)

    card_w = 940
    card_h = 370
    card_x0 = (W - card_w) // 2
    card_x1 = card_x0 + card_w
    card_y0 = 405
    card_y1 = card_y0 + card_h

    # Píldora superior Roja de Suscripción
    sb = dummy.textbbox((0, 0), sub_pill_txt, font=f_sub)
    sw = sb[2] - sb[0]
    pill_w = sw + 100
    pill_h = 62
    pill_x0 = (W - pill_w) // 2
    pill_y0 = card_y0 - pill_h - 14
    pill_x1 = pill_x0 + pill_w
    pill_y1 = pill_y0 + pill_h

    # Sombras profundas
    shd = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shd)
    sd.rounded_rectangle([pill_x0 - 4, pill_y0 + 4, pill_x1 + 4, pill_y1 + 10], radius=31, fill=(0, 0, 0, 210))
    sd.rounded_rectangle([card_x0 - 6, card_y0 + 6, card_x1 + 6, card_y1 + 14], radius=26, fill=(0, 0, 0, 225))
    shd = shd.filter(ImageFilter.GaussianBlur(18))
    overlay = Image.alpha_composite(overlay, shd)

    draw = ImageDraw.Draw(overlay, "RGBA")

    # 1. Dibujar Píldora Roja de Suscripción
    draw.rounded_rectangle([pill_x0, pill_y0, pill_x1, pill_y1], radius=31, fill=(215, 22, 28, 252), outline=(255, 255, 255, 245), width=3)
    dot_cx = pill_x0 + 36
    dot_cy = pill_y0 + pill_h // 2
    draw.ellipse([dot_cx - 11, dot_cy - 11, dot_cx + 11, dot_cy + 11], fill=(255, 255, 255, 110))
    draw.ellipse([dot_cx - 6, dot_cy - 6, dot_cx + 6, dot_cy + 6], fill=(255, 255, 255, 255))
    draw.text((pill_x0 + 60, pill_y0 + 13), sub_pill_txt, font=f_sub, fill=(255, 255, 255, 255))

    # 2. Dibujar Tarjeta Principal Obsidian & Gold
    draw.rounded_rectangle([card_x0, card_y0, card_x1, card_y1], radius=24, fill=(10, 13, 20, 244), outline=(255, 215, 0, 235), width=3)
    draw.rounded_rectangle([card_x0 + 50, card_y0 + 2, card_x1 - 50, card_y0 + 6], radius=2, fill=(255, 215, 0, 250))

    # Kicker dorado
    kb = draw.textbbox((0, 0), kicker_txt, font=f_kick)
    kw = kb[2] - kb[0]
    draw.text(((W - kw) // 2, card_y0 + 26), kicker_txt, font=f_kick, fill=(255, 215, 0, 255))

    # Línea 1 (Blanco puro 3D)
    l1b = draw.textbbox((0, 0), line1_txt, font=f_head)
    l1w = l1b[2] - l1b[0]
    y1 = card_y0 + 68
    for ox, oy in [(-4, -4), (4, 4), (0, 6), (6, 0)]:
        draw.text(((W - l1w) // 2 + ox, y1 + oy), line1_txt, font=f_head, fill=(0, 0, 0, 255))
    draw.text(((W - l1w) // 2, y1), line1_txt, font=f_head, fill=(255, 255, 255, 255))

    # Línea 2 (Oro eléctrico 3D)
    l2b = draw.textbbox((0, 0), line2_txt, font=f_head)
    l2w = l2b[2] - l2b[0]
    y2 = y1 + 86
    for ox, oy in [(-4, -4), (4, 4), (0, 6), (6, 0)]:
        draw.text(((W - l2w) // 2 + ox, y2 + oy), line2_txt, font=f_head, fill=(0, 0, 0, 255))
    draw.text(((W - l2w) // 2, y2), line2_txt, font=f_head, fill=(255, 225, 45, 255))

    # Barra inferior de acción (Comentarios)
    bar_w = card_w - 80
    bar_h = 64
    bar_x0 = (W - bar_w) // 2
    bar_y0 = card_y1 - bar_h - 26
    draw.rounded_rectangle([bar_x0, bar_y0, bar_x0 + bar_w, bar_y0 + bar_h], radius=16, fill=(24, 28, 40, 255), outline=(255, 215, 0, 190), width=2)
    bb_bot = draw.textbbox((0, 0), bottom_cta_txt, font=f_bot)
    bw_bot = bb_bot[2] - bb_bot[0]
    draw.text(((W - bw_bot) // 2, bar_y0 + 16), bottom_cta_txt, font=f_bot, fill=(255, 230, 85, 255))

    overlay.save(out_png, "PNG")
    return out_png


def render_vertical_cinematic_clip(image_path: Path, out_mp4: Path, duration: float, motion_idx: int = 0) -> Path:
    """Anima una imagen fija a formato 9:16 (1080x1920) con encuadre inteligente anti-corte de cabezas, movimientos alternados y viñeta cinematográfica."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    frames = max(12, int(duration * FPS))

    is_horizontal_or_portrait_box = False
    try:
        from PIL import ImageEnhance, ImageStat
        with Image.open(image_path) as im:
            iw, ih = im.size
            # Solo usar tarjeta centrada si la foto es claramente horizontal (paisaje); fotos verticales llenan 100% 1080x1920
            if iw > ih * 1.15:
                is_horizontal_or_portrait_box = True
            # Escudo Anti-Pantallas-Negras antes de animar Ken Burns
            rgb = im.convert("RGB")
            luma = float(ImageStat.Stat(rgb.convert("L")).mean[0])
            if luma < 34.0:
                factor = min(2.4, max(1.45, 52.0 / max(8.0, luma)))
                ImageEnhance.Brightness(rgb).enhance(factor).save(image_path, format="JPEG", quality=92)
    except Exception:
        pass

    m_type = motion_idx % 4
    if m_type == 0:
        # Push-in dinámico
        zp_expr = f"zoompan=z='min(zoom+0.0008,1.14)':x='iw/2-(iw/zoom/2)':y='ih*0.42-(ih/zoom*0.42)':d={frames}:s=1080x1920:fps={FPS}"
    elif m_type == 1:
        # Pull-out revelador (empieza en 1.14x y abre a 1.0x)
        zp_expr = f"zoompan=z='if(eq(on,1),1.14,max(1.0,zoom-0.0008))':x='iw/2-(iw/zoom/2)':y='ih*0.42-(ih/zoom*0.42)':d={frames}:s=1080x1920:fps={FPS}"
    elif m_type == 2:
        # Tilt-up vertical con zoom suave
        zp_expr = f"zoompan=z='1.10':x='iw/2-(iw/zoom/2)':y='max(0,(ih-ih/zoom)*(1-on/{frames}))':d={frames}:s=1080x1920:fps={FPS}"
    else:
        # Pan lateral sutil con push-in
        zp_expr = f"zoompan=z='min(zoom+0.0006,1.12)':x='(iw-iw/zoom)*(on/{frames})':y='ih*0.40-(ih/zoom*0.40)':d={frames}:s=1080x1920:fps={FPS}"

    if is_horizontal_or_portrait_box:
        fc = (
            f"[0:v]split=2[bg_raw][fg_raw];"
            f"[bg_raw]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=25:5,eq=brightness=-0.26:contrast=1.12[bg];"
            f"[fg_raw]scale=1020:1280:force_original_aspect_ratio=decrease,pad=iw+8:ih+8:4:4:color=0xc8a951@0.75[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2-40,{zp_expr},unsharp=5:5:0.65,vignette=PI/6"
        )
        cmd = [
            "ffmpeg", "-y", "-loop", "1", "-i", str(image_path),
            "-filter_complex", fc, "-t", str(duration),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-an", str(out_mp4)
        ]
    else:
        vf = (
            f"scale=1080:1920:force_original_aspect_ratio=increase,"
            f"crop=1080:1920:(iw-1080)/2:(ih-1920)*0.20,"
            f"{zp_expr},"
            f"eq=contrast=1.12:brightness=0.00:saturation=1.10,unsharp=5:5:0.65,vignette=PI/6"
        )
        cmd = [
            "ffmpeg", "-y", "-loop", "1", "-i", str(image_path),
            "-vf", vf, "-t", str(duration),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-an", str(out_mp4)
        ]

    try:
        _res_kb = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace', timeout=max(60, int(duration * 20)))
        if _res_kb.returncode != 0:
            print(f'[shorts-render] FFmpeg Ken Burns fallo: {(_res_kb.stderr or "")[-200:]}')
    except Exception as _e_kb:
        print(f'[shorts-render] FFmpeg Ken Burns timeout/error: {_e_kb}')
    return out_mp4


# ═════════════════════════════════════════════════════════════════════════════
def format_ass_time(seconds: float) -> str:
    total_cs = int(round(max(0.0, float(seconds)) * 100))
    cs = total_cs % 100
    total_secs = total_cs // 100
    secs = total_secs % 60
    total_mins = total_secs // 60
    mins = total_mins % 60
    hrs = total_mins // 60
    return f"{hrs:d}:{mins:02d}:{secs:02d}.{cs:02d}"


def generate_short_ass_and_srt(voice_path: Path, output_ass: Path, output_srt: Path, lang: str = "es") -> tuple[Path, Path]:
    """Genera subtítulos dinámicos estilo Hormozi / MagnatesMedia con Karaoke Word-by-Word Highlight:
    - Bloques de 2 a 3 palabras en tipografía gigante (72px Montserrat ExtraBold, Outline=6).
    - La palabra activa que se pronuncia en ese instante se ilumina en Amarillo Oro (&H0028E1FF&)
      o Verde/Rojo en cifras ($, %), mientras las demás palabras del bloque permanecen en blanco puro."""
    from modules.transcribe import transcribe_audio
    output_ass.parent.mkdir(parents=True, exist_ok=True)
    output_srt.parent.mkdir(parents=True, exist_ok=True)

    try:
        segments = transcribe_audio(voice_path, output_srt=output_srt, language=lang)
    except Exception as e:
        print(f"[shorts_subtitles] Error en transcripción: {e}")
        return output_ass, output_srt

    words = []
    for seg in segments:
        for w in seg.get("words", []):
            w_txt = str(w.get("word", "")).strip()
            if w_txt:
                words.append({
                    "word": w_txt.upper(),
                    "start": float(w.get("start", 0.0)),
                    "end": float(w.get("end", 0.0)),
                })

    chunks = []
    curr = []
    curr_len = 0
    for w in words:
        curr.append(w)
        curr_len += len(w["word"]) + 1
        if len(curr) >= 3 or curr_len >= 16:
            chunks.append(curr)
            curr = []
            curr_len = 0
    if curr:
        chunks.append(curr)

    ass_header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: ShortsPro,Montserrat,72,&H00FFFFFF,&H0028E1FF,&H00000000,&H96000000,-1,0,0,0,100,100,1.5,0,1,6,4,2,55,55,445,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for c_words in chunks:
        n_w = len(c_words)
        for active_idx in range(n_w):
            w_start = c_words[active_idx]["start"]
            w_end = c_words[active_idx + 1]["start"] if (active_idx + 1 < n_w) else c_words[active_idx]["end"]
            if w_end <= w_start:
                w_end = w_start + 0.18
            t_start = format_ass_time(w_start)
            t_end = format_ass_time(w_end)

            styled_parts = []
            for j, w_obj in enumerate(c_words):
                wt = w_obj["word"]
                if j == active_idx:
                    # Si contiene cifra o %, resaltar en Verde Esmeralda o Amarillo Oro con pop de escala
                    if any(ch in wt for ch in ("$", "%", "€")) or any(ch.isdigit() for ch in wt):
                        styled_parts.append(r"{\c&H0050FF32&\fscx110\fscy110}" + wt + r"{\fscx100\fscy100\c&H00FFFFFF&}")
                    else:
                        styled_parts.append(r"{\c&H0028E1FF&\fscx108\fscy108}" + wt + r"{\fscx100\fscy100\c&H00FFFFFF&}")
                else:
                    styled_parts.append(r"{\c&H00FFFFFF&}" + wt)

            line_text = " ".join(styled_parts)
            events.append(f"Dialogue: 0,{t_start},{t_end},ShortsPro,,0,0,0,,{line_text}")

    output_ass.write_text(ass_header + "\n".join(events), encoding="utf-8")
    return output_ass, output_srt


def burn_safe_zone_subtitles(input_video: Path, ass_path: Path, output_video: Path) -> Path:
    """Incrusta subtítulos en la 'Safe Zone' vertical (Y = 1100), libre de botones e interfaz de Shorts."""
    output_video.parent.mkdir(parents=True, exist_ok=True)

    if not ass_path.exists():
        shutil.copy2(input_video, output_video)
        return output_video

    ass_escaped = str(ass_path.resolve()).replace("\\", "/").replace(":", "\\:")
    fonts_dir = str((ROOT / "assets" / "fonts").resolve()).replace("\\", "/").replace(":", "\\:")

    cmd = [
        "ffmpeg", "-y", "-i", str(input_video),
        "-vf", f"ass='{ass_escaped}':fontsdir='{fonts_dir}'",
        "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        str(output_video)
    ]
    try:
        _res_subs = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace', timeout=180)
        if _res_subs.returncode != 0:
            print(f'[shorts-subs] FFmpeg subtitulos ASS fallo: {(_res_subs.stderr or "")[-200:]}')
    except Exception as _e_subs:
        print(f'[shorts-subs] FFmpeg subtitulos ASS timeout/error: {_e_subs}')
    return output_video


# ═════════════════════════════════════════════════════════════════════════════
# 5. DISEÑO SONORO FOLEY Y BANDA SONORA (-14 LUFS)
# ═════════════════════════════════════════════════════════════════════════════

def build_short_soundtrack(shots: list[dict], voice_path: Path, output_audio: Path, total_dur: float, topic_title: str = "", video_id: str = "", music_track_override: Path = None) -> Path:
    """Ensambla música de tensión con ducking automático y eventos de Foley calibrados (máx 3-4 efectos colocados con precisión milimétrica)."""
    output_audio.parent.mkdir(parents=True, exist_ok=True)

    # 1. Selección dinámica y rotación sin repetición con el Director Musical
    music_track = music_track_override
    if not music_track or not Path(music_track).exists():
        try:
            from modules.music_director import get_soundtrack_for_short
            music_track = get_soundtrack_for_short(topic_title=topic_title, video_id=video_id)
        except Exception as e:
            music_files = list(MUSIC_DIR.glob("**/*.mp3"))
            music_track = music_files[0] if music_files else None

    # 2. Medir duración real de la voz
    voice_dur = 42.0
    try:
        cmd_p = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(voice_path)]
        try:
            res_p = subprocess.run(cmd_p, capture_output=True, text=True, timeout=15)
        except Exception:
            res_p = subprocess.CompletedProcess(args=cmd_p, returncode=1, stdout="")
        if res_p.returncode == 0 and res_p.stdout.strip():
            voice_dur = float(res_p.stdout.strip())
    except Exception:
        voice_dur = max(10.0, total_dur - 2.5)

    # 3. Curar selectivamente MÁXIMO 3-4 eventos de sonido con timing exacto
    foley_inputs = []
    foley_delays = []
    foley_volumes = []

    # SFX 1: Apertura (t = 0.0s) - Impacto cinemático (braam)
    braam_file = SFX_DIR / "el_braam.mp3"
    if not braam_file.exists():
        braam_file = SFX_DIR / "braam.mp3"
    if braam_file.exists():
        foley_inputs.append(str(braam_file))
        foley_delays.append(0)
        foley_volumes.append(0.50)

    # SFX 2: Salida del Title Card (t ≈ 3.45s) - Swoosh suave de transición anticipado
    whoosh_soft = SFX_DIR / "el_whoosh_soft.mp3"
    if not whoosh_soft.exists():
        whoosh_soft = SFX_DIR / "whoosh.mp3"
    if whoosh_soft.exists():
        foley_inputs.append(str(whoosh_soft))
        foley_delays.append(3450)  # 3.45s (anticipa la salida a los 3.8s)
        foley_volumes.append(0.20)  # Sutil y cinematográfico

    # SFX 3: Documento / Stat / Revelación (detectar si hay algún plano especial)
    curr_t = 0.0
    special_added = False
    for sh in shots:
        dur_sh = sh.get("duration", 3.0)
        sh_type = sh.get("type", "")
        if not special_added and sh_type in ("press_vertical", "dossier_vertical"):
            doc_sfx = SFX_DIR / "el_paper_shuffle.mp3"
            if not doc_sfx.exists():
                doc_sfx = SFX_DIR / "el_paper_tear.mp3"
            if doc_sfx.exists():
                foley_inputs.append(str(doc_sfx))
                foley_delays.append(int((curr_t + 0.15) * 1000))
                foley_volumes.append(0.30)
                special_added = True
        elif not special_added and sh_type == "stat_slam":
            impact_sfx = SFX_DIR / "el_impact.mp3"
            if impact_sfx.exists():
                foley_inputs.append(str(impact_sfx))
                foley_delays.append(int((curr_t + 0.30) * 1000))
                foley_volumes.append(0.35)
                special_added = True
        curr_t += dur_sh

    # Si no hubo documento ni stat slam, colocar una revelación sutil cerca de la mitad (t ≈ 20s)
    if not special_added and total_dur > 25.0:
        reveal_sfx = SFX_DIR / "el_reveal.mp3"
        if not reveal_sfx.exists():
            reveal_sfx = SFX_DIR / "reveal_sting.mp3"
        if reveal_sfx.exists():
            foley_inputs.append(str(reveal_sfx))
            foley_delays.append(int(total_dur * 0.45 * 1000))
            foley_volumes.append(0.25)

    # SFX 4: Sub-drop pre-climax (t ≈ 78% de la narración de voz)
    if voice_dur > 20.0:
        sub_drop = SFX_DIR / "el_sub_drop.mp3"
        if sub_drop.exists():
            foley_inputs.append(str(sub_drop))
            foley_delays.append(int(voice_dur * 0.78 * 1000))
            foley_volumes.append(0.35)

    # Construir comando FFmpeg para mezclar Voz + Música ducked + Foley
    cmd = ["ffmpeg", "-y", "-i", str(voice_path)]
    if music_track and music_track.exists():
        cmd.extend(["-stream_loop", "-1", "-i", str(music_track)])

    for f_p in foley_inputs:
        cmd.extend(["-i", f_p])

    # Construir filter_complex
    filters = []
    fade_out_st = max(0.5, total_dur - 1.2)
    if music_track and music_track.exists():
        # Voz protagonista al 100% + bolsillo espectral en música (volume=0.065 + recorte de medios vocales + ducking profundo 6:1)
        filters.append(f"[0:a]apad=whole_dur={total_dur:.2f},asplit=2[voice_padded][v_trigger]")
        filters.append(
            f"[1:a]highpass=f=45,lowpass=f=3600,equalizer=f=1400:t=q:w=1.5:g=-6.5,"
            f"volume=0.065,afade=t=in:st=0:d=0.8,afade=t=out:st={fade_out_st:.2f}:d=1.2[bgm_raw]"
        )
        filters.append("[bgm_raw][v_trigger]sidechaincompress=threshold=0.02:ratio=6.0:attack=10:release=550[bgm]")
        mix_inputs = ["[voice_padded]", "[bgm]"]
    else:
        filters.append(f"[0:a]apad=whole_dur={total_dur:.2f}[voice_padded]")
        mix_inputs = ["[voice_padded]"]

    # Añadir Foley sutil con delays (escala 0.55x para que jamás compita con el narrador)
    foley_labels = []
    start_idx = 2 if (music_track and music_track.exists()) else 1
    for f_i, (delay_ms, vol) in enumerate(zip(foley_delays, foley_volumes)):
        in_idx = start_idx + f_i
        lbl = f"[fx{f_i}]"
        safe_vol = round(vol * 0.55, 3)
        filters.append(f"[{in_idx}:a]adelay={delay_ms}|{delay_ms},volume={safe_vol:.3f}{lbl}")
        foley_labels.append(lbl)

    all_mix = "".join(mix_inputs) + "".join(foley_labels)
    n_in = len(mix_inputs) + len(foley_labels)
    # normalize=0 impide que amix suba el volumen de la música cuando terminan los efectos Foley
    filters.append(f"{all_mix}amix=inputs={n_in}:duration=first:dropout_transition=0:normalize=0,loudnorm=I=-14:TP=-1.2:LRA=8[aout]")

    cmd.extend([
        "-filter_complex", ";".join(filters),
        "-map", "[aout]",
        "-t", f"{total_dur:.2f}",
        "-codec:a", "libmp3lame", "-b:a", "192k",
        str(output_audio)
    ])

    try:
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=120)
    except Exception as _e_mix:
        res = subprocess.CompletedProcess(args=cmd, returncode=-1, stderr=str(_e_mix))
    if res.returncode != 0 or not output_audio.exists() or output_audio.stat().st_size < 1000:
        # Fallback simple de mezcla voz + música con padding de silencio
        if music_track and music_track.exists():
            cmd_fb = [
                "ffmpeg", "-y", "-i", str(voice_path), "-stream_loop", "-1", "-i", str(music_track),
                "-filter_complex", f"[0:a]apad=whole_dur={total_dur:.2f},volume=1.0[v];[1:a]volume=0.14,afade=t=out:st={fade_out_st:.2f}:d=1.2[m];[v][m]amix=inputs=2:duration=first",
                "-codec:a", "libmp3lame", "-b:a", "192k", "-t", f"{total_dur:.2f}", str(output_audio)
            ]
            try:
                _res_fb = subprocess.run(cmd_fb, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace', timeout=90)
                if _res_fb.returncode != 0:
                    print(f'[shorts-audio] FFmpeg fallback soundtrack fallo: {(_res_fb.stderr or "")[-200:]}')
            except Exception as _e_fb:
                print(f'[shorts-audio] FFmpeg fallback soundtrack timeout/error: {_e_fb}')
        else:
            shutil.copy2(voice_path, output_audio)

    return output_audio


# ═════════════════════════════════════════════════════════════════════════════
# 6. MINIATURA VERTICAL PROFESIONAL (1080x1920)
# ═════════════════════════════════════════════════════════════════════════════

def get_thumbnail_texts_for_short(short_data: dict, topic_title: str, lang: str = "es") -> dict:
    """Obtiene el paquete completo de textos para la miniatura vertical estilo Documental Largo Flagship:
    - left_pill: Etiqueta superior izquierda (ej. 'FERRARI')
    - right_pill: Etiqueta superior derecha (ej. 'LISTA NEGRA' / 'LAMBORGHINI')
    - badge: Pastilla glassmorphism de contexto (ej. 'EL CLUB MÁS EXCLUSIVO')
    - hook: Titular 3D gigante en el tercio inferior (ej. 'PROHIBIDO COMPRAR')
    """
    t_low = topic_title.lower()
    is_es = (lang == "es")

    # Extracción inteligente de marcas/entidades para las píldoras superiores [ ● LEFT ] VS [ ● RIGHT ]
    left_pill = short_data.get("left_pill_es" if is_es else "left_pill_en")
    right_pill = short_data.get("right_pill_es" if is_es else "right_pill_en")
    if not left_pill or not right_pill:
        if " vs " in t_low:
            parts = re.split(r"\bvs\.?\b", topic_title.split(":")[0], flags=re.IGNORECASE)
            left_pill = parts[0].strip().upper()[:16]
            right_pill = (parts[1].strip().upper()[:16] if len(parts) > 1 else ("EL RIVAL" if is_es else "THE RIVAL"))
        else:
            main_brand = re.split(r"[:\-–—]", topic_title)[0].strip().upper()
            stop_w = {"EL", "LA", "LOS", "LAS", "POR", "QUE", "QUÉ", "COMO", "CÓMO", "THE", "WHY", "HOW", "SECRET", "HISTORIA", "SECRETA", "DE"}
            brand_words = [w for w in re.sub(r"[^\w\s]", "", main_brand).split() if w not in stop_w]
            left_pill = " ".join(brand_words[:2])[:16] if brand_words else ("EL IMPERIO" if is_es else "THE EMPIRE")
            right_pill = "EL MERCADO" if is_es else "THE MARKET"

    if is_es:
        badge = short_data.get("context_badge_es") or short_data.get("badge_sticker_es") or short_data.get("badge_sticker") or "MONOPOLIO REVELADO"
        hook = short_data.get("hook_punchline_es") or short_data.get("hook_punchline") or "EL IMPERIO OCULTO"
        return {
            "left_pill": str(left_pill).strip().upper(),
            "right_pill": str(right_pill).strip().upper(),
            "badge": str(badge).strip().upper(),
            "hook": str(hook).strip().upper(),
        }

    # MODO INGLÉS
    badge = short_data.get("context_badge_en") or short_data.get("badge_sticker_en")
    if not badge or _is_mostly_spanish(str(badge)):
        raw_b = str(short_data.get("badge_sticker", "")).strip().upper()
        badge_map = {
            "MONOPOLIO TOTAL": "TOTAL MONOPOLY",
            "CASO REAL": "REAL CASE",
            "REVELADO": "EXPOSED",
            "MONOPOLIO REVELADO": "MONOPOLY EXPOSED",
            "FRAUDE TOTAL": "MASSIVE FRAUD",
            "CONTROL TOTAL": "TOTAL CONTROL",
            "ESTAFA TOTAL": "BIGGEST SCAM",
            "EXPEDIENTE ABIERTO": "OPEN FILE",
            "INVESTIGACIÓN": "INVESTIGATION",
            "INVESTIGACION": "INVESTIGATION",
            "CENSURADO": "CLASSIFIED",
            "SECRETO INDUSTRIAL": "INDUSTRY SECRET",
            "PODER OCULTO": "HIDDEN POWER",
            "NEGOCIO SUCIO": "DIRTY BUSINESS",
            "MISTERIO": "MYSTERY",
            "SECRETO": "SECRET"
        }
        badge = badge_map.get(raw_b, "MONOPOLY EXPOSED")

    hook = short_data.get("hook_punchline_en")
    if not hook or _is_mostly_spanish(str(hook)):
        raw_h = str(short_data.get("hook_punchline", "")).strip().upper()
        hook_map = {
            "NUCLEARES PARA IA": "NUCLEAR FOR AI",
            "EL ROBO DEL SIGLO": "GREATEST HEIST",
            "MONOPOLIO DE LENTES": "GLASSES CARTEL",
            "TINDER ES UN CÁRTEL": "DATING CARTEL",
            "TINDER ES UN CARTEL": "DATING CARTEL",
            "CÁRTEL TECNOLÓGICO": "TECH CARTEL",
            "CARTEL TECNOLOGICO": "TECH CARTEL",
            "COBALTO, SANGRE, PODER": "COBALT WAR",
            "COBALTO SANGRE PODER": "COBALT WAR",
            "GUERRA DEL COBALTO": "COBALT WAR",
            "MINAS DE COBALTO": "COBALT MINES",
            "CONTROLAN TU PLATO": "FOOD MONOPOLY",
            "EL MONOPOLIO DE LA COMIDA": "FOOD MONOPOLY",
            "DESTRUCCIÓN DE LUJO": "DESTROYED LUXURY",
            "DESTRUCCION DE LUJO": "DESTROYED LUXURY",
            "ESTAFA DE 9.000M": "$9B FRAUD",
            "ESTAFA DE 9000M": "$9B FRAUD",
            "FRAUDE DE 2.000 MILLONES": "$2B FRAUD",
            "FRAUDE DE 2000 MILLONES": "$2B FRAUD",
            "LA MAYOR ESTAFA": "BIGGEST SCAM",
            "ENERGÍA PRIVADA": "PRIVATE POWER",
            "ENERGIA PRIVADA": "PRIVATE POWER",
            "CONTROL ENERGÉTICO": "GRID MONOPOLY",
            "CONTROL ENERGETICO": "GRID MONOPOLY",
            "IA SIN LÍMITES": "UNCHECKED AI",
            "IA SIN LIMITES": "UNCHECKED AI",
            "PROYECTO ATÓMICO": "ATOMIC SECRET",
            "PROYECTO ATOMICO": "ATOMIC SECRET",
            "INVERSIÓN OCULTA": "HIDDEN BILLIONS",
            "INVERSION OCULTA": "HIDDEN BILLIONS",
            "DOMINIO TOTAL DE DATOS": "DATA DOMINANCE",
            "RELOJES DESTRUIDOS": "DESTROYED WATCHES",
            "FENTANILO LEGAL": "LETHAL SPRAY",
            "CARTEL DE CERVEZA": "BEER CARTEL",
            "CÁRTEL DE LA CERVEZA": "BEER CARTEL",
            "EL CARTEL DE LA CERVEZA": "BEER CARTEL",
            "DIAMANTES SON FALSOS": "DIAMOND CARTEL",
            "LA GRAN MENTIRA": "GREATEST LIE",
            "CARTEL DE DIAMANTES": "DIAMOND CARTEL",
            "ESCASEZ ARTIFICIAL": "FAKE SCARCITY",
            "APUESTAS ONLINE": "BETTING TRAP",
            "CASINOS ONLINE": "BETTING TRAP",
            "TRAMPA DE DOPAMINA": "DOPAMINE TRAP",
            "ISLA DE SILICIO": "CHIP MONOPOLY",
            "TSMC MONOPOLIO": "CHIP MONOPOLY",
            "CHIPS DE TAIWÁN": "TAIWAN CHIPS",
            "CHIPS DE TAIWAN": "TAIWAN CHIPS",
            "SERVIDORES SEDIENTOS": "AI WATER DRAIN",
            "SED DE LA IA": "AI WATER DRAIN",
            "MAFIA DE LA MÚSICA": "TICKET CARTEL",
            "MAFIA DE LA MUSICA": "TICKET CARTEL",
            "TICKETMASTER MONOPOLIO": "TICKET CARTEL"
        }
        if raw_h in hook_map:
            hook = hook_map[raw_h]
        else:
            title_en = short_data.get("title_en") or topic_title
            clean_t = re.sub(r'[^\w\s]', ' ', str(title_en))
            stop_words = {'the', 'why', 'how', 'who', 'what', 'where', 'when', 'is', 'are', 'in', 'on', 'at', 'to', 'for', 'of', 'and', 'a', 'an', 'that', 'this', 'their', 'your'}
            words = [w.upper() for w in clean_t.split() if w.lower() not in stop_words]
            hook = " ".join(words[:2]) if len(words) >= 2 else (words[0] if words else "MONOPOLY EXPOSED")

    return {
        "left_pill": str(left_pill).strip().upper(),
        "right_pill": str(right_pill).strip().upper(),
        "badge": str(badge).strip().upper(),
        "hook": str(hook).strip().upper(),
    }


def _acquire_thumbnail_base_image(video_path: Path, output_thumb: Path,
                                  hero_img: Path = None,
                                  topic_title: str = "",
                                  hook_text: str = "") -> Image.Image:
    """Obtiene la imagen base cinematográfica de iconos modernos a todo color (estilo Documental Largo Flagship).
    Prioridad:
    1. Si existe un arte moderno vertical 9:16 dedicado (`thumb_flagship_916_<slug>.jpg`), usarlo.
    2. Generar arte vertical 9:16 del producto/símbolo icónico del tema con Flux (`black-forest-labs/flux-dev`).
    3. `hero_img` explícito o mejor plano verificado de `shots_916/`.
    """
    parent_dir = output_thumb.parent if output_thumb else (video_path.parent if video_path else Path("."))
    clean_topic = re.sub(r'[\U00010000-\U0010ffff]', '', str(topic_title or hook_text or "Monopolio")).strip()
    clean_topic = re.sub(r'^(the\s+|why\s+|how\s+|el\s+|la\s+|por\s+qué\s+)', '', clean_topic, flags=re.IGNORECASE).strip()
    slug_t = re.sub(r'[^a-z0-9]+', '_', clean_topic.lower())[:28].strip('_') or 'topic'

    # 1. Cache de arte Flagship 9:16 moderno (compartido entre ES y EN para velocidad y consistencia)
    cached_flagship = parent_dir / f"thumb_flagship_916_{slug_t}.jpg"
    if not cached_flagship.exists():
        for lang_dir in ["ES", "EN"]:
            cand_dirs = list((ROOT / "LISTOS_PARA_SUBIR" / lang_dir).glob(f"*{parent_dir.name.split('_', 2)[-1]}*"))
            for cd in cand_dirs:
                alt_cache = cd / f"thumb_flagship_916_{slug_t}.jpg"
                if alt_cache.exists() and alt_cache.stat().st_size > 25000:
                    try:
                        shutil.copy2(str(alt_cache), str(cached_flagship))
                        break
                    except Exception:
                        pass

    if cached_flagship.exists() and cached_flagship.stat().st_size > 25000:
        try:
            return Image.open(cached_flagship).convert("RGB")
        except Exception as _e:
            print(f"[shorts] Error: {_e}")

    # 2. Generación 9:16 con Gemini + Flux enfocada en el icono/producto central del tema
    try:
        from modules.script import generate_gemini_content
        meta_prompt = (
            f"Generate a single, specific Flux image prompt for a YouTube thumbnail about '{clean_topic}'. "
            f"The image MUST show the CORE PRODUCT or ICONIC SYMBOL of this brand/company. "
            f"For example: Red Bull = energy drink cans, Nike = sneakers, Apple = iPhone, TSMC = microchips, "
            f"Nestlé = water bottles, Luxottica = luxury sunglasses, De Beers = diamond ring. "
            f"NEVER show cars/vehicles unless the company IS a car company. "
            f"Format: Ultra-photorealistic 8k vertical 9:16 cinematic shot of [SPECIFIC PRODUCT], "
            f"dramatic lighting, dark background, vibrant colors, bottom 32% clean dark area. "
            f"No text, no letters, no watermarks. "
            f"Reply with ONLY the prompt, nothing else."
        )
        resp = generate_gemini_content(contents=meta_prompt, temperature=0.3)
        flux_prompt = resp.text.strip().strip('"').strip("'")
        if len(flux_prompt) < 30:
            raise ValueError("Prompt too short")
    except Exception:
        flux_prompt = (
            f"Ultra-photorealistic 8k vertical 9:16 cinematic movie poster about '{clean_topic}', "
            f"featuring the iconic core product or symbol of this brand in the upper-middle frame "
            f"under dramatic lighting on a dark reflective surface, "
            f"vibrant saturated colors. Clean dark lower 32% of the frame for 3D poster typography. "
            f"Strictly no text, no letters, no building signs, no watermarks."
        )

    try:
        from modules.images import generate_flux_image
        generate_flux_image(flux_prompt, cached_flagship, aspect_ratio="9:16")
        if cached_flagship.exists() and cached_flagship.stat().st_size > 25000:
            try:
                from modules.script import generate_gemini_content
                import PIL.Image as PILImage
                thumb_check = PILImage.open(cached_flagship)
                thumb_check.thumbnail((512, 912))
                validation_prompt = (
                    f"Does this image clearly show something directly related to '{clean_topic}'? "
                    f"Answer only YES or NO. If it shows a completely unrelated subject "
                    f"(like a car for a beverage company), answer NO."
                )
                val_resp = generate_gemini_content(contents=[validation_prompt, thumb_check], temperature=0.1)
                val_text = val_resp.text.strip().upper()
                if "NO" in val_text and "YES" not in val_text:
                    _log(None, f"[Shorts Pro] ⚠️ Miniatura Flux rechazada por Vision Gate (no relevante a '{clean_topic}'). Intentando regenerar...")
                    cached_flagship.unlink(missing_ok=True)
                    retry_prompt = (
                        f"Ultra-photorealistic 8k vertical 9:16 product photography of {clean_topic} "
                        f"brand's most famous product, centered on dark reflective surface, "
                        f"dramatic studio lighting, vibrant colors, no text, no watermarks."
                    )
                    generate_flux_image(retry_prompt, cached_flagship, aspect_ratio="9:16")
            except Exception:
                pass
            if cached_flagship.exists() and cached_flagship.stat().st_size > 25000:
                return Image.open(cached_flagship).convert("RGB")
    except Exception as _e:
        print(f"[shorts] Error generando miniatura Flux: {_e}")

    # 3. hero_img explícito o mejor plano de shots_916/
    if hero_img and Path(hero_img).exists():
        try:
            return Image.open(hero_img).convert("RGB")
        except Exception as _e:
            print(f"[shorts] Error: {_e}")

    shots_dir = parent_dir / "shots_916"
    if shots_dir.exists():
        candidates = list(shots_dir.glob("hero_*.jpg")) + list((shots_dir / "assets").glob("*.jpg"))
        if candidates:
            candidates.sort(key=lambda p: p.stat().st_size, reverse=True)
            for c in candidates:
                if _verify_short_visual_asset(c, topic_title):
                    try:
                        return Image.open(c).convert("RGB")
                    except Exception as _e:
                        print(f"[shorts] Error: {_e}")

    return _prepare_bg_image(None, darken=0.88).convert("RGB")


def _get_story_color_palette(topic_text: str, category: str = "") -> dict:
    """Calcula la paleta de iluminación y estilo visual de la miniatura según el dominio temático."""
    txt = f"{topic_text} {category}".lower()
    if any(k in txt for k in ("estrecho", "canal", "marít", "marit", "buque", "barco", "océano", "oceano", "puerto", "chokepoint")):
        return {
            "spotlight": (245, 155, 30),
            "tape_fill": (18, 55, 125, 255),
            "tape_outline": (255, 215, 60, 255),
            "tape_text_fill": (255, 255, 255, 255),
            "badge_accent": "gold",
            "pill_border": (65, 195, 255, 255),
            "pill_dot": (255, 180, 40),
            "pill_bg": (8, 24, 48, 235),
            "pill_text": (230, 245, 255)
        }
    elif any(k in txt for k in ("teflon", "teflón", "dupont", "c8", "plomo", "midgley", "veneno", "químic", "quimic", "salud", "pharma", "oxycontin", "adicci", "pastill", "medicam")):
        return {
            "spotlight": (45, 215, 95),
            "tape_fill": (14, 115, 55, 255),
            "tape_outline": (210, 255, 60, 255),
            "tape_text_fill": (245, 255, 240, 255),
            "badge_accent": "green",
            "pill_border": (85, 255, 135, 255),
            "pill_dot": (210, 255, 50),
            "pill_bg": (8, 38, 20, 235),
            "pill_text": (235, 255, 230)
        }
    elif any(k in txt for k in ("crowdstrike", "palantir", "meta", "tiktok", "algoritmo", "bytedance", "ai", "pegasus", "hacker", "stuxnet", "software", "tech")):
        return {
            "spotlight": (35, 195, 255),
            "tape_fill": (15, 85, 195, 255),
            "tape_outline": (65, 245, 255, 255),
            "tape_text_fill": (255, 255, 255, 255),
            "badge_accent": "cyan",
            "pill_border": (65, 220, 255, 255),
            "pill_dot": (35, 245, 255),
            "pill_bg": (10, 25, 50, 235),
            "pill_text": (225, 245, 255)
        }
    elif any(k in txt for k in ("bitcoin", "cripto", "crypto", "binance", "satoshi", "bóveda", "boveda", "oro", "gold", "billetera", "wallet")):
        return {
            "spotlight": (255, 195, 30),
            "tape_fill": (215, 160, 18, 255),
            "tape_outline": (255, 255, 255, 255),
            "tape_text_fill": (15, 15, 20, 255),
            "badge_accent": "gold",
            "pill_border": (255, 225, 65, 255),
            "pill_dot": (255, 215, 40),
            "pill_bg": (45, 35, 8, 235),
            "pill_text": (255, 240, 190)
        }
    else:
        return {
            "spotlight": (245, 45, 35),
            "tape_fill": (205, 18, 26, 255),
            "tape_outline": (255, 220, 55, 255),
            "tape_text_fill": (255, 235, 60, 255),
            "badge_accent": "red",
            "pill_border": (255, 65, 55, 255),
            "pill_dot": (255, 50, 50),
            "pill_bg": (32, 8, 12, 235),
            "pill_text": (255, 245, 240)
        }


def _resolve_three_story_specific_thumbnail_prompts(
    topic_title: str = "",
    hook_text: str = "",
    short_data: dict = None,
    parent_dir: Path = None
) -> list[str]:
    """Genera 3 conceptos de miniaturas visuales 9:16 de calidad documental cinematográfica (estilo MagnatesMedia / Vox / ColdFusion).
    CERO siluetas genéricas, CERO hombres con halo rojo. 100% representativo de la historia y el producto.
    """
    if short_data is None and parent_dir:
        sd_path = parent_dir / "short_data.json"
        if sd_path.exists():
            try:
                short_data = json.loads(sd_path.read_text(encoding="utf-8"))
            except Exception:
                short_data = {}
    if short_data is None:
        short_data = {}

    if short_data.get("thumbnail_prompt_a") and short_data.get("thumbnail_prompt_b") and short_data.get("thumbnail_prompt_c"):
        return [
            short_data["thumbnail_prompt_a"],
            short_data["thumbnail_prompt_b"],
            short_data["thumbnail_prompt_c"]
        ]

    t_clean = re.sub(r'[𐀀-􏿿]', '', str(topic_title or short_data.get("title_es") or hook_text or "Monopolio")).strip()
    script_txt = short_data.get("script_es") or short_data.get("script") or ""
    if not script_txt and parent_dir:
        guion_path = parent_dir / "GUION_SHORT.txt"
        if guion_path.exists():
            try:
                script_txt = guion_path.read_text(encoding="utf-8")
            except Exception:
                pass

    entity = short_data.get("entity") or ""
    category = short_data.get("category") or ""
    prompt_916 = short_data.get("thumbnail_prompt_916") or ""

    base_hero = None
    if prompt_916 and len(prompt_916) > 30 and not any(w in prompt_916.lower() for w in ("shadowy executive", "silhouette of a person", "red rim light")):
        base_hero = prompt_916.strip().rstrip('.')

    p_suffix = ", ultra-vibrant cinematic documentary photography, dramatic atmospheric lighting, 8k resolution, vertical 9:16, dark lower 28% for typography, no text, no watermarks"
    t_low = f"{t_clean} {script_txt} {entity} {category}".lower()

    if any(k in t_low for k in ("estrecho", "canal", "malaca", "suez", "ormuz", "panamá", "panama", "buque", "barco", "marítimo", "maritimo", "puerto", "chokepoint")):
        p_a = base_hero or "Colossal modern container mega-ship and massive oil tanker wedge-trapped in a narrow rocky sea strait, military naval warship nearby, dramatic stormy night, searchlights"
        p_b = "Low-angle dramatic action shot of a sleek naval missile destroyer warship cutting violently through turbulent ocean waves at the mouth of a narrow sea corridor at sunset"
        p_c = "Futuristic dark military operations command center with high-tech glowing 3D tactical holographic map of global maritime choke points pulsating in alert red"

    elif any(k in t_low for k in ("teflon", "teflón", "dupont", "c8", "plomo", "midgley", "veneno", "químic", "quimic", "gasolina")):
        p_a = base_hero or "Cinematic split view of a dark corporate laboratory with a smoking chemical reaction in a glass beaker and a non-stick frying pan releasing toxic green vapor fumes"
        p_b = "Extreme forensic macro photography of a bubbling glass test tube containing glowing hazardous amber chemical liquid in a vintage 1920s laboratory"
        p_c = "Colossal dark chemical refinery complex towering against a dramatic apocalyptic twilight sky with thick industrial smoke and hazard warning drums in foreground"

    elif any(k in t_low for k in ("volkswagen", "dieselgate", "emisiones", "truco de software")):
        p_a = base_hero or "Sleek modern German luxury diesel car strapped to a high-tech emissions dyno test rig with glowing digital software telemetry lines and hidden bypass code on dashboard"
        p_b = "Extreme close-up macro of an automotive engine exhaust pipe emitting dark swirling volumetric smoke under intense golden inspection floodlights"
        p_c = "Imposing modern glass automotive corporate headquarters at dusk with a sea of thousands of parked recall vehicles under dramatic rain and emergency lighting"

    elif any(k in t_low for k in ("rubicon", "rubicón", "crypto ag", "hagdorn", "máquina de cifrado", "cifrado suizo")):
        p_a = base_hero or "Cold War Swiss mechanical cipher encryption machine with rotating brass rotor wheels and glowing green vacuum tubes in a dimly lit espionage bunker"
        p_b = "Forensic macro close-up of a confidential declassified CIA dossier stamped TOP SECRET with red rubber ink and intercepted paper teletype tapes"
        p_c = "Underground CIA signals intelligence communications intercept room lined with vintage reel-to-reel magnetic tape recorders and world maps with surveillance cables"

    elif any(k in t_low for k in ("stuxnet", "juegos olímpicos", "juegos olimpicos", "centrífugas", "centrifugas", "natanz", "gusano informático")):
        p_a = base_hero or "Subterranean nuclear enrichment cascade facility with hundreds of towering cylindrical silver uranium centrifuges spinning at catastrophic speeds with green alert warning lights"
        p_b = "Forensic macro close-up of a damaged industrial Siemens PLC control unit with cracked circuit boards, flashing hazard LEDs, and melted copper wires"
        p_c = "Futuristic cyber warfare monitoring bunker with colossal screens showing corrupted industrial control system telemetry and red diagnostic error alerts"

    elif any(k in t_low for k in ("worldcoin", "el orb", "escanear", "iris", "sam altman")):
        p_a = base_hero or "Ultra-futuristic chrome reflective metallic Orb sphere hovering in a dark neon-lit biometric scanning station, emitting a luminous cyan ring of laser light"
        p_b = "Macro forensic extreme close-up of an intricate human eye iris being mapped by fine glowing holographic geometric laser grids in high definition"
        p_c = "Vast minimalist futuristic biometric registration pavilion at night with thousands of chrome Orb pedestals glowing with bright blue and white ring lights"

    elif any(k in t_low for k in ("palantir", "peter thiel", "alex karp", "gotham", "software militar", "inteligencia artificial militar")):
        p_a = base_hero or "High-tech Pentagon military operations command bunker with an enormous curved holographic glass screen showing 3D satellite battlefield tracking and surveillance telemetry"
        p_b = "Forensic macro close-up of a tactical military drone HUD interface locking onto targets with intricate glowing electric-blue geometric coordinates and data feeds"
        p_c = "Subterranean defense intelligence server center with rows of illuminated black server monoliths and high-speed fiber-optic data streams pulsing with blue light"

    elif any(k in t_low for k in ("bitcoin", "cripto", "crypto", "binance", "satoshi", "billetera", "wallet", "hack")):
        p_a = base_hero or "Colossal dark high-tech metallic cyber vault door cracking open with a torrent of glowing golden cryptographic code particles and physical gold Bitcoin coins spilling out"
        p_b = "Extreme close-up of a damaged dark hardware cryptographic wallet connected to a high-tech hacker laptop displaying a draining 70 billion dollar balance in red terminal text"
        p_c = "Monumental subterranean data center vault with towering server racks illuminated in intense electric cyan and fiery gold fiber-optic cables"

    elif any(k in t_low for k in ("enron", "worldcom", "contab", "fraude", "estafa", "wall street", "banco", "quiebra", "boveda", "bóveda")):
        p_a = base_hero or "Colossal open bank vault door overflowing with glowing million dollar cash pallets and gold bullion under dramatic cinematic volumetric spotlights"
        p_b = "Forensic crime scene of an executive dark mahogany boardroom desk with shredded confidential financial audit balance sheets and a shattered corporate glass award"
        p_c = "Towering skyscraper corporate headquarters at night with a giant crooked glowing logo while the power cuts out into total darkness across the surrounding financial district"

    elif any(k in t_low for k in ("purdue", "pharma", "sackler", "oxycontin", "adicci", "pastill", "medicam", "opioid")):
        p_a = base_hero or "Dramatic high-contrast still life of thousands of small golden prescription pharmaceutical pills cascading out of an amber pill bottle onto a dark luxury marble surface"
        p_b = "Extreme forensic macro of a single prescription pill embossed with dosage numbers next to a confidential internal memo with official red confidential rubber stamps"
        p_c = "A towering monumental pharmaceutical glass tower illuminated in clinical blue light towering over an ominous desolate street at night"

    elif any(k in t_low for k in ("coca", "pepsi", "refresco", "soda", "guerra de")):
        p_a = base_hero or "High-speed cinematic explosion collision between an ice-cold red soda can and a blue soda can, with flying frozen ice crystals, water droplets, and fiery sparks"
        p_b = "Extreme close-up macro of a vintage 1980s Cold War Soviet submarine control deck with an aluminum soda can resting beside confidential military launch keys"
        p_c = "Colossal automated industrial bottling plant with millions of glowing red and blue glass bottles moving at hyper-speed on curved conveyor belts under stadium floodlights"

    elif any(k in t_low for k in ("cargill", "grano", "comida", "trigo", "bunge", "alimento", "agricultura")):
        p_a = base_hero or "A colossal industrial grain elevator silo towering over a mountain of golden wheat under an epic stormy harvest sky with a lone massive transport ship loading at night"
        p_b = "Dramatic hands cupping a shower of glowing golden wheat grains illuminated by an intense single shaft of golden light emerging from darkness"
        p_c = "Vast global commodity trading floor filled with towering digital market screens showing food prices skyrocketing in bright amber and red numbers"

    elif any(k in t_low for k in ("nike", "adidas", "puma", "zapatilla", "sneaker", "phil knight", "calzado")):
        p_a = base_hero or "Ultra-luxurious iconic sports sneaker floating weightlessly in mid-air under intense dramatic spotlights on dark reflective obsidian with smoke"
        p_b = "Extreme macro shot of the iconic shoe logo being hand-stitched onto leather next to a signed vintage contract with crisp dollar bills"
        p_c = "A vast monumental footwear design archive vault with thousands of glowing sneaker display cases reaching infinitely into the darkness"

    elif any(k in t_low for k in ("crowdstrike", "palantir", "meta", "tiktok", "algoritmo", "bytedance", "inteligencia artificial", "ai", "pegasus", "stuxnet")):
        p_a = base_hero or "A massive high-tech airport departures board glitching into millions of bright blue crash screens (BSOD) under eerie flickering fluorescent airport lights"
        p_b = "Extreme close-up macro of a glowing silicon microchip processor cracking open with electric blue data sparks and corrupted machine code"
        p_c = "Global military artificial intelligence operations bunker with colossal curved screens tracking worldwide flight patterns and satellite communications"

    elif any(k in t_low for k in ("tranvía", "tranvia", "general motors", "ferrocarril", "tren")):
        p_a = base_hero or "A vintage 1930s classic American streetcar being dismantled on a bustling city street by heavy industrial cranes while GM buses drive by"
        p_b = "Extreme close-up of a severed steel streetcar rail track being paved over with fresh black asphalt under industrial torches"
        p_c = "Dramatic wide aerial view of an American metropolis at dusk with glowing streetcar lines suddenly vanishing into dark highway traffic"

    elif any(k in t_low for k in ("d.b. cooper", "db cooper", "boeing 727", "paracaídas")):
        p_a = "Cinematic thriller shot of a lone man in vintage 1971 trench coat and sunglasses jumping out of the rear stairs of a Boeing 727 into a freezing night thunderstorm with bundle of cash"
        p_b = "Extreme macro of waterlogged, partially decomposed bundles of $20 dollar bills with rubber bands half-buried in the muddy sand of the Columbia River"
        p_c = "Vast Pacific Northwest dark pine forest shrouded in dense mist at twilight with FBI search helicopter spotlights scanning the mountain canopy"

    elif any(k in t_low for k in ("mkultra", "cia", "experimento mental")):
        p_a = "Ominous vintage 1950s psychiatric hospital room with medical equipment, flickering fluorescent lights, and confidential CIA files scattered across a desk"
        p_b = "Extreme close-up macro of a reel-to-reel magnetic audio tape machine spinning in a dark soundproof room with glowing VU meters"
        p_c = "Colossal burning steel incinerator barrel at Langley CIA headquarters overflowing with charred classified files and cassette tapes"

    else:
        ent_or_topic = entity or t_clean
        p_a = base_hero or f"Ultra-photorealistic cinematic documentary poster of {ent_or_topic}, showcasing the iconic physical object or central controversy in high-tension cinematic lighting"
        p_b = f"Extreme macro close-up of the key forensic evidence and confidential mechanism behind {ent_or_topic} on dark reflective marble with dramatic rim light"
        p_c = f"Colossal monumental scale of the empire and global infrastructure of {ent_or_topic} illuminated by dramatic spotlights at night"

    return [
        p_a.rstrip('.') + p_suffix,
        p_b.rstrip('.') + p_suffix,
        p_c.rstrip('.') + p_suffix
    ]


def _acquire_three_distinct_poster_backgrounds(video_path: Path, output_thumb: Path,
                                               topic_title: str = "", hook_text: str = "",
                                               short_data: dict = None, force_regenerate: bool = False,
                                               hero_img: Path = None) -> list[Image.Image]:
    """Obtiene o genera 3 fondos verticales 9:16 COMPLETAMENTE DISTINTOS y ultra-llamativos a pantalla completa
    (estilo póster de cine / Netflix / MagnatesMedia, CERO lupas ni cajas tapando la imagen):
      - Fondo A: Escena épica del sujeto central / producto / conflicto (CERO siluetas genéricas).
      - Fondo B: Macro dramático hiper-vibrante de la evidencia forense o mecanismo de acción.
      - Fondo C: Escala monumental / impacto global / boveda o sala táctica iluminada.
    """
    parent_dir = output_thumb.parent if output_thumb else (video_path.parent if video_path else Path("."))
    clean_topic = re.sub(r'[𐀀-􏿿]', '', str(topic_title or hook_text or "Monopolio")).strip()
    slug_t = re.sub(r'[^a-z0-9]+', '_', clean_topic.lower())[:26].strip('_') or 'topic'

    prompts_abc = _resolve_three_story_specific_thumbnail_prompts(
        topic_title=topic_title, hook_text=hook_text, short_data=short_data, parent_dir=parent_dir
    )

    results: list[Image.Image] = []
    from modules.images import generate_flux_image

    for idx_v, (v_tag, p_txt) in enumerate(zip(("a",), prompts_abc[:1])):
        cache_file = parent_dir / f"thumb_poster_916_{v_tag}_{slug_t}.jpg"
        if force_regenerate and cache_file.exists():
            cache_file.unlink(missing_ok=True)

        if not cache_file.exists() and not force_regenerate:
            for existing_poster in sorted(parent_dir.glob(f"thumb_poster_916_{v_tag}_*.jpg")):
                if existing_poster.stat().st_size > 25000:
                    cache_file = existing_poster
                    break

        if not cache_file.exists():
            for lang_dir in ("ES", "EN"):
                cand_dirs = list((ROOT / "LISTOS_PARA_SUBIR" / lang_dir).glob(f"*{parent_dir.name.split('_', 2)[-1]}*"))
                for cd in cand_dirs:
                    alt = cd / cache_file.name
                    if alt.exists() and alt.stat().st_size > 25000 and not force_regenerate:
                        try:
                            shutil.copy2(str(alt), str(cache_file))
                            break
                        except Exception:
                            pass

        if not cache_file.exists():
            try:
                generate_flux_image(p_txt, cache_file, aspect_ratio="9:16")
            except Exception as _e:
                print(f"[shorts-thumb] Warn generando poster {v_tag}: {_e}")

        if cache_file.exists() and cache_file.stat().st_size > 20000:
            try:
                results.append(Image.open(cache_file).convert("RGB"))
                continue
            except Exception:
                pass

        if idx_v == 0 and hero_img and Path(hero_img).exists():
            try:
                results.append(Image.open(hero_img).convert("RGB"))
                continue
            except Exception:
                pass

        shots_assets = parent_dir / "shots_916" / "assets"
        b_files = sorted(shots_assets.glob("brand_*.jpg")) if shots_assets.exists() else []
        if b_files:
            n_bf = max(1, len(b_files))
            chosen = b_files[idx_v % n_bf]
            results.append(Image.open(chosen).convert("RGB"))
        else:
            results.append(_prepare_bg_image(None, darken=0.88).convert("RGB"))

    return results


def _render_colossal_short_headline(d: ImageDraw.ImageDraw, lines: list[str], cy: int,
                                    tape_fill: tuple, tape_outline: tuple, tape_text_fill: tuple,
                                    badge_text: str = "", badge_accent: str = "red") -> None:
    """Renderiza el titular 3D colosal en 2 líneas con cinta de impacto personalizada por variante."""
    from modules.thumbnail import _draw_status_badge_glass
    # Blindaje contra duplicados o redundancias en titular (ej: 'THOMAS MIDGLEY / THOMAS MIDGLEY')
    if len(lines) >= 2:
        l0 = str(lines[0] or '').strip()
        l1 = str(lines[1] or '').strip()
        w0 = set(re.findall(r'\w+', l0.lower()))
        w1 = set(re.findall(r'\w+', l1.lower()))
        overlap = len(w0.intersection(w1))
        if l0.lower() == l1.lower() or (len(w0) > 0 and overlap >= max(1, len(w0) - 1)):
            diff_words = [w for w in l1.split() if w.lower() not in w0]
            if len(diff_words) >= 2:
                lines[1] = ' '.join(diff_words).upper()
            else:
                lines[1] = 'EL SECRETO OSCURO' if 'vs' not in str(badge_text).lower() else 'EL DUELO FINAL'
    max_w = int(W * 0.88)
    base_size = 154
    font_test = _get_font("BebasNeue.ttf", base_size)
    widest = max((d.textbbox((0, 0), l, font=font_test, stroke_width=4)[2] -
                  d.textbbox((0, 0), l, font=font_test, stroke_width=4)[0]) for l in lines)
    if widest > max_w:
        base_size = max(84, int(base_size * (max_w / widest)))

    font_hook = _get_font("BebasNeue.ttf", base_size)
    line_h = int(base_size * 1.06)
    total_h = len(lines) * line_h

    if badge_text:
        pill_y = cy - (total_h // 2) - 86
        from modules.thumbnail import _smart_word_truncate
        _draw_status_badge_glass(d, W // 2, pill_y, _smart_word_truncate(badge_text.strip().upper(), 26), accent_color=badge_accent)

    start_y = cy - (total_h // 2) + 8
    for l_idx, line in enumerate(lines):
        bb = d.textbbox((0, 0), line, font=font_hook, stroke_width=4)
        lw = bb[2] - bb[0]
        lx = (W - lw) // 2
        ly = start_y + (l_idx * line_h)
        is_last = (l_idx == len(lines) - 1)

        if is_last:
            pad_x, pad_y = 30, 14
            rx0 = max(32, lx - pad_x)
            ry0 = ly + bb[1] - pad_y
            rx1 = min(W - 32, lx + lw + pad_x)
            ry1 = ly + bb[3] + pad_y
            d.rounded_rectangle([rx0 + 7, ry0 + 9, rx1 + 7, ry1 + 9], radius=14, fill=(0, 0, 0, 235))
            d.rounded_rectangle([rx0, ry0, rx1, ry1], radius=12, fill=tape_fill, outline=tape_outline, width=4)
            is_dark_txt = (sum(tape_text_fill[:3]) < 220)
            if not is_dark_txt:
                for depth in range(10, 0, -2):
                    d.text((lx + depth, ly + depth), line, font=font_hook, fill=(8, 4, 6, 255),
                           stroke_width=3, stroke_fill=(8, 4, 6, 255))
                d.text((lx, ly), line, font=font_hook, fill=tape_text_fill,
                       stroke_width=4, stroke_fill=(0, 0, 0, 255))
            else:
                d.text((lx + 3, ly + 3), line, font=font_hook, fill=(255, 255, 255, 160))
                d.text((lx, ly), line, font=font_hook, fill=tape_text_fill,
                       stroke_width=2, stroke_fill=(0, 0, 0, 255))
        else:
            for ox in range(-14, 15, 5):
                for oy in range(-14, 15, 5):
                    d.text((lx + ox, ly + oy + 8), line, font=font_hook, fill=(0, 0, 0, 80))
            for depth in range(15, 0, -2):
                d.text((lx + depth, ly + depth), line, font=font_hook, fill=(4, 4, 8, 255),
                       stroke_width=3, stroke_fill=(4, 4, 8, 255))
            d.text((lx, ly), line, font=font_hook, fill=(255, 255, 255, 255),
                   stroke_width=4, stroke_fill=(0, 0, 0, 255))


def generate_pro_short_thumbnail(video_path: Path, output_thumb: Path,
                                 badge_text: str = "MONOPOLIO TOTAL",
                                 hook_text: str = "EL ROBO DEL SIGLO",
                                 hero_img: Path = None,
                                 topic_title: str = "",
                                 accent_color: str = None,
                                 left_pill: str = "",
                                 right_pill: str = "",
                                 short_data: dict = None,
                                 force_regenerate: bool = False) -> Path:
    """Genera 3 Miniaturas Verticales 9:16 (1080x1920) LIMPIAS, CINEMATOGRÁFICAS Y 100% DIFERENTES:
    - MINIATURA_A.jpg (y MINIATURA_SHORT.jpg): Póster Cinematográfico 1 (Sujeto Central / Crisis de la Historia).
    - MINIATURA_B.jpg: Póster Cinematográfico 2 (Macro / Evidencia Forense / Mecanismo de Acción).
    - MINIATURA_C.jpg: Póster Cinematográfico 3 (Escala Global / Bóveda / Mapa Táctico).
    """
    from modules.thumbnail import (
        _smart_crop_pil,
        _apply_dramatic_grade,
        _draw_magnates_badge_pill,
        _draw_vs_medallion,
        _derive_story_hooks,
        _smart_word_truncate,
    )
    output_thumb.parent.mkdir(parents=True, exist_ok=True)
    is_es = ("/en/" not in output_thumb.as_posix().lower())

    if short_data is None:
        sd_cand = output_thumb.parent / "short_data.json"
        if sd_cand.exists():
            try:
                short_data = json.loads(sd_cand.read_text(encoding="utf-8"))
            except Exception:
                short_data = {}
        else:
            short_data = {}

    posters = _acquire_three_distinct_poster_backgrounds(
        video_path, output_thumb, topic_title=topic_title, hook_text=hook_text,
        short_data=short_data, force_regenerate=force_regenerate, hero_img=hero_img
    )
    img_a = posters[0]

    _title_for_hooks = (short_data.get("title_es" if is_es else "title_en") if isinstance(short_data, dict) else "") or topic_title or hook_text
    _script_for_hooks = (short_data.get("script_es" if is_es else "script_en") if isinstance(short_data, dict) else "") or ""
    _thumb_style = (short_data.get("style") if isinstance(short_data, dict) else None) or "monopolio"
    story_hooks = _derive_story_hooks(_title_for_hooks, is_es=is_es, script_context=_script_for_hooks, style=_thumb_style)
    t_info = get_thumbnail_texts_for_short(short_data, topic_title, lang="es" if is_es else "en")
    if not left_pill or left_pill.upper() in ("EL CASO", "MONOPOLIO", "IMPERIO"):
        left_pill = story_hooks.get("left_tag_a") or t_info["left_pill"]
    if not right_pill or right_pill.upper() in ("EL MERCADO", "THE MARKET", "EXPEDIENTE"):
        right_pill = story_hooks.get("right_tag_a") or t_info["right_pill"]

    is_rivalry = story_hooks.get("is_rivalry", False)
    category = short_data.get("category", "")
    palette = _get_story_color_palette(topic_title or hook_text, category)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r_vig = np.sqrt(((xx - W * 0.5) / (W * 0.90)) ** 2 + ((yy - H * 0.40) / (H * 0.85)) ** 2)
    vig = np.clip(1.0 - r_vig * 0.14, 0.68, 1.0)

    def _prepare_clean_poster_canvas(pil_img: Image.Image, bot_start: int = 1140) -> Image.Image:
        cropped = _smart_crop_pil(pil_img, W, H, y_bias=0.30)
        graded = _apply_dramatic_grade(cropped, contrast=1.28, saturation=1.24, brightness_floor=108.0)
        arr = (np.array(graded.convert("RGB"), dtype=np.float32) * vig[..., None]).astype(np.uint8)
        rgba = Image.fromarray(arr).convert("RGBA")
        grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dg = ImageDraw.Draw(grad)
        for y in range(0, 185):
            p_t = 1.0 - (y / 185.0)
            dg.line([(0, y), (W, y)], fill=(4, 6, 12, int((p_t ** 1.5) * 145)))
        for y in range(bot_start, H):
            p_b = (y - bot_start) / float(H - bot_start)
            dg.line([(0, y), (W, y)], fill=(4, 6, 12, int((p_b ** 1.35) * 242)))
        return Image.alpha_composite(rgba, grad)

    def _add_spotlight(rgba: Image.Image, col: tuple, cy_spot: int = 1490) -> Image.Image:
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dg = ImageDraw.Draw(glow)
        for rad in range(420, 70, -35):
            alpha = int(80 * (1.0 - rad / 420.0) ** 1.35)
            dg.ellipse([W // 2 - int(rad * 1.25), cy_spot - int(rad * 0.48),
                        W // 2 + int(rad * 1.25), cy_spot + int(rad * 0.48)],
                       fill=(col[0], col[1], col[2], alpha))
        glow = glow.filter(ImageFilter.GaussianBlur(radius=28))
        return Image.alpha_composite(rgba, glow)

    def _finalize_and_save(rgba: Image.Image, target_path: Path) -> None:
        rgb = rgba.convert("RGB")
        grain = np.random.normal(0, 1.5, (H, W, 3))
        arr = np.clip(np.array(rgb, dtype=np.float32) + grain, 0, 255).astype(np.uint8)
        Image.fromarray(arr).save(target_path, quality=96)

    # ═══════════════════════════════════════════════════════════════════════════
    # VARIANTE A: Póster Cinematográfico 1 (Sujeto Central / Crisis de la Historia)
    # ═══════════════════════════════════════════════════════════════════════════
    canvas_a = _prepare_clean_poster_canvas(img_a, bot_start=1140)
    hud_a = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    da = ImageDraw.Draw(hud_a)
    font_tag = _get_font("Montserrat-Bold.ttf", 28)
    top_pill_y = 88

    if is_rivalry:
        _draw_magnates_badge_pill(
            da, (36, top_pill_y), _smart_word_truncate(left_pill, 16), font_tag,
            bg_color=(32, 8, 12), text_color=(255, 245, 240),
            border_color=(255, 65, 55, 255), pad_x=18, pad_y=10, radius=12,
            show_dot=True, dot_color=(255, 50, 50)
        )
        bb_r = font_tag.getbbox(_smart_word_truncate(right_pill, 16).upper())
        rw = (bb_r[2] - bb_r[0]) + 72
        _draw_magnates_badge_pill(
            da, (W - rw - 36, top_pill_y), _smart_word_truncate(right_pill, 16), font_tag,
            bg_color=(12, 20, 32), text_color=(255, 230, 80),
            border_color=(255, 215, 45, 255), pad_x=18, pad_y=10, radius=12,
            show_dot=True, dot_color=(65, 220, 255)
        )
        _draw_vs_medallion(da, W // 2, top_pill_y + 26, radius=38)
    else:
        raw_top_badge = str(story_hooks.get("top_pill_a") or short_data.get("context_badge_es" if is_es else "context_badge_en") or left_pill or "CASO ESPECIAL").upper()
        top_badge_txt = _smart_word_truncate(raw_top_badge, 24)
        bb_top = font_tag.getbbox(top_badge_txt)
        tw = (bb_top[2] - bb_top[0]) + 80
        _draw_magnates_badge_pill(
            da, ((W - tw) // 2, top_pill_y), top_badge_txt, font_tag,
            bg_color=palette["pill_bg"], text_color=palette["pill_text"],
            border_color=palette["pill_border"], pad_x=22, pad_y=11, radius=12,
            show_dot=True, dot_color=palette["pill_dot"]
        )

    canvas_a = Image.alpha_composite(canvas_a, hud_a)
    canvas_a = _add_spotlight(canvas_a, palette["spotlight"], cy_spot=1490)

    ov_a = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lines_a = story_hooks.get("var_a") if (story_hooks.get("var_a") and len(story_hooks["var_a"]) == 2) else [_smart_word_truncate(left_pill, 18), _smart_word_truncate(hook_text, 19)]
    _render_colossal_short_headline(
        ImageDraw.Draw(ov_a), lines_a, cy=1495,
        tape_fill=palette["tape_fill"], tape_outline=palette["tape_outline"], tape_text_fill=palette["tape_text_fill"],
        badge_text=story_hooks.get("badge_a") or badge_text, badge_accent=palette["badge_accent"]
    )
    canvas_a = Image.alpha_composite(canvas_a, ov_a)
    _finalize_and_save(canvas_a, output_thumb)
    # Modo 1 sola miniatura maestra por Short (limpiar variantes redundantes si existieran)
    for extra_name in ("MINIATURA_A.jpg", "MINIATURA_B.jpg", "MINIATURA_C.jpg"):
        extra_p = output_thumb.parent / extra_name
        if extra_p.exists() and extra_p.resolve() != output_thumb.resolve():
            extra_p.unlink(missing_ok=True)

    return output_thumb


# ═════════════════════════════════════════════════════════════════════════════
# 7. FICHA DE SUBIDA Y METADATOS YOUTUBE (FICHA_YOUTUBE_COPIAR.TXT)
# ═════════════════════════════════════════════════════════════════════════════

def _is_mostly_spanish(text: str) -> bool:
    if not text:
        return False
    sample = f" {text.lower()} "
    spanish_indicators = [" el ", " la ", " de ", " que ", " en ", " los ", " del ", " las ", " por ", " un ", " para ", " con ", " no ", " una ", " su ", " al ", "¿", "¡", "está", "están", "más", "cómo", "historia", "monopolio", "dueño", "crees"]
    matches = sum(1 for w in spanish_indicators if w in sample)
    return matches >= 2


def _build_english_metadata(short_data: dict, topic_title: str) -> dict:
    title_en = short_data.get("title_en") or topic_title
    script_en = short_data.get("script_en") or ""

    # 1. Usar youtube_metadata_en si existe y no es español
    meta_en = short_data.get("youtube_metadata_en")
    if meta_en and isinstance(meta_en, dict):
        desc = meta_en.get("description", "")
        if desc and not _is_mostly_spanish(desc):
            return meta_en

    # 2. Generar metadatos nativos en inglés ULTRA-VIRALES
    clean_topic = re.sub(r'[\U00010000-\U0010ffff]', '', str(title_en)).strip()
    clean_topic = "".join(c for c in clean_topic if ord(c) < 128 or c.isalnum() or c.isspace()).strip()
    clean_topic = re.sub(r'^(the\s+|why\s+|how\s+)', '', clean_topic, flags=re.IGNORECASE).strip()
    main_topic = re.split(r'[:\-–—]', clean_topic)[0].strip() or clean_topic

    # Fórmulas virales para títulos EN
    title_opts = [
        f"{main_topic}'s SECRET Nobody Talks About 🤯",
        f"Why {main_topic} Controls EVERYTHING You Buy ⚠️",
        f"The {main_topic} Scam: How They Rob You Legally 💀"
    ]

    sentences = [s.strip() for s in re.split(r'[\.!\?]', script_en) if len(s.strip()) > 15]
    lead = ". ".join(sentences[:2]) + "." if sentences else f"The shocking truth behind {clean_topic} that nobody talks about."

    desc_en = (
        f"{lead}\n\n"
        f"In this investigation, Monopoly Zero exposes how {main_topic} rigged the market and eliminated real competition.\n\n"
        f"🔴 SUBSCRIBE to Monopoly Zero for weekly investigations into corporate monopolies, shadow power, and financial scandals.\n"
        f"💬 Comment which company, brand, or billionaire you want us to expose next.\n\n"
        f"#Shorts #MonopolyZero #{re.sub(r'[^A-Za-z0-9]', '', main_topic)[:20]} "
        f"#Business #Finance #Investigation #Monopoly #Economy #CorporatePower #Documentary"
    )

    pinned_en = (
        f"📌 {main_topic} doesn't want you to know this. Business genius or corporate crime? "
        f"👇 Drop your take below and subscribe for the next exposé."
    )

    tags_en = [
        "Shorts", "Monopoly Zero", main_topic[:25],
        "Business", "Finance", "Documentary", "Investigation", "Economy",
        "Corporate Power", "Monopoly", "Scandal", "Secrets", "Money",
        "Wall Street", "Capitalism", "Fraud", "History", "Technology",
        "Companies", "Billionaires"
    ]

    return {
        "title_options": title_opts,
        "description": desc_en,
        "pinned_comment": pinned_en,
        "tags": tags_en
    }


def _sanitize_youtube_reach_text(text: str) -> str:
    """Elimina etiquetas de plantilla ('LÍNEA 1:', 'LINE 1:') y suaviza palabras que activan el filtro de alcance limitado de YouTube Shorts."""
    from modules.viral_title_engine import sanitize_viral_text
    return sanitize_viral_text(text, lang="es")

def _legacy_sanitize_youtube_reach_text(text: str) -> str:
    if not text:
        return ""
    cleaned = re.sub(r"(?im)^\s*(?:l[íi]nea|line)\s*\d+\s*[:\-–—]\s*", "", str(text))
    # Reemplazar términos que bloquean el Seed Pool de Shorts en canales nuevos
    replacements = [
        (r"\btr[áa]fico de armas\b", "comercio fantasma"),
        (r"\btrafica armas\b", "opera rutas secretas"),
        (r"\bactividades ilegales\b", "operaciones encubiertas"),
        (r"\bil[íi]citas\b", "clandestinas"),
        (r"\bhackeo\b", "golpe digital"),
        (r"\bhackearon\b", "infiltraron"),
        (r"💀", "🤯"),
    ]
    for pat, rep in replacements:
        cleaned = re.sub(pat, rep, cleaned, flags=re.IGNORECASE)
    return cleaned.strip()


def export_youtube_shorts_kit(output_dir: Path, short_data: dict, topic_title: str,
                              final_dur: float, lang: str = "es"):
    """Exporta la ficha de YouTube optimizada para copiar y pegar directamente en español o inglés."""
    is_en = (lang == "en")
    channel_name = "MONOPOLY ZERO" if is_en else "MONOPOLIO CERO"

    if is_en:
        meta = _build_english_metadata(short_data, topic_title)
        short_data["youtube_metadata_en"] = meta
        titles = meta.get("title_options", [short_data.get("title_en", topic_title)])
        topic_display = short_data.get("title_en") or topic_title
        topic_clean_en = re.sub(r'[^\w\s]', '', topic_display).strip()
        desc = _sanitize_youtube_reach_text(meta.get("description", (
            f"The truth behind {topic_clean_en} that nobody talks about. An exclusive investigation by {channel_name}.\n\n"
            f"🔴 SUBSCRIBE to {channel_name} for more investigations like this.\n"
            f"💬 Comment which company, brand, or billionaire you want us to expose next.\n\n"
            f"#Shorts #MonopolyZero #{re.sub(r'[^A-Za-z0-9]', '', topic_clean_en)[:20]} "
            f"#Finance #Business #Documentary #Monopoly #Economy #Power #Investigation"
        )))
        pinned = meta.get("pinned_comment", (
            f"📌 Did you know this about {topic_clean_en}? Business genius or abuse of power? "
            f"👇 Comment your take and subscribe for the next case we're exposing."
        ))
        tags = meta.get("tags", [
            "Shorts", "Monopoly Zero", topic_clean_en.split()[0] if topic_clean_en else "Company",
            "Finance", "Business", "Documentary", "Monopoly", "Economy", "Power",
            "Investigation", "Corporations", "Capitalism", "Secrets", "Money",
            "Wall Street", "Fraud", "Scandal", "History", "Technology", "Corporate"
        ])

        txt_content = f"""================================================================================
PUBLISHING SHEET — YOUTUBE SHORTS ({channel_name}) [EN]
TOPIC: {topic_display}
DURATION: {final_dur:.1f} seconds (1080x1920 Vertical · 24fps)
================================================================================

[1] TITLE (Copy one of these 3 recommended options):
Option A: {titles[0] if len(titles) > 0 else topic_display}
Option B: {titles[1] if len(titles) > 1 else topic_display}
Option C: {titles[2] if len(titles) > 2 else topic_display}

--------------------------------------------------------------------------------
[2] FULL DESCRIPTION (Copy and paste directly into YouTube Studio):
{desc}

--------------------------------------------------------------------------------
[3] PINNED COMMENT (Publish and pin within the first 60 seconds):
{pinned}

--------------------------------------------------------------------------------
[4] TAGS (Copy as a block):
{", ".join(tags)}

--------------------------------------------------------------------------------
[5] RECOMMENDED SETTINGS:
- Thumbnail: In YouTube Studio PC, select the very first frame (0:00) where MINIATURA_SHORT.jpg is already embedded, or upload MINIATURA_SHORT.jpg via the YouTube Mobile App.
- Related Video: Link to the full documentary on {channel_name} about this case.
- Visibility: Public or schedule during peak viewing hours (6:00 PM - 9:00 PM).
================================================================================
"""

        md_content = f"""# 📱 Publishing Guide — YouTube Short: {topic_display}

- **Duration:** `{final_dur:.1f}s` (Shorts Standard: strictly < 60s)
- **Resolution:** `1080x1920` (9:16 Native Vertical)
- **Master Audio:** `-14 LUFS` Broadcast
- **Language:** `EN` ({channel_name})

## 📌 Recommended Title
`{titles[0] if titles else topic_display}`

## 📝 Full Description
```text
{desc}
```

## 💬 Pinned Comment
> `{pinned}`

## 🏷️ Tags
`{", ".join(tags)}`
"""

    else:
        meta = short_data.get("youtube_metadata_es") or short_data.get("youtube_metadata", {})
        titles = meta.get("title_options", [short_data.get("title_es", topic_title)])
        topic_display = short_data.get("title_es") or topic_title
        topic_clean = re.sub(r'[^\w\s]', '', topic_display).strip()
        desc = _sanitize_youtube_reach_text(meta.get("description", (
            f"La verdad detrás de {topic_clean} que nadie te cuenta. Una investigación exclusiva de {channel_name}.\n\n"
            f"🔴 SUSCRÍBETE a {channel_name} para más investigaciones como esta.\n"
            f"💬 Comenta qué empresa, marca o millonario quieres que destapemos.\n\n"
            f"#Shorts #MonopolioCero #{re.sub(r'[^A-Za-z0-9]', '', topic_clean)[:20]} "
            f"#Finanzas #Negocios #Documental #Monopolio #Economia #Poder #Investigacion"
        )))
        pinned = meta.get("pinned_comment", (
            f"📌 ¿Sabías esto sobre {topic_clean}? ¿Genio del negocio o abuso de poder? "
            f"👇 Comenta tu opinión y suscríbete para el próximo caso que vamos a destapar."
        ))
        _is_sap = (str(short_data.get("style", "")).lower() == "sapiens")
        tags = meta.get("tags", [
            "Shorts", "Monopolio Cero", topic_clean.split()[0] if topic_clean else ("Ciencia" if _is_sap else "Empresa"),
            "Ciencia", "Tecnologia", "Inteligencia Artificial", "Espacio", "Curiosidades",
            "Documental", "Ingenieria", "Fisica", "Futuro", "Innovacion", "Sapiens", "Datos Curiosos"
        ] if _is_sap else [
            "Shorts", "Monopolio Cero", topic_clean.split()[0] if topic_clean else "Empresa",
            "Finanzas", "Negocios", "Documental", "Monopolio", "Economia", "Poder",
            "Investigacion", "Corporaciones", "Capitalismo", "Secretos", "Dinero",
            "Empresas", "Wall Street", "Fraude", "Escandalo", "Historia", "Tecnologia"
        ])

        txt_content = f"""================================================================================
FICHA DE PUBLICACIÓN — YOUTUBE SHORTS ({channel_name}) [ES]
TEMA: {topic_display}
DURACIÓN: {final_dur:.1f} segundos (1080x1920 Vertical · 24fps)
================================================================================

[1] TÍTULO (Copiar una de estas 3 opciones recomendadas):
Opción A: {titles[0] if len(titles) > 0 else topic_display}
Opción B: {titles[1] if len(titles) > 1 else topic_display}
Opción C: {titles[2] if len(titles) > 2 else topic_display}

--------------------------------------------------------------------------------
[2] DESCRIPCIÓN COMPLETA (Copiar y pegar directamente en YouTube Studio):
{desc}

--------------------------------------------------------------------------------
[3] COMENTARIO FIJADO (Pinned Comment — Publicar y fijar en los primeros 60 segundos):
{pinned}

--------------------------------------------------------------------------------
[4] ETIQUETAS / TAGS (Copiar en bloque):
{", ".join(tags)}

--------------------------------------------------------------------------------
[5] PARÁMETROS RECOMENDADOS:
- Miniatura: En YouTube Studio PC, selecciona el primer fotograma (0:00) donde MINIATURA_SHORT.jpg ya viene incrustada, o sube MINIATURA_SHORT.jpg desde la app móvil.
- Video relacionado: Vincular al documental largo de {channel_name} sobre este caso.
- Visibilidad: Público o programar en el horario de mayor audiencia (18:00 - 21:00).
================================================================================
"""

        md_content = f"""# 📱 Ficha de Publicación — YouTube Short: {topic_display}

- **Duración:** `{final_dur:.1f}s` (Estándar Shorts: estrictamente < 60s)
- **Resolución:** `1080x1920` (9:16 Vertical Nativo)
- **Audio Master:** `-14 LUFS` Broadcast
- **Idioma:** `ES` ({channel_name})

## 📌 Título Recomendado
`{titles[0] if titles else topic_display}`

## 📝 Descripción
```text
{desc}
```

## 💬 Comentario Fijado
> `{pinned}`

## 🏷️ Etiquetas
`{", ".join(tags)}`
"""

    (output_dir / "FICHA_YOUTUBE_COPIAR.txt").write_text(txt_content, encoding="utf-8")
    (output_dir / "SUBIR_A_YOUTUBE.md").write_text(md_content, encoding="utf-8")
    (output_dir / "GUION_SHORT.txt").write_text(short_data.get("script_en" if is_en else "script_es", ""), encoding="utf-8")

    # Multi-plataforma: generar fichas para TikTok e Instagram Reels
    try:
        from modules.multi_platform import export_all_platforms
        export_all_platforms(output_dir, short_data, topic_title, lang)
    except Exception as e:
        print(f"[shorts] ⚠️ Error generando fichas multi-plataforma: {e}")


# ═════════════════════════════════════════════════════════════════════════════
# 8. ORQUESTADOR MAESTRO DE PRODUCCIÓN DE SHORTS
# ═════════════════════════════════════════════════════════════════════════════

def produce_master_pro_short(topic_title: str, output_dir: Path, lang: str = "es", log_callback=print, shared_assets_dir: Path = None, force_voice: bool = False, music_track_override: Path = None, force_new_assets: bool = False, style: str = "monopolio") -> Path:
    """Orquesta la producción cinematográfica completa de un YouTube Short profesional de élite (ES o EN)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    shots_dir = output_dir / "shots_916"
    shots_dir.mkdir(parents=True, exist_ok=True)

    _log(log_callback, f"🎬 [Shorts Pro]: Iniciando suite de producción vertical [{lang.upper()}] para '{topic_title}'...", 5)

    # 1. Guion y desglose de 14 micro-cortes
    short_data_cache = output_dir / "short_data.json"
    if not force_new_assets and not short_data_cache.exists():
        other_lang = "EN" if lang == "es" else "ES"
        cand_dirs = list((output_dir.parents[1] / other_lang).glob(f"*_{output_dir.name.split('_', 2)[-1]}*"))
        if cand_dirs and (cand_dirs[0] / "short_data.json").exists():
            try:
                shutil.copy2(str(cand_dirs[0] / "short_data.json"), str(short_data_cache))
                _log(log_callback, f"📂 [Shorts Pro]: Sincronizando guion compartido desde versión {other_lang}...", 8)
            except Exception:
                pass

    if short_data_cache.exists():
        try:
            with open(short_data_cache, "r", encoding="utf-8") as f:
                short_data = json.load(f)
            _log(log_callback, f"📂 [Shorts Pro]: Usando guion y desglose existente desde cache...", 10)
        except Exception:
            short_data = generate_short_script_and_shotlist(topic_title, lang=lang, log_callback=log_callback, style=style)
    else:
        short_data = generate_short_script_and_shotlist(topic_title, lang=lang, log_callback=log_callback, style=style)
        try:
            with open(short_data_cache, "w", encoding="utf-8") as f:
                json.dump(short_data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    if _ensure_stock_queries(short_data, topic_title, log_callback=log_callback):
        try:
            with open(short_data_cache, "w", encoding="utf-8") as f:
                json.dump(short_data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
    style = short_data.get("style") or style
    shots_plan = sanitize_shorts_plan(short_data.get("shots", []), topic_title=topic_title, style=style)

    # 2. Locución calibrada < 54 segundos con CTA hablado obligatorio al cierre
    voice_path = output_dir / "voice_short.mp3"
    srt_file = output_dir / "SUBTITULOS_SHORT.srt"
    ass_file = output_dir / "subtitles_safe_zone.ass"

    script_key = "script_en" if lang == "en" else "script_es"
    raw_script_txt = short_data.get(script_key) or short_data.get("script_es", "")
    sanitized_script_txt = _sanitize_script_conclusion(raw_script_txt, topic_title=topic_title, lang=lang)
    if sanitized_script_txt != raw_script_txt:
        short_data[script_key] = sanitized_script_txt
        force_voice = True
        try:
            with open(short_data_cache, "w", encoding="utf-8") as f:
                json.dump(short_data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    if not force_voice and voice_path.exists() and voice_path.stat().st_size > 10000:
        cmd_p = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(voice_path)]
        try:
            res_p = subprocess.run(cmd_p, capture_output=True, text=True, timeout=15)
        except Exception:
            res_p = subprocess.CompletedProcess(args=cmd_p, returncode=1, stdout="")
        try:
            total_voice_dur = float(res_p.stdout.strip())
        except Exception:
            total_voice_dur = 52.8
        _log(log_callback, f"🎙️ [Shorts Pro]: Usando locución existente ({total_voice_dur:.1f}s)...", 20)
    else:
        voice_path, total_voice_dur = generate_short_audio(
            sanitized_script_txt,
            voice_path,
            lang=lang,
            log_callback=log_callback
        )
        ass_file.unlink(missing_ok=True)
        srt_file.unlink(missing_ok=True)
        for old_sh in (output_dir / "shots_916").glob("shot_*.mp4"):
            old_sh.unlink(missing_ok=True)

    # 3. Subtítulos Karaoke palabra por palabra vía Whisper en la Safe Zone
    _log(log_callback, f"🎙️ [Shorts Pro]: Transcribiendo subtítulos Karaoke [{lang.upper()}] en la Safe Zone...", 25)
    if not (ass_file.exists() and ass_file.stat().st_size > 500):
        try:
            generate_short_ass_and_srt(voice_path, ass_file, srt_file, lang=lang)
        except Exception as e_tr:
            _log(log_callback, f"⚠️ [Shorts Pro]: Whisper fallback ({e_tr})")

    # 4. Asignar duraciones con Cadencia Scroll-Stopper (Gancho ultra-rápido 0-4s + Ola Dinámica) + Colchón de Loop (0.5s)
    OUTRO_CUSHION = 1.35
    XFADE_DUR = 0.12
    n_shots = max(1, len(shots_plan))
    xfade_total_loss = (n_shots - 1) * XFADE_DUR if n_shots > 1 else 0.0
    total_video_dur = round(total_voice_dur + OUTRO_CUSHION, 2)
    total_shots_time = round(total_video_dur + xfade_total_loss, 2)
    dur_per_shot = round(total_shots_time / n_shots, 2)

    # Pesos de cadencia para Shorts: Cortes 1 y 2 ultra-rápidos (~2.0s y ~2.4s) para retener el scroll, luego ola rítmica
    short_cadence_weights = [0.88, 0.96, 1.04, 1.00, 1.08, 0.96, 1.04, 1.00, 1.04, 1.00]
    n_scw = max(1, len(short_cadence_weights))
    raw_w = [short_cadence_weights[i % n_scw] for i in range(n_shots)]
    w_sum = sum(raw_w) or 1.0
    for idx_w, sh in enumerate(shots_plan):
        sh["duration"] = max(1.8, round(total_shots_time * (raw_w[idx_w] / w_sum), 2))
    if len(shots_plan) > 1:
        diff = round(total_shots_time - sum(s["duration"] for s in shots_plan[:-1]), 2)
        if diff >= 1.8:
            shots_plan[-1]["duration"] = diff

    # 5. Adquirir Arsenal de Material 100% REAL y verificado por visión
    if not force_new_assets and not shared_assets_dir:
        other_lang = "EN" if lang == "es" else "ES"
        cand_dirs = list((output_dir.parents[1] / other_lang).glob(f"*_{output_dir.name.split('_', 2)[-1]}*"))
        if cand_dirs and (cand_dirs[0] / "shots_916" / "assets").exists():
            cand_assets = cand_dirs[0] / "shots_916" / "assets"
            # Solo reutilizar si ya cuenta con al menos 5 fotos oficiales verificadas de la nueva arquitectura
            verified_brand_imgs = list(cand_assets.glob("brand_*.jpg"))
            if len(verified_brand_imgs) >= 5:
                shared_assets_dir = cand_assets

    if shared_assets_dir and shared_assets_dir.exists() and len(list(shared_assets_dir.glob("brand_*.jpg"))) >= 5:
        _log(log_callback, f"♻️ [Shorts Pro]: Sincronizando arsenal visual de marca verificado ({shared_assets_dir.parent.parent.name})...", 30)
        dest_assets = shots_dir / "assets"
        dest_assets.mkdir(parents=True, exist_ok=True)
        pool_videos = []
        pool_photos = []
        for f in sorted(shared_assets_dir.iterdir()):
            tgt = dest_assets / f.name
            if not tgt.exists():
                try:
                    shutil.copy2(str(f), str(tgt))
                except Exception:
                    pass
            if tgt.exists():
                if tgt.suffix.lower() == ".mp4":
                    pool_videos.append(tgt)
                elif tgt.suffix.lower() in (".jpg", ".jpeg", ".png"):
                    pool_photos.append(tgt)
    else:
        _log(log_callback, f"🏛️ [Shorts Pro]: Director de Investigación adquiriendo fotos REALES verificadas de la marca...", 30)
        real_assets = acquire_real_shorts_assets(
            topic_title,
            short_data.get("script_es" if lang == "es" else "script_en", ""),
            shots_dir / "assets",
            plan=short_data.get("visual_plan"),
            log_callback=log_callback
        )
        pool_videos = list(real_assets.get("videos", []))
        pool_photos = list(real_assets.get("photos", []))

    # 6. Generar y Renderizar micro-cortes con CERO REPETICIÓN y encuadre inteligente de rostros
    _log(log_callback, f"🎨 [Shorts Pro]: Montando los {len(shots_plan)} micro-cortes con prioridad de marca en los primeros 30s...", 35)

    rendered_shots = []
    hero_image_for_thumb = pool_photos[0] if pool_photos else None

    available_videos = list(pool_videos)
    available_photos = list(pool_photos)
    used_source_paths = set()
    stock_registry = _load_shorts_stock_registry()
    # Runway desactivado por decisión del usuario (sin créditos). Reactivar solo con SHORTS_RUNWAY_MAX>0 en config/.env
    runway_max = int(os.getenv("SHORTS_RUNWAY_MAX", "0") or 0)
    motion_stats = {"stock": 0, "runway": 0, "image": 0}

    audit_items = []

    for idx, raw_sh in enumerate(shots_plan):
        sh = _localize_shot(raw_sh, lang=lang)
        shot_f = shots_dir / f"shot_{idx+1:03d}.mp4"
        sh_type = sh.get("type", "real_photo")
        dur_this_shot = sh.get("duration", dur_per_shot)
        pct = 35 + int(((idx + 1) / n_shots) * 35)

        _log(log_callback, f"🎬 [Shorts Pro]: Plano {idx+1}/{n_shots} ({sh_type} - {dur_this_shot:.1f}s)...", pct)

        if shot_f.exists() and shot_f.stat().st_size > 10000:
            rendered_shots.append(shot_f)
            continue

        # Para tarjetas de texto/prensa, usar una foto de marca como fondo difuminado SIN consumir available_photos
        n_pp = max(1, len(pool_photos))
        card_bg_photo = pool_photos[idx % n_pp] if pool_photos else None

        try:
            if sh_type == "press_vertical":
                render_vertical_press_card(sh, shot_f, duration=dur_this_shot, bg_source=card_bg_photo)
            elif sh_type == "dossier_vertical":
                render_vertical_dossier(sh, shot_f, duration=dur_this_shot, bg_source=card_bg_photo)
            elif sh_type == "stat_slam":
                render_vertical_stat_slam(sh, shot_f, duration=dur_this_shot, bg_source=card_bg_photo)
            elif sh_type == "badge_text":
                render_vertical_badge_text(sh, shot_f, duration=dur_this_shot, bg_source=card_bg_photo)

            elif sh_type in ("real_video", "stock_vertical"):
                # Escenas específicas/imposibles/únicas van DIRECTO a escena exacta Flux 9:16 (cero stock genérico)
                img_out = shots_dir / f"scene_916_{idx+1:03d}.jpg"
                motion_src = shots_dir / f"motion_src_{idx+1:03d}.mp4"
                scene_desc = str(sh.get("desc") or "").strip()
                force_exact_ai = _needs_exact_ai_visual(scene_desc, topic_title, sh)
                motion_kind = None
                if force_exact_ai:
                    _log(log_callback, f"   🎨 [Escena Exacta IA]: '{scene_desc[:55]}' (omitido stock genérico)")
                    if _ensure_scene_image_916(sh, img_out, output_dir, topic_title, idx, available_photos, card_bg_photo, style=style):
                        if motion_stats["runway"] < runway_max and _runway_vertical_clip(img_out, motion_src, scene_desc, log_callback):
                            motion_kind = "runway"
                        else:
                            render_vertical_cinematic_clip(img_out, shot_f, duration=dur_this_shot, motion_idx=idx)
                            used_source_paths.add(str(img_out.resolve()))
                            motion_stats["image"] += 1
                    if motion_kind == "runway" and motion_src.exists() and _fit_vertical_motion(motion_src, shot_f, dur_this_shot):
                        motion_stats["runway"] += 1
                        used_source_paths.add(str(motion_src.resolve()))
                else:
                    if not motion_src.exists():
                        for lang_dir in ("ES", "EN"):
                            alt_m = ROOT / "LISTOS_PARA_SUBIR" / lang_dir / output_dir.name / "shots_916" / motion_src.name
                            if alt_m.exists() and alt_m.stat().st_size > 50000 and alt_m.resolve() != motion_src.resolve():
                                try:
                                    shutil.copy2(str(alt_m), str(motion_src))
                                    motion_kind = "reuse"
                                    break
                                except Exception:
                                    pass
                    if not motion_src.exists() and idx == 0 and motion_stats["runway"] < runway_max:
                        if _ensure_scene_image_916(sh, img_out, output_dir, topic_title, idx, available_photos, card_bg_photo, style=style) \
                                and _runway_vertical_clip(img_out, motion_src, scene_desc, log_callback):
                            motion_kind = "runway"
                    if not motion_src.exists():
                        if fetch_vertical_stock_source(sh.get("stock_queries") or _heuristic_stock_queries(scene_desc),
                                                       motion_src, stock_registry, log_callback):
                            motion_kind = "stock"
                    if not motion_src.exists() and motion_stats["runway"] < runway_max:
                        if _ensure_scene_image_916(sh, img_out, output_dir, topic_title, idx, available_photos, card_bg_photo, style=style) \
                                and _runway_vertical_clip(img_out, motion_src, scene_desc, log_callback):
                            motion_kind = "runway"
                    if motion_src.exists() and _fit_vertical_motion(motion_src, shot_f, dur_this_shot):
                        if motion_kind in ("stock", "runway"):
                            motion_stats[motion_kind] += 1
                        elif motion_kind == "reuse":
                            motion_stats["stock"] += 1
                        used_source_paths.add(str(motion_src.resolve()))
                        if motion_kind != "runway":
                            audit_items.append({"idx": idx, "shot_f": shot_f, "sh": sh, "dur": dur_this_shot, "desc": scene_desc or topic_title})
                    else:
                        _ensure_scene_image_916(sh, img_out, output_dir, topic_title, idx, available_photos, card_bg_photo, style=style)
                        render_vertical_cinematic_clip(img_out, shot_f, duration=dur_this_shot, motion_idx=idx)
                        used_source_paths.add(str(img_out.resolve()))
                        motion_stats["image"] += 1
                if hero_image_for_thumb is None and img_out.exists():
                    hero_image_for_thumb = img_out

            elif sh_type in ("real_photo", "archive_vertical"):
                scene_desc = str(sh.get("desc") or f"Documentary photograph of {topic_title}").strip()
                if available_photos and not _needs_exact_ai_visual(scene_desc, topic_title, sh):
                    p_choice = available_photos.pop(0)
                    render_vertical_cinematic_clip(p_choice, shot_f, duration=dur_this_shot, motion_idx=idx)
                    used_source_paths.add(str(p_choice.resolve()))
                    audit_items.append({"idx": idx, "shot_f": shot_f, "sh": sh, "dur": dur_this_shot, "desc": scene_desc})
                elif available_videos and not _needs_exact_ai_visual(scene_desc, topic_title, sh):
                    v_choice = available_videos.pop(0)
                    render_vertical_stock_clip(v_choice, shot_f, duration=dur_this_shot)
                    used_source_paths.add(str(v_choice.resolve()))
                    audit_items.append({"idx": idx, "shot_f": shot_f, "sh": sh, "dur": dur_this_shot, "desc": scene_desc})
                else:
                    img_out = shots_dir / f"scene_916_{idx+1:03d}.jpg"
                    _ensure_scene_image_916(sh, img_out, output_dir, topic_title, idx, available_photos, card_bg_photo, style=style)
                    render_vertical_cinematic_clip(img_out, shot_f, duration=dur_this_shot, motion_idx=idx)
                    used_source_paths.add(str(img_out.resolve()))
                    motion_stats["image"] += 1

            elif available_photos:
                # Plano 'hero' de IA: si quedan fotos reales verificadas de la marca, usarlas antes que una imagen inventada
                p_choice = available_photos.pop(0)
                render_vertical_cinematic_clip(p_choice, shot_f, duration=dur_this_shot, motion_idx=idx)
                used_source_paths.add(str(p_choice.resolve()))
            else:
                img_out = shots_dir / f"hero_{idx+1:03d}.jpg"
                if not img_out.exists():
                    from modules.images import generate_flux_image
                    core_co = _extract_company_from_title(topic_title)
                    p_flux = sh.get("prompt_flux") or (
                        f"Ultra-photorealistic 8k vertical 9:16 IMAX science documentary shot of {topic_title}, deep space navy and quantum cyan laboratory lighting, clean cinematic frame, no text"
                        if str(style).lower() == "sapiens" else
                        f"Hyper-realistic 8k vertical 9:16 macro cinema shot representing {core_co} financial empire, dark obsidian vault with cash and gold, clean unbranded surfaces, zero signs, no text"
                    )
                    try:
                        generate_flux_image(p_flux, img_out, aspect_ratio="9:16")
                        if not _verify_short_visual_asset(img_out, topic_title, p_flux, require_brand=False) and available_photos:
                            p_choice = available_photos.pop(0)
                            shutil.copy2(str(p_choice), str(img_out))
                    except Exception:
                        _prepare_bg_image(card_bg_photo, darken=0.80).save(img_out)
                if hero_image_for_thumb is None and img_out.exists():
                    hero_image_for_thumb = img_out
                render_vertical_cinematic_clip(img_out, shot_f, duration=dur_this_shot, motion_idx=idx)
                used_source_paths.add(str(img_out.resolve()))

        except Exception as e_shot:
            _log(log_callback, f"⚠️ [Shorts Pro]: Error en corte {idx+1} ({e_shot}), aplicando fallback con plano único...")
            fb_jpg = shots_dir / f"fallback_{idx+1:03d}.jpg"
            if not fb_jpg.exists():
                _prepare_bg_image(None, darken=0.88).save(fb_jpg)
            render_vertical_cinematic_clip(fb_jpg, shot_f, duration=dur_this_shot, motion_idx=idx)

        rendered_shots.append(shot_f)

    # 6.4 Auditoría por Visión IA (1 llamada batch): reemplaza cualquier stock genérico con Flux exacto
    if audit_items:
        _vision_audit_short_shots(audit_items, shots_dir, output_dir, topic_title, style, card_bg_photo, log_callback)

    # 6.5 Auditoría de Cero Repetición en los Cortes Renderizados
    import hashlib
    seen_shot_hashes = {}
    for idx_sh, sf in enumerate(rendered_shots):
        if sf.exists() and sf.stat().st_size > 10000:
            h = hashlib.md5(sf.read_bytes()[:65536]).hexdigest()
            if h in seen_shot_hashes:
                _log(log_callback, f"🧹 [Shorts Pro]: Detectado corte duplicado ({sf.name}), regenerando con plano exclusivo...")
                img_fresh = shots_dir / f"unique_replacement_{idx_sh+1:03d}.jpg"
                from modules.images import generate_flux_image
                p_rep = f"Ultra-photorealistic 8k vertical 9:16 dramatic scene about {topic_title}, modern flagship angle {idx_sh+1}, no text"
                try:
                    generate_flux_image(p_rep, img_fresh, aspect_ratio="9:16")
                except Exception:
                    _prepare_bg_image(None, darken=0.85).save(img_fresh)
                render_vertical_cinematic_clip(img_fresh, sf, duration=dur_per_shot)
            else:
                seen_shot_hashes[h] = idx_sh

    _save_shorts_stock_registry(stock_registry)
    _log(log_callback, f"🎞️ [Shorts Pro]: Mezcla visual -> video stock: {motion_stats['stock']} | Runway: {motion_stats['runway']} | imagen animada: {motion_stats['image']}")
    raw_vertical_video = output_dir / "temp_raw_vertical.mp4"

    # Intentar concatenar con micro-crossfade (0.12s) entre planos para suavidad cinematográfica
    crossfade_ok = False
    if len(rendered_shots) >= 3:
        try:
            # Construir filtergraph de xfade encadenado
            xfade_dur = 0.12
            inputs = []
            for sf in rendered_shots:
                inputs.extend(["-i", str(sf)])

            # Calcular duraciones de cada clip con ffprobe
            clip_durs = []
            for sf in rendered_shots:
                probe_cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                             "-of", "default=noprint_wrappers=1:nokey=1", str(sf)]
                try:
                    probe_r = subprocess.run(probe_cmd, capture_output=True, text=True, timeout=15)
                except Exception:
                    probe_r = subprocess.CompletedProcess(args=probe_cmd, returncode=1, stdout="")
                try:
                    clip_durs.append(float(probe_r.stdout.strip()))
                except (ValueError, AttributeError):
                    clip_durs.append(dur_per_shot)

            # Construir cadena de xfade
            n = len(rendered_shots)
            filter_parts = []
            offset = clip_durs[0] - xfade_dur
            filter_parts.append(f"[0:v][1:v]xfade=transition=fade:duration={xfade_dur}:offset={offset:.3f}[v1]")
            for i in range(2, n):
                prev = f"v{i-1}"
                cur = f"v{i}"
                offset += clip_durs[i-1] - xfade_dur
                filter_parts.append(f"[{prev}][{i}:v]xfade=transition=fade:duration={xfade_dur}:offset={offset:.3f}[{cur}]")

            last_label = f"v{n-1}"
            filter_str = ";".join(filter_parts)

            xfade_cmd = ["ffmpeg", "-y"] + inputs + [
                "-filter_complex", filter_str,
                "-map", f"[{last_label}]",
                "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
                "-an", str(raw_vertical_video)
            ]
            xfade_result = subprocess.run(xfade_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace', timeout=120)
            if xfade_result.returncode == 0 and raw_vertical_video.exists() and raw_vertical_video.stat().st_size > 50000:
                crossfade_ok = True
                _log(log_callback, "✨ [Shorts Pro]: Micro-crossfade (0.12s) aplicado entre planos.")
        except Exception as e_xfade:
            _log(log_callback, f"⚠️ [Shorts Pro]: Crossfade falló ({e_xfade}), usando corte directo.")

    # Fallback: concatenación directa (corte duro)
    if not crossfade_ok:
        concat_list = output_dir / "shots_concat.txt"
        with open(concat_list, "w", encoding="utf-8") as f:
            for sf in rendered_shots:
                f.write(f"file '{sf.resolve().as_posix()}'\n")
        try:
            subprocess.run([
                "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
                "-c", "copy", str(raw_vertical_video)
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        except Exception:
            pass
        if not raw_vertical_video.exists() or raw_vertical_video.stat().st_size < 10000:
            try:
                subprocess.run([
                    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
                    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-an", str(raw_vertical_video)
                ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
            except Exception:
                pass

    # 8. Banda Sonora & Foley Multicapa
    _log(log_callback, "🎧 [Shorts Pro]: Masterizando audio Foley broadcast (-14 LUFS)...", 82)
    master_audio = output_dir / "master_audio_track.mp3"
    build_short_soundtrack(shots_plan, voice_path, master_audio, total_dur=total_video_dur, topic_title=topic_title, video_id=output_dir.name, music_track_override=music_track_override)

    # 9. Título Cinemático de Apertura (0:00 - 3:60s) + Tarjeta Interactiva de Cierre CTA (últimos 3.8s)
    _log(log_callback, "🎨 [Shorts Pro]: Diseñando título de apertura y tarjeta interactiva de cierre (Suscríbete + Comenta)...", 90)
    title_raw = short_data.get(f"title_{lang}") or short_data.get("title_es") or topic_title
    kicker_txt = "MONOPOLIO CERO | CASO REAL" if lang == "es" else "MONOPOLY ZERO | CASE STUDY"
    title_overlay_png = output_dir / "title_card_overlay.png"
    cta_overlay_png = output_dir / "cta_closing_overlay.png"
    try:
        render_vertical_opening_title_overlay(
            title=title_raw,
            out_png=title_overlay_png,
            kicker=kicker_txt,
            lang=lang
        )
    except Exception as e_title:
        _log(log_callback, f"⚠️ [Shorts Pro]: Fallback en título de apertura ({e_title})")
        title_overlay_png = None

    try:
        render_vertical_closing_cta_overlay(out_png=cta_overlay_png, lang=lang)
    except Exception as e_cta:
        _log(log_callback, f"⚠️ [Shorts Pro]: Fallback en tarjeta CTA de cierre ({e_cta})")
        cta_overlay_png = None

    muxed_video = output_dir / "temp_muxed.mp4"
    cta_dur = 3.8
    cta_start = max(4.0, round(total_video_dur - cta_dur, 2))
    has_title = bool(title_overlay_png and title_overlay_png.exists() and title_overlay_png.stat().st_size > 1000)
    # Desactivado el overlay de despedida de 3.8s para garantizar Bucle Infinito (>100% retención sin caída final)
    has_cta = False

    if has_title and has_cta:
        cmd_mux = [
            "ffmpeg", "-y",
            "-i", str(raw_vertical_video),
            "-loop", "1", "-i", str(title_overlay_png),
            "-loop", "1", "-i", str(cta_overlay_png),
            "-i", str(master_audio),
            "-filter_complex",
            "[1:v]format=rgba,fade=t=in:st=0:d=0.25:alpha=1,fade=t=out:st=3.15:d=0.45:alpha=1[title_card];"
            f"[2:v]format=rgba,fade=t=in:st={cta_start:.2f}:d=0.35:alpha=1[cta_card];"
            f"[0:v][title_card]overlay=0:0:enable='between(t,0,3.65)'[v_titled];"
            f"[v_titled][cta_card]overlay=0:0:enable='between(t,{cta_start:.2f},{total_video_dur:.2f})',noise=alls=2:allf=t+u,eq=contrast=1.06:brightness=-0.01,tpad=stop_mode=clone:stop_duration=2.5[vout]",
            "-map", "[vout]", "-map", "3:a",
            "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "256k",
            "-t", f"{total_video_dur:.2f}",
            str(muxed_video)
        ]
    elif has_title:
        cmd_mux = [
            "ffmpeg", "-y",
            "-i", str(raw_vertical_video),
            "-loop", "1", "-i", str(title_overlay_png),
            "-i", str(master_audio),
            "-filter_complex",
            "[1:v]format=rgba,fade=t=in:st=0:d=0.25:alpha=1,fade=t=out:st=3.15:d=0.45:alpha=1[title_card];"
            "[0:v][title_card]overlay=0:0:enable='between(t,0,3.65)',noise=alls=2:allf=t+u,eq=contrast=1.06:brightness=-0.01,tpad=stop_mode=clone:stop_duration=2.5[vout]",
            "-map", "[vout]", "-map", "2:a",
            "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "256k",
            "-t", f"{total_video_dur:.2f}",
            str(muxed_video)
        ]
    else:
        cmd_mux = [
            "ffmpeg", "-y", "-i", str(raw_vertical_video), "-i", str(master_audio),
            "-vf", "noise=alls=2:allf=t+u,eq=contrast=1.06:brightness=-0.01,tpad=stop_mode=clone:stop_duration=2.5",
            "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "256k",
            "-t", f"{total_video_dur:.2f}",
            str(muxed_video)
        ]
    try:
        _res_mux = subprocess.run(cmd_mux, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace', timeout=120)
        if _res_mux.returncode != 0:
            print(f'[shorts-mux] FFmpeg multiplexado final fallo: {(_res_mux.stderr or "")[-200:]}')
    except Exception as _e_mux:
        print(f'[shorts-mux] FFmpeg multiplexado final timeout/error: {_e_mux}')

    # 10. Subtítulos Karaoke quemados en la Safe Zone
    subtitled_short_mp4 = output_dir / "temp_subtitled_short.mp4"
    final_short_mp4 = output_dir / "SHORT.mp4"
    burn_safe_zone_subtitles(muxed_video, ass_file, subtitled_short_mp4)

    # 11. Miniatura Vertical 9:16 Flagship (MINIATURA_SHORT.jpg) + Incrustación en t=0.0s para YouTube Studio PC
    _log(log_callback, f"🖼️ [Shorts Pro]: Generando miniatura vertical Flagship [{lang.upper()}] e incrustando frame de portada...", 95)
    thumb_path = output_dir / "MINIATURA_SHORT.jpg"
    t_texts = get_thumbnail_texts_for_short(short_data, topic_title, lang=lang)
    generate_pro_short_thumbnail(
        subtitled_short_mp4 if subtitled_short_mp4.exists() else muxed_video,
        thumb_path,
        badge_text=t_texts["badge"],
        hook_text=t_texts["hook"],
        hero_img=hero_image_for_thumb,
        topic_title=topic_title,
        left_pill=t_texts["left_pill"],
        right_pill=t_texts["right_pill"],
        short_data=short_data,
    )

    # Incrustar MINIATURA_SHORT.jpg en el primer fotograma (0.04s = 1 frame a 24fps) para YouTube Studio PC sin generar parpadeo visible en el feed
    source_for_final = subtitled_short_mp4 if (subtitled_short_mp4.exists() and subtitled_short_mp4.stat().st_size > 10000) else muxed_video
    if thumb_path.exists() and source_for_final.exists():
        cmd_embed_thumb = [
            "ffmpeg", "-y",
            "-i", str(source_for_final),
            "-loop", "1", "-t", "0.05", "-i", str(thumb_path),
            "-filter_complex",
            f"[1:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,format=yuv420p[thumb_v];"
            "[0:v][thumb_v]overlay=0:0:enable='between(t,0,0.04)'[vfinal]",
            "-map", "[vfinal]", "-map", "0:a",
            "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "copy",
            str(final_short_mp4)
        ]
        try:
            subprocess.run(cmd_embed_thumb, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        except Exception:
            pass
        if not final_short_mp4.exists() or final_short_mp4.stat().st_size < 10000:
            shutil.copy2(str(source_for_final), str(final_short_mp4))
    else:
        shutil.copy2(str(source_for_final), str(final_short_mp4))

    # 12. Exportar Kit Completo de Publicación YouTube
    _log(log_callback, f"📦 [Shorts Pro]: Generando ficha de publicación [{lang.upper()}]...", 98)
    export_youtube_shorts_kit(output_dir, short_data, topic_title, total_voice_dur, lang=lang)

    # Limpieza de temporales grandes
    temp_files = [raw_vertical_video, muxed_video, subtitled_short_mp4]
    concat_txt = output_dir / "shots_concat.txt"
    if concat_txt.exists():
        temp_files.append(concat_txt)
    for tmp in temp_files:
        try:
            if tmp and tmp.exists():
                tmp.unlink(missing_ok=True)
        except Exception:
            pass

    try:
        from modules.shorts_weekly_planner import register_completed_short
        register_completed_short({
            "title_es": short_data.get("title_es") or topic_title,
            "title_en": short_data.get("title_en") or topic_title,
            "entity": short_data.get("entity") or short_data.get("left_pill_es") or "",
            "category": short_data.get("category") or "Shorts",
            "slug": output_dir.name,
            "day": "Individual"
        })
    except Exception as _e_reg:
        print(f"[shorts-pro] WARN registrando en cerebro: {_e_reg}")

    try:
        from modules.config import AUTO_CLEANUP_WORK
        if AUTO_CLEANUP_WORK:
            from modules.cleanup import cleanup_short_intermediates
            freed_mb = cleanup_short_intermediates(output_dir, final_short_mp4)
            if freed_mb > 0:
                _log(log_callback, f"🧹 [Autolimpieza]: Liberados {freed_mb:.1f} MB de cortes temporales.", 99)
    except Exception:
        pass

    _log(log_callback, f"🎉 ¡YOUTUBE SHORT [{lang.upper()}] COMPLETADO AL 100%! Duración: {total_voice_dur:.1f}s | Carpeta: {output_dir.name}", 100)
    return final_short_mp4


def produce_dual_pro_shorts(topic_title: str, base_output_dir: Path = None, langs: list[str] = None, log_callback=print, force_voice: bool = False, style: str = "monopolio") -> dict[str, Path]:
    """Produce el Short profesional en AMBOS IDIOMAS (Español e Inglés) garantizando máxima coherencia y velocidad."""
    if langs is None:
        langs = ["es"]  # Exclusivo Español
    from datetime import datetime
    import unicodedata

    slug_topic = "".join(c for c in unicodedata.normalize("NFD", str(topic_title)) if unicodedata.category(c) != "Mn")
    slug_topic = re.sub(r'[^a-z0-9]+', '-', slug_topic.lower()).strip('-')[:35]
    today_s = datetime.now().strftime("%Y-%m-%d")
    folder_slug = f"{today_s}_short_{slug_topic or 'viral'}"

    results = {}
    shared_assets = None

    for idx, l in enumerate(langs):
        out_dir = ROOT / "LISTOS_PARA_SUBIR" / l.upper() / folder_slug
        _log(log_callback, f"🌐 [Shorts Pro Dual]: Produciendo versión [{l.upper()}] en '{out_dir.name}'...", 10 if idx == 0 else 55)
        path = produce_master_pro_short(
            topic_title=topic_title,
            output_dir=out_dir,
            lang=l,
            log_callback=log_callback,
            shared_assets_dir=shared_assets,
            force_voice=force_voice,
            style=style
        )
        results[l] = path
        if not shared_assets and (out_dir / "shots_916" / "assets").exists():
            shared_assets = out_dir / "shots_916" / "assets"

    _log(log_callback, "🎉 [Shorts Pro Dual]: ¡Versiones en Español e Inglés generadas exitosamente!", 100)
    return results


def generate_bridge_shorts_for_documentary(doc_folder: Path, count: int = 2, log_callback=print) -> list[Path]:
    """Puente Short -> Documental Largo: genera `count` Shorts verticales desde un documental terminado
    e inserta en sus fichas la instrucción exacta de vincular el documental como 'Video Relacionado'."""
    doc_folder = Path(doc_folder)
    if not doc_folder.exists():
        raise FileNotFoundError(f"Carpeta de documental no encontrada: {doc_folder}")

    doc_title = doc_folder.name
    doc_script = ""
    pkg_p = doc_folder / "PAQUETE_DOCUMENTAL.json"
    if pkg_p.exists():
        try:
            pdata = json.loads(pkg_p.read_text(encoding="utf-8", errors="ignore"))
            doc_title = (
                pdata.get("presentation", {}).get("title_proclamation_es")
                or pdata.get("title_es")
                or doc_title
            )
            doc_script = str(pdata.get("script_es") or "")[:2500]
        except Exception:
            pass
    ficha_p = doc_folder / "FICHA_YOUTUBE_COPIAR.txt"
    if ficha_p.exists():
        ftxt = ficha_p.read_text(encoding="utf-8", errors="ignore")
        m_op = re.search(r"Opci[óo]n A:\s*(.+)", ftxt)
        if m_op:
            doc_title = m_op.group(1).strip()

    angles = []
    try:
        from modules.script import generate_gemini_content, safe_json_loads
        prompt = (
            f"Del documental '{doc_title}' (resumen: {doc_script[:1200]}), propone EXACTAMENTE {count} ángulos "
            "distintos para YouTube Shorts (30-45s) que despierten curiosidad para ver el documental completo. "
            "Cada título debe ser una afirmación de choque (sin preguntas pasivas). "
            'Devuelve JSON: {"angles": ["Título Short 1", "Título Short 2"]}'
        )
        resp = generate_gemini_content(contents=prompt, json_mode=True, temperature=0.5, preferred_model="gemini-3.5-flash-lite", timeout=30.0)
        parsed = safe_json_loads(resp.text if hasattr(resp, "text") else str(resp))
        if isinstance(parsed, dict) and isinstance(parsed.get("angles"), list):
            angles = [str(a).strip() for a in parsed["angles"] if str(a).strip()][:count]
    except Exception as _e:
        _log(log_callback, f"⚠️ [Puente Short]: Usando ángulos fallback ({_e})")

    if not angles:
        angles = [
            f"{doc_title}: El Detalle Oculto que Nadie Vio",
            f"{doc_title}: La Cifra que Cambió la Historia",
        ][:count]

    created_folders = []
    for idx, angle_title in enumerate(angles, 1):
        _log(log_callback, f"🌉 [Puente Short {idx}/{len(angles)}]: Produciendo '{angle_title}'...")
        res = produce_dual_pro_shorts(topic_title=angle_title, langs=["es"], log_callback=log_callback)
        short_mp4 = res.get("es")
        if short_mp4:
            s_dir = Path(short_mp4).parent if Path(short_mp4).is_file() else Path(short_mp4)
            bridge_note = (
                f"\n================================================================================\n"
                f"🌉 PUENTE AL DOCUMENTAL LARGO (VIDEO RELACIONADO EN YOUTUBE STUDIO):\n"
                f"- Vincular en 'Video relacionado' al documental: {doc_title}\n"
                f"- Carpeta del documental: {doc_folder.name}\n"
                f"- CTA sugerido en comentario fijado: Mira el documental completo en el enlace de abajo 👆\n"
                f"================================================================================\n"
            )
            for fname in ("FICHA_YOUTUBE_COPIAR.txt", "SUBIR_A_YOUTUBE.md"):
                fp = s_dir / fname
                if fp.exists():
                    fp.write_text(fp.read_text(encoding="utf-8", errors="ignore") + bridge_note, encoding="utf-8")
            created_folders.append(s_dir)

    return created_folders
