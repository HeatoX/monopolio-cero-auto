"""Módulo de Citas de Archivo / Audio Soundbites con Filtro de Radio/TV — MONOPOLIO CERO.

Genera fragmentos de voz estilo transmisión de noticias de archivo / audiencia judicial
con una voz secundaria procesada por DSP (bandpass 380Hz-3100Hz + compresión broadcast
+ ambiente de sala de prensa) para romper la monotonía auditiva en momentos de prensa o expediente.
"""
import asyncio
import subprocess
import urllib.parse
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
SFX_DIR = ROOT / "assets" / "sfx"


def apply_broadcast_radio_filter(raw_audio_path: Path, output_path: Path) -> Path:
    """Aplica el filtro DSP de archivo de TV / Radio / Sala Judicial con FFmpeg."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    af_chain = (
        "highpass=f=380,"
        "lowpass=f=3100,"
        "equalizer=f=1450:t=q:w=1.2:g=4.5,"
        "acompressor=threshold=-18dB:ratio=4:attack=8:release=120,"
        "aecho=0.8:0.85:16:0.14,"
        "afade=t=in:st=0:d=0.06,"
        "volume=1.15"
    )
    cmd = [
        "ffmpeg", "-y",
        "-i", str(raw_audio_path),
        "-af", af_chain,
        "-c:a", "libmp3lame", "-b:a", "192k",
        str(output_path),
    ]
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=30)
    if res.returncode != 0 or not output_path.exists() or output_path.stat().st_size < 500:
        if raw_audio_path.exists() and raw_audio_path != output_path:
            import shutil
            shutil.copy2(raw_audio_path, output_path)
    return output_path


def _synth_google_broadcast_tts(text: str, out_path: Path, lang: str = "es") -> bool:
    """Fallback rápido HTTP para síntesis de boletín de prensa sin dependencia de WebSockets."""
    try:
        tl = "es-US" if lang.lower().startswith("es") else "en-GB"
        q = urllib.parse.quote(text[:180])
        url = f"https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl={tl}&q={q}"
        r = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
            timeout=10,
        )
        if r.status_code == 200 and len(r.content) > 800:
            out_path.write_bytes(r.content)
            return True
    except Exception as e:
        print(f"[soundbites] WARN Google TTS fallback: {e}")
    return False


def generate_archive_soundbite(
    quote_text: str,
    output_path: Path,
    lang: str = "es",
) -> Path:
    """Genera un clip de audio de 1.8s a 3.2s con voz de reportero de archivo + filtro de TV/Radio."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    clean_quote = (quote_text or "").strip().strip('"').strip("«»")
    if not clean_quote:
        clean_quote = "Alerta regulatoria confirmada." if lang == "es" else "Regulatory alert confirmed."

    # Limitar a máximo 8 palabras para que sea un soundbite punzante (~2.0 segundos)
    words = clean_quote.split()
    if len(words) > 8:
        clean_quote = " ".join(words[:8])

    raw_tmp = output_path.with_suffix(".raw_reporter.mp3")
    reporter_voice = "es-MX-JorgeNeural" if lang.lower() == "es" else "en-GB-RyanNeural"

    # Nivel 1: Edge-TTS
    try:
        import edge_tts

        async def _synth():
            comm = edge_tts.Communicate(clean_quote, reporter_voice, rate="+12%", pitch="-4Hz")
            await comm.save(str(raw_tmp))

        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
                    ex.submit(lambda: asyncio.run(_synth())).result(timeout=12)
            else:
                loop.run_until_complete(_synth())
        except RuntimeError:
            asyncio.run(_synth())
    except Exception:
        pass

    # Nivel 2: Google Broadcast TTS (HTTP directo, cero fallos de WebSocket)
    if not raw_tmp.exists() or raw_tmp.stat().st_size < 500:
        _synth_google_broadcast_tts(clean_quote, raw_tmp, lang=lang)

    # Nivel 3: ElevenLabs Flash con voz secundaria
    if not raw_tmp.exists() or raw_tmp.stat().st_size < 500:
        try:
            from modules.voice import generate_voice_elevenlabs
            generate_voice_elevenlabs(
                clean_quote,
                raw_tmp,
                voice_id="ymzRMT3KhmGqv6KLkAFb",
                model_id="eleven_flash_v2_5",
            )
        except Exception as e:
            print(f"[soundbites] WARN ElevenLabs fallback: {e}")

    if not raw_tmp.exists() or raw_tmp.stat().st_size < 500:
        return None

    apply_broadcast_radio_filter(raw_tmp, output_path)
    raw_tmp.unlink(missing_ok=True)
    return output_path if output_path.exists() else None


def prepare_short_press_soundbite(
    shots: list[dict],
    work_dir: Path,
    topic_title: str = "",
    lang: str = "es",
) -> dict | None:
    """Busca el primer plano de prensa o expediente en el Short y genera un micro-soundbite
    de archivo radial/TV ('FLASH DE ARCHIVO') sutilmente sincronizado al inicio de ese plano."""
    curr_t = 0.0
    for idx, sh in enumerate(shots):
        dur_sh = float(sh.get("duration", 3.0) or 3.0)
        sh_type = sh.get("type", "")
        if idx >= 1 and sh_type in ("press_vertical", "dossier_vertical"):
            headline = (
                sh.get("headline")
                or sh.get("title")
                or sh.get("text")
                or ("Expediente clasificado" if lang == "es" else "Classified dossier")
            )
            prefix = "Archivo oficial:" if lang == "es" else "Official record:"
            short_words = str(headline).split()[:3]
            cue_text = f"{prefix} {' '.join(short_words)}"
            sb_path = work_dir / f"archive_soundbite_{lang}.mp3"
            generated = generate_archive_soundbite(cue_text, sb_path, lang=lang)
            if generated and generated.exists():
                return {
                    "path": generated,
                    "start_ms": int((curr_t + 0.08) * 1000),
                    "volume": 0.24,
                    "shot_index": idx,
                    "text": cue_text,
                }
        curr_t += dur_sh
    return None
