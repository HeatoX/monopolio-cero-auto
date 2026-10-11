import time
import shutil
from pathlib import Path

root = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")
test_video = root / "work" / "_test_master" / "test.mp4"
target_video = root / "LISTOS_PARA_SUBIR" / "ES" / "2026-10-05_el-zar-invisible-del-uranio" / "VIDEO.mp4"

print("Waiting for master test video to finish rendering...")
last_size = 0
stable_count = 0

while True:
    if test_video.exists():
        cur_size = test_video.stat().st_size
        if cur_size > 10_000_000 and cur_size == last_size:
            stable_count += 1
            if stable_count >= 3:
                print(f"Master video complete! Size: {cur_size} bytes. Copying to destination...")
                shutil.copy2(str(test_video), str(target_video))
                print(f"Copied successfully to {target_video}!")
                break
        else:
            stable_count = 0
            last_size = cur_size
    time.sleep(5)
