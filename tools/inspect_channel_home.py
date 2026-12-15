import json
import re
import urllib.request

url = "https://www.youtube.com/@MONOPOLIOCERO"
req = urllib.request.Request(
    url,
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "es-419,es;q=0.9,en;q=0.8"
    }
)

html = urllib.request.urlopen(req).read().decode("utf-8", errors="ignore")

# Extraer suscriptores, total videos, descripcion
subs_m = re.search(r'"subscriberCountText":\{"accessibility":\{"accessibilityData":\{"label":"(.*?)"\}\},"simpleText":"(.*?)"\}', html)
vids_m = re.search(r'"videosCountText":\{"accessibility":\{"accessibilityData":\{"label":"(.*?)"\}\},"runs":\[\{"text":"(.*?)"\}', html)
desc_m = re.search(r'"description":\{"simpleText":"(.*?)"\}', html)
channel_title = re.search(r'<meta property="og:title" content="(.*?)">', html)

print("Channel Title:", channel_title.group(1) if channel_title else "N/A")
if subs_m:
    print("Subscribers:", subs_m.group(2), f"({subs_m.group(1)})")
else:
    # Alternativo
    sub_alt = re.search(r'([0-9.,KMB]+ suscriptores|[0-9.,KMB]+ subscribers)', html)
    print("Subscribers (alt):", sub_alt.group(1) if sub_alt else "N/A")

if vids_m:
    print("Videos count:", vids_m.group(2))
else:
    vid_alt = re.search(r'([0-9]+ videos|[0-9]+ vídeos)', html)
    print("Videos count (alt):", vid_alt.group(1) if vid_alt else "N/A")

# Buscar videos largos (documentales)
print("\nBuscando videos largos en el canal...")
long_vids = re.findall(r'"videoRenderer":\{"videoId":"(.*?)".*?"title":\{"runs":\[\{"text":"(.*?)"\}\].*?"viewCountText":\{"simpleText":"(.*?)"\}', html)
print(f"Videos largos encontrados en portada: {len(long_vids)}")
for lv in long_vids[:5]:
    print(f"  [{lv[0]}] {lv[2]} | {lv[1]}")
