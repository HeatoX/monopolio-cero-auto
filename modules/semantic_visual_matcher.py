"""Motor de Indexación Visual Multimodal y Emparejamiento Semántico por Timestamps (Estilo OpenMontage / MoneyPrinterV2).

Resuelve de raíz el problema de imágenes/videos que no coinciden con la narración:
1. Inspecciona visualmente (OpenCV + Gemini Vision en lotes de grilla 4x4) TODOS los videos e imágenes descargados.
2. Expulsa automáticamente cualquier archivo inservible (marcas de agua CBS/CNN/FOX/AP, videojuegos, juguetes a escala,
   marcas equivocadas como BMW/Mercedes/Corvette, grifos de baño, pinturas religiosas, pantallas negras o barras 4:3).
3. Etiqueta semánticamente cada archivo válido con lo que REALMENTE se ve en los píxeles (ej: 'enzo ferrari', 'ferruccio lamborghini',
   'tractor', 'embrague/motor', 'ferrari 250 gto', 'lamborghini miura', 'lamborghini 350 gt', 'pit stop f1', 'fábrica').
4. Cruza los subtítulos SRT con timestamps de Whisper frase por frase para asignar a cada segundo del documental (y del Tráiler Cold Open)
   el video o fotografía real que corresponde exactamente a lo que el narrador está diciendo en ese instante.
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Any, Optional
import cv2
import numpy as np


def _extract_mid_frame(path: Path) -> Optional[np.ndarray]:
    """Extrae el fotograma central de un video o carga una imagen con OpenCV."""
    try:
        if path.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv"):
            cap = cv2.VideoCapture(str(path))
            tf = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            if tf > 4:
                cap.set(cv2.CAP_PROP_POS_FRAMES, tf // 2)
            ok, fr = cap.read()
            cap.release()
            return fr if ok else None
        else:
            return cv2.imread(str(path))
    except Exception:
        return None


def audit_and_index_visual_pool(
    work_dir: Path,
    topic_title: str,
    candidate_videos: List[Path],
    candidate_photos: List[Path],
    force_refresh: bool = False,
    log_callback=print,
) -> Dict[str, Any]:
    """Audita con OpenCV + Gemini Vision (en hojas de contacto 4x4) todos los videos y fotos candidatos.
    Elimina de disco los archivos rechazados y devuelve un catálogo indexado semánticamente."""
    cache_file = work_dir / "semantic_visual_catalog.json"
    all_files = [Path(p) for p in (candidate_videos + candidate_photos) if p and Path(p).exists()]

    if cache_file.exists() and not force_refresh:
        try:
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            cached_map = cached.get("items", {})
            # Si al menos el 85% de los archivos actuales ya están indexados y siguen existiendo
            valid_cached = {k: v for k, v in cached_map.items() if (work_dir / k).exists() or Path(k).exists()}
            if len(valid_cached) >= max(10, int(len(all_files) * 0.85)):
                return cached
        except Exception:
            pass

    if log_callback:
        log_callback(f"🧠 [Semantic Visual Matcher]: Auditando e indexando {len(all_files)} archivos visuales con OpenCV + Gemini Vision...")

    # Paso 1: Filtro determinista OpenCV (pantallas negras, blancas, pillarbox 4:3, tokens prohibidos)
    banned_tokens = (
        "luca_ferrari", "deodato", "cmc_", "scale_model", "1_18", "toy",
        "signature", "firma", "placca", "cheese", "fresco", "biblical", "forza"
    )
    surviving_files: List[tuple[Path, np.ndarray]] = []
    purged_files = []

    for fpath in all_files:
        fn_low = fpath.name.lower()
        if any(bt in fn_low for bt in banned_tokens):
            purged_files.append((fpath.name, "token prohibido en nombre"))
            fpath.unlink(missing_ok=True)
            continue

        fr = _extract_mid_frame(fpath)
        if fr is None or fr.shape[0] < 220 or fr.shape[1] < 300:
            purged_files.append((fpath.name, "corrupto o baja resolución"))
            fpath.unlink(missing_ok=True)
            continue

        h, w = fr.shape[:2]
        gray = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        m_lum = float(gray.mean())
        s_lum = float(gray.std())
        if m_lum < 18.0 or m_lum > 230.0 or s_lum < 12.0:
            purged_files.append((fpath.name, f"luminancia inválida ({m_lum:.1f})"))
            fpath.unlink(missing_ok=True)
            continue

        bw = max(8, int(w * 0.11))
        if gray[:, :bw].mean() < 16.0 and gray[:, w - bw:].mean() < 16.0 and gray[:, int(w*0.25):int(w*0.75)].mean() > 38.0:
            purged_files.append((fpath.name, "barras laterales pillarbox 4:3"))
            fpath.unlink(missing_ok=True)
            continue

        surviving_files.append((fpath, fr))

    # Paso 2: Etiquetado y verificación semántica en lotes de 16 (hojas de contacto 4x4) con Gemini Vision
    items_catalog: Dict[str, Dict[str, Any]] = {}
    grids_dir = work_dir / "qa_keyframes"
    grids_dir.mkdir(parents=True, exist_ok=True)

    batch_size = 16
    for b_start in range(0, len(surviving_files), batch_size):
        batch = surviving_files[b_start:b_start + batch_size]
        cells = []
        for local_idx, (fp, fr) in enumerate(batch, 1):
            cell = cv2.resize(fr, (384, 216))
            cv2.rectangle(cell, (0, 0), (220, 30), (0, 0, 0), -1)
            cv2.putText(cell, f"#{local_idx} {fp.name[:20]}", (6, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (0, 255, 255), 1, cv2.LINE_AA)
            cells.append(cell)

        while len(cells) < 16:
            cells.append(np.zeros((216, 384, 3), dtype=np.uint8))

        grid_img = np.vstack([np.hstack(cells[r*4:(r+1)*4]) for r in range(4)])
        grid_path = grids_dir / f"semantic_batch_{b_start // batch_size + 1:02d}.jpg"
        cv2.imwrite(str(grid_path), grid_img, [int(cv2.IMWRITE_JPEG_QUALITY), 86])

        # Inferir tags base desde el nombre del archivo por si la API falla
        for local_idx, (fp, _) in enumerate(batch, 1):
            clean_stem = re.sub(r"^(commons_real_\d+_File_|portrait_\d+_)", "", fp.stem, flags=re.IGNORECASE)
            clean_stem = re.sub(r"[_\-]+", " ", clean_stem).lower()
            items_catalog[str(fp)] = {
                "name": fp.name,
                "path": str(fp),
                "kind": "video" if fp.suffix.lower() == ".mp4" else "photo",
                "valid": True,
                "subject": clean_stem,
                "tags": [w for w in clean_stem.split() if len(w) >= 3],
            }

        try:
            from google.genai import types
            from modules.gemini_pool import get_active_gemini_client
            from modules.script import safe_json_loads

            client = get_active_gemini_client()
            prompt = (
                f"Eres un Editor Documental Forense catalogando {len(batch)} archivos visuales numerados #1 a #{len(batch)} "
                f"para el documental '{topic_title}'.\n"
                f"Para cada celda (#1 a #{len(batch)}), devuelve un JSON con la lista 'items':\n"
                f'{{"items": [{{"index": 1, "valid": true, "reason_if_invalid": "", "subject_es": "Ferrari 250 GTO rojo en pista", '
                f'"tags": ["ferrari", "250 gto", "auto deportivo", "rojo", "carreras", "1960s"]}}]}}\n'
                f"REGLAS ESTRICTAS DE RECHAZO (marca 'valid': false SI VES CUALQUIERA DE ESTOS):\n"
                f"1. Marcas de agua de TV/noticias (CBS, CNN, FOX, NBC, AP) o gráficos de otro youtuber.\n"
                f"2. Videojuegos (Forza, Gran Turismo) o webcams.\n"
                f"3. Otras marcas de autos que NO sean del tema (ej: BMW, Mercedes-Benz, Audi, Corvette en un video de Ferrari vs Lamborghini).\n"
                f"4. Objetos irrelevantes (grifos de baño, salas de estar modernas, modelos de juguete en una mesa, pinturas religiosas/bíblicas, etiquetas de queso, firmas en blanco, personas con trajes de moda en el pasto).\n"
                f"5. Pantallas negras o videos diminutos con enormes bordes."
            )
            resp = None
            for _m_name in ("gemini-2.5-flash-lite", "gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-2.5-flash", "gemini-3.5-flash"):
                try:
                    resp = client.models.generate_content(
                        model=_m_name,
                        contents=[
                            types.Part.from_bytes(data=grid_path.read_bytes(), mime_type="image/jpeg"),
                            prompt,
                        ],
                        config=types.GenerateContentConfig(temperature=0.1, response_mime_type="application/json"),
                    )
                    if resp and resp.text:
                        break
                except Exception:
                    continue
            parsed = safe_json_loads(resp.text) if resp and resp.text else None
            if isinstance(parsed, dict) and isinstance(parsed.get("items"), list):
                for entry in parsed["items"]:
                    idx_1 = int(entry.get("index", 0))
                    if 1 <= idx_1 <= len(batch):
                        fp = batch[idx_1 - 1][0]
                        is_val = bool(entry.get("valid", True))
                        if not is_val:
                            reason = entry.get("reason_if_invalid", "rechazado por visión")
                            purged_files.append((fp.name, reason))
                            items_catalog.pop(str(fp), None)
                            fp.unlink(missing_ok=True)
                        else:
                            subj = str(entry.get("subject_es", "")).strip()
                            tgs = [str(t).lower().strip() for t in entry.get("tags", []) if t]
                            items_catalog[str(fp)]["subject"] = subj or items_catalog[str(fp)]["subject"]
                            items_catalog[str(fp)]["tags"] = list(set(items_catalog[str(fp)]["tags"] + tgs))
        except Exception as e:
            if log_callback:
                log_callback(f"   ⚠️ [Semantic Visual Matcher]: Aviso en lote visión: {e}")

    if purged_files and log_callback:
        log_callback(f"🧹 [Semantic Visual Matcher]: {len(purged_files)} archivos defectuosos/irrelevantes eliminados automáticamente: {', '.join(x[0] for x in purged_files[:8])}")

    result_data = {
        "topic_title": topic_title,
        "purged_count": len(purged_files),
        "purged_files": [{"file": f, "reason": r} for f, r in purged_files],
        "valid_count": len(items_catalog),
        "items": items_catalog,
    }
    cache_file.write_text(json.dumps(result_data, ensure_ascii=False, indent=2), encoding="utf-8")
    return result_data


def match_asset_for_narration_window(
    narration_text: str,
    catalog: Dict[str, Any],
    used_paths: set,
    prefer_kind: str = "any",
) -> Optional[Path]:
    """Dado el texto exacto que el narrador pronuncia en ese intervalo de tiempo (de SUBTITULOS_ES.srt o escena),
    selecciona el archivo visual válido NO USADO cuyos tags/subject tengan mayor coincidencia semántica."""
    items = catalog.get("items", {})
    if not items:
        return None

    text_low = (narration_text or "").lower()
    # Mapa de expansión semántica Español -> Tags visuales
    concept_expansions = {
        "tractor": ["tractor", "farming", "agriculture", "campo", "agrícola", "maquinaria"],
        "embrague": ["clutch", "gear", "engine", "mechanic", "transmission", "motor", "taller", "piston", "welding"],
        "mecánic": ["mechanic", "engine", "gear", "workshop", "welding", "taller", "motor"],
        "fábrica": ["factory", "assembly", "welding", "industrial", "foundry", "maranello", "sant'agata"],
        "enzo": ["enzo", "ferrari", "founder", "portrait", "monza", "scuderia"],
        "ferruccio": ["ferruccio", "lamborghini", "founder", "portrait", "tractor"],
        "miura": ["miura", "lamborghini", "supercar", "1969", "yellow", "red", "coupe"],
        "350": ["350", "lamborghini", "gt", "1965", "coupe", "vintage"],
        "250": ["250", "gto", "ferrari", "1961", "1962", "red", "racing"],
        "carrera": ["racing", "race", "track", "pit stop", "circuit", "f1", "monza", "goodwood", "silverstone"],
        "pista": ["track", "racing", "circuit", "speed", "pit stop", "tarmac"],
        "velocidad": ["speed", "highway", "racing", "supercar", "exhaust", "tachometer"],
        "motor": ["engine", "v12", "piston", "exhaust", "mechanic", "tachometer"],
    }

    query_tokens = set(re.findall(r"[a-záéíóúüñ0-9]{3,}", text_low))
    expanded_tokens = set(query_tokens)
    for kw, syns in concept_expansions.items():
        if kw in text_low:
            expanded_tokens.update(syns)

    best_path = None
    best_score = -999.0

    for path_str, meta in items.items():
        if path_str in used_paths:
            continue
        p_obj = Path(path_str)
        if not p_obj.exists():
            continue

        kind = meta.get("kind", "photo")
        score = 0.0
        if prefer_kind == "video" and kind == "video":
            score += 6.0
        elif prefer_kind == "photo" and kind == "photo":
            score += 6.0

        haystack = (meta.get("subject", "") + " " + " ".join(meta.get("tags", [])) + " " + p_obj.name).lower()
        for tok in expanded_tokens:
            if tok in haystack:
                score += 4.0 if len(tok) >= 5 else 2.0

        # Bonificación por archivos de archivo real histórico (doc_archive / commons_real)
        if "doc_archive" in p_obj.name or "commons_real" in p_obj.name:
            score += 1.5

        if score > best_score:
            best_score = score
            best_path = p_obj

    if best_path:
        used_paths.add(str(best_path))
    return best_path
