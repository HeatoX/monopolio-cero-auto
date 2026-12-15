import os
import time
from pathlib import Path

# Buscar archivos grandes creados o modificados en los ultimos 10 dias
cutoff = time.time() - (10 * 86400)
large_files = []

scan_roots = [
    Path(r"C:\Users\PABLO\Desktop"),
    Path(r"C:\Users\PABLO\Downloads"),
    Path(r"C:\Users\PABLO\.gemini"),
    Path(r"C:\Users\PABLO\.cache"),
    Path(r"C:\Users\PABLO\AppData\Local\Temp"),
]

for root_dir in scan_roots:
    if not root_dir.exists():
        continue
    for root, dirs, files in os.walk(root_dir):
        for f in files:
            try:
                fp = os.path.join(root, f)
                st = os.stat(fp)
                if st.st_size > 50 * (1024**2):  # > 50 MB
                    large_files.append((fp, st.st_size / (1024**2), st.st_mtime))
            except Exception:
                pass

large_files.sort(key=lambda x: x[1], reverse=True)

print(f"Archivos > 50 MB encontrados: {len(large_files)}")
for fp, sz_mb, mtime in large_files[:35]:
    mtime_str = time.strftime("%Y-%m-%d %H:%M", time.localtime(mtime))
    print(f"{sz_mb:7.1f} MB | {mtime_str} | {fp}")
