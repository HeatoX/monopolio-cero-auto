import json
with open('work/maersk-cartel-contenedores/doc_package.json', 'r', encoding='utf-8') as f:
    pkg = json.load(f)
print('Total scenes:', len(pkg['scenes']))
for sc in pkg['scenes']:
    cue = sc.get('narration_cue', '')[:60]
    print(f"Scene {sc['id']:02d} (Act {sc.get('act')}): {cue}")
