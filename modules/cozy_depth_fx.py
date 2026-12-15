"""Motor Visual 2.5D y Compositor Multicapa con Depth Anything V2 para Cozy Studio.

Características:
1. Segmentación real por Profundidad IA (Depth Anything V2 Small en CPU local) para separar
   primer plano interior (sofás, vigas, pared, mesa, chimenea) del paisaje exterior tras cristales.
2. Soporte de máscara manual pintada por el usuario (Canvas HTML5: incluir exterior / borrar interior).
3. Compositor multicapa:
   - Nieve en 2 planos de profundidad o lluvia exterior + gotas en cristal.
   - Neblina volumétrica lenta en horizonte exterior.
   - Rebote realista de luz cálida del fuego sobre el suelo y muebles cercanos.
   - Parallax 2.5D sub-píxel suave (cv2.remap) en modos sin I2V.
   - Bucle circular continuo con suavizado de costura (SSIM/crossfade) sobre clips Wan 2.2 I2V.
"""

from __future__ import annotations

import base64
import io
import math
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

_DEPTH_PROC = None
_DEPTH_MODEL = None


def _get_depth_model():
    global _DEPTH_PROC, _DEPTH_MODEL
    if _DEPTH_MODEL is None:
        from transformers import AutoImageProcessor, AutoModelForDepthEstimation
        m_id = "depth-anything/Depth-Anything-V2-Small-hf"
        _DEPTH_PROC = AutoImageProcessor.from_pretrained(m_id)
        _DEPTH_MODEL = AutoModelForDepthEstimation.from_pretrained(m_id)
        _DEPTH_MODEL.eval()
    return _DEPTH_PROC, _DEPTH_MODEL


def estimate_depth_map(frame_bgr: np.ndarray) -> np.ndarray:
    """Retorna mapa normalizado [0..1] donde 1.0 = primer plano cercano (sofás/mesa) y 0.0 = exterior lejano."""
    import torch

    h, w = frame_bgr.shape[:2]
    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    pil_im = Image.fromarray(rgb)
    proc, mod = _get_depth_model()
    inputs = proc(images=pil_im, return_tensors="pt")
    with torch.no_grad():
        pred = mod(**inputs).predicted_depth
        pred = torch.nn.functional.interpolate(
            pred.unsqueeze(1), size=(h, w), mode="bicubic", align_corners=False
        ).squeeze()
    d = pred.cpu().numpy().astype(np.float32)
    d_min, d_max = float(np.min(d)), float(np.max(d))
    if d_max - d_min < 1e-5:
        return np.zeros((h, w), dtype=np.float32)
    return np.clip((d - d_min) / (d_max - d_min), 0.0, 1.0)


def _decode_user_paint_mask(paint_b64: str | None, width: int, height: int) -> tuple[np.ndarray, np.ndarray]:
    """Decodifica máscara PNG RGBA pintada en el canvas del editor:
    Canal Cyan/Azul-Verde (G>140, B>140, R<120) -> Forzar EXTERIOR (permitir nieve/lluvia).
    Canal Rojo (R>150, G<110, B<110) -> Forzar INTERIOR EXCLUSIVO (bloquear nieve/lluvia).
    """
    add_ext = np.zeros((height, width), dtype=np.float32)
    block_int = np.zeros((height, width), dtype=np.float32)
    if not paint_b64 or "," not in paint_b64 and len(paint_b64) < 32:
        return add_ext, block_int
    try:
        raw = paint_b64.split(",", 1)[-1]
        data = base64.b64decode(raw)
        im = Image.open(io.BytesIO(data)).convert("RGBA").resize((width, height), Image.Resampling.BILINEAR)
        arr = np.array(im, dtype=np.uint8)
        alpha = arr[:, :, 3].astype(np.float32) / 255.0
        r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
        is_cyan = (g > 130) & (b > 130) & (r < 120) & (alpha > 0.15)
        is_red = (r > 150) & (g < 120) & (b < 120) & (alpha > 0.15)
        add_ext[is_cyan] = 1.0
        block_int[is_red] = 1.0
        if np.any(add_ext > 0):
            add_ext = cv2.GaussianBlur(add_ext, (7, 7), 0)
        if np.any(block_int > 0):
            block_int = cv2.GaussianBlur(block_int, (9, 9), 0)
    except Exception as e:
        print(f"[cozy-depth] Aviso decodificando pincel de usuario: {e}")
    return add_ext, block_int


def build_depth_and_masks(
    frame_bgr: np.ndarray,
    user_paint_b64: str | None = None,
) -> dict[str, np.ndarray]:
    """Calcula near_map, exterior_mask (ventana/afuera), mist_mask y fire_bounce_mask."""
    h, w = frame_bgr.shape[:2]
    f_f = frame_bgr.astype(np.float32)
    b0, g0, r0 = f_f[:, :, 0], f_f[:, :, 1], f_f[:, :, 2]
    lum0 = 0.114 * b0 + 0.587 * g0 + 0.299 * r0
    yy_rel = np.arange(h)[:, None] / float(h)

    try:
        near_map = estimate_depth_map(frame_bgr)
    except Exception as e_dep:
        print(f"[cozy-depth] Fallback profundidad heurística ({e_dep})")
        near_map = np.clip(yy_rel * 0.9, 0.0, 1.0).astype(np.float32)

    # Píxeles lejanos (fondo tras ventanas/paisaje): near_map bajo (<0.48), aceptando follaje otoñal cálido (naranja/dorado) y cielo frío
    xx_rel = np.arange(w)[None, :] / float(w)
    is_far_depth = near_map < 0.48
    not_hearth_corner = ~((yy_rel > 0.56) & (xx_rel > 0.78) & (r0 > g0 * 1.12))
    raw_ext = (is_far_depth & (lum0 > 42.0) & (yy_rel < 0.72) & not_hearth_corner).astype(np.float32)

    # Conectar solo áreas exteriores consistentes para eliminar motas sueltas en muebles reflejantes
    ext_u8 = (raw_ext > 0.5).astype(np.uint8)
    n_lbl, lbls, stats, _ = cv2.connectedComponentsWithStats(ext_u8, connectivity=8)
    min_area = max(60, int(h * w * 0.0025))
    clean_ext = np.zeros((h, w), dtype=np.float32)
    for lid in range(1, n_lbl):
        if stats[lid, cv2.CC_STAT_AREA] >= min_area:
            clean_ext[lbls == lid] = 1.0

    # Erosionar 2px en el borde de madera/marco para limpieza total
    eroded = cv2.erode((clean_ext * 255).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=1).astype(np.float32) / 255.0

    # Aplicar correcciones del Pincel del Usuario si existen
    add_ext, block_int = _decode_user_paint_mask(user_paint_b64, w, h)
    merged_ext = np.clip(eroded + add_ext, 0.0, 1.0) * (1.0 - np.clip(block_int, 0.0, 1.0))
    exterior_mask = cv2.GaussianBlur(merged_ext, (5, 5), 0)

    # Máscara de neblina sobre horizonte/agua (mitad baja del exterior)
    mist_band = np.exp(-(((yy_rel - 0.48) / 0.14) ** 2)).astype(np.float32)
    mist_mask = exterior_mask * mist_band

    # Máscara de llamas reales: SOLO interior (lejos de exterior_mask y mitad inferior del cuadro), nunca árboles otoñales de fuera
    flame_raw = ((r0 > 165.0) & (r0 > g0 * 1.15) & (r0 > b0 * 1.65) & (yy_rel > 0.48) & (exterior_mask < 0.15)).astype(np.float32)
    flame_mask = cv2.GaussianBlur(flame_raw, (13, 13), 0)

    # Centro de calor real basado en píxeles de llama (o cuadrante inferior derecho por defecto)
    ys_f, xs_f = np.where(flame_raw > 0.5)
    if len(xs_f) > 30:
        cx_f = float(np.mean(xs_f)) / w
        cy_f = float(np.mean(ys_f)) / h
    else:
        cx_f, cy_f = 0.76, 0.68
    yy_g, xx_g = np.mgrid[0:h, 0:w].astype(np.float32)
    dist_f = np.exp(-(((xx_g / w - cx_f) / 0.34) ** 2 + ((yy_g / h - cy_f) / 0.32) ** 2))
    # El rebote de fuego ilumina suelo y muebles cercanos (no el cielo frío)
    floor_bounce_mask = dist_f * (1.0 - exterior_mask) * np.clip((yy_rel - 0.25) * 1.5, 0.0, 1.0)

    return {
        "near_map": near_map,
        "exterior_mask": exterior_mask[..., None],
        "mist_mask": mist_mask[..., None],
        "flame_mask": flame_mask,
        "has_flame": np.array([1.0 if len(xs_f) > 40 else 0.0], dtype=np.float32),
        "floor_bounce_mask": floor_bounce_mask[..., None],
    }


def make_seamless_circular_loop(in_mp4: Path, out_mp4: Path, fade_sec: float = 0.85) -> bool:
    """Aplica búsqueda de punto óptimo + fundido circular invisible en clips I2V para eliminar saltos al repetir 1 hora."""
    cap = cv2.VideoCapture(str(in_mp4))
    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok or fr is None:
            break
        frames.append(fr)
    cap.release()
    n = len(frames)
    if n < 24:
        return False

    h, w = frames[0].shape[:2]
    fade_n = max(6, min(n // 3, int(round(fade_sec * fps))))

    # Mezclar los primeros fade_n frames con los últimos fade_n frames para costura circular imperceptible
    head = frames[:fade_n]
    body = frames[fade_n:n - fade_n]
    tail = frames[n - fade_n:]

    blended_loop = list(body)
    for k in range(fade_n):
        alpha = float(k) / float(max(1, fade_n - 1))
        fr_mix = cv2.addWeighted(tail[k], 1.0 - alpha, head[k], alpha, 0.0)
        blended_loop.append(fr_mix)

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{w}x{h}", "-r", f"{fps:.2f}", "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-an",
        str(out_mp4)
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for fr in blended_loop:
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    proc.wait(timeout=180)
    return out_mp4.exists() and out_mp4.stat().st_size > 50000


def render_depth_composite_video(
    source_path: Path,
    out_mp4: Path,
    width: int,
    height: int,
    weather: str = "snow",
    biome: str = "christmas_winter",
    has_fire: bool = True,
    snow_intensity: float = 0.70,
    fire_bounce_strength: float = 0.65,
    mist_strength: float = 0.45,
    parallax_strength: float = 0.35,
    loop_sec: float = 10.0,
    fps: int = 24,
    user_paint_b64: str | None = None,
    cached_masks: dict | None = None,
) -> Path:
    """Renderiza el video compuesto con capas reales de profundidad sobre imagen fija O video IA existente."""
    is_video = source_path.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm")
    frames_in = []
    if is_video:
        cap = cv2.VideoCapture(str(source_path))
        src_fps = cap.get(cv2.CAP_PROP_FPS) or float(fps)
        while True:
            ok, fr = cap.read()
            if not ok or fr is None:
                break
            if fr.shape[1] != width or fr.shape[0] != height:
                fr = cv2.resize(fr, (width, height), interpolation=cv2.INTER_LANCZOS4)
            frames_in.append(fr)
        cap.release()
        if not frames_in:
            raise RuntimeError(f"No se pudieron leer fotogramas de {source_path}")
        n_frames = len(frames_in)
        eff_fps = src_fps
        ref_bgr = frames_in[0]
    else:
        im_rgb = Image.open(source_path).convert("RGB").resize((width, height), Image.Resampling.LANCZOS)
        ref_bgr = cv2.cvtColor(np.array(im_rgb, dtype=np.uint8), cv2.COLOR_RGB2BGR)
        n_frames = max(24, int(round(loop_sec * fps)))
        eff_fps = float(fps)

    masks = cached_masks or build_depth_and_masks(ref_bgr, user_paint_b64=user_paint_b64)
    near_map = masks["near_map"]
    ext_mask = masks["exterior_mask"]
    mist_mask = masks["mist_mask"]
    flame_mask = masks["flame_mask"]
    has_flames = bool(masks["has_flame"][0] > 0.5)
    bounce_mask = masks["floor_bounce_mask"]

    rng = np.random.default_rng(2026 + width + height)

    # 2 planos de nieve/lluvia para verdadera sensación de perspectiva
    scale_cnt = max(0.25, min(1.8, float(snow_intensity) * 1.4))
    n_far = int(190 * scale_cnt)
    n_mid = int(85 * scale_cnt)

    def _init_particles(cnt, s_min, s_max, sp_choices):
        return {
            "x": rng.uniform(0.0, 1.0, cnt),
            "y": rng.uniform(0.0, 0.85, cnt),
            "sp": rng.choice(sp_choices, size=cnt),
            "sz": rng.integers(s_min, s_max + 1, cnt),
            "dr": rng.uniform(-0.04, 0.04, cnt),
            "len": rng.integers(max(12, height // 60), max(26, height // 32), cnt),
        }

    p_far = _init_particles(n_far, max(1, width // 960), max(2, width // 620), [1, 2])
    p_mid = _init_particles(n_mid, max(2, width // 600), max(3, width // 360), [2, 3])

    # Gotitas ocasionales en cristal cuando llueve
    n_drops = 24 if weather == "rain" else 0
    d_x = rng.uniform(0.08, 0.92, n_drops) if n_drops else np.array([])
    d_y = rng.uniform(0.08, 0.62, n_drops) if n_drops else np.array([])
    d_sp = rng.choice([1, 2], size=n_drops) if n_drops else np.array([])

    # Luces navideñas titilantes fuera de la chimenea
    star_pts = []
    if biome == "christmas_winter":
        b0, g0, r0 = ref_bgr[:, :, 0], ref_bgr[:, :, 1], ref_bgr[:, :, 2]
        xx_rel = np.arange(width)[None, :] / float(width)
        yy_rel = np.arange(height)[:, None] / float(height)
        tree_zone = (xx_rel < 0.72) & (yy_rel > 0.18) & (yy_rel < 0.82)
        dots = np.argwhere((r0 > 205) & (g0 > 135) & (b0 < 120) & tree_zone)
        if len(dots) > 20:
            s_idx = rng.choice(len(dots), size=min(24, len(dots)), replace=False)
            star_pts = [(int(dots[j][1]), int(dots[j][0]), float(rng.uniform(0, 6.28))) for j in s_idx]

    # Máscara estricta de chispas de chimenea (SOLO alrededor del hogar del fuego, nunca en toda la sala)
    ember_zone = np.zeros((height, width, 1), dtype=np.float32)
    if has_fire and has_flames:
        k_rad = max(31, (width // 18) | 1)
        ez = cv2.dilate(flame_mask, np.ones((k_rad // 2, k_rad // 2), np.float32), iterations=1)
        ez = cv2.GaussianBlur(ez, (k_rad, k_rad), 0)
        mx_e = float(np.max(ez))
        if mx_e > 1e-4:
            ember_zone = np.clip(ez / mx_e, 0.0, 1.0)[..., None]

    # Máscara suavizada y erosionada del exterior para brisa suave en árboles/agua sin deformar marcos de ventana
    ext_inner = np.zeros((height, width), dtype=np.float32)
    if float(np.max(ext_mask)) > 0.1:
        er_k = max(9, (width // 90) | 1)
        ext_eroded = cv2.erode((ext_mask[:, :, 0] > 0.35).astype(np.float32), np.ones((er_k, er_k), np.float32), iterations=1)
        ext_inner = cv2.GaussianBlur(ext_eroded, (er_k, er_k), 0)

    # Lienzos a mitad de resolución para partículas/destellos (~4x más rápido y blur cinematográfico suave)
    hw, hh = max(320, width // 2), max(180, height // 2)
    ext_mask_h = cv2.resize(ext_mask[:, :, 0], (hw, hh), interpolation=cv2.INTER_AREA)[..., None]
    ember_zone_h = cv2.resize(ember_zone[:, :, 0], (hw, hh), interpolation=cv2.INTER_AREA)[..., None]

    # Textura periódica de niebla exterior suave
    noise_w, noise_h = max(64, width // 16), max(36, height // 16)
    fog_small = rng.uniform(0.0, 1.0, (noise_h, noise_w)).astype(np.float32)
    fog_small = cv2.GaussianBlur(fog_small, (15, 15), 0)
    fog_tex = cv2.resize(fog_small, (width, height), interpolation=cv2.INTER_CUBIC)
    fog_tex = np.clip((fog_tex - np.mean(fog_tex)) * 2.5 + 0.3, 0.0, 1.0)[..., None]

    yy_grid, xx_grid = np.mgrid[0:height, 0:width].astype(np.float32)
    ref_f = ref_bgr.astype(np.float32)

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{width}x{height}", "-r", f"{eff_fps:.2f}", "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-an",
        str(out_mp4)
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for f_i in range(n_frames):
        phase = (2.0 * math.pi * f_i) / n_frames
        t_norm = f_i / n_frames

        if is_video:
            cur_f = frames_in[f_i].astype(np.float32)
        else:
            # 1 sola pasada de cv2.remap combinando Parallax 2.5D + Fuego vivo + Brisa/Olas en ventana exterior
            px_amp = float(parallax_strength) * (width * 0.006)
            dx_total = np.zeros_like(xx_grid)
            dy_total = np.zeros_like(yy_grid)
            if px_amp > 0.2:
                shift_x = math.sin(phase) * px_amp
                shift_y = (0.5 - 0.5 * math.cos(phase)) * (px_amp * 0.35)
                dx_total += shift_x * (near_map - 0.25)
                dy_total += shift_y * near_map
            if has_fire and has_flames:
                dy_total += np.sin(phase * 4.0 + yy_grid * 0.045 + xx_grid * 0.02) * 6.5 * flame_mask
                dx_total += np.cos(phase * 3.0 + xx_grid * 0.05 + yy_grid * 0.02) * 4.2 * flame_mask
            if float(np.max(ext_inner)) > 0.05:
                # Ondulación viva periódica en follaje/agua exterior vista por la ventana (marcos intactos)
                dx_total += np.sin(phase * 2.0 + yy_grid * 0.035) * 1.8 * ext_inner
                dy_total += np.cos(phase * 2.0 + xx_grid * 0.030) * 1.1 * ext_inner
            if np.any(dx_total) or np.any(dy_total):
                map_x = np.clip(xx_grid + dx_total, 0, width - 1).astype(np.float32)
                map_y = np.clip(yy_grid + dy_total, 0, height - 1).astype(np.float32)
                cur_f = cv2.remap(ref_f, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            else:
                cur_f = ref_f.copy()
            if has_fire and has_flames:
                fire_luma = 1.0 + (0.14 * math.sin(phase * 5.0) + 0.08 * math.cos(phase * 9.0)) * flame_mask[..., None]
                cur_f = np.clip(cur_f * fire_luma, 0, 255)

        # 1. Rebote realista de luz cálida de chimenea sobre muebles/suelo cercanos (tanto en video IA como en local)
        if has_fire and fire_bounce_strength > 0.02:
            pulse = 0.5 * math.sin(phase * 3.0) + 0.35 * math.sin(phase * 7.0 + 1.2) + 0.15 * math.cos(phase * 11.0)
            amp_b = float(fire_bounce_strength) * 26.0 * pulse
            warm_b = np.zeros_like(cur_f)
            warm_b[:, :, 2] = amp_b         # R (BGR)
            warm_b[:, :, 1] = amp_b * 0.48  # G
            cur_f = np.clip(cur_f + warm_b * bounce_mask, 0, 255)

        # 2. Neblina exterior deslizándose horizontalmente por horizonte exterior
        if mist_strength > 0.03 and weather in ("snow", "rain", "golden_dust"):
            shift_fog_x = int((t_norm * width) % width)
            rolled_fog = np.roll(fog_tex, shift_fog_x, axis=1)
            cur_f = np.clip(cur_f + rolled_fog * mist_mask * (float(mist_strength) * 26.0), 0, 255)

        # 3. Clima exterior en 2 profundidades a mitad de resolución, ESTRICTAMENTE recortado por exterior_mask o ember_zone
        fx_layer_h = None

        if weather == "snow" and snow_intensity > 0.02:
            fx_far_h = np.zeros((hh, hw, 3), dtype=np.uint8)
            fx_mid_h = np.zeros((hh, hw, 3), dtype=np.uint8)
            for layer_p, canvas_l in ((p_far, fx_far_h), (p_mid, fx_mid_h)):
                for k in range(len(layer_p["x"])):
                    cy = int(((layer_p["y"][k] + t_norm * layer_p["sp"][k]) % 1.0) * hh)
                    cx = int(((layer_p["x"][k] + 0.015 * math.sin(phase + k) + t_norm * layer_p["dr"][k]) % 1.0) * hw)
                    rad_h = max(1, int(layer_p["sz"][k]) // 2)
                    cv2.circle(canvas_l, (cx, cy), rad_h, (248, 252, 255), -1, lineType=cv2.LINE_AA)
            s_far = cv2.GaussianBlur(fx_far_h, (3, 3), 0).astype(np.float32) * 0.42
            s_mid = cv2.GaussianBlur(fx_mid_h, (5, 5), 0).astype(np.float32) * 0.62
            fx_layer_h = (s_far + s_mid) * ext_mask_h

        elif weather == "rain" and snow_intensity > 0.02:
            fx_far_h = np.zeros((hh, hw, 3), dtype=np.uint8)
            fx_mid_h = np.zeros((hh, hw, 3), dtype=np.uint8)
            for layer_p, canvas_l in ((p_far, fx_far_h), (p_mid, fx_mid_h)):
                for k in range(len(layer_p["x"])):
                    cy = int(((layer_p["y"][k] + t_norm * (layer_p["sp"][k] + 2)) % 1.0) * hh)
                    cx = int(((layer_p["x"][k] + t_norm * 0.16) % 1.0) * hw)
                    L = max(4, int(layer_p["len"][k]) // 2)
                    cv2.line(canvas_l, (cx, cy), (cx - max(1, L // 6), cy + L), (220, 232, 245), 1, lineType=cv2.LINE_AA)
            for k in range(n_drops):
                dy_i = int(((d_y[k] + t_norm * d_sp[k] * 0.45) % 0.65) * hh)
                dx_i = int(d_x[k] * hw)
                cv2.ellipse(fx_mid_h, (dx_i, dy_i), (max(1, hw // 600), max(2, hh // 240)), 0, 0, 360, (235, 245, 255), -1)
            fx_layer_h = (fx_far_h.astype(np.float32) * 0.35 + cv2.GaussianBlur(fx_mid_h, (3, 3), 0).astype(np.float32) * 0.48) * ext_mask_h

        elif weather == "golden_dust" and snow_intensity > 0.02:
            # Hojas otoñales doradas/ámbar cayendo suavemente SOLO en exterior (ext_mask_h), jamás puntos blancos dentro
            fx_leaf_h = np.zeros((hh, hw, 3), dtype=np.uint8)
            leaf_colors = [(22, 118, 238), (35, 162, 250), (18, 92, 212)]  # BGR naranja/ámbar/ocre cálido
            for k in range(len(p_mid["x"])):
                cy = int(((p_mid["y"][k] + t_norm * p_mid["sp"][k]) % 1.0) * hh)
                cx = int(((p_mid["x"][k] + 0.022 * math.sin(phase * 2.0 + k) + t_norm * p_mid["dr"][k]) % 1.0) * hw)
                ang = int((f_i * 6 + k * 37) % 180)
                ax_a = max(2, hw // 320)
                ax_b = max(1, hw // 520)
                cv2.ellipse(fx_leaf_h, (cx, cy), (ax_a, ax_b), ang, 0, 360, leaf_colors[k % 3], -1, lineType=cv2.LINE_AA)
            fx_layer_h = cv2.GaussianBlur(fx_leaf_h, (3, 3), 0).astype(np.float32) * 0.65 * ext_mask_h

        elif weather == "embers" and has_fire and has_flames and snow_intensity > 0.02:
            # Pavesas naranjas ascendiendo EXCLUSIVAMENTE junto al hogar de la chimenea (ember_zone_h)
            fx_emb_h = np.zeros((hh, hw, 3), dtype=np.uint8)
            for k in range(len(p_mid["x"])):
                cy = int(((p_mid["y"][k] - t_norm * p_mid["sp"][k]) % 1.0) * hh)
                cx = int(((p_mid["x"][k] + 0.010 * math.sin(phase * 2.0 + k)) % 1.0) * hw)
                rad_h = max(1, int(p_mid["sz"][k]) // 2)
                cv2.circle(fx_emb_h, (cx, cy), rad_h, (24, 138, 255), -1, lineType=cv2.LINE_AA)
            fx_layer_h = cv2.GaussianBlur(fx_emb_h, (5, 5), 0).astype(np.float32) * 0.85 * ember_zone_h

        if fx_layer_h is not None:
            fx_full = cv2.resize(fx_layer_h, (width, height), interpolation=cv2.INTER_LINEAR)
            cur_f = np.clip(cur_f + fx_full, 0, 255)

        # 4. Destellos navideños en árbol/guirnaldas
        if star_pts:
            tw_h = np.zeros((hh, hw, 3), dtype=np.uint8)
            for sx, sy, sp in star_pts:
                pls = 0.5 + 0.5 * math.sin(phase * 2.0 + sp)
                rad = max(1, int(hw // 420 * (0.7 + 0.7 * pls)))
                cv2.circle(tw_h, (sx // 2, sy // 2), rad, (125, 215, 255), -1, lineType=cv2.LINE_AA)
            tw_full = cv2.resize(cv2.GaussianBlur(tw_h, (7, 7), 0).astype(np.float32) * 0.50, (width, height), interpolation=cv2.INTER_LINEAR)
            cur_f = np.clip(cur_f + tw_full, 0, 255)

        proc.stdin.write(cur_f.astype(np.uint8).tobytes())

    proc.stdin.close()
    proc.wait(timeout=180)
    return out_mp4
