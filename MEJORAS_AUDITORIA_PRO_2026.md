# MONOPOLIO CERO — mejoras de auditoría profesional

Esta revisión introduce cambios conservadores centrados en la seguridad de los recursos, la honestidad del emparejamiento visual y el control de calidad del audio.

## Cambios incluidos

### 1. El catálogo visual ya no elimina originales
`modules/semantic_visual_matcher.py` antes borraba del disco archivos por tokens en el nombre, luminancia, resolución o rechazo del modelo de visión. Esas reglas pueden equivocarse y destruir recursos que el usuario quizá quiera recuperar. Ahora los elementos rechazados se excluyen del catálogo y se reportan, pero los archivos originales permanecen intactos.

### 2. El matcher puede abstenerse
El selector ya no devuelve obligatoriamente el candidato con la puntuación menos mala. Exige al menos una coincidencia discriminativa en palabras completas, reduciendo falsos positivos por coincidencias parciales o etiquetas genéricas. Si no hay evidencia textual, devuelve `None` para permitir una búsqueda alternativa o revisión manual.

Nota: esto mejora la precisión conservadora, pero no sustituye embeddings multimodales ni evaluación con un conjunto etiquetado. Para mayor calidad, conviene ampliar el catálogo con descripción visual verificada, época, entidades, fuente/licencia y nivel de confianza.

### 3. La auditoría de audio no inventa el True Peak
`modules/production/editorial_director.py` ya no reemplaza una medición True Peak ausente por `-1.0`. El resultado indica explícitamente si el dato se midió, y el audio no pasa la auditoría de master si falta la medición o si supera el umbral configurado. La sonoridad integrada se evalúa por separado.

### 4. Auditoría de ritmo menos rígida
Los planos largos se consideran incidencias para revisión, no fallos artísticos absolutos. Se permiten excepciones explícitas mediante `pacing_exception=True`, útiles para pausas dramáticas, revelaciones o planos contemplativos. También se alineó el intervalo de promedio con la descripción de la función.

## Validación realizada

- `python -m py_compile modules/semantic_visual_matcher.py modules/production/editorial_director.py`
- `pytest -q tests/test_pipeline.py` — 13 pruebas pasan.

## Limitaciones conocidas / siguientes mejoras recomendadas

- El emparejamiento sigue usando etiquetas y texto; no es una garantía de correspondencia semántica factual. Próximo paso: embeddings texto-imagen, puntuación de relevancia calibrada y umbrales por categoría.
- Las descripciones generadas por un modelo visual deben tratarse como hipótesis, no como verificación histórica. Guardar procedencia/licencia y distinguir archivo real de recreación.
- Añadir pruebas end-to-end que rendericen un proyecto pequeño y evalúen fotogramas, cortes, subtítulos, audio, negros accidentales y sincronización.
- Las métricas técnicas no pueden certificar por sí solas emoción o retención; esas dimensiones requieren evaluación humana y, después de publicar, datos reales de YouTube Analytics.
