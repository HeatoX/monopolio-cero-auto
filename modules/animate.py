"""Módulo de Animación Cinemática Híbrida.
1. Animación local por CPU (FFmpeg zoompan / Ken Burns): Gratuita, rápida, movimiento cinemático orgánico.
2. Integración con Runway API (Gen-4 Turbo) para los planos HÉROE (máximo 6 planos por video largo).
"""

import os
import subprocess
import requests
import time
from pathlib import Path
from dotenv import load_dotenv
from modules.asset_tracker import tracker

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / "config" / ".env")

FFMPEG_BIN = r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin"
if os.path.exists(FFMPEG_BIN) and FFMPEG_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ["PATH"]


def animate_image_local_ffmpeg(image_path: Path, output_mp4: Path, duration_sec: float = 5.0, motion_type: str = "push_in") -> Path:
    """Genera un clip de video 1080p a 24 fps con movimiento de cámara cinematográfico (Ken Burns Pro) usando FFmpeg local."""
    import random
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    frames = int(duration_sec * 24)

    # Ken Burns PRO: 6 tipos de movimiento con variedad visual
    # Cada tipo usa zoom controlado con easing suave
    motion_presets = {
        "push_in": f"scale=3840:-1,zoompan=z='min(zoom+0.0004,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps=24",
        "pull_out": f"scale=3840:-1,zoompan=z='if(lte(zoom,1.0),1.08,max(1.001,zoom-0.0004))':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps=24",
        "pan_left": f"scale=3840:-1,zoompan=z='1.06':x='if(lte(on,1),(iw-iw/zoom)*0.8,max(0,x-0.5))':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps=24",
        "pan_right": f"scale=3840:-1,zoompan=z='1.06':x='if(lte(on,1),(iw-iw/zoom)*0.2,min(iw-iw/zoom,x+0.5))':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps=24",
        "drift_up": f"scale=3840:-1,zoompan=z='min(zoom+0.0003,1.07)':x='iw/2-(iw/zoom/2)':y='if(lte(on,1),(ih-ih/zoom)*0.65,max(0,y-0.35))':d={frames}:s=1920x1080:fps=24",
        "drift_down": f"scale=3840:-1,zoompan=z='min(zoom+0.0003,1.07)':x='iw/2-(iw/zoom/2)':y='if(lte(on,1),(ih-ih/zoom)*0.35,min(ih-ih/zoom,y+0.35))':d={frames}:s=1920x1080:fps=24",
    }

    # Si el motion_type no está en presets, elegir uno aleatorio para variedad
    if motion_type not in motion_presets:
        motion_type = random.choice(list(motion_presets.keys()))
    vf = motion_presets[motion_type]

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1",
        "-i", str(image_path),
        "-vf", vf,
        "-t", str(duration_sec),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "faster",
        str(output_mp4)
    ]

    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        # Fallback: crop-fill (NO barras negras)
        simple_cmd = [
            "ffmpeg", "-y", "-loop", "1", "-i", str(image_path),
            "-t", str(duration_sec), "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080",
            str(output_mp4)
        ]
        res2 = subprocess.run(simple_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if res2.returncode != 0:
            print(f"[animate] WARN fallback: {res2.stderr[:200]}")

    return output_mp4


def animate_scene_veo(image_path: Path, prompt_text: str, output_path: Path, duration_sec: float = 5.0, log_callback=None) -> Path:
    """Genera un clip de video con Google Veo 3.1 (GRATIS).
    Alternativa cinematográfica al Ken Burns estático.
    Fallback: Ken Burns si Veo falla.
    """
    from modules.gemini_pool import get_active_gemini_key
    api_key = get_active_gemini_key()
    if not api_key:
        return None
    
    try:
        import base64
        import requests
        
        if log_callback:
            log_callback(f"🎬 Veo 3.1: intentando clip cinematográfico con Google...")
            
        url = f"https://generativelanguage.googleapis.com/v1beta/models/veo-3.1-generate-preview:predictLongRunning?key={api_key}"
        
        ext = image_path.suffix.lower()
        mime = "image/jpeg" if ext in (".jpg", ".jpeg") else "image/png"
        with open(image_path, "rb") as f:
            b64_data = base64.b64encode(f.read()).decode("utf-8")
        
        # Google Veo 3.1 solo admite duración exacta de 4, 6 u 8 segundos
        valid_durations = [4, 6, 8]
        target_dur = min(valid_durations, key=lambda x: abs(x - (duration_sec or 5.0)))

        payload = {
            "instances": [{
                "prompt": f"Cinematic documentary shot: {prompt_text}. Slow dramatic camera movement, atmospheric lighting, film grain.",
                "image": {
                    "mimeType": mime,
                    "bytesBase64Encoded": b64_data
                }
            }],
            "parameters": {
                "aspectRatio": "16:9",
                "resolution": "720p",
                "sampleCount": 1,
                "durationSeconds": target_dur,
                "personGeneration": "allow_adult"
            }
        }
        
        resp = requests.post(url, json=payload, timeout=30)
        if resp.status_code != 200:
            if resp.status_code == 429:
                print(f"[animate] Google Veo: sin cuota (requiere cuenta con facturación en Google AI Studio). Saltando...")
            else:
                print(f"[animate] Google Veo error {resp.status_code}: {resp.text[:150]}")
            return None
        
        operation = resp.json()
        op_name = operation.get("name", "")
        
        for attempt in range(60):
            time.sleep(5)
            status_url = f"https://generativelanguage.googleapis.com/v1beta/{op_name}?key={api_key}"
            status_resp = requests.get(status_url, timeout=15)
            status_data = status_resp.json()
            
            if status_data.get("done"):
                predictions = status_data.get("response", {}).get("predictions", [])
                if predictions:
                    video_uri = predictions[0].get("videoUri") or predictions[0].get("video", {}).get("uri", "")
                    if video_uri:
                        vid_resp = requests.get(video_uri, timeout=60)
                        output_path.parent.mkdir(parents=True, exist_ok=True)
                        
                        temp = output_path.with_suffix(".veo_raw.mp4")
                        with open(temp, "wb") as f:
                            f.write(vid_resp.content)
                        
                        cmd = [
                            "ffmpeg", "-y", "-i", str(temp),
                            "-c:v", "libx264", "-preset", "faster",
                            "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2",
                            "-r", "24", "-pix_fmt", "yuv420p", "-an",
                            str(output_path)
                        ]
                        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                        temp.unlink(missing_ok=True)
                        
                        print(f"[animate] Veo 3.1: clip OK")
                        return output_path
                break
        
        print(f"[animate] Veo 3.1: timeout or no video")
    except Exception as e:
        print(f"[animate] Veo 3.1 error: {str(e)[:150]}")
    
    return None

def _upload_image_as_data_uri(image_path: Path) -> str:
    """Convierte una imagen local a Data URI base64 para la API de Runway."""
    import base64
    ext = image_path.suffix.lower()
    mime = "image/jpeg" if ext in (".jpg", ".jpeg") else "image/png"
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    return f"data:{mime};base64,{b64}"


def _extend_clip_to_duration(short_clip: Path, target_duration: float, output_mp4: Path) -> Path:
    """Adapta un clip cinematográfico (ej: 5s de Runway) a la duración deseada sin reiniciar en bucle."""
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    
    clip_d = _clip_duration(short_clip)
    if clip_d <= 0:
        clip_d = 5.0
        
    if target_duration <= clip_d + 0.5:
        import shutil
        shutil.copy2(short_clip, output_mp4)
        return output_mp4
    
    # Ralentización suave cinematográfica o sostén del último frame (CERO bucle)
    k = min(1.30, target_duration / clip_d)
    slowed = clip_d * k
    pad = max(0.0, target_duration - slowed)
    vf = f"setpts={k:.4f}*PTS,tpad=stop_mode=clone:stop_duration={pad:.3f}"
    
    cmd = [
        "ffmpeg", "-y",
        "-i", str(short_clip),
        "-t", str(target_duration),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
        "-an", str(output_mp4)
    ]
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        import shutil
        shutil.copy2(short_clip, output_mp4)
    
    return output_mp4


def animate_scene_hero_runway(image_path: Path, output_mp4: Path, prompt_text: str = "",
                               duration_sec: float = 5.0, log_callback=None) -> bool:
    """Genera video cinematográfico real mediante Runway Gen-4 Turbo (image-to-video)."""
    # Runway desactivado por decisión del usuario (sin créditos). Reactivar con USE_RUNWAY=1 en config/.env
    if os.getenv("USE_RUNWAY", "0").strip() != "1":
        return False
    api_key = os.getenv("RUNWAY_API_KEY")
    if not api_key:
        return False

    try:
        from runwayml import RunwayML

        if log_callback:
            log_callback(f"🎬 [Runway Gen-4] Generando video cinematográfico para plano héroe...")

        client = RunwayML(api_key=api_key)
        prompt_image = _upload_image_as_data_uri(image_path)
        cinematic_prompt = prompt_text or "Slow cinematic camera movement, dramatic lighting"
        if "cinematic" not in cinematic_prompt.lower():
            cinematic_prompt = f"Cinematic documentary shot, slow dramatic camera movement. {cinematic_prompt}"

        task = client.image_to_video.create(
            model="gen4_turbo",
            prompt_image=prompt_image,
            prompt_text=cinematic_prompt,
            ratio="1280:720"
        )
        print(f"[animate] 🎬 Runway task creada: {task.id}")
        result = task.wait_for_task_output()

        if result.status == "SUCCEEDED" and result.output:
            video_url = result.output[0] if isinstance(result.output, list) else str(result.output)
            print(f"[animate] ✅ Runway Gen-4 completado: {video_url[:80]}...")

            output_mp4.parent.mkdir(parents=True, exist_ok=True)
            temp_runway = output_mp4.parent / f"runway_raw_{output_mp4.stem}.mp4"
            
            resp = requests.get(video_url, stream=True, timeout=60)
            if resp.status_code == 200:
                with open(temp_runway, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=8192):
                        f.write(chunk)
            else:
                print(f"[animate] ❌ Error descargando video Runway: HTTP {resp.status_code}")
                return False

            reencode_cmd = [
                "ffmpeg", "-y",
                "-i", str(temp_runway),
                "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2",
                "-r", "24",
                "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
                "-an",
                str(output_mp4) if duration_sec <= 6.0 else str(temp_runway.with_suffix(".1080p.mp4"))
            ]
            subprocess.run(reencode_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

            if duration_sec > 6.0:
                _extend_clip_to_duration(
                    temp_runway.with_suffix(".1080p.mp4"),
                    duration_sec,
                    output_mp4
                )

            for tmp in [temp_runway, temp_runway.with_suffix(".1080p.mp4")]:
                try:
                    tmp.unlink(missing_ok=True)
                except Exception:
                    pass

            if log_callback:
                log_callback(f"🎬 [Runway Gen-4] ✅ Plano héroe cinematográfico generado ({duration_sec:.1f}s)")
            return True

        else:
            print(f"[animate] ❌ Runway task falló: status={result.status}")
            if log_callback:
                log_callback(f"⚠️ [Runway] Tarea falló ({result.status}), usando animación local como fallback...")
            return False

    except ImportError:
        print("[animate] ⚠️ SDK 'runwayml' no instalado. Usando animación local.")
        return False
    except Exception as e:
        print(f"[animate] ❌ Error Runway: {str(e)[:200]}")
        if log_callback:
            log_callback(f"⚠️ [Runway] Error: {str(e)[:100]}. Usando animación local como fallback...")
        return False


def _clip_duration(p: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=noprint_wrappers=1:nokey=1", str(p)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def _fit_duration(src: Path, dst: Path, dur: float, start_offset: float = None) -> bool:
    """Ajusta un clip a `dur` segundos exactos: recorta o ralentiza cinematográficamente.
    CERO BUCLES REPETIDOS (prohibido -stream_loop que reinicia el video en círculos).
    """
    src_d = _clip_duration(src)
    if src_d <= 0:
        return False
    tmp = dst.with_suffix(".fit.mp4")
    base = ["-c:v", "libx264", "-preset", "faster", "-crf", "19", "-pix_fmt", "yuv420p", "-r", "24", "-an"]
    scale = "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,eq=contrast=1.06:saturation=0.92,noise=alls=2:allf=t"

    if src_d >= dur - 0.05:
        # El clip cubre o supera la duración: recortar evitando el primer instante inestable
        if start_offset is not None and start_offset + dur <= src_d:
            offset = max(0.0, start_offset)
        else:
            offset = min(1.0, max(0.0, (src_d - dur) * 0.20))
        cmd = ["ffmpeg", "-y", "-ss", f"{offset:.2f}", "-i", str(src), "-t", f"{dur:.3f}", "-vf", scale] + base + [str(tmp)]
    elif src_d * 1.45 >= dur:
        # Ralentización suave cinematográfica (hasta 1.45x) para sostener planos de 5.0s-6.5s sin congelar imagen
        k = dur / src_d
        cmd = ["ffmpeg", "-y", "-i", str(src), "-vf", f"setpts={k:.4f}*PTS,{scale}",
               "-t", f"{dur:.3f}"] + base + [str(tmp)]
    else:
        k = min(1.45, dur / src_d)
        slowed_d = src_d * k
        pad_d = max(0.0, dur - slowed_d)
        vf = f"setpts={k:.4f}*PTS,{scale},tpad=stop_mode=clone:stop_duration={pad_d:.3f}"
        cmd = ["ffmpeg", "-y", "-i", str(src), "-vf", vf, "-t", f"{dur:.3f}"] + base + [str(tmp)]

    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if tmp.exists() and tmp.stat().st_size > 1000:
        tmp.replace(dst)
        return True
    return False


def animate_all_scenes(scenes: list[dict],
                       image_paths: list[Path],
                       work_dir: Path,
                       video_id: str = "video_01",
                       voice_duration_sec: float = None,
                       log_callback=None,
                       voice_path: Path = None) -> list[Path]:
    """Genera clips cinematográficos con la mejor calidad disponible por escena:

    TIER 0: Clip de Runway subido manualmente por el usuario
    TIER 1: Runway Gen-4 Turbo (video real, escenas héroe)
    TIER 1.5: B-Roll real de stock (Pexels/Pixabay — establishing shots, transiciones)
    TIER 2: Parallax 2.5D (cinematic.py — separación IA de capas, cámara virtual)
    TIER 3: Ken Burns mejorado (último recurso)

    Duración de cada escena = proporcional a las palabras de su narración (timeline.py),
    y TODOS los clips se ajustan a esa duración exacta para no desincronizar la voz.
    """
    from brain.brain import log_credit_usage
    from modules.cinematic import render_shot, motion_from_text

    clips_dir = work_dir / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    clip_paths = []
    runway_used = 0
    broll_used = 0
    parallax_used = 0
    kenburns_used = 0
    runway_failed = 0
    MAX_RUNWAY_FAILURES = 3

    n = len(scenes)
    if voice_duration_sec and n > 0:
        duration_per_scene = voice_duration_sec / n
        duration_per_scene = max(3.5, min(45.0, duration_per_scene))
    else:
        duration_per_scene = 6.0

    # Línea de tiempo maestra (duración por escena según su narración)
    durations = [duration_per_scene] * n
    if voice_path and Path(voice_path).exists():
        try:
            from modules.timeline import build_timeline
            tl = build_timeline(scenes, Path(voice_path), work_dir)
            durations = tl["durations"]
            if log_callback:
                co = sum(durations[:tl["cold_open_scenes"]])
                log_callback(f"⏱️ Línea de tiempo: cold open de {co:.0f}s → TITLE CARD en {tl['title_at']:.1f}s → historia")
        except Exception as e:
            print(f"[animate] Timeline error (usando duración uniforme): {str(e)[:150]}")

    # Pre-fetch B-roll de stock footage para escenas de transición/establishing
    broll_map = {}  # {scene_id: broll_clip_path}
    try:
        from modules.stock_footage import fetch_broll_batch
        if log_callback:
            log_callback(f"📹 Buscando B-roll real en Pexels/Pixabay para escenas de transición...")
        broll_map = fetch_broll_batch(
            scenes, work_dir,
            duration_per_scene=20.0,
            max_broll=5,
            log_callback=log_callback
        )
    except Exception as e:
        print(f"[animate] B-roll fetch error (continuando sin stock footage): {str(e)[:150]}")

    for i, (sc, img_path) in enumerate(zip(scenes, image_paths)):
        clip_file = clips_dir / f"clip_{sc['id']:03d}.mp4"
        dur = durations[i] if i < len(durations) else duration_per_scene

        # Cache: si ya existe, reutilizar (ajustando su duración si cambió la línea de tiempo)
        if clip_file.exists() and clip_file.stat().st_size > 1000:
            if tracker.is_used(clip_file):
                print(f"[animate] 🔄 Clip {clip_file.name} ya usado, forzando regeneración.")
                import random
                motions = ["push_in", "pull_out", "pan_left", "pan_right"]
                current_motion = sc.get("camera_motion") or sc.get("camera_move") or "push_in"
                motions.remove(current_motion) if current_motion in motions else None
                sc["camera_motion"] = random.choice(motions)
            else:
                if abs(_clip_duration(clip_file) - dur) > 0.3:
                    _fit_duration(clip_file, clip_file, dur)
                tracker.register(clip_file, 'video')
                clip_paths.append(clip_file)
                continue

        # TIER 0: Clip de Runway subido manualmente
        runway_manual = clips_dir / f"runway_hero_{sc['id']:03d}.mp4"
        if runway_manual.exists() and runway_manual.stat().st_size > 5000:
            if _fit_duration(runway_manual, clip_file, dur):
                if log_callback:
                    log_callback(f"🎬 Escena {sc['id']}/{n}: Usando clip Runway subido manualmente ✅")
                clip_paths.append(clip_file)
                continue

        # TIER 0.5: Metraje Documental Real Auténtico del Enjambre (yt-dlp histórico)
        doc_clip = clips_dir / f"doc_archive_{sc['id']:03d}.mp4"
        if not doc_clip.exists() and sc.get("authentic_clip"):
            doc_clip = Path(sc["authentic_clip"])
        if doc_clip.exists() and doc_clip.stat().st_size > 10000:
            if _fit_duration(doc_clip, clip_file, dur):
                if log_callback:
                    log_callback(f"🏛️ Escena {sc['id']}/{n}: Usando metraje documental real de archivo ({dur:.1f}s) ✅")
                clip_paths.append(clip_file)
                continue

        is_hero = sc.get("is_hero_runway", False)
        motion_text = sc.get("camera_motion") or sc.get("camera_move") or "push_in"

        # TIER 1: Runway Gen-4 Turbo para escenas HÉROE
        if is_hero and runway_failed < MAX_RUNWAY_FAILURES:
            if log_callback:
                log_callback(f"🎬 Escena {sc['id']}/{n}: Runway Gen-4 Turbo [HÉROE] ({dur:.1f}s)...")
            success = animate_scene_hero_runway(
                img_path, clip_file,
                prompt_text=sc.get("visual_description", ""),
                duration_sec=dur, log_callback=log_callback
            )
            if success:
                runway_used += 1
                runway_failed = 0
                clip_paths.append(clip_file)
                continue
            else:
                runway_failed += 1
                print(f"[animate] Runway falló ({runway_failed}/{MAX_RUNWAY_FAILURES})")
                # Intentar Google Veo 3.1 si Runway no tiene créditos
                veo_clip = animate_scene_veo(img_path, sc.get("visual_description", ""), clip_file, duration_sec=dur, log_callback=log_callback)
                if veo_clip and veo_clip.exists() and veo_clip.stat().st_size > 5000:
                    clip_paths.append(clip_file)
                    continue

        # TIER 1.5: B-Roll real de stock footage (Pexels/Pixabay)
        scene_id = sc.get("id", i + 1)
        if scene_id in broll_map:
            broll_clip = broll_map[scene_id]
            if broll_clip and broll_clip.exists() and broll_clip.stat().st_size > 5000 \
                    and _fit_duration(broll_clip, clip_file, dur):
                broll_used += 1
                if log_callback and broll_used <= 3:
                    log_callback(f"📹 Escena {sc['id']}/{n}: B-roll REAL de stock footage ✅")
                clip_paths.append(clip_file)
                continue

        # TIER 2: Parallax 2.5D cinematográfico (motor local, GRATIS)
        motion = motion_from_text(motion_text)
        if log_callback and (i % 4 == 0 or i == n - 1):
            log_callback(f"🎥 Escena {sc['id']}/{n}: Parallax 2.5D [{motion}] ({dur:.1f}s)...")
        try:
            render_shot(
                img_path, clip_file,
                duration=dur, motion=motion,
                use_layers=False,
                cache_dir=work_dir / "_layers",
                dust=True,
                seed=sc.get("id", i)
            )
            if clip_file.exists() and clip_file.stat().st_size > 1000:
                parallax_used += 1
                clip_paths.append(clip_file)
                continue
        except Exception as e:
            print(f"[animate] Parallax error: {str(e)[:150]}")

        # TIER 3: Ken Burns FFmpeg (último recurso)
        animate_image_local_ffmpeg(img_path, clip_file, duration_sec=dur, motion_type=motion_text)
        kenburns_used += 1
        clip_paths.append(clip_file)

    # Registro de créditos y estadísticas
    if runway_used > 0:
        log_credit_usage(video_id, "runway", runway_used * 25, "credits", cost_usd_est=runway_used * 0.25)
    if log_callback:
        parts = []
        if runway_used:
            parts.append(f"🎬 Runway: {runway_used} héroes")
        if broll_used:
            parts.append(f"📹 B-roll real: {broll_used}")
        if parallax_used:
            parts.append(f"🎥 Parallax 2.5D: {parallax_used}")
        if kenburns_used:
            parts.append(f"📷 Ken Burns: {kenburns_used}")
        log_callback(f"✅ Animación: {' | '.join(parts)} = {len(clip_paths)} clips totales")

    return clip_paths



