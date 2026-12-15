import subprocess
from pathlib import Path

# In voice_es.mp3:
# Part 1: from 0.0 to 27.05s (ends right after "Maersk y el")
# Part 2: from 30.50s onwards (starts right at "cártel secreto de los contenedores...")

temp_p1 = Path('work/_archive_test/fix_p1.wav')
temp_p2 = Path('work/_archive_test/fix_p2.wav')
temp_fixed = Path('work/_archive_test/voice_restored.mp3')

# Cut p1: 0 to 27.08s
subprocess.run(['ffmpeg', '-y', '-ss', '0', '-to', '27.08', '-i', 'work/maersk-cartel-contenedores/voice_es.mp3', '-c:a', 'pcm_s16le', str(temp_p1)], check=True)

# Cut p2: 30.50s onwards
subprocess.run(['ffmpeg', '-y', '-ss', '30.50', '-i', 'work/maersk-cartel-contenedores/voice_es.mp3', '-c:a', 'pcm_s16le', str(temp_p2)], check=True)

# Concat p1 and p2 directly
concat_list = Path('work/_archive_test/concat_fix.txt')
concat_list.write_text(f"file '{temp_p1.resolve().as_posix()}'\nfile '{temp_p2.resolve().as_posix()}'\n", encoding='utf-8')

subprocess.run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', str(concat_list), '-c:a', 'libmp3lame', '-b:a', '192k', str(temp_fixed)], check=True)

print("Audio restored successfully!")
