# Changelog — MONOPOLIO CERO PRO, iteración 4

## Mejoras integradas al flujo real

1. El director narrativo se conecta a `master_director.py`: clasifica señales emocionales del guion, aplica perfiles de movimiento a planos estáticos, redistribuye duraciones dentro de los límites compatibles y añade transiciones/acentos con cadencia limitada.
2. La ganancia musical automatizada se mantiene en una banda audible moderada y varía por emoción; el sidechain reduce música bajo la locución.
3. El selector semántico normaliza rutas para evitar reutilizaciones y exige al menos dos términos discriminativos y una puntuación textual mínima antes de aceptar un candidato. Una preferencia por tipo de medio no puede convertir una coincidencia débil en válida.
4. Si no encuentra un recurso suficientemente pertinente, el plan prefiere una ilustración específica de la escena o una tarjeta explicativa, antes que insertar B-roll aleatorio.
5. La auditoría visual deja de usar puntuaciones positivas inventadas y marca de forma explícita las verificaciones pendientes de identidad/autenticidad, licencia/derechos y respaldo de afirmaciones.
6. Se añade una puerta de publicación combinada (`REPORT_PUBLICACION_FINAL.md/.json`) que distingue QA técnico de aprobación editorial y falla de forma conservadora cuando falta evidencia.
7. El QA técnico final usa `ffprobe`, muestreo de fotogramas y medición EBU R128 para informar de resolución, fps, pistas, duración, LUFS y True Peak.

## Validación ejecutada

- `pytest -q`: **24 pruebas superadas**.
- `python -m compileall -q modules run.py`: correcto.
- `python run.py --help`: correcto.
- `build_emotion_gain_expression` ejercitado con FFmpeg para comprobar sintaxis/ejecución de la expresión de ganancia.
- QA técnico sobre `ejemplos/EJEMPLO_DOCUMENTAL_SAMPLE_35s_16_9.mp4`: `PASS`, 1920×1080, 24 fps, 35.107 s, audio/video con diferencia de 0.091 s, −14.3 LUFS y −1.0 dBFS True Peak.
- Pruebas de selección: un único término se rechaza; una coincidencia con más términos discriminativos se puede seleccionar.

## Límites explícitos

No se ha producido un documental nuevo completo ni se han ejercitado todas las APIs externas con credenciales reales. La dirección emocional sigue siendo heurística, el matching semántico usa texto/etiquetas/nombre del archivo y no embeddings visuales calibrados, y los estados de identidad/licencia/evidencia deben confirmarse con documentación o revisión humana. La puerta de publicación es deliberadamente estricta y puede requerir revisar muchos planos; no equivale a certificar jurídicamente el contenido ni garantiza retención de audiencia.
