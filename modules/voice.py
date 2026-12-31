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





class ElevenLabsQuotaExceededError(Exception):

    """Excepción lanzada inmediatamente cuando ElevenLabs agota su cuota de créditos."""

    pass





class ElevenLabsQuotaManager:

    """Gestiona el estado de cuota de ElevenLabs para conmutación bidireccional automática."""

    _cache_file = ROOT / "work" / ".elevenlabs_quota_state.json"

    _cooldown_seconds = 180  # 3 minutos de caché tras agotamiento antes de reintentar ElevenLabs automáticamente



    @classmethod

    def is_quota_exceeded(cls) -> bool:

        """Retorna True si la cuota está agotada dentro del tiempo de cooldown."""

        if not cls._cache_file.exists():

            return False

        try:

            import json, time

            data = json.loads(cls._cache_file.read_text(encoding="utf-8"))

            if data.get("quota_exceeded"):

                elapsed = time.time() - data.get("timestamp", 0)

                if elapsed < cls._cooldown_seconds:

                    return True

                return False

        except Exception:

            pass

        return False



    @classmethod

    def mark_quota_exceeded(cls, error_msg: str = ""):

        """Registra que ElevenLabs no tiene créditos para activar bypass instantáneo sin latencia."""

        try:

            import json, time

            from datetime import datetime

            cls._cache_file.parent.mkdir(parents=True, exist_ok=True)

            data = {

                "quota_exceeded": True,

                "timestamp": time.time(),

                "error": str(error_msg)[:300],

                "last_checked": datetime.now().isoformat()

            }

            cls._cache_file.write_text(json.dumps(data, indent=2), encoding="utf-8")

        except Exception:

            pass



    @classmethod

    def mark_quota_restored(cls):

        """Limpia el estado de cuota agotada cuando una llamada a ElevenLabs tiene éxito."""

        try:

            if cls._cache_file.exists():

                cls._cache_file.unlink()

        except Exception:

            pass





def clean_narration_text(raw_text: str, lang: str = "es") -> str:
    """Elimina acotaciones técnicas, pule puntuación y expande fonéticamente cifras y términos para dicción impecable."""
    is_en = str(lang or "").lower().startswith("en")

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

    # Limpiar paréntesis dentro de la narración (evitar que TTS diga "paréntesis")
    cleaned = re.sub(r'\(([^)]+)\)', r', \1, ', cleaned)

    # Normalizar abreviaturas comunes
    cleaned = re.sub(r'\bvs\.?\b', 'versus', cleaned, flags=re.IGNORECASE)

    # Proclamación del título
    def _clean_proclamation(m):
        full = m.group(1).strip()
        is_en_proc = bool(re.match(r'^(?:THIS\s+IS|This\s+is)\b', full, flags=re.IGNORECASE))
        if is_en_proc and re.match(r'^(?:THIS\s+IS|This\s+is)\s+(?:how|why|what|the|a|an)\b', full, flags=re.IGNORECASE):
            return full
        if not is_en_proc and re.match(r'^(?:ESTO\s+ES|Esto\s+es)\s+(?:cómo|como|por\s+qué|por\s+que|el|la|un|una)\b', full, flags=re.IGNORECASE):
            return full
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
        body = body.rstrip('.,!?') + '. '
        return prefix + body

    cleaned = re.sub(r'((?:Esto es|ESTO ES|This is|THIS IS)\s*:?\s*(?:[^.!?\n\r]|\.(?=\d)|(?<=\b[A-Z])\.)+[.!?]?)', _clean_proclamation, cleaned)

    cleaned = re.sub(r'\.{2,}', '. ', cleaned)
    cleaned = re.sub(r'\.\s*\.', '.', cleaned)
    cleaned = re.sub(r'\s*;\s*', ', ', cleaned)
    cleaned = re.sub(r'—|–', ', ', cleaned)

    # Fluidez prosódica anti-asma
    cleaned = re.sub(
        r'(^|[.!?]\s+)(Pero|Sin embargo|Además|Y|Así|Hoy|Entonces|Por eso|En cambio|Mientras tanto|De hecho|Aun así),\s+',
        r'\1\2 ',
        cleaned,
        flags=re.IGNORECASE
    )
    cleaned = re.sub(
        r'\.\s+([A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?:\s+[a-záéíóúñ]+)?)\.\s+(?=[A-ZÁÉÍÓÚÑa-záéíóúñ])',
        r'. \1, ',
        cleaned
    )

    # ══════════════════════════════════════════════════════════════════
    # NORMALIZACIÓN FONÉTICA BROADCAST SEGÚN IDIOMA (ES / EN)
    # ══════════════════════════════════════════════════════════════════
    if is_en:
        # INGLÉS
        cleaned = re.sub(r'%', ' percent', cleaned)
        cleaned = re.sub(r'\bkm/h\b', 'kilometers per hour', cleaned, flags=re.IGNORECASE)
        # Cifras y divisas en inglés
        cleaned = re.sub(r'\$([0-9]+(?:\.[0-9]+)?)\s*(?:B|billion|billions)\b', r'\1 billion dollars', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'\$([0-9]+(?:\.[0-9]+)?)\s*(?:M|million|millions)\b', r'\1 million dollars', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'\$200[,.]?000\b|\$200[kK]\b', 'two hundred thousand dollars', cleaned)
        cleaned = re.sub(r'\$100[,.]?000\b|\$100[kK]\b', 'one hundred thousand dollars', cleaned)
        cleaned = re.sub(r'\$50[,.]?000\b|\$50[kK]\b', 'fifty thousand dollars', cleaned)
        cleaned = re.sub(r'\$([0-9]{1,3}(?:,[0-9]{3})+)\b', lambda m: m.group(1).replace(',', '') + ' dollars', cleaned)
        cleaned = re.sub(r'\$([0-9]+)\b', r'\1 dollars', cleaned)
        cleaned = re.sub(r'\b1\s+dollars\b', 'one dollar', cleaned, flags=re.IGNORECASE)
        # Fonética inglés
        cleaned = re.sub(r'\bStuxnet\b', 'Stux-net', cleaned)
        cleaned = re.sub(r'\bC8\b', 'C-8', cleaned)
        cleaned = re.sub(r'\bCrypto\s+AG\b', 'Crypto A-G', cleaned)
    else:
        # ESPAÑOL
        cleaned = re.sub(r'%', ' por ciento', cleaned)
        cleaned = re.sub(r'\bkm/h\b', 'kilómetros por hora', cleaned, flags=re.IGNORECASE)
        # Grandes sumas
        cleaned = re.sub(r'\$70\.?000\s*(?:M|millones)\b', 'setenta mil millones de dólares', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'\$10\.?000\s*(?:M|millones)\b', 'diez mil millones de dólares', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'\$([0-9]+(?:\.[0-9]+)?)\s*(?:mil\s*millones|B|b)\b', r'\1 mil millones de dólares', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'\$([0-9]+)\s*(?:M|millones)\b', r'\1 millones de dólares', cleaned, flags=re.IGNORECASE)
        # Sumas específicas en miles
        cleaned = re.sub(r'\$200[\.,]000\b|\$200[kK]\b', 'doscientos mil dólares', cleaned)
        cleaned = re.sub(r'\$100[\.,]000\b|\$100[kK]\b', 'cien mil dólares', cleaned)
        cleaned = re.sub(r'\$500[\.,]000\b|\$500[kK]\b', 'quinientos mil dólares', cleaned)
        cleaned = re.sub(r'\$50[\.,]000\b|\$50[kK]\b', 'cincuenta mil dólares', cleaned)
        cleaned = re.sub(r'\$([0-9]+)\.?000\b', r'\1 mil dólares', cleaned)
        cleaned = re.sub(r'\$([0-9]+)\b', r'\1 dólares', cleaned)
        cleaned = re.sub(r'\b1\s+dólares\b', 'un dólar', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'\b2\s+dólares\b', 'dos dólares', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'\b3\s+dólares\b', 'tres dólares', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'\b4\s+dólares\b', 'cuatro dólares', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'\b5\s+dólares\b', 'cinco dólares', cleaned, flags=re.IGNORECASE)
        # Cantidades numéricas comunes mal leídas
        cleaned = re.sub(r'\b1\.000\b', 'mil', cleaned)
        cleaned = re.sub(r'\b110\.000\b', 'ciento diez mil', cleaned)
        # Fonética de siglas y nombres propios en español
        cleaned = re.sub(r'\bD\.?\s*B\.?\s*Cooper\b', 'D. B. Cooper', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'\bMKUltra\b|\bMK\s*Ultra\b', 'MK-Ultra', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'\bC8\b', 'C-ocho', cleaned)
        cleaned = re.sub(r'\bCrypto\s+AG\b', 'Crypto A-G', cleaned)
        cleaned = re.sub(r'\bBoeing\s*727\b', 'Boeing setecientos veintisiete', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'\bSiemens\b', 'Símens', cleaned)
        cleaned = re.sub(r'\bDoppler\b', 'Dópler', cleaned)
        cleaned = re.sub(r'\bECHELON\b', 'Échelon', cleaned)
        cleaned = re.sub(r'\bVasili\s+Ar[kj]h?ipov\b', 'Vasili Arjípov', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'\bNotarbartolo\b', 'Notarbártolo', cleaned)
        cleaned = re.sub(r'\bUSB\b', 'U-S-B', cleaned)
        cleaned = re.sub(r'\bCIA\b', 'C-I-A', cleaned)
        cleaned = re.sub(r'\bFBI\b', 'F-B-I', cleaned)
        cleaned = re.sub(r'\bFDA\b', 'F-D-A', cleaned)
        cleaned = re.sub(r'\bSEC\b', 'S-E-C', cleaned)

    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned

def _probe_audio_duration(audio_file: Path) -> float:

    """Mide la duración exacta en segundos de un archivo WAV o MP3 con precisión de milisegundos."""

    if not audio_file or not audio_file.exists():

        return 0.0

    if audio_file.suffix.lower() == ".wav":

        try:

            import wave

            with wave.open(str(audio_file), "rb") as wf:

                frames = wf.getnframes()

                rate = wf.getframerate()

                if rate > 0:

                    return float(frames) / float(rate)

        except Exception:

            pass

    try:

        cmd = [

            "ffprobe", "-v", "error", "-show_entries", "format=duration",

            "-of", "default=noprint_wrappers=1:nokey=1", str(audio_file)

        ]

        res = subprocess.run(cmd, capture_output=True, text=True, timeout=10)

        if res.returncode == 0 and res.stdout.strip():

            return float(res.stdout.strip())

    except Exception:

        pass

    return 0.0





def _build_exact_title_proclamation(topic_title: str, fallback_proc: str = "", lang: str = "es") -> str:

    """Construye la proclamación exacta del título ('Esto es: [TÍTULO OFICIAL].') garantizando 100% coincidencia

    con el título que aparece en pantalla en el Title Card."""

    is_en = str(lang).lower().startswith("en")

    prefix = "This is: " if is_en else "Esto es: "

    raw_t = (topic_title or "").strip()

    if not raw_t and fallback_proc:

        raw_t = re.sub(r'^(?:Esto\s+es|This\s+is)\s*:?\s*', '', fallback_proc, flags=re.IGNORECASE).strip()

    if not raw_t:

        return fallback_proc.strip()

    raw_t = re.sub(r'^(?:Esto\s+es|This\s+is)\s*:?\s*', '', raw_t, flags=re.IGNORECASE).strip()

    raw_t = re.sub(r'\bvs\.?\b', 'versus', raw_t, flags=re.IGNORECASE)

    raw_t = re.sub(r'\s*:\s*', ', ', raw_t)

    raw_t = raw_t.rstrip('.,!?') + '.'

    return f"{prefix}{raw_t}"





def _split_cold_open_and_title(clean_text: str, topic_title: str = "", lang: str = "es") -> tuple[str, str, str, bool]:

    """Aísla quirúrgicamente:

    1. cold_open_text (gancho inicial antes de 'Esto es:')

    2. title_proclamation_text ('Esto es: [TÍTULO EXACTO DEL VIDEO].')

    3. body_text (resto del documental después de la pausa dramática)

    """

    m_title = re.search(r'((?:Esto es|This is)\s*:?\s*(?:[^.!?\n]|\.(?=\d)|(?<=\b[A-Z])\.)+[.!?])', clean_text, flags=re.IGNORECASE)

    if m_title and m_title.start() < 2600 and m_title.end() < len(clean_text) - 10:

        cold_open_text = clean_text[:m_title.start()].strip()

        raw_found_title = m_title.group(1).strip()

        title_proc_text = _build_exact_title_proclamation(topic_title, fallback_proc=raw_found_title, lang=lang)

        body_text = clean_text[m_title.end():].strip()
        body_text = re.sub(r"^[,\s.]+", "", body_text).strip()

        if cold_open_text and body_text:

            return cold_open_text, title_proc_text, body_text, True



    # Si el guion omitió 'Esto es:', inyectarlo tras las primeras 3 oraciones del Cold Open

    if topic_title and len(clean_text) > 350:

        sentences = re.split(r'(?<=[.!?])\s+', clean_text)

        if len(sentences) >= 5:

            cold_open_text = " ".join(sentences[:3]).strip()

            title_proc_text = _build_exact_title_proclamation(topic_title, lang=lang)

            body_text = " ".join(sentences[3:]).strip()

            return cold_open_text, title_proc_text, body_text, True



    return clean_text, "", "", False





def _save_title_timing_metadata(

    work_dir: Path,

    lang: str,

    cold_dur: float,

    pre_pause_dur: float,

    title_dur: float,

    post_pause_dur: float,

    proclamation_text: str,

    adelay_sec: float = 0.15

) -> dict:

    """Guarda los tiempos exactos medidos por hardware para que el Title Card visual aparezca en el milisegundo exacto

    en que el narrador dice 'Esto es: [TÍTULO]' y se mantenga durante toda la pausa dramática post-título."""

    import json

    title_start = round(adelay_sec + cold_dur + pre_pause_dur, 2)

    title_speech_end = round(title_start + title_dur, 2)

    title_card_dur = round(title_dur + post_pause_dur, 2)

    title_card_end = round(title_start + title_card_dur, 2)

    meta = {

        "lang": lang,

        "cold_open_dur_sec": round(cold_dur, 2),

        "pre_title_pause_sec": round(pre_pause_dur, 2),

        "title_start_sec": title_start,

        "title_speech_dur_sec": round(title_dur, 2),

        "title_speech_end_sec": title_speech_end,

        "post_title_pause_sec": round(post_pause_dur, 2),

        "title_card_dur_sec": title_card_dur,

        "title_card_end_sec": title_card_end,

        "proclamation_text": proclamation_text

    }

    try:

        lang_code = "en" if str(lang).lower().startswith("en") else "es"

        (work_dir / f"title_timing_{lang_code}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

        if lang_code == "es":

            (work_dir / "title_timing.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    except Exception as _e:

        print(f"[voice] Warning saving title_timing: {_e}")

    return meta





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





def master_studio_fallback_audio(input_mp3: Path, output_mp3: Path, is_short: bool = False) -> Path:

    """Masterizado acústico broadcast especializado para igualar el timbre, peso y presencia de N2HSRirbsHTZ8DE2WqjB:

    1. adelay + apad: protege la primera y última palabra.

    2. highpass=75Hz: limpia frecuencias subsónicas sin adelgazar la voz.

    3. equalizer 125Hz (+3.2dB): aporta la profundidad de caja torácica característica de ElevenLabs.

    4. equalizer 2600Hz (+1.8dB): presencia y articulación en consonantes.

    5. equalizer 7500Hz (-2.0dB): de-esser sutil para eliminar asperezas digitales.

    6. acompressor broadcast: comprime picos con suavidad (ratio 2.2, makeup 2.5dB).

    7. loudnorm EBU R128: fija volumen a -14 LUFS con True Peak a -1.5 dB.

    """

    temp_out = output_mp3.with_suffix(".studio_tmp.mp3")

    delay_ms = "80|80" if is_short else "150|150"

    pad_s = "0.8" if is_short else "1.5"

    af_chain = (
        f"adelay={delay_ms},"
        f"apad=pad_dur={pad_s},"
        "highpass=f=75,"
        "equalizer=f=120:width_type=h:width=50:g=3.5,"
        "equalizer=f=450:width_type=h:width=150:g=-1.8,"
        "equalizer=f=2800:width_type=h:width=800:g=2.0,"
        "equalizer=f=7200:width_type=h:width=1800:g=-2.5,"
        "acompressor=threshold=-20dB:ratio=2.2:attack=15:release=180:makeup=2.5dB,"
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





def _synthesize_gemini_tts_chunk(chunk_text: str, out_wav: Path, voice_name: str = "Orus", lang: str = "es", is_short: bool = False) -> bool:

    """Sintetiza un bloque con el motor neuronal generativo humano Gemini 2.5 Flash TTS ($0.00, 24kHz PCM -> 48kHz WAV).

    Rota entre las 3 claves API y aplica espera inteligente ante límites RPM para garantizar 100% voz humana."""

    import re as _re_tts
    import time

    from google import genai

    from google.genai import types

    from modules.gemini_pool import get_active_gemini_key, rotate_to_next_key, get_all_gemini_keys

    # FIX DE RAÍZ: Gemini 2.5 Flash Preview TTS corta diálogos largos (>240 chars) a mitad de frase.
    # Dividir automáticamente por oraciones en bloques <=230 chars y unir sin cortes garantiza 100% del guion hablado.
    txt_clean = str(chunk_text or "").strip()
    if len(txt_clean) > 240:
        sents = [s.strip() for s in _re_tts.split(r"(?<=[.!?…])\s+", txt_clean) if s.strip()]
        sub_chunks, cur = [], ""
        for s in sents:
            if cur and len(cur) + 1 + len(s) > 230:
                sub_chunks.append(cur)
                cur = s
            else:
                cur = f"{cur} {s}".strip() if cur else s
        if cur:
            sub_chunks.append(cur)
        if len(sub_chunks) > 1:
            part_wavs = []
            for si, sc in enumerate(sub_chunks):
                pw = out_wav.with_name(f"{out_wav.stem}_p{si:02d}.wav")
                ok_part = _synthesize_gemini_tts_chunk(sc, pw, voice_name=voice_name, lang=lang, is_short=is_short)
                if not ok_part or not pw.exists():
                    for p in part_wavs:
                        p.unlink(missing_ok=True)
                    return False
                part_wavs.append(pw)
            concat_txt = out_wav.with_suffix(".concat.txt")
            concat_txt.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in part_wavs), encoding="utf-8")
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                 "-af", "loudnorm=I=-14:TP=-1.5:LRA=7", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)],
                check=False,
            )
            concat_txt.unlink(missing_ok=True)
            for p in part_wavs:
                p.unlink(missing_ok=True)
            return out_wav.exists() and out_wav.stat().st_size > 2000



    is_es = str(lang).lower().startswith("es")

    if is_short:
        style_instruction = (
            "Narration style: High-energy, gripping, viral investigative documentary narrator in neutral Spanish. "
            "Punchy, fast-paced cadence, sharp enunciation, high vocal dynamics, zero monotone, zero sleepy whisper.\n\n"
            f"Read this exact transcript aloud without adding or omitting any words:\n{chunk_text}"
            if is_es else
            "Narration style: High-energy, gripping, viral investigative documentary narrator in American English. "
            "Punchy, fast-paced cadence, sharp enunciation, high vocal dynamics, zero monotone, zero sleepy whisper.\n\n"
            f"Read this exact transcript aloud without adding or omitting any words:\n{chunk_text}"
        )
    else:
        style_instruction = (
            "Narration style: Engaging, authoritative, dramatic investigative documentary narrator in neutral Spanish "
            "(cinematic documentary storytelling style). Expressive inflection, natural human breathing, dynamic cadence, lively pace, zero monotone, zero sleepy whisper.\n\n"
            f"Read this exact transcript aloud without adding or omitting any words:\n{chunk_text}"
            if is_es else
            "Narration style: Engaging, authoritative, dramatic investigative documentary narrator in American English "
            "(cinematic documentary storytelling style). Expressive inflection, natural breathing, dynamic cadence, lively pace, zero monotone, zero sleepy whisper.\n\n"
            f"Read this exact transcript aloud without adding or omitting any words:\n{chunk_text}"
        )



    keys = get_all_gemini_keys()

    max_attempts = max(6, len(keys) * 3)

    for attempt in range(max_attempts):

        # Rotar clave proactivamente en cada bloque para distribuir RPM entre las 3 claves

        if attempt > 0:

            rotate_to_next_key(reason=f"TTS retry #{attempt}")

        key = get_active_gemini_key()

        try:

            client = genai.Client(api_key=key, http_options=types.HttpOptions(api_version="v1beta", timeout=45_000))

            resp = client.models.generate_content(

                model="gemini-2.5-flash-preview-tts",

                contents=style_instruction,

                config=types.GenerateContentConfig(

                    response_modalities=["AUDIO"],

                    speech_config=types.SpeechConfig(

                        voice_config=types.VoiceConfig(

                            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name)

                        )

                    ),

                ),

            )

            part = resp.candidates[0].content.parts[0]

            pcm_bytes = part.inline_data.data

            if not pcm_bytes or len(pcm_bytes) < 2000:

                continue



            # Rotar para el siguiente bloque de modo que las 3 claves trabajen en round-robin

            rotate_to_next_key(reason="Round-robin TTS load balance")



            raw_pcm = out_wav.with_suffix(".raw_s16le.pcm")

            raw_pcm.write_bytes(pcm_bytes)

            cmd = [

                "ffmpeg", "-y",

                "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", str(raw_pcm),

                "-af", "silenceremove=start_periods=1:start_silence=0.06:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_silence=0.10:start_threshold=-50dB,areverse,loudnorm=I=-14:TP=-1.5:LRA=7", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",

                str(out_wav),

            ]

            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            raw_pcm.unlink(missing_ok=True)

            if out_wav.exists() and out_wav.stat().st_size > 2000:
                # Guardián anti-corte: verificar que Gemini leyó TODA la frase (duración mínima proporcional a palabras)
                n_words = max(1, len(txt_clean.split()))
                min_sec = max(0.65, n_words * 0.21)
                dur_sec = max(0.0, (out_wav.stat().st_size - 44) / (48000 * 2 * 2))
                if dur_sec >= min_sec:
                    return True
                out_wav.unlink(missing_ok=True)
                continue

        except Exception as e_gtts:

            err_s = str(e_gtts)

            print(f"[voice] Aviso Gemini 2.5 TTS intento {attempt+1}/{max_attempts}: {err_s[:100]}")

            if "429" in err_s or "RESOURCE_EXHAUSTED" in err_s:

                # Si todas las claves dieron 429 en esta ventana de minuto, esperar breve enfriamiento RPM

                if attempt >= len(keys) - 1:

                    time.sleep(10)

            else:

                time.sleep(2)

    return False





def generate_voice_studio_fallback(

    text: str,

    output_path: Path,

    lang: str = "es",

    voice_name: str = None,

    rate: str = "-4%",
    pitch: str = "-2Hz",

    log_callback=None,

    topic_title: str = "",

    is_short: bool = False

) -> int:

    """Generador de voz de estudio gratuito de doble capa cuando ElevenLabs no tiene créditos:

    - Capa 1 (Prioritaria): Gemini 2.5 Flash Generative Human TTS (Voz 'Orus', 100% humana con respiración y cadencia real, $0.00).

    - Capa 2 (Emergencia Offline/Cuota): Edge-TTS JorgeNeural Studio Mastered."""

    import asyncio, json



    clean_text = clean_narration_text(text)

    total_chars = len(clean_text)

    output_path.parent.mkdir(parents=True, exist_ok=True)



    is_es = lang.lower().startswith("es")

    if not voice_name:

        voice_name = "es-MX-JorgeNeural" if is_es else "en-US-ChristopherNeural"



    if not pitch.startswith(("+", "-")):

        pitch = f"+{pitch}"



    if not is_short:

        cold_open_txt, title_proc_txt, body_txt, has_isolated_title_chunk = _split_cold_open_and_title(

            clean_text, topic_title=topic_title, lang=lang

        )

        if has_isolated_title_chunk:

            chunks = [cold_open_txt, title_proc_txt] + split_text_into_chunks(body_txt, max_chars=750)

        else:

            chunks = split_text_into_chunks(clean_text, max_chars=750)

    else:

        cold_open_txt, title_proc_txt, body_txt, has_isolated_title_chunk = clean_text, "", "", False

        chunks = split_text_into_chunks(clean_text, max_chars=750)



    temp_dir = output_path.parent / "temp_studio_chunks"

    temp_dir.mkdir(parents=True, exist_ok=True)



    used_gemini_human_tts = False

    gemini_voice = "Orus"

    PRE_TITLE_PAUSE_SEC = 0.75

    POST_TITLE_PAUSE_SEC = 2.85



    try:

        if log_callback:

            try:

                log_callback(f"🎙️ [Voz Humana Generativa Gratuita - Nivel 2]: Sintetizando con Gemini 2.5 Flash TTS ('{gemini_voice}', cadencia humana real)...")

            except Exception:

                pass



        chunk_files = []

        gemini_ok_count = 0

        cold_wav_path = None

        title_wav_path = None



        for idx, ch in enumerate(chunks, 1):

            wav_file = temp_dir / f"chunk_{idx:03d}.wav"

            if _synthesize_gemini_tts_chunk(ch, wav_file, voice_name=gemini_voice, lang=lang, is_short=is_short):

                chunk_files.append(wav_file)

                gemini_ok_count += 1

            else:

                import edge_tts

                c_mp3 = temp_dir / f"chunk_{idx:03d}.mp3"

                async def _synth_edge(chunk_str=ch, p=c_mp3):

                    comm = edge_tts.Communicate(chunk_str, voice_name, rate=rate, pitch=pitch)

                    await comm.save(str(p))

                asyncio.run(_synth_edge())

                subprocess.run(

                    ["ffmpeg", "-y", "-i", str(c_mp3), "-af", "loudnorm=I=-14:TP=-1.5:LRA=7", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(wav_file)],

                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL

                )

                chunk_files.append(wav_file if wav_file.exists() else c_mp3)



            if has_isolated_title_chunk and idx == 1:

                cold_wav_path = wav_file

                pre_sil_wav = temp_dir / "pre_title_pause.wav"

                subprocess.run(

                    ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{PRE_TITLE_PAUSE_SEC:.2f}", "-c:a", "pcm_s16le", str(pre_sil_wav)],

                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL

                )

                if pre_sil_wav.exists():

                    chunk_files.append(pre_sil_wav)



            elif has_isolated_title_chunk and idx == 2:

                title_wav_path = wav_file

                post_sil_wav = temp_dir / "post_title_pause.wav"

                subprocess.run(

                    ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{POST_TITLE_PAUSE_SEC:.2f}", "-c:a", "pcm_s16le", str(post_sil_wav)],

                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL

                )

                if post_sil_wav.exists():

                    chunk_files.append(post_sil_wav)

                if cold_wav_path and title_wav_path:

                    d_cold = _probe_audio_duration(cold_wav_path)

                    d_title = _probe_audio_duration(title_wav_path)

                    t_meta = _save_title_timing_metadata(

                        work_dir=output_path.parent,

                        lang=lang,

                        cold_dur=d_cold,

                        pre_pause_dur=PRE_TITLE_PAUSE_SEC,

                        title_dur=d_title,

                        post_pause_dur=POST_TITLE_PAUSE_SEC,

                        proclamation_text=title_proc_txt,

                        adelay_sec=0.15

                    )

                    if log_callback:

                        try:

                            log_callback(

                                f"🎯 [Sincronía Título Exacta]: '{title_proc_txt}' -> inicia en t={t_meta['title_start_sec']:.2f}s, "

                                f"termina voz en {t_meta['title_speech_end_sec']:.2f}s + pausa dramática de {POST_TITLE_PAUSE_SEC:.2f}s "

                                f"(Title Card hasta {t_meta['title_card_end_sec']:.2f}s)."

                            )

                        except Exception:

                            pass



        used_gemini_human_tts = (gemini_ok_count > 0)



        if len(chunk_files) == 1:

            master_studio_fallback_audio(chunk_files[0], output_path, is_short=is_short)

        elif len(chunk_files) > 1:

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

                master_studio_fallback_audio(raw_merged, output_path, is_short=is_short)

            else:

                master_studio_fallback_audio(chunk_files[0], output_path, is_short=is_short)

    finally:

        import shutil

        try:

            shutil.rmtree(temp_dir, ignore_errors=True)

        except Exception:

            pass



    try:

        report_file = output_path.parent / "voice_casting_report.json"

        provider_label = "gemini_2_5_flash_human_tts" if used_gemini_human_tts else "edge_tts_studio_match"

        active_v = f"Gemini 2.5 Flash Human TTS ({gemini_voice})" if used_gemini_human_tts else f"{voice_name} Studio Matched"

        casting_report = {

            "key": "predeterminada",

            "voice_id": "N2HSRirbsHTZ8DE2WqjB",

            "base_voice": "N2HSRirbsHTZ8DE2WqjB",

            "fallback_active": True,

            "fallback_provider": provider_label,

            "fallback_voice": gemini_voice if used_gemini_human_tts else voice_name,

            "name": f"Voz Oficial Monopolio Cero ({active_v})",

            "rate": rate,

            "pitch": pitch,

            "status": "fallback_active"

        }

        with open(report_file, "w", encoding="utf-8") as f_rep:

            json.dump(casting_report, f_rep, ensure_ascii=False, indent=2)

    except Exception:

        pass



    return total_chars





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

                ElevenLabsQuotaManager.mark_quota_restored()

                with open(output_path, "wb") as f:

                    for chunk in response.iter_content(chunk_size=8192):

                        if chunk:

                            f.write(chunk)

                return len(text)

            else:

                resp_text = response.text
                is_quota_or_payment = (
                    response.status_code in (401, 402, 403, 429)
                    or any(x in resp_text.lower() for x in (
                        "quota_exceeded", "exceeds your quota", "insufficient_credits", "credits remaining",
                        "payment_required", "payment_issue", "payment", "failed or incomplete payment",
                        "invoice", "unauthorized", "subscription"
                    ))
                )
                if is_quota_or_payment:
                    ElevenLabsQuotaManager.mark_quota_exceeded(resp_text)
                    raise ElevenLabsQuotaExceededError(f"ElevenLabs Quota/Payment Issue ({response.status_code}): {resp_text}")

                raise RuntimeError(f"Error ElevenLabs ({response.status_code}): {resp_text}")

        except ElevenLabsQuotaExceededError:

            raise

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

        "stability": 0.55,

        "speed": 0.96,

        "style": 0.03,

        "gender": "male"

    },

    "masculina": {

        "id": "N2HSRirbsHTZ8DE2WqjB",

        "name": "Voz Oficial Monopolio Cero (N2HSRirbsHTZ8DE2WqjB)",

        "stability": 0.55,

        "speed": 0.96,

        "style": 0.03,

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





def generate_voice_elevenlabs(text: str, output_path: Path, voice_id: str = None, model_id: str = "eleven_multilingual_v2", log_callback=None, topic_title: str = "", is_short: bool = False) -> int:

    """Genera locución con ElevenLabs (N2HSRirbsHTZ8DE2WqjB). Si la cuota está agotada o no hay créditos,

    conmuta automáticamente a la voz de estudio afinada acústicamente de manera transparente y sin costo."""

    from modules.config import USE_ELEVENLABS as _USE_EL
    api_key = os.getenv("ELEVENLABS_API_KEY") if _USE_EL else None



    if not api_key or ElevenLabsQuotaManager.is_quota_exceeded():

        if log_callback:

            try:

                log_callback("🎙️ [ElevenLabs Contingencia]: Créditos agotados o en pausa. Activando voz oficial de estudio afinada acústicamente (JorgeNeural Studio Mastered) sin costo...")

            except Exception:

                pass

        return generate_voice_studio_fallback(text, output_path, lang="es", log_callback=log_callback, topic_title=topic_title, is_short=is_short)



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



    if not is_short:

        cold_open_txt, title_proc_txt, body_txt, has_isolated_title_chunk = _split_cold_open_and_title(

            clean_text, topic_title=topic_title, lang="es"

        )

        if has_isolated_title_chunk:

            chunks = [cold_open_txt, title_proc_txt] + split_text_into_chunks(body_txt, max_chars=750)

        else:

            chunks = split_text_into_chunks(clean_text, max_chars=750)

    else:

        cold_open_txt, title_proc_txt, body_txt, has_isolated_title_chunk = clean_text, "", "", False

        chunks = split_text_into_chunks(clean_text, max_chars=750)



    temp_dir = output_path.parent / "temp_voice_chunks"

    temp_dir.mkdir(parents=True, exist_ok=True)

    PRE_TITLE_PAUSE_SEC = 0.75

    POST_TITLE_PAUSE_SEC = 2.85



    chunk_files = []

    cold_wav_path = None

    title_wav_path = None

    try:

        for idx, chunk in enumerate(chunks, 1):

            if log_callback:

                try:

                    log_callback(f"[ElevenLabs {real_voice_id}]: sintetizando bloque {idx}/{len(chunks)} ({len(chunk)} chars)...")

                except Exception as _e:

                    print(f"[voice] Error: {_e}")

            chunk_file = temp_dir / f"chunk_{idx:03d}.mp3"

            # No pasar next_text a los bloques 1 y 2 (Cold Open y Título) para que cierren con cadencia conclusiva limpia

            prev_txt = chunks[idx - 2] if idx > 3 else None

            next_txt = chunks[idx] if (idx > 2 and idx < len(chunks)) else None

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



            if has_isolated_title_chunk and idx == 1:

                cold_wav_path = wav_file

                pre_sil_wav = temp_dir / "pre_title_pause.wav"

                subprocess.run(

                    ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{PRE_TITLE_PAUSE_SEC:.2f}", "-c:a", "pcm_s16le", str(pre_sil_wav)],

                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL

                )

                if pre_sil_wav.exists():

                    chunk_files.append(pre_sil_wav)



            elif has_isolated_title_chunk and idx == 2:

                title_wav_path = wav_file

                post_sil_wav = temp_dir / "post_title_pause.wav"

                subprocess.run(

                    ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{POST_TITLE_PAUSE_SEC:.2f}", "-c:a", "pcm_s16le", str(post_sil_wav)],

                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL

                )

                if post_sil_wav.exists():

                    chunk_files.append(post_sil_wav)

                if cold_wav_path and title_wav_path:

                    d_cold = _probe_audio_duration(cold_wav_path)

                    d_title = _probe_audio_duration(title_wav_path)

                    t_meta = _save_title_timing_metadata(

                        work_dir=output_path.parent,

                        lang="es",

                        cold_dur=d_cold,

                        pre_pause_dur=PRE_TITLE_PAUSE_SEC,

                        title_dur=d_title,

                        post_pause_dur=POST_TITLE_PAUSE_SEC,

                        proclamation_text=title_proc_txt,

                        adelay_sec=0.15

                    )

                    if log_callback:

                        try:

                            log_callback(

                                f"🎯 [Sincronía Título Exacta]: '{title_proc_txt}' -> inicia en t={t_meta['title_start_sec']:.2f}s, "

                                f"termina voz en {t_meta['title_speech_end_sec']:.2f}s + pausa dramática de {POST_TITLE_PAUSE_SEC:.2f}s "

                                f"(Title Card hasta {t_meta['title_card_end_sec']:.2f}s)."

                            )

                        except Exception:

                            pass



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



    except (ElevenLabsQuotaExceededError, Exception) as e_tts:
        err_str = str(e_tts)
        ElevenLabsQuotaManager.mark_quota_exceeded(err_str)
        if log_callback:
            try:
                log_callback(f"⚠️ [ElevenLabs Interrumpido / Contingencia]: {err_str[:120]}. Conmutando de inmediato a la voz de estudio afinada acústicamente ($0.00)...")
            except Exception:
                pass
        return generate_voice_studio_fallback(text, output_path, lang="es", log_callback=log_callback, topic_title=topic_title, is_short=is_short)



    finally:

        # Limpiar fragmentos temporales

        import shutil

        try:

            shutil.rmtree(temp_dir)

        except Exception:

            pass



    return total_chars





def generate_voice_english(text: str, output_path: Path, voice_name: str = "en-US-ChristopherNeural", log_callback=None, topic_title: str = "") -> int:

    """Genera locución profesional en inglés con separación quirúrgica del título (0.75s pre-título + 2.85s post-título)

    y concatenación WAV PCM 48kHz stereo sin cortes."""

    clean_text = clean_narration_text(text)

    total_chars = len(clean_text)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    PRE_TITLE_PAUSE_SEC = 0.75

    POST_TITLE_PAUSE_SEC = 2.85



    try:

        import asyncio, edge_tts



        cold_open_txt, title_proc_txt, body_txt, has_isolated_title_chunk = _split_cold_open_and_title(

            clean_text, topic_title=topic_title, lang="en"

        )

        if has_isolated_title_chunk:

            chunks = [cold_open_txt, title_proc_txt] + split_text_into_chunks(body_txt, max_chars=750)

        else:

            chunks = split_text_into_chunks(clean_text, max_chars=750)



        temp_dir = output_path.parent / "temp_voice_en_chunks"

        temp_dir.mkdir(parents=True, exist_ok=True)

        chunk_files = []

        cold_wav_path = None

        title_wav_path = None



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

                wav_file = temp_dir / f"chunk_{idx:03d}.wav"

                if cf.exists() and cf.stat().st_size > 1000:

                    subprocess.run(

                        ["ffmpeg", "-y", "-i", str(cf), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(wav_file)],

                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL

                    )

                    chunk_files.append(wav_file if wav_file.exists() else cf)



                if has_isolated_title_chunk and idx == 1:

                    cold_wav_path = wav_file

                    pre_sil_wav = temp_dir / "pre_title_pause.wav"

                    subprocess.run(

                        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{PRE_TITLE_PAUSE_SEC:.2f}", "-c:a", "pcm_s16le", str(pre_sil_wav)],

                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL

                    )

                    if pre_sil_wav.exists():

                        chunk_files.append(pre_sil_wav)



                elif has_isolated_title_chunk and idx == 2:

                    title_wav_path = wav_file

                    post_sil_wav = temp_dir / "post_title_pause.wav"

                    subprocess.run(

                        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{POST_TITLE_PAUSE_SEC:.2f}", "-c:a", "pcm_s16le", str(post_sil_wav)],

                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL

                    )

                    if post_sil_wav.exists():

                        chunk_files.append(post_sil_wav)

                    if cold_wav_path and title_wav_path:

                        d_cold = _probe_audio_duration(cold_wav_path)

                        d_title = _probe_audio_duration(title_wav_path)

                        _save_title_timing_metadata(

                            work_dir=output_path.parent,

                            lang="en",

                            cold_dur=d_cold,

                            pre_pause_dur=PRE_TITLE_PAUSE_SEC,

                            title_dur=d_title,

                            post_pause_dur=POST_TITLE_PAUSE_SEC,

                            proclamation_text=title_proc_txt,

                            adelay_sec=0.15

                        )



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





def generate_voice_gemini_tts(text: str, output_path: Path, voice_name: str = "Orus", lang: str = "es") -> int:

    """Generador de voz humana generativa con Gemini 2.5 Flash TTS (y fallback automático a Studio Match)."""

    return generate_voice_studio_fallback(text, output_path, lang=lang, is_short=False)





def harmonize_script_cold_open(script: str, presentation: dict, lang: str = "es", topic_title: str = "") -> str:

    """Garantiza que el guion tenga EXACTAMENTE UN Cold Open fluido y profesional,

    eliminando cualquier doble introducción y asegurando que el título proclamado coincida

    100% palabra por palabra con el título oficial del video (topic_title).

    """

    if not script:

        return script



    marker = "esto es" if lang == "es" else "this is"

    script_lower = script.lower()



    p_hook = presentation.get(f"hook_script_{lang}", "").strip() if presentation else ""

    p_proc = presentation.get(f"title_proclamation_{lang}", "").strip() if presentation else ""

    if topic_title and lang == "es":

        p_proc = _build_exact_title_proclamation(topic_title, fallback_proc=p_proc, lang="es")

    elif p_proc and not p_proc.endswith("."):

        p_proc += "."



    # 1. Si el guion contiene una o más proclamaciones en la primera parte, unificar el cuerpo

    all_occ = [m.start() for m in re.finditer(re.escape(marker), script_lower)]

    cold_occ = [o for o in all_occ if o < 2500]

    if cold_occ:

        last_cold = cold_occ[-1]

        nl_pos = script.find("\n", last_cold)

        dot_pos = script.find(".", last_cold + 10)

        if dot_pos != -1 and (nl_pos == -1 or dot_pos < nl_pos):

            title_line_end = dot_pos + 1

        elif nl_pos != -1:

            title_line_end = nl_pos

        else:

            title_line_end = min(len(script), last_cold + 120)

        body = script[title_line_end:].strip()

        body = re.sub(r'^\s*[\.\s]+\s*', '', body)



        hook_to_use = p_hook if p_hook else script[:cold_occ[0]].replace("[PRESENTACIÓN - COLD OPEN]", "").replace("[PRESENTATION - COLD OPEN]", "").strip()

        proc_to_use = p_proc if p_proc else _build_exact_title_proclamation(topic_title, fallback_proc=script[last_cold:title_line_end].strip(), lang=lang)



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



    # Armonizar de forma robusta el guion para garantizar EXACTAMENTE UN SOLO COLD OPEN y TÍTULO EXACTO

    script_es = harmonize_script_cold_open(script_es, presentation or {}, lang="es", topic_title=topic_title)

    if script_en:

        script_en = harmonize_script_cold_open(script_en, presentation or {}, lang="en")



    results = {}



    # 1. Narrador Español (Master - Casting Dinámico Inteligente)

    path_es = work_dir / "voice_es.mp3"

    if path_es.exists() and path_es.stat().st_size > 50000:

        if log_callback:

            log_callback("🎙️ [Caché]: Locución en español ya existente en disco, reutilizando sin costo...")

        chars_es = len(clean_narration_text(script_es))

    else:

        chars_es = generate_voice_elevenlabs(script_es, path_es, voice_id=voice_id_es, log_callback=log_callback, topic_title=topic_title)

        if ElevenLabsQuotaManager.is_quota_exceeded():

            log_credit_usage(video_id, "edge_tts_studio_match", chars_es, "chars", cost_usd_est=0.0)

        else:

            log_credit_usage(video_id, "elevenlabs", chars_es, "chars", cost_usd_est=(chars_es / 1000) * 0.18)

    # Sanear cualquier silencio muerto accidental (>3.6s tras t=58s, fuera de la pausa solemne del título)
    try:
        for _cand_v in (path_es, path_es.with_suffix(".raw_unpaced.mp3")):
            if _cand_v.exists() and _cand_v.stat().st_size > 50000:
                _res_s = subprocess.run(["ffmpeg", "-i", str(_cand_v), "-af", "silencedetect=noise=-40dB:d=2.3", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
                _s_starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9.]+)", _res_s.stderr)]
                _s_ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9.]+)", _res_s.stderr)]
                _bad_gaps = [(st, en) for st, en in zip(_s_starts, _s_ends) if st > 58.0 and (en - st) >= 2.3]
                if _bad_gaps:
                    _st0, _en0 = _bad_gaps[0][0], _bad_gaps[-1][1]
                    _tmp_fix = _cand_v.with_suffix(".healed_tmp.mp3")
                    subprocess.run(["ffmpeg", "-y", "-i", str(_cand_v), "-filter_complex", f"[0:a]atrim=0:{_st0+0.55:.3f},asetpts=PTS-STARTPTS[a1];[0:a]atrim=start={_en0-0.10:.3f},asetpts=PTS-STARTPTS[a2];[a1][a2]concat=n=2:v=0:a=1[out]", "-map", "[out]", "-c:a", "libmp3lame", "-b:a", "256k", str(_tmp_fix)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    if _tmp_fix.exists() and _tmp_fix.stat().st_size > 50000:
                        _tmp_fix.replace(_cand_v)
    except Exception:
        pass
    results["es"] = {"path": path_es, "chars": chars_es}



    # 2. Narrador Inglés (Adaptación de género con Edge-TTS — GRATIS)

    # Solo generar locución en inglés si ENABLE_ENGLISH está explícitamente activado (por defecto desactivado)
    from modules.config import ENABLE_ENGLISH
    if ENABLE_ENGLISH and script_en and len(script_en.strip()) > 50:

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





if __name__ == "__main__":

    import sys

    try:

        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    except Exception:

        pass

    import argparse

    parser = argparse.ArgumentParser(description="Gestor de Voz y Contingencia Monopolio Cero")

    parser.add_argument("--status", action="store_true", help="Muestra el estado de la cuota de ElevenLabs")

    parser.add_argument("--reset", action="store_true", help="Limpia la caché de cuota")

    parser.add_argument("--test", action="store_true", help="Prueba la síntesis de una frase corta")

    args = parser.parse_args()



    if args.reset:

        ElevenLabsQuotaManager.mark_quota_restored()

        print("✅ Estado de cuota reiniciado. ElevenLabs será probado en la siguiente ejecución.")

    elif args.test:

        test_file = ROOT / "work" / "cli_voice_test.mp3"

        print("🎙️ Probando síntesis vocal con enrutador inteligente...")

        generate_voice_elevenlabs("Probando el sistema inteligente de voz de Monopolio Cero.", test_file, log_callback=print)

        print(f"✅ Audio generado en {test_file} ({test_file.stat().st_size} bytes)")

    else:

        is_exc = ElevenLabsQuotaManager.is_quota_exceeded()

        mode = "RESPALDO DE ESTUDIO GRATUITO (es-MX-JorgeNeural + Studio EQ)" if is_exc else "ELEVENLABS OFICIAL (N2HSRirbsHTZ8DE2WqjB)"

        print("=" * 60)

        print("ESTADO DEL MOTOR VOCAL - MONOPOLIO CERO")

        print("=" * 60)

        print(f"Modo actual: {mode}")

        print(f"Créditos ElevenLabs agotados: {is_exc}")

        print("=" * 60)

