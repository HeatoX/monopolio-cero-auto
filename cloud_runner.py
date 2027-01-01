"""
Orquestador Cloud 100% Autónomo para MONOPOLIO CERO (@MONOPOLIOCERO).

Ejecuta el motor editorial completo en modo $0 (sin gastar ElevenLabs/Runway/Replicate):
1. Activa bypass instantáneo hacia Gemini 2.5 Flash Human TTS ('Orus') y B-roll HD auditado.
2. Selecciona un tema inédito del catálogo de negocios/poder global con memoria anti-repetición.
3. Produce Short vertical (9:16) o Documental Largo (16:9).
4. Publica automáticamente en YouTube (@MONOPOLIOCERO) vía modules/youtube_uploader.py.
5. Envía el video + enlace de YouTube + ficha de publicación a Telegram.

Uso:
    python cloud_runner.py --mode short --upload-youtube
    python cloud_runner.py --mode largo --upload-youtube
"""

from __future__ import annotations

import argparse
import datetime
import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s", datefmt="%H:%M:%S")
logger = logging.getLogger("MonopolioCero.CloudRunner")

STATE_FILE = ROOT / "brain" / "cloud_rotation_state.json"

SEED_TOPICS: List[str] = [
    "Cómo BlackRock controla más dinero que el PIB de casi todos los países del planeta",
    "El secreto oscuro de Luxottica: el monopolio invisible detrás del 80% de las gafas del mundo",
    "Por qué De Beers escondió millones de diamantes para inventar su escasez",
    "ASML: la única empresa en la Tierra capaz de fabricar los chips más avanzados",
    "Cómo Boeing sacrificó su ingeniería de élite por Wall Street y perdió el cielo",
    "El imperio silencioso de Cargill: la familia privada que controla la comida global",
    "Por qué Kodak inventó la cámara digital en 1975 y la enterró para proteger su monopolio",
    "Cómo Nvidia pasó de tarjetas para videojuegos a controlar el futuro de la inteligencia artificial",
    "El colapso de Enron: el fraude financiero más sofisticado de la historia moderna",
    "Cómo Visa y Mastercard construyeron el peaje invisible del dinero mundial",
    "El cártel de las bombillas Phoebus: el pacto secreto que inventó la obsolescencia programada",
    "Cómo TSMC se convirtió en el escudo de silicio más estratégico del planeta",
]


def _load_state() -> Dict[str, Any]:
    if STATE_FILE.is_file():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"used_topics": [], "history": []}


def _save_state(state: Dict[str, Any]) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    state["history"] = state.get("history", [])[-300:]
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def _extract_topic_title(item: Any) -> str:
    if isinstance(item, dict):
        for k in ("title_es", "title", "titulo", "topic"):
            val = str(item.get(k) or "").strip()
            if val:
                return val
        return ""
    return str(item or "").strip()


def _is_topic_duplicate(candidate: str, existing_list: List[str]) -> bool:
    """Detecta duplicados exactos o semánticos (>=2 palabras clave significativas compartidas) contra YouTube y estado."""
    import re as _re
    import unicodedata as _ud
    stop = {
        "como", "para", "sobre", "desde", "hasta", "entre", "contra", "hacia", "segun", "donde",
        "cuando", "porque", "quien", "cual", "este", "esta", "estos", "estas", "todo", "toda",
        "todos", "mundo", "historia", "secreto", "secretos", "oculto", "oculta", "poder", "dinero",
        "empresa", "empresas", "monopolio", "cero", "investigacion", "profunda", "sapiens", "anos",
        "millones", "billones", "mas", "del", "las", "los", "una", "uno", "con", "sin", "por", "que",
    }
    def _tokens(s: str) -> set[str]:
        norm = _ud.normalize("NFKD", (s or "").lower()).encode("ascii", "ignore").decode("ascii")
        return {w for w in _re.findall(r"[a-z0-9]{4,}", norm) if w not in stop}

    c_low = (candidate or "").lower().strip()
    c_toks = _tokens(candidate)
    for ex in existing_list:
        e_low = (ex or "").lower().strip()
        if not e_low:
            continue
        if c_low == e_low or c_low in e_low or e_low in c_low:
            return True
        e_toks = _tokens(ex)
        if c_toks and e_toks:
            shared = c_toks & e_toks
            if len(shared) >= 2 and (len(shared) / min(len(c_toks), len(e_toks))) >= 0.45:
                return True
    return False


def _pick_fresh_topic(state: Dict[str, Any], panel: str = "monopolio") -> str:
    """Elige un tema 100% inédito del panel 'monopolio' (224+ temas) o 'sapiens' (42+ temas) sin repetir jamás."""
    import random
    import re as _re
    all_existing = list(state.get("used_topics", [])) + list(state.get("published_youtube_titles", []))
    used = {t.lower().strip() for t in all_existing}
    # También extraer núcleos de temas usados para bloquear variantes casi idénticas (ej. "Investigación profunda: ...")
    used_cores = {
        _re.sub(r"^investigaci[oó]n\s+profunda\s*\([^)]*\)\s*:\s*", "", u).strip()
        for u in used
    }
    candidates: List[str] = []

    if panel == "sapiens":
        try:
            from modules.topic_catalog_sapiens import get_sapiens_catalog_topics
            for item in get_sapiens_catalog_topics():
                t = _extract_topic_title(item)
                if t and t not in candidates:
                    candidates.append(t)
        except Exception as exc:
            logger.warning("Error cargando catálogo sapiens: %s", exc)
    else:
        try:
            from modules.topic_catalog import get_all_catalog_topics
            for item in get_all_catalog_topics():
                t = _extract_topic_title(item)
                if t and t not in candidates:
                    candidates.append(t)
        except Exception as exc:
            logger.warning("Error cargando catálogo monopolio: %s", exc)
        for seed_t in SEED_TOPICS:
            if seed_t not in candidates:
                candidates.append(seed_t)

    unused = [
        c for c in candidates
        if c.lower().strip() not in used
        and c.lower().strip() not in used_cores
        and not _is_topic_duplicate(c, all_existing)
    ]
    # Filtrar también temas que colisionen con documentales previos en la BD brain/
    try:
        from modules.brain import check_topic_similarity
        non_colliding = [c for c in unused if not check_topic_similarity(c)[0]]
        if non_colliding:
            unused = non_colliding
    except Exception:
        pass

    logger.info("📚 [Catálogo %s] Total: %d | Inéditos disponibles: %d", panel.upper(), len(candidates), len(unused))
    if unused:
        try:
            from modules.monopolio_growth_analyst import classify_power_pillar, load_monopolio_insights
            weights = (load_monopolio_insights() or {}).get("pillar_weights") or {}
            if weights:
                pool = unused[:60]
                w_list = [float(weights.get(classify_power_pillar(c), 1.0)) for c in pool]
                return random.choices(pool, weights=w_list, k=1)[0]
        except Exception:
            pass
        try:
            _gb_p = ROOT / "brain" / "growth_brain.json"
            if _gb_p.is_file():
                _rec = json.loads(_gb_p.read_text(encoding="utf-8")).get("ai_recommendations") or {}
                _win = {w.lower() for s in (_rec.get("topics_to_double_down") or []) for w in _re.findall(r"[a-zA-Záéíóúñ]{4,}", str(s))}
                _bad = {w.lower() for s in (_rec.get("angles_to_avoid") or []) for w in _re.findall(r"[a-zA-Záéíóúñ]{4,}", str(s))}
                if _win or _bad:
                    scored = [(max(0.2, 1.0 + 2.2 * len({w.lower() for w in _re.findall(r"[a-zA-Záéíóúñ]{4,}", t)} & _win) - 0.8 * len({w.lower() for w in _re.findall(r"[a-zA-Záéíóúñ]{4,}", t)} & _bad)), t) for t in unused]
                    scored.sort(key=lambda x: x[0], reverse=True)
                    top = scored[:8]
                    return random.choices([x[1] for x in top], weights=[x[0] for x in top], k=1)[0]
        except Exception:
            pass
        return random.choice(unused[:30])

    # Si algún día se agotan todos los temas del catálogo, generar 1 tema 100% nuevo con Gemini (nunca repetir)
    try:
        from modules.script import generate_gemini_content
        niche = "ciencia extrema, física, astronomía o misterios tecnológicos reales" if panel == "sapiens" else "monopolios ocultos, finanzas globales, poder corporativo o fraudes empresariales reales"
        avoid = ", ".join(list(used)[-20:])
        resp = generate_gemini_content(
            contents=f"Propón 1 único título viral en español (máx 90 caracteres, sin comillas) sobre {niche}. NO repitas ninguno de estos temas ya publicados: {avoid}",
            temperature=0.95,
            timeout=30.0,
        )
        fresh = (getattr(resp, "text", "") or "").strip().splitlines()[0].strip("\"' -•*")
        if len(fresh) >= 15 and fresh.lower() not in used:
            return fresh
    except Exception as exc:
        logger.warning("Fallback generador dinámico Gemini falló: %s", exc)

    return f"Secreto corporativo inédito ({panel}) #{len(used) + 1}"


def _activate_free_cloud_bypass() -> None:
    """Evita intentar ElevenLabs/Runway/Replicate sin saldo: salta directo a Gemini Human TTS (Orus) y B-roll HD."""
    if os.getenv("FREE_CLOUD_MODE", "1").strip() in {"1", "true", "yes"}:
        os.environ["ELEVENLABS_API_KEY"] = ""
        os.environ["RUNWAY_API_KEY"] = ""
        os.environ["REPLICATE_API_TOKEN"] = ""
        try:
            from modules.voice import ElevenLabsQuotaManager
            ElevenLabsQuotaManager.mark_quota_exceeded("FREE_CLOUD_MODE_ACTIVE")
            logger.info("✅ Modo $0 activo: bypass directo a Gemini 2.5 Flash Human TTS (Orus) + B-roll HD.")
        except Exception as exc:
            logger.debug("Bypass ElevenLabsQuotaManager omitido: %s", exc)


def _notify_telegram(
    folder: Path,
    yt_result: Optional[Dict[str, Any]],
    topic: str,
    is_short: bool,
    tiktok_result: Optional[Dict[str, Any]] = None,
) -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return

    import requests
    video_file = (folder / "SHORT.mp4") if is_short else (folder / "VIDEO.mp4")
    yt_url = (yt_result or {}).get("url") or ""
    tt_msg = (tiktok_result or {}).get("message") if (tiktok_result or {}).get("status") == "ok" else ""
    tt_cap = (tiktok_result or {}).get("caption") or ""
    fmt = "SHORT 9:16" if is_short else "DOCUMENTAL 16:9"
    caption = (
        f"🎬 MONOPOLIO CERO — {fmt}\n\n"
        f"📌 Tema: {topic}\n"
        + (f"🚀 YouTube: {yt_url}\n" if yt_url else "")
        + (f"🎵 TikTok: {tt_msg}\n" if tt_msg else "")
        + (f"\n📝 Copy + Hashtags:\n{tt_cap[:550]}\n" if tt_cap else "")
    )[:1000]

    api = f"https://api.telegram.org/bot{token}"
    tmp_compressed: Optional[Path] = None
    try:
        import subprocess, time as _t
        upload_file = video_file
        if video_file.is_file() and (video_file.stat().st_size / (1024 * 1024)) > 30.0:
            tmp_compressed = folder / "_tg_upload.mp4"
            try:
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-loglevel", "error", "-i", str(video_file),
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "25",
                        "-maxrate", "3200k", "-bufsize", "6400k",
                        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
                        str(tmp_compressed),
                    ],
                    check=True, timeout=180,
                )
                if tmp_compressed.is_file() and tmp_compressed.stat().st_size > 20000:
                    upload_file = tmp_compressed
            except Exception as c_exc:
                logger.warning("Compresión rápida para Telegram omitida (%s), usando original...", c_exc)
                upload_file = video_file

        sent_video = False
        if upload_file.is_file() and (upload_file.stat().st_size / (1024 * 1024)) <= 49.0:
            for att, wait_s in enumerate((0, 4, 8), start=1):
                if wait_s:
                    _t.sleep(wait_s)
                try:
                    with open(upload_file, "rb") as vf:
                        requests.post(
                            f"{api}/sendVideo",
                            data={"chat_id": chat_id, "caption": caption, "supports_streaming": "true"},
                            files={"video": (video_file.name, vf, "video/mp4")},
                            headers={"Connection": "close"},
                            timeout=(20, 180),
                        ).raise_for_status()
                    sent_video = True
                    break
                except Exception as v_exc:
                    logger.warning("sendVideo intento %d/3 falló (%s)", att, v_exc)

        if not sent_video:
            for att, wait_s in enumerate((0, 3, 6), start=1):
                if wait_s:
                    _t.sleep(wait_s)
                try:
                    requests.post(
                        f"{api}/sendMessage",
                        json={"chat_id": chat_id, "text": caption},
                        headers={"Connection": "close"},
                        timeout=(15, 30),
                    ).raise_for_status()
                    sent_video = True
                    break
                except Exception as m_exc:
                    logger.warning("sendMessage intento %d/3 falló (%s)", att, m_exc)
        if sent_video:
            logger.info("✅ Notificación enviada a Telegram.")
        else:
            logger.warning("Error enviando notificación a Telegram tras 3 intentos.")
    except Exception as exc:
        logger.warning("Error enviando notificación a Telegram: %s", exc)
    finally:
        if tmp_compressed and tmp_compressed.is_file():
            try:
                tmp_compressed.unlink(missing_ok=True)
            except Exception:
                pass


def _find_latest_output_folder(before_set: set[Path], is_short: bool) -> Optional[Path]:
    base = ROOT / "LISTOS_PARA_SUBIR" / "ES"
    if not base.is_dir():
        return None
    target_name = "SHORT.mp4" if is_short else "VIDEO.mp4"
    new_dirs = [p for p in base.iterdir() if p.is_dir() and p not in before_set and (p / target_name).is_file()]
    if new_dirs:
        return max(new_dirs, key=lambda p: p.stat().st_mtime)
    all_dirs = [p for p in base.iterdir() if p.is_dir() and (p / target_name).is_file()]
    return max(all_dirs, key=lambda p: p.stat().st_mtime) if all_dirs else None


def main() -> None:
    parser = argparse.ArgumentParser(description="Monopolio Cero — Cloud Autonomous Runner ($0)")
    parser.add_argument("--mode", choices=["short", "largo"], default="short")
    parser.add_argument("--panel", choices=["auto", "monopolio", "sapiens"], default="auto")
    parser.add_argument("--count", type=str, default="1", help="1 o 2 Shorts")
    parser.add_argument("--topic", type=str, default="")
    parser.add_argument("--upload-youtube", action="store_true")
    parser.add_argument("--tiktok-only", action="store_true", help="Publicar solo en TikTok + Telegram (sin subir a YouTube)")
    parser.add_argument("--privacy", type=str, default=os.getenv("YOUTUBE_PRIVACY", "public"))
    parser.add_argument("--analyze-only", action="store_true")
    args = parser.parse_args()

    # Bot Analista Semanal automático (Finanzas & Poder)
    try:
        from modules.monopolio_growth_analyst import run_monopolio_growth_analysis, should_run_weekly_analysis
        if args.analyze_only:
            run_monopolio_growth_analysis(notify_telegram=True)
            return
        if args.upload_youtube and should_run_weekly_analysis():
            run_monopolio_growth_analysis(notify_telegram=True)
    except Exception:
        pass

    # Bot Analista Semanal de TikTok (métricas reales Display API v2)
    try:
        from modules.tiktok_growth_analyst import run_tiktok_growth_analysis, should_run_weekly_tiktok_analysis
        if args.upload_youtube and should_run_weekly_tiktok_analysis():
            run_tiktok_growth_analysis(notify_telegram=True)
    except Exception:
        pass

    t0 = time.time()
    _activate_free_cloud_bypass()

    state = _load_state()
    is_short = args.mode == "short"

    panels_to_run: List[str]
    if args.panel != "auto":
        panels_to_run = [args.panel]
    elif is_short:
        panels_to_run = ["monopolio"] if (args.topic.strip() or args.count.strip() == "1") else ["monopolio", "sapiens"]
    else:
        weekday = datetime.date.today().weekday()
        panels_to_run = ["sapiens"] if weekday == 3 else ["monopolio"]
    logger.info("📈 [Monopolio Cero] Paneles a ejecutar hoy (%s): %s", args.mode.upper(), panels_to_run)

    es_dir = ROOT / "LISTOS_PARA_SUBIR" / "ES"
    es_dir.mkdir(parents=True, exist_ok=True)

    for iter_idx, panel in enumerate(panels_to_run, start=1):
        topic = args.topic.strip() or _pick_fresh_topic(state, panel=panel)
        before_dirs = {p for p in es_dir.iterdir() if p.is_dir()}
        logger.info("🎬 Iniciando MONOPOLIO CERO [%s %d/%d | %s]: %s", args.mode.upper(), iter_idx, len(panels_to_run), panel.upper(), topic)

        out_folder: Optional[Path] = None
        if is_short:
            from modules.shorts import generate_independent_short
            slug = f"short_{panel}_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}_{iter_idx}"
            out_folder = es_dir / slug
            generate_independent_short(topic, out_folder, lang="es")
        else:
            import run as mc_run
            ns = argparse.Namespace(tema=topic, idioma="es", solo_es=True, preview=False, estilo=panel)
            mc_run.cmd_largo(ns)
            out_folder = _find_latest_output_folder(before_dirs, is_short=False)

        if not out_folder or not out_folder.is_dir():
            out_folder = _find_latest_output_folder(before_dirs, is_short=is_short)

        if not out_folder:
            raise RuntimeError("No se encontró la carpeta de video generada en LISTOS_PARA_SUBIR/ES")

        yt_res: Optional[Dict[str, Any]] = None
        tok_path = ROOT / "brain" / "youtube_token.json"
        if args.tiktok_only:
            logger.info("🎵 Modo --tiktok-only activo: omitiendo subida a YouTube.")
        elif args.upload_youtube and tok_path.is_file() and tok_path.stat().st_size > 20:
            from modules.youtube_uploader import auto_publish_from_folder
            yt_res = auto_publish_from_folder(str(out_folder), lang="es", privacy=args.privacy, fallback_title=topic)
            logger.info("🚀 Resultado YouTube: %s", yt_res)
            if not yt_res or not yt_res.get("url"):
                raise RuntimeError(f"Fallo publicando en YouTube (@MONOPOLIOCERO): {yt_res}")
        elif args.upload_youtube:
            logger.info("ℹ️ Sin token OAuth de @MONOPOLIOCERO aún: video enviado a Telegram listo para subir.")

        # Publicación automática en TikTok (solo Shorts 9:16 si existe brain/tiktok_token.json)
        tt_res: Optional[Dict[str, Any]] = None
        if is_short and (args.upload_youtube or args.tiktok_only):
            try:
                from modules.tiktok_uploader import auto_publish_short_to_tiktok
                tt_res = auto_publish_short_to_tiktok(out_folder, topic=topic)
                if tt_res.get("status") != "skipped":
                    logger.info("🎵 Resultado TikTok: %s", tt_res)
                if args.tiktok_only and tt_res.get("status") != "ok":
                    logger.warning("TikTok falló en --tiktok-only; entregando MP4 a Telegram para publicación manual: %s", tt_res)
            except Exception as tt_err:
                tt_res = {"status": "error", "message": str(tt_err)}
                if args.tiktok_only:
                    logger.warning("TikTok falló en --tiktok-only; entregando MP4 a Telegram para publicación manual: %s", tt_err)
                else:
                    logger.warning("TikTok omitido por error no bloqueante: %s", tt_err)

        _notify_telegram(out_folder, yt_res, topic, is_short=is_short, tiktok_result=tt_res)

        state.setdefault("used_topics", []).append(topic)
        state.setdefault("history", []).append({
            "date": datetime.datetime.now().isoformat(timespec="seconds"),
            "mode": args.mode,
            "panel": panel,
            "topic": topic,
            "youtube": (yt_res or {}).get("url", ""),
        })
        _save_state(state)

    logger.info("✨ Monopolio Cero completado (%d video(s)) en %.1fs", len(panels_to_run), time.time() - t0)


if __name__ == "__main__":
    main()
