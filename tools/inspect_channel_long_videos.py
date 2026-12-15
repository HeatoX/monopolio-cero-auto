import json
import re
import urllib.request

url = "https://www.youtube.com/@MONOPOLIOCERO/videos"
req = urllib.request.Request(
    url,
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "es-419,es;q=0.9,en;q=0.8"
    }
)

html = urllib.request.urlopen(req).read().decode("utf-8", errors="ignore")

# Parsear videos largos
vids = re.findall(r'"videoId":"([a-zA-Z0-9_-]{11})".*?"title":\{"runs":\[\{"text":"(.*?)"\}\].*?"viewCountText":\{"simpleText":"(.*?)"\}', html)
print(f"Videos largos encontrados: {len(vids)}")
seen = set()
for v in vids:
    if v[0] not in seen:
        seen.add(v[0])
        print(f"- [{v[0]}] {v[2]} | {v[1]}")
