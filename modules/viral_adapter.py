"""Motor de Tropicalización Forense Internacional y Ecosistema 1-a-5 (viral_adapter.py).

Implementa la fusión estratégica de @MONOPOLIOCERO con los gigantes globales del documental faceless
(@fern-tv, @Simplicissimus, @LEMMiNO, @Trash, @Feldup, @McSkyz) con Escudo Anti-Delirio en 4 Capas:

1. EXTRACCIÓN DE ESQUELETO DE RETENCIÓN (vía yt-dlp):
   Extrae título, metadatos y transcripción de cualquier video viral extranjero (francés, alemán, inglés, italiano)
   y deconstruye su curva de dopamina (Cold Open, Giros de Guion, Clímax Forense) sin copiar jamás su metraje.
2. ANCLAJE FÁCTICO REAL (Escudo Anti-Delirio):
   Antes de redactar una sola línea o descargar una foto, ancla el tema contra la API oficial de Wikipedia
   (en.wikipedia.org / es.wikipedia.org) mediante smart_visual_director.py para bloquear nombres, fechas,
   cifras y fotografías 100% reales del caso.
3. GENERADOR DE ECOSISTEMA 1-A-5:
   A partir de 1 gran investigación maestra (12-15 min), extrae automáticamente 4 sub-casos magnéticos para Shorts
   (34-38s con Bucle Infinito Sintáctico) que alimentan el tráfico cruzado hacia el documental largo.
"""

import os
import sys
import re
import json
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parents[1]
ECOSYSTEM_DIR = ROOT / "brain" / "ecosistemas_1_a_5"
ECOSYSTEM_DIR.mkdir(parents=True, exist_ok=True)


def get_s_tier_cases() -> List[Dict[str, Any]]:
    """Retorna los casos S-Tier pre-certificados (Poder Oscuro + Misterio Forense) con 0% riesgo de delirio."""
    from modules.topic_catalog import CATALOG_TOPICS
    s_tier = [t for t in CATALOG_TOPICS if t.get("tier") == "S_TIER_VIRAL"]
    return s_tier or CATALOG_TOPICS[:12]


def extract_youtube_transcript_and_meta(youtube_url: str) -> Dict[str, Any]:
    """Extrae título, canal, descripción y subtítulos/transcripción de un video de YouTube en cualquier idioma."""
    temp_dir = ECOSYSTEM_DIR / "_yt_temp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    for old_f in temp_dir.glob("*"):
        old_f.unlink(missing_ok=True)

    print(f"🔎 [Viral Adapter]: Extrayendo radiografía y transcripción de: {youtube_url}")
    meta_cmd = [
        sys.executable, "-m", "yt_dlp",
        "--dump-single-json",
        "--no-warnings",
        "--skip-download",
        youtube_url
    ]
    title = ""
    channel = ""
    description = ""
    duration = 0
    try:
        r = subprocess.run(meta_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=35)
        if r.returncode == 0 and r.stdout.strip():
            info = json.loads(r.stdout.strip().splitlines()[-1])
            title = info.get("title", "")
            channel = info.get("uploader") or info.get("channel") or ""
            description = (info.get("description") or "")[:1500]
            duration = int(info.get("duration") or 0)
    except Exception as e:
        print(f"[viral_adapter] Aviso extrayendo JSON de yt-dlp: {e}")

    # Intentar descargar subtítulos automáticos o manuales (en, es, fr, de, it)
    sub_cmd = [
        sys.executable, "-m", "yt_dlp",
        "--skip-download",
        "--write-subs",
        "--write-auto-subs",
        "--sub-langs", "es,en,fr,de,it,pt",
        "--sub-format", "vtt",
        "-o", str(temp_dir / "sub.%(ext)s"),
        youtube_url
    ]
    transcript_text = ""
    try:
        subprocess.run(sub_cmd, capture_output=True, text=True, timeout=45)
        vtt_files = sorted(temp_dir.glob("*.vtt"), key=lambda p: p.stat().st_size, reverse=True)
        if vtt_files:
            raw_vtt = vtt_files[0].read_text(encoding="utf-8", errors="replace")
            lines = []
            seen_line = ""
            for line in raw_vtt.splitlines():
                l_str = line.strip()
                if not l_str or l_str.startswith("WEBVTT") or "-->" in l_str or l_str.startswith("Kind:") or l_str.startswith("Language:"):
                    continue
                clean_l = re.sub(r"<[^>]+>", "", l_str).strip()
                if clean_l and clean_l != seen_line:
                    lines.append(clean_l)
                    seen_line = clean_l
            transcript_text = " ".join(lines)[:18000]
    except Exception as e:
        print(f"[viral_adapter] Aviso extrayendo subtítulos VTT: {e}")

    return {
        "url": youtube_url,
        "original_title": title,
        "original_channel": channel,
        "duration_sec": duration,
        "description": description,
        "transcript": transcript_text,
    }


def build_1_to_5_ecosystem_blueprint(topic_or_url: str) -> Dict[str, Any]:
    """Construye el plano maestro del Ecosistema 1-a-5 con Escudo Forense Anti-Delirio:
    - 1 Tema Maestro para Documental Largo (12-15 min)
    - 4 Sub-Ángulos para YouTube Shorts (35-38s con Bucle Infinito)
    - Ficha de Entidades y Wikipedia verificadas para que imágenes y videos sean 100% reales del tema."""
    from modules.script import generate_gemini_content, safe_json_loads
    from modules.smart_visual_director import resolve_topic_visual_brief, fetch_verified_topic_dossier

    is_url = topic_or_url.strip().startswith("http://") or topic_or_url.strip().startswith("https://")
    source_info = {}
    base_topic_hint = topic_or_url.strip()

    if is_url:
        source_info = extract_youtube_transcript_and_meta(topic_or_url.strip())
        base_topic_hint = source_info.get("original_title") or topic_or_url

    # PASO 1: Anclaje Fáctico Real en Wikipedia (Escudo Anti-Delirio)
    visual_brief = resolve_topic_visual_brief(base_topic_hint)
    ground_truth_dossier = fetch_verified_topic_dossier(base_topic_hint)
    entities = visual_brief.get("entities", [])
    wiki_targets = visual_brief.get("wiki_targets", [])

    print(f"🛡️ [Escudo Anti-Delirio]: Entidades bloqueadas -> {entities} | Wikipedia -> {wiki_targets}")

    source_context = ""
    if is_url and source_info:
        source_context = f"""
FUENTE INTERNACIONAL DE REFERENCIA:
- Título Original: {source_info.get('original_title')}
- Canal Original: {source_info.get('original_channel')}
- Descripción: {source_info.get('description')[:600]}
- Extracto de Transcripción Original (para mapear el Esqueleto de Retención):
{source_info.get('transcript')[:8000]}
"""

    prompt = f"""Eres el Director Editorial Senior de 'MONOPOLIO CERO' (fusión de @MONOPOLIOCERO con @fern-tv, @Simplicissimus, @LEMMiNO y @Trash).
Diseña un ECOSISTEMA 1-A-5 COMPLETO (1 Documental Largo Maestro + 4 Shorts Satélite en Bucle Infinito) sobre este caso real:
TEMA / FUENTE: '{base_topic_hint}'
ENTIDADES REALES OBLIGATORIAS: {', '.join(entities)}
{ground_truth_dossier}
{source_context}

REGLAS INQUEBRANTABLES DE CALIDAD Y ANTI-DELIRIO:
1. CERO INVENCIÓN: Todos los nombres propios, fechas, montos en dólares y sucesos deben pertenecer 100% al caso real de {', '.join(entities)}.
2. FUSIÓN PODER OSCURO + MISTERIO FORENSE: El ángulo siempre conecta un misterio fascinante, golpe imposible, sabotaje o crimen real con el poder financiero, corporativo o estatal detrás.
3. MINIATURA CTR 10%+ (REGLA DE LOS 3 ELEMENTOS):
   - El texto de la miniatura ('thumbnail_punchlines_es') DEBE tener MÁXIMO 2 O 3 PALABRAS GIGANTES que NO repitan el título del video (ej: "100% IMPUNES", "FALLÓ POR 5 LETRAS", "NADIE LOS TOCA", "EL PACTO SECRETO").
4. ECOSISTEMA 1-A-5 (4 SHORTS SATÉLITE QUE ALIMENTAN AL VIDEO LARGO):
   - Cada uno de los 4 Shorts debe atacar un micro-misterio o ángulo distinto del mismo caso (para no repetir el mismo Short 4 veces) y terminar en Bucle Infinito (PROHIBIDO decir "Suscríbete").

Responde ÚNICAMENTE en formato JSON válido:
{{
  "canonical_case_name": "Nombre canónico del caso y entidad principal",
  "verified_entities": {json.dumps(entities, ensure_ascii=False)},
  "verified_wiki_targets": {json.dumps(wiki_targets, ensure_ascii=False)},
  "retention_skeleton": {{
    "cold_open_incident": "El segundo exacto de máxima tensión con el que abre el documental (0:00 - 1:15)",
    "plot_twist_1": "Primer giro inesperado de la investigación (minuto 3:30)",
    "forensic_proof": "La prueba documental, técnica o financiera más demoledora (minuto 7:30)",
    "climax_revelation": "El desenlace real y su consecuencia hoy (minuto 11:00)"
  }},
  "master_long_video": {{
    "title_es": "Título magnético de alto CTR en español (estilo @fern-tv / @Simplicissimus / @MagnatesMedia, sin emojis)",
    "title_en": "High-CTR English documentary title",
    "thumbnail_punchlines_es": {{
      "var_a": ["MÁXIMO 2-3 PALABRAS QUE NO REPITAN EL TÍTULO"],
      "var_b": ["MÁXIMO 2-3 PALABRAS DE TENSIÓN O CIFRA"],
      "var_c": ["MÁXIMO 2-3 PALABRAS DE PODER OCULTO"]
    }},
    "thumbnail_visual_concept": "Descripción de los 3 elementos de la miniatura: Rostro humano protagonista + Evidencia física + 2-3 palabras en zona segura izquierda"
  }},
  "satellite_shorts": [
    {{
      "day": "Día 1 (Pre-Lanzamiento)",
      "short_topic_title": "Título específico del Short 1 (con el nombre real de la entidad/caso + dato de shock)",
      "angle": "La Paradoja o el Error Fatal que Desató Todo",
      "opening_first_3s": "Primera frase exacta (0-3s)",
      "call_to_debate_ending": "Última frase con enigma sin resolver o pregunta provocadora que invita a comentar (ej: 'El botín jamás apareció. ¿Crees que siguen escondidos o ya se los gastó? Deja tu teoría en los comentarios.')"
    }},
    {{
      "day": "Día 2 (Lanzamiento del Largo - Embudo Directo)",
      "short_topic_title": "Título específico del Short 2 (con el nombre real de la entidad/caso + mecanismo oculto)",
      "angle": "El Mecanismo Técnico o Forense del Golpe",
      "opening_first_3s": "Primera frase exacta (0-3s)",
      "infinite_loop_ending": "Cierre en clímax que invita a tocar el Video Relacionado de abajo"
    }},
    {{
      "day": "Día 4 (Post-Lanzamiento)",
      "short_topic_title": "Título específico del Short 3 (con el nombre real de la entidad/caso + cifra récord)",
      "angle": "La Cifra Multimillonaria y Quién Ganó Realmente",
      "opening_first_3s": "Primera frase exacta (0-3s)",
      "call_to_debate_ending": "Cierre con pregunta de dilema o enigma que dispara el debate en comentarios"
    }},
    {{
      "day": "Día 6 (Cierre de Ola)",
      "short_topic_title": "Título específico del Short 4 (con el nombre real de la entidad/caso + consecuencia actual)",
      "angle": "La Prueba que Intentaron Borrar",
      "opening_first_3s": "Primera frase exacta (0-3s)",
      "call_to_debate_ending": "Cierre con pregunta de dilema o enigma que dispara el debate en comentarios"
    }}
  ]
}}"""

    resp = generate_gemini_content(contents=prompt, json_mode=True, temperature=0.35, timeout=60.0)
    blueprint = safe_json_loads(resp.text)

    slug = re.sub(r"[^a-z0-9]+", "-", base_topic_hint.lower()).strip("-")[:45]
    out_file = ECOSYSTEM_DIR / f"{datetime.now().strftime('%Y-%m-%d')}_{slug}_ecosystem.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(blueprint, f, ensure_ascii=False, indent=2)

    print(f"✅ [Viral Adapter]: Ecosistema 1-a-5 guardado en: {out_file}")
    return blueprint


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Motor de Tropicalización Forense y Ecosistema 1-a-5 de Monopolio Cero")
    parser.add_argument("--list", action="store_true", help="Lista los 12 casos S-Tier pre-certificados")
    parser.add_argument("--case", type=int, help="Selecciona un caso S-Tier por número (1-12)")
    parser.add_argument("--url", type=str, help="URL de YouTube extranjero (@fern-tv, @Simplicissimus, @LEMMiNO, etc.) o tema")
    parser.add_argument("--produce-short", action="store_true", help="Produce inmediatamente el Short #1 del caso seleccionado")
    args = parser.parse_args()

    cases = get_s_tier_cases()
    if args.list or (not args.case and not args.url):
        print("\n" + "=" * 78)
        print("🏆 BÓVEDA S-TIER PRE-CERTIFICADA (PODER OSCURO + MISTERIO FORENSE — 0% DELIRIO)")
        print("=" * 78)
        for idx, c in enumerate(cases, 1):
            print(f"  [{idx:02d}] {c['title_es']}")
            print(f"       Entidad Real: {c['entity']} | Gancho Short: {c.get('short_hook', '')[:75]}...")
        print("=" * 78)
        print("Uso rápido:")
        print("  python -m modules.viral_adapter --case 1                (Genera el plano Ecosistema 1-a-5)")
        print("  python -m modules.viral_adapter --case 1 --produce-short (Produce además el Short viral en ES/EN)")
        print("  python -m modules.viral_adapter --url https://youtube.com/watch?v=... (Tropicaliza video extranjero)")
        sys.exit(0)

    target = args.url
    if args.case:
        idx = max(1, min(len(cases), args.case)) - 1
        target = cases[idx]["title_es"]
        print(f"🎯 Caso S-Tier #{args.case} seleccionado: {target}")

    bp = build_1_to_5_ecosystem_blueprint(target)
    long_v = bp.get("master_long_video", {})
    print("\n📽️  DOCUMENTAL LARGO MAESTRO:")
    print(f"   Título ES : {long_v.get('title_es')}")
    print(f"   Miniaturas: {long_v.get('thumbnail_punchlines_es')}")
    print("\n⚡ 4 SHORTS SATÉLITE (BUCLE INFINITO):")
    for s in bp.get("satellite_shorts", []):
        print(f"   - [{s.get('day')}] {s.get('short_topic_title')}")
        print(f"     Inicio (0-3s): {s.get('opening_first_3s')}")
        print(f"     Bucle Final  : {s.get('infinite_loop_ending')}")

    if args.produce_short:
        shorts_list = bp.get("satellite_shorts", [])
        short_title = shorts_list[0].get("short_topic_title") if shorts_list else target
        print(f"\n🚀 Iniciando producción del Short #1 con Escudo Anti-Delirio: '{short_title}'...")
        from modules.shorts_pro_engine import produce_dual_pro_shorts
        produce_dual_pro_shorts(short_title, langs=["es"])
