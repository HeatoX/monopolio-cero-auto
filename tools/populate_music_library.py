"""Script de curación y migración masiva del Banco Musical para Monopolio Cero.
Clasifica +80 pistas instrumentales sin copyright en 7 categorías cinematográficas y genera catalog.json.
"""

import os
import shutil
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB_DIR = ROOT / "assets" / "music_library"
KID_DIR = Path(r"C:\Users\PABLO\Desktop\CANALYOUTUBE\KidStoryBot\assets\music")

CATEGORIES = [
    "tension_suspense",
    "investigation_mystery",
    "tech_cyber_power",
    "power_rise_luxury",
    "climax_crisis_fall",
    "aftermath_reflection",
    "shorts_dynamic"
]

# Definición del mapeo de pistas
# Formato: (categoria, nuevo_nombre_archivo, fuente, tags, descripcion)
TRACK_MAPPINGS = [
    # ==========================================
    # 1. TENSION & SUSPENSE
    # ==========================================
    ("tension_suspense", "tension_ossuary_resolve.mp3", LIB_DIR / "tension_ossuary_resolve.mp3", 
     ["dark_pulse", "bass_drone", "cold_open"], "Tensión opresiva con sub-graves lentos, ideal para el inicio de una crisis"),
    ("tension_suspense", "tension_ossuary_words.mp3", LIB_DIR / "tension_ossuary_words.mp3", 
     ["mystery_pulse", "atmosphere", "secrets"], "Atmósfera inquietante con cuerdas sintéticas y pulsaciones constantes"),
    ("tension_suspense", "tension_noir_drone.mp3", LIB_DIR / "tension_noir_drone.mp3", 
     ["drone", "noir", "slow_burn"], "Textura drone oscura de fondo para momentos de sospecha corporativa"),
    ("tension_suspense", "tension_piano_horror.mp3", KID_DIR / "misterio" / "misterio_671_piano_horror.mp3", 
     ["piano_noir", "chilling", "treason"], "Notas de piano desconcertantes y silencios tensos; traición o fraude"),
    ("tension_suspense", "tension_fright_night.mp3", KID_DIR / "misterio" / "misterio_871_fright_night.mp3", 
     ["suspense", "ticking", "danger"], "Pulso rítmico amenazante de peligro inminente"),
    ("tension_suspense", "tension_torn_threads.mp3", KID_DIR / "misterio" / "misterio_73_torn_threads.mp3", 
     ["strings_dark", "slow_dread", "corporate_noir"], "Cuerdas agudas y atmósfera de conspiración en salas de juntas"),
    ("tension_suspense", "tension_delirium_noir.mp3", KID_DIR / "misterio" / "misterio_605_delirium.mp3", 
     ["ambient_noir", "corruption", "deep_dark"], "Largo desarrollo oscuro para tramas complejas de lavado y secretos"),
    ("tension_suspense", "tension_dark_pulse.mp3", KID_DIR / "misterio" / "misterio_612_selpan.mp3", 
     ["rhythmic_tension", "undercover", "investigation"], "Ritmo bajo y constante de vigilancia y espionaje"),
    ("tension_suspense", "tension_deep_shadows.mp3", KID_DIR / "misterio" / "misterio_633_xanthos.mp3", 
     ["cinematic_dark", "shadow_monopoly", "cold"], "Textura profunda de monopolios ocultos operando en las sombras"),
    ("tension_suspense", "tension_conspiracy_dossier.mp3", KID_DIR / "misterio" / "misterio_625_fragments_of_bangkok.mp3", 
     ["intrigue", "dossier", "foreign_market"], "Misterio geopolítico y contratos en el extranjero"),
    ("tension_suspense", "tension_sub_drone.mp3", KID_DIR / "misterio" / "misterio_564_goats.mp3", 
     ["sub_bass", "dread", "pressure"], "Frecuencias sub-bajas que generan incomodidad psicológica"),
    ("tension_suspense", "tension_silent_descent.mp3", KID_DIR / "motivacion" / "motivacion_614_silent_descent.mp3", 
     ["slow_descent", "melancholy_tension", "inevitable"], "Descenso lento e inevitable hacia el punto sin retorno"),
    ("tension_suspense", "tension_night_stalker.mp3", KID_DIR / "motivacion" / "motivacion_892_vampires_in_the_city.mp3", 
     ["urban_noir", "predator", "hostile_takeover"], "Caza corporativa, fusiones hostiles y acecho en el mercado"),

    # ==========================================
    # 2. INVESTIGATION & MYSTERY
    # ==========================================
    ("investigation_mystery", "investigation_relent.mp3", LIB_DIR / "investigation_relent.mp3", 
     ["analytical", "forensic", "clockwork"], "Sonido metódico de investigación forense y auditoría contable"),
    ("investigation_mystery", "investigation_deep_haze.mp3", LIB_DIR / "deep_haze.mp3", 
     ["haze", "uncertainty", "hidden_books"], "Niebla financiera y libros de contabilidad alterados"),
    ("investigation_mystery", "investigation_fallen_asper.mp3", KID_DIR / "ciencia" / "ciencia_565_fallen_asper.mp3", 
     ["documentary_cords", "unraveling", "evidence"], "Desenmarañando pruebas documentales y testimonios clave"),
    ("investigation_mystery", "investigation_voxscape_drone.mp3", KID_DIR / "ciencia" / "ciencia_571_voxscape.mp3", 
     ["ethereal", "classified", "whistleblower"], "Ambiente para filtraciones de documentos y gargantas profundas"),
    ("investigation_mystery", "investigation_vast_depths.mp3", KID_DIR / "ciencia" / "ciencia_184_vastness.mp3", 
     ["vastness", "global_scale", "cartel"], "Magnitud astronómica de un cartel internacional"),
    ("investigation_mystery", "investigation_echoes_of_truth.mp3", KID_DIR / "ciencia" / "ciencia_188_echoes.mp3", 
     ["echoes", "discovery", "leaks"], "Ecos de verdades incómodas saliendo a la luz"),
    ("investigation_mystery", "investigation_feedback_wire.mp3", KID_DIR / "ciencia" / "ciencia_588_feedback_dreams.mp3", 
     ["wiretap", "surveillance", "inquiry"], "Intervenciones telefónicas y grabaciones secretas"),
    ("investigation_mystery", "investigation_forensic_audit.mp3", KID_DIR / "ciencia" / "ciencia_615_tapis.mp3", 
     ["analytical", "numbers", "shell_companies"], "Rastreo de empresas fantasma y paraísos fiscales"),
    ("investigation_mystery", "investigation_deep_space.mp3", KID_DIR / "ciencia_jellyfish_space.mp3", 
     ["space_monopoly", "strategic", "megastructure"], "Estrategia fría a escala macroeconómica global"),
    ("investigation_mystery", "investigation_hidden_vault.mp3", KID_DIR / "ciencia" / "ciencia_138_forest_treasure.mp3", 
     ["vault", "patents", "intellectual_property"], "Cajas fuertes, patentes confiscadas y secretos industriales"),
    ("investigation_mystery", "investigation_quiet_secrets.mp3", KID_DIR / "ciencia" / "ciencia_139_spirit_in_the_woods.mp3", 
     ["whispers", "backdoor_deal", "pact"], "Pactos a puerta cerrada y acuerdos de no divulgación"),

    # ==========================================
    # 3. TECH, CYBER & POWER
    # ==========================================
    ("tech_cyber_power", "tech_crypto_ambient.mp3", LIB_DIR / "tech_crypto_ambient.mp3", 
     ["crypto", "blockchain", "silicon"], "Pulsos electrónicos sofisticados de silicio y blockchain"),
    ("tech_cyber_power", "tech_cyberpunk_city.mp3", KID_DIR / "tecnologia" / "tecnologia_140_cyberpunk_city.mp3", 
     ["cyberpunk", "big_tech", "microchips"], "Big Tech, chips de litografía ultravioleta extrema y Silicon Valley"),
    ("tech_cyber_power", "tech_digital_lemonade.mp3", KID_DIR / "tecnologia_digital_lemonade.mp3", 
     ["algorithm", "ai_boom", "high_frequency"], "Algoritmos de Wall Street, IA generativa y trading de alta frecuencia"),
    ("tech_cyber_power", "tech_digital_clouds.mp3", KID_DIR / "tecnologia" / "tecnologia_175_digital_clouds.mp3", 
     ["cloud_datacenter", "hyperscalers", "infrastructure"], "Servidores en la nube, centros de datos y redes globales"),
    ("tech_cyber_power", "tech_sonor_precision.mp3", KID_DIR / "tecnologia" / "tecnologia_570_sonor_2.mp3", 
     ["precision", "semiconductors", "nano"], "Ingeniería de precisión nanométrica y salas limpias"),
    ("tech_cyber_power", "tech_opalescent_future.mp3", KID_DIR / "tecnologia" / "tecnologia_593_opalescent.mp3", 
     ["futuristic", "quantum", "patents"], "Computación cuántica y monopolio de la propiedad intelectual"),
    ("tech_cyber_power", "tech_algorithmic_focus.mp3", KID_DIR / "tecnologia" / "tecnologia_568_focus_on_yourself.mp3", 
     ["datacenter_drone", "ai_network", "compute"], "Entrenamiento de supercomputadoras y consumo de energía"),
    ("tech_cyber_power", "tech_autofahren_grid.mp3", KID_DIR / "tecnologia" / "tecnologia_770_autofahren.mp3", 
     ["grid", "industrial_power", "uranium_reactors"], "Reactores nucleares, redes eléctricas y plantas automatizadas"),
    ("tech_cyber_power", "tech_cyber_haze.mp3", KID_DIR / "tecnologia" / "tecnologia_132_hazy_after_hours.mp3", 
     ["hackers", "zero_day", "cyberwar"], "Ciberguerra comercial y espionaje entre superpotencias"),
    ("tech_cyber_power", "tech_electronic_fest.mp3", KID_DIR / "tecnologia" / "tecnologia_124_techno_fest_vibes.mp3", 
     ["silicon_valley", "startup_hype", "venture_capital"], "La euforia de Silicon Valley y billones de capital de riesgo"),
    ("tech_cyber_power", "tech_digital_depths.mp3", KID_DIR / "tecnologia" / "tecnologia_584_rest_now.mp3", 
     ["dark_web", "encrypted", "shadow_data"], "Datos cifrados, telecomunicaciones de fibra óptica y satélites"),

    # ==========================================
    # 4. POWER, RISE & LUXURY
    # ==========================================
    ("power_rise_luxury", "power_ley_del_poder.mp3", KID_DIR / "motivacion_ley_del_poder.mp3", 
     ["48_laws", "ruthless", "machiavellian"], "Poder maquiavélico puro y dominación total de un mercado"),
    ("power_rise_luxury", "power_fuerza_epica.mp3", KID_DIR / "motivacion_fuerza_epica.mp3", 
     ["epic_brass", "expansion", "empire_building"], "Metales triunfantes y marcha de conquista comercial"),
    ("power_rise_luxury", "power_heroic_age.mp3", KID_DIR / "motivacion_heroic_age.mp3", 
     ["gilded_age", "industrial_titans", "magnates"], "Magnates de la era dorada: Rockefeller, Morgan, Vanderbilt"),
    ("power_rise_luxury", "power_dark_empire.mp3", KID_DIR / "motivacion_resiliencia_oscura.mp3", 
     ["dark_capitalism", "iron_fist", "monopoly"], "Monopolio implacable aplastando a cualquier competidor"),
    ("power_rise_luxury", "power_driving_ambition.mp3", KID_DIR / "motivacion" / "motivacion_32_driving_ambition.mp3", 
     ["ambition", "wall_street", "ipo"], "La ambición desmedida de salir a bolsa y dominar el planeta"),
    ("power_rise_luxury", "power_billion_dollar_dream.mp3", KID_DIR / "motivacion" / "motivacion_31_dreaming_big.mp3", 
     ["billionaires", "luxury", "private_jets"], "El estilo de vida de los ultrarricos y los paraísos privados"),
    ("power_rise_luxury", "power_new_dynasty.mp3", KID_DIR / "motivacion" / "motivacion_543_a_new_life.mp3", 
     ["dynasty", "succession", "family_office"], "Dinastías familiares, herencias billonarias y fideicomisos"),
    ("power_rise_luxury", "power_the_rise.mp3", KID_DIR / "motivacion" / "motivacion_79_the_journey.mp3", 
     ["ascent", "climbing_top", "success"], "El vertiginoso ascenso desde un garaje hasta una corporación trillonaria"),
    ("power_rise_luxury", "power_conquering_markets.mp3", KID_DIR / "motivacion" / "motivacion_606_drawing_the_sky.mp3", 
     ["global_expansion", "sovereignty", "megacorp"], "Megacorporaciones más ricas y poderosas que gobiernos enteros"),
    ("power_rise_luxury", "power_corporate_titan.mp3", KID_DIR / "motivacion" / "motivacion_1091_carry_on.mp3", 
     ["boardroom", "ceo_power", "influence"], "El poder de un CEO para cambiar el destino de una nación"),
    ("power_rise_luxury", "power_ruthless_growth.mp3", KID_DIR / "motivacion" / "motivacion_50_rought_and_ready.mp3", 
     ["aggressive", "cutthroat", "takeover"], "Crecimiento despiadado y canibalización de rivales"),

    # ==========================================
    # 5. CLIMAX, CRISIS & FALL
    # ==========================================
    ("climax_crisis_fall", "climax_volatile_reaction.mp3", LIB_DIR / "climax_volatile_reaction.mp3", 
     ["braams", "explosive", "market_crash"], "Explosión dramática, pánico bursátil y el estallido de la burbuja"),
    ("climax_crisis_fall", "climax_vertigo_fall.mp3", KID_DIR / "motivacion" / "motivacion_597_vertigo.mp3", 
     ["freefall", "bankruptcy", "margin_call"], "La caída libre de una acción, quiebra inminente y llamadas de margen"),
    ("climax_crisis_fall", "climax_epic_drums_heavy.mp3", KID_DIR / "misterio" / "misterio_678_epical_drums_03.mp3", 
     ["taiko_drums", "fury", "sec_raid"], "Baterías épicas atronadoras durante la redada del FBI o la SEC"),
    ("climax_crisis_fall", "climax_epic_drums_tribal.mp3", KID_DIR / "motivacion" / "motivacion_677_epical_drums_02.mp3", 
     ["war_drums", "hostile_battle", "proxy_fight"], "Guerra de poderes corporativa entre accionistas"),
    ("climax_crisis_fall", "climax_epic_drums_march.mp3", KID_DIR / "misterio" / "misterio_679_epical_drums_04.mp3", 
     ["doom_march", "reckoning", "trial"], "Marcha judicial hacia el banquillo de los acusados"),
    ("climax_crisis_fall", "climax_epic_drums_strike.mp3", KID_DIR / "misterio" / "misterio_676_epical_drums_01.mp3", 
     ["strike", "impact", "catastrophe"], "El momento exacto donde todo explota y se hace público"),
    ("climax_crisis_fall", "climax_epic_drums_thunder.mp3", KID_DIR / "motivacion" / "motivacion_680_epical_drums_05.mp3", 
     ["thunder", "lawsuits", "collapse"], "Lluvia de demandas multimillonarias y desplome total"),
    ("climax_crisis_fall", "climax_epic_drums_assault.mp3", KID_DIR / "motivacion" / "motivacion_686_epical_drums_06.mp3", 
     ["assault", "liquidation", "bank_run"], "Pánico bancario y liquidación forzada de activos"),
    ("climax_crisis_fall", "climax_the_crash.mp3", KID_DIR / "motivacion" / "motivacion_80_daredevil.mp3", 
     ["reckless", "gamble_lost", "implosion"], "La apuesta arriesgada que terminó en la peor catástrofe del sector"),
    ("climax_crisis_fall", "climax_game_over.mp3", KID_DIR / "misterio" / "misterio_76_epic_games.mp3", 
     ["game_over", "insolvency", "checkmate"], "Jaque mate financiero y cierre definitivo de operaciones"),
    ("climax_crisis_fall", "climax_fatal_blow.mp3", KID_DIR / "motivacion" / "motivacion_1068_ko.mp3", 
     ["knockout", "verdict", "guilty"], "Veredicto del jurado: culpable de todos los cargos"),

    # ==========================================
    # 6. AFTERMATH & REFLECTION
    # ==========================================
    ("aftermath_reflection", "aftermath_piano_contemplativo.mp3", KID_DIR / "viajes_piano_contemplativo.mp3", 
     ["master_piano", "solo_piano", "haunting"], "Obra maestra de piano solo contemplativo; reflexiones éticas y desenlaces"),
    ("aftermath_reflection", "aftermath_cattails_reflection.mp3", KID_DIR / "viajes_slow_travel_cattails.mp3", 
     ["acoustic_melancholy", "aftermath", "human_cost"], "El costo humano del progreso y las ruinas del imperio"),
    ("aftermath_reflection", "aftermath_carefree_irony.mp3", KID_DIR / "viajes_carefree_acustico.mp3", 
     ["ironic_acoustic", "settlement", "golden_parachute"], "Paracaídas dorados y cómo los culpables salieron impunes"),
    ("aftermath_reflection", "aftermath_acoustic_requiem.mp3", KID_DIR / "viajes_guitarra_acustica.mp3", 
     ["guitar_requiem", "memorial", "historical_record"], "Réquiem acústico para el cierre de un caso histórico"),
    ("aftermath_reflection", "aftermath_valley_sunset.mp3", KID_DIR / "ciencia" / "ciencia_127_valley_sunset.mp3", 
     ["sunset", "new_era", "transition"], "El fin de una era y el nacimiento de un nuevo orden mundial"),
    ("aftermath_reflection", "aftermath_meditation.mp3", KID_DIR / "ciencia" / "ciencia_441_meditation.mp3", 
     ["thought_provoking", "moral_question", "epilogue"], "¿Aprendió el mundo la lección? La pregunta final"),
    ("aftermath_reflection", "aftermath_serene_view.mp3", KID_DIR / "ciencia" / "ciencia_443_serene_view.mp3", 
     ["calm_ruins", "perspective", "legacy"], "El legado que dejaron las corporaciones caídas"),
    ("aftermath_reflection", "aftermath_forest_walk.mp3", KID_DIR / "ciencia" / "ciencia_607_forest_walk.mp3", 
     ["introspective", "nature_vs_industry", "quiet"], "Contraste entre la codicia industrial y la serenidad natural"),
    ("aftermath_reflection", "aftermath_sicilian_coffee.mp3", KID_DIR / "motivacion" / "motivacion_613_sicilian_coffee.mp3", 
     ["nostalgia", "old_money", "fading_glory"], "Gloria marchita y ancianos magnates en el retiro"),

    # ==========================================
    # 7. SHORTS DYNAMIC (Alto impacto 30-60s)
    # ==========================================
    ("shorts_dynamic", "short_power_punch_ley.mp3", KID_DIR / "motivacion_ley_del_poder.mp3", 
     ["short_hook", "quick_punch", "power"], "Arranque explosivo de 56s ideal para ganchos de Shorts sobre poder"),
    ("shorts_dynamic", "short_tech_cyberpunk.mp3", KID_DIR / "tecnologia" / "tecnologia_140_cyberpunk_city.mp3", 
     ["short_tech", "synth_drive", "fast_pace"], "Ritmo sintético dinámico para Shorts de Big Tech e IA"),
    ("shorts_dynamic", "short_drums_strike.mp3", KID_DIR / "misterio" / "misterio_676_epical_drums_01.mp3", 
     ["short_drums", "impact", "percussion"], "Percusión limpia que mantiene la retención al 100%"),
    ("shorts_dynamic", "short_drums_assault.mp3", KID_DIR / "motivacion" / "motivacion_686_epical_drums_06.mp3", 
     ["short_fast_drums", "urgency", "adrenaline"], "Adrenalina pura para Shorts de crisis o revelaciones"),
    ("shorts_dynamic", "short_fright_night_hook.mp3", KID_DIR / "misterio" / "misterio_871_fright_night.mp3", 
     ["short_hook", "mystery_pulse", "intrigue"], "Intriga inmediata en los primeros 3 segundos"),
    ("shorts_dynamic", "short_epic_games_trap.mp3", KID_DIR / "misterio" / "misterio_76_epic_games.mp3", 
     ["short_electronic", "corporate_game", "rivalry"], "Ritmo moderno para rivalidades comerciales (Coca vs Pepsi, Apple vs MS)"),
    ("shorts_dynamic", "short_daredevil_climb.mp3", KID_DIR / "motivacion" / "motivacion_80_daredevil.mp3", 
     ["short_drive", "audacity", "extreme_wealth"], "Audacia y apuestas financieras extremas"),
    ("shorts_dynamic", "short_digital_clouds_pulse.mp3", KID_DIR / "tecnologia" / "tecnologia_175_digital_clouds.mp3", 
     ["short_ambient_pulse", "data", "future"], "Pulso limpio para microchips, uranio y energía"),
    ("shorts_dynamic", "short_heroic_rise.mp3", KID_DIR / "music" / "motivacion_heroic_age.mp3", 
     ["short_grandeur", "monopoly_builder", "fortune"], "Construcción de fortunas históricas en 50 segundos"),
    ("shorts_dynamic", "short_torn_threads_noir.mp3", KID_DIR / "misterio" / "misterio_73_torn_threads.mp3", 
     ["short_noir", "dark_secrets", "scandal"], "Escándalos corporativos y fraudes en formato vertical"),
    ("shorts_dynamic", "short_uplifting_bass_flow.mp3", KID_DIR / "tecnologia" / "tecnologia_726_uplifting_bass.mp3", 
     ["short_bass", "groove", "business_model"], "Explicación ágil de modelos de negocio monopólicos"),
    ("shorts_dynamic", "short_sports_highlights_drive.mp3", KID_DIR / "motivacion" / "motivacion_51_sports_highlights.mp3", 
     ["short_energy", "rapid_cuts", "hype"], "Energía veloz para montajes de ritmo acelerado"),
]


def probe_duration(filepath: Path) -> float:
    try:
        cmd = [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(filepath)
        ]
        res = subprocess.check_output(cmd, text=True).strip()
        return round(float(res), 2)
    except Exception:
        return 0.0


def main():
    print(f"🚀 Iniciando estructuración del Gran Catálogo Musical en: {LIB_DIR}")
    catalog = []
    copied_count = 0

    for cat in CATEGORIES:
        (LIB_DIR / cat).mkdir(parents=True, exist_ok=True)

    for cat, new_name, src_path, tags, desc in TRACK_MAPPINGS:
        if not src_path.exists():
            # Intentar buscar en raíz de KidStoryBot si no estaba en la subcarpeta exacta
            alt_src = KID_DIR / src_path.name
            if alt_src.exists():
                src_path = alt_src
            else:
                # Buscar en subcarpetas de KidStoryBot
                found = list(KID_DIR.rglob(src_path.name))
                if found:
                    src_path = found[0]
                else:
                    print(f"⚠️ [WARN]: Pista no encontrada: {src_path.name}")
                    continue

        dest_file = LIB_DIR / cat / new_name

        # Copiar si no existe o si es diferente
        if not dest_file.exists() or dest_file.stat().st_size == 0:
            shutil.copy2(src_path, dest_file)
            copied_count += 1

        dur = probe_duration(dest_file)
        mb = round(dest_file.stat().st_size / (1024 * 1024), 2)

        entry = {
            "id": dest_file.stem,
            "filename": dest_file.name,
            "category": cat,
            "title": new_name.replace(".mp3", "").replace("_", " ").title(),
            "relative_path": f"{cat}/{dest_file.name}",
            "full_path": str(dest_file),
            "duration_sec": dur,
            "duration_formatted": f"{int(dur // 60)}:{int(dur % 60):02d}",
            "filesize_mb": mb,
            "tags": tags,
            "description": desc
        }
        catalog.append(entry)

    # Guardar catalog.json
    catalog_path = LIB_DIR / "catalog.json"
    with open(catalog_path, "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)

    print(f"✅ ¡Catálogo generado exitosamente!")
    print(f"🎵 Total de pistas indexadas: {len(catalog)}")
    print(f"📁 Pistas copiadas / verificadas: {copied_count}")
    
    # Resumen por categoría
    from collections import Counter
    counts = Counter(item["category"] for item in catalog)
    for c, n in counts.items():
        print(f"   - {c}: {n} pistas")


if __name__ == "__main__":
    main()
