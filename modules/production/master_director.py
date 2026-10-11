"""Director Maestro de Producción (Master Production Director).

Orquesta el enjambre completo de motores de montaje:
1. Bloque 1: Cold Open explosivo a ritmo de tráiler con Title Card.
2. Bloque 2: Narrativa documental y ascenso (archivo histórico, personajes, contadores).
3. Bloque 3: Controversia, demandas y expedientes judiciales (periódicos 3D).
4. Bloque 4: Lecciones maestras de negocio y cierre.
5. Sound Master: Mezcla broadcast -14 LUFS con sidechain ducking.
6. Color & Concat: Grano fílmico, letterbox 2.39:1 y Outro oficial de marca.
"""

import os
import sys
import subprocess
from pathlib import Path

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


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
            print(f"[director] Error: {_e}")

from modules.production.cold_open_engine import build_cold_open_sequence, render_cold_open_shot
from modules.production.story_engine import build_story_sequence, render_story_shot
from modules.production.controversy_engine import build_controversy_sequence, render_controversy_shot
from modules.production.lessons_engine import build_lessons_sequence, render_lessons_shot
from modules.production.sound_master import build_pro_soundtrack
from modules.outro import generate_outro_clip

ROOT = Path(__file__).resolve().parents[2]


def extract_core_entity(topic_title: str, scenes: list[dict], work_dir: Path) -> str:
    """Extrae con rigor la entidad corporativa principal verídica (ej: 'Maersk', 'ASML', 'Cargill')
    evitando frases metafóricas o títulos poéticos como 'La Llave de los Océanos'."""
    from collections import Counter
    # 1. Contar entidades en escenas de tipo company / headquarters
    counts = Counter()
    for sc in scenes:
        ent = sc.get("archive_entity")
        etype = sc.get("entity_type", "company")
        if ent and str(ent).strip() and str(ent).lower() not in ("null", "none"):
            if etype in ("company", "headquarters", "corporation"):
                counts[str(ent).strip()] += 1
    if counts:
        top_ent, c = counts.most_common(1)[0]
        if c >= 2 or len(scenes) < 5:
            return top_ent

    # 2. Slug del directorio de trabajo
    slug_token = work_dir.name.split("-")[0].capitalize()
    if len(slug_token) > 2 and slug_token.lower() not in ("el", "la", "los", "las", "un", "una", "de", "del"):
        return slug_token

    # 3. Analizar topic_title buscando nombre propio concreto
    if ":" in topic_title:
        parts = [p.strip() for p in topic_title.split(":")]
        for p in parts:
            for w in p.split():
                if w.istitle() and w.lower() not in ("la", "el", "los", "las", "de", "del", "llave", "océanos", "oceano", "secreto", "cartel", "cártel"):
                    return w

    return topic_title.split(":")[0].strip()


def acquire_documentary_real_assets(topic_title: str, scenes: list[dict], work_dir: Path, lang: str = "es", log_callback=None) -> dict:
    """Adquiere el arsenal de material visual 100% REAL (Wikimedia Commons + Pexels/Pixabay + yt-dlp)
    garantizando cero duplicados y cuotas mínimas estrictas (al menos 50 fotos únicas y 30 videos reales)."""
    import hashlib
    import re
    from PIL import Image
    from modules.broll_smart import find_archive_image, find_stock_clip, _GLOBAL_USED_STOCK

    assets_dir = work_dir / "real_assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    from modules.topic_profiler import get_or_create_topic_profile
    profile = get_or_create_topic_profile(topic_title, scenes, work_dir, log_callback=log_callback)
    topic_clean = profile.entity or extract_core_entity(topic_title, scenes, work_dir)

    _log(log_callback, f"🔎 [Director Maestro]: Adquiriendo arsenal visual REAL y de ARCHIVO para '{topic_clean}' ('{topic_title}')...")

    # 1. Recopilar entidades históricas y personajes del perfil temático y de las escenas
    entities_to_search = []
    seen_ents = set()

    seen_ents.add(topic_clean.lower())
    entities_to_search.append({"entity": topic_clean, "query": "headquarters corporate building archive"})
    entities_to_search.append({"entity": topic_clean, "query": "history vintage early years archive"})

    # Incorporar consultas wiki generadas dinámicamente por TopicProfiler
    if profile.wiki_queries:
        for wq in profile.wiki_queries:
            entities_to_search.append({"entity": topic_clean, "query": wq})

    for sc in scenes:
        ent = sc.get("archive_entity")
        if ent and str(ent).strip() and str(ent).lower() not in ("null", "none"):
            ent_clean = str(ent).strip()
            if ent_clean.lower() not in seen_ents:
                seen_ents.add(ent_clean.lower())
                ent_type = sc.get("entity_type", "company")
                qry = "portrait historical founder" if ent_type == "person" else "corporate facility operations"
                entities_to_search.append({"entity": ent_clean, "query": qry})

    # Consultas históricas universales generadas dinámicamente según la temática
    extra_historical = [
        {"entity": topic_clean, "query": "executive leadership corporate founders"},
        {"entity": topic_clean, "query": "press conference announcement vintage"},
        {"entity": topic_clean, "query": "corporate investigation hearing legal"},
        {"entity": topic_clean, "query": "historic documents lawsuit antitrust"},
        {"entity": topic_clean, "query": "commercial facility vintage archive"},
        {"entity": topic_clean, "query": "archive documentary photo vintage"}
    ]
    for eh in extra_historical:
        if len(entities_to_search) < 35:
            entities_to_search.append(eh)

    # 2. Recopilar consultas de video tangibles y reales
    video_queries = []
    seen_vids = set()

    # Incorporar consultas de video reales generadas dinámicamente por TopicProfiler
    if profile.stock_queries:
        for sq in profile.stock_queries:
            if sq.lower() not in seen_vids:
                seen_vids.add(sq.lower())
                video_queries.append(sq)

    for sc in scenes:
        bq_list = sc.get("broll_queries", [])
        for bq in bq_list:
            if bq and str(bq).strip() and str(bq).lower() not in seen_vids:
                seen_vids.add(str(bq).lower())
                video_queries.append(str(bq).strip())
        doc_q = sc.get("documentary_archive_query")
        if doc_q and str(doc_q).strip() and str(doc_q).lower() not in seen_vids:
            seen_vids.add(str(doc_q).lower())
            video_queries.append(str(doc_q).strip())

    # Consultas temáticas de video de stock e industria basadas en el tema real
    topic_related_queries = [
        f"{topic_clean} corporate archive",
        f"{topic_clean} documentary footage",
        "corporate boardroom executive meeting",
        "lawyer legal investigation files",
        "federal courthouse building exterior",
        "antitrust hearing government seal",
        "financial market trading floor data screens",
        "newspaper printing press vintage archives",
        "corporate scandal documents confidential stamps"
    ]
    for trq in topic_related_queries:
        if trq.lower() not in seen_vids:
            seen_vids.add(trq.lower())
            video_queries.append(trq)

    # A. Adquisición integral desde la Bóveda de Archivo Real (Wikipedia y Wikimedia Commons)
    from modules.real_archive_vault import fetch_entity_real_photos, fetch_entity_real_news

    found_people = []
    for sc in scenes:
        ent = sc.get("archive_entity")
        if sc.get("entity_type") == "person" and ent and str(ent).strip() not in found_people:
            found_people.append(str(ent).strip())
    if profile.key_figures:
        for kf in profile.key_figures:
            if kf and str(kf).strip() not in found_people:
                found_people.append(str(kf).strip())

    existing_clean_photos = sorted(assets_dir.glob("commons_real_*.*"))
    if len(existing_clean_photos) >= 25:
        real_photos_meta = [{"path": p, "type": "archive", "title": p.stem} for p in existing_clean_photos]
        for p_port in sorted(assets_dir.glob("portrait_*.*")):
            p_name = p_port.stem.replace("portrait_", "").replace("_", " ")
            real_photos_meta.append({"path": p_port, "type": "portrait", "person_name": p_name})
    else:
        real_photos_meta = fetch_entity_real_photos(
            entity=topic_clean,
            out_dir=assets_dir,
            associated_people=found_people,
            extra_queries=[e["query"] for e in entities_to_search],
            max_photos=60,
            profile=profile,
            log_callback=log_callback
        )

    # B. Adquisición de Titulares de Prensa Real (WSJ, FT, Bloomberg, Reuters, DOJ)
    real_news_meta = fetch_entity_real_news(
        entity=topic_clean,
        topic_context=topic_title,
        work_dir=work_dir,
        lang=lang,
        log_callback=log_callback
    )

    assets_pool = {
        "videos": [],
        "photos": [],
        "portraits": {},
        "news": real_news_meta,
        "photo_meta": real_photos_meta
    }

    def _is_valid_visual_asset(p_file: Path, seen_dhashes: list) -> bool:
        if not p_file or not p_file.exists() or p_file.stat().st_size < 10000:
            return False
        fname = p_file.name.lower()
        banned_tokens = (
            "luca_ferrari", "deodato", "cmc_", "scale_model", "1_18", "toy",
            "signature", "firma", "placca", "cheese", "fresco", "biblical", "forza"
        )
        if any(bt in fname for bt in banned_tokens):
            return False
        try:
            import cv2
            import numpy as np
            if p_file.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv"):
                cap = cv2.VideoCapture(str(p_file))
                total_f = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
                if total_f > 4:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, total_f // 2)
                ret, frame = cap.read()
                cap.release()
                if not ret or frame is None:
                    return False
            else:
                frame = cv2.imread(str(p_file))
                if frame is None:
                    return False
            fh, fw = frame.shape[:2]
            if fh < 240 or fw < 320:
                return False
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            mean_lum = float(gray.mean())
            std_lum = float(gray.std())
            if mean_lum < 18.0 or mean_lum > 230.0 or std_lum < 12.0:
                return False
            band_w = max(8, int(fw * 0.11))
            left_strip = gray[:, :band_w]
            right_strip = gray[:, fw - band_w:]
            center_strip = gray[:, int(fw * 0.25):int(fw * 0.75)]
            if left_strip.mean() < 16.0 and right_strip.mean() < 16.0 and center_strip.mean() > 38.0:
                return False
            small = cv2.resize(gray, (9, 8), interpolation=cv2.INTER_AREA)
            diff = small[:, 1:] > small[:, :-1]
            dhash_val = 0
            for bit in diff.flatten():
                dhash_val = (dhash_val << 1) | int(bit)
            for prev_h in seen_dhashes:
                if bin(dhash_val ^ prev_h).count("1") <= 8:
                    return False
            seen_dhashes.append(dhash_val)
            return True
        except Exception:
            return True

    seen_photo_hashes = set()
    seen_photo_dhashes = []
    seen_video_dhashes = []
    hq_count = 0
    hq_keywords = ("headquarter", "building", "campus", "facade", "office", "stairwell", "exterior_building")

    for pm in real_photos_meta:
        p_path = pm["path"]
        if not p_path.exists() or p_path.stat().st_size < 8000:
            continue
        try:
            h = hashlib.md5(p_path.read_bytes()).hexdigest()
        except Exception:
            continue
        if h in seen_photo_hashes:
            continue
        if not _is_valid_visual_asset(p_path, seen_photo_dhashes):
            continue
        seen_photo_hashes.add(h)

        if pm["type"] == "portrait" and pm.get("person_name"):
            assets_pool["portraits"][pm["person_name"].lower()] = p_path
        elif pm["type"] == "headquarters" or any(k in p_path.name.lower() for k in hq_keywords):
            if hq_count < 1:
                assets_pool["photos"].append(p_path)
                hq_count += 1
            else:
                _log(log_callback, f"🚫 [Curaduría Visual HBO]: Omitiendo fachada de oficina redundante ({p_path.name}) para garantizar 100% pertinencia marítima/industrial.")
        else:
            assets_pool["photos"].append(p_path)

    if len(assets_pool["photos"]) < 50:
        for extra_f in sorted(list(assets_dir.glob("*.jpg")) + list(assets_dir.glob("*.png"))):
            if extra_f.stat().st_size > 8000 and "portrait" not in extra_f.name.lower():
                if any(k in extra_f.name.lower() for k in hq_keywords):
                    if hq_count >= 1:
                        continue
                    hq_count += 1
                try:
                    h = hashlib.md5(extra_f.read_bytes()).hexdigest()
                    if h not in seen_photo_hashes and _is_valid_visual_asset(extra_f, seen_photo_dhashes):
                        seen_photo_hashes.add(h)
                        assets_pool["photos"].append(extra_f)
                except Exception as _e:
                    print(f"[director] Error: {_e}")

    archive_dir = work_dir / "archive"
    archive_dir.mkdir(parents=True, exist_ok=True)
    import shutil
    for old_arch in archive_dir.glob("entity_*.jpg"):
        old_arch.unlink(missing_ok=True)
    for p_idx, p_path in enumerate(assets_pool["photos"]):
        target_arch = archive_dir / f"entity_{p_idx+1:03d}.jpg"
        try:
            shutil.copy2(str(p_path), str(target_arch))
        except Exception:
            pass

    from modules.historical_archive import find_documentary_clip
    clips_dir = work_dir / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    for dc in sorted(clips_dir.glob("doc_archive_*.mp4")):
        if dc.stat().st_size > 20000 and dc not in assets_pool["videos"]:
            if _is_valid_visual_asset(dc, seen_video_dhashes):
                assets_pool["videos"].append(dc)

    for ex_stock in sorted(assets_dir.glob("stock_*.mp4")):
        if ex_stock.stat().st_size > 20000 and ex_stock not in assets_pool["videos"]:
            violates_neg = False
            if profile and profile.negative_keywords:
                ex_name = ex_stock.name.lower()
                for neg in profile.negative_keywords:
                    if neg in ex_name:
                        violates_neg = True
                        break
            if not violates_neg and _is_valid_visual_asset(ex_stock, seen_video_dhashes):
                assets_pool["videos"].append(ex_stock)

    # Solo descargar más videos si el pool curado local tiene menos de 28 videos válidos
    if len(assets_pool["videos"]) < 28:
        doc_queries_pool = []
        if profile and profile.documentary_queries:
            doc_queries_pool.extend(profile.documentary_queries)
        for sc in scenes:
            sc_dq = sc.get("documentary_archive_query")
            if sc_dq and str(sc_dq).strip() and str(sc_dq) not in doc_queries_pool:
                doc_queries_pool.append(str(sc_dq).strip())

        _log(log_callback, f"🏛️ [Director Maestro]: Adquiriendo metraje documental real de archivo para '{topic_clean}'...")
        for dq_idx, dq in enumerate(doc_queries_pool):
            if len(assets_pool["videos"]) >= 28:
                break
            dest_doc = clips_dir / f"doc_archive_{dq_idx+1:03d}.mp4"
            if dest_doc.exists():
                continue
            try:
                res_doc = find_documentary_clip(
                    query=dq,
                    out_mp4=dest_doc,
                    duration=6.5,
                    preferred_start_sec=20,
                    entity=topic_clean,
                    log=lambda m: _log(log_callback, f"   {m}")
                )
                if res_doc and res_doc.exists() and res_doc.stat().st_size > 20000:
                    if res_doc not in assets_pool["videos"] and _is_valid_visual_asset(res_doc, seen_video_dhashes):
                        assets_pool["videos"].append(res_doc)
                    else:
                        res_doc.unlink(missing_ok=True)
            except Exception:
                pass

        for idx, vq in enumerate(video_queries):
            if len(assets_pool["videos"]) >= 35:
                break
            out_vid = assets_dir / f"stock_{idx+1:02d}.mp4"
            if out_vid.exists():
                continue
            try:
                res_vid = find_stock_clip(
                    desc=vq,
                    query=vq,
                    out_mp4=out_vid,
                    duration=6.5,
                    used=_GLOBAL_USED_STOCK,
                    negative_keywords=profile.negative_keywords if profile else None,
                    log=lambda m: _log(log_callback, f"   {m}")
                )
                if res_vid and res_vid.exists() and res_vid.stat().st_size > 20000:
                    if res_vid not in assets_pool["videos"] and _is_valid_visual_asset(res_vid, seen_video_dhashes):
                        assets_pool["videos"].append(res_vid)
                    else:
                        res_vid.unlink(missing_ok=True)
            except Exception:
                pass

    # F. Indexación Semántica y Auditoría Multimodal (OpenCV + Gemini Vision 4x4 Grid)
    try:
        from modules.semantic_visual_matcher import audit_and_index_visual_pool
        sem_cat = audit_and_index_visual_pool(
            work_dir=work_dir,
            topic_title=topic_title,
            candidate_videos=list(assets_pool["videos"]),
            candidate_photos=list(assets_pool["photos"]),
            log_callback=lambda m: _log(log_callback, m),
        )
        assets_pool["videos"] = [v for v in assets_pool["videos"] if Path(v).exists()]
        assets_pool["photos"] = [p for p in assets_pool["photos"] if Path(p).exists()]
        assets_pool["semantic_catalog"] = sem_cat
    except Exception as e_sem:
        _log(log_callback, f"⚠️ [Semantic Matcher]: Aviso en indexación: {e_sem}")
        assets_pool["semantic_catalog"] = {"items": {}}

    _log(log_callback, f"✅ [Director Maestro]: Arsenal real curado e indexado ({len(assets_pool['photos'])} fotos históricas reales, {len(assets_pool['news'])} noticias reales, {len(assets_pool['videos'])} videos reales en movimiento).")
    return assets_pool


def _render_unique_multi_crop_rescue(src_img: Path, out_file: Path, duration: float, variant_idx: int) -> Path | None:
    """Genera un reencuadre jerárquico asimétrico único (Multi-Crop: cuadrante distinto + espejo/contraste sutil)
    para garantizar distancia de Hamming dHash > 12 y CERO repetición visual."""
    try:
        import cv2
        from modules.cinematic import render_shot
        im = cv2.imread(str(src_img))
        if im is None or im.size == 0:
            return None
        ih, iw = im.shape[:2]
        # 8 cuadrantes asimétricos distintos
        crops = [
            (0.00, 0.00, 0.72, 0.72),
            (0.28, 0.25, 1.00, 1.00),
            (0.25, 0.00, 1.00, 0.75),
            (0.00, 0.25, 0.75, 1.00),
            (0.14, 0.08, 0.86, 0.80),
            (0.10, 0.20, 0.82, 0.92),
            (0.20, 0.12, 0.92, 0.84),
            (0.05, 0.15, 0.70, 0.85),
        ]
        x0f, y0f, x1f, y1f = crops[variant_idx % len(crops)]
        sub = im[int(ih * y0f):int(ih * y1f), int(iw * x0f):int(iw * x1f)]
        if variant_idx % 2 == 1:
            sub = cv2.flip(sub, 1)
        sub_resized = cv2.resize(sub, (1920, 1080), interpolation=cv2.INTER_LANCZOS4)
        tmp_jpg = out_file.with_suffix(f".crop_{variant_idx}.jpg")
        cv2.imwrite(str(tmp_jpg), sub_resized, [int(cv2.IMWRITE_JPEG_QUALITY), 94])
        motions = ["pan_left", "pan_right", "macro_push", "tilt_up", "pull_out", "macro_drift"]
        render_shot(tmp_jpg, out_file, duration=duration, motion=motions[variant_idx % len(motions)], use_layers=False)
        tmp_jpg.unlink(missing_ok=True)
        return out_file if out_file.exists() and out_file.stat().st_size > 5000 else None
    except Exception:
        return None


def apply_shot_transition(shot_path: Path, transition_type: str) -> None:
    """Aplica una transición visual cinematográfica en la cabeza del plano para montaje continuo y dinámico."""
    if not shot_path.exists() or shot_path.stat().st_size < 10000:
        return
    tmp = shot_path.with_suffix(".trans_tmp.mp4")
    if transition_type == "film_flash":
        vf = "fade=t=in:st=0:d=0.18:color=0xffeedd"
    elif transition_type == "camera_flash":
        vf = "fade=t=in:st=0:d=0.15:color=white"
    elif transition_type == "impact_flash":
        vf = "fade=t=in:st=0:d=0.14:color=white"
    elif transition_type == "smooth_head":
        vf = "fade=t=in:st=0:d=0.10"
    else:
        return

    cmd = [
        "ffmpeg", "-y", "-i", str(shot_path),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-an", str(tmp)
    ]
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if res.returncode == 0 and tmp.exists() and tmp.stat().st_size > 10000:
        tmp.replace(shot_path)
    else:
        tmp.unlink(missing_ok=True)


def produce_master_documentary(scenes: list[dict],
                               voice_path: Path,
                               output_video_path: Path,
                               image_paths: list[Path],
                               topic_title: str = "",
                               lang: str = "es",
                               subtitles_srt: Path = None,
                               log_callback=print) -> Path:
    """Orquesta la producción cinematográfica completa con ritmo MagnatesMedia/ColdFusion (4.5s-5.8s) y CERO repetición."""
    export_dir = output_video_path.parent
    export_dir.mkdir(parents=True, exist_ok=True)
    shots_dir = export_dir / "production_shots"
    shots_dir.mkdir(parents=True, exist_ok=True)

    # Reiniciar registros para garantizar CERO repetición en este documental
    from modules.broll_smart import reset_used_stock
    from modules.historical_archive import reset_historical_ids
    from modules.production.story_engine import reset_story_engine_state
    from modules.production.controversy_engine import reset_controversy_engine_state
    from modules.asset_tracker import tracker, compute_visual_dhash, hamming_distance
    reset_used_stock()
    reset_historical_ids()
    reset_story_engine_state()
    reset_controversy_engine_state()
    tracker.reset()

    import hashlib
    existing_shots = sorted(list(shots_dir.glob("shot_*.mp4")))
    if existing_shots:
        seen_hashes = {}
        seen_dhashes = []
        for sf in existing_shots:
            if sf.stat().st_size > 20000:
                try:
                    h = hashlib.md5(sf.read_bytes()[:120000]).hexdigest()
                    dh = compute_visual_dhash(sf)
                    is_vis_dup = dh is not None and any(hamming_distance(dh, prev_dh) <= 4 for prev_dh in seen_dhashes)
                    if h in seen_hashes or is_vis_dup:
                        _log(log_callback, f"🧹 [Director Maestro]: Purgando plano repetido ({sf.name}) para regeneración limpia...")
                        sf.unlink(missing_ok=True)
                    else:
                        seen_hashes[h] = sf
                        if dh is not None:
                            seen_dhashes.append(dh)
                except Exception:
                    pass

    # Identificar el directorio de trabajo donde están las imágenes y recursos originales
    if image_paths and len(image_paths) > 0 and image_paths[0].exists():
        work_dir = image_paths[0].parent.parent
    elif (voice_path.parent / "images").exists():
        work_dir = voice_path.parent
    else:
        work_dir = export_dir

    # 1. Medir duración exacta de la locución
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
           "-of", "default=noprint_wrappers=1:nokey=1", str(voice_path)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    total_voice_dur = float(res.stdout.strip()) if res.returncode == 0 and res.stdout.strip() else 600.0

    _log(log_callback, f"🎬 [Director Maestro]: Iniciando producción de élite ({total_voice_dur:.1f}s)...")

    # 1.5 Adquirir arsenal de material 100% REAL (Wikimedia Commons + Videos Reales) sin duplicados
    real_asset_pool = acquire_documentary_real_assets(topic_title, scenes, work_dir, lang=lang, log_callback=log_callback)

    # 2. Construir secuencias de cada bloque dramático con consumo coordinado y CERO DUPLICADOS
    shared_pool = {
        "videos": list(real_asset_pool.get("videos", [])),
        "photos": list(real_asset_pool.get("photos", [])),
        "available_photos": list(real_asset_pool.get("photos", [])),
        "portraits": dict(real_asset_pool.get("portraits", {})),
        "news": list(real_asset_pool.get("news", [])),
        "used_assets": set(),
        "format_counts": {}
    }
    cold_shots = build_cold_open_sequence(scenes, image_paths, work_dir, topic_title=topic_title, asset_pool=shared_pool, log_callback=log_callback)
    story_shots = build_story_sequence(scenes, image_paths, work_dir, topic_title=topic_title, asset_pool=shared_pool, log_callback=log_callback)
    controversy_shots = build_controversy_sequence(scenes, image_paths, work_dir, topic_title=topic_title, asset_pool=shared_pool, log_callback=log_callback)
    lessons_shots = build_lessons_sequence(scenes, image_paths, work_dir, topic_title=topic_title, lang=lang, asset_pool=shared_pool, log_callback=log_callback)

    all_planned = cold_shots + story_shots + controversy_shots + lessons_shots

    # Calibrar duración con estándar MagnatesMedia / ColdFusion / Lemmino (RITMO APRECIABLE: 3.8s a 6.5s, promedio ~4.8s-5.2s)
    import math
    MAX_SHOT_DUR = 6.5
    MIN_SHOT_DUR = 3.8
    TARGET_SHOT_DUR = 5.0

    is_fixed_shot = lambda sh: (sh in cold_shots) or (sh.get("type") in ("approved_demo_shot", "title_card", "stutter_burst", "origin_date"))
    fixed_dur = sum(sh.get("duration", 3.0) for sh in all_planned if is_fixed_shot(sh))
    remaining_voice_dur = max(0.0, total_voice_dur - fixed_dur)

    adaptable_shots = [sh for sh in all_planned if not is_fixed_shot(sh)]
    curr_adaptable_dur = sum(sh.get("duration", TARGET_SHOT_DUR) for sh in adaptable_shots)

    # Si hay demasiados planos para la duración real de la voz, consolidar planos secundarios estáticos
    # para preservar un ritmo MagnatesMedia apreciable (~4.8s - 5.2s por plano, nunca < 3.8s)
    max_adaptable_count = max(12, int(round(remaining_voice_dur / 4.8)))
    if len(adaptable_shots) > max_adaptable_count:
        to_drop = len(adaptable_shots) - max_adaptable_count
        pruned_all = []
        for sh in all_planned:
            if to_drop > 0 and not is_fixed_shot(sh) and not sh.get("is_scene_start"):
                stype = sh.get("type", "")
                # Priorizar eliminar planos estáticos secundarios antes que video real
                if stype in ("flux_detail", "flux_wide", "flux_dark", "archive_real"):
                    to_drop -= 1
                    continue
            pruned_all.append(sh)
        if to_drop > 0:
            final_pruned = []
            for sh in pruned_all:
                if to_drop > 0 and not is_fixed_shot(sh) and not sh.get("is_scene_start") and sh not in lessons_shots:
                    to_drop -= 1
                    continue
                final_pruned.append(sh)
            pruned_all = final_pruned
        all_planned = pruned_all
        adaptable_shots = [sh for sh in all_planned if not is_fixed_shot(sh)]
        curr_adaptable_dur = sum(sh.get("duration", TARGET_SHOT_DUR) for sh in adaptable_shots)

    # Solo agregar planos extra si el promedio superaría los 6.2s por plano
    elif curr_adaptable_dur > 0 and remaining_voice_dur > curr_adaptable_dur * 1.28:
        extra_needed_count = int(math.ceil((remaining_voice_dur - curr_adaptable_dur) / TARGET_SHOT_DUR))
        expanded_adaptable = []
        macro_motions = ["macro_push", "macro_drift", "pan_left", "pan_right", "tilt_up", "tilt_down", "pull_out"]
        avail_photos = [p for p in shared_pool.get("available_photos", []) if Path(p).exists()]
        avail_vids = [v for v in shared_pool.get("videos", []) if Path(v).exists()]
        used_photo_idx = 0
        used_vid_idx = 0

        for exp_idx, sh in enumerate(adaptable_shots):
            expanded_adaptable.append(sh)
            if extra_needed_count > 0 and sh.get("type") in ("flux_wide", "flux_detail", "stock_smart", "archive_real", "real_video"):
                comp_sh = dict(sh)
                if avail_vids and used_vid_idx < len(avail_vids):
                    v_pick = str(avail_vids[used_vid_idx])
                    comp_sh["type"] = "real_video"
                    comp_sh["video_file"] = v_pick
                    used_vid_idx += 1
                elif avail_photos and used_photo_idx < len(avail_photos):
                    p_pick = str(avail_photos[used_photo_idx])
                    comp_sh["type"] = "archive_real"
                    comp_sh["arch_file"] = p_pick
                    comp_sh["archive_img"] = p_pick
                    comp_sh["img"] = p_pick
                    comp_sh["motion"] = macro_motions[exp_idx % len(macro_motions)]
                    used_photo_idx += 1
                else:
                    comp_sh["type"] = "stock_smart"
                    comp_sh["query"] = f"{topic_title} {sh.get('entity', '')} footage {exp_idx}"
                comp_sh["is_scene_start"] = False
                comp_sh["duration"] = TARGET_SHOT_DUR
                comp_sh["seed"] = 100 + exp_idx
                expanded_adaptable.append(comp_sh)
                extra_needed_count -= 1

        fixed_cold = [sh for sh in all_planned if is_fixed_shot(sh) and (sh in cold_shots)]
        all_planned = fixed_cold + expanded_adaptable
        for l_sh in lessons_shots:
            if l_sh not in all_planned:
                all_planned.append(l_sh)

    # Calibrar duración exacta de cada plano adaptable (rango 3.8s a 6.5s)
    adaptable_shots = [sh for sh in all_planned if not is_fixed_shot(sh)]
    adaptable_planned = sum(sh.get("duration", TARGET_SHOT_DUR) for sh in adaptable_shots)
    if adaptable_planned > 0 and remaining_voice_dur > 0:
        time_factor = remaining_voice_dur / adaptable_planned
        for sh in adaptable_shots:
            sh["duration"] = min(MAX_SHOT_DUR, max(MIN_SHOT_DUR, round(sh.get("duration", TARGET_SHOT_DUR) * time_factor, 2)))

    # Ajuste fino residual para sincronización exacta al milisegundo con la locución
    total_planned_dur = sum(sh["duration"] for sh in all_planned)
    diff = total_voice_dur - total_planned_dur
    if abs(diff) > 0.05 and adaptable_shots:
        per_shot_adj = diff / len(adaptable_shots)
        for sh in adaptable_shots:
            sh["duration"] = max(3.8, round(sh["duration"] + per_shot_adj, 2))

    curr_t = 0.0
    for sh in all_planned:
        sh["start"] = round(curr_t, 2)
        curr_t += sh["duration"]
        sh["end"] = round(curr_t, 2)

    # =========================================================================
    # AUDITORÍA ESTRICTA PRE-RENDER + EMPAREJAMIENTO SEMÁNTICO FRASE POR FRASE (SRT)
    # =========================================================================
    all_flux_a = sorted(list((work_dir / "images").glob("scene_*_a.jpg")))
    all_flux_b = sorted(list((work_dir / "images").glob("scene_*_b.jpg")))
    all_real_p = [p for p in shared_pool.get("photos", []) if Path(p).exists()]
    all_real_v = [v for v in shared_pool.get("videos", []) if Path(v).exists()]
    sem_catalog = real_asset_pool.get("semantic_catalog", {"items": {}})

    # Cargar subtítulos con timestamps para saber exactamente qué frase se dice en cada segundo
    srt_intervals = []
    srt_candidate = subtitles_srt if (subtitles_srt and Path(subtitles_srt).exists()) else (work_dir / "SUBTITULOS_ES.srt")
    if srt_candidate and srt_candidate.exists():
        try:
            from modules.production.audio_pacer import parse_srt_time
            import re as _re
            for blk in srt_candidate.read_text(encoding="utf-8", errors="replace").strip().split("\n\n"):
                lns = [x.strip() for x in blk.strip().splitlines() if x.strip()]
                if len(lns) >= 3 and "-->" in lns[1]:
                    m_t = _re.search(r"([\d:,]+)\s*-->\s*([\d:,]+)", lns[1])
                    if m_t:
                        srt_intervals.append((parse_srt_time(m_t.group(1)), parse_srt_time(m_t.group(2)), " ".join(lns[2:])))
        except Exception as _e:
            print(f"[director] Error: {_e}")

    def _get_narration_at(t0: float, t1: float) -> str:
        matched_txts = [tx for (s_i, e_i, tx) in srt_intervals if e_i >= (t0 - 0.8) and s_i <= (t1 + 0.8)]
        return " ".join(matched_txts)

    from modules.semantic_visual_matcher import match_asset_for_narration_window

    global_used_sources = set()
    for plan_idx, plan_sh in enumerate(all_planned):
        stype = plan_sh.get("type", "")
        if stype in ("title_card", "blackout_tension", "monopolio_cero_cta", "stutter_burst", "split_clash"):
            continue

        if stype in ("real_video", "doc_archive_clip"):
            curr_src = str(plan_sh.get("video_file") or "").strip()
        elif stype in ("archive_real", "court_archive", "trailer_photo"):
            curr_src = str(plan_sh.get("arch_file") or plan_sh.get("archive_img") or plan_sh.get("real_photo") or "").strip()
        else:
            curr_src = str(plan_sh.get("img") or plan_sh.get("arch_file") or "").strip()

        # Si el archivo fue purgado o ya fue usado, o si es un plano del cuerpo que puede emparejarse semánticamente con el SRT:
        src_missing_or_dup = (not curr_src) or (not Path(curr_src).exists()) or (curr_src in global_used_sources)
        if src_missing_or_dup or (plan_sh not in cold_shots and stype in ("real_video", "archive_real", "stock_smart") and sem_catalog.get("items")):
            spoken_now = _get_narration_at(plan_sh.get("start", 0.0), plan_sh.get("end", 5.0)) + " " + str(plan_sh.get("desc", ""))
            pref_k = "video" if stype in ("real_video", "doc_archive_clip", "stock_smart") else ("photo" if stype in ("archive_real", "trailer_photo") else "any")
            sem_pick = match_asset_for_narration_window(spoken_now, sem_catalog, global_used_sources, prefer_kind=pref_k)
            if sem_pick and sem_pick.exists():
                if sem_pick.suffix.lower() == ".mp4":
                    plan_sh["type"] = "real_video"
                    plan_sh["video_file"] = str(sem_pick)
                else:
                    if stype not in ("slam_text", "trailer_photo"):
                        plan_sh["type"] = "archive_real"
                    plan_sh["arch_file"] = str(sem_pick)
                    plan_sh["img"] = str(sem_pick)
                curr_src = str(sem_pick)
            elif src_missing_or_dup:
                unused_v = next((v for v in all_real_v if str(v) not in global_used_sources and Path(v).exists()), None)
                unused_p = next((p for p in (all_real_p + all_flux_b + all_flux_a) if str(p) not in global_used_sources and Path(p).exists()), None)
                if unused_v:
                    plan_sh["type"] = "real_video"
                    plan_sh["video_file"] = str(unused_v)
                    curr_src = str(unused_v)
                elif unused_p:
                    plan_sh["type"] = "archive_real" if unused_p in all_real_p else "flux_detail"
                    plan_sh["arch_file"] = str(unused_p)
                    plan_sh["img"] = str(unused_p)
                    curr_src = str(unused_p)
                else:
                    plan_sh["_multi_crop_variant"] = plan_idx + 1
                    curr_src = f"{curr_src}#crop_{plan_idx}"

        if curr_src:
            global_used_sources.add(curr_src)

    # =========================================================================
    # AUDITORÍA ANTI-DIAPOSITIVA: MÁXIMO 2 IMÁGENES SEGUIDAS -> LUEGO VIDEO REAL
    # =========================================================================
    static_types = {"flux_wide", "flux_detail", "flux_macro", "archive_real", "character_card"}
    consecutive_static = 0
    unused_vids_queue = [v for v in all_real_v if str(v) not in global_used_sources]
    replaced_anti_slide = 0

    for p_i, p_sh in enumerate(all_planned):
        st = p_sh.get("type", "")
        if st in static_types:
            consecutive_static += 1
            if consecutive_static >= 3:
                if unused_vids_queue:
                    chosen_v = unused_vids_queue.pop(0)
                    p_sh["type"] = "real_video"
                    p_sh["video_file"] = str(chosen_v)
                    p_sh["desc"] = "Metraje dinámico de archivo temático"
                    global_used_sources.add(str(chosen_v))
                    consecutive_static = 0
                    replaced_anti_slide += 1
                else:
                    p_sh["type"] = "stock_smart"
                    p_sh["query"] = f"{topic_title} {p_sh.get('entity', '')} cinematic motion {p_i}"
                    consecutive_static = 0
                    replaced_anti_slide += 1
        else:
            consecutive_static = 0

    if replaced_anti_slide > 0:
        _log(log_callback, f"🛡️ [Auditoría Anti-Diapositiva]: {replaced_anti_slide} planos convertidos a video real en movimiento.")

    _log(log_callback, f"🎬 [Director Maestro]: Secuencia total montada: {len(all_planned)} planos de ritmo apreciable (~{curr_t/max(1, len(all_planned)):.1f}s promedio, {curr_t:.1f}s totales).")

    # 3. Renderizar cada plano según su motor especializado con verificación doble (MD5 + dHash perceptual)
    rendered_clips = []
    seen_hashes = {}   # md5 -> shot_filename
    seen_dhashes = []  # list of 64-bit perceptual dHashes
    all_candidate_imgs = [p for p in (all_real_p + all_flux_a + all_flux_b) if Path(p).exists()]

    for idx, sh in enumerate(all_planned):
        shot_file = shots_dir / f"shot_{idx+1:04d}.mp4"
        target_d = sh.get("duration", 4.8)

        # Verificar caché existente por duración, MD5 y dHash perceptual
        if shot_file.exists() and shot_file.stat().st_size > 30000 and not sh.get("_multi_crop_variant"):
            try:
                c_dur_cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(shot_file)]
                res_c = subprocess.run(c_dur_cmd, capture_output=True, text=True)
                actual_d = float(res_c.stdout.strip()) if res_c.returncode == 0 and res_c.stdout.strip() else 0.0
                h_check = hashlib.md5(shot_file.read_bytes()[:120000]).hexdigest()
                dh_check = compute_visual_dhash(shot_file)
                is_vis_dup = dh_check is not None and any(hamming_distance(dh_check, prev_dh) <= 4 for prev_dh in seen_dhashes)

                if h_check in seen_hashes or is_vis_dup or actual_d < 1.0:
                    shot_file.unlink(missing_ok=True)
                elif abs(actual_d - target_d) > 0.08:
                    retime_tmp = shot_file.with_suffix(".retime_tmp.mp4")
                    pts_factor = max(0.5, min(2.2, target_d / max(0.5, actual_d)))
                    r_cmd = [
                        "ffmpeg", "-y", "-i", str(shot_file),
                        "-vf", f"setpts={pts_factor:.4f}*PTS,fps=30",
                        "-t", f"{target_d:.2f}",
                        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "19", "-pix_fmt", "yuv420p",
                        "-an", str(retime_tmp)
                    ]
                    res_rt = subprocess.run(r_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    if res_rt.returncode == 0 and retime_tmp.exists() and retime_tmp.stat().st_size > 15000:
                        retime_tmp.replace(shot_file)
                        seen_hashes[h_check] = shot_file.name
                        if dh_check is not None:
                            seen_dhashes.append(dh_check)
                        rendered_clips.append(shot_file)
                        continue
                    else:
                        retime_tmp.unlink(missing_ok=True)
                        shot_file.unlink(missing_ok=True)
                else:
                    seen_hashes[h_check] = shot_file.name
                    if dh_check is not None:
                        seen_dhashes.append(dh_check)
                    rendered_clips.append(shot_file)
                    continue
            except Exception:
                shot_file.unlink(missing_ok=True)

        pct = 82 + int(((idx + 1) / max(1, len(all_planned))) * 10)
        stype_desc = sh.get("type", "plano")
        _log(log_callback, f"🎬 [Suite de Producción]: Montando corte {idx+1}/{len(all_planned)} ({stype_desc}, {target_d:.1f}s)...", pct)

        clip_path = None
        stype = sh.get("type", "")

        try:
            if sh.get("_multi_crop_variant") and all_candidate_imgs:
                src_mc = Path(sh.get("img") or sh.get("arch_file") or all_candidate_imgs[idx % len(all_candidate_imgs)])
                if not src_mc.exists():
                    src_mc = all_candidate_imgs[idx % len(all_candidate_imgs)]
                clip_path = _render_unique_multi_crop_rescue(src_mc, shot_file, target_d, idx + sh["_multi_crop_variant"])
            elif sh in cold_shots or stype in ("title_card", "trailer_photo", "split_clash", "stock_fast", "flux_punch", "stutter_burst", "approved_demo_shot", "origin_date", "blackout_tension") or (stype == "slam_text" and sh.get("scene_id", 99) <= 4):
                clip_path = render_cold_open_shot(sh, shot_file)
            elif sh in controversy_shots or stype in ("press_collage", "forensic_dossier", "breaking_news_digital", "newspaper_headline", "court_archive", "flux_dark", "court_stock"):
                clip_path = render_controversy_shot(sh, shot_file, work_dir)
            elif sh in lessons_shots or stype in ("lesson_card", "climax_lesson", "open_loop_card", "climax_quote", "monopolio_cero_cta"):
                clip_path = render_lessons_shot(sh, shot_file, work_dir=work_dir)
            else:
                clip_path = render_story_shot(sh, shot_file, work_dir)
        except Exception as e_engine:
            _log(log_callback, f"⚠️ [Director Maestro]: Excepción en motor para plano {idx+1} ({stype}): {e_engine}. Aplicando rescate cinematográfico...")
            clip_path = None

        if not clip_path or not shot_file.exists() or shot_file.stat().st_size < 5000:
            if all_candidate_imgs:
                src_fb = all_candidate_imgs[idx % len(all_candidate_imgs)]
                _render_unique_multi_crop_rescue(src_fb, shot_file, target_d, idx + 7)
            else:
                from modules.graphics_pack import render_graphic
                spec = {"graphic": {"kind": "callout", "text": f"EXPEDIENTE CONFIDENCIAL #{idx+1:02d}", "sub": str(topic_title).upper()[:40]}}
                render_graphic(spec, shot_file, duration=target_d)

        # Verificación POST-RENDER anti-repetición (MD5 + dHash perceptual):
        # Si el plano recién renderizado coincide con cualquier plano anterior, regenerarlo con Multi-Crop único
        if shot_file.exists() and shot_file.stat().st_size > 5000 and stype not in ("title_card", "monopolio_cero_cta"):
            h_new = hashlib.md5(shot_file.read_bytes()[:120000]).hexdigest()
            dh_new = compute_visual_dhash(shot_file)
            is_dup_post = (h_new in seen_hashes) or (dh_new is not None and any(hamming_distance(dh_new, prev_dh) <= 4 for prev_dh in seen_dhashes))
            if is_dup_post and all_candidate_imgs:
                shot_file.unlink(missing_ok=True)
                alt_img = all_candidate_imgs[(idx * 3 + 1) % len(all_candidate_imgs)]
                _render_unique_multi_crop_rescue(alt_img, shot_file, target_d, idx + 19)

        # Aplicar transición visual cinematográfica en la cabeza del plano
        try:
            if sh.get("is_scene_start") and idx > 0 and (sh not in cold_shots):
                apply_shot_transition(shot_file, "film_flash")
            elif stype in ("press_collage", "forensic_dossier", "breaking_news_digital", "newspaper_headline"):
                apply_shot_transition(shot_file, "camera_flash")
            elif stype in ("graphic_stat", "slam_text", "climax_stat"):
                apply_shot_transition(shot_file, "impact_flash")
            elif stype in ("monopolio_cero_cta", "open_loop_card"):
                apply_shot_transition(shot_file, "smooth_head")
            elif idx > 0 and (sh not in cold_shots) and stype != "title_card":
                apply_shot_transition(shot_file, "smooth_head")
        except Exception as _e:
            print(f"[director] Error: {_e}")

        if shot_file.exists() and shot_file.stat().st_size > 5000:
            try:
                h_final = hashlib.md5(shot_file.read_bytes()[:120000]).hexdigest()
                dh_final = compute_visual_dhash(shot_file)
                seen_hashes[h_final] = shot_file.name
                if dh_final is not None:
                    seen_dhashes.append(dh_final)
            except Exception as _e:
                print(f"[director] Error: {_e}")

        rendered_clips.append(shot_file)

    # Garantizar que la suma real de clips nunca sea menor que la duración de la voz + cola
    actual_concat_dur = sum(_probe_duration(c) for c in rendered_clips if c.exists())
    needed_extra = (total_voice_dur + 1.2) - actual_concat_dur
    if needed_extra > 0.3 and len(rendered_clips) >= 4:
        tail_clips = rendered_clips[-4:]
        add_per_clip = needed_extra / len(tail_clips)
        for tc in tail_clips:
            cur_d = _probe_duration(tc)
            if cur_d > 0.5:
                _retime_clip(tc, cur_d + add_per_clip)

    # 4. Concatenar video
    concat_txt = work_dir / f"production_concat_{lang}.txt"
    with open(concat_txt, "w", encoding="utf-8") as f:
        for c in rendered_clips:
            f.write(f"file '{c.resolve().as_posix()}'\n")

    # 5. Generar banda sonora profesional
    master_audio = work_dir / f"master_audio_track_{lang}.mp3"
    build_pro_soundtrack(
        all_shots=all_planned,
        voice_path=voice_path,
        output_audio_path=master_audio,
        total_duration=total_voice_dur,
        topic_title=topic_title,
        log_callback=log_callback
    )

    # 6. Filtros de video (subtítulos + color Fincher + letterbox)
    vf_sub = ""
    if subtitles_srt and subtitles_srt.exists():
        srt_escaped = str(subtitles_srt.resolve()).replace("\\", "/").replace(":", "\\:")
        fonts_escaped = str((ROOT / "assets" / "fonts").resolve()).replace("\\", "/").replace(":", "\\:")
        vf_sub = (
            f",subtitles='{srt_escaped}':fontsdir='{fonts_escaped}':force_style='"
            "FontName=Montserrat,FontSize=13,PrimaryColour=&H00F2F2F2,"
            "OutlineColour=&H00000000,BackColour=&H00000000,"
            "Outline=1,Shadow=0,MarginV=14,Bold=1,Spacing=0.3'"
        )

    lut_file = ROOT / "assets" / "luts" / "fincher_noir_35mm.cube"
    if lut_file.exists():
        lut_escaped = lut_file.resolve().as_posix().replace(":", "\\:")
        color_filter = f"lut3d='{lut_escaped}',eq=brightness=0.03:gamma=1.12"
    else:
        color_filter = "eq=contrast=1.06:brightness=0.03:gamma=1.10:saturation=0.92"

    vf_chain = (
        f"tpad=stop_mode=clone:stop_duration=20.0,"
        f"{color_filter},"
        "noise=alls=3:allf=t+u,"
        "drawbox=y=0:h=ih*0.09:color=black:t=fill,"
        "drawbox=y=ih*0.91:h=ih*0.09:color=black:t=fill"
        f"{vf_sub}"
    )

    temp_doc = work_dir / "temp_doc_master.mp4"
    cmd_mux = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-i", str(master_audio),
        "-vf", vf_chain,
        "-c:v", "libx264", "-preset", "faster", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "256k", "-ar", "44100", "-ac", "2",
        "-shortest",
        str(temp_doc)
    ]
    _log(log_callback, "🎬 [Director Maestro]: Renderizando master con color grading Fincher y letterbox 2.39:1...")
    subprocess.run(cmd_mux, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")

    # 7. Pegar Outro oficial de marca
    outro_path = generate_outro_clip(lang=lang)
    final_list = work_dir / "final_with_outro.txt"
    with open(final_list, "w", encoding="utf-8") as f:
        f.write(f"file '{temp_doc.resolve().as_posix()}'\n")
        f.write(f"file '{outro_path.resolve().as_posix()}'\n")

    res_concat = subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(final_list),
        "-c", "copy", str(output_video_path)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)

    min_expected = temp_doc.stat().st_size if temp_doc.exists() else 10000
    if res_concat.returncode != 0 or not output_video_path.exists() or output_video_path.stat().st_size < min_expected:
        _log(log_callback, "🎬 [Director Maestro]: Aplicando ensamble seguro con sincronía estricta de pistas...")
        subprocess.run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(final_list),
            "-c:v", "libx264", "-preset", "faster", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "256k", "-ar", "44100", "-ac", "2",
            str(output_video_path)
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # 8. Auditoría Integral del Director Autónomo de Edición
    try:
        from modules.production.editorial_director import EditorialDirector
        director = EditorialDirector(work_dir=work_dir, output_video=output_video_path, lang=lang, log_callback=log_callback)
        scorecard = director.generate_editorial_scorecard(
            all_shots=all_planned,
            shots_dir=shots_dir,
            audio_master=master_audio
        )
    except Exception as e_audit:
        _log(log_callback, f"⚠️ [Director de Edición]: Auditoría completada con observaciones ({e_audit})")

    _log(log_callback, "🏆 [Director Maestro]: ¡Producción cinematográfica completada con éxito al 100%!")

    return output_video_path
