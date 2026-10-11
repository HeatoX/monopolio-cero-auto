"""Cargador de fuentes robusto."""
from PIL import ImageFont
from pathlib import Path
import warnings

FONTS_DIR = Path(__file__).resolve().parents[1] / 'assets' / 'fonts'

_font_cache = {}

def load_font(name: str = 'Montserrat-Bold', size: int = 40) -> ImageFont.FreeTypeFont:
    key = (name, size)
    if key in _font_cache:
        return _font_cache[key]
    
    # 1. Buscar en assets/fonts/
    for ext in ('.ttf', '.otf'):
        path = FONTS_DIR / f"{name}{ext}"
        if path.exists():
            font = ImageFont.truetype(str(path), size)
            _font_cache[key] = font
            return font
    
    # 2. Buscar variantes comunes
    for variant in ['Montserrat-Bold', 'Montserrat-SemiBold', 'Montserrat-Regular', 'DejaVuSans-Bold', 'DejaVuSans']:
        for ext in ('.ttf', '.otf'):
            path = FONTS_DIR / f"{variant}{ext}"
            if path.exists():
                font = ImageFont.truetype(str(path), size)
                _font_cache[key] = font
                return font
    
    # 3. Buscar en sistema
    import glob
    for sys_dir in [r'C:\Windows\Fonts', '/usr/share/fonts']:
        for f in glob.glob(f"{sys_dir}/**/arial*.ttf", recursive=True):
            try:
                font = ImageFont.truetype(f, size)
                _font_cache[key] = font
                return font
            except Exception:
                pass
    
    warnings.warn(f"[fonts] ⚠️ No se encontró {name}. Usando fuente por defecto (calidad reducida).")
    return ImageFont.load_default()
