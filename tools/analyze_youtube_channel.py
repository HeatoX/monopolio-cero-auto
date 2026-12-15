import json
import re
import urllib.request

url = "https://www.youtube.com/@MONOPOLIOCERO/shorts"
req = urllib.request.Request(
    url,
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "es-419,es;q=0.9,en;q=0.8"
    }
)

html = urllib.request.urlopen(req).read().decode("utf-8", errors="ignore")

# Extraer ytInitialData
match = re.search(r"var ytInitialData = ({.*?});</script>", html)
if not match:
    match = re.search(r"window\[\"ytInitialData\"\] = ({.*?});</script>", html)

if not match:
    print("No se encontro ytInitialData directamente.")
    # Buscar JSON similar
    for m in re.finditer(r"ytInitialData\s*=\s*({.+?});", html):
        print("Encontrado match alternativo")
        data = json.loads(m.group(1))
        break
else:
    data = json.loads(match.group(1))

print("ytInitialData cargado con exito.")

# Buscar shorts
shorts = []
def search_shorts(obj):
    if isinstance(obj, dict):
        if "shortsLockupViewModel" in obj:
            vm = obj["shortsLockupViewModel"]
            title = vm.get("overlayMetadata", {}).get("primaryText", {}).get("content", "")
            views = vm.get("overlayMetadata", {}).get("secondaryText", {}).get("content", "")
            on_tap = vm.get("onTap", {}).get("innertubeCommand", {}).get("reelWatchEndpoint", {})
            video_id = on_tap.get("videoId", "")
            shorts.append({
                "video_id": video_id,
                "title": title,
                "views": views
            })
        elif "reelItemRenderer" in obj:
            r = obj["reelItemRenderer"]
            title = r.get("headline", {}).get("simpleText", "")
            views = r.get("viewCountText", {}).get("simpleText", "")
            video_id = r.get("videoId", "")
            shorts.append({
                "video_id": video_id,
                "title": title,
                "views": views
            })
        for v in obj.values():
            search_shorts(v)
    elif isinstance(obj, list):
        for item in obj:
            search_shorts(item)

search_shorts(data)
print(f"Total shorts encontrados: {len(shorts)}")
for s in shorts:
    print(f"- [{s['video_id']}] {s['views']} | {s['title']}")
