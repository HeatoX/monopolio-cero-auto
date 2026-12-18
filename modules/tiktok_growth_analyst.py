"""Bot Analista de Crecimiento TikTok — MONOPOLIO CERO ($0).

Lee métricas reales de TikTok vía Display API v2 (`video.list`):
- Vistas, Likes, Comentarios y Compartidos por video.
- Calcula tasa viral ponderada (Shares x5 + Comments x3 + Likes x1) / Views.
- Fusiona los pesos ganadores con `brain/monopolio_growth_insights.json` para que
  los próximos Shorts prioricen automáticamente los pilares y temas que más explotan
  tanto en YouTube como en TikTok.
- Envía un reporte semanal limpio a Telegram.
"""

from __future__ import annotations

import datetime
import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, List

import requests

from modules.tiktok_uploader import get_valid_access_token

logger = logging.getLogger("MonopolioCero.TikTokGrowthAnalyst")

ROOT = Path(__file__).resolve().parents[1]
TIKTOK_INSIGHTS_FILE = ROOT / "brain" / "tiktok_growth_insights.json"
MONOPOLIO_INSIGHTS_FILE = ROOT / "brain" / "monopolio_growth_insights.json"
TIKTOK_VIDEO_LIST_URL = "https://open.tiktokapis.com/v2/video/list/?fields=id,title,create_time,view_count,like_count,comment_count,share_count"


def should_run_weekly_tiktok_analysis(min_days: int = 5) -> bool:
    if not TIKTOK_INSIGHTS_FILE.is_file():
        return True
    try:
        data = json.loads(TIKTOK_INSIGHTS_FILE.read_text(encoding="utf-8"))
        last = datetime.datetime.fromisoformat(data.get("updated_at", "2000-01-01"))
        return (datetime.datetime.now() - last).days >= min_days
    except Exception:
        return True


def _fetch_tiktok_videos(access_token: str, max_count: int = 20) -> List[Dict[str, Any]]:
    resp = requests.post(
        TIKTOK_VIDEO_LIST_URL,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        json={"max_count": max_count},
        timeout=25,
    )
    if resp.status_code != 200:
        logger.warning("[tiktok-analyst] API video.list devolvió %s: %s", resp.status_code, resp.text[:180])
        return []
    body = resp.json()
    return (body.get("data") or {}).get("videos") or []


def run_tiktok_growth_analysis(notify_telegram: bool = True) -> Dict[str, Any]:
    access_token = get_valid_access_token()
    if not access_token:
        return {"status": "skipped", "reason": "no_tiktok_token"}

    videos = _fetch_tiktok_videos(access_token, max_count=20)
    if not videos:
        return {"status": "empty", "videos_analyzed": 0}

    try:
        from modules.monopolio_growth_analyst import classify_power_pillar
    except Exception:
        classify_power_pillar = lambda _t: "monopolios_poder"  # noqa: E731

    pillar_scores: Dict[str, List[float]] = {}
    ranked: List[Dict[str, Any]] = []

    for v in videos:
        views = max(1, int(v.get("view_count") or 0))
        likes = int(v.get("like_count") or 0)
        comments = int(v.get("comment_count") or 0)
        shares = int(v.get("share_count") or 0)
        title = str(v.get("title") or "Sin título").strip()
        viral_score = round(((likes + comments * 3 + shares * 5) / views) * 100.0 + (views / 1000.0), 2)
        pillar = classify_power_pillar(title)
        pillar_scores.setdefault(pillar, []).append(viral_score)
        ranked.append({
            "id": v.get("id", ""),
            "title": title[:80],
            "pillar": pillar,
            "views": views,
            "likes": likes,
            "comments": comments,
            "shares": shares,
            "viral_score": viral_score,
        })

    ranked.sort(key=lambda x: x["viral_score"], reverse=True)
    avg_by_pillar = {p: round(sum(vals) / len(vals), 2) for p, vals in pillar_scores.items() if vals}
    global_avg = max(0.1, sum(avg_by_pillar.values()) / max(1, len(avg_by_pillar)))
    tiktok_weights = {p: round(max(0.5, min(2.5, sc / global_avg)), 2) for p, sc in avg_by_pillar.items()}

    report = {
        "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "videos_analyzed": len(ranked),
        "pillar_weights": tiktok_weights,
        "top_videos": ranked[:5],
    }
    TIKTOK_INSIGHTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    TIKTOK_INSIGHTS_FILE.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    # Fusionar pesos de TikTok (40%) con YouTube (60%) en monopolio_growth_insights.json
    try:
        mc_data = json.loads(MONOPOLIO_INSIGHTS_FILE.read_text(encoding="utf-8")) if MONOPOLIO_INSIGHTS_FILE.is_file() else {}
        yt_weights = mc_data.get("pillar_weights") or {}
        merged = dict(yt_weights)
        for p, tw in tiktok_weights.items():
            yw = float(yt_weights.get(p, 1.0))
            merged[p] = round(yw * 0.60 + tw * 0.40, 2)
        mc_data["pillar_weights"] = merged
        mc_data["tiktok_synced_at"] = report["updated_at"]
        MONOPOLIO_INSIGHTS_FILE.write_text(json.dumps(mc_data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as exc:
        logger.debug("Merge insights TikTok/YouTube omitido: %s", exc)

    if notify_telegram:
        token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
        if token and chat_id:
            top = ranked[0]
            msg = (
                f"🎵📊 *ANALISTA TIKTOK — MONOPOLIO CERO*\n"
                f"• Videos analizados: {len(ranked)}\n"
                f"• Top viral: _{top['title']}_ ({top['views']} vistas | {top['likes']} ❤️ | {top['shares']} 🔁)\n"
                f"• Pesos actualizados: `{tiktok_weights}`"
            )
            try:
                requests.post(
                    f"https://api.telegram.org/bot{token}/sendMessage",
                    json={"chat_id": chat_id, "text": msg, "parse_mode": "Markdown"},
                    timeout=20,
                )
            except Exception:
                pass

    logger.info("🎵📊 [TikTok Growth Analyst] Análisis completado (%d videos). Pesos: %s", len(ranked), tiktok_weights)
    return report
