"""Línea de tiempo maestra del documental.

Resuelve la sincronización entre voz, clips, title card, foley, text overlays y subtítulos:

1. Duración de cada escena PROPORCIONAL a las palabras de su narración (`narration_cue`),
   en lugar de dividir la voz en partes iguales. Así el cold open (frases cortas) dura poco
   y las escenas largas de la historia duran más.
2. Detecta una PAUSA REAL en la voz cerca del final del cold open (ffmpeg silencedetect)
   para insertar el title card sin cortar una palabra.
3. Inserta silencio en la voz en ese punto (para que el title card no desincronice nada).
4. Desplaza los subtítulos SRT que caen después del title card.

El resultado se guarda en work_dir/timeline.json y lo leen animate.py y assemble.py.
"""

import json
import os
import re
import subprocess
from pathlib import Path

FFMPEG_BIN = r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]

COLD_OPEN_SCENES = 4
TITLE_CARD_SEC = 4.0
MIN_SCENE_SEC = 3.0


def audio_duration(path: Path) -> float:
    res = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
                         capture_output=True, text=True)
    try:
        return float(res.stdout.strip())
    except Exception:
        return 0.0


def _scene_words(sc: dict) -> int:
    txt = sc.get("narration_cue") or sc.get("narration") or sc.get("narration_es") or ""
    return max(1, len(str(txt).split()))


def proportional_durations(scenes: list[dict], total: float) -> list[float]:
    """Reparte `total` segundos entre escenas según palabras de narración (mínimo 3s)."""
    if not scenes:
        return []
    words = [_scene_words(sc) for sc in scenes]
    s = sum(words)
    durs = [max(MIN_SCENE_SEC, total * w / s) for w in words]
    k = total / sum(durs)  # re-normalizar tras aplicar el mínimo
    return [d * k for d in durs]


def detect_silences(audio: Path, noise_db: int = -35, min_len: float = 0.25) -> list[tuple[float, float]]:
    res = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(audio),
                          "-af", f"silencedetect=noise={noise_db}dB:d={min_len}", "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf-8", errors="ignore")
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", res.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", res.stderr)]
    return list(zip(starts, ends))


def find_pause_near(audio: Path, target: float, window: float = 8.0) -> float:
    """Devuelve el punto medio de la pausa más cercana a `target` (o `target` si no hay)."""
    best, best_d = target, window
    for s, e in detect_silences(audio):
        mid = (s + e) / 2
        d = abs(mid - target)
        if d < best_d:
            best, best_d = mid, d
    return best


def insert_silence(audio: Path, at: float, gap: float, out: Path) -> Path:
    """Inserta `gap` segundos de silencio en `audio` en el instante `at`."""
    fc = (
        f"[0:a]atrim=0:{at:.3f},asetpts=PTS-STARTPTS[a1];"
        f"[0:a]atrim=start={at:.3f},asetpts=PTS-STARTPTS[a2];"
        f"anullsrc=r=44100:cl=stereo,atrim=0:{gap:.3f}[sil];"
        f"[a1]aformat=sample_rates=44100:channel_layouts=stereo[a1f];"
        f"[a2]aformat=sample_rates=44100:channel_layouts=stereo[a2f];"
        f"[a1f][sil][a2f]concat=n=3:v=0:a=1[out]"
    )
    subprocess.run(["ffmpeg", "-y", "-i", str(audio), "-filter_complex", fc, "-map", "[out]",
                    "-c:a", "libmp3lame", "-b:a", "256k", str(out)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return out if out.exists() and out.stat().st_size > 1000 else audio


def _ts_to_sec(ts: str) -> float:
    h, m, rest = ts.split(":")
    s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000


def _sec_to_ts(t: float) -> str:
    t = max(0.0, t)
    h = int(t // 3600); m = int((t % 3600) // 60); s = int(t % 60); ms = int(round((t - int(t)) * 1000))
    if ms == 1000:
        s += 1; ms = 0
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def shift_srt(srt_in: Path, at: float, gap: float, srt_out: Path) -> Path:
    """Desplaza +gap los subtítulos que empiezan después de `at`."""
    if not srt_in or not srt_in.exists():
        return srt_in
    pat = re.compile(r"(\d{2}:\d{2}:\d{2},\d{3}) --> (\d{2}:\d{2}:\d{2},\d{3})")

    def repl(m):
        a, b = _ts_to_sec(m.group(1)), _ts_to_sec(m.group(2))
        if a >= at:
            a += gap; b += gap
        return f"{_sec_to_ts(a)} --> {_sec_to_ts(b)}"

    srt_out.write_text(pat.sub(repl, srt_in.read_text(encoding="utf-8")), encoding="utf-8")
    return srt_out


def build_timeline(scenes: list[dict], voice_path: Path, work_dir: Path) -> dict:
    """Calcula la línea de tiempo maestra a partir de la voz principal (ES) y la guarda."""
    total = audio_duration(voice_path)
    durs = proportional_durations(scenes, total)
    n_cold = min(COLD_OPEN_SCENES, max(0, len(scenes) - 1))

    title_at = None
    if n_cold > 0:
        est = sum(durs[:n_cold])
        title_at = find_pause_near(voice_path, est)
        # Re-escalar para que el cold open termine EXACTAMENTE en la pausa
        k1 = title_at / max(0.1, sum(durs[:n_cold]))
        k2 = (total - title_at) / max(0.1, sum(durs[n_cold:]))
        durs = [d * k1 for d in durs[:n_cold]] + [d * k2 for d in durs[n_cold:]]

    tl = {
        "voice_total": total,
        "durations": durs,
        "cold_open_scenes": n_cold,
        "title_at": title_at,
        "title_sec": TITLE_CARD_SEC if title_at is not None else 0.0,
    }
    (work_dir / "timeline.json").write_text(json.dumps(tl, indent=2), encoding="utf-8")
    return tl


def load_timeline(work_dir: Path) -> dict | None:
    f = work_dir / "timeline.json"
    if f.exists():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            return None
    return None


def scene_starts(tl: dict) -> list[float]:
    """Instantes de inicio de cada escena en el VIDEO FINAL (incluye el hueco del title card)."""
    starts, t = [], 0.0
    for i, d in enumerate(tl["durations"]):
        if tl.get("title_at") is not None and i == tl["cold_open_scenes"]:
            t += tl["title_sec"]
        starts.append(t)
        t += d
    return starts
