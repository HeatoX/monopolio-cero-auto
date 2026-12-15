import subprocess
from pathlib import Path

work = Path("work/blockbuster-la-caida-del-imperio")
concat = work / "production_concat.txt"

curr_t = 0.0
with open(concat, "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        line = line.strip()
        if not line.startswith("file"):
            continue
        p = Path(line.split("'", 2)[1])
        cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(p)]
        dur = float(subprocess.run(cmd, capture_output=True, text=True).stdout.strip())
        start = curr_t
        end = curr_t + dur
        if start <= 1025 and end >= 1014:
            print(f"Shot #{idx:03d} ({p.name}): start={start:.2f}s, end={end:.2f}s, dur={dur:.2f}s, path={p}")
        curr_t = end
