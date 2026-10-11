"""Utilidades de resiliencia de red — Retry con backoff exponencial.

Decorator `@retry_download` para funciones que hacen HTTP requests a APIs
externas (Wikimedia, Pexels, Pixabay). Reintenta hasta N veces con backoff
exponencial ante fallos transitorios (timeout, 429, 500, 503).
"""

import time
import functools
import urllib.error
from typing import Callable, Any


def retry_download(attempts: int = 3, base_delay: float = 1.5, verbose: bool = True):
    """Decorator que reintenta una función N veces con backoff exponencial.

    Captura: ConnectionError, TimeoutError, urllib.error.URLError,
    OSError (socket), y cualquier excepción con '429', '503', '500' en el mensaje.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exc = None
            for attempt in range(1, attempts + 1):
                try:
                    return func(*args, **kwargs)
                except (ConnectionError, TimeoutError, urllib.error.URLError, OSError) as e:
                    last_exc = e
                    if attempt < attempts:
                        delay = base_delay * (2 ** (attempt - 1))
                        if verbose:
                            print(f"[retry] ⚠️ {func.__name__} falló (intento {attempt}/{attempts}): {e}. Reintentando en {delay:.1f}s...")
                        time.sleep(delay)
                    else:
                        if verbose:
                            print(f"[retry] ❌ {func.__name__} falló tras {attempts} intentos: {e}")
                except Exception as e:
                    err_str = str(e).lower()
                    if any(code in err_str for code in ('429', '503', '500', 'rate limit', 'timeout', 'timed out')):
                        last_exc = e
                        if attempt < attempts:
                            delay = base_delay * (2 ** (attempt - 1))
                            if verbose:
                                print(f"[retry] ⚠️ {func.__name__} error transitorio (intento {attempt}/{attempts}): {e}. Reintentando en {delay:.1f}s...")
                            time.sleep(delay)
                        else:
                            if verbose:
                                print(f"[retry] ❌ {func.__name__} falló tras {attempts} intentos: {e}")
                    else:
                        raise
            raise last_exc
        return wrapper
    return decorator


def safe_ffmpeg_run(cmd: list, description: str = "FFmpeg", timeout: int = 120) -> tuple:
    """Ejecuta un comando FFmpeg capturando stderr para diagnóstico.

    Retorna (returncode, stderr_text). Si falla, imprime las últimas 3 líneas de error.
    """
    import subprocess
    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
            encoding='utf-8',
            errors='replace'
        )
        if result.returncode != 0:
            err_lines = [l for l in (result.stderr or "").strip().split('\n') if l.strip()]
            tail = err_lines[-3:] if len(err_lines) > 3 else err_lines
            print(f"[ffmpeg] ❌ {description} falló (code {result.returncode}):")
            for line in tail:
                print(f"  {line}")
        return result.returncode, result.stderr or ""
    except subprocess.TimeoutExpired:
        print(f"[ffmpeg] ⏰ {description} excedió timeout de {timeout}s")
        return -1, "TIMEOUT"
    except Exception as e:
        print(f"[ffmpeg] ❌ {description} error inesperado: {e}")
        return -1, str(e)
