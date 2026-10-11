import modules.transcribe
from modules.transcribe import transcribe_audio
from modules.production.audio_pacer import inject_dramatic_pauses, auto_inject_documentary_pauses
from pathlib import Path

work_dir = Path('work/maersk-cartel-contenedores')
voice_in = Path('work/_archive_test/voice_restored.mp3')
srt_in = Path('work/_archive_test/srt_restored.srt')

# Transcribe restored audio fresh
transcribe_audio(voice_in, srt_in, language='es')

# Run auto_inject
voice_paced = Path('work/_archive_test/voice_paced_final.mp3')
srt_paced = Path('work/_archive_test/srt_paced_final.srt')

# Inject pauses
pauses = [
    {"cut_time": 29.2, "pause_duration": 3.0, "label": "Post-Título (Silencio solemne)"},
    {"cut_time": 546.0, "pause_duration": 2.5, "label": "Transición a Lecciones"},
    {"cut_time": 692.0, "pause_duration": 1.8, "label": "Pre-Cierre Monopolio Cero"}
]

inject_dramatic_pauses(voice_in, srt_in, voice_paced, srt_paced, pauses)

print("Pacing completed successfully!")
print("First 15 lines of paced SRT:")
print("\n".join(srt_paced.read_text(encoding='utf-8').splitlines()[:25]))
