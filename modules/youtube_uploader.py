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

    if not CLIENT_SECRETS.exists():
        print(f"[youtube] ⚠️ No se encontró {CLIENT_SECRETS}")
        print("[youtube] Descarga client_secrets.json desde Google Cloud Console")
        return None

    creds = None
    BRAIN_DIR.mkdir(parents=True, exist_ok=True)

    # Cargar token existente
    if TOKEN_FILE.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        except Exception:
            creds = None

    # Refrescar o crear nuevas credenciales
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception:
                creds = None
        if not creds:
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRETS), SCOPES)
            creds = flow.run_local_server(port=0)
        # Guardar token
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())

    return build("youtube", "v3", credentials=creds)


def upload_short(video_path: str, title: str, description: str, tags: list,
                 thumbnail_path: str = None, lang: str = "es",
                 privacy: str = "public") -> str | None:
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
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
            "shortsParameters": {"isShort": True},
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
                       chapters: list = None, privacy: str = "public") -> str | None:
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
            "privacyStatus": privacy,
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


def auto_publish_from_folder(folder_path: str, lang: str = "es",
                             privacy: str = "public") -> str | None:
    """Lee la ficha de YouTube de una carpeta y sube automáticamente.
    
    Busca FICHA_YOUTUBE_COPIAR.txt, extrae título/descripción/tags,
    y sube el SHORT.mp4 con la miniatura MINIATURA_SHORT.jpg.
    """
    folder = Path(folder_path)
    ficha = folder / "FICHA_YOUTUBE_COPIAR.txt"
    video = folder / "SHORT.mp4"
    thumb = folder / "MINIATURA_SHORT.jpg"

    if not ficha.exists():
        print(f"[youtube] ❌ No se encontró FICHA_YOUTUBE_COPIAR.txt en {folder}")
        return None
    if not video.exists():
        print(f"[youtube] ❌ No se encontró SHORT.mp4 en {folder}")
        return None

    txt = ficha.read_text(encoding="utf-8", errors="ignore")

    # Extraer título (primera opción)
    title_match = re.search(r"Opci[oó]n A:\s*(.+)", txt) or re.search(r"Option A:\s*(.+)", txt)
    title = title_match.group(1).strip() if title_match else folder.name

    # Extraer descripción
    desc_match = re.search(r"\[2\].*?:\s*\n(.+?)(?:\n-{5,}|\n\[)", txt, re.DOTALL)
    description = desc_match.group(1).strip() if desc_match else f"Investigación exclusiva de Monopolio Cero. #Shorts"

    # Extraer tags
    tags_match = re.search(r"\[4\].*?:\s*\n(.+?)(?:\n-{5,}|\n\[)", txt, re.DOTALL)
    tags = [t.strip() for t in tags_match.group(1).split(",") if t.strip()] if tags_match else ["Shorts", "Monopolio Cero"]

    print(f"[youtube] 📋 Ficha leída:")
    print(f"  Título: {title[:60]}")
    print(f"  Tags: {len(tags)} tags")

    return upload_short(
        video_path=str(video),
        title=title,
        description=description,
        tags=tags,
        thumbnail_path=str(thumb) if thumb.exists() else None,
        lang=lang,
        privacy=privacy
    )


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
