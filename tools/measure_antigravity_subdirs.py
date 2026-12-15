import os
from pathlib import Path

base = Path(r"C:\Users\PABLO\.gemini\antigravity")
print(f"=== SUBDIRECTORIOS DE {base} ===", flush=True)

for entry in sorted(base.iterdir()):
    if entry.is_dir():
        total = 0
        try:
            for root, dirs, files in os.walk(entry):
                for f in files:
                    try:
                        total += os.path.getsize(os.path.join(root, f))
                    except Exception:
                        pass
        except Exception:
            pass
        mb = total / (1024**2)
        if mb > 1:
            print(f"  {entry.name:25s} -> {mb:7.1f} MB ({mb/1024:.2f} GB)", flush=True)
