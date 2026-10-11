"""Branding: genera logos ES/EN con texto correcto (por código) y emblema recortado.
Uso: python modules/branding.py
"""
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
LOGOS = ROOT / "assets" / "logos"
FONTS = ROOT / "assets" / "fonts"

NAMES = {
    "es": ("MONOPOLIO", "CERO", "EL MISTERIO DEL PODER GLOBAL"),
    "en": ("MONOPOLY", "ZERO", "THE MYSTERY OF GLOBAL POWER"),
}
SILVER = [(250, 250, 250), (200, 200, 205), (120, 120, 128), (225, 225, 230), (95, 95, 100)]
GOLD = [(255, 240, 175), (232, 190, 80), (150, 100, 25), (245, 205, 105), (120, 80, 20)]


def font(path, size, weight="Bold"):
    f = ImageFont.truetype(str(path), size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def gradient(w, h, stops):
    ys = np.linspace(0, len(stops) - 1, h)
    arr = np.zeros((h, w, 3), np.float32)
    for i, y in enumerate(ys):
        a, t = int(min(y, len(stops) - 2)), y - int(min(y, len(stops) - 2))
        arr[i, :] = np.array(stops[a]) * (1 - t) + np.array(stops[a + 1]) * t
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def metal_text(canvas, xy, text, fnt, stops, glow=None):
    """Dibuja texto metálico con sombra, contorno y brillo sobre canvas (RGBA)."""
    W, H = canvas.size
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).text(xy, text, font=fnt, fill=255)
    bbox = mask.getbbox()
    if not bbox:
        return
    shadow = mask.filter(ImageFilter.GaussianBlur(10))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh.putalpha(shadow.point(lambda v: int(v * 0.85)))
    canvas.alpha_composite(sh, (6, 9))
    if glow:
        g = Image.new("RGBA", (W, H), glow + (0,))
        g.putalpha(mask.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.35)))
        canvas.alpha_composite(g)
    outline = mask.filter(ImageFilter.MaxFilter(5))
    ol = Image.new("RGBA", (W, H), (35, 22, 6, 255))
    ol.putalpha(outline)
    canvas.alpha_composite(ol)
    x0, y0, x1, y1 = bbox
    fill = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fill.paste(gradient(x1 - x0, y1 - y0, stops), (x0, y0))
    fill.putalpha(mask)
    canvas.alpha_composite(fill)


def clean_base(src: Path, scale=2):
    """Escala el original y borra el texto viejo con inpainting."""
    im = Image.open(src).convert("RGB")
    im = im.resize((im.width * scale, im.height * scale), Image.LANCZOS)
    a = np.array(im)
    H, W = a.shape[:2]
    y0, y1 = int(H * 0.655), int(H * 0.97)
    lum = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    m = np.zeros((H, W), np.uint8)
    band = lum[y0:y1] > 55
    m[y0:y1][band] = 255
    m[int(H * 0.66):int(H * 0.81), int(W * 0.15):int(W * 0.86)] = 255  # título viejo + sombra
    m[int(H * 0.82):int(H * 0.91), int(W * 0.24):int(W * 0.77)] = 255  # subtítulo viejo
    m = cv2.dilate(m, np.ones((9, 9), np.uint8), 2)
    a = cv2.inpaint(a, m, 9, cv2.INPAINT_TELEA)
    soft = cv2.GaussianBlur(a, (0, 0), 25)
    blend = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 6)[..., None]
    a = (a * (1 - blend) + soft * 0.8 * blend).astype(np.uint8)
    return Image.fromarray(a).convert("RGBA")


def make_logo(lang: str):
    w1, w2, sub = NAMES[lang]
    base = clean_base(LOGOS / f"original_{lang}.jpg")
    W, H = base.size
    title_f = font(FONTS / "Cinzel.ttf", int(H * 0.115), "Bold")
    sub_f = font(FONTS / "Cinzel.ttf", int(H * 0.04), "SemiBold")
    d = ImageDraw.Draw(base)
    space = int(H * 0.035)
    tw1 = d.textlength(w1, font=title_f)
    tw2 = d.textlength(w2, font=title_f)
    x = (W - (tw1 + space + tw2)) / 2
    y = H * 0.675
    metal_text(base, (x, y), w1, title_f, SILVER)
    metal_text(base, (x + tw1 + space, y), w2, title_f, GOLD, glow=(255, 190, 60))
    sw = d.textlength(sub, font=sub_f)
    metal_text(base, ((W - sw) / 2, H * 0.855), sub, sub_f, GOLD)
    out = LOGOS / f"logo_{lang}.png"
    base.convert("RGB").save(out, quality=95)
    return out


def make_emblem(scale=2):
    """Emblema recortado con bordes difuminados (para outro, marca de agua, miniaturas)."""
    im = Image.open(LOGOS / "original_es.jpg").convert("RGB")
    im = im.resize((im.width * scale, im.height * scale), Image.LANCZOS)
    box = [int(v * scale) for v in (330, 45, 695, 372)]
    crop = im.crop(box).convert("RGBA")
    w, h = crop.size
    a = np.array(crop.convert("L")).astype(np.float32)
    alpha = np.clip((a - 18) * 4, 0, 255)  # fondo oscuro -> transparente
    yy, xx = np.mgrid[0:h, 0:w]
    ell = 1 - np.clip((((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2 - 0.75) / 0.25, 0, 1)
    alpha = alpha * ell
    crop.putalpha(Image.fromarray(alpha.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5)))
    crop.save(LOGOS / "emblem.png")
    crop.resize((160, int(160 * h / w)), Image.LANCZOS).save(LOGOS / "watermark.png")


if __name__ == "__main__":
    for lang in ("es", "en"):
        print("OK", make_logo(lang))
    make_emblem()
    print("OK emblem.png / watermark.png")
