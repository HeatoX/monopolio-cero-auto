# DIRECTOR ENGINE — Especificación compartida (Monopolio Cero)

Objetivo: edición nivel MagnatesMedia. Un video de 20 min = 250–350 planos de 2–6 s,
cortados en la palabra exacta (Whisper word timestamps), visuales RELEVANTES y SFX con sentido.

## Entorno
- Windows, Python 3, **sin GPU** (CPU). FFmpeg en PATH (ver FFMPEG_BIN en cualquier módulo).
- Salida estándar de todo clip: **1920x1080, 24 fps, yuv420p, H.264, sin audio**, duración EXACTA pedida
  (usar `modules.animate._fit_duration(src, dst, dur)` para ajustar).
- Claves en `config/.env` (python-dotenv): GEMINI_API_KEY(S), PEXELS_API_KEY, PIXABAY_API_KEY, ELEVENLABS_API_KEY, REPLICATE_API_TOKEN.
- Tokens HF: `C:\Users\PABLO\Desktop\Banda Msuical\brain\hf_tokens.json` → `{"tokens":[...], "active_index":int, "exhausted_at":{}, ...}` (11 cuentas free).
- Fuentes: `assets/fonts/` (BebasNeue.ttf, Montserrat.ttf, Cinzel.ttf). Paleta: negro, dorado #D4A017, crema #F2E6C8, rojo alerta #C0392B.
- Toda función debe tener **caché en disco** (si el archivo de salida existe y es válido, no repetir llamadas).
- Nunca lanzar excepción hacia arriba: devolver `None` si falla, para que el editor use el respaldo.

## Esquema de un PLANO (shot)
```json
{
  "i": 17,                       // índice del plano
  "start": 63.42, "end": 67.10,  // segundos sobre la voz final
  "scene_id": 5,                 // escena del guion a la que pertenece (para su imagen Flux)
  "type": "stock|ai_video|archive|image|graphic",
  "desc": "descripción visual concreta en inglés (qué se VE)",
  "query": "consulta de búsqueda en inglés de 2-5 palabras (stock/archive)",
  "entity": "ASML",              // persona/empresa/lugar real si aplica (archive)
  "graphic": {"kind": "stat|headline|date|quote|person|location|compare", "text": "...", "sub": "...", "value": 92, "unit": "%"},
  "motion": "push_in|pull_out|pan_left|pan_right|tilt_up|static|handheld",
  "transition_in": "cut|whip|flash|glitch|dip_black|burn",
  "emphasis": true,              // punch-in en la palabra clave
  "sfx": [{"name": "impact", "t": 64.01, "gain": 0.8}],
  "look": "modern|archive|noir"
}
```

## Interfaces por módulo
- `modules/hf_video.py`: `generate_i2v(image_path: Path, prompt: str, out_mp4: Path, duration: float, log=print) -> Path|None`
  + `hf_status() -> dict` (tokens vivos/agotados). Rotación automática de tokens ante cuota/errores.
- `modules/broll_smart.py`: `find_stock_clip(desc: str, query: str, out_mp4: Path, duration: float, used: set, log=print) -> Path|None`
  y `find_archive_image(entity: str, query: str, out_jpg: Path, log=print) -> Path|None`.
  Relevancia verificada con CLIP (transformers, CPU). `used` = ids ya usados en el video (no repetir clips).
- `modules/graphics_pack.py`: `render_graphic(spec: dict, out_mp4: Path, duration: float, bg_image: Path|None=None) -> Path|None`.
- `modules/shotlist.py`, `modules/sound_design.py`, `modules/editor.py`: integración (agente principal).
