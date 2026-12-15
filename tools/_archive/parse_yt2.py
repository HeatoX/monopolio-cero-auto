import re
import json

with open('yt_page.html', encoding='utf-8') as f:
    text = f.read()

# Buscar videoId y titles en todo el HTML
titles = re.findall(r'\"title\":\{\"runs\":\[\{\"text\":\"(.*?)\"\}\]', text)
labels = re.findall(r'\"aria-label\":\"(.*?)\"', text)

print(f"Total titles: {len(titles)}")
for t in set(titles):
    if len(t) > 15:
        print("TITLE:", t)

print("\n--- Buscando videos con vistas ---")
video_blocks = re.findall(r'\"compactVideoRenderer\":\{.*?\}|\"videoRenderer\":\{.*?\}|\"gridVideoRenderer\":\{.*?\}', text)
print(f"Video blocks: {len(video_blocks)}")

# Buscar descripciones de videos
for m in re.finditer(r'\"title\":\{\"runs\":\[\{\"text\":\"(?P<title>[^\"]+)\"\}\].*?\"viewCountText\":\{\"simpleText\":\"(?P<views>[^\"]+)\"\}.*?\"publishedTimeText\":\{\"simpleText\":\"(?P<time>[^\"]+)\"\}', text, re.DOTALL):
    print(f"- {m.group('title')} | {m.group('views')} | {m.group('time')}")
