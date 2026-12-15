import os
import sys
from pathlib import Path

def folder_size_mb(path):
    p = Path(path)
    if not p.exists():
        return 0
    total = 0
    try:
        for root, dirs, files in os.walk(p):
            for f in files:
                try:
                    fp = os.path.join(root, f)
                    total += os.path.getsize(fp)
                except Exception:
                    pass
    except Exception:
        pass
    return total / (1024 * 1024)

print("=== 1. MONOPOLIO CERO ===", flush=True)
mc = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")
for item in sorted(mc.iterdir()):
    if item.is_dir():
        sz = folder_size_mb(item)
        if sz > 10:
            print(f"  {item.name}: {sz:.1f} MB ({sz/1024:.2f} GB)", flush=True)

print("\n=== 2. GEMINI / ANTIGRAVITY ===", flush=True)
gem = Path(r"C:\Users\PABLO\.gemini")
if gem.exists():
    for item in sorted(gem.iterdir()):
        if item.is_dir():
            sz = folder_size_mb(item)
            if sz > 10:
                print(f"  {item.name}: {sz:.1f} MB ({sz/1024:.2f} GB)", flush=True)
            # Desglosar antigravity
            if item.name == "antigravity":
                for sub in sorted(item.iterdir()):
                    if sub.is_dir():
                        ssz = folder_size_mb(sub)
                        if ssz > 10:
                            print(f"    -> {sub.name}: {ssz:.1f} MB ({ssz/1024:.2f} GB)", flush=True)

print("\n=== 3. CACHÉ Y TEMPORALES DE WINDOWS ===", flush=True)
temp_p = Path(os.environ.get("TEMP", r"C:\Users\PABLO\AppData\Local\Temp"))
sz_temp = folder_size_mb(temp_p)
print(f"  TEMP ({temp_p}): {sz_temp:.1f} MB ({sz_temp/1024:.2f} GB)", flush=True)

cache_p = Path(r"C:\Users\PABLO\.cache")
if cache_p.exists():
    sz_cache = folder_size_mb(cache_p)
    print(f"  .cache ({cache_p}): {sz_cache:.1f} MB ({sz_cache/1024:.2f} GB)", flush=True)
    for sub in cache_p.iterdir():
        if sub.is_dir():
            ssz = folder_size_mb(sub)
            if ssz > 50:
                print(f"    -> {sub.name}: {ssz:.1f} MB ({ssz/1024:.2f} GB)", flush=True)
