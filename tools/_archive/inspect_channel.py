import json

with open('yt_data.json', encoding='utf-8') as f:
    d = json.load(f)

# Navegar recursivamente para encontrar todos los videoRenderer y richItemRenderer
def find_keys(obj, target_key):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == target_key:
                yield v
            else:
                yield from find_keys(v, target_key)
    elif isinstance(obj, list):
        for item in obj:
            yield from find_keys(item, target_key)

videos = list(find_keys(d, 'videoRenderer'))
print(f"Total videoRenderers: {len(videos)}")

for v in videos:
    title = v.get('title', {}).get('runs', [{}])[0].get('text', 'Sin título')
    views = v.get('viewCountText', {}).get('simpleText') or ''
    if not views and 'runs' in v.get('viewCountText', {}):
        views = "".join(r.get('text', '') for r in v['viewCountText']['runs'])
    time_text = v.get('publishedTimeText', {}).get('simpleText', '')
    length = v.get('lengthText', {}).get('simpleText', '')
    vid_id = v.get('videoId', '')
    desc = v.get('descriptionSnippet', {}).get('runs', [{}])[0].get('text', '')
    print(f"\n▶ [{length}] {title}")
    print(f"  Vistas: {views} | Publicado: {time_text} | ID: https://youtu.be/{vid_id}")

shorts = list(find_keys(d, 'reelItemRenderer'))
print(f"\nTotal Shorts: {len(shorts)}")
for s in shorts:
    stitle = s.get('headline', {}).get('simpleText', '')
    sviews = s.get('viewCountText', {}).get('simpleText', '')
    sid = s.get('videoId', '')
    print(f"📱 Short: {stitle} | {sviews} | ID: https://youtube.com/shorts/{sid}")
