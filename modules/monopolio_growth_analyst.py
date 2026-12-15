"""
Bot Analista de Crecimiento y Auto-Optimización para MONOPOLIO CERO (@MONOPOLIOCERO).

Especializado en el algoritmo de Negocios, Finanzas y Poder Global (estilo MagnatesMedia):
- Separa Shorts (<=65s) de Documentales Largos (>65s).
- Optimiza por Velocidad Viral (vistas/día) + Tasa de Debate (likes + comentarios*3).
- Aplica Multi-Armed Bandit (pesos 0.55x-2.8x) sobre los 5 pilares de poder global:
  finanzas_bancos, monopolios_corporativos, tecnologia_semiconductores, fraudes_colapsos, recursos_geopolitica.
- Persiste insights en `brain/cloud_rotation_state.json` y envía reporte semanal a Telegram.
"""

from __future__ import annotations

import datetime
import json
import logging
import math
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("MonopolioCero.GrowthAnalyst")

ROOT = Path(__file__).resolve().parents[1]
INSIGHTS_FILE = ROOT / "brain" / "monopolio_analytics_insights.json"
ROTATION_STATE_FILE = ROOT / "brain" / "cloud_rotation_state.json"
TOKEN_FILE = ROOT / "brain" / "youtube_token.json"

POWER_PILLARS: Dict[str, List[str]] = {
    "finanzas_bancos": ["blackrock", "banco", "visa", "mastercard", "wall street", "dinero", "reserva federal", "dólar", "fondo"],
    "monopolios_corporativos": ["monopolio", "luxottica", "de beers", "cargill", "cártel", "imperio", "controla", "obsolescencia"],
    "tecnologia_semiconductores": ["asml", "nvidia", "tsmc", "chips", "silicio", "ia", "inteligencia artificial", "apple", "google"],
    "fraudes_colapsos": ["enron", "fraude", "colapso", "quiebra", "kodak", "boeing", "escándalo", "estafa"],
    "recursos_geopolitica": ["petróleo", "diamantes", "comida", "energía", "país", "guerra", "geopolítica", "oro"],
    "ciencia_misterios_sapiens": ["misterio", "ciencia", "universo", "océano", "espacio", "cerebro", "enigma", "historia", "planeta", "sapiens"],
}


def _parse_iso_dur(iso_dur: str) -> int:
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", str(iso_dur or ""))
    if not m:
        return 60
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)


def classify_power_pillar(title: str, desc: str = "") -> str:
    txt = f"{title} {desc}".lower()
    best_p, best_hits = "monopolios_corporativos", 0
    for p, kws in POWER_PILLARS.items():
        hits = sum(1 for kw in kws if kw in txt)
        if hits > best_hits:
            best_p, best_hits = p, hits
    return best_p


def load_monopolio_insights() -> Dict[str, Any]:
    for p in (INSIGHTS_FILE, ROTATION_STATE_FILE):
        if p.is_file():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                if p == ROTATION_STATE_FILE:
                    data = data.get("analytics_insights") or {}
                if data and isinstance(data, dict) and data.get("pillar_weights"):
                    return data
            except Exception:
                pass
    return {}


def should_run_weekly_analysis() -> bool:
    ins = load_monopolio_insights()
    last = ins.get("updated_at", "")
    if not last:
        return True
    try:
        dt = datetime.datetime.fromisoformat(last)
        return (datetime.datetime.now() - dt).days >= 6
    except Exception:
        return True


def _send_telegram_report(insights: Dict[str, Any]) -> None:
    token = (os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
    chat_id = (os.getenv("TELEGRAM_CHAT_ID") or "").strip()
    if not token or not chat_id:
        return
    top_s = insights.get("top_shorts", [])[:3]
    top_p = sorted((insights.get("pillar_weights") or {}).items(), key=lambda x: x[1], reverse=True)[:3]
    lines = [
        "🏛️📊 *REPORTE SEMANAL — MONOPOLIO CERO*",
        f"Videos analizados: {insights.get('total_analyzed', 0)} | Vistas: {insights.get('total_views', 0):,}",
        "",
        "🏆 *Top Shorts por Velocidad + Debate:*",
    ]
    for i, v in enumerate(top_s, start=1):
        lines.append(f"{i}. {v['title'][:46]} — {v['views']} vistas ({v['views_per_day']:.1f}/día)")
    lines.append("")
    lines.append("🎯 *Pilares priorizados próxima semana:*")
    for p, w in top_p:
        lines.append(f"• `{p}` (peso {w:.2f}x)")
    try:
        import requests
        requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": "\n".join(lines), "parse_mode": "Markdown"},
            timeout=20,
        )
    except Exception:
        pass


def run_monopolio_growth_analysis(max_videos: int = 35, notify_telegram: bool = True) -> Optional[Dict[str, Any]]:
    if not TOKEN_FILE.is_file() or TOKEN_FILE.stat().st_size < 20:
        return None
    try:
        from modules.youtube_uploader import _get_authenticated_service
        yt = _get_authenticated_service()
    except Exception as exc:
        logger.debug("Analítica Monopolio Cero omitida (sin YouTube OAuth): %s", exc)
        return None

    ch = yt.channels().list(part="contentDetails,statistics", mine=True).execute()
    items = ch.get("items") or []
    if not items:
        return None
    uploads_pl = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    pl_res = yt.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=min(50, max_videos)).execute()
    vid_ids = [it["contentDetails"]["videoId"] for it in (pl_res.get("items") or [])]
    if not vid_ids:
        return None

    vids_res = yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(vid_ids)).execute()
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    shorts_rows, longs_rows = [], []
    pillar_scores: Dict[str, List[float]] = {p: [] for p in POWER_PILLARS}
    total_views = 0

    for v in (vids_res.get("items") or []):
        snip = v.get("snippet") or {}
        stats = v.get("statistics") or {}
        cdet = v.get("contentDetails") or {}
        title = str(snip.get("title") or "")
        desc = str(snip.get("description") or "")
        views = int(stats.get("viewCount") or 0)
        likes = int(stats.get("likeCount") or 0)
        comments = int(stats.get("commentCount") or 0)
        dur_s = _parse_iso_dur(cdet.get("duration", "PT60S"))
        pub_str = str(snip.get("publishedAt") or "").replace("Z", "+00:00")
        try:
            age_days = max(0.5, (now_utc - datetime.datetime.fromisoformat(pub_str)).total_seconds() / 86400.0)
        except Exception:
            age_days = 7.0

        vpd = views / age_days
        eng = (likes + comments * 3.0) / max(views, 1)
        score = round(vpd * (1.0 + min(eng * 8.0, 2.5)) + math.log1p(views) * 0.5, 2)
        pillar = classify_power_pillar(title, desc)
        pillar_scores.setdefault(pillar, []).append(score)
        total_views += views
        row = {"id": v.get("id"), "title": title, "pillar": pillar, "views": views, "likes": likes, "comments": comments, "views_per_day": round(vpd, 2), "score": score}
        (shorts_rows if dur_s <= 65 else longs_rows).append(row)

    shorts_rows.sort(key=lambda r: r["score"], reverse=True)
    longs_rows.sort(key=lambda r: r["score"], reverse=True)
    avgs = {p: (sum(sc) / len(sc)) if sc else 1.0 for p, sc in pillar_scores.items()}
    g_avg = max(0.5, sum(avgs.values()) / max(len(avgs), 1))
    weights = {p: round(max(0.55, min(2.8, a / g_avg)), 2) for p, a in avgs.items()}

    insights = {
        "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "total_analyzed": len(shorts_rows) + len(longs_rows),
        "total_views": total_views,
        "pillar_weights": weights,
        "top_shorts": shorts_rows[:5],
        "top_longs": longs_rows[:3],
    }
    INSIGHTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    INSIGHTS_FILE.write_text(json.dumps(insights, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        rstate = json.loads(ROTATION_STATE_FILE.read_text(encoding="utf-8")) if ROTATION_STATE_FILE.is_file() else {}
        rstate["analytics_insights"] = insights
        ROTATION_STATE_FILE.write_text(json.dumps(rstate, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass
    if notify_telegram:
        _send_telegram_report(insights)
    return insights
