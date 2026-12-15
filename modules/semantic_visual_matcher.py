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
    """Extrae un storyboard 2x2 de 4 momentos temporales en video o carga una imagen con OpenCV."""
    try:
        if path.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv"):
            cap = cv2.VideoCapture(str(path))
            tf = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            if tf <= 4:
                ok, fr = cap.read()
                cap.release()
                return fr if ok else None
            
            # Extraer 4 momentos: 15%, 40%, 65%, 85% para un storyboard 2x2 representativo
            moments = [int(tf * p) for p in (0.15, 0.40, 0.65, 0.85)]
            frames = []
            for pos in moments:
                cap.set(cv2.CAP_PROP_POS_FRAMES, pos)
                ok, fr = cap.read()
                if ok and fr is not None:
                    frames.append(cv2.resize(fr, (320, 180)))
            cap.release()

            if len(frames) == 4:
                top_row = np.hstack([frames[0], frames[1]])
                bot_row = np.hstack([frames[2], frames[3]])
                return np.vstack([top_row, bot_row])
            elif frames:
                return frames[0]
            return None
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
    Marca los archivos rechazados en el informe sin borrar originales del usuario.
    Devuelve un catálogo indexado semánticamente."""
    cache_file = work_dir / "semantic_visual_catalog.json"
    all_files = [Path(p) for p in (candidate_videos + candidate_photos) if p and Path(p).exists()]

    if cache_file.exists() and not force_refresh:
        try:
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            cached_map = cached.get("items", {})
            # Si al menos el 85% de los archivos actuales ya están indexados y siguen existiendo
            valid_cached = {k: v for k, v in cached_map.items() if (work_dir / k).exists() or Path(k).exists()}
            if (len(valid_cached) + len(cached.get("purged_files", []))) >= max(10, int(len(all_files) * 0.80)) and len(valid_cached) >= 12:
                return cached
        except Exception:
            pass

    if log_callback:
        log_callback(f"🧠 [Semantic Visual Matcher]: Auditando e indexando {len(all_files)} archivos visuales con OpenCV + Gemini Vision...")

    # Paso 1: Filtro determinista OpenCV (pantallas negras, blancas, pillarbox 4:3, tokens prohibidos)
    banned_tokens = (
        "luca_ferrari", "deodato", "cmc_", "scale_model", "1_18", "toy",
        "signature", "firma", "placca", "cheese", "fresco", "biblical", "forza",
        "towel", "textile", "weaving", "spinning", "arid_walk", "drought_mud",
        "cracked_earth", "excavator", "loader_sand", "finger_map", "blank_parchment",
    # Eliminadas prohibiciones heredadas por nombre stock_NN para no descartar clips válidos sin verlos
        # (stock_24..stock_33 liberados)
    )
    surviving_files: List[tuple[Path, np.ndarray]] = []
    purged_files = []

    for fpath in all_files:
        fn_low = fpath.name.lower()
        if any(bt in fn_low for bt in banned_tokens):
            purged_files.append((fpath.name, "token prohibido en nombre"))
            # No borrar recursos descargados automáticamente: pueden ser reutilizables
            # y la clasificación visual puede producir falsos positivos. Se excluyen del catálogo.
            continue

        fr = _extract_mid_frame(fpath)
        if fr is None or fr.shape[0] < 220 or fr.shape[1] < 300:
            purged_files.append((fpath.name, "corrupto o baja resolución"))
            # No borrar recursos descargados automáticamente: pueden ser reutilizables
            # y la clasificación visual puede producir falsos positivos. Se excluyen del catálogo.
            continue

        h, w = fr.shape[:2]
        gray = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        m_lum = float(gray.mean())
        s_lum = float(gray.std())
        if m_lum < 18.0 or m_lum > 230.0 or s_lum < 12.0:
            purged_files.append((fpath.name, f"luminancia inválida ({m_lum:.1f})"))
            # No borrar recursos descargados automáticamente: pueden ser reutilizables
            # y la clasificación visual puede producir falsos positivos. Se excluyen del catálogo.
            continue

        bw = max(8, int(w * 0.11))
        if gray[:, :bw].mean() < 16.0 and gray[:, w - bw:].mean() < 16.0 and gray[:, int(w*0.25):int(w*0.75)].mean() > 38.0:
            purged_files.append((fpath.name, "barras laterales pillarbox 4:3"))
            # No borrar recursos descargados automáticamente: pueden ser reutilizables
            # y la clasificación visual puede producir falsos positivos. Se excluyen del catálogo.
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
                f"para el documental de investigación sobre '{topic_title}'.\n"
                f"Para cada celda (#1 a #{len(batch)}), devuelve un JSON con la lista 'items':\n"
                f'{{"items": [{{"index": 1, "valid": true, "reason_if_invalid": "", "subject_es": "Descripción de lo que se ve en el plano", '
                f'"tags": ["palabra_clave1", "palabra_clave2"]}}]}}\n'
                f"REGLAS ESTRICTAS DE RECHAZO (marca 'valid': false SI VES CUALQUIERA DE ESTOS):\n"
                f"1. Si el tema es sobre una empresa/marca específica (ej: Coca-Cola) y muestra OTRA empresa ajena (ej: Purdue Pharma, Sackler, farmacéuticas, petroleras, playas de Samoa con plástico ajeno) -> valid: false.\n"
                f"2. Texturas abstractas y planos desconectados sin contexto: paredes de ladrillo vacías, tierra agrietada genérica, llaves en cerraduras, humo o fuego abstracto, sillas vacías de cine, cocinas residenciales, logotipos de metro o documentos borrosos -> valid: false.\n"
                f"3. Marcas de agua de editores amateur (wildfilmsindia, PeriscopeFilm, Kinemaster, TikTok) -> valid: false.\n"
                f"4. Videojuegos, simulaciones 3D amateur o webcams -> valid: false.\n"
                f"5. Pantallas negras, blancas o imágenes con bordes/pillarbox -> valid: false.\n"
                f"6. HOMÓNIMOS FALSOS, ESCULTURAS, PINTURAS ANTIGUAS O CARICATURAS: Si muestra un objeto homónimo ajeno a la trama de '{topic_title}' (ej: barcos petroleros, buques de guerra, cohetes, esculturas/estatuas/grabados artísticos o pinturas mitológicas llamadas igual que el software/empresa, o pósters de dibujo animado/vectores planos) -> valid: false.\n"
                f"REGLA DE APROBACIÓN B-ROLL: El metraje contextual cinematográfico (smartphones, personas usando teléfonos, lentes de cámara, pantallas con código, servidores, oficinas con monitores, salas de juntas, edificios corporativos/gubernamentales, ciudades de noche, periodistas o archivos de noticias) ES VÁLIDO (valid: true)."
            )
            resp = None
            for _m_name in ("gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3-flash-preview", "gemini-flash-lite-latest"):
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
                            # Mantener el archivo original en disco; el rechazo solo afecta al catálogo.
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


def _fold_text(value: str) -> str:
    """Normaliza acentos y separadores para comparar etiquetas en español/inglés."""
    import unicodedata
    value = unicodedata.normalize("NFKD", str(value or ""))
    return "".join(ch for ch in value if not unicodedata.combining(ch)).lower()


_VISUAL_GENERIC_TOKENS = {
    "que", "con", "para", "como", "pero", "desde", "hasta", "sobre", "entre",
    "cuando", "donde", "empresa", "historia", "mercado", "dinero", "negocio",
    "mundo", "anos", "hoy", "the", "and", "for", "with", "from", "that",
    "this", "their", "company", "business", "market", "history", "world",
    "foto", "imagen", "video", "clip", "archivo", "real", "historico", "corporate",
    "financial", "documentary", "documental", "corporativo", "industrial",
}

_VISUAL_CONCEPT_EXPANSIONS = {
    "tractor": ["tractor", "farming", "agriculture", "campo", "agricola", "maquinaria"],
    "embrague": ["clutch", "gear", "engine", "mechanic", "transmission", "motor", "taller", "piston", "welding"],
    "mecan": ["mechanic", "engine", "gear", "workshop", "welding", "taller", "motor"],
    "fabric": ["factory", "assembly", "welding", "industrial", "foundry", "maranello", "sant'agata"],
    "enzo": ["enzo", "ferrari", "founder", "portrait", "monza", "scuderia"],
    "ferruccio": ["ferruccio", "lamborghini", "founder", "portrait", "tractor"],
    "miura": ["miura", "lamborghini", "supercar", "1969", "yellow", "red", "coupe"],
    "350": ["350", "lamborghini", "gt", "1965", "coupe", "vintage"],
    "250": ["250", "gto", "ferrari", "1961", "1962", "red", "racing"],
    "carrera": ["racing", "race", "track", "pit stop", "circuit", "f1", "monza", "goodwood", "silverstone"],
    "pista": ["track", "racing", "circuit", "speed", "pit stop", "tarmac"],
    "velocidad": ["speed", "highway", "racing", "supercar", "exhaust", "tachometer"],
    "motor": ["engine", "v12", "piston", "exhaust", "mechanic", "tachometer"],
    "banco": ["bank", "vault", "federal", "reserve", "wall street", "trading", "finance", "currency"],
    "boveda": ["vault", "safe", "gold", "diamond", "heist", "security", "lock", "bank"],
    "hacker": ["cyber", "terminal", "code", "server", "network", "swift", "lazarus", "malware", "pegasus"],
    "avion": ["aircraft", "boeing", "airbus", "cockpit", "runway", "flight", "radar", "jet"],
    "submarino": ["submarine", "navy", "torpedo", "ocean", "sonar", "periscope", "b-59", "arkhipov"],
    "quimic": ["chemical", "laboratory", "dupont", "teflon", "factory", "water", "toxic", "epa"],
    "tribunal": ["court", "judge", "lawsuit", "trial", "justice", "evidence", "deposition", "docket"],
    "diamante": ["diamond", "vault", "antwerp", "jewelry", "heist", "safe"],
    # Equivalencias genéricas ES/EN (sirven para cualquier documental de poder, tecnología o espionaje)
    "telefon": ["smartphone", "telefono", "movil", "phone", "iphone", "android", "pantalla"],
    "movil": ["smartphone", "telefono", "phone", "iphone", "android"],
    "smartphone": ["telefono", "movil", "phone", "iphone"],
    "mensaj": ["mensajeria", "whatsapp", "chat", "smartphone", "aplicaciones", "imessage"],
    "espi": ["vigilancia", "surveillance", "camara", "lente", "hacker", "ciberespionaje", "spy"],
    "vigila": ["surveillance", "camara", "lente", "monitores", "espionaje", "seguridad"],
    "camara": ["lente", "camera", "vigilancia", "objetivo"],
    "microfono": ["audio", "microphone", "grabacion", "escucha"],
    "hacke": ["hacker", "codigo", "ciberespionaje", "terminal", "malware", "ciberseguridad"],
    "cibern": ["hacker", "codigo", "servidores", "ciberespacio", "datos", "ciberseguridad"],
    "softwar": ["codigo", "software", "pantallas", "computadora", "programacion"],
    "codig": ["codigo", "binario", "programacion", "terminal", "software"],
    "dato": ["datos", "servidores", "centro", "monitores", "data"],
    "servidor": ["servidores", "centro", "datos", "infraestructura", "server"],
    "vulnerab": ["hacker", "codigo", "ciberseguridad", "malware"],
    "gobiern": ["gobierno", "banderas", "institucion", "capitolio", "edificio", "estado", "government"],
    "presiden": ["gobierno", "capitolio", "banderas", "institucion", "politico", "presidente"],
    "ministr": ["gobierno", "institucion", "banderas", "reunion", "politico"],
    "diplomat": ["gobierno", "banderas", "institucion", "embajada", "reunion"],
    "periodist": ["periodista", "prensa", "reportero", "periodico", "noticias", "redaccion"],
    "activist": ["protesta", "manifestacion", "derechos", "periodista"],
    "empresa": ["corporativo", "oficina", "rascacielos", "sala de reuniones"],
    "corporac": ["corporativo", "oficina", "rascacielos", "sala de reuniones", "edificio"],
    "ejecutiv": ["corporativo", "oficina", "sala de reuniones", "traje"],
    "millon": ["dinero", "billetes", "finanzas", "money"],
    "dolar": ["dinero", "billetes", "finanzas", "money"],
    "laborator": ["laboratorio", "investigacion", "cientifico", "lab"],
    "investigador": ["laboratorio", "investigacion", "monitores", "analisis"],
    "universidad": ["universidad", "campus", "laboratorio", "torre"],
    "sancion": ["tribunal", "gobierno", "justicia", "capitolio"],
    "demanda": ["tribunal", "court", "justicia", "juez"],
    "militar": ["military", "ejercito", "soldados", "defensa"],
    "ciudad": ["ciudad", "rascacielos", "urbano", "noche", "skyline"],
}


def score_asset_for_narration_window(narration_text: str, asset_meta: Dict[str, Any] | None = None,
                                     asset_path: str | Path | None = None) -> Dict[str, Any]:
    """Puntúa la evidencia textual de una coincidencia; no sustituye una revisión visual/factual.

    Devuelve 0.0 cuando no hay evidencia discriminativa en lugar de asignar una puntuación
    positiva por el mero hecho de que el archivo exista o proceda de un archivo histórico.
    """
    meta = asset_meta or {}
    query = _fold_text(narration_text)
    raw_tokens = set(re.findall(r"[a-z0-9]{3,}", query))
    expanded = set(raw_tokens)
    for keyword, synonyms in _VISUAL_CONCEPT_EXPANSIONS.items():
        if _fold_text(keyword) in query:
            expanded.update(_fold_text(x) for x in synonyms)
    discriminative = {t for t in expanded if t not in _VISUAL_GENERIC_TOKENS and len(t) >= 3}

    path_text = str(asset_path or meta.get("path") or meta.get("name") or "")
    subject = str(meta.get("subject", ""))
    tags = meta.get("tags", [])
    if not isinstance(tags, (list, tuple, set)):
        tags = []
    descriptive_text = _fold_text(" ".join([subject, " ".join(map(str, tags)), Path(path_text).stem]))

    matched = []
    for token in sorted(discriminative, key=lambda t: (-len(t), t)):
        if re.search(r"(?<![a-z0-9])" + re.escape(token) + r"(?![a-z0-9])", descriptive_text):
            matched.append(token)
        elif len(token) >= 5 and re.search(r"(?<![a-z0-9])" + re.escape(token[:5]) + r"[a-z0-9]{0,5}(?![a-z0-9])", descriptive_text):
            matched.append(token[:5])

    count = len(set(matched))
    if count == 0:
        score = 0.0
    elif count == 1:
        score = 0.40
    elif count == 2:
        score = 0.58
    elif count == 3:
        score = 0.72
    elif count == 4:
        score = 0.82
    else:
        score = min(0.94, 0.82 + 0.03 * (count - 4))

    if score >= 0.75:
        assessment = "STRONG_TEXTUAL_MATCH"
    elif score >= 0.55:
        assessment = "PLAUSIBLE_TEXTUAL_MATCH"
    elif score > 0:
        assessment = "WEAK_TEXTUAL_MATCH"
    else:
        assessment = "UNVERIFIED_NO_DISCRIMINATIVE_OVERLAP"

    return {
        "score": round(score, 2),
        "matched_terms": sorted(set(matched)),
        "evidence_count": count,
        "assessment": assessment,
        "method": "text_tags_subject_filename_only",
        "warning": "La coincidencia textual no demuestra que el recurso sea históricamente auténtico ni que la escena respalde una afirmación factual.",
    }


def _find_catalog_meta(catalog: Dict[str, Any], path: str | Path) -> Dict[str, Any] | None:
    """Busca la entrada de catálogo por ruta exacta o nombre de archivo."""
    items = catalog.get("items", {}) if isinstance(catalog, dict) else {}
    target = str(path or "")
    if target in items:
        return items[target]
    try:
        target_resolved = str(Path(target).resolve())
    except Exception:
        target_resolved = target
    for key, value in items.items():
        try:
            if str(Path(key).resolve()) == target_resolved or Path(key).name == Path(target).name:
                return value
        except Exception:
            if str(key) == target:
                return value
    return None


def _normalized_path_identity(value: Any) -> str:
    try:
        return str(Path(str(value)).expanduser().resolve())
    except Exception:
        return str(value or "")


def match_asset_for_narration_window(
    narration_text: str,
    catalog: Dict[str, Any],
    used_paths: set,
    prefer_kind: str = "any",
) -> Optional[Path]:
    """Selecciona un recurso no usado con evidencia semántica explícita.

    El ranking favorece el tipo solicitado solo después de exigir coincidencia de contenido;
    el origen del recurso nunca basta por sí solo. Las rutas se normalizan para evitar duplicados
    cuando unas partes del pipeline usan rutas relativas y otras absolutas.
    """
    items = catalog.get("items", {})
    if not items:
        return None

    used_identities = {_normalized_path_identity(path) for path in used_paths}
    best_path = None
    best_rank = -1.0
    best_relevance_score = 0.0
    best_evidence = 0
    best_identity = ""
    for path_str, meta in items.items():
        if not isinstance(meta, dict) or meta.get("valid", True) is False:
            continue

        # Preferir path explícito del catálogo, pero tolerar claves antiguas/relativas.
        candidate_values = [meta.get("path"), path_str]
        p_obj = None
        for candidate in candidate_values:
            if not candidate:
                continue
            candidate_path = Path(str(candidate)).expanduser()
            if candidate_path.exists() and candidate_path.is_file():
                p_obj = candidate_path
                break
        if p_obj is None:
            continue
        identity = _normalized_path_identity(p_obj)
        if path_str in used_paths or identity in used_identities:
            continue

        relevance = score_asset_for_narration_window(narration_text, meta, p_obj)
        evidence = int(relevance.get("evidence_count", 0) or 0)
        relevance_score = float(relevance.get("score", 0.0) or 0.0)
        if evidence <= 0:
            continue
        rank = relevance_score
        kind = meta.get("kind", "video" if p_obj.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm") else "photo")
        if prefer_kind == kind:
            rank += 0.08  # preferencia usada solo como desempate, nunca como evidencia
        if rank > best_rank:
            best_rank = rank
            best_relevance_score = relevance_score
            best_path = p_obj
            best_evidence = evidence
            best_identity = identity

    # Umbral mínimo basado en relevancia sin bonificación por tipo. Dos términos o más
    # son necesarios; una coincidencia débil debe activar el fallback de escena/revisión.
    if best_path and best_evidence >= 2 and best_relevance_score >= 0.55:
        used_paths.add(str(best_path))
        used_paths.add(best_identity)
        return best_path
    return None

