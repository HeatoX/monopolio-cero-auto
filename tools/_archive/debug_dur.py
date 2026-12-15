import subprocess
from pathlib import Path

concat_txt = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero\work\coca-cola-monopolio-sed\production_concat_es.txt")
lines = [ln.strip() for ln in concat_txt.read_text(encoding="utf-8").splitlines() if ln.strip()]
print(f"Total clips in concat: {len(lines)}")
tot = 0.0
for idx, ln in enumerate(lines):
    p = ln.replace("file ", "").strip("'\"")
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", p]
    try:
        d = float(subprocess.check_output(cmd).decode().strip())
    except Exception:
        d = 0.0
    tot += d
    if idx >= len(lines) - 5:
        print(f"Clip {idx+1}: {Path(p).name} dur={d:.2f}s cumul={tot:.2f}s")
print(f"Total video concat duration: {tot:.2f}s")

voice_p = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero\work\coca-cola-monopolio-sed\voice_es.mp3")
cmd_v = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(voice_p)]
vdur = float(subprocess.check_output(cmd_v).decode().strip())
print(f"Voice duration: {vdur:.2f}s")
