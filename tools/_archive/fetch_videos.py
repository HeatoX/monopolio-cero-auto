import urllib.request
import json

channel_id = "UC04eIMYjgqJvW0RASWJJ1sg"
url = "https://www.youtube.com/youtubei/v1/browse?prettyPrint=false"
payload = {
    "context": {
        "client": {
            "clientName": "WEB",
            "clientVersion": "2.20261016.01.00",
            "hl": "es",
            "gl": "ES"
        }
    },
    "browseId": channel_id,
    "params": "Egl2aWRlb3PyBgQKAjoA"  # Videos tab token
}

data_bytes = json.dumps(payload).encode('utf-8')
req = urllib.request.Request(
    url,
    data=data_bytes,
    headers={
        'Content-Type': 'application/json',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
)

try:
    resp = urllib.request.urlopen(req)
    res_json = json.loads(resp.read().decode('utf-8'))
    with open('channel_videos.json', 'w', encoding='utf-8') as f:
        json.dump(res_json, f, ensure_ascii=False, indent=2)
    print("Videos descargados correctamente!")
except Exception as e:
    print("Error:", e)
