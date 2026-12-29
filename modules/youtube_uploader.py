"""YouTube Auto-Upload & Analytics — MONOPOLIO CERO.

Permite subir videos automáticamente a YouTube y consultar analytics básicos.
Requiere: pip install google-api-python-client google-auth-oauthlib

Configuración:
1. Crear proyecto en Google Cloud Console
2. Activar YouTube Data API v3
3. Crear credenciales OAuth2 (tipo "Desktop")
4. Descargar client_secrets.json y ponerlo en la raíz del proyecto
5. Primera ejecución: se abre el browser para autorizar
"""

import re
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRAIN_DIR = ROOT / "brain"
CLIENT_SECRETS = ROOT / "client_secrets.json"
TOKEN_FILE = BRAIN_DIR / "youtube_token.json"
UPLOAD_HISTORY = BRAIN_DIR / "youtube_uploads.json"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]


def _check_dependencies():
    """Verifica que las dependencias estén instaladas."""
    try:
        from googleapiclient.discovery import build  # noqa: F401
        from google_auth_oauthlib.flow import InstalledAppFlow  # noqa: F401
        from google.auth.transport.requests import Request  # noqa: F401
        return True
    except ImportError:
        print("[youtube] ⚠️ Dependencias no instaladas. Ejecuta:")
        print("  pip install google-api-python-client google-auth-oauthlib google-auth-httplib2")
        return False


def _get_authenticated_service():
    """Obtiene un servicio autenticado de YouTube API.
    
    Primera vez: abre el browser para OAuth2.
    Después: usa el token guardado en brain/youtube_token.json.
    """
    if not _check_dependencies():
        return None

    from googleapiclient.discovery import build
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    creds = None
    BRAIN_DIR.mkdir(parents=True, exist_ok=True)

    # Cargar token existente primero (usar los scopes propios del token para evitar invalid_scope al refrescar)
    if TOKEN_FILE.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN_FILE))
        except Exception as e:
            print(f"[youtube] ⚠️ Error leyendo {TOKEN_FILE}: {e}")
            creds = None

    # Refrescar o crear nuevas credenciales
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as e:
                print(f"[youtube] ⚠️ Error refrescando token OAuth: {e}")
                creds = None
        if not creds:
            secrets_path = CLIENT_SECRETS if CLIENT_SECRETS.exists() else (ROOT / "config" / "client_secrets.json")
            if not secrets_path.exists():
                print(f"[youtube] ❌ Sin token válido y no se encontró {CLIENT_SECRETS} ni config/client_secrets.json")
                return None
            flow = InstalledAppFlow.from_client_secrets_file(str(secrets_path), SCOPES)
            creds = flow.run_local_server(port=0)
        # Guardar token actualizado
        with open(TOKEN_FILE, "w", encoding="utf-8") as f:
            f.write(creds.to_json())

    return build("youtube", "v3", credentials=creds)


def _append_affiliate_block(description: str, lang: str = "es") -> str:
    """Añade el enlace permanente de referido de Binance con aviso legal (idempotente)."""
    if "binance.com/register?ref=" in (description or ""):
        return description
    if lang == "en":
        block = (
            "💰 Trade & manage crypto on Binance (official referral link):\n"
            "👉 https://www.binance.com/register?ref=62934241\n\n"
            "⚠️ Disclosure: This description contains affiliate links (no extra cost to you). "
            "Informational content only, not financial advice."
        )
    else:
        block = (
            "💰 Crea tu cuenta en Binance y empieza en cripto (enlace oficial de referido):\n"
            "👉 https://www.binance.com/register?ref=62934241\n\n"
            "⚠️ Aviso: Este video incluye enlaces de afiliado y podríamos recibir una comisión sin costo adicional para ti. "
            "Contenido informativo, no constituye asesoría financiera."
        )
    return (description.strip() + "\n\n" + block).strip()


def upload_short(video_path: str, title: str, description: str, tags: list,
                 thumbnail_path: str = None, lang: str = "es",
                 privacy: str = "public", publish_at: str = None) -> str | None:
    """Sube un YouTube Short.
    
    Args:
        video_path: Ruta al archivo MP4
        title: Título del video
        description: Descripción completa
        tags: Lista de tags
        thumbnail_path: Ruta a la miniatura (opcional)
        lang: 'es' o 'en'
        privacy: 'public', 'private', o 'unlisted'
    
    Returns:
        video_id si se subió correctamente, None si falló
    """
    youtube = _get_authenticated_service()
    if not youtube:
        return None

    from googleapiclient.http import MediaFileUpload

    video_file = Path(video_path)
    if not video_file.exists():
        print(f"[youtube] ❌ Video no encontrado: {video_path}")
        return None

    description = _append_affiliate_block(description, lang)

    if "#shorts" not in title.lower() and "#shorts" not in description.lower():
        description = (description.strip() + "\n#Shorts").strip()

    body = {
        "snippet": {
            "title": title[:100],  # YouTube max 100 chars
            "description": description[:5000],
            "tags": tags[:500] if tags else [],
            "categoryId": "27",  # Education
            "defaultLanguage": lang,
            "defaultAudioLanguage": "es" if lang == "es" else "en",
        },
        "status": {
            "privacyStatus": ("private" if publish_at else privacy),
            **({"publishAt": publish_at} if publish_at else {}),
            "selfDeclaredMadeForKids": False,
        },
    }

    try:
        print(f"[youtube] 📤 Subiendo Short: {title[:50]}...")
        media = MediaFileUpload(str(video_file), mimetype="video/mp4", resumable=True)
        request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                print(f"[youtube] ⏫ Progreso: {int(status.progress() * 100)}%")

        video_id = response["id"]
        print(f"[youtube] ✅ Short subido: https://youtube.com/shorts/{video_id}")

        # Subir miniatura
        if thumbnail_path and Path(thumbnail_path).exists():
            try:
                thumb_media = MediaFileUpload(str(thumbnail_path), mimetype="image/jpeg")
                youtube.thumbnails().set(videoId=video_id, media_body=thumb_media).execute()
                print(f"[youtube] 🖼️ Miniatura subida correctamente")
            except Exception as e:
                print(f"[youtube] ⚠️ Error subiendo miniatura: {e}")

        # Registrar en historial
        _register_upload(video_id, title, lang, "short", str(video_file))
        return video_id

    except Exception as e:
        print(f"[youtube] ❌ Error subiendo video: {e}")
        return None


def upload_documentary(video_path: str, title: str, description: str, tags: list,
                       thumbnail_path: str = None, lang: str = "es",
                       chapters: list = None, privacy: str = "public", publish_at: str = None) -> str | None:
    """Sube un documental largo a YouTube.
    
    Args:
        video_path: Ruta al archivo MP4
        title: Título del video
        description: Descripción completa
        tags: Lista de tags
        thumbnail_path: Ruta a la miniatura
        lang: 'es' o 'en'
        chapters: Lista de dicts con {"time": "00:00", "title": "..."}
        privacy: 'public', 'private', o 'unlisted'
    
    Returns:
        video_id si se subió correctamente, None si falló
    """
    description = _append_affiliate_block(description, lang)

    # Añadir capítulos a la descripción si los hay
    if chapters:
        chapter_text = "\n\n📑 CAPÍTULOS:\n"
        for ch in chapters:
            chapter_text += f"{ch.get('time', '00:00')} {ch.get('title', '')}\n"
        description = description + chapter_text

    youtube = _get_authenticated_service()
    if not youtube:
        return None

    from googleapiclient.http import MediaFileUpload

    video_file = Path(video_path)
    if not video_file.exists():
        print(f"[youtube] ❌ Video no encontrado: {video_path}")
        return None

    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": tags[:500] if tags else [],
            "categoryId": "27",
            "defaultLanguage": lang,
            "defaultAudioLanguage": "es" if lang == "es" else "en",
        },
        "status": {
            "privacyStatus": ("private" if publish_at else privacy),
            **({"publishAt": publish_at} if publish_at else {}),
            "selfDeclaredMadeForKids": False,
        },
    }

    try:
        print(f"[youtube] 📤 Subiendo documental: {title[:50]}...")
        media = MediaFileUpload(str(video_file), mimetype="video/mp4",
                                resumable=True, chunksize=10 * 1024 * 1024)
        request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                print(f"[youtube] ⏫ Progreso: {int(status.progress() * 100)}%")

        video_id = response["id"]
        print(f"[youtube] ✅ Documental subido: https://youtube.com/watch?v={video_id}")

        if thumbnail_path and Path(thumbnail_path).exists():
            try:
                thumb_media = MediaFileUpload(str(thumbnail_path), mimetype="image/jpeg")
                youtube.thumbnails().set(videoId=video_id, media_body=thumb_media).execute()
                print(f"[youtube] 🖼️ Miniatura subida correctamente")
            except Exception as e:
                print(f"[youtube] ⚠️ Error subiendo miniatura: {e}")

        _register_upload(video_id, title, lang, "documentary", str(video_file))
        return video_id

    except Exception as e:
        print(f"[youtube] ❌ Error subiendo documental: {e}")
        return None


def get_video_analytics(video_id: str) -> dict | None:
    """Consulta analytics básicos de un video (CTR, retención, vistas).
    
    Nota: YouTube Analytics tarda ~48h en procesar datos completos.
    """
    youtube = _get_authenticated_service()
    if not youtube:
        return None

    try:
        response = youtube.videos().list(
            part="statistics,snippet",
            id=video_id
        ).execute()

        if not response.get("items"):
            print(f"[youtube] ⚠️ Video {video_id} no encontrado")
            return None

        video = response["items"][0]
        stats = video.get("statistics", {})
        snippet = video.get("snippet", {})

        result = {
            "video_id": video_id,
            "title": snippet.get("title", ""),
            "views": int(stats.get("viewCount", 0)),
            "likes": int(stats.get("likeCount", 0)),
            "comments": int(stats.get("commentCount", 0)),
            "published_at": snippet.get("publishedAt", ""),
        }

        print(f"[youtube] 📊 Analytics de '{result['title'][:40]}...':")
        print(f"  👁️ Vistas: {result['views']:,}")
        print(f"  👍 Likes: {result['likes']:,}")
        print(f"  💬 Comentarios: {result['comments']:,}")

        return result

    except Exception as e:
        print(f"[youtube] ⚠️ Error obteniendo analytics: {e}")
        return None


def auto_publish_from_folder(folder_path: str, lang: str = None,
                             privacy: str = "public", publish_at: str = None,
                             fallback_title: str = "") -> dict:
    """Lee la ficha de YouTube de una carpeta (Short o Documental Largo) y sube automáticamente."""
    folder = Path(folder_path)
    if not folder.is_absolute():
        folder = ROOT / folder_path
    if not folder.exists():
        return {"status": "error", "message": f"Carpeta no encontrada: {folder}"}

    if not lang:
        lang = "en" if "/EN/" in folder.as_posix().upper() or "\\EN\\" in str(folder).upper() else "es"

    is_short = (folder / "SHORT.mp4").exists()
    video = (folder / "SHORT.mp4") if is_short else (folder / "VIDEO.mp4")
    ficha = (folder / "FICHA_YOUTUBE_COPIAR.txt") if (folder / "FICHA_YOUTUBE_COPIAR.txt").exists() else (folder / "SUBIR_A_YOUTUBE.md")
    thumb = (folder / "MINIATURA_SHORT.jpg") if is_short else (folder / "MINIATURA_A.jpg")

    if not video.exists():
        return {"status": "error", "message": f"No se encontró SHORT.mp4 ni VIDEO.mp4 en {folder.name}"}
    if not ficha.exists():
        return {"status": "error", "message": f"No se encontró ficha de YouTube en {folder.name}"}

    txt = ficha.read_text(encoding="utf-8", errors="ignore")

    # Extraer título (soporta Opción A:, **Opción A:** `...`, Opción A (Principal):, [1] TÍTULOS, etc.)
    title_match = (
        re.search(r"Opci[oó]n\s+A(?:\s*\([^)]*\))?\*?\*?:\*?\*?\s*[`\"']?([^\n`\"']+)", txt, re.IGNORECASE)
        or re.search(r"Option\s+A(?:\s*\([^)]*\))?\*?\*?:\*?\*?\s*[`\"']?([^\n`\"']+)", txt, re.IGNORECASE)
        or re.search(r"\[1\][^\n]*\n+\s*(?:[-•*]|\d+[.)]|Opci[oó]n\s+[A-C][^:]*:)?\s*[`\"'*]*([^\n`\"']+)", txt, re.IGNORECASE)
        or re.search(r"1\.\s*\*\*(.+?)\*\*", txt)
    )
    raw_title = title_match.group(1).strip().strip("`*\"' ") if title_match else ""
    if not raw_title or raw_title.lower().startswith("ficha de subida"):
        raw_title = fallback_title.strip() or folder.name
    title = raw_title[:98]

    # Extraer descripción
    desc_match = re.search(r"\[2\].*?:\s*\n(.+?)(?:\n-{5,}|\n\[)", txt, re.DOTALL)
    description = desc_match.group(1).strip() if desc_match else f"Investigación exclusiva de Monopolio Cero."

    # Extraer tags
    tags_match = re.search(r"\[4\].*?:\s*\n(.+?)(?:\n-{5,}|\n\[|\Z)", txt, re.DOTALL)
    tags = [t.strip() for t in tags_match.group(1).split(",") if t.strip()] if tags_match else ["Monopolio Cero", "Documental"]

    print(f"[youtube] 📋 Ficha leída ({'Short' if is_short else 'Documental'}):")
    print(f"  Título: {title[:60]}")
    print(f"  Tags: {len(tags)} tags")

    if is_short:
        vid = upload_short(
            video_path=str(video),
            title=title,
            description=description,
            tags=tags,
            thumbnail_path=str(thumb) if thumb.exists() else None,
            lang=lang,
            privacy=privacy,
            publish_at=publish_at
        )
    else:
        vid = upload_documentary(
            video_path=str(video),
            title=title,
            description=description,
            tags=tags,
            thumbnail_path=str(thumb) if thumb.exists() else None,
            lang=lang,
            privacy=privacy,
            publish_at=publish_at
        )

    if vid:
        url = f"https://youtube.com/shorts/{vid}" if is_short else f"https://youtu.be/{vid}"
        return {"status": "ok", "video_id": vid, "url": url, "message": f"Subido con éxito: {url}"}
    return {"status": "error", "message": "No se pudo subir a YouTube (verifica client_secrets.json y dependencias google-api-python-client)."}


def _register_upload(video_id: str, title: str, lang: str, video_type: str, file_path: str):
    """Registra una subida en el historial."""
    from datetime import datetime
    BRAIN_DIR.mkdir(parents=True, exist_ok=True)
    history = []
    if UPLOAD_HISTORY.exists():
        try:
            with open(UPLOAD_HISTORY, "r", encoding="utf-8") as f:
                history = json.load(f)
        except Exception:
            history = []

    history.append({
        "video_id": video_id,
        "title": title,
        "lang": lang,
        "type": video_type,
        "file": file_path,
        "uploaded_at": datetime.now().isoformat()
    })

    with open(UPLOAD_HISTORY, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def get_upload_history() -> list:
    """Retorna el historial de subidas."""
    if not UPLOAD_HISTORY.exists():
        return []
    try:
        with open(UPLOAD_HISTORY, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def schedule_weekly_shorts_batch(folders: list[str] = None, start_hour_local: int = 19,
                                 interval_hours: int = 24, utc_offset_hours: int = -4,
                                 dry_run: bool = False) -> list[dict]:
    """Programa automáticamente los Shorts de LISTOS_PARA_SUBIR/ES separados cada 24h (ej. 19:00 local)
    para evitar la canibalización de subir múltiples Shorts el mismo día."""
    from datetime import datetime, timedelta, timezone

    es_dir = ROOT / "LISTOS_PARA_SUBIR" / "ES"
    if folders:
        target_folders = [Path(f) for f in folders if Path(f).exists()]
    else:
        target_folders = sorted([p for p in es_dir.iterdir() if p.is_dir() and (p / "SHORT.mp4").exists()])

    tz_local = timezone(timedelta(hours=utc_offset_hours))
    now_local = datetime.now(tz_local)
    first_slot = now_local.replace(hour=start_hour_local, minute=0, second=0, microsecond=0)
    if first_slot <= now_local + timedelta(minutes=30):
        first_slot += timedelta(days=1)

    results = []
    for idx, folder in enumerate(target_folders):
        slot_local = first_slot + timedelta(hours=interval_hours * idx)
        slot_utc_iso = slot_local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if dry_run:
            results.append({
                "folder": folder.name,
                "scheduled_local": slot_local.strftime("%Y-%m-%d %H:%M"),
                "publish_at_utc": slot_utc_iso,
                "status": "dry_run"
            })
        else:
            res = auto_publish_from_folder(str(folder), lang="es", privacy="private", publish_at=slot_utc_iso)
            res["folder"] = folder.name
            res["scheduled_local"] = slot_local.strftime("%Y-%m-%d %H:%M")
            res["publish_at_utc"] = slot_utc_iso
            results.append(res)
    return results
