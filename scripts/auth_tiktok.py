"""Asistente OAuth2 de 1 paso para conectar TikTok (@MONOPOLIOCERO) con GitHub Actions.

Uso:
    python scripts/auth_tiktok.py
"""

from __future__ import annotations

import base64
import http.server
import json
import secrets
import time
import urllib.parse
import webbrowser
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
TOKEN_FILE = ROOT / "brain" / "tiktok_token.json"
REDIRECT_URI = "http://localhost:8765/callback"
SCOPES = "user.info.basic,video.upload,video.publish,video.list"


def main() -> None:
    print("=== CONEXIÓN OFICIAL TIKTOK API v2 — MONOPOLIO CERO ===")
    client_key = input("1. Pega tu TIKTOK_CLIENT_KEY: ").strip()
    client_secret = input("2. Pega tu TIKTOK_CLIENT_SECRET: ").strip()
    if not client_key or not client_secret:
        print("❌ Faltan Client Key o Client Secret.")
        return

    state = secrets.token_urlsafe(16)
    auth_url = (
        "https://www.tiktok.com/v2/auth/authorize/?"
        + urllib.parse.urlencode({
            "client_key": client_key,
            "scope": SCOPES,
            "response_type": "code",
            "redirect_uri": REDIRECT_URI,
            "state": state,
        })
    )

    code_holder = {"code": ""}

    class CallbackHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            code_holder["code"] = (qs.get("code") or [""])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<h2>TikTok autorizado correctamente. Ya puedes cerrar esta ventana.</h2>")

        def log_message(self, format, *args):
            return

    server = http.server.HTTPServer(("localhost", 8765), CallbackHandler)
    print("\n🌐 Abriendo navegador para autorizar tu cuenta de TikTok...")
    webbrowser.open(auth_url)
    server.handle_request()
    server.server_close()

    code = code_holder["code"]
    if not code:
        print("❌ No se recibió código OAuth de TikTok.")
        return

    resp = requests.post(
        "https://open.tiktokapis.com/v2/oauth/token/",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data={
            "client_key": client_key,
            "client_secret": client_secret,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": REDIRECT_URI,
        },
        timeout=30,
    )
    data = resp.json()
    if resp.status_code != 200 or not data.get("access_token"):
        print(f"❌ Error obteniendo token de TikTok: {data}")
        return

    data["expires_at"] = time.time() + float(data.get("expires_in", 86400))
    data["client_key"] = client_key
    data["client_secret"] = client_secret
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    b64 = base64.b64encode(TOKEN_FILE.read_bytes()).decode("ascii")
    print(f"\n✅ Token guardado en: {TOKEN_FILE}")
    print("\nCopia/sube estos 3 secretos a HeatoX/monopolio-cero-auto:")
    print(f"  TIKTOK_CLIENT_KEY    = {client_key}")
    print(f"  TIKTOK_CLIENT_SECRET = {client_secret}")
    print(f"  TIKTOK_TOKEN_B64     = {b64[:40]}... (len={len(b64)})")


if __name__ == "__main__":
    main()
