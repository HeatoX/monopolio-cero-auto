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

def strip_pillarbox_frame(frame: np.ndarray) -> np.ndarray:
    """Detecta y recorta barras laterales borrosas o negras (pillarbox) antes de reescalar a 16:9."""
    import cv2
    if frame is None or frame.size == 0:
        return frame
    h, w = frame.shape[:2]
    if w < 240 or h < 180:
        return frame
    try:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if frame.ndim == 3 else frame
        lap = np.abs(cv2.Laplacian(gray, cv2.CV_64F))
        col_sharp = lap.mean(axis=0)
        col_lum = gray.mean(axis=0)
        peak_sharp = float(np.percentile(col_sharp, 85)) if col_sharp.size else 0.0
        if peak_sharp > 6.0:
            active = np.where((col_sharp > peak_sharp * 0.16) & (col_lum > 14.0))[0]
            if len(active) > int(w * 0.32):
                x0, x1 = int(active[0]), int(active[-1])
                if x0 > int(w * 0.05) and (w - x1) > int(w * 0.05) and (x1 - x0) >= int(w * 0.34):
                    return frame[:, x0:x1]
    except Exception:
        pass
    return frame


def smart_fit(frame: np.ndarray, target_w=1920, target_h=1080) -> np.ndarray:
    """Escala y cropea inteligentemente para llenar el frame sin barras negras, sin pillarbox borroso ni distorsión."""
    import cv2
    frame = strip_pillarbox_frame(frame)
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


def is_safe_visual_asset(path) -> bool:
    """Verifica si una imagen o fotograma tiene suficiente iluminación, nitidez y contenido real
    (descartando gráficos blancos de Wikipedia, diagramas planos y clip-art)."""
    if not path:
        return False
    from pathlib import Path
    p = Path(path)
    if not p.exists() or p.stat().st_size < 3000:
        return False
    fn_low = p.name.lower()
    banned_tokens = (
        "finger_map", "blank_parchment", "blank_paper", "cracked_earth",
        "towel", "textile", "excavator", "loader_sand", "water_pump",
        "arid_walk", "drought_mud", "diagram", "chart", "graph", "scatter",
        "plot", "_png", "_svg", "coat_of_arms", "logo_", "icon_", "aviacionavion"
    )
    if any(bt in fn_low for bt in banned_tokens):
        return False
    try:
        import cv2
        im = cv2.imread(str(p))
        if im is None or im.size == 0:
            return False
        # Rechazar capturas o gráficos con más de 35% de fondo blanco puro (rompen estética Noir y ocultan subtítulos)
        white_ratio = float(np.mean((im[..., 0] > 222) & (im[..., 1] > 222) & (im[..., 2] > 222)))
        if white_ratio > 0.35:
            return False
        gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        mean_lum = float(gray.mean())
        std_lum = float(gray.std())
        lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())

        # 1. Luminosidad y contraste estricto
        if mean_lum < 16.0 or mean_lum > 212.0:
            return False
        if std_lum < 16.0:
            return False

        # 2. Nitidez: descartar imágenes desenfocadas o dedos borrosos
        if lap_var < 30.0:
            return False

        # 3. Detector de papel/fondo plano en el centro (evitar papeles en blanco)
        h, w = gray.shape
        center = gray[int(h*0.25):int(h*0.75), int(w*0.25):int(w*0.75)]
        center_std = float(center.std())
        center_lap = float(cv2.Laplacian(center, cv2.CV_64F).var())
        if center_std < 25.0 and center_lap < 120.0:
            return False

        return True
    except Exception:
        return False


def get_safe_fallback_asset(work_dir, fallback_idx: int = 0):
    """Encuentra un asset visual 100% seguro y bien iluminado de la biblioteca local."""
    if not work_dir:
        return None
    from pathlib import Path
    w = Path(work_dir)
    real_dir = w / "real_assets"
    if real_dir.exists():
        candidates = [p for p in sorted(real_dir.glob("*.jpg")) if is_safe_visual_asset(p)]
        if candidates:
            return candidates[fallback_idx % len(candidates)]
    img_dir = w / "images"
    if img_dir.exists():
        candidates = [p for p in sorted(img_dir.glob("scene_*_a.jpg")) if is_safe_visual_asset(p)]
        if candidates:
            return candidates[fallback_idx % len(candidates)]
    return None

