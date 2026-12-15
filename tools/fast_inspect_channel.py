import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor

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

def fetch_date(item):
    vid = item["id"]
    try:
        v_url = f"https://www.youtube.com/shorts/{vid}"
        v_req = urllib.request.Request(v_url, headers={"User-Agent": "Mozilla/5.0"})
        v_html = urllib.request.urlopen(v_req, timeout=8).read().decode("utf-8", errors="ignore")
        d_m = re.search(r'"uploadDate":"(.*?)"', v_html)
        p_m = re.search(r'"publishDate":"(.*?)"', v_html)
        item["upload_date"] = d_m.group(1) if d_m else "N/A"
        item["publish_date"] = p_m.group(1) if p_m else "N/A"
    except Exception:
        item["upload_date"] = "N/A"
        item["publish_date"] = "N/A"
    return item

with ThreadPoolExecutor(max_workers=10) as executor:
    results = list(executor.map(fetch_date, items))

results.sort(key=lambda x: x.get("upload_date", ""), reverse=True)

print(f"=== REPORTE CRONOLÓGICO DE {len(results)} SHORTS ===", flush=True)
for idx, it in enumerate(results):
    d = it.get("upload_date", "N/A")[:10]
    v = it.get("views", "N/A")
    t = it.get("title", "")
    print(f"[{idx+1:02d}] {d} | {v:>10} | {t}", flush=True)
