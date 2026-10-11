"""Motor de Motion Graphics estilo MagnatesMedia (100% local, GRATIS).

Renderiza fotograma a fotograma con PIL + OpenCV y codifica con FFmpeg (pipe), sin After Effects:

- render_title_card(): Título del video en DORADO METÁLICO con
    * entrada "slam" (escala 1.35 → 1.0) y tracking de letras que se cierra,
    * temblor de cámara + flash blanco en el impacto,
    * brillo (glow) dorado, sombra, barrido de luz sobre las letras,
    * líneas doradas que se expanden, marca del canal, partículas de polvo,
    * fondo: imagen del documental oscurecida y desenfocada con zoom lento.
- apply_text_slam(): Sobre un clip existente, estampa una cifra/nombre gigante
  ("92%", "ASML", "1984") con slam + temblor + flash + oscurecido central.
  Se usa en las escenas del COLD OPEN.
"""

import math
import os
import random
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FFMPEG_BIN = r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]

ROOT = Path(__file__).resolve().parents[1]
FONTS_DIR = ROOT / "assets" / "fonts"
W, H, FPS = 1920, 1080, 24

GOLD = np.array([212, 160, 23], dtype=np.float32)


# ------------------------------------------------------------------
# Utilidades
# ------------------------------------------------------------------

from modules.font_loader import load_font

def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return load_font(name, size)


def _ease_out(x): x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3
def _ease_in(x): x = min(1.0, max(0.0, x)); return x ** 3
def _ramp(t, a, b): return min(1.0, max(0.0, (t - a) / max(1e-6, b - a)))


def _encoder(out: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _wrap(text: str, max_chars: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > max_chars:
            lines.append(cur); cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines[:3]


def _text_mask(lines, font, tracking: float, cy: float, line_gap: float = 1.15) -> np.ndarray:
    """Máscara float32 [0,1] W×H con el texto centrado, con espaciado entre letras."""
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)
    asc, desc = font.getmetrics()
    lh = (asc + desc) * line_gap
    y0 = cy - lh * len(lines) / 2
    for li, line in enumerate(lines):
        widths = [font.getlength(ch) for ch in line]
        total = sum(widths) + tracking * max(0, len(line) - 1)
        x = (W - total) / 2
        y = y0 + li * lh
        for ch, cw in zip(line, widths):
            d.text((x, y), ch, font=font, fill=255)
            x += cw + tracking
    return np.asarray(img, dtype=np.float32) / 255.0


def _scale_about(arr: np.ndarray, s: float, cx: float, cy: float) -> np.ndarray:
    if abs(s - 1.0) < 1e-3:
        return arr
    M = cv2.getRotationMatrix2D((cx, cy), 0, s)
    return cv2.warpAffine(arr, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)


def _shift(frame: np.ndarray, dx: float, dy: float) -> np.ndarray:
    if abs(dx) < 0.3 and abs(dy) < 0.3:
        return frame
    M = np.float32([[1.03, 0, dx - W * 0.015], [0, 1.03, dy - H * 0.015]])  # leve zoom para ocultar bordes
    return cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def _blur_small(mask: np.ndarray, k: int) -> np.ndarray:
    """Desenfoque rápido: reduce 4x, desenfoca y vuelve a escalar."""
    small = cv2.resize(mask, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    k = max(3, (k // 4) | 1)
    small = cv2.GaussianBlur(small, (k, k), 0)
    return cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)


def _gold_gradient() -> np.ndarray:
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    top = np.array([255, 240, 185], np.float32)
    mid = np.array([224, 172, 40], np.float32)
    bot = np.array([150, 100, 12], np.float32)
    g = np.where(y < 0.5, top + (mid - top) * (y / 0.5), mid + (bot - mid) * ((y - 0.5) / 0.5))
    return np.repeat(g[:, None, :], W, axis=1).reshape(H, W, 3)


_VIGNETTE = None


def _vignette() -> np.ndarray:
    global _VIGNETTE
    if _VIGNETTE is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        _VIGNETTE = np.clip(1.0 - r * 0.75, 0.0, 1.0)
    return _VIGNETTE


class _Dust:
    def __init__(self, n=70, seed=7):
        rng = random.Random(seed)
        self.p = [[rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1, 3.2),
                   rng.uniform(-12, 12), rng.uniform(-20, -4), rng.uniform(0.15, 0.55)] for _ in range(n)]

    def draw(self, frame: np.ndarray, dt: float):
        layer = np.zeros((H, W), np.float32)
        for q in self.p:
            q[0] = (q[0] + q[3] * dt) % W
            q[1] = (q[1] + q[4] * dt) % H
            cv2.circle(layer, (int(q[0]), int(q[1])), int(q[2]), q[5], -1, lineType=cv2.LINE_AA)
        layer = cv2.GaussianBlur(layer, (5, 5), 0)
        frame += layer[..., None] * np.array([255, 225, 160], np.float32)


def _load_bg(bg_image) -> np.ndarray | None:
    if not bg_image or not Path(bg_image).exists():
        return None
    img = cv2.imread(str(bg_image))
    if img is None:
        return None
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    bw, bh = int(W * 1.12), int(H * 1.12)
    h, w = img.shape[:2]
    s = max(bw / w, bh / h)
    img = cv2.resize(img, (int(w * s) + 1, int(h * s) + 1), interpolation=cv2.INTER_AREA)
    y0, x0 = (img.shape[0] - bh) // 2, (img.shape[1] - bw) // 2
    img = img[y0:y0 + bh, x0:x0 + bw]
    img = cv2.GaussianBlur(img, (0, 0), 7)
    return img.astype(np.float32) * 0.28


# ------------------------------------------------------------------
# TITLE CARD
# ------------------------------------------------------------------

def render_title_card(title: str, out: Path, duration: float = 4.0,
                      brand: str = "MONOPOLIO CERO", bg_image: Path = None) -> Path | None:
    """Renderiza el title card dorado animado (≈ 6-12 s de render para 4 s de video)."""
    title = (title or brand).upper().strip()
    title = re.sub(r'^(?:ESTO\s+ES|THIS\s+IS)\s*:\s*', '', title, flags=re.IGNORECASE).strip()
    subtitle = ""
    if ":" in title:
        main_part, subtitle = [x.strip() for x in title.split(":", 1)]
        title = main_part
    lines = _wrap(title, 26 if len(title) > 26 else 38)
    size = (180 if len(title) <= 10 else 130) if len(lines) == 1 else 92 if len(lines) == 2 else 72
    font = _font("Cinzel.ttf", size)
    # Ajustar tamaño para que quepa en 1580 px (margen seguro garantizado)
    while size > 40 and max(font.getlength(l) for l in lines) > 1580:
        size -= 4
        font = _font("Cinzel.ttf", size)
    brand_font = _font("Montserrat.ttf", 26)

    cx, cy = W / 2, H * (0.42 if subtitle else 0.47)
    gold = _gold_gradient()
    bg = _load_bg(bg_image)
    vig = _vignette()[..., None]
    dust = _Dust()
    rng = random.Random(42)

    text_bottom = cy + size * len(lines) * 0.62
    sub_mask = None
    if subtitle:
        sub_lines = _wrap(subtitle, 52)
        sub_font = _font("Montserrat.ttf", 40)
        sub_y = text_bottom + 40 + 30 * len(sub_lines)
        sub_mask = _text_mask(sub_lines, sub_font, 6, sub_y)
        text_bottom = sub_y + 30 * len(sub_lines)
    brand_mask_static = _text_mask([brand], brand_font, 14, text_bottom + 90)
    line_y = int(text_bottom + 45)

    n = int(duration * FPS)
    t_imp = 0.35
    enc = _encoder(out)
    try:
        from modules.visual_fallback import cinematic_backdrop, smart_fit
        for f in range(n):
            t = f / FPS
            # --- Fondo con zoom lento ---
            if bg is not None:
                z = 1.0 + 0.06 * (t / duration)
                bh, bw = bg.shape[:2]
                cw, ch = int(W / z * 1.12 / 1.12), int(H / z)
                x0, y0 = (bw - cw) // 2, (bh - ch) // 2
                frame = smart_fit(bg[y0:y0 + ch, x0:x0 + cw], W, H).astype(np.float32)
            else:
                frame = cinematic_backdrop(W, H).astype(np.float32)
            frame = frame * (0.35 + 0.65 * vig)

            # --- Título: slam + tracking ---
            tracking = 48 - 40 * _ease_out(t / 1.6)
            mask = _text_mask(lines, font, tracking, cy)
            s = 1.35 - 0.35 * _ease_in(t / t_imp) if t < t_imp else 1.0
            mask = _scale_about(mask, s, cx, cy) * _ramp(t, 0.0, 0.18)

            # Sombra + glow
            shadow = np.roll(_blur_small(mask, 31), (10, 8), axis=(0, 1))
            frame *= (1 - 0.75 * shadow[..., None])
            glow = _blur_small(mask, 61)
            pulse = 0.55 + 0.25 * math.exp(-6 * max(0.0, t - t_imp))
            frame += glow[..., None] * GOLD * pulse

            # Relleno dorado metálico + barrido de luz
            m3 = mask[..., None]
            frame = frame * (1 - m3) + gold * m3
            sweep_pos = -400 + 2800 * _ramp(t, 1.0, 2.3)
            xx = np.arange(W, dtype=np.float32)[None, :]
            yy = np.arange(H, dtype=np.float32)[:, None]
            band = np.clip(1 - np.abs((xx + yy * 0.45) - sweep_pos) / 110, 0, 1)
            frame += (band * mask)[..., None] * 230

            # Líneas doradas que se expanden + marca
            lw = int(520 * _ease_out(_ramp(t, 0.55, 1.3)))
            if lw > 2:
                a = 0.9
                cv2.line(frame, (int(cx - lw), line_y), (int(cx - 30), line_y), (212 * a, 160 * a, 23 * a), 2, cv2.LINE_AA)
                cv2.line(frame, (int(cx + 30), line_y), (int(cx + lw), line_y), (212 * a, 160 * a, 23 * a), 2, cv2.LINE_AA)
                cv2.circle(frame, (int(cx), line_y), 4, (230, 180, 50), -1, cv2.LINE_AA)
            ba = _ramp(t, 0.9, 1.6)
            if ba > 0:
                frame = frame * (1 - brand_mask_static[..., None] * ba) + \
                    brand_mask_static[..., None] * ba * np.array([215, 205, 185], np.float32)
            if sub_mask is not None:
                sa = _ease_out(_ramp(t, 0.6, 1.2))
                if sa > 0:
                    sm = np.roll(sub_mask, int(25 * (1 - sa)), axis=0) * sa
                    frame = frame * (1 - sm[..., None]) + sm[..., None] * np.array([240, 232, 215], np.float32)

            dust.draw(frame, 1 / FPS)

            # Impacto: flash + temblor
            if t >= t_imp:
                dt_i = t - t_imp
                flash = 0.55 * math.exp(-12 * dt_i)
                frame = frame * (1 - flash) + 255 * flash
                amp = 20 * math.exp(-9 * dt_i)
                frame = _shift(frame, rng.uniform(-amp, amp), rng.uniform(-amp, amp))

            # Fade out final
            fo = _ramp(t, duration - 0.55, duration)
            if fo > 0:
                frame *= (1 - fo)

            enc.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
    finally:
        enc.stdin.close()
        enc.wait()
    ok = out.exists() and out.stat().st_size > 5000
    print(f"[motion] Title card {'OK' if ok else 'FALLÓ'}: '{title}' ({duration}s)")
    return out if ok else None


# ------------------------------------------------------------------
# TEXT SLAM sobre un clip (cold open)
# ------------------------------------------------------------------

def _probe_duration(p: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=noprint_wrappers=1:nokey=1", str(p)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def apply_text_slam(clip_in: Path, out: Path, text: str, impact_at: float = 0.55,
                    style: str = "white") -> Path | None:
    """Estampa `text` gigante sobre el clip con slam + temblor + flash + oscurecido central."""
    text = (text or "").strip().upper()
    if not text or not clip_in.exists():
        return None
    dur = _probe_duration(clip_in)
    if dur <= 0:
        return None

    lines = _wrap(text, 14)
    longest = max(len(l) for l in lines)
    size = 260 if longest <= 6 else 200 if longest <= 10 else 150
    font = _font("BebasNeue.ttf", size)
    while size > 70 and max(font.getlength(l) for l in lines) > 1600:
        size -= 10
        font = _font("BebasNeue.ttf", size)
    cx, cy = W / 2, H * 0.5
    base_mask = _text_mask(lines, font, 6, cy, line_gap=1.0)
    glow_base = _blur_small(base_mask, 71)
    shadow_base = np.roll(_blur_small(base_mask, 25), (12, 10), axis=(0, 1))
    fill = np.array([255, 255, 255], np.float32) if style == "white" else GOLD
    vig = (1 - _vignette())  # 0 en el centro, 1 en bordes
    center_dark = (1 - vig)[..., None]  # 1 en el centro

    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(clip_in),
                            "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    enc = _encoder(out)
    rng = random.Random(hash(text) & 0xFFFF)
    t_in = impact_at - 0.2
    fsize = W * H * 3
    f = 0
    try:
        while True:
            buf = dec.stdout.read(fsize)
            if len(buf) < fsize:
                break
            t = f / FPS
            frame = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32)
            if t >= t_in:
                a_in = _ramp(t, t_in, impact_at)
                a_out = 1 - _ramp(t, dur - 0.6, dur - 0.1)
                alpha = a_in * a_out
                s = 2.2 - 1.2 * _ease_in(a_in) if t < impact_at else 1.0 + 0.04 * _ramp(t, impact_at, dur)
                mask = _scale_about(base_mask, s, cx, cy) * alpha
                glow = _scale_about(glow_base, s, cx, cy) * alpha
                shadow = _scale_about(shadow_base, s, cx, cy) * alpha
                frame *= (1 - 0.45 * alpha * center_dark)          # oscurecer el centro para legibilidad
                frame *= (1 - 0.8 * shadow[..., None])
                frame += glow[..., None] * GOLD * 0.7
                frame = frame * (1 - mask[..., None]) + fill * mask[..., None]
                if t >= impact_at:
                    dt_i = t - impact_at
                    flash = 0.45 * math.exp(-14 * dt_i)
                    frame = frame * (1 - flash) + 255 * flash
                    amp = 24 * math.exp(-10 * dt_i)
                    frame = _shift(frame, rng.uniform(-amp, amp), rng.uniform(-amp, amp))
            enc.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
            f += 1
    finally:
        dec.stdout.close()
        dec.wait()
        enc.stdin.close()
        enc.wait()
    ok = out.exists() and out.stat().st_size > 5000
    print(f"[motion] Text slam {'OK' if ok else 'FALLÓ'}: '{text}' ({dur:.1f}s)")
    return out if ok else None
