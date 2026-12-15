"""Módulo de Generación de Video por IA Gratuita (Hugging Face ZeroGPU Pool).

Usa gradio_client para conectarse a Spaces públicos con GPU gratuita (ZeroGPU):
- Wan 2.2 I2V (Alibaba Wan-Video)
- LTX-Video (Lightricks)

Rota los 11 tokens de Hugging Face desde 'Banda Msuical/brain/hf_tokens.json'
manteniendo el estado local en 'config/hf_video_state.json'.
"""

import os
import json
import time
import shutil
import subprocess
from pathlib import Path
from datetime import datetime, timedelta

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
_LOCAL_HF_TOKENS = Path(__file__).resolve().parents[1] / "brain" / "hf_tokens.json"
HF_TOKENS_PATH = _LOCAL_HF_TOKENS if _LOCAL_HF_TOKENS.exists() else Path(r"C:\Users\PABLO\Desktop\Banda Msuical\brain\hf_tokens.json")
STATE_PATH = CONFIG_DIR / "hf_video_state.json"

FFMPEG_BIN = r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]

# Lista de Spaces públicos verificados para Image-to-Video
SPACES = [
    {
        "name": "Wan-AI/Wan2.1-I2V-14B-480P",
        "type": "wan",
        "api_name": "/generate",
    },
    {
        "name": "Lightricks/LTX-Video",
        "type": "ltx",
        "api_name": "/generate",
    },
    {
        "name": "multimodalart/Wan2.1-I2V-14B",
        "type": "wan",
        "api_name": "/predict",
    }
]


def _load_tokens() -> list[str]:
    """Carga los tokens disponibles."""
    if not HF_TOKENS_PATH.exists():
        return []
    try:
        data = json.loads(HF_TOKENS_PATH.read_text(encoding="utf-8"))
        toks = data if isinstance(data, list) else data.get("tokens", [])
        clean = []
        for t in toks:
            val = t if isinstance(t, str) else (t.get("token") or t.get("value"))
            if val and val.startswith("hf_"):
                clean.append(val)
        return clean
    except Exception:
        return []


def _load_state() -> dict:
    if STATE_PATH.exists():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"active_index": 0, "exhausted_until": {}}


def _save_state(state: dict):
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")


def get_active_token() -> str | None:
    """Devuelve el token activo que tenga cuota disponible."""
    tokens = _load_tokens()
    if not tokens:
        return None
    state = _load_state()
    now_iso = datetime.now().isoformat()
    ex = state.get("exhausted_until", {})

    idx = state.get("active_index", 0)
    for _ in range(len(tokens)):
        t = tokens[idx % len(tokens)]
        until = ex.get(t[:10])
        if not until or until < now_iso:
            state["active_index"] = idx % len(tokens)
            _save_state(state)
            return t
        idx += 1

    # Todos agotados
    return None


def mark_token_exhausted(token: str, hours: int = 12):
    """Marca un token como agotado por X horas."""
    state = _load_state()
    key = token[:10]
    until = (datetime.now() + timedelta(hours=hours)).isoformat()
    state.setdefault("exhausted_until", {})[key] = until
    tokens = _load_tokens()
    if tokens:
        state["active_index"] = (state.get("active_index", 0) + 1) % len(tokens)
    _save_state(state)
    print(f"[hf_video] Token {key}... marcado como agotado hasta {until}")


def hf_status() -> dict:
    """Estado del pool de tokens Hugging Face."""
    tokens = _load_tokens()
    state = _load_state()
    now_iso = datetime.now().isoformat()
    ex = state.get("exhausted_until", {})
    available = 0
    for t in tokens:
        if ex.get(t[:10], "") < now_iso:
            available += 1
    return {
        "total_tokens": len(tokens),
        "available_tokens": available,
        "exhausted_tokens": len(tokens) - available,
        "active_index": state.get("active_index", 0)
    }


def generate_i2v(image_path: Path, prompt: str, out_mp4: Path, duration: float = 5.0, log=print) -> Path | None:
    """Genera un clip de video cinematográfico a partir de una imagen estática usando HF ZeroGPU."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    token = get_active_token()
    if not token:
        if log:
            log("[hf_video] ⚠️ Todos los tokens HF están agotados por cuota ZeroGPU.")
        return None

    try:
        from gradio_client import Client, handle_file
    except ImportError:
        if log:
            log("[hf_video] ⚠️ gradio_client no está instalado.")
        return None

    enhanced_prompt = f"Cinematic documentary film shot, slow dramatic camera move, high detail, 8k, moody lighting: {prompt}"

    for sp in SPACES:
        token = get_active_token()
        if not token:
            break
        space_name = sp["name"]
        if log:
            log(f"🎬 [HF ZeroGPU]: Probando Space '{space_name}' con token {token[:6]}... ({duration:.1f}s)")

        try:
            client = Client(space_name, hf_token=token)
            
            # Llamada al space
            result = None
            if sp["type"] == "wan":
                try:
                    result = client.predict(
                        image=handle_file(str(image_path)),
                        prompt=enhanced_prompt,
                        api_name=sp["api_name"]
                    )
                except Exception as e_predict:
                    # Intento alternativo por endpoints
                    result = client.predict(str(image_path), enhanced_prompt)
            elif sp["type"] == "ltx":
                try:
                    result = client.predict(
                        image=handle_file(str(image_path)),
                        prompt=enhanced_prompt,
                        negative_prompt="blurry, distorted, morphing, cartoon, text, watermark",
                        api_name=sp["api_name"]
                    )
                except Exception:
                    result = client.predict(str(image_path), enhanced_prompt)

            if result:
                raw_video_path = Path(result if isinstance(result, str) else result[0])
                if raw_video_path.exists() and raw_video_path.stat().st_size > 10000:
                    # Re-codificar a especificación exacta (1920x1080 24fps yuv420p)
                    from modules.animate import _fit_duration
                    tmp_conv = out_mp4.with_suffix(".hf_conv.mp4")
                    cmd = [
                        "ffmpeg", "-y", "-i", str(raw_video_path),
                        "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080",
                        "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
                        "-r", "24", "-an", str(tmp_conv)
                    ]
                    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                    
                    if tmp_conv.exists():
                        _fit_duration(tmp_conv, out_mp4, duration)
                        tmp_conv.unlink(missing_ok=True)
                        if log:
                            log(f"✅ [HF ZeroGPU]: Clip generado con éxito en '{space_name}'")
                        return out_mp4

        except Exception as e:
            err_msg = str(e).lower()
            if "gpu quota" in err_msg or "rate limit" in err_msg or "429" in err_msg or "exceeded" in err_msg:
                if log:
                    log(f"⚠️ [HF ZeroGPU]: Cuota excedida en token {token[:6]}... Rotando al siguiente.")
                mark_token_exhausted(token)
            else:
                if log:
                    log(f"⚠️ [HF ZeroGPU]: Error en space '{space_name}': {str(e)[:100]}")
                continue

    return None
