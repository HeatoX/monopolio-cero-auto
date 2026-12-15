"""Director Musical Inteligente para Monopolio Cero.
Orquesta la banda sonora para documentales largos y Shorts:
- Selección temática contextual basada en el título y guion.
- Rotación inteligente sin repetición consecutiva (historial persistente).
- Arquitectura en 4 actos dramáticos (MagnatesMedia) para documentales.
- Pistas de alto impacto rítmico para Shorts verticales.
"""

import json
import os
import random
import re
import subprocess
import sys
from pathlib import Path
from typing import Optional, List, Dict

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parents[1]
LIB_DIR = ROOT / "assets" / "music_library"
CATALOG_FILE = LIB_DIR / "catalog.json"
HISTORY_FILE = ROOT / "config" / "music_history.json"

CATEGORIES = [
    "tension_suspense",
    "investigation_mystery",
    "tech_cyber_power",
    "power_rise_luxury",
    "climax_crisis_fall",
    "aftermath_reflection",
    "shorts_dynamic"
]

# Diccionario semántico de temas cinematográficos
THEME_KEYWORDS = {
    "tech_cyber_power": [
        "microsoft", "apple", "google", "amazon", "meta", "nvidia", "intel", "asml", "tsmc",
        "chip", "microchip", "semiconductor", "silicio", "litografia", "ia", "inteligencia artificial",
        "algoritmo", "supercomputadora", "datacenter", "nube", "servidor", "uranio", "nuclear",
        "reactor", "three mile island", "constellation", "ciber", "software", "red electrica",
        "red", "fibra", "computacion", "robot", "tech", "tecnologia", "crypto", "bitcoin",
        "plataforma", "cuantica", "energia", "planta nuclear", "turbina", "megavatios"
    ],
    "power_rise_luxury": [
        "rolex", "lujo", "diamante", "reloj", "imperio", "poder", "dinastia",
        "oro", "monopolio", "multimillonario", "billonario", "heredero", "familia",
        "rockefeller", "rothschild", "morgan", "vanderbilt", "titanes", "rey",
        "cartel", "conglomerado", "adquisicion", "fusion", "wall street", "fortuna",
        "conquista", "expansion", "banca", "dinero", "riqueza", "exclusivo"
    ],
    "climax_crisis_fall": [
        "fentanilo", "droga", "opioide", "insys", "subsys", "muerte", "crimen", "soborno",
        "receta", "dosis", "caida", "colapso", "quiebra", "bancarotta", "fraude", "estafa",
        "crisis", "catastrofe", "desplome", "sec", "fbi", "dea", "juicio", "carcel", "condena",
        "escandalo", "enron", "lehman", "madoff", "theranos", "panico", "ruina", "burbuja",
        "estallido", "perdida", "traicion", "fin", "destruccion"
    ],
    "investigation_mystery": [
        "secreto", "oculto", "misterio", "formula", "sabor", "quimica", "patente",
        "archivo", "dossier", "filtracion", "whistleblower", "conspiracion", "sociedad",
        "sombra", "invisible", "auditoria", "forense", "paraíso fiscal", "offshore",
        "pacto", "verdad", "engaño", "desaparicion", "enigma", "clasificado", "operacion"
    ],
    "tension_suspense": [
        "peligro", "amenaza", "alerta", "sospecha", "silencio", "tensión", "suspense",
        "miedo", "oscuro", "ilegal", "prohibido", "guerra", "espionaje", "sabotaje"
    ]
}


BANNED_TRACK_SUBSTRINGS = {
    "lemonade", "electronic_fest", "carefree_irony", "sicilian_coffee",
    "forest_walk", "cattails", "valley_sunset", "meditation",
    "sun_in_your_eyes", "zanarkand_forest", "moon_walk", "goats",
    "_quarantine",
    # Pistas inapropiadas para documentales serios (tribales, terror barato, videojuegos, relax/siesta)
    "tribal", "vampires", "fright_night", "horror", "epical_drums_01", "epical_drums_06",
    "clim_epical_drums", "game_over", "spiritual_moment", "rest_now",
    "fragments_of_bangkok", "delirium", "drums_assault",
    # Pistas de rock, metal, guitarra acústica feliz o dance-pop que rompen la atmósfera documental oscura
    "power_the_rise", "power_corporate_titan", "power_ruthless_growth",
    "power_billion_dollar_dream", "power_conquering_markets", "power_driving_ambition",
    "power_fuerza_epica", "power_heroic_age", "power_ley_del_poder", "power_new_dynasty",
    "power_dark_empire", "climax_the_crash", "climax_fatal_blow", "clim_i_wont_surrender",
    "climax_vertigo_fall", "climax_epic_drums", "short_digital_clouds", "short_heroic_rise",
    "short_drums_strike", "tech_sonor_precision", "tech_sonor_2", "tech_opalescent",
    "inve_deep_haze", "investigation_deep_haze", "tens_i_wont_surrender", "tens_vertigo"
}

# Lista blanca auditada acústicamente: 100% atmósfera oscura Fincher / HBO / LEMMiNO / Fern
VERIFIED_DARK_SHORTS_POOL = [
    "tech_crypto_ambient",
    "tech_algorithmic_focus",
    "tension_dark_pulse",
    "tension_deep_shadows",
    "tension_conspiracy_dossier",
    "tension_ossuary_resolve",
    "tension_ossuary_words",
    "investigation_forensic_audit",
    "investigation_quiet_secrets",
    "short_torn_threads_noir",
    "tension_torn_threads",
    "tension_sub_drone",
]


# Perfiles Temáticos Curados para Documentales de Élite (Estándar HBO / Discovery / MagnatesMedia)
DOCUMENTARY_PROFILES = {
    "corporate_retail": {
        "name": "Investigación Forense & Poder Corporativo",
        "keywords": [
            "blockbuster", "kodak", "sears", "toys r us", "nokia", "blackberry",
            "retail", "tienda", "streaming", "netflix", "quiebra", "imperio",
            "boeing", "airbus", "ferrari", "lamborghini", "luxottica", "phoebus"
        ],
        "acts": {
            "act1_tension": ["tension_dark_pulse", "tension_noir_drone", "tension_conspiracy_dossier", "tension_sub_drone"],
            "act2_rise": ["tech_crypto_ambient", "tension_deep_shadows", "tech_algorithmic_focus", "short_torn_threads_noir"],
            "act3_climax": ["tension_ossuary_resolve", "tension_ossuary_words", "climax_volatile_reaction", "investigation_forensic_audit"],
            "act4_aftermath": ["aftermath_piano_contemplativo", "aftermath_acoustic_requiem", "tension_silent_descent"]
        }
    },
    "high_tech_chips": {
        "name": "Guerra Tecnológica, Ciberespionaje & Sistemas",
        "keywords": [
            "asml", "tsmc", "nvidia", "intel", "chip", "semiconductor", "silicio",
            "ia", "algoritmo", "lazarus", "pegasus", "nso", "swift", "hacker",
            "reserva federal", "banglades", "bangladesh", "satoshi", "cicada", "blackrock", "aladdin"
        ],
        "acts": {
            "act1_tension": ["tech_crypto_ambient", "tension_dark_pulse", "tension_noir_drone"],
            "act2_rise": ["tech_algorithmic_focus", "tension_deep_shadows", "short_torn_threads_noir"],
            "act3_climax": ["tension_ossuary_resolve", "tension_ossuary_words", "investigation_forensic_audit"],
            "act4_aftermath": ["tension_silent_descent", "aftermath_piano_contemplativo"]
        }
    },
    "logistics_cartels": {
        "name": "Cárteles Globales, Geopolítica & Operaciones Ocultas",
        "keywords": [
            "maersk", "contenedores", "naviera", "puerto", "barco", "cartel", "cártel",
            "habitacion 39", "room 39", "corea del norte", "arkhipov", "submarino", "mh370"
        ],
        "acts": {
            "act1_tension": ["tension_sub_drone", "tension_dark_pulse", "tension_deep_shadows"],
            "act2_rise": ["tension_conspiracy_dossier", "tech_crypto_ambient", "investigation_voxscape_drone"],
            "act3_climax": ["tension_ossuary_words", "tension_ossuary_resolve", "climax_volatile_reaction"],
            "act4_aftermath": ["aftermath_acoustic_requiem", "aftermath_piano_contemplativo"]
        }
    },
    "pharma_financial_crime": {
        "name": "Crimen Corporativo, Atracos & Codicia Financiera",
        "keywords": [
            "insys", "fentanilo", "opioide", "purdue", "sackler", "dupont", "teflon",
            "enron", "madoff", "theranos", "robo", "amberes", "diamantes", "cooper", "sec", "fbi"
        ],
        "acts": {
            "act1_tension": ["tension_conspiracy_dossier", "tension_dark_pulse", "investigation_quiet_secrets"],
            "act2_rise": ["tech_crypto_ambient", "tension_deep_shadows", "investigation_forensic_audit"],
            "act3_climax": ["tension_ossuary_resolve", "tension_ossuary_words", "climax_volatile_reaction"],
            "act4_aftermath": ["aftermath_piano_contemplativo", "tension_silent_descent"]
        }
    },
    "luxury_dynasties": {
        "name": "Dinastías Financieras & Monopolios de Lujo",
        "keywords": [
            "rolex", "lujo", "diamante", "reloj", "dinastia", "rockefeller", "rothschild", "morgan", "lvmh"
        ],
        "acts": {
            "act1_tension": ["tension_deep_shadows", "tension_dark_pulse"],
            "act2_rise": ["tension_conspiracy_dossier", "tech_crypto_ambient", "investigation_voxscape_drone"],
            "act3_climax": ["tension_ossuary_resolve", "tension_ossuary_words"],
            "act4_aftermath": ["aftermath_piano_contemplativo", "aftermath_acoustic_requiem"]
        }
    }
}


def analyze_documentary_music_profile(topic_title: str, synopsis: str = "") -> dict:
    """Analista Musical Inteligente: analiza semánticamente el caso y devuelve el perfil sonoro óptimo."""
    if isinstance(topic_title, dict):
        topic_title = topic_title.get("title_es") or topic_title.get("title_en") or str(topic_title)
    text = f"{topic_title or ''} {synopsis or ''}".lower()
    
    best_profile_key = "corporate_retail"
    max_matches = -1
    
    for key, pdata in DOCUMENTARY_PROFILES.items():
        matches = 0
        for kw in pdata["keywords"]:
            if kw in text:
                matches += 2 if len(kw) > 4 else 1
        if matches > max_matches:
            max_matches = matches
            best_profile_key = key
            
    if max_matches <= 0:
        best_profile_key = "corporate_retail"
        
    return DOCUMENTARY_PROFILES[best_profile_key]


def load_catalog() -> list[dict]:
    """Carga el catálogo completo de pistas indexadas, filtrando rigurosamente cualquier pista inadecuada."""
    items = []
    if CATALOG_FILE.exists():
        try:
            with open(CATALOG_FILE, "r", encoding="utf-8") as f:
                raw_items = json.load(f)
                return [
                    t for t in raw_items
                    if not any(b in t.get("filename", "").lower() or b in t.get("id", "").lower() for b in BANNED_TRACK_SUBSTRINGS)
                ]
        except Exception as e:
            print(f"[MusicDirector] Error leyendo catalog.json: {e}")
    
    # Fallback: escanear directorios en vivo
    for cat in CATEGORIES:
        cat_dir = LIB_DIR / cat
        if cat_dir.exists():
            for p in cat_dir.glob("*.mp3"):
                if any(b in p.name.lower() or b in str(p).lower() for b in BANNED_TRACK_SUBSTRINGS):
                    continue
                items.append({
                    "id": p.stem,
                    "filename": p.name,
                    "category": cat,
                    "title": p.stem.replace("_", " ").title(),
                    "relative_path": f"{cat}/{p.name}",
                    "full_path": str(p),
                    "duration_sec": 180.0,
                    "tags": [cat],
                    "description": f"Pista instrumental para {cat}"
                })
    return items


def _load_history() -> list[dict]:
    """Carga el historial de canciones utilizadas en producciones previas."""
    if HISTORY_FILE.exists():
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []


def _save_history(history: list[dict]):
    """Guarda el historial actualizado."""
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history[-100:], f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[MusicDirector] Error guardando historial: {e}")


def record_track_usage(track_ids: list[str], video_id: str = "", video_type: str = "doc"):
    """Registra las pistas utilizadas en un video para evitar repeticiones inmediatas."""
    history = _load_history()
    import time
    entry = {
        "timestamp": time.time(),
        "video_id": video_id,
        "video_type": video_type,
        "tracks": track_ids
    }
    history.append(entry)
    _save_history(history)


def get_recent_used_track_ids(limit: int = 15) -> set[str]:
    """Obtiene el conjunto de IDs de pistas usadas recientemente."""
    history = _load_history()
    recent = set()
    for entry in reversed(history[-limit:]):
        for t in entry.get("tracks", []):
            recent.add(t)
    return recent


def detect_topic_primary_mood(topic_title: str) -> str:
    """Analiza semánticamente el título para determinar el género temático dominante."""
    if isinstance(topic_title, dict):
        topic_title = topic_title.get("title_es") or topic_title.get("title_en") or str(topic_title)
    title_lower = str(topic_title or "").lower()
    
    scores = {
        "tech_cyber_power": 0,
        "power_rise_luxury": 0,
        "climax_crisis_fall": 0,
        "investigation_mystery": 0,
        "tension_suspense": 0
    }
    
    for category, keywords in THEME_KEYWORDS.items():
        for kw in keywords:
            if re.search(r'\b' + re.escape(kw) + r'\b', title_lower):
                scores[category] += 2
            elif kw in title_lower:
                scores[category] += 1
                
    best_cat = max(scores, key=scores.get)
    if scores[best_cat] > 0:
        return best_cat
    
    # Default por defecto si no hay coincidencia explícita: tensión y suspense
    return "tension_suspense"


def select_best_track(category: str, exclude_ids: set[str] = None, preferred_ids: list[str] = None) -> Optional[Path]:
    """Selecciona la mejor pista de una categoría respetando prioridades temáticas y rotación anti-repetición."""
    catalog = load_catalog()
    cat_tracks = [t for t in catalog if t["category"] == category or (preferred_ids and t["id"] in preferred_ids)]
    
    if not cat_tracks:
        # Fallback a cualquier pista válida en disco
        cat_dir = LIB_DIR / category
        if cat_dir.exists():
            disk_mp3s = [p for p in cat_dir.glob("*.mp3") if not any(b in p.name.lower() for b in BANNED_TRACK_SUBSTRINGS)]
            if disk_mp3s:
                return disk_mp3s[0]
        return None

    exclude_ids = exclude_ids or set()
    recent_ids = get_recent_used_track_ids(limit=8)
    all_exclusions = exclude_ids | recent_ids
    
    # 1. Prioridad: Pistas explícitamente curadas por el Analista Musical para este acto
    if preferred_ids:
        # Intento A: Pista preferida que esté completamente fresca (no en historial reciente ni en este video)
        for pref in preferred_ids:
            cand = next((t for t in cat_tracks if t["id"] == pref and t["id"] not in all_exclusions), None)
            if cand:
                p = Path(cand["full_path"]) if Path(cand.get("full_path", "")).exists() else (LIB_DIR / cand["relative_path"])
                if p.exists():
                    return p
        # Intento B: Pista preferida que no esté en este video (aunque se haya usado recientemente)
        for pref in preferred_ids:
            cand = next((t for t in cat_tracks if t["id"] == pref and t["id"] not in exclude_ids), None)
            if cand:
                p = Path(cand["full_path"]) if Path(cand.get("full_path", "")).exists() else (LIB_DIR / cand["relative_path"])
                if p.exists():
                    return p

    # 2. Candidatos generales de la categoría que no se hayan usado recientemente
    fresh_candidates = [t for t in cat_tracks if t["id"] not in all_exclusions]
    if fresh_candidates:
        chosen = random.choice(fresh_candidates)
    else:
        soft_candidates = [t for t in cat_tracks if t["id"] not in exclude_ids]
        chosen = random.choice(soft_candidates) if soft_candidates else (random.choice(cat_tracks) if cat_tracks else None)
        
    if chosen:
        p = Path(chosen["full_path"]) if Path(chosen.get("full_path", "")).exists() else (LIB_DIR / chosen["relative_path"])
        if p.exists():
            return p

    # Fallback final a disco
    cat_dir = LIB_DIR / category
    if cat_dir.exists():
        disk = [p for p in cat_dir.glob("*.mp3") if not any(b in p.name.lower() for b in BANNED_TRACK_SUBSTRINGS)]
        if disk:
            return disk[0]
    return None


def get_soundtrack_for_short(topic_title: str = "", category_override: str = None, video_id: str = "") -> Path:
    """Selecciona y rota dinámicamente la banda sonora cinematográfica oscura (estilo Fincher / LEMMiNO / Fern) para un Short vertical.
    Usa exclusivamente la lista blanca auditada VERIFIED_DARK_SHORTS_POOL para prohibir guitarras alegres, rock o pop."""
    if isinstance(topic_title, dict):
        topic_title = topic_title.get("title_es") or topic_title.get("title_en") or str(topic_title)
    topic_title = str(topic_title or "")
    recent = get_recent_used_track_ids(limit=10)
    catalog = load_catalog()

    # Filtrar estrictamente por nuestra lista blanca auditada de pulsos oscuros de investigación
    verified_candidates = [t for t in catalog if t["id"] in VERIFIED_DARK_SHORTS_POOL]
    if not verified_candidates:
        verified_candidates = [t for t in catalog if t["category"] in ("tension_suspense", "investigation_mystery")]

    # Si el tema es ciber/banco/sistema, priorizar pulsos oscuros sintéticos (tech_crypto_ambient, tension_dark_pulse, tension_deep_shadows)
    t_low = topic_title.lower()
    if any(k in t_low for k in ("robo", "hacker", "lazarus", "swift", "reserva federal", "pegasus", "ciber", "banco", "blackrock", "aladdin")):
        cyber_dark = [t for t in verified_candidates if t["id"] in ("tech_crypto_ambient", "tension_dark_pulse", "tension_deep_shadows", "tech_algorithmic_focus", "tension_conspiracy_dossier")]
        if cyber_dark:
            verified_candidates = cyber_dark

    fresh = [t for t in verified_candidates if t["id"] not in recent]
    if not fresh:
        fresh = verified_candidates

    chosen = random.choice(fresh)
    chosen_path = Path(chosen["full_path"]) if Path(chosen.get("full_path", "")).exists() else (LIB_DIR / chosen["relative_path"])
    record_track_usage([chosen["id"]], video_id=video_id or topic_title, video_type="short")
    print(f"🎵 [Director Musical Dark Cinema]: Short '{topic_title[:35]}...' -> Pista Oscura Verificada: '{chosen['title']}' ({chosen['id']})")
    return chosen_path


def get_soundtrack_for_documentary(topic_title: str = "",
                                  total_duration: float = 720.0,
                                  category_override: str = None,
                                  video_id: str = "") -> list[Path]:
    if isinstance(topic_title, dict):
        topic_title = topic_title.get("title_es") or topic_title.get("title_en") or str(topic_title)
    topic_title = str(topic_title or "")
    """Genera la suite orquestal de 4 actos curada por el Analista Musical Inteligente.
    
    Acto 1: Tensión y Suspenso (Cold Open / El misterio inicial)
    Acto 2: Ascenso / Poder Corporativo (El imperio en auge)
    Acto 3: Clímax y Crisis (El error fatal / Colapso / Quiebra)
    Acto 4: Consecuencias y Reflexión (El desenlace y la lección histórica en las ruinas)
    """
    profile = analyze_documentary_music_profile(topic_title)
    print(f"🎼 [Analista Musical]: Perfil asignado -> '{profile['name']}' para caso '{topic_title[:40]}...'")

    used_in_this_doc = set()
    acts_spec = profile["acts"]
    
    # 1. Acto I: Tensión / Suspenso
    t1 = select_best_track("tension_suspense", exclude_ids=used_in_this_doc, preferred_ids=acts_spec["act1_tension"])
    if t1:
        used_in_this_doc.add(t1.stem)
        
    # 2. Acto II: El Ascenso Temático
    act2_cat = category_override or ("tech_cyber_power" if "tech" in profile["name"].lower() else "power_rise_luxury")
    t2 = select_best_track(act2_cat, exclude_ids=used_in_this_doc, preferred_ids=acts_spec["act2_rise"])
    if not t2:
        t2 = select_best_track("power_rise_luxury", exclude_ids=used_in_this_doc, preferred_ids=acts_spec["act2_rise"])
    if t2:
        used_in_this_doc.add(t2.stem)
        
    # 3. Acto III: Clímax / Caída / Colapso
    t3 = select_best_track("climax_crisis_fall", exclude_ids=used_in_this_doc, preferred_ids=acts_spec["act3_climax"])
    if t3:
        used_in_this_doc.add(t3.stem)
        
    # 4. Acto IV: Reflexión / Consecuencias
    t4 = select_best_track("aftermath_reflection", exclude_ids=used_in_this_doc, preferred_ids=acts_spec["act4_aftermath"])
    if t4:
        used_in_this_doc.add(t4.stem)
        
    tracks = [p for p in [t1, t2, t3, t4] if p and p.exists()]
    
    # Registrar uso en historial
    record_track_usage([p.stem for p in tracks], video_id=video_id or topic_title, video_type="documentary")
    
    print(f"🎼 [Analista Musical]: Suite orquestal de 4 actos establecida ({len(tracks)} movimientos):")
    act_names = ["Acto I (Tensión/Suspenso)", "Acto II (Imperio/Auge)", "Acto III (Colapso/Clímax)", "Acto IV (Reflexión/Ruinas)"]
    for idx, tr in enumerate(tracks):
        lbl = act_names[idx] if idx < len(act_names) else f"Acto {idx+1}"
        print(f"   - {lbl}: {tr.name}")
        
    return tracks


def compile_documentary_suite(tracks: list[Path],
                              total_duration: float,
                              output_path: Path,
                              log_callback=print) -> Path:
    """Ensambla las pistas seleccionadas sincronizándolas con la duración exacta de cada acto con crossfade suave."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if not tracks:
        raise ValueError("No se proporcionaron pistas para compilar la banda sonora")
        
    if len(tracks) == 1:
        cmd_single = [
            "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(tracks[0]),
            "-t", f"{total_duration + 5:.2f}",
            "-c:a", "libmp3lame", "-b:a", "256k",
            str(output_path)
        ]
        subprocess.run(cmd_single, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return output_path

    # Distribución temporal por actos (MagnatesMedia Narrative Arc):
    # Acto 1: 22% (Cold Open + Premisa)
    # Acto 2: 38% (Auge del Imperio y Expansión)
    # Acto 3: 25% (Crisis, Guerra y Caída)
    # Acto 4: 15% (Consecuencias y Epílogo)
    ratios = [0.22, 0.38, 0.25, 0.15]
    if len(tracks) != 4:
        ratios = [1.0 / len(tracks)] * len(tracks)

    inputs = []
    for i, tr in enumerate(tracks):
        act_dur = total_duration * ratios[i]
        # Bucle con duración exacta de cada acto + 4s de margen para fundido cruzado
        inputs.extend(["-stream_loop", "-1", "-t", f"{act_dur + 4.0:.2f}", "-i", str(tr)])

    n = len(tracks)
    filter_parts = []
    if n == 2:
        filter_parts.append("[0:a][1:a]acrossfade=d=3:c1=tri:c2=tri[out]")
    elif n == 3:
        filter_parts.append("[0:a][1:a]acrossfade=d=3:c1=tri:c2=tri[m1]")
        filter_parts.append("[m1][2:a]acrossfade=d=3:c1=tri:c2=tri[out]")
    elif n >= 4:
        filter_parts.append("[0:a][1:a]acrossfade=d=3:c1=tri:c2=tri[m1]")
        filter_parts.append("[m1][2:a]acrossfade=d=3:c1=tri:c2=tri[m2]")
        filter_parts.append("[m2][3:a]acrossfade=d=3:c1=tri:c2=tri,treble=g=2.0:f=3200[out]")

    cmd = [
        "ffmpeg", "-y"
    ] + inputs + [
        "-filter_complex", ";".join(filter_parts),
        "-map", "[out]",
        "-c:a", "libmp3lame", "-b:a", "256k",
        "-t", f"{total_duration + 5:.2f}",
        str(output_path)
    ]
    
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    if res.returncode == 0 and output_path.exists() and output_path.stat().st_size > 10000:
        if log_callback:
            log_callback(f"🎼 [MusicDirector] Banda sonora orquestal sincronizada ({len(tracks)} actos, {output_path.stat().st_size // 1024} KB).")
        return output_path
    else:
        # Fallback a concatenación simple o primer track
        if log_callback:
            log_callback(f"⚠️ [MusicDirector] Advertencia en acrossfade ({res.stderr[:80]}). Fallback a loop de pista 1.")
        cmd_fb = [
            "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(tracks[0]),
            "-t", f"{total_duration + 5:.2f}",
            "-c:a", "libmp3lame", "-b:a", "256k",
            str(output_path)
        ]
        subprocess.run(cmd_fb, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return output_path
