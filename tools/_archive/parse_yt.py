import json
import re

with open('yt_page.html', encoding='utf-8') as f:
    text = f.read()

# Buscar suscriptores y videos totales
sub_match = re.search(r'\"subscriberCountText\":\{\"simpleText\":\"(.*?)\"\}', text)
vid_count_match = re.search(r'\"videoCountText\":\{\"runs\":\[\{\"text\":\"(.*?)\"\}', text)

print("Subscriptores:", sub_match.group(1) if sub_match else "N/A")
print("Total videos:", vid_count_match.group(1) if vid_count_match else "N/A")

m = re.search(r'var ytInitialData = ({.*?});</script>', text)
if m:
    data = json.loads(m.group(1))
    tabs = data.get('contents', {}).get('twoColumnBrowseResultsRenderer', {}).get('tabs', [])
    for t_idx, tab in enumerate(tabs):
        tab_r = tab.get('tabRenderer', {})
        t_title = tab_r.get('title', 'Unknown')
        print(f"\n=== TAB {t_idx}: {t_title} ===")
        content = tab_r.get('content', {})
        # Buscar en richGridRenderer o sectionListRenderer
        grid = content.get('richGridRenderer', {})
        items = grid.get('contents', [])
        for item in items:
            v = item.get('richItemRenderer', {}).get('content', {}).get('videoRenderer', {})
            if v:
                title = v.get('title', {}).get('runs', [{}])[0].get('text', 'Sin título')
                view_text = v.get('viewCountText', {}).get('simpleText') or ''
                if not view_text and 'runs' in v.get('viewCountText', {}):
                    view_text = "".join(r.get('text', '') for r in v['viewCountText']['runs'])
                pub_time = v.get('publishedTimeText', {}).get('simpleText', '')
                length = v.get('lengthText', {}).get('simpleText', '')
                vid_id = v.get('videoId', '')
                print(f"🎬 VIDEO: [{length}] {title}")
                print(f"   Views: {view_text} | Fecha: {pub_time} | ID: {vid_id}")
