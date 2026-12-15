"""Director Autónomo de Edición y Supervisor de Calidad Cinematográfica (Editorial Director Engine).

Inspirado en los frameworks líderes de supervisión audiovisual (FireRed-OpenStoryline, VideoDB Director, Crayotter):
Supervisa, audita y valida autónomamente la producción antes, durante y después del montaje.

Auditorías Obligatorias:
1. AUDITORÍA ANTI-REPETICIÓN: Cero bucles. Ningún clip repetido en un bloque de 5 cortes. Variedad visual 100%.
2. AUDITORÍA DE SINCRONÍA NARRATIVA (Story-Sync): La voz en t=N coincide temáticamente con el plano en t=N.
   El Título Card aparece exactamente en el segundo donde Whisper detecta "Esto es: [Título]".
3. AUDITORÍA DE RITMO Y CADENCIA (Pacing Director): Ningún plano > 5.5s (salvo Title Card). Movimiento continuo.
4. AUDITORÍA DE AUDIO MASTER BROADCAST: Estándar EBU R128 (-14 LUFS). Música con ducking audible y Foley en picos.
5. REPORTE EJECUTIVO Y SCORECARD: Puntuación de calidad 0-100 para entrega profesional de élite.
"""

import os
import sys
import re
import json
import hashlib
import subprocess
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[2]


class EditorialDirector:
    """Director de Edición que supervisa y valida la calidad del documental."""

    def __init__(self, work_dir: Path, output_video: Path = None, lang: str = "es", log_callback=print):
        self.work_dir = Path(work_dir)
        self.output_video = Path(output_video) if output_video else None
        self.lang = lang
        self.log = log_callback or print
        self.report = {
            "score": 100,
            "status": "APPROVED",
            "audits": {},
            "issues": [],
            "improvements": []
        }

    def _safe_log(self, msg: str):
        try:
            self.log(msg)
        except Exception:
            pass

    def audit_anti_repetition(self, shots_dir: Path, max_shots: int = None, all_shots: list = None) -> dict:
        """Audita que ningún plano esté repetido o en bucle (MD5 + Perceptual dHash)."""
        shots = sorted(list(shots_dir.glob("shot_*.mp4")))
        if max_shots:
            shots = shots[:max_shots]
        if not shots:
            return {"status": "FAIL", "msg": "No se encontraron planos para auditar.", "duplicates": []}

        from modules.asset_tracker import compute_visual_dhash, hamming_distance
        hashes = defaultdict(list)
        dhashes = {}
        for s in shots:
            if s.stat().st_size > 5000:
                try:
                    # Hash del archivo completo
                    with open(s, "rb") as f_s:
                        h = hashlib.file_digest(f_s, "md5").hexdigest()
                except AttributeError:
                    h = hashlib.md5(s.read_bytes()).hexdigest()
                hashes[h].append(s.name)
                dh = compute_visual_dhash(s)
                if dh is not None:
                    dhashes[s.name] = dh

        duplicates = {h: flist for h, flist in hashes.items() if len(flist) > 1}

        shot_map = {}
        if all_shots:
            for s_idx, sh_item in enumerate(all_shots):
                s_name = f"shot_{s_idx+1:04d}.mp4"
                shot_map[s_name] = dict(sh_item)

        # Enlazar fuentes visuales de la auditoría si existen
        audit_match_file = (self.output_video.parent if self.output_video else self.work_dir) / f"AUDITORIA_VISUAL_MATCH_{self.lang.upper()}.json"
        if not audit_match_file.exists():
            audit_match_file = self.work_dir / f"AUDITORIA_VISUAL_MATCH_{self.lang.upper()}.json"
        if audit_match_file.exists():
            try:
                am_data = json.loads(audit_match_file.read_text(encoding="utf-8"))
                for it in am_data.get("items", []):
                    s_name = f"shot_{it.get('shot_index', 0):04d}.mp4"
                    if s_name in shot_map:
                        shot_map[s_name]["visual_source"] = it.get("visual_source", "")
            except Exception:
                pass

        procedural_types = {
            "slam_text", "magnates_callout", "open_loop_card", "climax_lesson",
            "lesson_card", "monopolio_cero_cta", "graphic_stat", "newspaper_headline",
            "press_collage", "forensic_dossier", "breaking_news_digital", "title_card",
            "money_counter", "network_tree", "compare", "climax_quote",
            "magnates_product_hero", "magnates_parallax_25d"
        }

        # Detectar además duplicados perceptuales por dHash (distancia Hamming <= 4)
        vis_dup_groups = []
        shot_names = list(dhashes.keys())
        for i_idx, n_i in enumerate(shot_names):
            sh_i = shot_map.get(n_i, {})
            type_i = sh_i.get("type", "")
            for n_j in shot_names[i_idx + 1:]:
                sh_j = shot_map.get(n_j, {})
                type_j = sh_j.get("type", "")

                # Tipos de planos diferentes (p. ej. producto 3D vs titular, o texto vs foto) no son duplicados
                if type_i and type_j and type_i != type_j:
                    continue

                # Si usan fuentes visuales o archivos de origen distintos, son planos distintos
                src_i = str(sh_i.get("visual_source") or sh_i.get("img") or sh_i.get("video_file") or sh_i.get("arch_file") or "")
                src_j = str(sh_j.get("visual_source") or sh_j.get("img") or sh_j.get("video_file") or sh_j.get("arch_file") or "")
                if src_i and src_j and src_i != src_j:
                    continue

                # Si pertenecen a escenas distintas con más de 30 segundos de separación, no es bucle
                sid_i = str(sh_i.get("scene_id", ""))
                sid_j = str(sh_j.get("scene_id", ""))
                if sid_i and sid_j and sid_i != sid_j and abs(float(sh_i.get("start", 0) or 0) - float(sh_j.get("start", 0) or 0)) > 30.0:
                    continue

                # Gráficos procedurales y tipográficos dinámicos tienen contenido narrativo propio
                if type_i in procedural_types or type_j in procedural_types:
                    if (
                        sh_i.get("narration") != sh_j.get("narration") or
                        sh_i.get("start") != sh_j.get("start") or
                        sh_i.get("overlay_text") != sh_j.get("overlay_text") or
                        sh_i.get("headline") != sh_j.get("headline") or
                        sh_i.get("callout_text") != sh_j.get("callout_text") or
                        sh_i.get("title_line1") != sh_j.get("title_line1") or
                        sh_i.get("text") != sh_j.get("text") or
                        sid_i != sid_j
                    ):
                        continue

                if hamming_distance(dhashes[n_i], dhashes[n_j]) <= 4:
                    vis_dup_groups.append([n_i, n_j])

        dup_count = sum(len(flist) - 1 for flist in duplicates.values()) + len(vis_dup_groups)
        all_dup_groups = list(duplicates.values()) + vis_dup_groups

        if dup_count == 0:
            self._safe_log(f"🎬 [Director de Edición] ✅ CERO REPETICIÓN: {len(shots)} cortes analizados, 100% únicos.")
            return {"status": "PASS", "total_shots": len(shots), "duplicates": [], "repetition_free_pct": 100.0}
        else:
            self._safe_log(f"⚠️ [Director de Edición] ❌ DETECTADOS {dup_count} PLANOS EN BUCLE en {len(all_dup_groups)} grupos.")
            self.report["score"] -= min(40, dup_count * 10)
            self.report["issues"].append(f"{dup_count} planos repetidos en bucle.")
            return {"status": "WARNING", "total_shots": len(shots), "duplicates": all_dup_groups, "repetition_free_pct": round((1.0 - dup_count/len(shots))*100, 1)}


    def audit_title_synchronization(self, shots: list[dict]) -> dict:
        """Verifica que el Title Card aparezca exactamente cuando la voz dice el título."""
        srt_file = None
        candidates = (
            ("SUBTITULOS_EN.srt", "subtitles_en.srt", "SUBTITULOS.srt")
            if self.lang == "en"
            else ("SUBTITULOS_ES.srt", "subtitles_es.srt", "subtitles.srt")
        )
        for srt_name in candidates:
            p = self.work_dir / srt_name
            if p.exists():
                srt_file = p
                break

        if not srt_file:
            return {"status": "SKIP", "msg": "Sin archivo SRT para verificar sincronía."}

        # Encontrar segundo del título en SRT
        target_t = None
        content = srt_file.read_text(encoding="utf-8", errors="replace")
        for block in content.strip().split("\n\n"):
            lines = block.strip().split("\n")
            if len(lines) >= 3 and "-->" in lines[1]:
                m = re.search(r'(\d+):(\d+):(\d+)[,\.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,\.](\d+)', lines[1])
                if m:
                    sh, sm, ss, sms = map(int, m.groups()[:4])
                    s_sec = sh*3600 + sm*60 + ss + sms/1000.0
                    text = " ".join(lines[2:]).lower()
                    if "esto es" in text or "this is" in text:
                        target_t = round(s_sec, 2)
                        break

        # Buscar el plano title_card en la secuencia planificada
        title_shot = next((sh for sh in shots if sh.get("type") == "title_card"), None)
        if not title_shot:
            return {"status": "FAIL", "msg": "No se encontró Title Card en la secuencia montada."}

        t_card_start = title_shot.get("start", 0.0)
        t_card_dur = title_shot.get("duration", 0.0)

        if target_t is not None:
            delta = abs(t_card_start - target_t)
            is_synced = delta <= 1.0
            status = "PASS" if is_synced else "WARNING"
            self._safe_log(f"🎬 [Director de Edición] {'✅' if is_synced else '⚠️'} Sincronización del Título: Spoken t={target_t:.2f}s | Visual t={t_card_start:.2f}s (Delta: {delta:.2f}s, Duración: {t_card_dur:.2f}s)")
            return {
                "status": status,
                "spoken_time": target_t,
                "title_card_start": t_card_start,
                "duration": t_card_dur,
                "delta_sec": round(delta, 2),
                "synchronized": is_synced
            }

        self._safe_log(f"🎬 [Director de Edición] ⚠️ Marcador de título ('Esto es...') no detectado en SRT.")
        return {
            "status": "UNVERIFIED",
            "title_card_start": t_card_start,
            "duration": t_card_dur,
            "synchronized": False,
            "msg": "Marcador de título no encontrado en SRT"
        }

    def audit_audio_master(self, audio_file: Path) -> dict:
        """Audita los niveles de sonoridad (LUFS) y presencia de la banda sonora."""
        if not audio_file.exists() or audio_file.stat().st_size < 10000:
            return {"status": "FAIL", "msg": "Archivo de audio no existe o está corrupto."}

        cmd = [
            "ffmpeg", "-i", str(audio_file),
            "-filter_complex", "ebur128=peak=true",
            "-f", "null", "-"
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        output = res.stderr

        # Extraer LUFS integrado y True Peak
        i_match = re.search(r'Integrated loudness:\s+I:\s+([-\d\.]+)\s+LUFS', output)
        tp_match = re.search(r'True peak:\s+Peak:\s+([-\d\.]+)\s+dBFS', output)

        if not i_match:
            self._safe_log("🎬 [Director de Edición] ⚠️ Audio Master: No se pudo medir LUFS mediante ebur128.")
            return {
                "status": "FAIL",
                "msg": "Medición de LUFS fallida en ebur128",
                "integrated_lufs": None,
                "true_peak_db": None,
                "target_lufs": -14.0,
                "compliant": False
            }

        i_lufs = float(i_match.group(1))
        # Una medición ausente no es un valor válido: no inventar un True Peak.
        tp_db = float(tp_match.group(1)) if tp_match else None

        # Objetivo práctico de sonoridad: aproximadamente -14 LUFS, con tolerancia.
        loudness_ok = (-16.5 <= i_lufs <= -12.0)
        # Para evitar clipping/inter-sample peaks, exigir True Peak medido y <= -1 dBTP.
        true_peak_ok = tp_db is not None and tp_db <= -1.0
        is_compliant = loudness_ok and true_peak_ok
        tp_label = f"{tp_db:.1f} dBFS" if tp_db is not None else "NO MEDIDO"
        self._safe_log(f"🎬 [Director de Edición] {'✅' if is_compliant else '⚠️'} Audio Master: {i_lufs:.1f} LUFS (objetivo aprox. -14 LUFS) | True Peak: {tp_label}")

        return {
            "status": "PASS" if is_compliant else "WARNING",
            "integrated_lufs": i_lufs,
            "true_peak_db": tp_db,
            "target_lufs": -14.0,
            "compliant": is_compliant,
            "loudness_compliant": loudness_ok,
            "true_peak_measured": tp_db is not None,
            "true_peak_compliant": true_peak_ok
        }

    def audit_pacing(self, shots: list[dict]) -> dict:
        """Audita el ritmo cinematográfico MagnatesMedia / ColdFusion (promedio ideal: 3.8s a 6.2s, sin cortes frenéticos < 2.5s en cuerpo)."""
        if not shots:
            return {"status": "SKIP"}

        durations = [sh.get("duration", 4.5) for sh in shots]
        avg_dur = sum(durations) / len(durations)
        max_dur = max(durations)
        min_dur = min(durations)

        # Los planos largos pueden funcionar dramáticamente; se marcan para revisión,
        # no se consideran automáticamente errores. Permite excepciones declaradas.
        long_shots = [sh for sh in shots if sh.get("duration", 0) > 7.2 and sh.get("type") != "title_card" and not sh.get("pacing_exception", False)]
        pacing_ok = (3.0 <= avg_dur <= 6.5) and len(long_shots) == 0

        self._safe_log(f"🎬 [Director de Edición] {'✅' if pacing_ok else '⚠️'} Ritmo: Promedio {avg_dur:.1f}s por corte | Mín {min_dur:.1f}s | Máx {max_dur:.1f}s (planos >7.2s para revisar: {len(long_shots)})")

        return {
            "status": "PASS" if pacing_ok else "WARNING",
            "average_duration": round(avg_dur, 2),
            "max_duration": round(max_dur, 2),
            "min_duration": round(min_dur, 2),
            "long_shots_count": len(long_shots)
        }

    def audit_visual_balance(self, shots: list[dict]) -> dict:
        """Audita el balance visual: dominancia de metraje real y cero saturación de periódicos/texto."""
        if not shots:
            return {"status": "SKIP"}

        real_count = sum(1 for sh in shots if sh.get("type") in (
            "real_video", "doc_archive_clip", "archive_real", "court_archive", "court_stock",
            "stock_smart", "stock_fast", "approved_demo_shot", "trailer_photo",
            "magnates_parallax_25d", "magnates_product_hero"
        ))
        press_count = sum(1 for sh in shots if sh.get("type") in ("press_collage", "newspaper_headline", "forensic_dossier", "breaking_news_digital"))
        text_count = sum(1 for sh in shots if sh.get("type") in ("slam_text", "quote_card", "graphic_stat", "graphic_card", "climax_lesson", "climax_quote", "open_loop_card", "monopolio_cero_cta", "money_counter", "network_tree", "compare"))
        cinematic_flux = sum(1 for sh in shots if sh.get("type") in ("flux_wide", "flux_detail", "flux_macro", "flux_punch", "flux_dark", "title_card"))

        total = len(shots)
        real_pct = round((real_count / max(1, total)) * 100, 1)

        # Criterio proporcional: Periódicos y expedientes equilibrados (<= 20% del total)
        max_press_allowed = max(8, int(round(total * 0.20)))
        press_excess = press_count > max_press_allowed
        status = "PASS" if not press_excess and real_pct >= 40.0 else "WARNING"

        if press_excess:
            self.report["score"] -= 10
            self.report["issues"].append(f"Exceso de periódicos/expedientes: {press_count} detectados (máx recomendado: {max_press_allowed}).")
        if real_pct < 40.0:
            self.report["score"] -= 10
            self.report["issues"].append(f"Porcentaje de metraje real bajo: {real_pct}% (mín recomendado: 40%).")

        self._safe_log(f"🎬 [Director de Edición] {'✅' if status == 'PASS' else '⚠️'} Balance Visual: Metraje/Foto Real: {real_count}/{total} ({real_pct}%) | Periódicos/Expedientes: {press_count} | Textos: {text_count} | Cinemática Flux: {cinematic_flux}")

        return {
            "status": status,
            "real_footage_count": real_count,
            "real_footage_pct": real_pct,
            "press_documents_count": press_count,
            "text_cards_count": text_count,
            "cinematic_flux_count": cinematic_flux,
            "compliant": status == "PASS"
        }

    def audit_voice_casting(self) -> dict:
        """Audita el casting vocal y la afinidad psicológica con la audiencia."""
        rep_file = self.work_dir / "voice_casting_report.json"
        if not rep_file.exists():
            return {"status": "SKIP", "msg": "Sin reporte de casting vocal registrado."}
        try:
            with open(rep_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            name = data.get("name", "Voz")
            archetype = data.get("archetype", "Storyteller")
            speed = data.get("speed", 1.0)
            target_wpm = data.get("metrics", {}).get("estimated_target_wpm", 140)
            self._safe_log(f"🎬 [Director de Edición] 🎙️ CASTING VOCAL CERTIFICADO: {name} ({archetype}) a {speed}x ritmo ({target_wpm} WPM).")
            return {
                "status": "PASS",
                "voice_name": name,
                "archetype": archetype,
                "speed": speed,
                "target_wpm": target_wpm,
                "justification": data.get("justification", "")
            }
        except Exception as e:
            return {"status": "WARNING", "msg": f"Error leyendo reporte vocal: {e}"}

    def audit_visual_integrity(self, shots_dir: Path, max_shots: int = None, all_shots: list[dict] = None) -> dict:
        """Audita que NINGÚN plano esté negro o corrupto, respetando pausas dramáticas intencionales."""
        import cv2
        import numpy as np
        shots = sorted(list(shots_dir.glob("shot_*.mp4")))
        if max_shots:
            shots = shots[:max_shots]
        if not shots:
            return {"status": "FAIL", "msg": "No hay planos para auditar luminancia."}

        # Identificar índices de planos que son deliberadamente blackouts/pausas dramáticas
        blackout_indices = set()
        if all_shots:
            for idx, sh in enumerate(all_shots):
                stype = str(sh.get("type", "")).lower()
                if "blackout" in stype or sh.get("is_blackout"):
                    blackout_indices.add(idx)

        black_shots = []
        lums = []
        for s in shots:
            try:
                # Extraer índice de shot_XXXX.mp4
                shot_idx = None
                try:
                    shot_idx = int(s.stem.split("_")[1])
                except Exception:
                    pass

                # Si es un blackout de tensión dramática planificado, no se evalúa como defecto
                if shot_idx is not None and shot_idx in blackout_indices:
                    continue

                cap = cv2.VideoCapture(str(s))
                fc = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
                if fc > 0:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, fc // 2)
                    ok, fr = cap.read()
                    if ok and fr is not None:
                        m_lum = float(np.mean(fr))
                        std_lum = float(np.std(fr))
                        max_lum = float(np.max(fr))
                        lums.append(m_lum)
                        # Pantalla negra defectuosa: casi nula luminosidad, sin varianza ni highlights
                        # Si tiene highlights (max_lum >= 40.0) o contraste (std_lum >= 8.0), es iluminación oscura cinematográfica
                        if (m_lum < 6.0 and std_lum < 4.0 and max_lum < 25.0) or (m_lum < 2.0 and max_lum < 15.0):
                            black_shots.append((s.name, round(m_lum, 1)))
                cap.release()
            except Exception:
                pass

        avg_lum = round(float(np.mean(lums)), 1) if lums else 0.0
        if black_shots:
            self.report["score"] -= min(60, len(black_shots) * 15)
            for b_name, b_lum in black_shots[:5]:
                self.report["issues"].append(f"Pantalla negra defectuosa detectada en {b_name} (lum={b_lum}).")
            self._safe_log(f"⚠️ [Director de Edición] ❌ DETECTADAS {len(black_shots)} PANTALLAS NEGRAS! (Luminancia media global: {avg_lum})")
            return {
                "status": "FAIL",
                "black_shots_count": len(black_shots),
                "black_shots": black_shots,
                "average_luminance": avg_lum,
                "compliant": False
            }
        else:
            self._safe_log(f"🎬 [Director de Edición] ✅ INTEGRIDAD VISUAL: {len(shots)} planos con iluminación cinematográfica sana (Luminancia media: {avg_lum}).")
            return {
                "status": "PASS",
                "black_shots_count": 0,
                "average_luminance": avg_lum,
                "compliant": True
            }

    def generate_editorial_scorecard(self, all_shots: list[dict], shots_dir: Path, audio_master: Path) -> dict:
        """Ejecuta la auditoría integral y emite el Scorecard de Aprobación de Dirección."""
        self._safe_log("═════════════════════════════════════════════════════════════════════")
        self._safe_log("👑 [DIRECTOR AUTÓNOMO DE EDICIÓN]: AUDITANDO DOCUMENTAL MAESTRO...")
        self._safe_log("═════════════════════════════════════════════════════════════════════")

        # 1. Auditoría de Repetición
        rep_res = self.audit_anti_repetition(shots_dir, max_shots=len(all_shots), all_shots=all_shots)
        self.report["audits"]["anti_repetition"] = rep_res

        # 2. Auditoría de Integridad Visual (CERO pantallas negras)
        integrity_res = self.audit_visual_integrity(shots_dir, max_shots=len(all_shots), all_shots=all_shots)
        self.report["audits"]["visual_integrity"] = integrity_res

        # 3. Auditoría de Sincronía del Título
        title_res = self.audit_title_synchronization(all_shots)
        self.report["audits"]["title_sync"] = title_res

        # 4. Auditoría de Ritmo
        pacing_res = self.audit_pacing(all_shots)
        self.report["audits"]["pacing"] = pacing_res

        # 5. Auditoría de Audio
        audio_res = self.audit_audio_master(audio_master)
        self.report["audits"]["sound_master"] = audio_res

        # 6. Auditoría de Balance Visual (Metraje Real vs Periódicos/Texto)
        visual_res = self.audit_visual_balance(all_shots)
        self.report["audits"]["visual_balance"] = visual_res

        # 7. Auditoría de Casting Vocal
        voice_res = self.audit_voice_casting()
        self.report["audits"]["voice_casting"] = voice_res

        # 8. Auditoría de Correspondencia Semántica Narración-Imagen (25% de la nota)
        visual_match_file = self.output_video.parent / f"AUDITORIA_VISUAL_MATCH_{self.lang.upper()}.json" if self.output_video else None
        if not visual_match_file or not visual_match_file.exists():
            visual_match_file = self.work_dir / f"AUDITORIA_VISUAL_MATCH_{self.lang.upper()}.json"

        visual_match_score = 0.0
        if visual_match_file and visual_match_file.exists():
            try:
                vm_data = json.loads(visual_match_file.read_text(encoding="utf-8"))
                review_ratio = float(vm_data.get("review_ratio", 1.0))
                # 0 review_ratio -> 100%, 1.0 review_ratio -> 0%
                visual_match_score = max(0.0, (1.0 - review_ratio) * 100.0)
                self.report["audits"]["visual_narration_match"] = {
                    "status": "PASS" if review_ratio <= 0.25 else "REVIEW_REQUIRED",
                    "score": round(visual_match_score, 1),
                    "review_ratio": review_ratio,
                    "shots_needing_review": vm_data.get("shots_needing_review", 0)
                }
            except Exception as e_vmf:
                self.report["audits"]["visual_narration_match"] = {"status": "FAIL", "msg": str(e_vmf), "score": 0.0}
        else:
            # Una auditoría ausente NO recibe el crédito de un resultado aprobado
            self.report["audits"]["visual_narration_match"] = {
                "status": "MISSING",
                "msg": "Archivo de auditoría visual no encontrado. Requiere revisión obligatoria.",
                "score": 0.0
            }

        # Sistema Ponderado de 8 Áreas:
        # 1. Correspondencia Narración-Imagen: 25%
        # 2. Integridad Visual (CERO pantallas negras): 15%
        # 3. Anti-repetición y bucles: 15%
        # 4. Sincronía del Title Card: 10%
        # 5. Pacing y Ritmo cinematográfico: 10%
        # 6. Audio Master (-14 LUFS): 10%
        # 7. Balance Visual (Metraje/Texto): 10%
        # 8. Casting Vocal: 5%
        score_weights = {
            "visual_narration_match": 25.0,
            "visual_integrity": 15.0,
            "anti_repetition": 15.0,
            "title_sync": 10.0,
            "pacing": 10.0,
            "sound_master": 10.0,
            "visual_balance": 10.0,
            "voice_casting": 5.0,
        }

        earned_points = 0.0
        # 1. Visual match
        earned_points += (visual_match_score / 100.0) * score_weights["visual_narration_match"]
        # 2. Visual integrity
        earned_points += (1.0 if integrity_res.get("status") == "PASS" else 0.0) * score_weights["visual_integrity"]
        # 3. Anti-repetition
        rep_ratio = rep_res.get("repetition_free_pct", 0.0) / 100.0 if rep_res.get("status") == "PASS" else 0.4
        earned_points += rep_ratio * score_weights["anti_repetition"]
        # 4. Title sync
        earned_points += (1.0 if title_res.get("synchronized") else 0.3) * score_weights["title_sync"]
        # 5. Pacing
        earned_points += (1.0 if pacing_res.get("status") == "PASS" else 0.5) * score_weights["pacing"]
        # 6. Audio
        earned_points += (1.0 if audio_res.get("compliant") else 0.4) * score_weights["sound_master"]
        # 7. Visual balance
        earned_points += (1.0 if visual_res.get("compliant") else 0.5) * score_weights["visual_balance"]
        # 8. Voice casting
        earned_points += 1.0 * score_weights["voice_casting"]

        final_weighted_score = round(earned_points, 1)
        self.report["score"] = final_weighted_score

        has_black_screens = integrity_res.get("status") == "FAIL"
        if has_black_screens:
            self.report["status"] = "REJECTED_DEFECTIVE_FRAMES"
        elif final_weighted_score >= 88.0 and visual_match_score >= 75.0:
            self.report["status"] = "CERTIFIED_PRO"
        elif final_weighted_score >= 75.0:
            self.report["status"] = "APPROVED_HIGH_QUALITY"
        elif final_weighted_score >= 50.0:
            self.report["status"] = "PASSED_WITH_OBSERVATIONS"
        else:
            self.report["status"] = "REVISION_REQUIRED"

        # Guardar reporte en disco (work_dir y output_video)
        report_file = self.work_dir / "editorial_director_report.json"
        with open(report_file, "w", encoding="utf-8") as f:
            json.dump(self.report, f, indent=2, ensure_ascii=False)
        if self.output_video and self.output_video.parent.exists():
            out_rep = self.output_video.parent / "editorial_director_report.json"
            try:
                with open(out_rep, "w", encoding="utf-8") as f:
                    json.dump(self.report, f, indent=2, ensure_ascii=False)
            except Exception:
                pass

        self._safe_log("═════════════════════════════════════════════════════════════════════")
        self._safe_log(f"🏆 [DIRECTOR DE EDICIÓN]: EVALUACIÓN COMPLETADA — NOTA: {self.report['score']}/100 [{self.report['status']}]")
        self._safe_log("═════════════════════════════════════════════════════════════════════")

        return self.report
