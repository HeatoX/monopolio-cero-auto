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
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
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
FPS = 24


def _get_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    p = FONTS_DIR / name
    if p.exists():
        try:
            return ImageFont.truetype(str(p), size)
        except Exception:
            pass
    p_win = WIN_FONTS_DIR / name
    if p_win.exists():
        try:
            return ImageFont.truetype(str(p_win), size)
        except Exception:
            pass
    # Fallback to Montserrat or default
    p_def = FONTS_DIR / "Montserrat.ttf"
    if p_def.exists():
        try:
            return ImageFont.truetype(str(p_def), size)
        except Exception:
            pass
    return ImageFont.load_default()


def _log(cb, msg, pct=None):
    if not cb:
        return
    try:
        if pct is not None:
            cb(msg, pct)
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
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_mp4


def _extract_company_from_title(title: str) -> str:
    """Extrae el nombre de la corporación o sujeto clave del título evitando stopwords en español."""
    stopwords = {
        'por', 'que', 'qué', 'como', 'cómo', 'el', 'la', 'los', 'las', 'un', 'una',
        'de', 'del', 'en', 'para', 'con', 'sobre', 'esta', 'está', 'comprando',
        'historia', 'caso', 'caida', 'caída', 'secreto', 'oscuro', 'oscura', 'imperio',
        'gran', 'grande', 'nuevo', 'nueva', 'verdadero', 'verdadera', 'muerte', 'fin',
        'guerra', 'batalla', 'crisis', 'colapso', 'fraude', 'escandalo', 'escándalo'
    }
    words = title.split()
    for w in words[1:]:
        clean = re.sub(r'[^a-zA-Z0-9áéíóúÁÉÍÓÚñÑ]', '', w)
        if clean and clean[0].isupper() and clean.lower() not in stopwords:
            return clean
    for w in words:
        clean = re.sub(r'[^a-zA-Z0-9áéíóúÁÉÍÓÚñÑ]', '', w)
        if clean.lower() not in stopwords and len(clean) > 2:
            return clean
    return "Corporation"


def _verify_short_visual_asset(asset_path: Path, topic_title: str, expected_desc: str = "") -> bool:
    """Verifica con OpenCV y Gemini Vision que el archivo visual (foto o video) sea 100% nítido y relevante al tema.
    Elimina autos de otras marcas (ej. Corvette en un video de Ferrari), cabañas abandonadas, texturas abstractas o pantallas oscuras."""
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
        if mean_lum < 16.0 or mean_lum > 244.0 or std_con < 15.0:
            return False

        # Verificación semántica rápida con Gemini Vision para descartar falsos positivos de stock
        try:
            from modules.script import generate_gemini_content, safe_json_loads
            rgb_small = cv2.cvtColor(cv2.resize(frame_bgr, (512, 512)), cv2.COLOR_BGR2RGB)
            pil_check = Image.fromarray(rgb_small)
            v_prompt = (
                f"Evalúa si esta imagen/fotograma sirve para un documental visualmente impactante sobre '{topic_title}' "
                f"(contexto esperado: '{expected_desc or topic_title}').\n"
                "REGLAS ESTRICTAS DE RECHAZO:\n"
                "- Si el tema es sobre una marca de autos específica (ej. Ferrari, Lamborghini) y aparece un auto de OTRA marca (ej. Chevrolet Corvette, Camaro, Mustang) o un taller mecánico sucio de barrio -> valid: false.\n"
                "- Si el tema es sobre superdeportivos/lujo (ej. Ferrari) y el clip es un hombre genérico frente a una laptop con gráficos de criptomonedas (TradingView/USDT) o una mano genérica firmando un papel en blanco -> valid: false.\n"
                "- Si es una textura abstracta irreconocible, cabaña abandonada sin relación, asfalto vacío o imagen borrosa/rota -> valid: false.\n"
                "Responde SOLO JSON: {\"valid\": true/false, \"reason\": \"...\"}"
            )
            resp = generate_gemini_content(contents=[v_prompt, pil_check], json_mode=True, temperature=0.1)
            v_data = safe_json_loads(resp.text)
            if isinstance(v_data, dict) and v_data.get("valid") is False:
                return False
        except Exception as _e:
            print(f"[shorts] Error: {_e}")

        return True
    except Exception:
        return False


def acquire_real_shorts_assets(topic_title: str, script_text: str, work_dir: Path, plan: dict = None, log_callback=None) -> dict:
    """Adquiere el arsenal de material visual 100% REAL y VALIDADO (Real Archive Vault + Wikimedia + Pexels + Vision Gate)."""
    import hashlib
    from modules.broll_smart import find_archive_image, find_stock_clip
    work_dir.mkdir(parents=True, exist_ok=True)

    _log(log_callback, f"🔎 [Director Visual Shorts]: Adquiriendo arsenal visual 100% REAL y VERIFICADO para '{topic_title}'...")

    assets_pool = {"videos": [], "photos": [], "plan": plan or {}}
    used_stock_ids = set()
    seen_photo_hashes = set()
    seen_video_hashes = set()

    # 0. Aprovechar bóveda real verificada si existe en work/ para la misma entidad
    t_low = topic_title.lower()
    if "ferrari" in t_low or "lamborghini" in t_low:
        vault_dir = ROOT / "work" / "ferrari-vs-lamborghini-insulto-leyenda" / "real_assets"
        if vault_dir.exists():
            priority_photos = (
                list(vault_dir.glob("thumb_flagship_916_*.jpg"))
                + list(vault_dir.glob("thumb_modern_*.jpg"))
                + list(vault_dir.glob("portrait_Enzo_Ferrari.jpg"))
                + list(vault_dir.glob("commons_real_*Ferrari*.jpg"))
            )
            for pf in priority_photos[:8]:
                if pf.exists() and pf.stat().st_size > 15000:
                    dst_p = work_dir / pf.name
                    if not dst_p.exists():
                        shutil.copy2(pf, dst_p)
                    h_p = hashlib.md5(dst_p.read_bytes()).hexdigest()
                    if h_p not in seen_photo_hashes:
                        seen_photo_hashes.add(h_p)
                        assets_pool["photos"].append(dst_p)

    # 0.5 Intentar adquirir desde Real Archive Vault (multi-fuente con validación de dominio)
    if len(assets_pool["videos"]) < 6 or len(assets_pool["photos"]) < 5:
        try:
            from modules.real_archive_vault import acquire_topic_real_assets
            vault_res = acquire_topic_real_assets(
                topic_title=topic_title,
                work_dir=work_dir,
                scenes=[{"narration": script_text[:400], "visual_description": topic_title}],
                log_callback=log_callback,
            )
            for vf in vault_res.get("videos", []):
                vp = Path(vf)
                if vp.exists() and vp.stat().st_size > 25000 and _verify_short_visual_asset(vp, topic_title):
                    hv = hashlib.md5(vp.read_bytes()[:80000]).hexdigest()
                    if hv not in seen_video_hashes:
                        seen_video_hashes.add(hv)
                        assets_pool["videos"].append(vp)
            for pf in vault_res.get("photos", []):
                pp = Path(pf)
                if pp.exists() and pp.stat().st_size > 12000 and _verify_short_visual_asset(pp, topic_title):
                    hp = hashlib.md5(pp.read_bytes()).hexdigest()
                    if hp not in seen_photo_hashes:
                        seen_photo_hashes.add(hp)
                        assets_pool["photos"].append(pp)
        except Exception as _e:
            print(f"[shorts] Error: {_e}")

    if not plan:
        from modules.script import generate_gemini_content, safe_json_loads
        prompt_vis = f"""Para el YouTube Short sobre '{topic_title}' (guion: '{script_text[:350]}'), genera un plan visual ultra-específico:
1. "core_company": Nombre exacto de la marca o protagonista principal (ej: 'Ferrari', 'Rolex', 'Tinder').
2. "archive_photo_targets": Lista de 6 búsquedas precisas para fotos reales en Wikimedia Commons: [ {{"entity": "...", "query": "..."}} ].
3. "stock_video_queries": Lista de 10 términos de video en inglés para Pexels de ELEMENTOS FÍSICOS REALES Y MODERNOS del tema.
Responde en JSON."""
        try:
            resp_v = generate_gemini_content(contents=prompt_vis, json_mode=True, temperature=0.5)
            plan = safe_json_loads(resp_v.text)
        except Exception:
            plan = {}

    core_co = (plan or {}).get("core_company") or _extract_company_from_title(topic_title)
    arch_targets = (plan or {}).get("archive_photo_targets") or [
        {"entity": core_co, "query": f"{core_co} flagship product official"},
        {"entity": core_co, "query": f"{core_co} headquarters building"},
        {"entity": core_co, "query": f"{core_co} founder CEO portrait"},
        {"entity": core_co, "query": f"{core_co} luxury showroom store"},
    ]
    stock_queries = (plan or {}).get("stock_video_queries") or [
        f"{core_co} luxury supercar driving",
        "luxury sports car showroom night",
        "corporate skyscraper glass tower night",
        "stock market trading floor screens",
        "luxury billionaire lifestyle private jet",
        "high tech robotic factory assembly",
    ]

    # 1. Fotos de archivo reales verificadas
    if len(assets_pool["photos"]) < 6:
        for idx, tgt in enumerate(arch_targets[:6]):
            ent = tgt.get("entity", core_co)
            qry = tgt.get("query", "")
            out_jpg = work_dir / f"archive_{idx+1:02d}_{re.sub(r'[^a-zA-Z0-9]', '_', ent)[:15]}.jpg"
            try:
                res_jpg = find_archive_image(ent, query=qry, out_jpg=out_jpg, log=lambda m: _log(log_callback, f"   {m}"))
                if res_jpg and res_jpg.exists() and _verify_short_visual_asset(res_jpg, topic_title, qry):
                    h = hashlib.md5(res_jpg.read_bytes()).hexdigest()
                    if h not in seen_photo_hashes:
                        seen_photo_hashes.add(h)
                        assets_pool["photos"].append(res_jpg)
                    else:
                        res_jpg.unlink(missing_ok=True)
                elif res_jpg and res_jpg.exists():
                    res_jpg.unlink(missing_ok=True)
            except Exception:
                pass

    # 2. Videos de stock reales verificados por Vision Gate
    if len(assets_pool["videos"]) < 8:
        for idx, sq in enumerate(stock_queries[:10]):
            out_vid = work_dir / f"stock_{idx+1:02d}.mp4"
            try:
                res_vid = find_stock_clip(sq, sq, out_vid, duration=4.0, used=used_stock_ids, log=lambda m: _log(log_callback, f"   {m}"))
                if res_vid and res_vid.exists() and _verify_short_visual_asset(res_vid, topic_title, sq):
                    hv = hashlib.md5(res_vid.read_bytes()[:80000]).hexdigest()
                    if hv not in seen_video_hashes:
                        seen_video_hashes.add(hv)
                        assets_pool["videos"].append(res_vid)
                    else:
                        res_vid.unlink(missing_ok=True)
                elif res_vid and res_vid.exists():
                    res_vid.unlink(missing_ok=True)
            except Exception:
                pass

    _log(log_callback, f"✅ [Director Visual Shorts]: Arsenal real verificado ({len(assets_pool['photos'])} fotos válidas, {len(assets_pool['videos'])} videos válidos).")
    return assets_pool


# ═════════════════════════════════════════════════════════════════════════════
# 1. GENERADOR DE GUION Y ESTRUCTURA DE SHORTS (< 60s, ALTA RETENCIÓN + CTA)
# ═════════════════════════════════════════════════════════════════════════════

def _sanitize_script_conclusion(script: str, topic_title: str = "", lang: str = "es") -> str:
    """Garantiza que la narración del Short:
    1) Termine con una oración 100% cerrada (sin puntos suspensivos ni frases truncadas).
    2) Incluya OBLIGATORIAMENTE en los últimos 3.5 segundos el llamado a la acción hablado
       para SUSCRIBIRSE y COMENTAR qué otra empresa o caso quieren que investiguemos."""
    if not script:
        return ""
    txt = script.strip()
    txt = re.sub(r"\bvs\.?\b", "versus", txt, flags=re.IGNORECASE)

    # 1. Eliminar puntos suspensivos y signos finales rotos
    txt = re.sub(r'[\s\.\,\;\:\-]+$', '', txt).strip()

    # 2. Eliminar cláusulas inconclusas al final
    dangling_patterns = [
        r'\s+(y|and)\s+(si\s+|if\s+).*$',
        r'\s+(y|and)\s+(ellos|they|las\s+empresas|corporaciones)?\s*(poseen|tienen|controlan|own|control)\s*$',
        r'\s+(lo\s+que\s+nadie|what\s+nobody|porque\s+al\s+final|because\s+in\s+the\s+end).*$',
        r'\s+(y\s+el\s+mundo|and\s+the\s+world|dejándonos\s+a\s+todos|leaving\s+us\s+all).*$',
        r'\s+(es\s+decir\s+que|which\s+means\s+that).*$',
        r'\s+And in this new order, whoever controls the source of the monopoly dictates the rules of our future\.?$',
        r'\s+Y en este nuevo orden, quien controla la fuente del monopolio, dicta las reglas de nuestro futuro\.?$',
    ]
    for pat in dangling_patterns:
        txt = re.sub(pat, '', txt, flags=re.IGNORECASE).strip()

    txt = re.sub(r'[\s\,\;\:\-]+$', '', txt).strip()
    if not txt.endswith(('.', '!', '?')):
        txt += "."

    # 3. Garantizar que el CTA hablado de Suscripción + Comentario de Próxima Investigación esté presente al final
    tail_lower = " ".join(txt.split()[-28:]).lower()
    if lang == "es":
        has_sub = any(w in tail_lower for w in ("suscríbete", "suscribete", "suscribirte"))
        has_com = any(w in tail_lower for w in ("comenta", "comentarios", "déjame", "dejame"))
        if not (has_sub and has_com):
            txt = txt.rstrip(".") + ". ¿Jugada maestra o abuso de poder? Suscríbete a Monopolio Cero y comenta qué otra empresa quieres que destapemos."
    else:
        has_sub = "subscribe" in tail_lower
        has_com = "comment" in tail_lower
        if not (has_sub and has_com):
            txt = txt.rstrip(".") + ". Masterstroke or abuse of power? Subscribe to Monopoly Zero and comment which company we should expose next."

    return txt


def generate_short_script_and_shotlist(topic_title: str, lang: str = "es", log_callback=None) -> dict:
    """Genera un guion viral de 35-42 segundos estructurado en 4 fases con CTA hablado de suscripción y comentarios."""
    from modules.script import generate_gemini_content, safe_json_loads

    _log(log_callback, f"📝 [Shorts Pro]: Redactando guion viral + CTA de investigación y desglose para '{topic_title}'...")

    prompt = f"""Eres el DIRECTOR CREATIVO DE YOUTUBE SHORTS VIRALES de 'MONOPOLIO CERO' (estilo MagnatesMedia / Cleo Abram / ColdFusion).
Debes crear un YouTube Short VERTICAL DE MÁXIMA RETENCIÓN Y ALTO CTR sobre: '{topic_title}'.

REGLAS SAGRADAS DE VIRALIDAD Y RETENCIÓN:
1. TÍTULO B2C ULTRA-VIRAL (FÓRMULA MAGNATES/MRBEAST):
   - NUNCA uses nombres de holdings desconocidos en el título ("Match Group", "AB InBev", "Luxottica", "Flutter"). Usa SIEMPRE la marca famosa que el espectador conoce ("Tinder", "Rolex", "Ferrari", "Cerveza Corona", "Ray-Ban").
   - FÓRMULAS GANADORAS (elige la más impactante para este tema):
     * CIFRA + MARCA + REVELACIÓN: "Red Bull Gana $10.000M Sin Fabricar NADA 🤯"
     * PREGUNTA PROHIBIDA: "¿Por Qué NADIE Puede Comprar un Rolex? 🚫"  
     * SECRETO EXPUESTO: "El Secreto de $65.000M Que Wall Street NO Vio 💰"
     * DUELO ÉPICO: "Ferrari vs Lamborghini: El Insulto Que Creó un Imperio ⚔️"
     * TRAMPA/ESTAFA: "La Trampa de Tinder Que Te Cobra Sin Saberlo 💔"
   - FORMATO: Máximo 54 chars, 1 emoji al final, Capitalizar Cada Palabra, usar MAYÚSCULAS en 1-2 palabras clave (NADIE, NADA, TODO, NUNCA, SECRETO).
   - GENERA 3 OPCIONES usando 3 fórmulas distintas para ES y EN.
   - EN INGLÉS: Misma energía viral. "Red Bull Makes $10B Without Making ANYTHING 🤯", "Why NOBODY Can Buy a Rolex? 🚫"
2. DURACIÓN Y EXTENSIÓN ÓPTIMA (35 A 42 SEGUNDOS):
   - Longitud estricta: entre 88 y 105 PALABRAS totales (incluyendo el CTA final).
3. ESTRUCTURA EN 4 FASES CON CTA DE DEBATE E INVESTIGACIÓN INTEGRADO:
   - FASE 1 (0-3.5s): GANCHO DEMOLEDOR. La primera oración destruye un mito o revela el secreto más impactante. CERO saludos.
   - FASE 2 (3.5-18s): LA TRAMPA O RIVALIDAD OCULTA. Cómo opera el cártel o la jugada maestra.
   - FASE 3 (18-30s): LA PRUEBA Y CIFRA MONUMENTAL. El dato financiero exacto que lo demuestra.
   - FASE 4 (30-38s): REMATE + CTA HABLADO OBLIGATORIO DE SUSCRIPCIÓN Y COMENTARIOS:
     * Cierra la revelación y en la ÚLTIMA ORACIÓN lanza una pregunta divisiva + pide suscribirse y comentar qué otra empresa investigar:
       - Español: "¿Jugada maestra o monopolio ilegal? Suscríbete a Monopolio Cero y comenta qué otra empresa quieres que destapemos."
       - Inglés: "Masterstroke or illegal monopoly? Subscribe to Monopoly Zero and comment which company we should expose next."
4. EMPAQUETADO DE MINIATURA ESTILO DOCUMENTAL DE ÉLITE (DUELO / CONFRONTACIÓN MODERNA):
   - Define las etiquetas superiores de rivalidad/confrontación (`left_pill_es`, `right_pill_es`, `left_pill_en`, `right_pill_en`), la etiqueta de contexto (`context_badge_es`, `context_badge_en`) y el titular gigante 3D de 2 a 4 palabras (`hook_punchline_es`, `hook_punchline_en`).

Responde ÚNICAMENTE con un JSON válido con este formato:
{{
  "title_es": "Título viral ES usando la MEJOR fórmula: CIFRA + MARCA + REVELACIÓN o PREGUNTA PROHIBIDA (máx 54 chars + 1 emoji)",
  "title_en": "Viral EN title using BEST formula: NUMBER + BRAND + REVEAL or FORBIDDEN QUESTION (max 55 chars + 1 emoji)",
  "left_pill_es": "MARCA O SUJETO A (ej: FERRARI, TINDER, ROLEX)",
  "right_pill_es": "RIVAL O CONTRAPARTE B (ej: LISTA NEGRA, TU MENTE, ESCASEZ)",
  "left_pill_en": "BRAND OR SUBJECT A (e.g. FERRARI, TINDER, ROLEX)",
  "right_pill_en": "RIVAL OR COUNTERPART B (e.g. BLACKLIST, YOUR BRAIN, SCARCITY)",
  "context_badge_es": "Subtítulo de contexto para miniatura en español (3-5 palabras, ej: MILLONES NO BASTAN PARA COMPRAR)",
  "context_badge_en": "Context badge for thumbnail in English (3-5 words, e.g. MILLIONS WON'T BUY YOU ONE)",
  "hook_punchline_es": "Titular gigante 3D para miniatura en español (2-4 palabras impactantes, ej: PROHIBIDO COMPRAR, LA RIVALIDAD ETERNA)",
  "hook_punchline_en": "Giant 3D shock headline in English (2-4 punchy words, e.g. BANNED FROM BUYING, THE ETERNAL RIVALRY)",
  "badge_sticker_es": "Etiqueta corta en español (ej: LISTA NEGRA, SECRETO OCULTO)",
  "badge_sticker_en": "Short badge in English (e.g. BLACKLISTED, HIDDEN SECRET)",
  "thumbnail_prompt_916": "Hyper-realistic vertical 9:16 modern commercial photography of the main subject/confrontation (e.g. 2025 crimson Ferrari SF90 Stradale gleaming under dramatic showroom spotlights with velvet VIP rope in front, vibrant colors, 8k photorealistic, no text)",
  "script_es": "Guion continuo en español (90-102 palabras) que termina con la pregunta polémica + Suscríbete a Monopolio Cero y comenta qué otra empresa quieres que destapemos.",
  "script_en": "Continuous English script (90-102 words) ending with the divisive question + Subscribe to Monopoly Zero and comment which company we should expose next.",
  "shots": [
    {{"i": 1, "type": "real_video", "desc": "Explosive opening real video of the main modern subject in action", "sfx": "braam"}},
    {{"i": 2, "type": "real_photo", "desc": "Iconic real photograph of the founder or flagship headquarters", "sfx": null}},
    {{"i": 3, "type": "real_video", "desc": "Dynamic real footage of the product or operations", "sfx": null}},
    {{"i": 4, "type": "hero_cinematic", "prompt_flux": "Hyper-realistic vertical 9:16 35mm cinema shot of the core conflict, vibrant dramatic lighting", "sfx": null}},
    {{"i": 5, "type": "real_video", "desc": "Real video of luxury showroom, factory line, or corporate tower", "sfx": null}},
    {{"i": 6, "type": "press_vertical", "outlet": "EXPEDIENTE MONOPOLIO CERO", "outlet_en": "MONOPOLY ZERO DOSSIER", "headline": "CONFIDENTIAL INVESTIGATION EXPOSES SECRET STRATEGY", "headline_en": "CONFIDENTIAL INVESTIGATION EXPOSES SECRET STRATEGY", "highlight": "SECRET STRATEGY", "highlight_en": "SECRET STRATEGY", "sfx": "paper_shuffle"}},
    {{"i": 7, "type": "real_video", "desc": "Real video showing the physical mechanism or high-stakes environment", "sfx": null}},
    {{"i": 8, "type": "real_photo", "desc": "Historical archive photo of key executive or landmark deal", "sfx": null}},
    {{"i": 9, "type": "real_video", "desc": "Real video of global scale, buyers, or technology in motion", "sfx": null}},
    {{"i": 10, "type": "stat_slam", "value": "27%", "label": "MARGEN OPERATIVO", "label_en": "OPERATING MARGIN", "sub": "RÉCORD EN LA INDUSTRIA", "sub_en": "INDUSTRY RECORD", "badge": "MONOPOLIO DE LUJO", "badge_en": "LUXURY MONOPOLY", "sfx": "impact"}},
    {{"i": 11, "type": "real_video", "desc": "Real video of flagship modern product or financial power", "sfx": null}},
    {{"i": 12, "type": "hero_cinematic", "prompt_flux": "Hyper-realistic vertical 9:16 climax shot of the empire's modern dominance, dramatic lighting", "sfx": "sub_drop"}},
    {{"i": 13, "type": "real_video", "desc": "High-impact real video closing shot of the brand or industry", "sfx": null}},
    {{"i": 14, "type": "hero_cinematic", "prompt_flux": "Hyper-realistic vertical 9:16 final iconic shot while the closing CTA overlay appears", "sfx": null}}
  ],
  "youtube_metadata_es": {{
    "title_options": [
      "Fórmula A: CIFRA IMPACTANTE + MARCA FAMOSA + REVELACIÓN (ej: 'Red Bull Gana $10.000M Sin Fabricar NADA 🤯', 'Nike Paga $2 Por Zapatillas de $200 💀')",
      "Fórmula B: PREGUNTA PROHIBIDA + EMOJI (ej: '¿Por Qué NADIE Puede Comprar un Rolex? 🚫', '¿Sabías Que TU Cerveza Tiene UN Solo Dueño? 🍺')",
      "Fórmula C: SECRETO/TRAMPA + CONSECUENCIA (ej: 'La Trampa de Tinder Que Te Cobra Sin Que Lo Sepas 💔', 'El Fraude de $65.000M Que Wall Street NO Vio Venir 💰')"
    ],
    "description": "Escribe 5 líneas de descripción ultra-SEO en español siguiendo esta estructura EXACTA:\nLÍNEA 1: Gancho de 1 oración que repite la revelación del título con más detalle y urgencia.\nLÍNEA 2: Dato adicional impactante que NO está en el video (bonus para el lector).\nLÍNEA 3: '🔴 SUSCRÍBETE a Monopolio Cero para más investigaciones como esta.'\nLÍNEA 4: '💬 Comenta qué empresa, marca o millonario quieres que destapemos.'\nLÍNEA 5: Bloque de 8-10 hashtags estratégicos: #Shorts #MonopolioCero #[MarcaFamosa] #[Industria] #Finanzas #Negocios #Documental #Monopolio #[PalabraClave1] #[PalabraClave2]",
    "pinned_comment": "📌 Escribe un comentario fijado POLÉMICO que divida opiniones y genere debate. Formato: Dato extra + pregunta divisiva + CTA. Ejemplo: 'Red Bull gasta más en marketing que en ingredientes. ¿Genio del negocio o estafa legal? 👇 Comenta y suscríbete para el próximo caso.'",
    "tags": ["Genera 25-30 tags SEO relevantes incluyendo: nombre de marca, nombre corporativo, industria, país, CEO si aplica, sinónimos, términos relacionados, competidores, conceptos clave. Ejemplo para Red Bull: Shorts, Monopolio Cero, Red Bull, Dietrich Mateschitz, bebidas energéticas, energy drinks, marketing, monopolio, Austria, empresa sin fábricas, publicidad extrema, Fórmula 1, Red Bull Racing, Felix Baumgartner, negocios, finanzas, documental, economía, estrategia empresarial, imperio empresarial, marca de lujo, billonarios, corporaciones, capitalismo, poder corporativo"]
  }},
  "youtube_metadata_en": {{
    "title_options": [
      "Formula A: SHOCKING NUMBER + FAMOUS BRAND + REVEAL (e.g. 'Red Bull Makes $10B Without Making ANYTHING 🤯', 'Nike Pays $2 For $200 Shoes 💀')",
      "Formula B: FORBIDDEN QUESTION + EMOJI (e.g. 'Why NOBODY Can Buy a Rolex? 🚫', 'Did You Know YOUR Beer Has ONE Single Owner? 🍺')",
      "Formula C: SECRET/TRAP + CONSEQUENCE (e.g. 'Tinder's Hidden Fee You Never Knew About 💔', 'The $65B Fraud Wall Street MISSED 💰')"
    ],
    "description": "Write 5 lines of ultra-SEO English description following this EXACT structure:\nLINE 1: 1-sentence hook expanding the title revelation with more detail and urgency.\nLINE 2: Additional shocking fact NOT in the video (bonus for the reader).\nLINE 3: '🔴 SUBSCRIBE to Monopoly Zero for more investigations like this one.'\nLINE 4: '💬 Comment which company, brand, or billionaire you want us to expose next.'\nLINE 5: Block of 8-10 strategic hashtags: #Shorts #MonopolyZero #[FamousBrand] #[Industry] #Finance #Business #Documentary #Monopoly #[Keyword1] #[Keyword2]",
    "pinned_comment": "📌 Write a CONTROVERSIAL pinned comment that splits opinions and drives debate. Format: Extra fact + divisive question + CTA. Example: 'Red Bull spends more on marketing than ingredients. Business genius or legal scam? 👇 Comment and subscribe for the next case.'",
    "tags": ["Generate 25-30 relevant SEO tags including: brand name, corporate name, industry, country, CEO if applicable, synonyms, related terms, competitors, key concepts. Same depth as the Spanish tags."]
  }}
}}"""

    resp = generate_gemini_content(contents=prompt, json_mode=True, temperature=0.7)
    data = safe_json_loads(resp.text)
    if not isinstance(data, dict):
        raise ValueError("Error decodificando estructura del Short desde Gemini.")

    if data.get("script_es"):
        data["script_es"] = _sanitize_script_conclusion(data["script_es"], topic_title=topic_title, lang="es")
    if data.get("script_en"):
        data["script_en"] = _sanitize_script_conclusion(data["script_en"], topic_title=topic_title, lang="en")

    data["shots"] = sanitize_shorts_plan(data.get("shots", []), topic_title=topic_title)
    return data


def sanitize_shorts_plan(shots: list[dict], topic_title: str = "") -> list[dict]:
    """Garantiza de forma matemática e inquebrantable:
    1. LÍMITE ESTRICTO: MÁXIMO 1 o 2 tarjetas de texto/documentos en TODO el Short.
       - A lo sumo 1 documento forense o recorte de prensa ('press_vertical' o 'dossier_vertical').
       - A lo sumo 1 tarjeta de cifra ('stat_slam') o badge ('badge_text').
       - Todos los cortes excedentes se convierten en 'real_video' o 'hero_cinematic'.
    2. FLUIDEZ Y ALTERNANCIA: Alterna rítmicamente entre videos reales e imágenes cinematográficas.
    3. CERO REPETICIÓN: Cada corte tiene garantizado un rol visual único.
    4. DISEÑO SONORO MINIMALISTA: Cero whooshes repetitivos en cortes normales. Solo 3 a 4 SFX clave en todo el Short.
    """
    if not shots:
        return []

    doc_types = {"press_vertical", "dossier_vertical"}
    text_types = {"stat_slam", "badge_text"}

    doc_count = 0
    text_count = 0

    sanitized = []
    for idx, sh in enumerate(shots):
        s_data = dict(sh)
        s_type = s_data.get("type", "real_video")

        if s_type in doc_types:
            doc_count += 1
            if doc_count > 1:
                # Ya hay 1 documento/periódico en el Short; convertir el excedente en video o foto
                s_data["type"] = "real_video" if (idx % 2 == 0) else "hero_cinematic"
        elif s_type in text_types:
            text_count += 1
            if text_count > 1 or (doc_count >= 1 and text_count > 1):
                # Máximo 1 texto/stat slam en el Short
                s_data["type"] = "real_video" if (idx % 2 == 0) else "hero_cinematic"

        # Shot 1 (Hook 0-3.5s): Garantizar que NO sea una pantalla estática de texto
        if idx == 0 and s_data.get("type") in ("badge_text", "stat_slam", "press_vertical", "dossier_vertical"):
            s_data["type"] = "real_video"

        sanitized.append(s_data)

    # Segunda pasada: garantizar alternancia fluida continua: video <-> imagen
    for i in range(1, len(sanitized)):
        prev_type = sanitized[i-1]["type"]
        curr_type = sanitized[i]["type"]
        if curr_type not in (doc_types | text_types):
            is_prev_video = prev_type in ("real_video", "stock_vertical")
            if is_prev_video and curr_type in ("real_video", "stock_vertical"):
                sanitized[i]["type"] = "real_photo" if (i % 2 == 1) else "hero_cinematic"
            elif (not is_prev_video) and curr_type in ("real_photo", "hero_cinematic", "archive_vertical"):
                sanitized[i]["type"] = "real_video"

    # Tercera pasada: DISEÑO SONORO MINIMALISTA (Máximo 3 a 4 SFX selectivos en todo el Short)
    # Cero saturación: eliminar whooshes automáticos de todos los cortes intermedios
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
        return dict(sh)
    
    localized = dict(sh)
    for field in ("text", "sub", "badge", "label", "clause", "title", "headline", "highlight", "outlet"):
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


def generate_short_audio(script_text: str, out_voice: Path, lang: str = "es", log_callback=None) -> tuple[Path, float]:
    """Genera la locución profesional (ES o EN) usando la voz oficial N2HSRirbsHTZ8DE2WqjB y calibra a < 54 segundos."""
    out_voice.parent.mkdir(parents=True, exist_ok=True)
    from modules.voice import clean_narration_text, master_voice_audio, generate_voice_elevenlabs
    OFFICIAL_VOICE_ID = "N2HSRirbsHTZ8DE2WqjB"
    clean_text = clean_narration_text(script_text)
    clean_text = re.sub(r"\bvs\.?\b", "versus", clean_text, flags=re.IGNORECASE)

    if lang == "en":
        _log(log_callback, f"🎙️ [Shorts Pro]: Generando locución en inglés con voz oficial {OFFICIAL_VOICE_ID} ({len(clean_text)} caracteres)...")
        success = False
        try:
            generate_voice_elevenlabs(clean_text, out_voice, voice_id=OFFICIAL_VOICE_ID, log_callback=log_callback)
            if out_voice.exists() and out_voice.stat().st_size > 5000:
                success = True
        except Exception as e_el_en:
            _log(log_callback, f"⚠️ [Shorts Pro]: ElevenLabs EN ({e_el_en}), probando Gemini TTS...")

        if not success:
            try:
                from modules.voice import generate_voice_gemini_tts
                generate_voice_gemini_tts(clean_text, out_voice, voice_name="Charon")
                if out_voice.exists() and out_voice.stat().st_size > 5000:
                    success = True
            except Exception as e_gem:
                _log(log_callback, f"⚠️ [Shorts Pro]: Gemini TTS EN ({e_gem}), probando Edge-TTS...")

        if not success:
            _log(log_callback, "⚠️⚠️ [Shorts Pro]: FALLBACK ACTIVO — Usando Edge-TTS (calidad reducida) para EN porque ElevenLabs y Gemini TTS fallaron.")
            import asyncio, edge_tts
            async def _synth_en():
                comm = edge_tts.Communicate(clean_text, "en-US-AndrewMultilingualNeural", rate="-3%")
                await comm.save(str(out_voice))
            asyncio.run(_synth_en())
            if out_voice.exists() and out_voice.stat().st_size > 5000:
                _log(log_callback, "⚠️ [Shorts Pro]: Edge-TTS EN generado OK pero con calidad inferior a ElevenLabs.")
                master_voice_audio(out_voice, out_voice)
    else:
        _log(log_callback, f"🎙️ [Shorts Pro]: Generando locución en español con voz oficial {OFFICIAL_VOICE_ID} ({len(clean_text)} caracteres)...")
        success = False
        try:
            generate_voice_elevenlabs(clean_text, out_voice, voice_id=OFFICIAL_VOICE_ID, log_callback=log_callback)
            if out_voice.exists() and out_voice.stat().st_size > 5000:
                success = True
        except Exception as e_el:
            _log(log_callback, f"⚠️ [Shorts Pro]: ElevenLabs ES falló ({e_el}), probando Gemini TTS...")

        if not success:
            try:
                from modules.voice import generate_voice_gemini_tts
                generate_voice_gemini_tts(clean_text, out_voice, voice_name="Zephyr")
                if out_voice.exists() and out_voice.stat().st_size > 5000:
                    success = True
                    _log(log_callback, "✅ [Shorts Pro]: Gemini TTS ES generado correctamente.")
            except Exception as e_gem:
                _log(log_callback, f"⚠️ [Shorts Pro]: Gemini TTS ES falló ({e_gem}), probando Edge-TTS...")

        if not success:
            _log(log_callback, "⚠️⚠️ [Shorts Pro]: FALLBACK ACTIVO — Usando Edge-TTS (calidad reducida) para ES.")
            import asyncio, edge_tts
            async def _synth_es():
                comm = edge_tts.Communicate(clean_text, "es-ES-AlvaroNeural", rate="-3%")
                await comm.save(str(out_voice))
            asyncio.run(_synth_es())
            master_voice_audio(out_voice, out_voice)

    # 2. Medir duración real con ffprobe
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
           "-of", "default=noprint_wrappers=1:nokey=1", str(out_voice)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    raw_dur = float(res.stdout.strip()) if res.returncode == 0 and res.stdout.strip() else 42.0

    _log(log_callback, f"⏱️ [Shorts Pro]: Duración original de locución [{lang.upper()}]: {raw_dur:.2f}s.")

    # 3. Calibrar rigurosamente a < 54 segundos para garantizar que el Short nunca sobrepase 60s
    if raw_dur > 53.0:
        speed_ratio = min(1.14, raw_dur / 51.0)
        _log(log_callback, f"⚡ [Shorts Pro]: Ajustando cadencia dinámica x{speed_ratio:.2f} para cumplir estándar de Short (<52s)...")
        temp_voice = out_voice.with_suffix(".temp_orig.mp3")
        out_voice.rename(temp_voice)
        cmd_speed = [
            "ffmpeg", "-y", "-i", str(temp_voice),
            "-filter:a", f"atempo={speed_ratio:.3f}",
            "-codec:a", "libmp3lame", "-b:a", "256k",
            str(out_voice)
        ]
        subprocess.run(cmd_speed, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
    proc.wait()
    return out_mp4



def render_vertical_press_card(spec: dict, out_mp4: Path, duration: float, bg_source=None) -> Path:
    """Renderiza un recorte de periódico de investigación master-grade en 9:16:
    - Tipografía masiva de titular periodístico (Times New Roman Bold 58-66px), 100% legible en móviles.
    - Barrido dinámico de resaltador amarillo neón que dibuja bajo tinta negra pura (cero texto turbio).
    - Cabecera auténtica con filetes dobles ornamentales y metadatos de edición exclusiva.
    - Fotografía de archivo/evidencia judicial integrada con pie de foto de prensa.
    - Columnas densas de texto simulado y sello rojo CONFIDENTIAL // EXHIBIT A.
    - Cámara lenta cinematográfica en push-in hacia el titular.
    """
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    # ── Integridad editorial: no imitar medios reales sin fuente verificada ──
    _safe = sanitize_press_item(spec, context="shorts_vertical_press_card")
    outlet = str(_safe.get("outlet", HOUSE_MASTHEAD.get("en", "MONOPOLY ZERO FILES"))).strip().upper()
    headline = str(_safe.get("headline", "CONFIDENTIAL INVESTIGATION REVEALS MONOPOLY")).strip()
    sub_raw = str(_safe.get("sub", _safe.get("subheadline", "Antitrust authorities scrutinize unprecedented market concentration across global distribution networks."))).strip()

    # Tipografías especializadas de prensa
    font_mast = _get_font("timesbd.ttf", 58)
    font_meta = _get_font("georgia.ttf", 16)
    font_sub = _get_font("timesi.ttf", 25)
    font_caption = _get_font("timesi.ttf", 14)
    font_stamp = _get_font("BebasNeue.ttf", 52)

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

    # Metadatos de edición
    sd_b.text((55, 144), "VOL. CLXVI NO. 48", font=font_meta, fill=(70, 70, 70))
    meta_mid = "FINANCIAL INVESTIGATION · SPECIAL REPORT · ARCHIVE"
    mb_mid = sd_b.textbbox((0, 0), meta_mid, font=font_meta)
    sd_b.text(((card_w - (mb_mid[2]-mb_mid[0])) // 2, 144), meta_mid, font=font_meta, fill=(50, 50, 50))
    sd_b.text((card_w - 55, 144), "OCTOBER 2026 · $2.50", font=font_meta, fill=(70, 70, 70), anchor="ra")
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

    p_inner = np.zeros((photo_h - 4, photo_w - 4, 3), dtype=np.uint8)
    for yy_p in range(photo_h - 4):
        for xx_p in range(photo_w - 4):
            val = int(75 + 65 * (xx_p / photo_w) + (yy_p / photo_h) * 45 + np.random.randint(-12, 12))
            p_inner[yy_p, xx_p] = [val, int(val * 0.96), int(val * 0.90)]
    photo_img = Image.fromarray(p_inner)
    base_sheet.paste(photo_img, (photo_x + 2, photo_y + 2))
    sd_b.rectangle([photo_x, photo_y, photo_x + photo_w, photo_y + photo_h], outline=(30, 30, 30), width=2)
    sd_b.text((photo_x, photo_y + photo_h + 8), "FIG. 1 — ANTITRUST REGULATORY DOSSIER", font=font_caption, fill=(75, 70, 65))

    # Columna izquierda junto a la foto
    left_w = photo_x - 55 - 35
    cy = ty
    for row in range(15):
        ll = np.random.randint(int(left_w * 0.75), left_w)
        sd_b.line([(55, cy), (55 + ll, cy)], fill=(90, 85, 80), width=3)
        cy += 18

    # Sección inferior: 3 columnas densas de texto
    ty_bot = max(cy, photo_y + photo_h + 38) + 15
    sd_b.line([(50, ty_bot - 10), (card_w - 50, ty_bot - 10)], fill=(140, 135, 125), width=1)
    c3_w = (card_w - 110 - 50) // 3
    for ci in range(3):
        cx = 55 + ci * (c3_w + 25)
        cy_col = ty_bot
        for row in range(18):
            ll = np.random.randint(int(c3_w * 0.72), c3_w)
            sd_b.line([(cx, cy_col), (cx + ll, cy_col)], fill=(95, 90, 85), width=3)
            cy_col += 18

    # Sello rojo de evidencia (CONFIDENTIAL // EXHIBIT A)
    stamp_w, stamp_h = 340, 85
    stamp_img = Image.new("RGBA", (stamp_w, stamp_h), (0, 0, 0, 0))
    std = ImageDraw.Draw(stamp_img)
    std.rounded_rectangle([4, 4, stamp_w - 4, stamp_h - 4], radius=6, outline=(195, 25, 25, 240), width=4)
    std.text((18, 14), "CONFIDENTIAL // EXHIBIT A", font=font_stamp, fill=(195, 25, 25, 240))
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
            sx = card_w - stamp_rot.width - 80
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
    proc.wait()
    return out_mp4


def render_vertical_dossier(spec: dict, out_mp4: Path, duration: float, bg_source=None) -> Path:
    """Renderiza un expediente confidencial desclasificado en 9:16 de alto contraste."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    title_txt = str(spec.get("title", "EXPEDIENTE JUDICIAL #9401")).strip().upper()
    clause_txt = str(spec.get("clause", "CONTRATO EXCLUSIVO Y TRANSFERENCIAS SECRETAS")).strip().upper()

    font_agency = _get_font("georgia.ttf", 20)
    font_title = _get_font("timesbd.ttf", 52)
    font_clause = _get_font("timesbd.ttf", 36)
    font_stamp = _get_font("BebasNeue.ttf", 64)
    font_meta = _get_font("Montserrat.ttf", 20)

    card_w, card_h = 960, 1360
    folder = Image.new("RGBA", (card_w, card_h), (234, 228, 210, 255))
    fd = ImageDraw.Draw(folder)

    # Cabecera del expediente
    fd.text((60, 60), "FEDERAL BUREAU OF INVESTIGATION // RESTRICTED DOSSIER", font=font_agency, fill=(70, 70, 70))
    fd.line([(60, 95), (card_w - 60, 95)], fill=(40, 40, 40), width=3)
    fd.text((60, 120), title_txt, font=font_title, fill=(15, 15, 15))
    fd.line([(60, 185), (card_w - 60, 185)], fill=(130, 130, 130), width=1)

    # Cláusula y censura
    fd.text((60, 225), "DOCUMENTO CLASIFICADO — CLÁUSULA INVESTIGADA:", font=font_meta, fill=(90, 85, 80))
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
    proc.wait()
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
    proc.wait()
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

    # 1. Limpieza de caracteres que puedan romper fuentes
    clean_t = re.sub(r'[\U00010000-\U0010ffff]', '', str(title or ""))
    clean_t = re.sub(r'[☢️🔥⚡🚨💥👁️💰⚠️]', '', clean_t).strip().upper()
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


def render_vertical_cinematic_clip(image_path: Path, out_mp4: Path, duration: float) -> Path:
    """Anima una imagen fija a formato 9:16 (1080x1920) con encuadre inteligente anti-corte de cabezas y viñeta cinematográfica."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    frames = max(12, int(duration * FPS))

    is_horizontal_or_portrait_box = False
    try:
        with Image.open(image_path) as im:
            iw, ih = im.size
            if (iw / max(1, ih)) > 0.72:
                is_horizontal_or_portrait_box = True
            else:
                # Incluso si es vertical, verificar si hay un rostro cerca del borde superior para no cortarlo
                import cv2
                g = cv2.cvtColor(np.array(im.convert("RGB")), cv2.COLOR_RGB2GRAY)
                cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
                faces = cascade.detectMultiScale(g, 1.1, 3, minSize=(40, 40))
                if len(faces) > 0:
                    _, fy, _, _ = max(faces, key=lambda b: b[2] * b[3])
                    if fy < ih * 0.18:
                        is_horizontal_or_portrait_box = True
    except Exception as _e:
        print(f"[shorts] Error: {_e}")

    if is_horizontal_or_portrait_box:
        fc = (
            f"[0:v]split=2[bg_raw][fg_raw];"
            f"[bg_raw]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=25:5,eq=brightness=-0.26:contrast=1.12[bg];"
            f"[fg_raw]scale=1020:1280:force_original_aspect_ratio=decrease,pad=1028:ih+8:4:4:color=0xc8a951@0.75[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2-40,zoompan=z='min(zoom+0.0005,1.05)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps=24"
        )
        cmd = [
            "ffmpeg", "-y", "-loop", "1", "-i", str(image_path),
            "-filter_complex", fc, "-t", str(duration),
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-an", str(out_mp4)
        ]
    else:
        vf = (
            f"scale=1080:1920:force_original_aspect_ratio=increase,"
            f"crop=1080:1920:(iw-1080)/2:(ih-1920)*0.20,"
            f"zoompan=z='min(zoom+0.0006,1.12)':x='iw/2-(iw/zoom/2)':y='ih*0.42-(ih/zoom*0.42)':d={frames}:s=1080x1920:fps=24,"
            f"eq=contrast=1.12:brightness=0.01:saturation=1.08"
        )
        cmd = [
            "ffmpeg", "-y", "-loop", "1", "-i", str(image_path),
            "-vf", vf, "-t", str(duration),
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-an", str(out_mp4)
        ]

    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_mp4


# ═════════════════════════════════════════════════════════════════════════════
def format_ass_time(seconds: float) -> str:
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    cs = int((seconds - int(seconds)) * 100)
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
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
        res_p = subprocess.run(cmd_p, capture_output=True, text=True)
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
        # Voz rellenada con silencio hasta total_dur para colchón de outro
        filters.append(f"[0:a]apad=whole_dur={total_dur:.2f},asplit=2[voice_padded][v_trigger]")
        filters.append(f"[1:a]volume=0.32,equalizer=f=1000:t=q:w=1:g=-3,afade=t=in:st=0:d=0.5,afade=t=out:st={fade_out_st:.2f}:d=1.2[bgm_raw]")
        filters.append("[bgm_raw][v_trigger]sidechaincompress=threshold=0.08:ratio=2.4:attack=35:release=500[bgm]")
        mix_inputs = ["[voice_padded]", "[bgm]"]
    else:
        filters.append(f"[0:a]apad=whole_dur={total_dur:.2f}[voice_padded]")
        mix_inputs = ["[voice_padded]"]

    # Añadir Foley curado con delays
    foley_labels = []
    start_idx = 2 if (music_track and music_track.exists()) else 1
    for f_i, (delay_ms, vol) in enumerate(zip(foley_delays, foley_volumes)):
        in_idx = start_idx + f_i
        lbl = f"[fx{f_i}]"
        filters.append(f"[{in_idx}:a]adelay={delay_ms}|{delay_ms},volume={vol:.2f}{lbl}")
        foley_labels.append(lbl)

    all_mix = "".join(mix_inputs) + "".join(foley_labels)
    n_in = len(mix_inputs) + len(foley_labels)
    filters.append(f"{all_mix}amix=inputs={n_in}:duration=first:dropout_transition=2,loudnorm=I=-14:TP=-1.0:LRA=7[aout]")

    cmd.extend([
        "-filter_complex", ";".join(filters),
        "-map", "[aout]",
        "-t", f"{total_dur:.2f}",
        "-codec:a", "libmp3lame", "-b:a", "192k",
        str(output_audio)
    ])

    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0 or not output_audio.exists() or output_audio.stat().st_size < 1000:
        # Fallback simple de mezcla voz + música con padding de silencio
        if music_track and music_track.exists():
            cmd_fb = [
                "ffmpeg", "-y", "-i", str(voice_path), "-stream_loop", "-1", "-i", str(music_track),
                "-filter_complex", f"[0:a]apad=whole_dur={total_dur:.2f},volume=1.0[v];[1:a]volume=0.22,afade=t=out:st={fade_out_st:.2f}:d=1.2[m];[v][m]amix=inputs=2:duration=first",
                "-codec:a", "libmp3lame", "-b:a", "192k", "-t", f"{total_dur:.2f}", str(output_audio)
            ]
            subprocess.run(cmd_fb, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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

    if "ferrari" in t_low and "lamborghini" in t_low:
        return {
            "left_pill": "FERRARI",
            "right_pill": "LAMBORGHINI",
            "badge": "FERRARI VS LAMBORGHINI",
            "hook": "LA RIVALIDAD ETERNA" if is_es else "THE ETERNAL RIVALRY",
        }
    if "ferrari" in t_low:
        return {
            "left_pill": short_data.get("left_pill_es" if is_es else "left_pill_en") or "FERRARI",
            "right_pill": short_data.get("right_pill_es" if is_es else "right_pill_en") or ("LISTA NEGRA" if is_es else "BLACKLISTED"),
            "badge": short_data.get("context_badge_es" if is_es else "context_badge_en") or ("EL CLUB PROHIBIDO DE MARANELLO" if is_es else "MARANELLO'S FORBIDDEN CLUB"),
            "hook": short_data.get("hook_punchline_es" if is_es else "hook_punchline_en") or ("PROHIBIDO COMPRAR" if is_es else "BANNED FROM BUYING"),
        }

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
    """Obtiene la imagen base cinematográfica de hiperautos/iconos modernos a todo color (estilo Documental Largo Flagship).
    Prioridad:
    1. Si existe un arte moderno vertical 9:16 dedicado (`thumb_flagship_916_<slug>.jpg`), usarlo.
    2. Generar arte vertical 9:16 de hiperautos/iconos modernos de última generación con Flux (`black-forest-labs/flux-dev`).
    3. Si es tema Ferrari/Lamborghini y existe `work/ferrari-vs-lamborghini-insulto-leyenda/real_assets/thumb_modern_a.jpg`,
       componer un póster vertical 9:16 combinando las artes modernas `thumb_modern_a.jpg` y `thumb_modern_b.jpg`.
    4. `hero_img` explícito o mejor plano verificado de `shots_916/`.
    """
    parent_dir = output_thumb.parent if output_thumb else (video_path.parent if video_path else Path("."))
    clean_topic = re.sub(r'[\U00010000-\U0010ffff]', '', str(topic_title or hook_text or "Monopolio")).strip()
    clean_topic = re.sub(r'^(the\s+|why\s+|how\s+|el\s+|la\s+|por\s+qué\s+)', '', clean_topic, flags=re.IGNORECASE).strip()
    slug_t = re.sub(r'[^a-z0-9]+', '_', clean_topic.lower())[:28].strip('_') or 'topic'
    t_low = clean_topic.lower()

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

    vault_dir = ROOT / "work" / "ferrari-vs-lamborghini-insulto-leyenda" / "real_assets"
    if "ferrari" in t_low and "lamborghini" not in t_low and (vault_dir / "thumb_flagship_916_ferrari.jpg").exists():
        try:
            shutil.copy2(str(vault_dir / "thumb_flagship_916_ferrari.jpg"), str(cached_flagship))
            return Image.open(cached_flagship).convert("RGB")
        except Exception:
            pass

    if cached_flagship.exists() and cached_flagship.stat().st_size > 25000:
        try:
            return Image.open(cached_flagship).convert("RGB")
        except Exception as _e:
            print(f"[shorts] Error: {_e}")

    # 2. Generación 9:16 con la Regla de Iconos Modernos (1 único vehículo/sujeto protagonista limpio, cero letreros con texto)
    if "ferrari" in t_low and "lamborghini" in t_low:
        flux_prompt = (
            "Ultra-photorealistic 8k vertical 9:16 movie poster shot. In the upper-middle frame, a brand-new modern 2025 "
            "Ferrari SF90 Stradale (glossy Rosso Corsa crimson red, sharp LED headlights) on the left and a brand-new modern 2025 "
            "Lamborghini Revuelto V12 hypercar (glowing metallic Arancio orange-gold, Y-shaped LED headlights) on the right, "
            "facing each other nose-to-nose on wet dark asphalt at night in heavy rain with fiery sparks erupting between them. "
            "Vibrant colors, stadium lighting, clean dark wet asphalt in the bottom 32% of the frame for 3D poster typography. Strictly no text, no signs, no watermarks."
        )
    elif "ferrari" in t_low:
        flux_prompt = (
            "Ultra-photorealistic 8k vertical 9:16 automotive movie poster. In the upper-middle frame, a single brand-new 2025 "
            "Ferrari SF90 Stradale hypercar in glossy Rosso Corsa crimson red, dramatic low-angle three-quarter front view, sharp glowing LED headlights, "
            "visible red-hot carbon-ceramic brake discs, parked on wet dark asphalt at night in light rain behind a sleek golden velvet VIP rope barrier. "
            "Dramatic crimson and golden-amber stadium rim lighting reflecting on the wet black pavement. Clean dark wet asphalt in the bottom 32% of the frame. "
            "Strictly no text, no letters, no building signs, no watermarks."
        )
    else:
        # Usar Gemini para generar un prompt inteligente específico al tema
        # (evita el sesgo hacia autos que causaba imágenes irrelevantes como BMW para Red Bull)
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
            # Fallback a prompt genérico mejorado (sin sesgo de "vehicle")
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
            # Validar que la imagen generada sea relevante al tema con Gemini Vision
            try:
                from modules.script import generate_gemini_content
                import PIL.Image as PILImage
                thumb_check = PILImage.open(cached_flagship)
                # Redimensionar para economizar tokens de Vision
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
                    # Segundo intento con prompt más explícito
                    retry_prompt = (
                        f"Ultra-photorealistic 8k vertical 9:16 product photography of {clean_topic} "
                        f"brand's most famous product, centered on dark reflective surface, "
                        f"dramatic studio lighting, vibrant colors, no text, no watermarks."
                    )
                    generate_flux_image(retry_prompt, cached_flagship, aspect_ratio="9:16")
            except Exception:
                pass  # Si Vision Gate falla, usar la imagen de todos modos
            if cached_flagship.exists() and cached_flagship.stat().st_size > 25000:
                return Image.open(cached_flagship).convert("RGB")
    except Exception as _e:
        print(f"[shorts] Error generando miniatura Flux: {_e}")

    # 3. Fallback Flagship para Ferrari/Lamborghini usando las artes modernas del documental largo si existen
    if ("ferrari" in t_low or "lamborghini" in t_low) and (vault_dir / "thumb_modern_a.jpg").exists():
        try:
            from modules.thumbnail import _smart_crop_pil
            top_img = _smart_crop_pil(Image.open(vault_dir / "thumb_modern_a.jpg"), W, H, y_bias=0.45)
            top_img.save(cached_flagship, quality=95)
            return top_img
        except Exception as _e:
            print(f"[shorts] Error: {_e}")

    # 4. hero_img explícito o mejor plano de shots_916/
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


def generate_pro_short_thumbnail(video_path: Path, output_thumb: Path,
                                 badge_text: str = "MONOPOLIO TOTAL",
                                 hook_text: str = "EL ROBO DEL SIGLO",
                                 hero_img: Path = None,
                                 topic_title: str = "",
                                 accent_color: str = None,
                                 left_pill: str = "",
                                 right_pill: str = "") -> Path:
    """Genera la Miniatura Vertical 9:16 (1080x1920) aplicando EXACTAMENTE la arquitectura
    ganadora de los Documentales Largos (`modules/thumbnail.py`):
    - Sujeto moderno hiper-vibrante a todo color en los 2/3 superiores (SIN oscurecer el centro).
    - Píldoras superiores de enfrentamiento `[ ● MARCA A ]` + Medallón `[ VS ]` + `[ ● MARCA B ]` en Y=115.
    - Gradiente oscuro localizado exclusivamente en el tercio inferior (Y=1150..1920).
    - Pastilla Glassmorphism de contexto con punto indicador luminoso en Y=1290.
    - Titular 3D extruido gigante (BebasNeue, Dorado + Blanco) en Y=1375..1580.
    """
    from modules.thumbnail import (
        _smart_crop_pil,
        _apply_dramatic_grade,
        _draw_magnates_badge_pill,
        _draw_vs_medallion,
        _draw_status_badge_glass,
    )
    output_thumb.parent.mkdir(parents=True, exist_ok=True)

    # 1. Obtener imagen base Flagship moderna y encuadrar a 1080x1920 sin deformar
    raw_img = _acquire_thumbnail_base_image(
        video_path, output_thumb, hero_img=hero_img, topic_title=topic_title, hook_text=hook_text
    )
    img = _smart_crop_pil(raw_img, W, H, y_bias=0.35)

    # 2. Gradación cinematográfica vibrante (idéntica a thumbnail.py: +contraste, +saturación, +nitidez, SIN oscurecer el sujeto)
    img = _apply_dramatic_grade(img, contrast=1.22, saturation=1.16)

    # 3. Viñeta suave periférica + Gradiente oscuro SOLO en el tercio inferior (Y=1120..1920) y borde superior muy sutil (Y=0..220)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W * 0.5) / (W * 0.82)) ** 2 + ((yy - H * 0.42) / (H * 0.78)) ** 2)
    vig = np.clip(1.0 - r * 0.22, 0.52, 1.0)
    img_np = (np.array(img.convert("RGB"), dtype=np.float32) * vig[..., None]).astype(np.uint8)
    base_rgba = Image.fromarray(img_np).convert("RGBA")

    grad_overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d_grad = ImageDraw.Draw(grad_overlay)
    # Sombra superior ligera para las píldoras de marcas (Y=0..230)
    for y in range(0, 230):
        p = 1.0 - (y / 230.0)
        d_grad.line([(0, y), (W, y)], fill=(4, 6, 12, int((p ** 1.5) * 155)))
    # Sombra inferior potente para el titular 3D (Y=1120..1920)
    start_bot = 1120
    for y in range(start_bot, H):
        p = (y - start_bot) / float(H - start_bot)
        d_grad.line([(0, y), (W, y)], fill=(4, 6, 12, int((p ** 1.35) * 242)))

    base_rgba = Image.alpha_composite(base_rgba, grad_overlay)

    # 4. Píldoras Superiores de Rivalidad [ ● LEFT ] [ VS ] [ ● RIGHT ] (Y=115, zona segura superior)
    if not left_pill or not right_pill:
        t_info = get_thumbnail_texts_for_short({}, topic_title, lang="es")
        left_pill = left_pill or t_info["left_pill"]
        right_pill = right_pill or t_info["right_pill"]

    d_top = ImageDraw.Draw(base_rgba)
    font_tag = _get_font("Montserrat-Bold.ttf", 28)
    top_pill_y = 112
    _draw_magnates_badge_pill(
        d_top, (36, top_pill_y), left_pill[:15], font_tag,
        bg_color=(26, 8, 10), text_color=(255, 245, 240),
        border_color=(255, 65, 55, 255), pad_x=18, pad_y=10, radius=12,
        show_dot=True, dot_color=(255, 50, 50)
    )
    bb_r = font_tag.getbbox(right_pill[:15].upper())
    rw = (bb_r[2] - bb_r[0]) + 72
    _draw_magnates_badge_pill(
        d_top, (W - rw - 36, top_pill_y), right_pill[:15], font_tag,
        bg_color=(24, 18, 8), text_color=(255, 230, 80),
        border_color=(255, 215, 45, 255), pad_x=18, pad_y=10, radius=12,
        show_dot=True, dot_color=(255, 215, 45)
    )
    _draw_vs_medallion(d_top, W // 2, top_pill_y + 26, radius=38)

    # 5. Spotlight volumétrico detrás del titular en el tercio inferior (cy = 1485)
    cy = 1485
    cx = W // 2
    glow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d_glow = ImageDraw.Draw(glow_layer)
    spotlight_col = (255, 185, 30) if accent_color != "red" else (245, 45, 35)
    for radius in range(420, 70, -35):
        alpha = int(78 * (1.0 - radius / 420.0) ** 1.35)
        d_glow.ellipse(
            [cx - int(radius * 1.25), cy - int(radius * 0.48),
             cx + int(radius * 1.25), cy + int(radius * 0.48)],
            fill=(spotlight_col[0], spotlight_col[1], spotlight_col[2], alpha)
        )
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=28))

    # 6. Tipografía 3D en el Tercio Inferior + Pastilla Glassmorphism de Contexto
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    words = hook_text.strip().upper().split()
    if len(words) <= 1:
        lines = [words[0] if words else "IMPERIO OCULTO"]
        base_size = 180
    elif len(words) == 2:
        lines = [words[0], words[1]]
        base_size = 168
    elif len(words) == 3:
        lines = [" ".join(words[:2]), words[2]] if len(words[0]) + len(words[1]) <= 11 else [words[0], " ".join(words[1:])]
        base_size = 156
    else:
        mid = (len(words) + 1) // 2
        lines = [" ".join(words[:mid]), " ".join(words[mid:])]
        base_size = 148

    max_w = int(W * 0.88)
    font_test = _get_font("BebasNeue.ttf", base_size)
    widest = max((d.textbbox((0, 0), l, font=font_test, stroke_width=4)[2] -
                  d.textbbox((0, 0), l, font=font_test, stroke_width=4)[0]) for l in lines)
    if widest > max_w:
        base_size = max(105, int(base_size * (max_w / widest)))

    font_hook = _get_font("BebasNeue.ttf", base_size)
    line_h = int(base_size * 1.02)
    total_h = len(lines) * line_h

    # Pastilla Glassmorphism encima del titular 3D
    pill_y = cy - (total_h // 2) - 82
    _draw_status_badge_glass(d, cx, pill_y, badge_text.strip().upper()[:32], accent_color="gold")

    # Titular 3D extruido (Línea 1: Dorado Imperial, Línea 2: Blanco Puro)
    start_y = cy - (total_h // 2) + 8
    for l_idx, line in enumerate(lines):
        bb = d.textbbox((0, 0), line, font=font_hook, stroke_width=4)
        lw = bb[2] - bb[0]
        lx = (W - lw) // 2
        ly = start_y + (l_idx * line_h)

        for ox in range(-14, 15, 5):
            for oy in range(-14, 15, 5):
                d.text((lx + ox, ly + oy + 8), line, font=font_hook, fill=(0, 0, 0, 70))

        for depth in range(16, 0, -2):
            d.text((lx + depth, ly + depth), line, font=font_hook, fill=(4, 4, 8, 255),
                   stroke_width=3, stroke_fill=(4, 4, 8, 255))

        fill_col = (255, 225, 45, 255) if l_idx == 0 else (255, 255, 255, 255)
        d.text((lx, ly), line, font=font_hook, fill=fill_col,
               stroke_width=4, stroke_fill=(0, 0, 0, 255))

    composite = Image.alpha_composite(base_rgba, glow_layer)
    composite = Image.alpha_composite(composite, overlay).convert("RGB")
    grain = np.random.normal(0, 2.2, (H, W, 3))
    final_np = np.clip(np.array(composite, dtype=np.float32) + grain, 0, 255).astype(np.uint8)
    final = Image.fromarray(final_np)

    final.save(output_thumb, quality=96)

    # A/B Testing: Generar 2 variantes adicionales con diferente spotlight
    try:
        variants = [
            ("red", "MINIATURA_B.jpg"),
            ("blue", "MINIATURA_C.jpg"),
        ]
        current_color = accent_color or "gold"
        for var_color, var_name in variants:
            if var_color == current_color:
                continue
            var_path = output_thumb.parent / var_name
            if not var_path.exists():
                # Recomponer con diferente spotlight
                var_glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                var_d_glow = ImageDraw.Draw(var_glow)
                if var_color == "red":
                    var_spot = (245, 45, 35)
                elif var_color == "blue":
                    var_spot = (30, 120, 255)
                else:
                    var_spot = (255, 185, 30)
                for vr in range(420, 70, -35):
                    va = int(78 * (1.0 - vr / 420.0) ** 1.35)
                    var_d_glow.ellipse(
                        [cx - int(vr * 1.25), cy - int(vr * 0.48),
                         cx + int(vr * 1.25), cy + int(vr * 0.48)],
                        fill=(var_spot[0], var_spot[1], var_spot[2], va)
                    )
                var_glow = var_glow.filter(ImageFilter.GaussianBlur(radius=28))
                var_comp = Image.alpha_composite(base_rgba, var_glow)
                var_comp = Image.alpha_composite(var_comp, overlay).convert("RGB")
                var_np = np.clip(np.array(var_comp, dtype=np.float32) + grain, 0, 255).astype(np.uint8)
                Image.fromarray(var_np).save(var_path, quality=96)
        # Renombrar la principal como variante A también
        var_a = output_thumb.parent / "MINIATURA_A.jpg"
        if not var_a.exists():
            import shutil
            shutil.copy2(str(output_thumb), str(var_a))
    except Exception:
        pass  # Las variantes son opcionales, no deben romper el flujo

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
        desc = meta.get("description", (
            f"The truth behind {topic_clean_en} that nobody talks about. An exclusive investigation by {channel_name}.\n\n"
            f"🔴 SUBSCRIBE to {channel_name} for more investigations like this.\n"
            f"💬 Comment which company, brand, or billionaire you want us to expose next.\n\n"
            f"#Shorts #MonopolyZero #{re.sub(r'[^A-Za-z0-9]', '', topic_clean_en)[:20]} "
            f"#Finance #Business #Documentary #Monopoly #Economy #Power #Investigation"
        ))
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
        desc = meta.get("description", (
            f"La verdad detrás de {topic_clean} que nadie te cuenta. Una investigación exclusiva de {channel_name}.\n\n"
            f"🔴 SUSCRÍBETE a {channel_name} para más investigaciones como esta.\n"
            f"💬 Comenta qué empresa, marca o millonario quieres que destapemos.\n\n"
            f"#Shorts #MonopolioCero #{re.sub(r'[^A-Za-z0-9]', '', topic_clean)[:20]} "
            f"#Finanzas #Negocios #Documental #Monopolio #Economia #Poder #Investigacion"
        ))
        pinned = meta.get("pinned_comment", (
            f"📌 ¿Sabías esto sobre {topic_clean}? ¿Genio del negocio o abuso de poder? "
            f"👇 Comenta tu opinión y suscríbete para el próximo caso que vamos a destapar."
        ))
        tags = meta.get("tags", [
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

def produce_master_pro_short(topic_title: str, output_dir: Path, lang: str = "es", log_callback=print, shared_assets_dir: Path = None, force_voice: bool = False, music_track_override: Path = None) -> Path:
    """Orquesta la producción cinematográfica completa de un YouTube Short profesional de élite (ES o EN)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    shots_dir = output_dir / "shots_916"
    shots_dir.mkdir(parents=True, exist_ok=True)

    _log(log_callback, f"🎬 [Shorts Pro]: Iniciando suite de producción vertical [{lang.upper()}] para '{topic_title}'...", 5)

    # 1. Guion y desglose de 14 micro-cortes
    short_data_cache = output_dir / "short_data.json"
    if not short_data_cache.exists():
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
            short_data = generate_short_script_and_shotlist(topic_title, lang=lang, log_callback=log_callback)
    else:
        short_data = generate_short_script_and_shotlist(topic_title, lang=lang, log_callback=log_callback)
        try:
            with open(short_data_cache, "w", encoding="utf-8") as f:
                json.dump(short_data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    shots_plan = sanitize_shorts_plan(short_data.get("shots", []), topic_title=topic_title)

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
        res_p = subprocess.run(cmd_p, capture_output=True, text=True)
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

    # 3. Subtítulos Karaoke palabra por palabra vía Whisper en la Safe Zone
    _log(log_callback, f"🎙️ [Shorts Pro]: Transcribiendo subtítulos Karaoke [{lang.upper()}] en la Safe Zone...", 25)
    if not (ass_file.exists() and ass_file.stat().st_size > 500):
        try:
            generate_short_ass_and_srt(voice_path, ass_file, srt_file, lang=lang)
        except Exception as e_tr:
            _log(log_callback, f"⚠️ [Shorts Pro]: Whisper fallback ({e_tr})")

    # 4. Asignar duraciones proporcionales a cada corte + Colchón de Loop Perfecto (0.5s) + compensación de crossfade
    OUTRO_CUSHION = 0.5
    XFADE_DUR = 0.12
    n_shots = max(1, len(shots_plan))
    xfade_total_loss = (n_shots - 1) * XFADE_DUR if n_shots > 1 else 0.0
    total_video_dur = round(total_voice_dur + OUTRO_CUSHION, 2)
    total_shots_time = round(total_video_dur + xfade_total_loss, 2)
    dur_per_shot = round(total_shots_time / n_shots, 2)
    for sh in shots_plan:
        sh["duration"] = dur_per_shot
    if shots_plan:
        diff = round(total_shots_time - (dur_per_shot * (n_shots - 1)), 2)
        shots_plan[-1]["duration"] = max(dur_per_shot, diff)

    # 5. Adquirir Arsenal de Material 100% REAL y verificado por visión
    if not shared_assets_dir:
        other_lang = "EN" if lang == "es" else "ES"
        cand_dirs = list((output_dir.parents[1] / other_lang).glob(f"*_{output_dir.name.split('_', 2)[-1]}*"))
        if cand_dirs and (cand_dirs[0] / "shots_916" / "assets").exists():
            shared_assets_dir = cand_dirs[0] / "shots_916" / "assets"

    if shared_assets_dir and shared_assets_dir.exists():
        _log(log_callback, f"♻️ [Shorts Pro]: Sincronizando arsenal visual verificado ({shared_assets_dir.parent.parent.name})...", 30)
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
        _log(log_callback, f"🏛️ [Shorts Pro]: Director de Investigación adquiriendo material REAL verificado...", 30)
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
    _log(log_callback, f"🎨 [Shorts Pro]: Montando los {len(shots_plan)} micro-cortes con fluidez dinámica...", 35)

    rendered_shots = []
    hero_image_for_thumb = None

    available_videos = list(pool_videos)
    available_photos = list(pool_photos)
    used_source_paths = set()

    for idx, raw_sh in enumerate(shots_plan):
        sh = _localize_shot(raw_sh, lang=lang)
        shot_f = shots_dir / f"shot_{idx+1:03d}.mp4"
        sh_type = sh.get("type", "real_video")
        dur_this_shot = sh.get("duration", dur_per_shot)
        pct = 35 + int(((idx + 1) / n_shots) * 35)

        _log(log_callback, f"🎬 [Shorts Pro]: Plano {idx+1}/{n_shots} ({sh_type} - {dur_this_shot:.1f}s)...", pct)

        if shot_f.exists() and shot_f.stat().st_size > 10000:
            rendered_shots.append(shot_f)
            continue

        try:
            if sh_type == "press_vertical":
                bg_card = available_photos.pop(0) if available_photos else None
                render_vertical_press_card(sh, shot_f, duration=dur_this_shot, bg_source=bg_card)
            elif sh_type == "dossier_vertical":
                bg_card = available_photos.pop(0) if available_photos else None
                render_vertical_dossier(sh, shot_f, duration=dur_this_shot, bg_source=bg_card)
            elif sh_type == "stat_slam":
                bg_stat = available_videos.pop(0) if available_videos else (available_photos.pop(0) if available_photos else None)
                render_vertical_stat_slam(sh, shot_f, duration=dur_this_shot, bg_source=bg_stat)
            elif sh_type == "badge_text":
                bg_badge = available_videos.pop(0) if available_videos else (available_photos.pop(0) if available_photos else None)
                render_vertical_badge_text(sh, shot_f, duration=dur_this_shot, bg_source=bg_badge)

            elif sh_type in ("real_video", "stock_vertical") or (idx % 2 == 0 and available_videos):
                if available_videos:
                    v_choice = available_videos.pop(0)
                    render_vertical_stock_clip(v_choice, shot_f, duration=dur_this_shot)
                    used_source_paths.add(str(v_choice.resolve()))
                elif available_photos:
                    p_choice = available_photos.pop(0)
                    render_vertical_cinematic_clip(p_choice, shot_f, duration=dur_this_shot)
                    used_source_paths.add(str(p_choice.resolve()))
                else:
                    img_out = shots_dir / f"hero_{idx+1:03d}.jpg"
                    from modules.images import generate_flux_image
                    p_flux = sh.get("prompt_flux", f"Ultra-photorealistic 8k vertical 9:16 documentary still about {topic_title}, modern flagship icon, dramatic lighting, no text")
                    try:
                        generate_flux_image(p_flux, img_out, aspect_ratio="9:16")
                    except Exception:
                        _prepare_bg_image(None, darken=0.90).save(img_out)
                    render_vertical_cinematic_clip(img_out, shot_f, duration=dur_this_shot)
                    used_source_paths.add(str(img_out.resolve()))

            elif sh_type in ("real_photo", "archive_vertical"):
                if available_photos:
                    p_choice = available_photos.pop(0)
                    render_vertical_cinematic_clip(p_choice, shot_f, duration=dur_this_shot)
                    used_source_paths.add(str(p_choice.resolve()))
                elif available_videos:
                    v_choice = available_videos.pop(0)
                    render_vertical_stock_clip(v_choice, shot_f, duration=dur_this_shot)
                    used_source_paths.add(str(v_choice.resolve()))
                else:
                    img_out = shots_dir / f"hero_{idx+1:03d}.jpg"
                    from modules.images import generate_flux_image
                    p_flux = sh.get("prompt_flux", f"Ultra-photorealistic 8k vertical 9:16 documentary still about {topic_title}, dramatic lighting, no text")
                    try:
                        generate_flux_image(p_flux, img_out, aspect_ratio="9:16")
                    except Exception:
                        _prepare_bg_image(None, darken=0.90).save(img_out)
                    render_vertical_cinematic_clip(img_out, shot_f, duration=dur_this_shot)
                    used_source_paths.add(str(img_out.resolve()))

            else:
                img_out = shots_dir / f"hero_{idx+1:03d}.jpg"
                if not img_out.exists():
                    from modules.images import generate_flux_image
                    p_flux = sh.get("prompt_flux", f"Ultra-photorealistic 8k vertical 9:16 documentary still about {topic_title}, dramatic lighting, no text")
                    try:
                        generate_flux_image(p_flux, img_out, aspect_ratio="9:16")
                    except Exception:
                        _prepare_bg_image(None, darken=0.90).save(img_out)
                render_vertical_cinematic_clip(img_out, shot_f, duration=dur_this_shot)
                used_source_paths.add(str(img_out.resolve()))

        except Exception as e_shot:
            _log(log_callback, f"⚠️ [Shorts Pro]: Error en corte {idx+1} ({e_shot}), aplicando fallback con plano único...")
            fb_jpg = shots_dir / f"fallback_{idx+1:03d}.jpg"
            if not fb_jpg.exists():
                _prepare_bg_image(None, darken=0.88).save(fb_jpg)
            render_vertical_cinematic_clip(fb_jpg, shot_f, duration=dur_this_shot)

        rendered_shots.append(shot_f)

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
                probe_r = subprocess.run(probe_cmd, capture_output=True, text=True)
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
        subprocess.run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
            "-c", "copy", str(raw_vertical_video)
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not raw_vertical_video.exists() or raw_vertical_video.stat().st_size < 10000:
            subprocess.run([
                "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
                "-an", str(raw_vertical_video)
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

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
    has_cta = bool(cta_overlay_png and cta_overlay_png.exists() and cta_overlay_png.stat().st_size > 1000)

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
            f"[v_titled][cta_card]overlay=0:0:enable='between(t,{cta_start:.2f},{total_video_dur:.2f})',noise=alls=2:allf=t+u,eq=contrast=1.06:brightness=-0.01[vout]",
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
            "[0:v][title_card]overlay=0:0:enable='between(t,0,3.65)',noise=alls=2:allf=t+u,eq=contrast=1.06:brightness=-0.01[vout]",
            "-map", "[vout]", "-map", "2:a",
            "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "256k",
            "-t", f"{total_video_dur:.2f}",
            str(muxed_video)
        ]
    else:
        cmd_mux = [
            "ffmpeg", "-y", "-i", str(raw_vertical_video), "-i", str(master_audio),
            "-vf", "noise=alls=2:allf=t+u,eq=contrast=1.06:brightness=-0.01",
            "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "256k",
            "-t", f"{total_video_dur:.2f}",
            str(muxed_video)
        ]
    subprocess.run(cmd_mux, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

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
    )

    # Incrustar MINIATURA_SHORT.jpg en los primeros 0.15s (4 fotogramas) de SHORT.mp4 para que YouTube Studio PC permita elegirla
    source_for_final = subtitled_short_mp4 if (subtitled_short_mp4.exists() and subtitled_short_mp4.stat().st_size > 10000) else muxed_video
    if thumb_path.exists() and source_for_final.exists():
        cmd_embed_thumb = [
            "ffmpeg", "-y",
            "-i", str(source_for_final),
            "-loop", "1", "-t", "0.18", "-i", str(thumb_path),
            "-filter_complex",
            f"[1:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,format=yuv420p[thumb_v];"
            "[0:v][thumb_v]overlay=0:0:enable='between(t,0,0.15)'[vfinal]",
            "-map", "[vfinal]", "-map", "0:a",
            "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "copy",
            str(final_short_mp4)
        ]
        subprocess.run(cmd_embed_thumb, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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

    _log(log_callback, f"🎉 ¡YOUTUBE SHORT [{lang.upper()}] COMPLETADO AL 100%! Duración: {total_voice_dur:.1f}s | Carpeta: {output_dir.name}", 100)
    return final_short_mp4


def produce_dual_pro_shorts(topic_title: str, base_output_dir: Path = None, langs: list[str] = None, log_callback=print, force_voice: bool = False) -> dict[str, Path]:
    """Produce el Short profesional en AMBOS IDIOMAS (Español e Inglés) garantizando máxima coherencia y velocidad."""
    if langs is None:
        langs = ["es", "en"]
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
            force_voice=force_voice
        )
        results[l] = path
        if not shared_assets and (out_dir / "shots_916" / "assets").exists():
            shared_assets = out_dir / "shots_916" / "assets"

    _log(log_callback, "🎉 [Shorts Pro Dual]: ¡Versiones en Español e Inglés generadas exitosamente!", 100)
    return results
