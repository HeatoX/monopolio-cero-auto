"""Módulo de Transcripción y Alineación Temporal (Word-Level Timestamps).
Usa faster-whisper en CPU (gratuito, sin consumir APIs ni saldo de GPU).
Genera:
1. Lista de segmentos con timestamps exactos por palabra.
2. Archivo de subtítulos estándar SUBTITULOS.srt con reconciliación fonética y léxica contra el guion.
"""

from pathlib import Path
import os
import re
import json
import difflib
import unicodedata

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


def _strip_accents(s: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", s or "")
        if unicodedata.category(c) != "Mn"
    )


def _phonetic_es_key(s: str) -> str:
    """Clave fonética española/anglo-híbrida sin espacios para emparejar homófonos de Whisper."""
    s = _strip_accents(s).lower()
    s = re.sub(r"[^a-z0-9]+", "", s)
    if not s:
        return ""
    s = s.replace("ll", "y").replace("qu", "k")
    s = re.sub(r"c([ei])", r"s\1", s)
    s = re.sub(r"g([ei])", r"j\1", s)
    s = s.replace("v", "b").replace("z", "s").replace("h", "").replace("y", "i").replace("j", "x")
    s = re.sub(r"(.)\1+", r"\1", s)
    return s


def transcribe_audio(audio_path: Path, output_srt: Path = None, language: str = "es") -> list[dict]:
    """Transcribe el archivo de audio localmente usando faster-whisper y reconcilia contra doc_package.json."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise ImportError("faster-whisper no está instalado. Ejecuta: pip install faster-whisper")

    model = WhisperModel("base", device="cpu", compute_type="int8")

    script_vocab = set()
    script_phrases = {}       # phonetic_key -> canonical phrase from script
    script_alnum_phrases = {} # alnum_key -> canonical phrase from script
    initial_prompt_terms = []
    raw_sc = ""

    try:
        pkg_file = Path(audio_path).parent / "doc_package.json"
        if pkg_file.exists():
            pkg = json.loads(pkg_file.read_text(encoding="utf-8"))
            raw_sc = (
                pkg.get("narration", {}).get(f"full_script_{language}", "")
                or pkg.get("narration", {}).get(f"script_{language}", "")
                or pkg.get("narration", {}).get("script_es", "")
            )
            raw_sc = re.sub(r"\[[^\]]*\]", " ", raw_sc)
            topic_str = str(pkg.get("topic") or "")
            if topic_str:
                initial_prompt_terms.append(topic_str)

            # Extraer palabras individuales y acrónimos (incluyendo 2-3 letras como NSO, FBI, CIA)
            for tok in re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9\-]{2,}", raw_sc):
                if len(tok) >= 4 or tok.isupper():
                    script_vocab.add(tok)
                if tok[0].isupper() and len(tok) >= 3 and tok not in initial_prompt_terms:
                    initial_prompt_terms.append(tok)

            # Construir diccionario de n-gramas (1, 2 y 3 palabras) del guion real
            script_tokens = re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]+", raw_sc)
            for n_gram in (1, 2, 3):
                for i in range(len(script_tokens) - n_gram + 1):
                    phrase = " ".join(script_tokens[i:i + n_gram])
                    alnum_k = re.sub(r"[^a-z0-9]+", "", _strip_accents(phrase).lower())
                    phon_k = _phonetic_es_key(phrase)
                    if len(alnum_k) >= 5:
                        # Preferir la forma con mayúsculas si existe en el guion
                        if alnum_k not in script_alnum_phrases or any(c.isupper() for c in phrase):
                            script_alnum_phrases[alnum_k] = phrase
                        if len(phon_k) >= 5 and (phon_k not in script_phrases or any(c.isupper() for c in phrase)):
                            script_phrases[phon_k] = phrase
    except Exception:
        pass

    vocab_lower = {v.lower(): v for v in script_vocab}

    def _correct_text_against_script(txt: str) -> str:
        if not txt or (not script_vocab and not script_phrases):
            return txt

        # Paso 1: Reconciliación de ventanas de 1 a 3 palabras contra frases reales del guion
        tokens_with_spans = list(re.finditer(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]+", txt))
        if tokens_with_spans and script_phrases:
            n_toks = len(tokens_with_spans)
            replacements = []
            i = 0
            while i < n_toks:
                matched_window = False
                for w_len in (3, 2, 1):
                    if i + w_len > n_toks:
                        continue
                    span_start = tokens_with_spans[i].start()
                    span_end = tokens_with_spans[i + w_len - 1].end()
                    between = txt[span_start:span_end]
                    # No cruzar signos de puntuación fuertes (.,;:)
                    if re.search(r"[\.,;:!\?\(\)\[\]]", between):
                        continue
                    cand_words = [tokens_with_spans[j].group(0) for j in range(i, i + w_len)]
                    cand_str = " ".join(cand_words)
                    cand_alnum = re.sub(r"[^a-z0-9]+", "", _strip_accents(cand_str).lower())
                    cand_phon = _phonetic_es_key(cand_str)
                    if len(cand_alnum) < 6:
                        continue
                    # Si ya está exacto en el guion (respetando mayúsculas de siglas/nombres propios)
                    if cand_alnum in script_alnum_phrases:
                        canon = script_alnum_phrases[cand_alnum]
                        if canon != cand_str and (any(c.isupper() for c in canon) or w_len > 1):
                            replacements.append((span_start, span_end, canon))
                            i += w_len
                            matched_window = True
                            break
                        continue
                    # Coincidencia fonética exacta (ej: 'Herslia' -> 'Herzliya', 'de bastador' -> 'devastador', 'Shaleb Julio' -> 'Shalev Hulio')
                    if cand_phon in script_phrases:
                        canon = script_phrases[cand_phon]
                        replacements.append((span_start, span_end, canon))
                        i += w_len
                        matched_window = True
                        break
                    # Coincidencia fonética difusa de alta confianza para nombres propios / términos técnicos (ej: 'Cities in Lab' -> 'Citizen Lab', 'NSEO Group' -> 'NSO Group', 'antitilist' -> 'Entity List', 'largo técnico' -> 'argot técnico')
                    if len(cand_phon) >= 7:
                        best_p = None
                        best_r = 0.0
                        c0 = cand_phon[0]
                        for pk, pv in script_phrases.items():
                            if abs(len(pk) - len(cand_phon)) > 3:
                                continue
                            if pk[0] != c0 and not (w_len >= 2 and pk[-4:] == cand_phon[-4:]):
                                continue
                            r = difflib.SequenceMatcher(None, cand_phon, pk).ratio()
                            if r > best_r:
                                best_r = r
                                best_p = pv
                        cutoff = 0.80 if (best_p and any(c.isupper() for c in best_p)) else 0.86
                        if best_p and best_r >= cutoff:
                            replacements.append((span_start, span_end, best_p))
                            i += w_len
                            matched_window = True
                            break
                if not matched_window:
                    i += 1

            if replacements:
                out_chars = list(txt)
                for s_st, s_en, rep_str in reversed(replacements):
                    orig_slice = txt[s_st:s_en]
                    if orig_slice and orig_slice[0].isupper() and rep_str and rep_str[0].islower():
                        rep_str = rep_str[0].upper() + rep_str[1:]
                    out_chars[s_st:s_en] = list(rep_str)
                txt = "".join(out_chars)

        # Paso 2: Respaldo palabra por palabra
        def _fix_word(m):
            w = m.group(0)
            wl = w.lower()
            if len(wl) < 5 or wl in vocab_lower:
                if wl in vocab_lower and vocab_lower[wl].isupper():
                    return vocab_lower[wl]
                return w
            matches = difflib.get_close_matches(wl, vocab_lower.keys(), n=1, cutoff=0.84)
            if matches:
                repl = vocab_lower[matches[0]]
                if any(c.isupper() for c in repl[1:]):
                    return repl
                return repl.capitalize() if w[0].isupper() else repl.lower()
            return w

        return re.sub(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+", _fix_word, txt)

    prompt_str = ", ".join(initial_prompt_terms[:85]) if initial_prompt_terms else None

    segments, info = model.transcribe(
        str(audio_path),
        language=language,
        word_timestamps=True,
        beam_size=5,
        condition_on_previous_text=False,
        initial_prompt=prompt_str,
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
