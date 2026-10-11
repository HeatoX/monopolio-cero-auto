"""Módulo de Transcripción y Alineación Temporal (Word-Level Timestamps).
Usa faster-whisper en CPU (gratuito, sin consumir APIs ni saldo de GPU).
Genera:
1. Lista de segmentos con timestamps exactos por palabra.
2. Archivo de subtítulos estándar SUBTITULOS.srt.
"""

from pathlib import Path
import os

# Parche de compatibilidad PyAV 14+ / faster-whisper para metadata_errors
try:
    import av
    _orig_av_open = av.open
    def _patched_av_open(*args, **kwargs):
        kwargs.pop("metadata_errors", None)
        return _orig_av_open(*args, **kwargs)
    av.open = _patched_av_open
except Exception:
    pass


def format_srt_time(seconds: float) -> str:
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{millis:03d}"


def transcribe_audio(audio_path: Path, output_srt: Path = None, language: str = "es") -> list[dict]:
    """Transcribe el archivo de audio localmente usando faster-whisper.
    Retorna lista de palabras/segmentos con timestamps de inicio y fin.
    """
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise ImportError("faster-whisper no está instalado. Ejecuta: pip install faster-whisper")

    # 'base' o 'small' corre de forma rápida y muy precisa en CPU para español e inglés
    model = WhisperModel("base", device="cpu", compute_type="int8")

    # Extraer vocabulario oficial del guion (doc_package.json) para corregir errores fonéticos (ej: 'treyó' -> 'creyó')
    script_vocab = set()
    try:
        import json, re, difflib
        pkg_file = Path(audio_path).parent / "doc_package.json"
        if pkg_file.exists():
            pkg = json.loads(pkg_file.read_text(encoding="utf-8"))
            raw_sc = pkg.get("narration", {}).get(f"script_{language}", "") or pkg.get("narration", {}).get("script_es", "")
            for tok in re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{4,}", raw_sc):
                script_vocab.add(tok)
    except Exception:
        pass

    def _correct_text_against_script(txt: str) -> str:
        if not script_vocab or not txt:
            return txt
        import re, difflib
        vocab_lower = {v.lower(): v for v in script_vocab}
        def _fix_word(m):
            w = m.group(0)
            wl = w.lower()
            if len(wl) < 5 or wl in vocab_lower:
                return w
            matches = difflib.get_close_matches(wl, vocab_lower.keys(), n=1, cutoff=0.84)
            if matches:
                repl = vocab_lower[matches[0]]
                return repl.capitalize() if w[0].isupper() else repl.lower()
            return w
        return re.sub(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+", _fix_word, txt)

    segments, info = model.transcribe(
        str(audio_path),
        language=language,
        word_timestamps=True,
        beam_size=5,
        condition_on_previous_text=False
    )

    results = []
    srt_lines = []
    idx = 1

    for segment in segments:
        words_data = []
        if segment.words:
            for w in segment.words:
                words_data.append({
                    "word": _correct_text_against_script(w.word.strip()),
                    "start": w.start,
                    "end": w.end,
                    "probability": w.probability
                })

        clean_seg_text = _correct_text_against_script(segment.text.strip())
        seg_dict = {
            "id": idx,
            "start": segment.start,
            "end": segment.end,
            "text": clean_seg_text,
            "words": words_data
        }
        results.append(seg_dict)

        if output_srt:
            srt_lines.append(f"{idx}\n{format_srt_time(segment.start)} --> {format_srt_time(segment.end)}\n{clean_seg_text}\n\n")

        idx += 1

    if output_srt:
        output_srt.parent.mkdir(parents=True, exist_ok=True)
        output_srt.write_text("".join(srt_lines), encoding="utf-8")

    return results
