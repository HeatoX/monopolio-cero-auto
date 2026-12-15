import os
import subprocess
import re

dirs = [
    r"C:\Users\PABLO\.gemini\antigravity\brain",
    r"C:\Users\PABLO\.gemini\antigravity-browser-profile",
    r"C:\Users\PABLO\.gemini\antigravity-ide",
    r"C:\Users\PABLO\.cache",
    os.environ.get("TEMP", r"C:\Users\PABLO\AppData\Local\Temp"),
    r"C:\Users\PABLO\AppData\Local\pip",
    r"C:\Users\PABLO\AppData\Local\Microsoft\WinGet",
]

for d in dirs:
    if os.path.exists(d):
        cmd = f'robocopy "{d}" NULL /L /S /NJH /BYTES /NP /R:0 /W:0'
        res = subprocess.run(cmd, shell=True, capture_output=True, text=True, errors="ignore")
        m = re.search(r"Bytes\s*:\s*([0-9]+)", res.stdout)
        sz = round(int(m.group(1)) / (1024**3), 2) if m else 0.0
        print(f"{d} -> {sz} GB", flush=True)
    else:
        print(f"{d} -> No existe", flush=True)
