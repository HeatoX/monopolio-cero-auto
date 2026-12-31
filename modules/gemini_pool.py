"""Gestor y Pool de Múltiples Claves API de Google Gemini / Veo.
Permite tener 3 (o más) API keys activas simultáneamente:
- Si una clave da error 429 (Cuota agotada), 503 (Servidor saturado) o 403,
  conmuta automáticamente a la siguiente clave sin detener la producción.
- Distribuye la carga y maximiza el uptime y la cuota gratuita.
"""

import os
import threading
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

CONFIG_DIR = Path(__file__).resolve().parents[1] / "config"
load_dotenv(CONFIG_DIR / ".env")

_lock = threading.Lock()
_current_index = 0
_cached_keys = None


def get_all_gemini_keys() -> list[str]:
    """Carga y limpia todas las API keys configuradas en .env."""
    global _cached_keys
    load_dotenv(CONFIG_DIR / ".env", override=True)
    keys = []

    # 1. Lista separada por comas en GEMINI_API_KEYS
    raw_list = os.getenv("GEMINI_API_KEYS", "")
    if raw_list:
        for k in raw_list.split(","):
            k_clean = k.strip().strip("'").strip('"')
            if k_clean and k_clean not in keys:
                keys.append(k_clean)

    # 2. Claves individuales numeradas
    for i in range(1, 10):
        k_num = (os.getenv(f"GEMINI_API_KEY_{i}") or "").strip().strip("'").strip('"')
        if k_num and k_num not in keys:
            keys.append(k_num)

    # 3. Clave base
    k_base = (os.getenv("GEMINI_API_KEY") or "").strip().strip("'").strip('"')
    if k_base and k_base not in keys:
        keys.append(k_base)

    if not keys:
        raise ValueError("No se encontraron claves de Google Gemini en config/.env")

    _cached_keys = keys
    return keys


def get_active_gemini_key() -> str:
    """Devuelve la clave API actualmente activa."""
    global _current_index
    keys = get_all_gemini_keys()
    with _lock:
        if _current_index >= len(keys):
            _current_index = 0
        return keys[_current_index]


def rotate_to_next_key(reason: str = "") -> str:
    """Avanza a la siguiente clave del pool tras un fallo."""
    global _current_index
    keys = get_all_gemini_keys()
    with _lock:
        if not keys:
            return ""
        old_idx = _current_index
        _current_index = (_current_index + 1) % len(keys)
        new_key = keys[_current_index]
        old_key = keys[old_idx]
        print(f"[gemini_pool] [ROTACION] Conmutando clave (...{old_key[-8:]} -> ...{new_key[-8:]}). Razon: {reason}")
        return new_key


def get_active_gemini_client() -> genai.Client:
    """Devuelve una instancia de cliente de Google GenAI (v1beta) con la clave activa."""
    return genai.Client(api_key=get_active_gemini_key(), http_options=types.HttpOptions(api_version="v1beta", timeout=45_000))


def execute_with_key_failover(operation_func, max_key_rotations: int = None):
    """Ejecuta una función que recibe (client, api_key). Si falla por cuota o red,
    rota de clave automáticamente y reintenta con la siguiente disponible.
    """
    keys = get_all_gemini_keys()
    max_tries = max_key_rotations or (len(keys) * 2)

    last_error = None
    for attempt in range(max_tries):
        key = get_active_gemini_key()
        client = genai.Client(api_key=key, http_options=types.HttpOptions(api_version="v1beta", timeout=45_000))
        try:
            return operation_func(client, key)
        except Exception as e:
            last_error = e
            err_str = str(e)
            is_quota_or_server = any(k in err_str for k in ("429", "RESOURCE_EXHAUSTED", "quota", "503", "UNAVAILABLE", "overloaded", "403"))
            if is_quota_or_server and attempt < max_tries - 1:
                rotate_to_next_key(reason=f"Error {err_str[:80]}")
                continue
            else:
                raise e

    raise last_error
