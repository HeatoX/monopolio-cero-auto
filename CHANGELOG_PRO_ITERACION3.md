# Changelog — MONOPOLIO CERO PRO, iteración 3

## Cambios de código

1. Dirección narrativa conectada a `master_director.py` para afectar los planos reales antes de renderizar.
2. Reasignación de duraciones con perfil emocional, preservando duración total/planos fijos.
3. Variación de cámara para imágenes estáticas y transiciones/acentos de sonido motivados por señales de guion, limitados para evitar saturación.
4. Automatización musical por emoción en `sound_master.py`, verificada con una prueba de sintaxis/ejecución FFmpeg.
5. Puntaje de solapamiento textual con términos coincidentes explícitos; la ausencia de evidencia se puntúa 0 en vez de elegir recursos aleatorios.
6. Auditoría visual sin puntuaciones positivas inventadas; las imágenes con identidad histórica no verificada se marcan para revisión.
7. Auditoría técnica de archivo final, incluyendo ffprobe, pistas, resolución, fps, duración, muestras de fotogramas, sonoridad EBU R128 y True Peak.
8. El log final ya no proclama un éxito del 100 %; informa el estado técnico y remite a los reportes.

## Pruebas

- 21 pruebas superadas (`pytest -q`).
- Los módulos modificados compilan.
- `python run.py --help` funciona.
- El ejemplo documental incluido obtiene `PASS` en QA técnico: 1920×1080, 24 fps, −14.3 LUFS, True Peak −1.0 dBFS, audio/video con duraciones coherentes.

## Límites

No se ha renderizado un documental completo nuevo con todas las APIs externas. Los resultados de QA del ejemplo solo certifican comprobaciones técnicas básicas, no calidad narrativa, autenticidad del metraje ni rendimiento de audiencia.
