import subprocess
import os
import re

dirs_to_check = [
    # Monopolio Cero
    r"C:\Users\PABLO\Desktop\Monopolio Cero",
    r"C:\Users\PABLO\Desktop\Monopolio Cero\work",
    r"C:\Users\PABLO\Desktop\Monopolio Cero\backups",
    r"C:\Users\PABLO\Desktop\Monopolio Cero\LISTOS_PARA_SUBIR",
    r"C:\Users\PABLO\Desktop\Monopolio Cero\assets",
    # Gemini / Antigravity
    r"C:\Users\PABLO\.gemini\antigravity\brain",
    r"C:\Users\PABLO\.gemini\antigravity-browser-profile",
    r"C:\Users\PABLO\.gemini\antigravity-ide",
    # Caches de modelos y librerías
    r"C:\Users\PABLO\.cache",
    r"C:\Users\PABLO\.cache\huggingface",
    r"C:\Users\PABLO\.rembg",
    r"C:\Users\PABLO\.docker",
    r"C:\Users\PABLO\.gradle",
    r"C:\Users\PABLO\.cursor",
    r"C:\Users\PABLO\node_modules",
    # Temporales
    os.environ.get("TEMP", r"C:\Users\PABLO\AppData\Local\Temp"),
    # Carpetas de usuario
    r"C:\Users\PABLO\Downloads",
]

print("Calculando tamaños...", flush=True)
for d in dirs_to_check:
    if os.path.exists(d):
        cmd = ["robocopy", d, "NULL", "/L", "/S", "/NJH", "/BYTES", "/NP", "/R:0", "/W:0"]
        res = subprocess.run(cmd, capture_output=True, text=True, errors="ignore")
        m = re.search(r"Bytes\s*:\s*([0-9]+)", res.stdout)
        if m:
            bytes_val = int(m.group(1))
            gb_val = bytes_val / (1024**3)
            mb_val = bytes_val / (1024**2)
            if gb_val >= 0.5:
                print(f"  {d:55s} -> {gb_val:6.2f} GB", flush=True)
            elif mb_val >= 10:
                print(f"  {d:55s} -> {mb_val:6.1f} MB", flush=True)
