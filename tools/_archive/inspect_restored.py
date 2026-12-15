import modules.transcribe
from faster_whisper import WhisperModel
model = WhisperModel('base', device='cpu', compute_type='int8')
# Cut 20s to 35s of voice_restored.mp3
import subprocess
subprocess.run(['ffmpeg', '-y', '-ss', '20', '-t', '15', '-i', 'work/_archive_test/voice_restored.mp3', '-c:a', 'libmp3lame', 'work/_archive_test/sample_restored.mp3'], check=True)

segments, _ = model.transcribe('work/_archive_test/sample_restored.mp3', language='es', word_timestamps=True)
for s in segments:
    print(f"Segment: {s.start+20:.2f} -> {s.end+20:.2f} | Text: {s.text}")
    if s.words:
        for w in s.words:
            print(f"   Word: {w.start+20:.2f} -> {w.end+20:.2f} | '{w.word}'")
