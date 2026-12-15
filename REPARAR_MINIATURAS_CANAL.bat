@echo off
chcp 65001 >nul
title MONOPOLIO CERO - Reparador Quirurgico de Miniaturas CTR 10%+
cd /d "%~dp0"

echo ==============================================================================
echo   REPARADOR DE MINIATURAS 16:9 (ZONA SEGURA ANTI-RELOJ + CERO CAJITA BORROSA)
echo ==============================================================================
echo.
python -c "from pathlib import Path; import json; from modules.thumbnail import generate_thumbnail_pack; root = Path('LISTOS_PARA_SUBIR/ES'); dirs = [d for d in sorted(root.iterdir()) if d.is_dir() and 'short_' not in d.name.lower()]; print(f'Encontrados {len(dirs)} documentales largos en LISTOS_PARA_SUBIR/ES...'); [generate_thumbnail_pack(d / 'thumb_base.jpg', d, d.name.split('_', 1)[-1].replace('-', ' ').title(), lang='es') for d in dirs if (d / 'thumb_base.jpg').exists() or (d / 'MINIATURA_A.jpg').exists()]; print('MINIATURAS ACTUALIZADAS CON EXITO!')"
echo.
pause
