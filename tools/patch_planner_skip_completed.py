"""Patch modules/shorts_weekly_planner.py to gracefully skip completed items in _worker_loop."""
from pathlib import Path

path = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero\modules\shorts_weekly_planner.py")
content = path.read_text(encoding="utf-8")

target = """                item = self.plan[idx]
                with self.lock:"""

replacement = """                item = self.plan[idx]
                if item.get("status") == "completed":
                    day_name = item.get("day", f"Día {idx+1}")
                    self.add_log(f"⏭️ [{day_name.upper()}]: Ya completado previamente en el lote. Pasando al siguiente...")
                    continue
                with self.lock:"""

if target in content:
    content = content.replace(target, replacement, 1)
    path.write_text(content, encoding="utf-8")
    print("SUCCESS: patched _worker_loop (LF)")
elif target.replace("\n", "\r\n") in content:
    content = content.replace(target.replace("\n", "\r\n"), replacement.replace("\n", "\r\n"), 1)
    path.write_text(content, encoding="utf-8")
    print("SUCCESS: patched _worker_loop (CRLF)")
else:
    print("WARNING: target not found")
