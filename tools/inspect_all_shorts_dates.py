import json
import re
import urllib.request
from datetime import datetime

url = "https://www.youtube.com/@MONOPOLIOCERO/shorts"
req = urllib.request.Request(
    url,
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "es-419,es;q=0.9,en;q=0.8"
    }
)

html = urllib.request.urlopen(req).read().decode("utf-8", errors="ignore")
match = re.search(r"var ytInitialData = ({.*?});</script>", html)
data = json.loads(match.group(1))

items = []
def search_shorts(obj):
    if isinstance(obj, dict):
        if "shortsLockupViewModel" in obj:
            vm = obj["shortsLockupViewModel"]
            title = vm.get("overlayMetadata", {}).get("primaryText", {}).get("content", "")
            views = vm.get("overlayMetadata", {}).get("secondaryText", {}).get("content", "")
            on_tap = vm.get("onTap", {}).get("innertubeCommand", {}).get("reelWatchEndpoint", {})
            video_id = on_tap.get("videoId", "")
            items.append({"id": video_id, "title": title, "views": views})
        elif "reelItemRenderer" in obj:
            r = obj["reelItemRenderer"]
            title = r.get("headline", {}).get("simpleText", "")
            views = r.get("viewCountText", {}).get("simpleText", "")
            video_id = r.get("videoId", "")
            items.append({"id": video_id, "title": title, "views": views})
        for v in obj.values():
            search_shorts(v)
    elif isinstance(obj, list):
        for item in obj:
            search_shorts(item)

search_shorts(data)

print(f"Total: {len(items)}")

# Extraer fechas para una muestra representativa
for idx, it in enumerate(items):
    vid = it["id"]
    try:
        v_url = f"https://www.youtube.com/shorts/{vid}"
        v_req = urllib.request.Request(v_url, headers={"User-Agent": "Mozilla/5.0"})
        v_html = urllib.request.urlopen(v_req, timeout=5).read().decode("utf-8", errors="ignore")
        d_m = re.search(r'"uploadDate":"(.*?)"', v_html)
        date_str = d_m.group(1) if d_m else "N/A"
        it["date"] = date_str
    except Exception as e:
        it["date"] = "err"
    print(f"[{idx+1:02d}] {it['date'][:10]} | {it['views']:>12} | {it['title'][:50]}")
