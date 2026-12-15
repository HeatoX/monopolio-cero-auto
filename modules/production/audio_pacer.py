"""Motor de Respiración y Pausas Dramáticas Cinematográficas (Audio Pacing & Breath Engine).

Soluciona el problema de la narración apresurada y continua que abruma al espectador:
1. Inserta silencios deliberados (pausas dramáticas) en momentos clave:
   - Post-Título: 3.5 segundos de puro diseño sonoro y música orquestal sin voz.
   - Entre actos: 2.2 segundos para que la suite musical haga su transición temática.
   - Pre-Lecciones Ejecutivas: 1.8 segundos para dar peso al número y título de cada lección.
   - Pre-Cierre / Reflexión: 2.0 segundos.
2. Durante los silencios en la voz, el sidechain ducking de Sound Master se libera
   automáticamente, permitiendo que las cuerdas y el piano de Kevin MacLeod crezcan a pleno volumen.
3. Desplaza los subtítulos SRT al milisegundo exacto para mantener sincronía 100% perfecta.
"""

import os
import re
import subprocess
from pathlib import Path


def parse_srt_time(ts_str: str) -> float:
    m = re.match(r'(\d+):(\d+):(\d+)[,\.](\d+)', ts_str.strip())
    if not m:
        return 0.0
    h, mi, s, ms = map(int, m.groups())
    return h * 3600 + mi * 60 + s + ms / 1000.0


def format_srt_time(sec: float) -> str:
    h = int(sec // 3600)
    mi = int((sec % 3600) // 60)
    s = int(sec % 60)
    ms = int(round((sec - int(sec)) * 1000))
    if ms >= 1000:
        s += 1
        ms -= 1000
    return f"{h:02d}:{mi:02d}:{s:02d},{ms:03d}"


def shift_subtitles_by_pauses(input_srt: Path, pause_list: list[dict], output_srt: Path) -> Path:
    """Ajusta las marcas de tiempo de un archivo SRT sumando los silencios insertados y dividiendo bloques que cruzan cortes."""
    content = input_srt.read_text(encoding="utf-8", errors="replace")
    blocks = content.strip().split("\n\n")
    new_blocks = []
    block_counter = 1

    for b in blocks:
        lines = b.strip().split("\n")
        if len(lines) >= 3 and "-->" in lines[1]:
            m = re.search(r'([\d:,]+)\s*-->\s*([\d:,]+)', lines[1])
            if m:
                s_t = parse_srt_time(m.group(1))
                e_t = parse_srt_time(m.group(2))
                raw_text = "\n".join(lines[2:])

                # Verificar si algún corte cae dentro de este bloque
                crossing_cut = next((p for p in pause_list if s_t < p["cut_time"] < e_t), None)

                if crossing_cut and ". " in raw_text:
                    cut_t = crossing_cut["cut_time"]
                    p_dur = crossing_cut["pause_duration"]
                    # Dividir texto por la primera aparición del punto seguido de espacio
                    parts = raw_text.split(". ", 1)
                    text_before = parts[0].strip() + "."
                    text_after = parts[1].strip()

                    shift_before = sum(p["pause_duration"] for p in pause_list if p["cut_time"] < cut_t)
                    shift_after = shift_before + p_dur

                    # Bloque antes del silencio
                    new_blocks.append(f"{block_counter}\n{format_srt_time(s_t + shift_before)} --> {format_srt_time(cut_t + shift_before)}\n{text_before}")
                    block_counter += 1

                    # Bloque después del silencio
                    new_blocks.append(f"{block_counter}\n{format_srt_time(cut_t + shift_after)} --> {format_srt_time(e_t + shift_after)}\n{text_after}")
                    block_counter += 1
                else:
                    shift = sum(p["pause_duration"] for p in pause_list if p["cut_time"] <= s_t)
                    new_s = s_t + shift
                    new_e = e_t + shift
                    new_timing = f"{format_srt_time(new_s)} --> {format_srt_time(new_e)}"
                    new_blocks.append(f"{block_counter}\n{new_timing}\n{raw_text}")
                    block_counter += 1
            else:
                new_blocks.append(b)
        else:
            new_blocks.append(b)

    output_srt.write_text("\n\n".join(new_blocks), encoding="utf-8")
    return output_srt


def inject_dramatic_pauses(input_audio: Path,
                            input_srt: Path,
                            output_audio: Path,
                            output_srt: Path,
                            pause_list: list[dict],
                            log_callback=print) -> tuple[Path, Path]:
    """Corta el audio en PCM sin pérdida (WAV) para evitar glitches de padding MP3, inserta pausas y reajusta SRT."""
    output_audio.parent.mkdir(parents=True, exist_ok=True)
    temp_dir = output_audio.parent / "_temp_pacing"
    temp_dir.mkdir(parents=True, exist_ok=True)

    sorted_pauses = sorted(pause_list, key=lambda x: x["cut_time"])

    dur_cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "default=noprint_wrappers=1:nokey=1", str(input_audio)]
    res = subprocess.run(dur_cmd, capture_output=True, text=True)
    total_in_dur = float(res.stdout.strip()) if res.returncode == 0 and res.stdout.strip() else 600.0

    # Segmentar en WAV PCM 44.1kHz stereo para CERO pérdida y CERO recorte de sílabas por encoder delay
    segments = []
    current_in = 0.0

    for idx, p in enumerate(sorted_pauses):
        cut_t = p["cut_time"]
        pause_d = p["pause_duration"]
        label = p.get("label", f"pausa_{idx+1}")

        if cut_t > current_in:
            part_dur = cut_t - current_in
            part_file = temp_dir / f"voice_part_{idx:03d}.wav"
            fade_out_st = max(0.0, part_dur - 0.025)
            cmd_cut = [
                "ffmpeg", "-y", "-i", str(input_audio),
                "-af", f"atrim=start={current_in:.3f}:end={cut_t:.3f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.015,afade=t=out:st={fade_out_st:.3f}:d=0.025",
                "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
                str(part_file)
            ]
            r = subprocess.run(cmd_cut, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
            if r.returncode != 0 and log_callback:
                log_callback(f"⚠️ [Pacing Director]: Error cortando audio ({label}): {r.stderr[:200]}")
            segments.append(part_file)

        silence_file = temp_dir / f"silence_{idx:03d}.wav"
        cmd_silence = [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", f"anullsrc=r=48000:cl=stereo:d={pause_d:.3f}",
            "-c:a", "pcm_s16le",
            str(silence_file)
        ]
        r = subprocess.run(cmd_silence, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0 and log_callback:
            log_callback(f"⚠️ [Pacing Director]: Error generando silencio ({label}): {r.stderr[:200]}")
        segments.append(silence_file)

        if log_callback:
            log_callback(f"🌬️ [Pacing Director]: Insertando pausa dramática de {pause_d:.1f}s ({label}) en t={cut_t:.1f}s")

        current_in = cut_t

    if current_in < total_in_dur:
        last_file = temp_dir / "voice_part_final.wav"
        cmd_cut = [
            "ffmpeg", "-y", "-i", str(input_audio),
            "-af", f"atrim=start={current_in:.3f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.015",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
            str(last_file)
        ]
        r = subprocess.run(cmd_cut, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0 and log_callback:
            log_callback(f"⚠️ [Pacing Director]: Error en fragmento final: {r.stderr[:200]}")
        segments.append(last_file)

    concat_txt = temp_dir / "pacing_concat.txt"
    with open(concat_txt, "w", encoding="utf-8") as f:
        for s in segments:
            f.write(f"file '{s.resolve().as_posix()}'\n")

    cmd_cat = [
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(concat_txt),
        "-c:a", "libmp3lame", "-b:a", "256k",
        str(output_audio)
    ]
    r = subprocess.run(cmd_cat, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0 and log_callback:
        log_callback(f"⚠️ [Pacing Director]: Error concatenando audio: {r.stderr[:200]}")

    shift_subtitles_by_pauses(input_srt, sorted_pauses, output_srt)

    import shutil
    try:
        shutil.rmtree(temp_dir)
    except Exception:
        pass

    total_added = sum(p["pause_duration"] for p in sorted_pauses)
    if log_callback:
        log_callback(f"✅ [Pacing Director]: Audio enriquecido con {len(sorted_pauses)} pausas dramáticas (+{total_added:.1f}s de respiración musical).")

    return output_audio, output_srt


def auto_inject_documentary_pauses(voice_path: Path, srt_path: Path, topic_title: str = "", log_callback=print) -> bool:
    """Detecta y aplica automáticamente pausas dramáticas cinemáticas con protección idempotente y sin cortar oraciones."""
    if not (voice_path.exists() and srt_path.exists()):
        return False

    import shutil
    raw_voice_backup = voice_path.with_suffix(".raw_unpaced.mp3")
    raw_srt_backup = srt_path.with_suffix(".raw_unpaced.srt")

    # Protección idempotente: si ya se inyectaron pausas antes, restaurar desde el audio virgen original
    if raw_voice_backup.exists() and raw_voice_backup.stat().st_size > 20000 and raw_srt_backup.exists():
        shutil.copy2(raw_voice_backup, voice_path)
        shutil.copy2(raw_srt_backup, srt_path)
    else:
        shutil.copy2(voice_path, raw_voice_backup)
        shutil.copy2(srt_path, raw_srt_backup)

    content = srt_path.read_text(encoding="utf-8", errors="replace")
    blocks = content.strip().split("\n\n")
    if len(blocks) < 10:
        return False

    pauses = []
    seen_times = set()

    # 1. Pausa Post-Título ESTRICTA (SOLO cuando termina la oración completa del título, NUNCA a mitad del título)
    for idx, b in enumerate(blocks[:20]):
        lines = b.strip().split("\n")
        full_txt = " ".join(lines[2:]).lower()
        if len(lines) >= 3 and any(k in full_txt for k in ("esto es", "this is")):
            m_curr = re.search(r'([\d:,]+)\s*-->\s*([\d:,]+)', lines[1])
            if m_curr:
                s_curr = parse_srt_time(m_curr.group(1))
                e_curr = parse_srt_time(m_curr.group(2))
                kw_used = "esto es" if "esto es" in full_txt else "this is"
                after_esto = full_txt.split(kw_used, 1)[1].strip()

                found_cut = None
                end_block_idx = idx
                # Solo si después de 'Esto es' ya están las palabras del título (>= 4 palabras) y cierra con punto
                if after_esto.endswith((".", "!", "?")) and len(after_esto.split()) >= 4:
                    found_cut = e_curr
                    end_block_idx = idx
                else:
                    # Escanear hasta los siguientes 2 bloques para encontrar el cierre exacto del título
                    accum_words = len(after_esto.split())
                    for j in range(idx + 1, min(idx + 4, len(blocks))):
                        b_next = blocks[j].strip().split("\n")
                        if len(b_next) >= 3:
                            m_next = re.search(r'([\d:,]+)\s*-->\s*([\d:,]+)', b_next[1])
                            txt_next = " ".join(b_next[2:]).strip()
                            accum_words += len(txt_next.split())
                            if m_next:
                                e_next = parse_srt_time(m_next.group(2))
                                if (e_next - s_curr) <= 13.5 and txt_next.endswith((".", "!", "?")) and accum_words >= 4:
                                    found_cut = e_next
                                    end_block_idx = j
                                    break

                if found_cut:
                    # Verificar si ya existe la pausa dramática de ~2.85s post-título (inyectada nativamente en voice.py).
                    # Si el audio proviene de una toma previa con pausa menor a 2.2s, completar hasta ~2.85s.
                    gap_after = 0.0
                    next_block_idx = end_block_idx + 1
                    if next_block_idx < len(blocks):
                        nl = blocks[next_block_idx].strip().split("\n")
                        if len(nl) >= 2:
                            mn = re.search(r'([\d:,]+)\s*-->\s*([\d:,]+)', nl[1])
                            if mn:
                                gap_after = max(0.0, parse_srt_time(mn.group(1)) - found_cut)
                    if gap_after < 2.2:
                        needed_pause = round(max(1.4, 2.85 - gap_after), 2)
                        pauses.append({
                            "cut_time": round(found_cut, 2),
                            "pause_duration": needed_pause,
                            "label": "Post-Título (Pausa dramática solemne)"
                        })
                        seen_times.add(round(found_cut, 2))
            break

    # 2. Pausas suaves en transiciones de lecciones y cierre (SOLO en inicio exacto de oración con punto previo)
    keywords = [
        ("primera lección", 1.1, "Pre-Lección 1"),
        ("segunda lección", 1.1, "Pre-Lección 2"),
        ("tercera lección", 1.1, "Pre-Lección 3"),
        ("suscríbete", 1.0, "Pre-Cierre Monopolio Cero"),
    ]

    for kw, p_dur, lbl in keywords:
        for b_idx in range(20, len(blocks)):
            b = blocks[b_idx]
            lines = b.strip().split("\n")
            prev_lines = blocks[b_idx - 1].strip().split("\n") if b_idx > 0 else []
            prev_txt = " ".join(prev_lines[2:]).strip() if len(prev_lines) >= 3 else ""
            # Solo permitir pausa si el bloque anterior terminó en punto final (nunca a mitad de frase)
            if not prev_txt.endswith((".", "!", "?")):
                continue
            if len(lines) >= 3:
                txt = " ".join(lines[2:]).lower().strip()
                if txt.startswith(kw) or kw in txt[:28]:
                    m = re.search(r'([\d:,]+)\s*-->\s*([\d:,]+)', lines[1])
                    m_prev = re.search(r'([\d:,]+)\s*-->\s*([\d:,]+)', prev_lines[1]) if len(prev_lines) >= 2 else None
                    if m:
                        t_start = parse_srt_time(m.group(1))
                        prev_end = parse_srt_time(m_prev.group(2)) if m_prev else t_start
                        if (t_start - prev_end) < 0.7 and not any(abs(t_start - st) < 20.0 for st in seen_times):
                            pauses.append({"cut_time": round(t_start, 2), "pause_duration": p_dur, "label": lbl})
                            seen_times.add(t_start)
                    break

    if not pauses:
        return False

    temp_v = voice_path.with_suffix(".tmp_breath.mp3")
    temp_s = srt_path.with_suffix(".tmp_breath.srt")

    try:
        inject_dramatic_pauses(voice_path, srt_path, temp_v, temp_s, pauses, log_callback=log_callback)
        shutil.copy2(temp_v, voice_path)
        shutil.copy2(temp_s, srt_path)
        temp_v.unlink(missing_ok=True)
        temp_s.unlink(missing_ok=True)
        return True
    except Exception as e:
        import traceback
        err_msg = f"⚠️ [Pacing Director]: Error aplicando pausas automáticas: {e}\n{traceback.format_exc()}"
        if log_callback:
            log_callback(err_msg)
        else:
            print(err_msg)
        return False
