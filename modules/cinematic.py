"""Motor Cinematográfico Local — Parallax 2.5D estilo MagnatesMedia.

Convierte una imagen fija en un plano de cine con profundidad real:
1. Separa el sujeto del fondo con IA (rembg / U²-Net) -> capa frontal con alfa.
2. Reconstruye el fondo detrás del sujeto (inpainting OpenCV) + desenfoque de profundidad.
3. Anima ambas capas a velocidades distintas (parallax) con cámara virtual:
   dolly-in, dolly-out, paneos laterales, tilts y drift — con easing orgánico.
4. Movimiento SUB-PÍXEL (cv2.warpAffine bilineal): cero temblor (el 'jitter' típico de zoompan).
5. Partículas de polvo flotando en la luz (dust motes) para dar vida y atmósfera.

Si la imagen no tiene un sujeto claro, se usa la misma cámara virtual en una sola capa
(Ken Burns de calidad cine, sin temblor).
"""

from __future__ import annotations

import math
import os
import random
import subprocess
from pathlib import Path

import cv2
import numpy as np

FFMPEG_BIN = r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]

W, H, FPS = 1920, 1080, 24
OVERSCAN = 1.20  # el lienzo es 20% más grande que la salida para poder mover la cámara

_REMBG_SESSION = None


# ----------------------------------------------------------------------------
# Utilidades de imagen
# ----------------------------------------------------------------------------

def _imread(path: Path) -> np.ndarray:
    data = np.fromfile(str(path), dtype=np.uint8)  # soporta rutas con acentos en Windows
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError(f"No se pudo leer la imagen: {path}")
    return img


def _imwrite(path: Path, img: np.ndarray) -> None:
    ext = path.suffix.lower()
    ok, buf = cv2.imencode(ext, img, [cv2.IMWRITE_JPEG_QUALITY, 95] if ext in (".jpg", ".jpeg") else [])
    if ok:
        buf.tofile(str(path))


def load_cover(path: Path, overscan: float = OVERSCAN) -> np.ndarray:
    """Carga la imagen, recorta barras pillarbox si existen, y la escala para CUBRIR un lienzo de (W*overscan x H*overscan)."""
    img = _imread(path)
    try:
        from modules.visual_fallback import strip_pillarbox_frame
        img = strip_pillarbox_frame(img)
    except Exception:
        pass
    cw, ch = int(round(W * overscan)), int(round(H * overscan))
    ih, iw = img.shape[:2]
    s = max(cw / iw, ch / ih)
    nw, nh = int(math.ceil(iw * s)), int(math.ceil(ih * s))
    img = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LANCZOS4 if s > 1 else cv2.INTER_AREA)
    x0, y0 = (nw - cw) // 2, (nh - ch) // 2
    img = img[y0:y0 + ch, x0:x0 + cw]
    if s > 1.05:  # recuperar nitidez tras el reescalado
        blur = cv2.GaussianBlur(img, (0, 0), 1.2)
        img = cv2.addWeighted(img, 1.35, blur, -0.35, 0)
    return img


# ----------------------------------------------------------------------------
# Separación de capas (sujeto / fondo)
# ----------------------------------------------------------------------------

def _get_rembg_session():
    global _REMBG_SESSION
    if _REMBG_SESSION is None:
        from rembg import new_session
        _REMBG_SESSION = new_session("u2net")
    return _REMBG_SESSION


def extract_layers(canvas: np.ndarray, cache_key: str, cache_dir: Path):
    """Desactivado para documentales de élite (HBO/Discovery):
    Las fotografías de archivo y paisajes se respetan intactas sin recortes artificiales (cero stickers o árboles flotantes).
    """
    return None


def _alpha_bbox(alpha: np.ndarray):
    return None


# ----------------------------------------------------------------------------
# Cámara virtual estilo Discovery / HBO / Netflix (Ken Burns cinematográfico)
# Movimientos sutiles (2% - 3.8% de desplazamiento), cero oscilaciones, cero mareos
# ----------------------------------------------------------------------------

def _ease(p: float) -> float:
    """Ease-in-out senoidal: arranque y frenado orgánicos como una grúa real."""
    p = min(1.0, max(0.0, p))
    return 0.5 - 0.5 * math.cos(math.pi * p)


MOTIONS = {
    # Zoom lento hacia adelante (el estándar de oro del cine documental)
    "push_in":    dict(bz=(1.000, 1.036), fz=(1.000, 1.036), px=(0.0, 0.0),     py=(0.0, 0.0)),
    # Deszoom sutil revelador
    "pull_out":   dict(bz=(1.036, 1.000), fz=(1.036, 1.000), px=(0.0, 0.0),     py=(0.0, 0.0)),
    # Paneo lateral suave (1.5% del ancho, manteniendo el encuadre estable)
    "pan_left":   dict(bz=(1.025, 1.025), fz=(1.025, 1.025), px=(0.18, -0.18),  py=(0.0, 0.0)),
    "pan_right":  dict(bz=(1.025, 1.025), fz=(1.025, 1.025), px=(-0.18, 0.18),  py=(0.0, 0.0)),
    # Tilt sutil vertical
    "tilt_up":    dict(bz=(1.025, 1.025), fz=(1.025, 1.025), px=(0.0, 0.0),     py=(0.12, -0.12)),
    "tilt_down":  dict(bz=(1.025, 1.025), fz=(1.025, 1.025), px=(0.0, 0.0),     py=(-0.12, 0.12)),
    # Deriva suave casi imperceptible
    "drift":      dict(bz=(1.010, 1.032), fz=(1.010, 1.032), px=(-0.08, 0.08),  py=(0.04, -0.04)),
    "orbit":      dict(bz=(1.015, 1.032), fz=(1.015, 1.032), px=(0.10, -0.10),  py=(-0.04, 0.04)),
    # Macro documental
    "macro_push": dict(bz=(1.060, 1.100), fz=(1.060, 1.100), px=(0.0, 0.0),     py=(0.0, 0.0)),
    "macro_drift":dict(bz=(1.080, 1.055), fz=(1.080, 1.055), px=(-0.06, 0.06),  py=(0.03, -0.03)),
}
PARALLAX_GAIN = 1.0  # Sin desfases artificiales de capas


def motion_from_text(text: str | None, fallback: str = "push_in") -> str:
    t = (text or "").lower()
    if "macro" in t or "detail" in t or "close-up" in t or "primer plano" in t:
        return "macro_push" if "push" in t or "in" in t else "macro_drift"
    if "pull" in t or "zoom out" in t or "dolly out" in t or "alej" in t:
        return "pull_out"
    if "pan-left" in t or "pan left" in t or "izquierda" in t:
        return "pan_left"
    if "pan-right" in t or "pan right" in t or "derecha" in t:
        return "pan_right"
    if "tilt-up" in t or "tilt up" in t or "crane up" in t:
        return "tilt_up"
    if "tilt-down" in t or "tilt down" in t:
        return "tilt_down"
    if "orbit" in t or "arc" in t:
        return "orbit"
    if "drift" in t or "float" in t:
        return "drift"
    if "push" in t or "dolly in" in t or "zoom in" in t:
        return "push_in"
    return fallback


def _affine(z: float, px_frac: float, py_frac: float, cw: int, ch: int) -> np.ndarray:
    """Matriz que mapea el lienzo -> salida W x H con zoom z y paneo (fracción del margen)."""
    max_px = max(0.0, cw / 2 - W / (2 * z)) * 0.96
    max_py = max(0.0, ch / 2 - H / (2 * z)) * 0.96
    cx = cw / 2 + px_frac * max_px
    cy = ch / 2 + py_frac * max_py
    return np.array([[z, 0, W / 2 - z * cx], [0, z, H / 2 - z * cy]], dtype=np.float32)


# ----------------------------------------------------------------------------
# Partículas de polvo (dust motes en la luz volumétrica)
# ----------------------------------------------------------------------------

class _Dust:
    def __init__(self, n: int, rng: random.Random):
        self.p = [
            [rng.uniform(0, W), rng.uniform(0, H), rng.uniform(-6, 10), rng.uniform(-12, -3),
             rng.uniform(1.0, 3.2), rng.uniform(25, 85), rng.uniform(0, 6.28), rng.uniform(0.6, 2.0)]
            for _ in range(n)
        ]
        self.layer = np.zeros((H, W, 3), np.uint8)

    def render(self, t: float) -> np.ndarray:
        self.layer[:] = 0
        for x0, y0, vx, vy, r, lum, ph, fq in self.p:
            x = (x0 + vx * t + 14 * math.sin(t * 0.3 + ph)) % W
            y = (y0 + vy * t) % H
            a = lum * (0.55 + 0.45 * math.sin(t * fq + ph))
            c = int(max(0, a))
            cv2.circle(self.layer, (int(x * 4), int(y * 4)), int(r * 4), (c, int(c * 0.95), int(c * 0.85)),
                       -1, lineType=cv2.LINE_AA, shift=2)
        return cv2.GaussianBlur(self.layer, (0, 0), 1.1)


# ----------------------------------------------------------------------------
# Render de un plano
# ----------------------------------------------------------------------------

def render_shot(image_path: Path, out_mp4: Path, duration: float, motion: str = "push_in",
                use_layers: bool = False, cache_dir: Path | None = None, dust: bool = True,
                seed: int | None = None, crf: int = 16) -> Path:
    """Renderiza un plano cinematográfico documental sobrio (Ken Burns sub-píxel de élite) a 1920x1080@24."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed if seed is not None else hash((str(image_path), motion)) & 0xFFFF)
    spec = MOTIONS.get(motion, MOTIONS["push_in"])
    frames = max(1, int(round(duration * FPS)))

    canvas = load_cover(image_path)
    ch, cw = canvas.shape[:2]
    layers = None
    if use_layers:
        layers = extract_layers(canvas, f"{image_path.stem}", cache_dir or (out_mp4.parent / "_layers"))

    if layers:
        bg, fg, bbox = layers
        fg_rgb = np.ascontiguousarray(fg[:, :, :3])
        fg_a = np.ascontiguousarray(fg[:, :, 3])
    else:
        bg, fg_rgb, fg_a, bbox = canvas, None, None, None

    dust_fx = _Dust(rng.randint(28, 46), rng) if dust else None

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "faster", "-crf", str(crf), "-pix_fmt", "yuv420p",
        "-r", str(FPS), str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i in range(frames):
            t = i / FPS
            e = _ease(i / max(1, frames - 1))
            bz = spec["bz"][0] + (spec["bz"][1] - spec["bz"][0]) * e
            px = spec["px"][0] + (spec["px"][1] - spec["px"][0]) * e
            py = spec["py"][0] + (spec["py"][1] - spec["py"][0]) * e
            frame = cv2.warpAffine(bg, _affine(bz, px, py, cw, ch), (W, H),
                                   flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            if fg_rgb is not None:
                fz = spec["fz"][0] + (spec["fz"][1] - spec["fz"][0]) * e
                fpx = max(-1.0, min(1.0, px * PARALLAX_GAIN))
                fpy = max(-1.0, min(1.0, py * PARALLAX_GAIN))
                M = _affine(fz, fpx, fpy, cw, ch)
                # Solo componer en la región ocupada por el sujeto (rápido)
                x0, y0, x1, y1 = bbox
                corners = np.array([[x0, y0, 1], [x1, y0, 1], [x0, y1, 1], [x1, y1, 1]], np.float32) @ M.T
                rx0 = max(0, int(corners[:, 0].min()) - 2); rx1 = min(W, int(corners[:, 0].max()) + 3)
                ry0 = max(0, int(corners[:, 1].min()) - 2); ry1 = min(H, int(corners[:, 1].max()) + 3)
                if rx1 > rx0 and ry1 > ry0:
                    Mr = M.copy(); Mr[0, 2] -= rx0; Mr[1, 2] -= ry0
                    size = (rx1 - rx0, ry1 - ry0)
                    f_rgb = cv2.warpAffine(fg_rgb, Mr, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
                    f_a = cv2.warpAffine(fg_a, Mr, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
                    a = (f_a.astype(np.float32) / 255.0)[:, :, None]
                    roi = frame[ry0:ry1, rx0:rx1].astype(np.float32)
                    frame[ry0:ry1, rx0:rx1] = (roi + (f_rgb.astype(np.float32) - roi) * a).astype(np.uint8)
            if dust_fx is not None:
                frame = cv2.add(frame, dust_fx.render(t))
            # Sombreado óptico inferior sutil (último 18% de pantalla) estilo @fern-tv / @LEMMiNO
            # para garantizar que los subtítulos blancos sean 100% legibles sobre cualquier imagen clara
            y_shade_start = int(H * 0.80)
            shade_curve = np.linspace(1.0, 0.62, H - y_shade_start, dtype=np.float32)[:, None, None]
            frame[y_shade_start:, :, :] = (frame[y_shade_start:, :, :].astype(np.float32) * shade_curve).astype(np.uint8)
            # Retícula óptica forense minimalista en esquinas estilo @fern-tv / @Simplicissimus
            c_col = (55, 165, 215)
            for (cx0, cy0, dx, dy) in ((56, 44, 22, 22), (W - 56, 44, -22, 22), (56, H - 108, 22, -22), (W - 56, H - 108, -22, -22)):
                cv2.line(frame, (cx0, cy0), (cx0 + dx, cy0), c_col, 1, cv2.LINE_AA)
                cv2.line(frame, (cx0, cy0), (cx0, cy0 + dy), c_col, 1, cv2.LINE_AA)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        proc.wait()
    except Exception:
        proc.kill()
        raise
    if proc.returncode != 0:
        err = proc.stderr.read().decode(errors="ignore")[:300] if proc.stderr else ""
        raise RuntimeError(f"FFmpeg falló al codificar el plano: {err}")
    return out_mp4


def render_still_card(image_bgr: np.ndarray, out_mp4: Path, duration: float, motion: str = "push_in",
                      fade_in: float = 1.0, fade_out: float = 1.0) -> Path:
    """Renderiza una tarjeta (outro / título) desde una imagen en memoria con cámara suave y fundidos."""
    tmp = out_mp4.with_suffix(".card.jpg")
    _imwrite(tmp, image_bgr)
    raw = out_mp4.with_suffix(".raw.mp4")
    render_shot(tmp, raw, duration, motion=motion, use_layers=False, dust=True, seed=7)
    vf = f"fade=t=in:st=0:d={fade_in},fade=t=out:st={max(0.0, duration - fade_out)}:d={fade_out}"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-vf", vf,
                    "-c:v", "libx264", "-preset", "faster", "-crf", "16", "-pix_fmt", "yuv420p", str(out_mp4)])
    for p in (tmp, raw):
        try:
            p.unlink()
        except Exception:
            pass
    return out_mp4
