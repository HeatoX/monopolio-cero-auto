"""Fallback visual cinematográfico — Nunca más pantallas negras."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def cinematic_backdrop(width=1920, height=1080) -> np.ndarray:
    """Genera un fondo cinematográfico oscuro con gradiente y grain sutil.
    Nunca negro puro — siempre un gradiente navy/slate profesional."""
    img = Image.new('RGB', (width, height))
    draw = ImageDraw.Draw(img)
    # Gradiente diagonal oscuro: navy arriba → slate abajo
    for y in range(height):
        t = y / height
        r = int(12 + t * 18)  # 12 → 30
        g = int(14 + t * 16)  # 14 → 30  
        b = int(22 + t * 20)  # 22 → 42
        draw.line([(0, y), (width, y)], fill=(r, g, b))
    # Vignette suave
    vignette = Image.new('L', (width, height), 255)
    vd = ImageDraw.Draw(vignette)
    cx, cy = width // 2, height // 2
    for i in range(40):
        alpha = int(255 * (1 - i / 40) * 0.4)
        vd.ellipse([
            cx - width//2 - i*20, cy - height//2 - i*10,
            cx + width//2 + i*20, cy + height//2 + i*10
        ], fill=max(0, 255 - alpha))
    frame = np.array(img)
    vmask = np.array(vignette).astype(np.float32) / 255.0
    frame = (frame.astype(np.float32) * vmask[:, :, np.newaxis]).astype(np.uint8)
    # Film grain sutil
    grain = np.random.normal(0, 3, frame.shape).astype(np.int16)
    frame = np.clip(frame.astype(np.int16) + grain, 0, 255).astype(np.uint8)
    return frame

def smart_fit(frame: np.ndarray, target_w=1920, target_h=1080) -> np.ndarray:
    """Escala y cropea inteligentemente para llenar el frame sin barras negras ni distorsión."""
    import cv2
    h, w = frame.shape[:2]
    if h == 0 or w == 0:
        return cinematic_backdrop(target_w, target_h)
    # Calcular escala para LLENAR (no para caber)
    scale = max(target_w / w, target_h / h)
    new_w = max(target_w, int(round(w * scale)))
    new_h = max(target_h, int(round(h * scale)))
    resized = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)
    # Crop horizontal centrado y vertical con sesgo al tercio superior (evita cortar cabezas en retratos)
    x_off = max(0, (new_w - target_w) // 2)
    y_bias = 0.18 if h >= w * 0.85 else 0.35
    y_off = max(0, int((new_h - target_h) * y_bias))
    return resized[y_off:y_off + target_h, x_off:x_off + target_w]
