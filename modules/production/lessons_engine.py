"""Motor de Desenlace, Lecciones y Clímax Cinematográfico (Climax & Epilogue Engine).

Especializado en el desenlace de alto impacto del documental (Acto de Cierre / Epílogo):
- Montaje dinámico del clímax emocional sincronizado con la locución de las escenas finales.
- CERO PANTALLAS NEGRAS ESTÁTICAS: Todos los gráficos, lecciones y citas se renderizan sobre
  fondos cinematográficos reales en movimiento (bokeh, partículas de oro, viñeta profunda).
- Tarjetas Ejecutivas de Lecciones Estratégicas extraídas directamente del guion y contexto histórico.
- Cita Monumental de Reflexión (MagnatesMedia Quote Card) con la tesis moral del caso.
- Tarjeta de Pregunta Abierta (Open Loop) para comentarios en YouTube.
- Sello y Emblema 3D Dorado de Monopolio Cero con partículas de luz y llamada oficial a suscribirse.
- B-roll de archivo real y planos macro dramáticos durante todo el cierre.
"""

import os
import re
import math
import subprocess
import textwrap
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

from modules.cinematic import render_shot
from modules.graphics_pack import render_graphic, _base_canvas, _font
from modules.outro import generate_outro_clip
from modules.animate import _fit_duration

ROOT = Path(__file__).resolve().parents[2]
FONTS_DIR = ROOT / "assets" / "fonts"
LOGOS_DIR = ROOT / "assets" / "logos"
W, H = 1920, 1080
FPS = 24


def _extract_climax_data(narration: str, text_overlay: str, topic_title: str) -> dict:
    """Extrae citas, preguntas de debate y lecciones contextualizadas del cierre."""
    topic_clean = topic_title.split(":")[0].strip() if ":" in topic_title else topic_title.strip()
    sentences = [s.strip() for s in re.split(r'[.!?\n]+', narration) if len(s.strip().split()) >= 4]

    # 1. Cita Monumental de Reflexión Final
    quote_keywords = ["sistema", "justo", "hilos", "poder", "monopolio", "silencio", "precio", "imperio", "control", "verdad", "cuestionar", "observalo", "desmontalo"]
    best_quote = ""
    for s in sentences:
        if any(kw in s.lower() for kw in quote_keywords):
            best_quote = s
            break
    if not best_quote and sentences:
        best_quote = sentences[-1]
    if not best_quote:
        best_quote = f"Observa el sistema, desmóntalo y nunca dejes de cuestionar quién controla {topic_clean.upper()}."

    # Recortar longitud para formato cita
    q_words = best_quote.split()
    if len(q_words) > 16:
        best_quote = " ".join(q_words[:16]) + "..."

    # 2. Pregunta Abierta (Open Loop para comentarios)
    open_question = ""
    for s in sentences:
        if "?" in s or "¿" in s:
            open_question = s.replace("?", "").replace("¿", "").strip()
            break
    if not open_question:
        open_question = f"¿CREES QUE EL CONTROL DE {topic_clean.upper()} ES INEVITABLE O DEBE SER DESMANTELADO?"

    # 3. Lecciones estratégicas de negocio adaptadas
    lessons = []
    # Buscar si el guion ya incluye lecciones enumeradas
    found_lessons = re.findall(r'(?:lección|punto|regla|\d+[.):])\s*([^.!?\n]+)', narration, re.IGNORECASE)
    if len(found_lessons) >= 2:
        for idx, fl in enumerate(found_lessons[:3]):
            lessons.append((
                f"0{idx+1}",
                f"LECCIÓN {idx+1}: {fl.strip().upper()[:28]}",
                fl.strip()
            ))

    if len(lessons) < 3:
        # Lecciones estratégicas universales de monopolio adaptadas al caso
        lessons = [
            ("01", "EL FOSO DEFENSIVO", f"Construir barreras de entrada que ningún competidor o gobierno pueda derribar."),
            ("02", "EL MÁRGEN DEL SILENCIO", f"Controlar el punto ciego de la economía global donde nadie se atreve a mirar."),
            ("03", "LA DEPENDENCIA ABSOLUTA", f"Hacer que el mundo no pueda funcionar ni un solo día sin tu infraestructura.")
        ]

    # 4. Métrica o Cifra de Impacto Final
    stat_val = "100%"
    stat_sub = f"CONTROL TOTAL · {topic_clean.upper()}"
    if text_overlay and any(c.isdigit() for c in text_overlay):
        stat_val = text_overlay.upper()
    else:
        num_match = re.search(r'(\d+[\d,.]*\s*(?:millones|billones|mil|%|\$|años))', narration, re.IGNORECASE)
        if num_match:
            stat_val = num_match.group(1).upper()
            stat_sub = f"IMPACTO ACUMULADO · {topic_clean.upper()}"

    return {
        "quote": best_quote,
        "question": open_question,
        "lessons": lessons,
        "stat_val": stat_val,
        "stat_sub": stat_sub,
        "topic": topic_clean
    }


def render_climax_lesson_card(number_str: str, title: str, subtitle: str,
                              out_mp4: Path, duration: float = 3.5,
                              bg_image: Path | None = None) -> Path:
    """Renderiza una tarjeta ejecutiva sobre fondo cinematográfico desenfocado en movimiento."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    font_num = _font("BebasNeue.ttf", 130)
    font_badge = _font("Montserrat.ttf", 20)
    font_title = _font("Cinzel.ttf", 40)
    font_sub = _font("Montserrat.ttf", 26)

    # Cargar fondo
    im_bgr = None
    if bg_image and bg_image.exists():
        im_bgr = cv2.imread(str(bg_image))
        if im_bgr is not None:
            im_bgr = cv2.cvtColor(im_bgr, cv2.COLOR_BGR2RGB)

    # Partículas doradas
    np.random.seed(int(abs(hash(title)) % 1000))
    n_part = 32
    px = np.random.uniform(80, W - 80, n_part)
    py = np.random.uniform(150, H - 100, n_part)
    pspeed = np.random.uniform(20, 45, n_part)
    psize = np.random.randint(2, 5, n_part)
    palpha = np.random.uniform(80, 180, n_part)

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2)/(H/2))**2)
    vignette = np.clip(1.0 - r * 0.70, 0.0, 1.0)[..., None]

    try:
        for f in range(n_frames):
            t = f / float(FPS)
            p_in = min(1.0, 1 - (1 - min(1.0, t / 0.5))**3)
            alpha = min(1.0, t / 0.3)

            # Fondo cinematográfico con zoom suave y desenfoque elegante
            if im_bgr is not None:
                scale = 1.12 + 0.18 * (t / max(0.1, duration))
                h, w = im_bgr.shape[:2]
                cw, ch = max(64, int(w / scale)), max(64, int(h / scale))
                x0, y0 = int(max(0, w - cw) * (t / max(0.1, duration))), max(0, (h - ch) // 2)
                crop = im_bgr[y0:y0+ch, x0:x0+cw]
                bg_frame = cv2.resize(crop, (W, H), interpolation=cv2.INTER_LINEAR)
                bg_frame = cv2.GaussianBlur(bg_frame, (13, 13), 0).astype(np.float32) * 0.78
                bg_frame = np.clip(bg_frame * vignette + 16.0, 0, 255).astype(np.uint8)
            else:
                bg_frame = np.clip(np.ones((H, W, 3), dtype=np.float32) * 28.0 * vignette + 14.0, 0, 255).astype(np.uint8)

            img = Image.fromarray(bg_frame).convert("RGBA")
            draw = ImageDraw.Draw(img)

            # Partículas doradas en movimiento
            for i in range(n_part):
                y_cur = int((py[i] - pspeed[i] * t) % H)
                x_cur = int(px[i] + np.sin(t * 1.5 + i) * 12)
                part_a = int(palpha[i] * alpha)
                draw.ellipse([x_cur, y_cur, x_cur + psize[i], y_cur + psize[i]], fill=(212, 160, 23, part_a))

            # Panel flotante de cristal oscuro (Dark Frosted Glass)
            card_w, card_h = 1380, 420
            cx0 = (W - card_w) // 2
            cy0 = (H - card_h) // 2 + int(20 * (1 - p_in)) + int(18 * ((t / max(0.1, duration)) - 0.5))

            card_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            c_draw = ImageDraw.Draw(card_layer)

            # Relleno de cristal oscuro con borde áureo
            c_draw.rounded_rectangle([cx0, cy0, cx0 + card_w, cy0 + card_h], radius=24,
                                     fill=(14, 18, 26, int(225 * alpha)),
                                     outline=(212, 160, 23, int(215 * alpha)), width=2)

            # Número dorado en lateral izquierdo
            num_x = cx0 + 95
            c_draw.text((num_x, cy0 + 150), number_str, font=font_num, fill=(212, 160, 23, int(255 * alpha)), anchor="mm")

            # Separador vertical dorado
            div_x = cx0 + 195
            c_draw.line([(div_x, cy0 + 65), (div_x, cy0 + card_h - 65)], fill=(212, 160, 23, int(170 * alpha)), width=2)

            # Contenido a la derecha del separador
            text_x = div_x + 60
            # Badge superior
            c_draw.text((text_x, cy0 + 75), "CONCLUSIÓN ESTRATÉGICA · MONOPOLIO CERO", font=font_badge, fill=(242, 205, 105, int(255 * alpha)))

            # Título principal en Cinzel dorado / crema
            c_draw.text((text_x, cy0 + 125), title.upper(), font=font_title, fill=(255, 250, 240, int(255 * alpha)))

            # Línea de realce áureo
            c_draw.line([(text_x, cy0 + 190), (text_x + 220, cy0 + 190)], fill=(212, 160, 23, int(230 * alpha)), width=3)

            # Explicación / Subtítulo con salto de línea
            sub_y = cy0 + 220
            lines = textwrap.wrap(subtitle, width=54)
            for line in lines[:3]:
                c_draw.text((text_x, sub_y), line, font=font_sub, fill=(245, 240, 230, int(255 * alpha)))
                sub_y += 38

            img = Image.alpha_composite(img, card_layer)
            proc.stdin.write(np.array(img.convert("RGB")).tobytes())
    finally:
        proc.stdin.close()
        proc.wait()

    return out_mp4


def render_open_loop_card(question: str, call_to_action: str,
                          out_mp4: Path, duration: float = 3.5,
                          bg_image: Path | None = None) -> Path:
    """Renderiza una tarjeta interactiva de pregunta abierta y debate para YouTube."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    font_badge = _font("Montserrat.ttf", 20)
    font_icon = _font("BebasNeue.ttf", 90)
    font_q = _font("Cinzel.ttf", 36)
    font_cta = _font("Montserrat.ttf", 24)

    im_bgr = None
    if bg_image and bg_image.exists():
        im_bgr = cv2.imread(str(bg_image))
        if im_bgr is not None:
            im_bgr = cv2.cvtColor(im_bgr, cv2.COLOR_BGR2RGB)

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2)/(H/2))**2)
    vignette = np.clip(1.0 - r * 0.72, 0.0, 1.0)[..., None]

    try:
        for f in range(n_frames):
            t = f / float(FPS)
            p_in = min(1.0, 1 - (1 - min(1.0, t / 0.5))**3)
            alpha = min(1.0, t / 0.3)

            if im_bgr is not None:
                scale = 1.12 + 0.18 * (t / max(0.1, duration))
                h, w = im_bgr.shape[:2]
                cw, ch = max(64, int(w / scale)), max(64, int(h / scale))
                x0, y0 = int(max(0, w - cw) * (t / max(0.1, duration))), max(0, (h - ch) // 2)
                crop = im_bgr[y0:y0+ch, x0:x0+cw]
                bg_frame = cv2.resize(crop, (W, H), interpolation=cv2.INTER_LINEAR)
                bg_frame = cv2.GaussianBlur(bg_frame, (13, 13), 0).astype(np.float32) * 0.78
                bg_frame = np.clip(bg_frame * vignette + 16.0, 0, 255).astype(np.uint8)
            else:
                bg_frame = np.clip(np.ones((H, W, 3), dtype=np.float32) * 28.0 * vignette + 14.0, 0, 255).astype(np.uint8)

            img = Image.fromarray(bg_frame).convert("RGBA")
            card_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            c_draw = ImageDraw.Draw(card_layer)

            card_w, card_h = 1380, 440
            cx0 = (W - card_w) // 2
            cy0 = (H - card_h) // 2 + int(18 * (1 - p_in)) + int(18 * ((t / max(0.1, duration)) - 0.5))

            c_draw.rounded_rectangle([cx0, cy0, cx0 + card_w, cy0 + card_h], radius=24,
                                     fill=(14, 18, 26, int(225 * alpha)),
                                     outline=(212, 160, 23, int(215 * alpha)), width=2)

            # Badge superior
            c_draw.text((W//2, cy0 + 60), "◆ DEBATE DOCUMENTAL · PARTICIPA ◆", font=font_badge, fill=(212, 160, 23, int(230 * alpha)), anchor="mm")

            # Pregunta principal en Cinzel centrada
            q_lines = textwrap.wrap(question.upper(), width=46)
            qy = cy0 + 130
            for ql in q_lines[:3]:
                c_draw.text((W//2, qy), ql, font=font_q, fill=(245, 240, 230, int(255 * alpha)), anchor="mm")
                qy += 48

            # Separador áureo central
            c_draw.line([(W//2 - 120, qy + 10), (W//2 + 120, qy + 10)], fill=(212, 160, 23, int(180 * alpha)), width=2)

            # Pill interactiva de comentarios abajo
            pill_w, pill_h = 620, 56
            px0, py0 = (W - pill_w)//2, cy0 + card_h - 90
            c_draw.rounded_rectangle([px0, py0, px0 + pill_w, py0 + pill_h], radius=28,
                                     fill=(22, 28, 38, int(230 * alpha)),
                                     outline=(212, 160, 23, int(200 * alpha)), width=2)
            c_draw.text((W//2, py0 + pill_h//2), call_to_action.upper(), font=font_cta, fill=(212, 160, 23, int(255 * alpha)), anchor="mm")

            img = Image.alpha_composite(img, card_layer)
            proc.stdin.write(np.array(img.convert("RGB")).tobytes())
    finally:
        proc.stdin.close()
        proc.wait()

    return out_mp4


def render_monopolio_cero_cta_shot(out_mp4: Path, duration: float = 4.0,
                                   bg_image: Path | None = None, lang: str = "es") -> Path:
    """Renderiza el plano de firma y llamada oficial a la suscripción con el emblema de Monopolio Cero."""
    if out_mp4.exists() and out_mp4.stat().st_size > 5000:
        return out_mp4

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(12, int(duration * FPS))

    font_brand = _font("Cinzel.ttf", 60)
    font_sub = _font("Montserrat.ttf", 24)
    font_cta = _font("Montserrat.ttf", 26)

    emblem_path = LOGOS_DIR / "emblem.png"
    emblem_img = Image.open(emblem_path).convert("RGBA") if emblem_path.exists() else None

    im_bgr = None
    if bg_image and bg_image.exists():
        im_bgr = cv2.imread(str(bg_image))
        if im_bgr is not None:
            im_bgr = cv2.cvtColor(im_bgr, cv2.COLOR_BGR2RGB)

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-pix_fmt", "yuv420p",
         "-an", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W/2)/(W/2))**2 + ((yy - H/2)/(H/2))**2)
    vignette = np.clip(1.0 - r * 0.72, 0.0, 1.0)[..., None]

    try:
        for f in range(n_frames):
            t = f / float(FPS)
            alpha = min(1.0, t / 0.3)

            if im_bgr is not None:
                scale = 1.12 + 0.18 * (t / max(0.1, duration))
                h, w = im_bgr.shape[:2]
                cw, ch = max(64, int(w / scale)), max(64, int(h / scale))
                x0, y0 = int(max(0, w - cw) * (t / max(0.1, duration))), max(0, (h - ch) // 2)
                crop = im_bgr[y0:y0+ch, x0:x0+cw]
                bg_frame = cv2.resize(crop, (W, H), interpolation=cv2.INTER_LINEAR)
                bg_frame = cv2.GaussianBlur(bg_frame, (13, 13), 0).astype(np.float32) * 0.78
                bg_frame = np.clip(bg_frame * vignette + 18.0, 0, 255).astype(np.uint8)
            else:
                bg_frame = (np.ones((H, W, 3), dtype=np.float32) * 32.0 * vignette + 15.0).astype(np.uint8)

            img = Image.fromarray(bg_frame).convert("RGBA")
            overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)

            # Emblema central con escalado lento
            if emblem_img:
                scale_emb = 0.94 + 0.06 * (t / duration)
                ew, eh = int(240 * scale_emb), int(214 * scale_emb)
                emb_sc = emblem_img.resize((ew, eh), Image.Resampling.LANCZOS)
                ex = (W - ew) // 2
                ey = 260
                draw.ellipse([W//2 - 140, ey + eh//2 - 100, W//2 + 140, ey + eh//2 + 100], fill=(212, 160, 23, int(45 * alpha)))
                overlay.paste(emb_sc, (ex, ey), emb_sc)

            # Tipografía oficial
            draw.text((W//2, 530), "MONOPOLIO CERO", font=font_brand, fill=(212, 160, 23, int(255 * alpha)), anchor="mm")
            draw.text((W//2, 580), "INVESTIGACIONES SIN CENSURA" if lang == "es" else "UNRESTRICTED INVESTIGATIONS",
                      font=font_sub, fill=(242, 230, 200, int(220 * alpha)), anchor="mm")

            # Botón de Suscripción en marco áureo
            pill_w, pill_h = 580, 58
            px0, py0 = (W - pill_w)//2, 650
            draw.rounded_rectangle([px0, py0, px0 + pill_w, py0 + pill_h], radius=29,
                                   fill=(18, 22, 30, int(220 * alpha)),
                                   outline=(212, 160, 23, int(220 * alpha)), width=2)
            cta_lbl = "SUSCRÍBETE Y ACTIVA LA CAMPANA" if lang == "es" else "SUBSCRIBE & ENABLE NOTIFICATIONS"
            draw.text((W//2, py0 + pill_h//2), cta_lbl, font=font_cta, fill=(255, 255, 255, int(255 * alpha)), anchor="mm")

            img = Image.alpha_composite(img, overlay)
            proc.stdin.write(np.array(img.convert("RGB")).tobytes())
    finally:
        proc.stdin.close()
        proc.wait()

    return out_mp4


def build_lessons_sequence(scenes: list[dict],
                           image_paths: list[Path],
                           work_dir: Path,
                           topic_title: str = "",
                           lang: str = "es",
                           asset_pool: dict = None,
                           log_callback=print) -> list[dict]:
    """Genera la secuencia cinematográfica de clímax, lecciones y desenlace (Acto de Cierre)."""
    # 1. Identificar las escenas finales del guion (epílogo, lecciones y cierre)
    n_epilogue = 3 if len(scenes) >= 22 else 2
    epilogue_scenes = [sc for sc in scenes if sc.get("act", 1) >= 4 or sc.get("id", 1) > len(scenes) - n_epilogue]
    if len(epilogue_scenes) < n_epilogue:
        epilogue_scenes = scenes[-n_epilogue:]

    img_dir = work_dir / "images"
    archive_dir = work_dir / "archive"
    shots = []
    current_time = 0.0

    # Extraer material real del asset pool
    available_vids = list(asset_pool.get("videos", [])) if asset_pool else []
    available_photos = list(asset_pool.get("photos", [])) if asset_pool else []

    full_narration = " ".join([sc.get("narration_es", "") for sc in epilogue_scenes])
    climax_info = _extract_climax_data(full_narration, epilogue_scenes[-1].get("text_overlay", ""), topic_title)

    for sc_idx, sc in enumerate(epilogue_scenes):
        sc_id = sc.get("id", len(scenes) - len(epilogue_scenes) + sc_idx + 1)
        sc_text = sc.get("narration_es", "")
        words_count = len(sc_text.split()) if sc_text else 0
        sc_dur = float(sc.get("duration", 0.0)) or (max(16.0, min(55.0, words_count / 2.3)) if words_count else 28.0)

        img_a = img_dir / f"scene_{sc_id:03d}_a.jpg"
        if not img_a.exists():
            img_a = img_dir / f"scene_{sc_id:03d}.jpg"
        img_b = img_dir / f"scene_{sc_id:03d}_b.jpg"
        if not img_b.exists():
            img_b = img_a

        arch_file = archive_dir / f"entity_{sc_id:03d}.jpg"
        if not arch_file.exists() and available_photos:
            arch_file = available_photos.pop(0)

        # Cortes reflexivos de desenlace estilo MagnatesMedia / Lemmino (~4.8s a 5.5s por plano, CERO repetición)
        scene_visual_plan = []
        is_last_scene = (sc_idx == len(epilogue_scenes) - 1)
        lesson_idx = min(sc_idx, len(climax_info["lessons"]) - 1)
        cur_lesson = climax_info["lessons"][lesson_idx]

        def _get_lesson_vid(desc_str="epilogue reflection"):
            if not available_vids:
                return None
            v = available_vids.pop(0)
            if isinstance(v, dict):
                return {"type": "real_video", "video_file": v["video_file"], "start_offset": v.get("start_offset", 0.0), "desc": v.get("desc", desc_str)}
            return {"type": "real_video", "video_file": v, "start_offset": 0.0, "desc": desc_str}

        if not is_last_scene:
            # Escenas Penúltimas de Epílogo: 1 Video Real + 1 Lección Estratégica Única + 1 Video Real de Reflexión
            v_sh1 = _get_lesson_vid("global corporate reflection")
            if v_sh1:
                scene_visual_plan.append(v_sh1)
            elif available_photos:
                scene_visual_plan.append({"type": "archive_real", "arch_file": available_photos.pop(0), "motion": "push_in"})
            else:
                scene_visual_plan.append({"type": "flux_wide", "img": img_a, "motion": "push_in"})

            # 1 sola Lección Estratégica por escena
            scene_visual_plan.append({
                "type": "climax_lesson",
                "num": cur_lesson[0],
                "title": cur_lesson[1],
                "subtitle": cur_lesson[2],
                "img": img_a
            })

            v_sh2 = _get_lesson_vid("contemporary industry landscape")
            if v_sh2:
                scene_visual_plan.append(v_sh2)
            elif arch_file and Path(arch_file).exists():
                scene_visual_plan.append({"type": "archive_real", "arch_file": arch_file, "motion": "pan_right"})
            elif available_photos:
                scene_visual_plan.append({"type": "archive_real", "arch_file": available_photos.pop(0), "motion": "pan_right"})

            if sc_idx == 0:
                scene_visual_plan.append({"type": "climax_quote", "quote_text": climax_info["quote"], "img": img_b})
            else:
                v_sh3 = _get_lesson_vid("economic future perspective")
                if v_sh3:
                    scene_visual_plan.append(v_sh3)
        else:
            # Escena Final: Lección Final + Video Real + Open Loop + Firma Monopolio Cero
            l_final = climax_info["lessons"][-1]
            scene_visual_plan.append({
                "type": "climax_lesson",
                "num": l_final[0],
                "title": l_final[1],
                "subtitle": l_final[2],
                "img": img_a
            })
            v_sh_fin = _get_lesson_vid("closing documentary impact")
            if v_sh_fin:
                scene_visual_plan.append(v_sh_fin)
            elif arch_file and Path(arch_file).exists():
                scene_visual_plan.append({"type": "archive_real", "arch_file": arch_file, "motion": "pan_right"})
            elif available_photos:
                scene_visual_plan.append({"type": "archive_real", "arch_file": available_photos.pop(0), "motion": "pan_right"})

            scene_visual_plan.append({
                "type": "open_loop_card",
                "question": climax_info["question"],
                "cta": "DÉJANOS TU COMENTARIO EN YOUTUBE",
                "img": img_b
            })
            scene_visual_plan.append({
                "type": "monopolio_cero_cta",
                "img": img_a,
                "lang": lang
            })

        # Distribuir duración exacta entre los planos de la escena (~5.0s por corte)
        shot_dur = sc_dur / max(1, len(scene_visual_plan))
        for s_idx, sp in enumerate(scene_visual_plan):
            shots.append({
                "i": len(shots) + 1,
                "scene_id": sc_id,
                "is_scene_start": (s_idx == 0),
                "type": sp["type"],
                "num": sp.get("num", "01"),
                "title": sp.get("title", ""),
                "subtitle": sp.get("subtitle", ""),
                "quote_text": sp.get("quote_text", ""),
                "question": sp.get("question", ""),
                "cta": sp.get("cta", ""),
                "img": sp.get("img", img_a),
                "img_a": img_a,
                "img_b": img_b,
                "arch_file": sp.get("arch_file"),
                "video_file": sp.get("video_file"),
                "duration": round(shot_dur, 2),
                "start": round(current_time, 2),
                "end": round(current_time + shot_dur, 2),
                "motion": sp.get("motion", "push_in"),
                "lang": lang,
                "topic_subject": climax_info["topic"]
            })
            current_time += shot_dur

    if log_callback:
        log_callback(f"🎓 [Climax Engine]: Montaje de desenlace generado: {len(shots)} cortes dinámicos con fondos cinematográficos reales.")

    return shots


def render_lessons_shot(sh: dict, out_file: Path, work_dir: Path = None) -> Path | None:
    """Renderiza un plano del epílogo cinematográfico garantizando CERO pantallas negras."""
    if out_file.exists() and out_file.stat().st_size > 5000:
        return out_file

    dur = float(sh.get("d") or sh.get("duration") or 6.5)
    stype = sh.get("type", "climax_lesson")
    img_choice = sh.get("img") or sh.get("img_a")
    bg = Path(img_choice) if img_choice and Path(img_choice).exists() else None

    # Rotación dinámica de fondos con fotografías reales del tema para CERO repetición en el cierre
    if work_dir and (work_dir / "real_assets").exists():
        real_candidates = sorted(list((work_dir / "images").glob("scene_*_a.jpg")) + list((work_dir / "real_assets").glob("portrait_*.jpg")))
        if real_candidates:
            sh_num = int(sh.get("i", 1) or 1)
            if not bg or not bg.exists():
                bg = real_candidates[sh_num % len(real_candidates)]
            else:
                try:
                    import cv2
                    import numpy as np
                    im_t = cv2.imread(str(bg))
                    if im_t is not None and float(np.mean(im_t)) < 20.0:
                        bg = real_candidates[sh_num % len(real_candidates)]
                except Exception:
                    pass

    if stype in ("climax_lesson", "lesson_card"):
        return render_climax_lesson_card(
            number_str=sh.get("num", "01"),
            title=sh.get("title", "LECCIÓN ESTRATÉGICA"),
            subtitle=sh.get("subtitle", "El control del monopolio invisible."),
            out_mp4=out_file,
            duration=dur,
            bg_image=bg
        )

    elif stype == "open_loop_card":
        return render_open_loop_card(
            question=sh.get("question", "¿QUIÉN MUEVE LOS HILOS DEL PODER?"),
            call_to_action=sh.get("cta", "DÉJANOS TU COMENTARIO"),
            out_mp4=out_file,
            duration=dur,
            bg_image=bg
        )

    elif stype == "climax_quote":
        spec = {
            "graphic": {
                "kind": "quote",
                "text": sh.get("quote_text", "OBSERVALO, DESMONTALO Y NUNCA DEJES DE CUESTIONAR QUIÉN MUEVE LOS HILOS."),
                "sub": "REFLEXIÓN INVESTIGATIVA · MONOPOLIO CERO"
            }
        }
        res = render_graphic(spec, out_file, duration=dur, bg_image=bg)
        if res and res.exists():
            return res

    elif stype == "monopolio_cero_cta":
        return render_monopolio_cero_cta_shot(
            out_mp4=out_file,
            duration=dur,
            bg_image=bg,
            lang=sh.get("lang", "es")
        )

    elif stype == "archive_real":
        arch_p = sh.get("arch_file")
        if arch_p and Path(arch_p).exists() and Path(arch_p).stat().st_size > 5000:
            render_shot(Path(arch_p), out_file, duration=dur, motion=sh.get("motion", "push_in"), use_layers=False)
            if out_file.exists() and out_file.stat().st_size > 5000:
                return out_file

    elif stype == "real_video":
        src_v = sh.get("video_file")
        if src_v and Path(src_v).exists():
            if _fit_duration(Path(src_v), out_file, dur):
                return out_file

    # Fallbacks cinematográficos con la imagen de la escena (NUNCA fondo negro)
    if bg and bg.exists():
        motion = sh.get("motion", "macro_push" if "macro" in stype else "push_in")
        render_shot(bg, out_file, duration=dur, motion=motion, use_layers=False)
        return out_file

    # Fallback seguro con lienzo de cristal ahumado
    return render_climax_lesson_card("01", "MONOPOLIO CERO", "Investigación periodística de élite.", out_file, duration=dur, bg_image=None)


def render_lesson_card(number_str: str, title: str, subtitle: str,
                       out_mp4: Path, duration: float = 4.0) -> Path:
    """Compatibilidad hacia atrás: delega a render_climax_lesson_card con estética cinematográfica."""
    return render_climax_lesson_card(number_str, title, subtitle, out_mp4, duration=duration, bg_image=None)
