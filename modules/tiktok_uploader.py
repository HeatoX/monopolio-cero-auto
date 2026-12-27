"""TikTok Official Content Posting API v2 — MONOPOLIO CERO ($0).

Soporta los 2 modos oficiales de TikTok Developers (developers.tiktok.com):
- `inbox` (por defecto mientras TikTok aprueba la auditoría): sube el Short directo a
  Borradores/Bandeja de TikTok (1 toque para publicar, cero baneos).
- `direct` (una vez aprobada la app con scope `video.publish`): publica 100% automático
  en perfil público con título y hashtags de FICHA_TIKTOK.txt.
"""

from __future__ import annotations

import json
import logging
import math
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, Optional

import requests

logger = logging.getLogger("MonopolioCero.TikTokUploader")

ROOT = Path(__file__).resolve().parents[1]
BRAIN_DIR = ROOT / "brain"
TOKEN_FILE = BRAIN_DIR / "tiktok_token.json"

TIKTOK_TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
TIKTOK_INBOX_INIT_URL = "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/"
TIKTOK_DIRECT_INIT_URL = "https://open.tiktokapis.com/v2/post/publish/video/init/"


def _req_retry(method: str, url: str, retries: int = 3, base_wait: float = 3.0, **kwargs) -> requests.Response:
    """Reintenta errores transitorios SSL/conexión/timeout y 5xx forzando un nuevo handshake TLS."""
    last_exc: Optional[Exception] = None
    for attempt in range(1, retries + 1):
        call_kw = dict(kwargs)
        if attempt > 1:
            hdrs = dict(call_kw.get("headers") or {})
            hdrs["Connection"] = "close"
            call_kw["headers"] = hdrs
        try:
            resp = requests.request(method, url, **call_kw)
            if resp.status_code in (500, 502, 503, 504) and attempt < retries:
                wait_s = base_wait * (2 ** (attempt - 1))
                logger.warning("[tiktok] HTTP %d transitorio (%s); reintentando en %.1fs (%d/%d)...", resp.status_code, url, wait_s, attempt, retries)
                time.sleep(wait_s)
                continue
            return resp
        except (requests.exceptions.SSLError, requests.exceptions.ConnectionError, requests.exceptions.Timeout) as exc:
            last_exc = exc
            if attempt >= retries:
                raise
            wait_s = base_wait * (2 ** (attempt - 1))
            logger.warning("[tiktok] Error red/SSL transitorio (%d/%d): %s — reintentando en %.1fs...", attempt, retries, str(exc)[:110], wait_s)
            time.sleep(wait_s)
    raise last_exc or RuntimeError(f"Fallo petición {method} {url}")


def load_tiktok_token() -> Optional[Dict[str, Any]]:
    if not TOKEN_FILE.is_file() or TOKEN_FILE.stat().st_size < 20:
        return None
    try:
        return json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
    except Exception as exc:
        logger.warning("[tiktok] Error leyendo %s: %s", TOKEN_FILE, exc)
        return None


def save_tiktok_token(data: Dict[str, Any]) -> None:
    BRAIN_DIR.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


_REFRESHED_THIS_PROCESS = False


def get_valid_access_token(force_refresh: bool = False) -> Optional[str]:
    """Devuelve un access_token válido de TikTok, refrescando automáticamente en cada run de GitHub Actions."""
    global _REFRESHED_THIS_PROCESS
    tok = load_tiktok_token()
    if not tok:
        return None

    access_token = str(tok.get("access_token") or "").strip()
    refresh_token = str(tok.get("refresh_token") or "").strip()
    expires_at = float(tok.get("expires_at") or 0)

    # En GitHub Actions el secreto TIKTOK_TOKEN_B64 guarda el access_token inicial (invalidado tras el 1er refresh),
    # así que siempre refrescamos 1 vez por ejecución usando el refresh_token (válido 365 días).
    in_ci = os.getenv("GITHUB_ACTIONS", "").lower() == "true"
    need_refresh = force_refresh or (in_ci and not _REFRESHED_THIS_PROCESS) or (expires_at <= time.time() + 120)

    if access_token and not need_refresh:
        return access_token

    if not refresh_token:
        return access_token or None

    client_key = os.getenv("TIKTOK_CLIENT_KEY", "").strip() or str(tok.get("client_key") or "").strip()
    client_secret = os.getenv("TIKTOK_CLIENT_SECRET", "").strip() or str(tok.get("client_secret") or "").strip()
    if not client_key or not client_secret:
        logger.warning("[tiktok] Falta TIKTOK_CLIENT_KEY / TIKTOK_CLIENT_SECRET para refrescar token.")
        return access_token or None

    try:
        resp = _req_retry(
            "POST",
            TIKTOK_TOKEN_URL,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data={
                "client_key": client_key,
                "client_secret": client_secret,
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
            },
            timeout=25,
        )
        data = resp.json()
        if resp.status_code == 200 and data.get("access_token"):
            tok.update({
                "access_token": data["access_token"],
                "refresh_token": data.get("refresh_token") or refresh_token,
                "expires_in": data.get("expires_in", 86400),
                "expires_at": time.time() + float(data.get("expires_in", 86400)),
                "open_id": data.get("open_id") or tok.get("open_id", ""),
                "scope": data.get("scope") or tok.get("scope", ""),
                "client_key": client_key,
                "client_secret": client_secret,
            })
            save_tiktok_token(tok)
            _REFRESHED_THIS_PROCESS = True
            logger.info("[tiktok] 🔄 Token OAuth de TikTok refrescado correctamente.")
            return tok["access_token"]
        logger.warning("[tiktok] Error refrescando token (%s): %s", resp.status_code, str(data)[:200])
    except Exception as exc:
        logger.warning("[tiktok] Excepción refrescando token: %s", exc)

    return access_token or None


def _extract_tiktok_caption(folder: Path, fallback_topic: str) -> str:
    """Extrae SOLO [1] CAPTION + [2] HASHTAGS limpios de FICHA_TIKTOK.txt (sin encabezados ni separadores)."""
    ficha = folder / "FICHA_TIKTOK.txt"
    if ficha.is_file():
        raw = ficha.read_text(encoding="utf-8", errors="ignore").strip()
        cap_m = re.search(r"\[1\][^\n]*\n(.+?)(?:\n-{5,}|\n\[2\])", raw, re.DOTALL)
        tag_m = re.search(r"\[2\][^\n]*\n(.+?)(?:\n-{5,}|\n\[3\]|\Z)", raw, re.DOTALL)
        cap = re.sub(r"\s+", " ", cap_m.group(1)).strip() if cap_m else ""
        tags = re.sub(r"\s+", " ", tag_m.group(1)).strip() if tag_m else ""
        combined = f"{cap}\n\n{tags}".strip() if (cap or tags) else ""
        if len(combined) >= 12:
            return combined[:2150]
    return f"{fallback_topic} 🔥 #MonopolioCero #Finanzas #Negocios #Curiosidades #AprendeEnTikTok"[:2150]


def _upload_video_chunks(upload_url: str, video_path: Path, chunk_size: int, total_chunks: int) -> bool:
    """Sube el MP4 a TikTok por bloques PUT con Content-Range (el último bloque absorbe el resto)."""
    total_size = video_path.stat().st_size
    sent = 0
    with open(video_path, "rb") as fh:
        for idx in range(total_chunks):
            read_len = (total_size - sent) if (idx == total_chunks - 1) else chunk_size
            chunk = fh.read(read_len)
            if not chunk:
                break
            start = sent
            end = sent + len(chunk) - 1
            headers = {
                "Content-Type": "video/mp4",
                "Content-Length": str(len(chunk)),
                "Content-Range": f"bytes {start}-{end}/{total_size}",
            }
            r = _req_retry("PUT", upload_url, headers=headers, data=chunk, timeout=180)
            if r.status_code not in (200, 201, 206):
                logger.warning("[tiktok] Fallo subiendo chunk %d-%d: %s %s", start, end, r.status_code, r.text[:180])
                return False
            sent = end + 1
    return True


def auto_publish_short_to_tiktok(
    folder_path: str | Path,
    topic: str = "",
    publish_mode: Optional[str] = None,
) -> Dict[str, Any]:
    """Sube SHORT.mp4 de una carpeta de Monopolio Cero a TikTok vía Content Posting API v2."""
    access_token = get_valid_access_token()
    if not access_token:
        return {"status": "skipped", "message": "Sin token OAuth de TikTok (brain/tiktok_token.json)."}

    folder = Path(folder_path)
    video_path = folder / "SHORT.mp4"
    if not video_path.is_file():
        return {"status": "error", "message": f"No se encontró SHORT.mp4 en {folder}"}

    video_size = video_path.stat().st_size
    # Regla oficial TikTok v2: si <= 64MB enviar en 1 solo bloque; si > 64MB, total_chunk_count = floor(video_size / chunk_size)
    if video_size <= 64 * 1024 * 1024:
        chunk_size = video_size
        total_chunks = 1
    else:
        chunk_size = 10 * 1024 * 1024
        total_chunks = max(1, video_size // chunk_size)

    mode = (publish_mode or os.getenv("TIKTOK_PUBLISH_MODE", "direct")).strip().lower()
    privacy_level = os.getenv("TIKTOK_PRIVACY_LEVEL", "PUBLIC_TO_EVERYONE").strip()
    caption = _extract_tiktok_caption(folder, topic or folder.name)
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json; charset=UTF-8",
    }

    if mode == "direct":
        init_url = TIKTOK_DIRECT_INIT_URL
        payload = {
            "post_info": {
                "title": caption,
                "privacy_level": privacy_level,
                "disable_duet": False,
                "disable_comment": False,
                "disable_stitch": False,
            },
            "source_info": {
                "source": "FILE_UPLOAD",
                "video_size": video_size,
                "chunk_size": chunk_size,
                "total_chunk_count": total_chunks,
            },
        }
    else:
        init_url = TIKTOK_INBOX_INIT_URL
        payload = {
            "source_info": {
                "source": "FILE_UPLOAD",
                "video_size": video_size,
                "chunk_size": chunk_size,
                "total_chunk_count": total_chunks,
            }
        }

    try:
        r_init = _req_retry("POST", init_url, headers=headers, json=payload, timeout=30)
        body = r_init.json()
        err = body.get("error") or {}
        if r_init.status_code != 200 or (err.get("code") and err.get("code") != "ok"):
            err_code = str(err.get("code") or "")
            # En Sandbox sin auditoría de Production, TikTok exige SELF_ONLY para Direct Post (con título + hashtags!)
            if mode == "direct" and privacy_level != "SELF_ONLY" and (
                "unaudited" in err_code.lower() or "private" in str(err.get("message") or "").lower() or "privacy" in str(err.get("message") or "").lower()
            ):
                logger.info("[tiktok] Sandbox requiere SELF_ONLY en Direct Post: reintentando con título y hashtags completos...")
                payload["post_info"]["privacy_level"] = "SELF_ONLY"
                privacy_level = "SELF_ONLY"
                r_init = _req_retry("POST", init_url, headers=headers, json=payload, timeout=30)
                body = r_init.json()
                err = body.get("error") or {}
            if r_init.status_code != 200 or (err.get("code") and err.get("code") != "ok"):
                if mode == "direct":
                    logger.warning("[tiktok] Modo direct rechazado (%s); cambiando a Borradores (inbox)...", err.get("message") or r_init.status_code)
                    return auto_publish_short_to_tiktok(folder_path, topic=topic, publish_mode="inbox")
                return {"status": "error", "message": f"TikTok init error: {err or body}"}

        data = body.get("data") or {}
        upload_url = data.get("upload_url")
        publish_id = data.get("publish_id", "")
        if not upload_url:
            return {"status": "error", "message": f"TikTok no devolvió upload_url: {body}"}

        ok = _upload_video_chunks(upload_url, video_path, chunk_size, total_chunks)
        if not ok:
            return {"status": "error", "message": "Error transfiriendo MP4 a TikTok."}

        if mode == "direct":
            vis = "PÚBLICO" if privacy_level == "PUBLIC_TO_EVERYONE" else "PRIVADO (Sandbox, con título y hashtags)"
            label = f"Publicado directo en TikTok [{vis}]"
        else:
            label = "Enviado a Borradores de TikTok (listo para 1 toque)"
        logger.info("🎵 [TikTok] ✅ %s (publish_id=%s)", label, publish_id)
        return {
            "status": "ok",
            "mode": mode,
            "privacy_level": privacy_level if mode == "direct" else "inbox",
            "publish_id": publish_id,
            "caption": caption,
            "message": f"{label} (ID: {publish_id})",
        }
    except Exception as exc:
        logger.warning("[tiktok] Excepción subiendo Short: %s", exc)
        return {"status": "error", "message": str(exc)}
