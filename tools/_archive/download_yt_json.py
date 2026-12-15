import urllib.request
import re
import json

req = urllib.request.Request(
    'https://www.youtube.com/@MONOPOLIOCERO/videos',
    headers={
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept-Language': 'es-ES,es;q=0.9'
    }
)

html = urllib.request.urlopen(req).read().decode('utf-8')
open('raw_yt_channel.html', 'w', encoding='utf-8').write(html)

# Extraer ytInitialData
m = re.search(r'var ytInitialData = ({.*?});</script>', html)
if m:
    with open('yt_data.json', 'w', encoding='utf-8') as f:
        f.write(m.group(1))
    print("yt_data.json guardado con éxito. Tamaño:", len(m.group(1)))
else:
    print("No se encontró ytInitialData")
