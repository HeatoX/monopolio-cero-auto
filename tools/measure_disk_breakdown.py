import os
import sys

def fast_size_mb(path, max_depth=4, current_depth=0):
    if current_depth > max_depth or not os.path.exists(path):
        return 0
    total = 0
    try:
        with os.scandir(path) as it:
            for entry in it:
                try:
                    if entry.is_file(follow_symlinks=False):
                        total += entry.stat().st_size
                    elif entry.is_dir(follow_symlinks=False):
                        total += fast_size_mb(entry.path, max_depth, current_depth + 1) * (1024**2)
                except Exception:
                    pass
    except Exception:
        pass
    return total / (1024**2)

print("=== DESGLOSE DE ESPACIO EN DISCO ===", flush=True)

# 1. Monopolio Cero
mc = r"C:\Users\PABLO\Desktop\Monopolio Cero"
print(f"\n[1] Monopolio Cero (Total: 9.71 GB):", flush=True)
for sub in ["work", "backups", "LISTOS_PARA_SUBIR", "assets"]:
    p = os.path.join(mc, sub)
    if os.path.exists(p):
        print(f"  - {sub}: {fast_size_mb(p)/1024:.2f} GB", flush=True)

# 2. Papelera de Reciclaje
rb = r"C:\$Recycle.Bin"
print(f"\n[2] Papelera de reciclaje ($Recycle.Bin): {fast_size_mb(rb)/1024:.2f} GB", flush=True)

# 3. .gemini subcarpetas
print(f"\n[3] Carpetas de Gemini:", flush=True)
for sub in ["antigravity-browser-profile", "antigravity-ide", "antigravity"]:
    p = os.path.join(r"C:\Users\PABLO\.gemini", sub)
    if os.path.exists(p):
        print(f"  - {sub}: {fast_size_mb(p)/1024:.2f} GB", flush=True)

# 4. .cache
print(f"\n[4] Carpetas de .cache:", flush=True)
cache_p = r"C:\Users\PABLO\.cache"
if os.path.exists(cache_p):
    for entry in os.scandir(cache_p):
        if entry.is_dir():
            print(f"  - {entry.name}: {fast_size_mb(entry.path)/1024:.2f} GB", flush=True)

# 5. Descargas y Desktop
print(f"\n[5] Otras carpetas de usuario:", flush=True)
print(f"  - Downloads: {fast_size_mb(r'C:\Users\PABLO\Downloads')/1024:.2f} GB", flush=True)
for d in ["Banda Msuical", "Papeles", "filmora"]:
    p = os.path.join(r"C:\Users\PABLO\Desktop", d)
    if os.path.exists(p):
        print(f"  - Desktop/{d}: {fast_size_mb(p)/1024:.2f} GB", flush=True)
