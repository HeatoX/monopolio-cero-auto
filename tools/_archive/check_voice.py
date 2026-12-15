import modules.transcribe
from faster_whisper import WhisperModel
model = WhisperModel('base', device='cpu', compute_type='int8')
segments, _ = model.transcribe('work/_archive_test/test_voice_sample.mp3', language='es')
for s in segments:
    print(f"{s.start+20:.2f} -> {s.end+20:.2f}: {s.text}")
exit()
