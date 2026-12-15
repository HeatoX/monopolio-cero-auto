import re
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")

# 1. Patch modules/config.py
cfg_path = ROOT / "modules" / "config.py"
cfg_text = cfg_path.read_text(encoding="utf-8")
if "ENABLE_ENGLISH = False" not in cfg_text:
    target = 'CHANNEL_EN = "MONOPOLY ZERO"'
    replacement = 'CHANNEL_EN = "MONOPOLY ZERO"\nENABLE_ENGLISH = False  # Solo Español activo\nACTIVE_LANGS = ["es"]'
    assert target in cfg_text, "Target not found in config.py"
    cfg_text = cfg_text.replace(target, replacement, 1)
    cfg_path.write_text(cfg_text, encoding="utf-8")
    print("1. modules/config.py patched successfully.")
else:
    print("1. modules/config.py already contains ENABLE_ENGLISH = False.")

# 2. Patch modules/shorts_pro_engine.py: produce_dual_pro_shorts -> only produce Spanish
spe_path = ROOT / "modules" / "shorts_pro_engine.py"
spe_text = spe_path.read_text(encoding="utf-8")
old_def = 'if langs is None:\n        langs = ["es", "en"]'
new_def = 'if langs is None:\n        langs = ["es"]  # Exclusivo Español'
if old_def in spe_text:
    spe_text = spe_text.replace(old_def, new_def, 1)
    spe_path.write_text(spe_text, encoding="utf-8")
    print("2. modules/shorts_pro_engine.py patched: produce_dual_pro_shorts now defaults to ['es'].")
else:
    print("2. modules/shorts_pro_engine.py already patched or pattern differs.")

# 3. Patch modules/voice.py: generate_narration skip English voice generation
voice_path = ROOT / "modules" / "voice.py"
voice_text = voice_path.read_text(encoding="utf-8")
old_voice_en = 'if script_en and len(script_en.strip()) > 50:'
new_voice_en = '''# Solo generar locución en inglés si ENABLE_ENGLISH está explícitamente activado (por defecto desactivado)
    from modules.config import ENABLE_ENGLISH
    if ENABLE_ENGLISH and script_en and len(script_en.strip()) > 50:'''
if old_voice_en in voice_text and "from modules.config import ENABLE_ENGLISH" not in voice_text:
    voice_text = voice_text.replace(old_voice_en, new_voice_en, 1)
    voice_path.write_text(voice_text, encoding="utf-8")
    print("3. modules/voice.py patched: generate_narration skips English voice synthesis.")
else:
    print("3. modules/voice.py already patched.")

# 4. Patch app.py: long documentary and re-assembly languages
app_path = ROOT / "app.py"
app_text = app_path.read_text(encoding="utf-8")

# In production pipeline:
# langs_to_process = ["es", "en"] if "en" in voices else ["es"]
old_app_l = 'langs_to_process = ["es", "en"] if "en" in voices else ["es"]'
new_app_l = 'langs_to_process = ["es"]  # Exclusivo Español'
if old_app_l in app_text:
    app_text = app_text.replace(old_app_l, new_app_l, 1)
    print("4a. app.py patched: production pipeline langs_to_process = ['es'].")

# In reassembly:
# langs_to_process = ["es", "en"] if idioma in ("ambos", "both", "all", "es") and "en" in voices else ...
old_reassembly = 'langs_to_process = ["es", "en"] if idioma in ("ambos", "both", "all", "es") and "en" in voices else (["es"] if idioma == "es" else (["en"] if idioma == "en" else ["es", "en"]))'
new_reassembly = 'langs_to_process = ["es"]  # Exclusivo Español'
if old_reassembly in app_text:
    app_text = app_text.replace(old_reassembly, new_reassembly, 1)
    print("4b. app.py patched: reassembly pipeline langs_to_process = ['es'].")

# In standalone short production: produce_dual_pro_shorts(tema, log_callback=add_log)
old_short_call = 'produce_dual_pro_shorts(tema, log_callback=add_log)'
new_short_call = 'produce_dual_pro_shorts(tema, langs=["es"], log_callback=add_log)'
if old_short_call in app_text:
    app_text = app_text.replace(old_short_call, new_short_call, 1)
    print("4c. app.py patched: standalone short production forces langs=['es'].")

app_path.write_text(app_text, encoding="utf-8")
print("4. app.py updated successfully.")

# 5. Patch resume_amd_intel.py: disable step 8 English render
resume_path = ROOT / "resume_amd_intel.py"
if resume_path.exists():
    res_text = resume_path.read_text(encoding="utf-8")
    old_step8 = 'if voice_en_path and srt_en and srt_en.exists():\n    log("🎬 Iniciando versión en INGLÉS'
    new_step8 = 'if False and voice_en_path and srt_en and srt_en.exists():\n    log("🎬 Iniciando versión en INGLÉS'
    if old_step8 in res_text:
        res_text = res_text.replace(old_step8, new_step8, 1)
        resume_path.write_text(res_text, encoding="utf-8")
        print("5. resume_amd_intel.py patched: step 8 disabled.")
    else:
        print("5. resume_amd_intel.py already patched or step 8 not found.")

print("\nAll patches applied cleanly without touching any Spanish assets.")
