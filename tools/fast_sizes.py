import subprocess
import os
import re

def get_size(path):
    if not os.path.exists(path):
        return 0.0
    cmd = f'robocopy "{path}" NULL /L /S /NJH /BYTES /NP /R:0 /W:0'
    res = subprocess.run(cmd, shell=True, capture_output=True, text=True, errors="ignore")
    m = re.search(r"Bytes\s*:\s*([0-9]+)", res.stdout)
    if m:
        return round(int(m.group(1)) / (1024**3), 2)
    return 0.0

targets = [
    r"C:\Users\PABLO\Desktop\Monopolio Cero",
    r"C:\Users\PABLO\Desktop\Monopolio Cero\work",
    r"C:\Users\PABLO\Desktop\Monopolio Cero\LISTOS_PARA_SUBIR",
    r"C:\Users\PABLO\Desktop\Monopolio Cero\backups",
    r"C:\Users\PABLO\Desktop\Monopolio Cero\assets",
    r"C:\Users\PABLO\.gemini",
    r"C:\Users\PABLO\.gemini\antigravity",
    r"C:\Users\PABLO\.gemini\antigravity\brain",
    r"C:\Users\PABLO\.gemini\antigravity-browser-profile",
    r"C:\Users\PABLO\.cache",
    os.environ.get("TEMP", r"C:\Users\PABLO\AppData\Local\Temp"),
]

print("=== TAMAÑOS EXACTOS EN DISCO ===", flush=True)
for t in targets:
    sz = get_size(t)
    print(f"{t} -> {sz:.2f} GB", flush=True)
