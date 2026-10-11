import modules.transcribe
from faster_whisper import WhisperModel
model = WhisperModel('base', device='cpu', compute_type='int8')
segments, _ = model.transcribe('work/_archive_test/test_voice_sample.mp3', language='es', word_timestamps=True)
for s in segments:
    print(f"Segment: {s.start+20:.2f} -> {s.end+20:.2f} | Text: {s.text}")
    if s.words:
        for w in s.words:
            print(f"   Word: {w.start+20:.2f} -> {w.end+20:.2f} | '{w.word}'")
