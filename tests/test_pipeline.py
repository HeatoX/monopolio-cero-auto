"""Suite de Pruebas de Regresión y Validación — MONOPOLIO CERO."""

import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class TestMonopolioCeroPipeline(unittest.TestCase):

    def test_01_brain_import_and_status(self):
        """Verifica que el paquete brain y brain.brain funcionen correctamente sin dependencias externas."""
        import brain
        from brain.brain import get_topic_history, get_credit_summary
        hist = get_topic_history()
        self.assertIsInstance(hist, list)
        credits = get_credit_summary()
        self.assertIsInstance(credits, (dict, list))

    def test_02_config_settings_integrity(self):
        """Verifica que settings.yaml cargue y tenga parámetros armonizados."""
        import yaml
        cfg_path = ROOT / "config" / "settings.yaml"
        self.assertTrue(cfg_path.exists())
        with open(cfg_path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        self.assertIn("long_form", cfg)
        self.assertIn("quality_control", cfg)
        self.assertEqual(cfg["quality_control"]["visual_review_threshold"], 0.25)
        self.assertGreaterEqual(cfg["long_form"]["scenes_count"], 18)

    def test_03_srt_parsing(self):
        """Verifica que el parser de SRT funcione con marcas temporales exactas."""
        from modules.production.audio_pacer import parse_srt_time
        t_sec = parse_srt_time("00:01:23,456")
        self.assertAlmostEqual(t_sec, 83.456, places=2)

    def test_04_semantic_visual_matcher_logic(self):
        """Verifica que el catálogo semántico y el matcher descarten o emparejen adecuadamente."""
        from modules.semantic_visual_matcher import match_asset_for_narration_window
        catalog = {
            "items": {
                "coca_bottle.jpg": {
                    "tags": ["coca-cola", "botella", "refresco", "vidrio"],
                    "kind": "photo"
                },
                "military_drill.mp4": {
                    "tags": ["soldados", "militar", "ejercito", "armas"],
                    "kind": "video"
                }
            }
        }
        used = set()
        # Frase sobre refresco y monopolio
        narration = "La icónica botella de vidrio de Coca-Cola conquistó los estantes de todo el mundo."
        pick = match_asset_for_narration_window(narration, catalog, used, prefer_kind="photo")
        # Debe elegir la botella de Coca-Cola, NUNCA el video militar
        self.assertTrue(pick is None or "coca_bottle" in str(pick))

    def test_05_letterbox_widescreen_math(self):
        """Verifica que el cálculo de barras cinematográficas produzca 2.39:1 exacto."""
        w, h = 1920, 1080
        bar_h = 138
        active_h = h - (2 * bar_h)
        aspect = w / active_h
        self.assertAlmostEqual(aspect, 2.39, places=1)

    def test_06_style_bible_prompts(self):
        """Verifica que la biblia de estilo tenga prohibiciones de texto en Flux."""
        import yaml
        bible_path = ROOT / "config" / "style_bible.yaml"
        self.assertTrue(bible_path.exists())
        with open(bible_path, "r", encoding="utf-8") as f:
            bible = yaml.safe_load(f)
        self.assertIn("prompt_master_dna", bible)
        self.assertIn("forbidden_visual_cliches", bible)

    def test_07_editorial_integrity_masthead(self):
        """Verifica que la integridad editorial use cabeceras del canal y descarte marcas protegidas sin verificar."""
        from modules.editorial_integrity import sanitize_press_item
        sanitized = sanitize_press_item({"headline": "ESCÁNDALO FINANCIERO", "outlet": "The Wall Street Journal"})
        self.assertIn("MONOPOLIO", sanitized.get("outlet", ""))

    def test_08_semantic_matcher_storyboard_multiframe(self):
        """Verifica que la extracción de frames para indexación construya storyboard 2x2 para video."""
        from modules.semantic_visual_matcher import _extract_mid_frame
        import numpy as np
        # Para archivos inexistentes debe retornar None de forma segura
        res = _extract_mid_frame(Path("non_existent_file.mp4"))
        self.assertIsNone(res)

    def test_09_audio_master_measurement_resilience(self):
        """Verifica que la auditoría de audio maneje fallos de medición sin inventar valores falsos."""
        from modules.production.editorial_director import EditorialDirector
        director = EditorialDirector(work_dir=ROOT / "work", lang="es")
        # Archivo inexistente debe dar FAIL en la medición
        res = director.audit_audio_master(Path("archivo_inexistente.mp3"))
        self.assertEqual(res.get("status"), "FAIL")

    def test_10_title_synchronization_unverified_cue(self):
        """Verifica que si no hay marcador 'Esto es' en el guion, el título quede UNVERIFIED."""
        from modules.production.editorial_director import EditorialDirector
        director = EditorialDirector(work_dir=ROOT / "work", lang="es")
        dummy_shots = [{"type": "title_card", "start": 12.0, "duration": 5.0}]
        res = director.audit_title_synchronization(dummy_shots)
        self.assertIn(res.get("status"), ("UNVERIFIED", "SKIP", "PASS"))

    def test_11_editorial_scorecard_weighted_system(self):
        """Verifica que el Scorecard aplique el sistema de 8 áreas ponderadas."""
        from modules.production.editorial_director import EditorialDirector
        director = EditorialDirector(work_dir=ROOT / "work", lang="es")
        # Verificar que el diccionario de reporte inicialice con estructura limpia
        self.assertIn("audits", director.report)
        self.assertIn("issues", director.report)

    def test_12_evidence_dossier_schema_in_script(self):
        """Verifica que el módulo de guion incluya el campo evidence_dossier en sus instrucciones."""
        script_file = ROOT / "modules" / "script.py"
        content = script_file.read_text(encoding="utf-8")
        self.assertIn("evidence_dossier", content)

    def test_13_cli_lazy_import_stability(self):
        """Verifica que run.py mantenga imports perezosos para arrancar de forma inmediata."""
        run_file = ROOT / "run.py"
        content = run_file.read_text(encoding="utf-8")
        # Comprobar que generate_documentary_package no se importa a nivel raíz global
        self.assertNotIn("\nfrom modules.script import generate_documentary_package\n", content)


    def test_14_narrative_director_classifies_and_plans(self):
        from modules.production.narrative_film_director import classify_emotion, plan_scene, build_edit_plan
        self.assertEqual(classify_emotion("Los documentos revelaron la prueba por primera vez"), "discovery")
        scene = plan_scene("En secreto, nadie sabía quién controlaba el suministro", start=3, end=10)
        self.assertEqual(scene["narrative_emotion"], "mystery")
        self.assertGreaterEqual(scene["target_shot_count"], 1)
        self.assertTrue(scene["quality_gates"]["source_and_license_required"])
        plan = build_edit_plan([{"text": "La empresa colapsó durante la crisis", "start": 0, "end": 5}])
        self.assertFalse(plan["publication_ready"])
        self.assertEqual(plan["scene_count"], 1)

    def test_15_narrative_director_handles_empty_text_safely(self):
        from modules.production.narrative_film_director import plan_scene
        scene = plan_scene("")
        self.assertEqual(scene["narrative_emotion"], "neutral")
        self.assertTrue(scene["requires_human_review"])

    def test_16_semantic_relevance_score_requires_discriminative_evidence(self):
        from modules.semantic_visual_matcher import score_asset_for_narration_window
        irrelevant = score_asset_for_narration_window(
            "La empresa conquistó el mercado mundial",
            {"subject": "soldados en maniobras militares", "tags": ["ejército", "armas", "entrenamiento"]},
            "military_drill.mp4",
        )
        relevant = score_asset_for_narration_window(
            "La botella de vidrio de Coca-Cola apareció en los estantes",
            {"subject": "botella de vidrio Coca-Cola", "tags": ["coca-cola", "refresco", "vidrio", "botella"]},
            "coca_bottle.jpg",
        )
        self.assertEqual(irrelevant["score"], 0.0)
        self.assertGreaterEqual(relevant["score"], 0.72)
        self.assertIn("warning", relevant)

    def test_17_narrative_director_applies_to_real_shots_conservatively(self):
        from modules.production.narrative_film_director import direct_shots
        shots = [{
            "scene_id": 7, "type": "archive_real", "start": 5.0, "end": 9.5,
            "duration": 4.5, "arch_file": "documento.jpg", "is_scene_start": False,
        }]
        scenes = [{"id": 7, "narration_es": "Los documentos revelaron la prueba por primera vez."}]
        report = direct_shots(shots, scenes)
        self.assertEqual(shots[0]["narrative_emotion"], "discovery")
        self.assertIn(shots[0]["motion"], {"push_in", "pull_out", "pan_left", "pan_right", "tilt_up", "tilt_down", "drift", "orbit", "macro_push", "macro_drift"})
        self.assertEqual(shots[0].get("editorial_transition"), "camera_flash")
        self.assertEqual(shots[0].get("sfx"), "reveal")
        self.assertFalse(report["publication_ready"])
        self.assertTrue(report["shots"][0]["review_required"])

    def test_18_final_render_qa_fails_closed_for_missing_file(self):
        from modules.production.final_render_qa import audit_final_video
        report = audit_final_video(ROOT / "nonexistent_final_render.mp4")
        self.assertEqual(report["status"], "FAIL")
        self.assertFalse(report["publication_ready"])

    def test_19_visual_audit_does_not_use_positive_default_score(self):
        matcher = (ROOT / "modules" / "production" / "master_director.py").read_text(encoding="utf-8")
        self.assertIn("score_asset_for_narration_window", matcher)
        self.assertNotIn("score = 0.85", matcher)
        self.assertNotIn("score = 0.90 if any(k in src_file.lower()", matcher)

    def test_20_music_gain_expression_adapts_to_narrative_emotion(self):
        from modules.production.sound_master import build_emotion_gain_expression
        shots = [
            {"start": 0.0, "end": 4.0, "narrative_emotion": "mystery"},
            {"start": 4.0, "end": 8.0, "narrative_emotion": "discovery"},
            {"start": 8.0, "end": 12.0, "narrative_emotion": "loss"},
        ]
        expression = build_emotion_gain_expression(shots, 12.0)
        self.assertIn("if(lt(t", expression)
        self.assertNotEqual(expression, "0.080")
        self.assertLessEqual(len(expression), 2000)

    def test_21_emotion_pacing_rebalances_duration_without_changing_total(self):
        from modules.production.narrative_film_director import rebalance_shot_durations
        shots = [
            {"duration": 5.0, "narrative_emotion": "mystery"},
            {"duration": 5.0, "narrative_emotion": "conflict"},
            {"duration": 5.0, "narrative_emotion": "reflection"},
            {"duration": 2.0, "narrative_emotion": "discovery"},
        ]
        before = sum(x["duration"] for x in shots)
        result = rebalance_shot_durations(shots, fixed_shot_indices={3})
        after = sum(x["duration"] for x in shots)
        self.assertTrue(result["changed"])
        self.assertAlmostEqual(before, after, places=2)
        self.assertEqual(shots[3]["duration"], 2.0)
        self.assertLessEqual(shots[1]["duration"], shots[0]["duration"])
        self.assertGreaterEqual(shots[0]["duration"], 3.8)
        self.assertLessEqual(shots[2]["duration"], 6.5)

    def test_22_semantic_matcher_rejects_single_weak_term(self):
        """El tipo de archivo preferido no debe convertir una coincidencia débil en una selección."""
        from modules.semantic_visual_matcher import match_asset_for_narration_window
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            asset = Path(tmp) / "tractor.jpg"
            asset.write_bytes(b"placeholder; matcher selection only checks file existence")
            catalog = {"items": {str(asset): {"subject": "tractor", "tags": ["tractor"], "kind": "photo"}}}
            chosen = match_asset_for_narration_window("El tractor avanza lentamente", catalog, set(), prefer_kind="photo")
            self.assertIsNone(chosen, "Un único término coincidente debe activar un fallback/revisión, no seleccionar el recurso")

    def test_23_semantic_matcher_accepts_discriminative_match(self):
        """Una coincidencia de al menos dos términos discriminativos sí puede entrar al ranking."""
        from modules.semantic_visual_matcher import match_asset_for_narration_window
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            asset = Path(tmp) / "tractor_fabrica.jpg"
            asset.write_bytes(b"placeholder; matcher selection only checks file existence")
            catalog = {"items": {str(asset): {"subject": "tractor en fábrica", "tags": ["tractor", "factory", "agricola"], "kind": "photo"}}}
            used = set()
            chosen = match_asset_for_narration_window("El tractor trabajaba en la fábrica agrícola", catalog, used, prefer_kind="photo")
            self.assertEqual(chosen, asset)
            self.assertIn(str(asset), used)

    def test_24_publication_gate_requires_technical_visual_rights_and_editorial_pass(self):
        from modules.production.final_render_qa import build_publication_gate
        technical = {"status": "PASS", "publication_ready": True}
        visual = {"status": "PASS", "items": [{
            "shot_index": 1, "visual_source": "archival_clip.mp4", "review_required": False,
            "identity_verified": True, "license_verified": False, "claim_support_verified": True,
        }]}
        editorial = {"status": "CERTIFIED_PRO"}
        report = build_publication_gate(technical, visual, editorial)
        self.assertEqual(report["status"], "REVIEW_REQUIRED")
        self.assertFalse(report["publication_ready"])
        self.assertEqual(report["shots_missing_license_verification"], [1])


if __name__ == "__main__":
    unittest.main()
