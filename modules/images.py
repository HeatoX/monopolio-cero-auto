"""Módulo de Generación Visual con Replicate (Flux Schnell / Dev).

Genera imágenes 16:9 con estética cinematográfica noir (obsidian, oro pulido, anamórfico 35mm).

Costo ultra-optimizado: ~0.003 USD por imagen con Flux Schnell (~0.30 USD por video completo).

"""



import os

import requests

from pathlib import Path

from dotenv import load_dotenv

from modules.asset_tracker import tracker



ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / "config" / ".env")






_TEXT_PROMPTS = ["a photo containing written text, letters, words, labels or a document with writing",
                 "a photo with no text, no letters and no writing anywhere"]


def flux_text_score(path) -> float:
    """Probabilidad (CLIP zero-shot) de que la imagen contenga texto/escritura. 0.0 si CLIP no esta disponible."""
    try:
        import torch
        from PIL import Image
        from modules.broll_smart import _get_clip
        model, proc = _get_clip()
        if model is None:
            return 0.0
        img = Image.open(path).convert("RGB")
        with torch.no_grad():
            out = model(**proc(text=_TEXT_PROMPTS, images=img, return_tensors="pt", padding=True))
        return float(out.logits_per_image.softmax(dim=1)[0][0])
    except Exception:
        return 0.0


def _gen_checked(prompt, out_path, model_name="black-forest-labs/flux-schnell", threshold=0.75):
    """Genera con Flux; si CLIP detecta texto probable, regenera 1 vez con un sujeto sin escritura."""
    cost = generate_flux_image(prompt, out_path, model_name=model_name)
    if flux_text_score(out_path) >= threshold:
        alt = prompt + ", close view of physical objects and architecture only, nothing with markings, bare surfaces"
        cost += generate_flux_image(alt, out_path, model_name="black-forest-labs/flux-schnell")
    return cost


_EXTRA_FRAMINGS = [
    "extreme close-up of hands and physical objects, shallow depth of field",
    "low angle wide shot of the location at dusk, long shadows",
    "silhouette of a lone figure seen from behind in the setting, moody backlight",
    "empty interior of the location at night, single practical light source",
]


def _ensure_visible_image_luma(img_path: Path, min_luma: float = 36.0) -> None:
    """Escudo Anti-Pantallas-Negras: si una imagen IA/stock sale demasiado oscura, eleva exposición automáticamente."""
    try:
        from PIL import Image, ImageEnhance, ImageStat
        with Image.open(img_path) as im:
            rgb = im.convert("RGB")
            luma = float(ImageStat.Stat(rgb.convert("L")).mean[0])
            if luma < min_luma:
                factor = min(2.4, max(1.45, (min_luma + 18.0) / max(8.0, luma)))
                rgb = ImageEnhance.Brightness(rgb).enhance(factor)
                rgb = ImageEnhance.Contrast(rgb).enhance(1.10)
                rgb.save(img_path, format="JPEG", quality=92)
    except Exception:
        pass


def _generate_free_flux_or_fallback(sanitized_prompt: str, output_path: Path, aspect_ratio: str = "16:9") -> float:
    """Generación 100% gratuita ($0) y fiel al guion: Pollinations AI -> Pexels temático -> PIL."""
    import random
    import re
    import urllib.parse

    w, h = (768, 1344) if aspect_ratio == "9:16" else (1344, 768)
    # Limpiar sufijos genéricos repetitivos y palabras que generan cuadros negros
    core_prompt = re.sub(
        r"Ultra-photorealistic\s+8k\s+vertical\s+9:16\s+(?:IMAX\s+science\s+)?documentary\s+(?:photograph|film\s+still)\s*:\s*",
        "",
        sanitized_prompt,
        flags=re.IGNORECASE,
    ).strip()
    core_prompt = re.sub(
        r"\b(pitch[\s-]*black|total\s+darkness|completely\s+dark|pure\s+black|dark\s+void|black\s+screen)\b",
        "dramatically illuminated with glowing amber and cyan volumetric light, clear visible details",
        core_prompt,
        flags=re.IGNORECASE,
    )
    enc_p = urllib.parse.quote((core_prompt[:340] + ", well-lit visible subject, never pure black"))

    # Capa 1: Pollinations AI (sin &model=flux para evitar 502 en cloud; 3 intentos con semillas distintas)
    for attempt in range(3):
        try:
            seed = random.randint(1, 999999)
            poll_url = f"https://image.pollinations.ai/prompt/{enc_p}?width={w}&height={h}&nologo=true&seed={seed}"
            p_resp = requests.get(poll_url, timeout=45, headers={"User-Agent": "MonopolioCeroEditorialBot/2.0"})
            if p_resp.status_code == 200 and len(p_resp.content) > 15000 and "image" in (p_resp.headers.get("content-type") or "image").lower():
                with open(output_path, "wb") as f:
                    f.write(p_resp.content)
                _ensure_visible_image_luma(output_path)
                return 0.0
        except Exception:
            pass

    # Extraer sustantivos clave del sujeto REAL de la escena (nunca palabras genéricas de estilo)
    stop_w = {
        "ultra", "photorealistic", "cinematic", "vertical", "documentary", "film", "still",
        "dramatic", "lighting", "strictly", "text", "letters", "watermark", "anamorphic",
        "chiaroscuro", "fincher", "style", "sleek", "dark", "architectural", "environment",
        "razor", "sharp", "scientific", "texture", "atmospheric", "rich", "natural", "colors",
        "crisp", "focal", "depth", "high", "contrast", "minimalist", "blank", "metallic",
        "glass", "surfaces", "shallow", "field", "moody", "realistic", "detail", "shot",
        "showing", "view", "wide", "close", "vibrant", "movie", "poster", "photography",
        "intense", "saturated", "large", "expressive", "subject", "filling", "upper", "frame",
        "luminance", "focus", "epic", "visual", "impact", "with", "from", "into", "that", "this",
    }
    q_words = [w_ for w_ in re.findall(r"[A-Za-z]{4,}", core_prompt) if w_.lower() not in stop_w][:4]
    query = " ".join(q_words) or "cinematic documentary scene"

    # Capa 2: Pexels photo HD usando el sujeto exacto de la escena
    pexels_key = os.getenv("PEXELS_API_KEY", "").strip()
    if pexels_key:
        try:
            orient = "portrait" if aspect_ratio == "9:16" else "landscape"
            r = requests.get(
                "https://api.pexels.com/v1/search",
                headers={"Authorization": pexels_key},
                params={"query": query, "orientation": orient, "per_page": 5},
                timeout=15,
            )
            photos = (r.json() or {}).get("photos") or [] if r.status_code == 200 else []
            if photos:
                src = photos[0].get("src", {})
                img_u = src.get("large2x") or src.get("large") or src.get("original")
                if img_u:
                    ir = requests.get(img_u, timeout=20)
                    if ir.status_code == 200 and len(ir.content) > 12000:
                        with open(output_path, "wb") as f:
                            f.write(ir.content)
                        return 0.0
        except Exception:
            pass

    # Capa 3 garantizada: fondo cinemático oscuro degradado con PIL (evita FileNotFoundError en FFmpeg)
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (w, h), (12, 16, 26))
    draw = ImageDraw.Draw(img)
    for y in range(h):
        ratio = y / max(1, h - 1)
        r_c = int(10 + 18 * (1 - abs(ratio - 0.5) * 2))
        g_c = int(14 + 22 * (1 - abs(ratio - 0.5) * 2))
        b_c = int(26 + 38 * (1 - abs(ratio - 0.5) * 2))
        draw.line([(0, y), (w, y)], fill=(r_c, g_c, b_c))
    img.save(output_path, format="JPEG", quality=90)
    return 0.0


def generate_flux_image(prompt: str, output_path: Path, model_name: str = "black-forest-labs/flux-schnell", aspect_ratio: str = "16:9", raw_prompt: bool = False) -> float:
    """Genera una imagen con Replicate (o Pollinations Flux $0 en modo cloud) y la guarda localmente."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    import re

    # Sanitización estricta de prompts para evitar que Flux dibuje carpetas, periódicos o carteles con texto falso en inglés roto
    banned_terms = [
        r"title\s*card", r"title-card", r"titlecard", r"title\s*screen",
        r"gold\s*text", r"golden\s*text", r"typography", r"lettering",
        r"words\s+on\s+screen", r"text\s+overlay", r"subtitles?",
        r"cinematic\s+title", r"bold\s+letters?", r"letters?", r"words?",
        r"storefront\s+sign", r"shop\s+sign", r"neon\s+sign", r"brand\s+sign",
        r"billboard", r"banner\s+text", r"signboard", r"cafeter[ií]a",
        r"folders?", r"dossiers?", r"documents?", r"newspapers?", r"headlines?",
        r"passports?", r"ledgers?", r"certificates?", r"contracts?", r"reports?", r"forms?", r"letterhead", r"diplomas?", r"licen[sc]e", r"ID\s*cards?", r"labeled", r"labels?", r"stamped", r"binders?", r"files?\s+on", r"papers?"
    ]
    sanitized_prompt = prompt
    sanitized_prompt = re.sub(r"[\x22\x27][^\x22\x27]{2,45}[\x22\x27]", "", sanitized_prompt)
    for bt in banned_terms:
        sanitized_prompt = re.sub(rf"\b{bt}\b", "sleek dark architectural environment", sanitized_prompt, flags=re.IGNORECASE)

    is_thumb = output_path.name.lower().startswith("thumb_") or "youtube thumbnail" in prompt.lower() or "movie poster" in prompt.lower()
    if raw_prompt:
        sanitized_prompt = sanitized_prompt.strip()
    elif is_thumb:
        sanitized_prompt = (
            sanitized_prompt.strip().rstrip(",")
            + ", ultra-vibrant 8k cinematic movie poster photography, intense dramatic rim lighting, "
              "rich saturated colors, large expressive close-up subject filling the upper 70% of the frame, "
              "high luminance, razor-sharp focus, epic visual impact"
        )
    else:
        sanitized_prompt = (
            sanitized_prompt.strip().rstrip(",")
            + ", 35mm anamorphic film still, photorealistic, minimalist blank metallic and glass surfaces, "
              "shallow depth of field, moody chiaroscuro lighting, Fincher style"
        )

    api_token = os.getenv("REPLICATE_API_TOKEN", "").strip()
    free_cloud = os.getenv("FREE_CLOUD_MODE", "").strip() in {"1", "true", "yes"}
    if free_cloud or not api_token:
        return _generate_free_flux_or_fallback(sanitized_prompt, output_path, aspect_ratio=aspect_ratio)

    try:
        import replicate
    except ImportError:
        return _generate_free_flux_or_fallback(sanitized_prompt, output_path, aspect_ratio=aspect_ratio)

    input_data = {
        "prompt": sanitized_prompt,
        "aspect_ratio": aspect_ratio,
        "output_format": "jpg",
        "output_quality": 90,
    }


    if "dev" in model_name:
        input_data["num_inference_steps"] = 28
        cost_est = 0.025
    else:
        input_data["num_inference_steps"] = 4
        cost_est = 0.003


    import time
    output = None
    max_retries = 4
    for attempt in range(max_retries):
        try:
            output = replicate.run(model_name, input=input_data)
            break
        except Exception as e:
            err_msg = str(e)
            if ("429" in err_msg or "throttled" in err_msg.lower() or "rate limit" in err_msg.lower()) and attempt < max_retries - 1:
                wait_time = 8.0 + (attempt * 3.0)
                time.sleep(wait_time)
            elif attempt == max_retries - 1 or "timed out" in err_msg.lower() or "timeout" in err_msg.lower():
                # Fallback de alta velocidad a Pollinations AI Flux
                try:
                    import urllib.parse
                    enc_p = urllib.parse.quote(sanitized_prompt[:400])
                    w, h = (768, 1344) if aspect_ratio == "9:16" else (1344, 768)
                    poll_url = f"https://image.pollinations.ai/prompt/{enc_p}?width={w}&height={h}&nologo=true&seed=42"
                    p_resp = requests.get(poll_url, timeout=25, headers={"User-Agent": "Mozilla/5.0"})
                    if p_resp.status_code == 200 and len(p_resp.content) > 15000:
                        with open(output_path, "wb") as f:
                            f.write(p_resp.content)
                        return 0.0
                except Exception:
                    pass
                raise
            else:
                raise


    # Replicate retorna una URL o un generador de URLs
    img_url = str(output[0]) if isinstance(output, list) else str(output)


    resp = requests.get(img_url, stream=True)
    if resp.status_code == 200:
        with open(output_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
    else:
        raise RuntimeError(f"Error descargando imagen de Replicate: {resp.status_code}")


    return cost_est





def generate_scene_images(scenes: list[dict], work_dir: Path, video_id: str = "video_01", preview_only: bool = False, style: str = "monopolio") -> list[Path]:
    """Genera las imágenes para la lista de escenas del guion con manejo robusto de errores."""
    import time
    from brain.brain import log_credit_usage


    img_dir = work_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)


    generated_paths = []
    total_cost = 0.0
    failed_count = 0


    # En modo preview solo generar las primeras 4 escenas
    scenes_to_process = scenes[:4] if preview_only else scenes
    archive_dir = work_dir / "archive"
    archive_dir.mkdir(parents=True, exist_ok=True)


    for i, sc in enumerate(scenes_to_process):
        idx = sc["id"]
        out_file_a = img_dir / f"scene_{idx:03d}_a.jpg"
        out_file_b = img_dir / f"scene_{idx:03d}_b.jpg"
        out_file_legacy = img_dir / f"scene_{idx:03d}.jpg"

        # Eliminar archivo duplicado legado si existe para evitar que el usuario vea copias en el explorador
        if out_file_legacy.exists() and out_file_a.exists():
            try:
                out_file_legacy.unlink(missing_ok=True)
            except Exception:
                pass

        prompt_wide = sc.get("prompt_flux_wide") or sc.get("prompt_flux", "")
        prompt_detail = sc.get("prompt_flux_detail") or sc.get("prompt_flux", "")

        # Detectar estilo editorial si viene en la escena o en el parámetro
        eff_style = str(sc.get("style") or style or "monopolio").lower()
        is_sapiens = eff_style == "sapiens"

        # Si es la escena del Title Card (escena 4 o prompt con title card), NUNCA pedirle a Flux un título
        if idx == 4 or "title card" in prompt_wide.lower() or "title screen" in prompt_wide.lower():
            vis = sc.get("visual_description", "")
            if not vis or any(w in vis.lower() for w in ("título", "title", "dorado", "letras")):
                vis = (
                    "panoramic scientific research observatory and extreme natural phenomenon at dusk"
                    if is_sapiens else
                    "massive corporate headquarters building illuminated at night in a rainy city"
                )
            if is_sapiens:
                prompt_wide = f"Cinematic 8k IMAX science documentary wide shot of {vis}, deep space navy and quantum cyan atmospheric lighting, ultra sharp realism, no text"
                prompt_detail = f"Extreme macro IMAX science photograph of microscopic structures and crystalline textures related to {vis}, shallow depth of field, no text"
            else:
                prompt_wide = f"Cinematic wide 35mm photograph of {vis}, dark moody lighting, David Fincher style, high detail"
                prompt_detail = f"Macro 35mm film still of architectural glass and steel reflections, dark atmosphere, shallow depth of field"

        is_hero = sc.get("is_hero_runway", False)
        model = "black-forest-labs/flux-dev" if is_hero else "black-forest-labs/flux-schnell"

        # 1. Ángulo A (Plano General / Entorno / Atmósfera)
        needs_gen_a = not (out_file_a.exists() and out_file_a.stat().st_size > 5000)
        if not needs_gen_a and tracker.is_used(out_file_a):
            needs_gen_a = True
            prompt_wide += ", alternate perspective, different angle"
        elif not needs_gen_a:
            tracker.register(out_file_a, 'image')

        if needs_gen_a:
            try:
                cost = _gen_checked(prompt_wide, out_file_a, model_name=model)
                tracker.register(out_file_a, 'image')
                total_cost += cost
                print(f"[images] ✅ Escena {idx} Ángulo A (Wide) generado.")
            except Exception as e:
                failed_count += 1
                print(f"[images] ⚠️ Reintentando escena {idx} con prompt simplificado...")
                time.sleep(3.0)
                try:
                    vis_short = sc.get("visual_description", "industrial technology documentary scene")[:100]
                    fallback_p = (
                        f"Ultra-photorealistic 8k IMAX science documentary photograph of {vis_short}, dramatic atmospheric lighting, no text"
                        if is_sapiens else
                        f"Cinematic 35mm documentary photography of {vis_short}, David Fincher style, dark atmospheric lighting, 8k"
                    )
                    cost = generate_flux_image(fallback_p, out_file_a, model_name="black-forest-labs/flux-schnell")
                    tracker.register(out_file_a, 'image')
                    total_cost += cost
                    print(f"[images] ✅ Escena {idx} Ángulo A generado en segundo intento.")
                except Exception as e2:
                    print(f"[images] ❌ Error en escena {idx} Ángulo A: {e2}")
                    # NUNCA copiar la escena anterior: generar un fondo procedural cinematográfico único con texto
                    from PIL import Image, ImageDraw, ImageFont
                    bg_color = (12 + (idx * 7) % 30, 14 + (idx * 5) % 25, 18 + (idx * 11) % 35)
                    img_fallback = Image.new("RGB", (1920, 1080), color=bg_color)
                    draw = ImageDraw.Draw(img_fallback)
                    draw.rectangle([(80, 80), (1840, 1000)], outline=(80, 70, 40), width=3)
                    txt = sc.get("text_overlay") or f"ESCENA {idx:02d}"
                    draw.text((960, 540), str(txt).upper(), fill=(212, 160, 23), anchor="mm")
                    img_fallback.save(out_file_a, "JPEG", quality=90)
                    tracker.register(out_file_a, 'image')

        # 2. Ángulo B (Plano Detalle / Documento / Macro)
        needs_gen_b = not (out_file_b.exists() and out_file_b.stat().st_size > 5000)
        if not needs_gen_b and tracker.is_used(out_file_b):
            needs_gen_b = True
            prompt_detail = (prompt_detail or "") + ", different composition, alternative framing"
        elif not needs_gen_b:
            tracker.register(out_file_b, 'image')
            
        if needs_gen_b:
            if not prompt_detail or prompt_detail == prompt_wide:
                vis_desc = sc.get("visual_description", "")
                prompt_detail = (
                    f"Cinematic extreme macro IMAX photograph of {vis_desc or 'scientific specimen and instruments'}, crisp realistic light, shallow depth of field, 8k, no text"
                    if is_sapiens else
                    f"Cinematic extreme macro detail shot, {vis_desc or 'high tech equipment, confidential documents and machinery'}, 35mm photograph, David Fincher style, moody low key lighting, shallow depth of field, 8k resolution"
                )
            try:
                time.sleep(1.2)
                cost_b = _gen_checked(prompt_detail, out_file_b, model_name="black-forest-labs/flux-schnell")
                tracker.register(out_file_b, 'image')
                total_cost += cost_b
                print(f"[images] ✅ Escena {idx} Ángulo B (Detail) generado.")
            except Exception as e:
                print(f"[images] ⚠️ Ángulo B escena {idx}: generando macro re-encuadre diferenciado con recorte.")
                try:
                    from PIL import Image, ImageEnhance
                    with Image.open(out_file_a) as img_temp:
                        w, h = img_temp.size
                        # Recorte asimétrico (tercio superior derecho) para que NUNCA sea idéntico al ángulo A
                        cw, ch = int(w * 0.65), int(h * 0.65)
                        x0 = int(w * 0.25)
                        y0 = int(h * 0.15)
                        crop_b = img_temp.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.Resampling.LANCZOS)
                        # Aumentar contraste para aspecto macro dramático
                        enhancer = ImageEnhance.Contrast(crop_b)
                        crop_b = enhancer.enhance(1.25)
                        crop_b.save(out_file_b, quality=95)
                        tracker.register(out_file_b, 'image')
                except Exception as e_crop:
                    pass


        # 2b. Variantes extra (c,d) para ampliar el pool visual por escena y evitar repeticion con mas cortes
        try:
            n_extra = int(os.getenv("IMAGES_EXTRA_VARIANTS", "2"))
        except Exception:
            n_extra = 2
        vis_x = (sc.get("visual_description") or sc.get("prompt_flux_wide") or "documentary scene")[:140]
        for v_i, suf in enumerate(("c", "d", "e", "f")[:n_extra]):
            out_x = img_dir / f"scene_{idx:03d}_{suf}.jpg"
            if out_x.exists() and out_x.stat().st_size > 5000:
                continue
            try:
                time.sleep(1.0)
                total_cost += _gen_checked(f"Cinematic 35mm documentary photograph, {vis_x}, {_EXTRA_FRAMINGS[v_i % len(_EXTRA_FRAMINGS)]}, Fincher style", out_x)
            except Exception as e_x:
                print(f"[images] Aviso: variante {suf} escena {idx} omitida: {str(e_x)[:80]}")

        # 3. Pre-descargar fotografía real o logo de la entidad mencionada
        entity = sc.get("archive_entity")
        if entity and str(entity).lower() not in ("null", "none"):
            entity_type = sc.get("entity_type", "company")
            arch_file = archive_dir / f"entity_{idx:03d}.jpg"
            if not (arch_file.exists() and arch_file.stat().st_size > 5000):
                try:
                    from modules.broll_smart import find_entity_visual
                    find_entity_visual(entity, entity_type=entity_type, out_jpg=arch_file, log=None)
                except Exception as e:
                    print(f"[images] Aviso: No se pudo obtener archivo real de {entity}: {e}")

        # Registrar ruta principal
        generated_paths.append(out_file_a)

        if i < len(scenes_to_process) - 1:
            time.sleep(1.5)  # Margen de seguridad para rate limit de Replicate


    if failed_count > 0:
        print(f"[images] RESUMEN: {len(generated_paths)} escenas procesadas con imágenes 100% únicas.")


    log_credit_usage(video_id, "replicate_flux", len(scenes_to_process) * 2, "images", cost_usd_est=total_cost)
    return generated_paths

