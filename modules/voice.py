"""Módulo de Voz y Locución Cinematográfica.
1. Filtra acotaciones de sonido [SFX: ...] antes de enviar al actor de voz.
2. Fragmenta textos largos de documental en bloques naturales de ~1200 caracteres para evitar timeouts de red.
3. Genera la voz en español con ElevenLabs (modelo multilingüe v2).
4. Para la versión en inglés, utiliza ElevenLabs Flash v2.5 o Gemini TTS según settings.yaml para maximizar el rendimiento de créditos.
5. Registra cada carácter consumido en el cerebro SQLite.
"""

import os
import re
import yaml
import requests
import subprocess
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
load_dotenv(CONFIG_DIR / ".env")

# Asegurar FFmpeg en el PATH de Windows
FFMPEG_BIN = r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]


def clean_narration_text(raw_text: str) -> str:
    """Elimina acotaciones técnicas y pule la puntuación preservando dicción fluida sin cortes artificiales."""
    raw_text = re.sub(r'\[PROCLAMACI[OÓ]N DEL T[IÍ]TULO.*?\]', '. ', raw_text, flags=re.IGNORECASE)
    raw_text = re.sub(r'\[TITLE PROCLAMATION.*?\]', '. ', raw_text, flags=re.IGNORECASE)
    raw_text = re.sub(r'\[PRESENTACI[OÓ]N.*?\]', '', raw_text, flags=re.IGNORECASE)
    raw_text = re.sub(r'\[PRESENTATION.*?\]', '', raw_text, flags=re.IGNORECASE)
    # Erradicar cualquier mención de Acto o Capítulo sin insertar puntos suspensivos que corten la voz
    raw_text = re.sub(r'\*{0,2}\[?\b(?:ACTO|ACT|CAP[IÍ]TULO|CHAPTER)\b\s*(?:\d+\b|[IVXLCDM]+\b)[^\]\n\r]*\]?\*{0,2}:?', '. ', raw_text, flags=re.IGNORECASE)
    raw_text = re.sub(r'\b(?:ACTO|ACT|CAP[IÍ]TULO|CHAPTER)\b\s+(?:UNO|DOS|TRES|CUATRO|\d+|[IVXLCDM]+)\b[\s:\-—]+', '', raw_text, flags=re.IGNORECASE)
    cleaned = re.sub(r'\[SFX:.*?\]', '', raw_text, flags=re.IGNORECASE)
    cleaned = re.sub(r'\[.*?\]', '', cleaned)
    cleaned = re.sub(r'\(SFX:.*?\)', '', cleaned, flags=re.IGNORECASE)

    # Normalizar abreviaturas que TTS pronuncia mal (ej: 'vs' -> 'versus')
    cleaned = re.sub(r'\bvs\.?\b', 'versus', cleaned, flags=re.IGNORECASE)

    # REGLA SAGRADA: El narrador proclama el TÍTULO Y SUBTÍTULO COMPLETO de una sola vez (en ES o EN)
    def _clean_proclamation(m):
        full = m.group(1).strip()
        is_en_proc = bool(re.match(r'^(?:THIS\s+IS|This\s+is)\b', full, flags=re.IGNORECASE))
        prefix = "This is: " if is_en_proc else "Esto es: "
        full = re.sub(r'^(?:ESTO\s+ES|Esto\s+es|THIS\s+IS|This\s+is)\s*:\s*', prefix, full, flags=re.IGNORECASE)
        body = full[len(prefix):] if full.lower().startswith(prefix.lower()) else full
        if body.isupper() and len(body) > 10:
            words = body.split()
            norm_words = []
            for w in words:
                clean_w = re.sub(r'[^\w]', '', w)
                if clean_w in ("IA", "AI", "FBI", "DEA", "NASA", "ASML", "USA", "CEO", "CFO", "IBM", "DVD", "VHS"):
                    norm_words.append(w)
                else:
                    norm_words.append(w.capitalize())
            body = " ".join(norm_words)
        body = re.sub(r'\s*:\s*', ', ', body)
        body = re.sub(r'\.\s+(?=[A-Za-zÁÉÍÓÚÑ])', ', ', body)
        body = body.rstrip('.,') + '. '
        return prefix + body

    cleaned = re.sub(r'((?:Esto es|ESTO ES|This is|THIS IS)[^\n\r]+?)(?=\s*(?:\.{2,}|\[|\n|\Z))', _clean_proclamation, cleaned)

    # Limpiar puntos suspensivos residuales para que la transición al Acto 1 no tenga falsos arranques
    cleaned = re.sub(r'\.{2,}', '. ', cleaned)
    cleaned = re.sub(r'\.\s*\.', '.', cleaned)
    cleaned = re.sub(r'\s*;\s*', ', ', cleaned)
    cleaned = re.sub(r'—|–', ', ', cleaned)

    # FLUIDEZ PROSÓDICA ANTI-ASMA:
    # 1. Eliminar comas tras conectores cortos iniciales que fuerzan a ElevenLabs a inhalar aire ("Pero, " -> "Pero ")
    cleaned = re.sub(
        r'(^|[.!?]\s+)(Pero|Sin embargo|Además|Y|Así|Hoy|Entonces|Por eso|En cambio|Mientras tanto|De hecho|Aun así),\s+',
        r'\1\2 ',
        cleaned,
        flags=re.IGNORECASE
    )
    # 2. Unir micro-frases telegráficas de 1-2 palabras (". El embrague. Era...") que provocan jadeos constantes
    cleaned = re.sub(
        r'\.\s+([A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?:\s+[a-záéíóúñ]+)?)\.\s+(?=[A-ZÁÉÍÓÚÑa-záéíóúñ])',
        r'. \1, ',
        cleaned
    )
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned


def split_text_into_chunks(text: str, max_chars: int = 2400) -> list[str]:
    """Divide un guion largo en bloques amplios de oraciones para preservar la continuidad prosódica."""
    paragraphs = [p.strip() for p in text.split('\n') if p.strip()]
    chunks = []
    current_chunk = ""

    for p in paragraphs:
        if len(current_chunk) + len(p) + 1 <= max_chars:
            current_chunk = (current_chunk + " " + p).strip()
        else:
            if current_chunk:
                chunks.append(current_chunk)
                current_chunk = ""
            if len(p) > max_chars:
                sentences = re.split(r'(?<=[.!?])\s+', p)
                sub_chunk = ""
                for s in sentences:
                    if len(sub_chunk) + len(s) + 1 <= max_chars:
                        sub_chunk = (sub_chunk + " " + s).strip()
                    else:
                        if sub_chunk:
                            chunks.append(sub_chunk)
                        sub_chunk = s
                if sub_chunk:
                    current_chunk = sub_chunk
            else:
                current_chunk = p

    if current_chunk:
        chunks.append(current_chunk)

    return chunks if chunks else [text]


def master_voice_audio(input_mp3: Path, output_mp3: Path) -> Path:
    """Masterizado broadcast natural (SIN silenceremove que recorte palabras ni acelere la voz):
    1. adelay=150|150: protege la primera sílaba del documento.
    2. apad=pad_dur=1.5: protege los últimos segundos del audio para que jamás se corte el final.
    3. highpass=80Hz: limpia subgraves sin alterar el timbre natural.
    4. acompressor suave (ratio 1.6) + loudnorm EBU R128 (-14 LUFS, LRA=9 para preservar dinámica humana).
    """
    temp_out = output_mp3.with_suffix(".mastering_tmp.mp3")
    af_chain = (
        "adelay=150|150,"
        "apad=pad_dur=1.5,"
        "highpass=f=80,"
        "acompressor=threshold=-18dB:ratio=1.6:attack=25:release=250:makeup=1dB,"
        "loudnorm=I=-14:TP=-1.5:LRA=9"
    )
    cmd = [
        "ffmpeg", "-y", "-i", str(input_mp3),
        "-af", af_chain,
        "-ar", "48000", "-ac", "2",
        "-c:a", "libmp3lame", "-b:a", "256k",
        str(temp_out)
    ]
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if res.returncode == 0 and temp_out.exists() and temp_out.stat().st_size > 1000:
        if output_mp3.exists():
            try:
                output_mp3.unlink()
            except Exception:
                pass
        temp_out.rename(output_mp3)
    else:
        if temp_out.exists():
            temp_out.unlink()
    return output_mp3


def _synthesize_single_chunk(
    text: str,
    output_path: Path,
    voice_id: str,
    model_id: str,
    api_key: str,
    stability: float = 0.48,
    similarity_boost: float = 0.78,
    style: float = 0.08,
    speed: float = 0.96,
    previous_text: str = None,
    next_text: str = None,
) -> int:
    """Sintetiza un fragmento con voz humana natural, pausada y expresiva (speed=0.96, stability=0.48)."""
    import time

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json"
    }
    payload = {
        "text": text,
        "model_id": model_id,
        "voice_settings": {
            "stability": stability,
            "similarity_boost": similarity_boost,
            "style": style,
            "speed": speed,
            "use_speaker_boost": True
        }
    }
    if previous_text:
        payload["previous_text"] = previous_text[-280:]
    if next_text:
        payload["next_text"] = next_text[:280]

    max_retries = 3
    last_err = None
    for attempt in range(max_retries):
        try:
            response = requests.post(url, json=payload, headers=headers, stream=True, timeout=90)
            if response.status_code == 200:
                with open(output_path, "wb") as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                return len(text)
            else:
                raise RuntimeError(f"Error ElevenLabs ({response.status_code}): {response.text}")
        except Exception as e:
            last_err = e
            if attempt < max_retries - 1:
                time.sleep(3.0 * (attempt + 1))
            else:
                raise RuntimeError(f"Error de conexión con ElevenLabs tras varios intentos: {str(last_err)}")

    return len(text)


# Catálogo Oficial de Voces de Monopolio Cero (Voz Principal N2HSRirbsHTZ8DE2WqjB humana y pausada)
SPANISH_VOICES_CATALOG = {
    "predeterminada": {
        "id": "N2HSRirbsHTZ8DE2WqjB",
        "name": "Voz Oficial Monopolio Cero (N2HSRirbsHTZ8DE2WqjB)",
        "stability": 0.48,
        "speed": 0.96,
        "style": 0.08,
        "gender": "male"
    },
    "masculina": {
        "id": "N2HSRirbsHTZ8DE2WqjB",
        "name": "Voz Oficial Monopolio Cero (N2HSRirbsHTZ8DE2WqjB)",
        "stability": 0.48,
        "speed": 0.96,
        "style": 0.08,
        "gender": "male"
    },
    "femenina": {
        "id": "ymzRMT3KhmGqv6KLkAFb",
        "name": "Voz Femenina Oficial (ymzRMT3KhmGqv6KLkAFb)",
        "stability": 0.50,
        "speed": 0.96,
        "style": 0.08,
        "gender": "female"
    },
    "mujer": {
        "id": "ymzRMT3KhmGqv6KLkAFb",
        "name": "Voz Femenina Oficial (ymzRMT3KhmGqv6KLkAFb)",
        "stability": 0.50,
        "speed": 0.96,
        "style": 0.08,
        "gender": "female"
    }
}

_DEFAULT_SPANISH_VOICE_ID = "N2HSRirbsHTZ8DE2WqjB"  # Voz predeterminada oficial solicitada por el usuario
_FEMALE_SPANISH_VOICE_ID = "ymzRMT3KhmGqv6KLkAFb"   # Voz femenina oficial


def _resolve_voice_config(requested_id: str = None, topic_title: str = "", script_text: str = "") -> tuple[str, float, float, float, dict]:
    """Resuelve la voz oficial configurada (por defecto N2HSRirbsHTZ8DE2WqjB o URL directa de ElevenLabs)."""
    configured = (requested_id or os.getenv("ELEVENLABS_VOICE_ES") or "").strip()
    if "elevenlabs.io/voices/" in configured:
        configured = configured.split("elevenlabs.io/voices/")[-1].split("?")[0].strip("/")
    norm = configured.lower()

    if norm in ("femenina", "mujer", "female", "laura", "ymzrmt3khmgqv6klkafb"):
        cfg = SPANISH_VOICES_CATALOG["femenina"]
        report = {
            "key": "femenina",
            "voice_id": cfg["id"],
            "name": cfg["name"],
            "gender": "female",
            "archetype": "Narradora Femenina Oficial",
            "speed": cfg["speed"],
            "stability": cfg["stability"],
            "style": cfg["style"],
            "similarity_boost": 0.78
        }
        return cfg["id"], cfg["stability"], cfg["speed"], cfg["style"], report

    cfg = dict(SPANISH_VOICES_CATALOG["predeterminada"])
    # Si el usuario pasó un ID válido de 20 caracteres (distinto del antiguo ziigB5Dny14v5lDIHo0x), respetarlo
    if len(configured) == 20 and configured.isalnum() and configured != "ziigB5Dny14v5lDIHo0x":
        cfg["id"] = configured
    report = {
        "key": "predeterminada",
        "voice_id": cfg["id"],
        "name": cfg["name"],
        "gender": "male",
        "archetype": "Narrador Oficial (N2HSRirbsHTZ8DE2WqjB)",
        "speed": cfg["speed"],
        "stability": cfg["stability"],
        "style": cfg["style"],
        "similarity_boost": 0.78
    }
    return cfg["id"], cfg["stability"], cfg["speed"], cfg["style"], report


def generate_voice_elevenlabs(text: str, output_path: Path, voice_id: str = None, model_id: str = "eleven_multilingual_v2", log_callback=None, topic_title: str = "") -> int:
    """Genera locución con ElevenLabs (N2HSRirbsHTZ8DE2WqjB), separando limpiamente la proclamación del título
    como Bloque 1 con pausa exacta post-título de 1.5s para que el título JAMÁS se corte."""
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        raise ValueError("ELEVENLABS_API_KEY no configurada en config/.env")

    real_voice_id, stability, speed, style, casting_report = _resolve_voice_config(voice_id, topic_title=topic_title, script_text=text)

    try:
        report_file = output_path.parent / "voice_casting_report.json"
        with open(report_file, "w", encoding="utf-8") as f_rep:
            import json
            json.dump(casting_report, f_rep, ensure_ascii=False, indent=2)
    except Exception:
        pass

    if log_callback:
        try:
            log_callback(
                f"[Director de Casting Vocal]: Caso '{topic_title[:35] or output_path.parent.name}' -> "
                f"Voz: {casting_report.get('name')} | "
                f"Ritmo: {speed}x | Estabilidad: {int(stability*100)}%"
            )
        except Exception as _e:
            print(f"[voice] Error: {_e}")

    clean_text = clean_narration_text(text)
    total_chars = len(clean_text)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Separar el Cold Open + Proclamación del Título ("Esto es: ... .") en el Bloque 1
    # para garantizar que pronuncie el título 100% completo antes de la pausa solemne de 1.5s
    m_title_end = re.search(r'((?:Esto es|This is)\s*:?\s*[^.!?]+[.!?])', clean_text, flags=re.IGNORECASE)
    if m_title_end and m_title_end.end() < len(clean_text) - 50:
        cut_pos = m_title_end.end()
        cold_and_title_chunk = clean_text[:cut_pos].strip()
        body_text = clean_text[cut_pos:].strip()
        chunks = [cold_and_title_chunk] + split_text_into_chunks(body_text, max_chars=2000)
        has_isolated_title_chunk = True
    else:
        chunks = split_text_into_chunks(clean_text, max_chars=2000)
        has_isolated_title_chunk = False

    temp_dir = output_path.parent / "temp_voice_chunks"
    temp_dir.mkdir(parents=True, exist_ok=True)

    chunk_files = []
    try:
        for idx, chunk in enumerate(chunks, 1):
            if log_callback:
                try:
                    log_callback(f"[ElevenLabs {real_voice_id}]: sintetizando bloque {idx}/{len(chunks)} ({len(chunk)} chars)...")
                except Exception as _e:
                    print(f"[voice] Error: {_e}")
            chunk_file = temp_dir / f"chunk_{idx:03d}.mp3"
            # No pasar next_text al Bloque 1 para que ElevenLabs cierre con cadencia conclusiva el título completo
            prev_txt = chunks[idx - 2] if idx > 2 else None
            next_txt = chunks[idx] if (idx > 1 and idx < len(chunks)) else None
            _synthesize_single_chunk(
                chunk,
                chunk_file,
                real_voice_id,
                model_id,
                api_key,
                stability=stability,
                speed=speed,
                style=style,
                previous_text=prev_txt,
                next_text=next_txt,
            )
            # Normalizar cada chunk a WAV PCM 48kHz stereo para concatenación perfecta sin cortes ni glitches MP3
            wav_file = temp_dir / f"chunk_{idx:03d}.wav"
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(chunk_file), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(wav_file)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            chunk_files.append(wav_file if wav_file.exists() else chunk_file)

            # Insertar pausa solemne de 1.5s EXACTAMENTE después del Bloque 1 (fin del Título)
            if idx == 1 and has_isolated_title_chunk and len(chunks) > 1:
                sil_wav = temp_dir / "post_title_pause.wav"
                subprocess.run(
                    ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "1.50", "-c:a", "pcm_s16le", str(sil_wav)],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )
                if sil_wav.exists():
                    chunk_files.append(sil_wav)

        concat_txt = temp_dir / "concat_list.txt"
        with open(concat_txt, "w", encoding="utf-8") as f:
            for cf in chunk_files:
                f.write(f"file '{cf.resolve().as_posix()}'\n")

        raw_merged = temp_dir / "merged_raw.mp3"
        cmd = [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", str(concat_txt),
            "-ar", "48000", "-ac", "2",
            "-c:a", "libmp3lame", "-b:a", "256k",
            str(raw_merged)
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if raw_merged.exists() and raw_merged.stat().st_size > 1000:
            master_voice_audio(raw_merged, output_path)
        else:
            master_voice_audio(chunk_files[0], output_path)

    finally:
        # Limpiar fragmentos temporales
        import shutil
        try:
            shutil.rmtree(temp_dir)
        except Exception:
            pass

    return total_chars


def generate_voice_english(text: str, output_path: Path, voice_name: str = "en-US-ChristopherNeural", log_callback=None) -> int:
    """Genera locución profesional en inglés con separación limpia del título (1.5s pausa post-título)
    y concatenación WAV PCM 48kHz stereo sin cortes."""
    clean_text = clean_narration_text(text)
    total_chars = len(clean_text)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        import asyncio, edge_tts

        # Separar Cold Open + Title Proclamation ("This is: ... .") en Bloque 1 con pausa de 1.5s
        m_title_end = re.search(r'((?:This is|Esto es)\s*:?\s*[^.!?]+[.!?])', clean_text, flags=re.IGNORECASE)
        if m_title_end and m_title_end.end() < len(clean_text) - 50:
            cut_pos = m_title_end.end()
            cold_and_title_chunk = clean_text[:cut_pos].strip()
            body_text = clean_text[cut_pos:].strip()
            chunks = [cold_and_title_chunk] + split_text_into_chunks(body_text, max_chars=1400)
            has_isolated_title_chunk = True
        else:
            chunks = split_text_into_chunks(clean_text, max_chars=1400)
            has_isolated_title_chunk = False

        temp_dir = output_path.parent / "temp_voice_en_chunks"
        temp_dir.mkdir(parents=True, exist_ok=True)
        chunk_files = []

        try:
            for idx, chunk in enumerate(chunks, 1):
                if log_callback:
                    try:
                        log_callback(f"[Voice EN] Sintetizando bloque {idx}/{len(chunks)} ({len(chunk)} chars)...")
                    except Exception as _e:
                        print(f"[voice] Error: {_e}")
                cf = temp_dir / f"chunk_{idx:03d}.mp3"
                async def _synth_chunk(c=chunk, out=cf):
                    comm = edge_tts.Communicate(c, voice_name, rate="-3%")
                    await comm.save(str(out))
                asyncio.run(_synth_chunk())
                if cf.exists() and cf.stat().st_size > 1000:
                    wav_file = temp_dir / f"chunk_{idx:03d}.wav"
                    subprocess.run(
                        ["ffmpeg", "-y", "-i", str(cf), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(wav_file)],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                    )
                    chunk_files.append(wav_file if wav_file.exists() else cf)

                if idx == 1 and has_isolated_title_chunk and len(chunks) > 1:
                    sil_wav = temp_dir / "post_title_pause.wav"
                    subprocess.run(
                        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "1.50", "-c:a", "pcm_s16le", str(sil_wav)],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                    )
                    if sil_wav.exists():
                        chunk_files.append(sil_wav)

            concat_txt = temp_dir / "concat_list.txt"
            with open(concat_txt, "w", encoding="utf-8") as f:
                for cf in chunk_files:
                    f.write(f"file '{cf.resolve().as_posix()}'\n")

            raw_merged = temp_dir / "merged_raw_en.mp3"
            cmd = [
                "ffmpeg", "-y", "-f", "concat", "-safe", "0",
                "-i", str(concat_txt),
                "-ar", "48000", "-ac", "2",
                "-c:a", "libmp3lame", "-b:a", "256k",
                str(raw_merged)
            ]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            if raw_merged.exists() and raw_merged.stat().st_size > 1000:
                master_voice_audio(raw_merged, output_path)
            else:
                master_voice_audio(chunk_files[0], output_path)

            print(f"[voice] Edge-TTS EN: audio documental completo ({len(chunks)} bloques, {total_chars} chars) masterizado.")
            return total_chars
        finally:
            import shutil
            try:
                shutil.rmtree(temp_dir)
            except Exception:
                pass

    except Exception as e_edge:
        print(f"[voice] Edge-TTS EN error: {e_edge}")

    return generate_voice_elevenlabs(clean_text, output_path, model_id="eleven_flash_v2_5", log_callback=log_callback)


def generate_voice_gemini_tts(text: str, output_path: Path, voice_name: str = "Charon", lang: str = "en") -> int:
    """Alias compatible hacia el generador de voz en inglés."""
    return generate_voice_english(text, output_path)


def harmonize_script_cold_open(script: str, presentation: dict, lang: str = "es") -> str:
    """Garantiza que el guion tenga EXACTAMENTE UN Cold Open fluido y profesional,
    eliminando cualquier doble introducción o conflicto entre presentation y narration.
    """
    if not script:
        return script

    marker = "esto es" if lang == "es" else "this is"
    script_lower = script.lower()

    p_hook = presentation.get(f"hook_script_{lang}", "").strip() if presentation else ""
    p_proc = presentation.get(f"title_proclamation_{lang}", "").strip() if presentation else ""
    if p_proc and not p_proc.endswith("."):
        p_proc += "."

    # 1. Si el guion contiene una o más proclamaciones en la primera parte, unificar el cuerpo
    all_occ = [m.start() for m in re.finditer(re.escape(marker), script_lower)]
    cold_occ = [o for o in all_occ if o < 2500]
    if cold_occ:
        last_cold = cold_occ[-1]
        nl_pos = script.find("\n", last_cold)
        dot_pos = script.find(".", last_cold + 12)
        if dot_pos != -1 and (nl_pos == -1 or dot_pos < nl_pos):
            title_line_end = dot_pos + 1
        elif nl_pos != -1:
            title_line_end = nl_pos
        else:
            title_line_end = min(len(script), last_cold + 120)
        body = script[title_line_end:].strip()
        body = re.sub(r'^\s*[\.\s]+\s*', '', body)

        hook_to_use = p_hook if p_hook else script[:cold_occ[0]].replace("[PRESENTACIÓN - COLD OPEN]", "").replace("[PRESENTATION - COLD OPEN]", "").strip()
        proc_to_use = p_proc if p_proc else script[last_cold:title_line_end].strip()

        tag_open = "[PRESENTACIÓN - COLD OPEN]" if lang == "es" else "[PRESENTATION - COLD OPEN]"
        tag_title = "[PROCLAMACIÓN DEL TÍTULO]" if lang == "es" else "[TITLE PROCLAMATION]"
        return f"{tag_open}\n{hook_to_use}\n\n{tag_title}\n{proc_to_use}\n\n{body}"

    # 2. Si el guion no tiene presentación pero presentation está disponible
    if presentation and p_hook and p_proc:
        tag_open = "[PRESENTACIÓN - COLD OPEN]" if lang == "es" else "[PRESENTATION - COLD OPEN]"
        tag_title = "[PROCLAMACIÓN DEL TÍTULO]" if lang == "es" else "[TITLE PROCLAMATION]"
        return f"{tag_open}\n{p_hook}\n\n{tag_title}\n{p_proc}\n\n{script}"

    return script


def generate_narration(script_es: str, script_en: str, work_dir: Path, video_id: str = "video_01", voice_id_es: str = None, log_callback=None, presentation: dict = None, topic_title: str = "") -> dict:
    """Genera los archivos de audio de voz para ambos idiomas, auditados por el Director de Casting Vocal."""
    from brain.brain import log_credit_usage

    # Determinar título del tema si no se pasó explícito
    if not topic_title and presentation:
        topic_title = presentation.get("title_proclamation_es", "").replace("ESTO ES:", "").strip(" .")
    if not topic_title:
        topic_title = video_id.replace("_", " ").replace("-", " ").title()

    # Armonizar de forma robusta el guion para garantizar EXACTAMENTE UN SOLO COLD OPEN
    if presentation:
        script_es = harmonize_script_cold_open(script_es, presentation, lang="es")
        if script_en:
            script_en = harmonize_script_cold_open(script_en, presentation, lang="en")

    results = {}

    # 1. Narrador Español (Master - Casting Dinámico Inteligente)
    path_es = work_dir / "voice_es.mp3"
    if path_es.exists() and path_es.stat().st_size > 50000:
        if log_callback:
            log_callback("🎙️ [Caché]: Locución en español ya existente en disco, reutilizando sin costo...")
        chars_es = len(clean_narration_text(script_es))
    else:
        chars_es = generate_voice_elevenlabs(script_es, path_es, voice_id=voice_id_es, log_callback=log_callback, topic_title=topic_title)
        log_credit_usage(video_id, "elevenlabs", chars_es, "chars", cost_usd_est=(chars_es / 1000) * 0.18)
    results["es"] = {"path": path_es, "chars": chars_es}

    # 2. Narrador Inglés (Adaptación de género con Edge-TTS — GRATIS)
    if script_en and len(script_en.strip()) > 50:
        path_en = work_dir / "voice_en.mp3"
        min_bytes = 200000 if len(script_en) > 3000 else 20000

        # Detectar género de la voz en el reporte de casting
        en_voice = "en-US-ChristopherNeural"
        try:
            rep_file = work_dir / "voice_casting_report.json"
            if rep_file.exists():
                import json
                with open(rep_file, "r", encoding="utf-8") as f_r:
                    rep = json.load(f_r)
                    if rep.get("gender") == "female":
                        en_voice = "en-US-JennyNeural"
        except Exception:
            pass

        if path_en.exists() and path_en.stat().st_size > min_bytes:
            if log_callback:
                log_callback(f"🗣️ [Caché]: Locución completa en inglés ({en_voice}) ya existente en disco...")
            chars_en = len(clean_narration_text(script_en))
        else:
            if log_callback:
                log_callback(f"🗣️ Sintetizando locución completa en inglés ({en_voice} — GRATIS)...")
            chars_en = generate_voice_english(script_en, path_en, voice_name=en_voice, log_callback=log_callback)
            log_credit_usage(video_id, "edge_tts", chars_en, "chars", cost_usd_est=0.0)
        results["en"] = {"path": path_en, "chars": chars_en}

    return results
