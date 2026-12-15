import urllib.request
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

ids = ['ysBtD0d03j0', '92oQTxxuseo', 'v_G63C43qwg']
titles = [
    'Nintendo: El Oscuro Secreto de 1889 🤯',
    'La Rivalidad que Cambió la Historia de los Superdeportivos - Ferrari vs Lamborghini',
    'El Crimen del Fentanilo: La Verdad sobre Insys'
]

for vid, title in zip(ids, titles):
    try:
        url = 'https://www.youtube.com/watch?v=' + vid
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
        html = urllib.request.urlopen(req, timeout=10).read().decode('utf-8')
        m_views = re.search(r'"viewCount":"(\d+)"', html)
        m_dur = re.search(r'"approxDurationMs":"(\d+)"', html)
        m_date = re.search(r'"uploadDate":"([^"]+)"', html)
        views = m_views.group(1) if m_views else 'N/A'
        dur_s = int(m_dur.group(1)) // 1000 if m_dur else 0
        date = m_date.group(1) if m_date else 'N/A'
        print(f'{title}')
        print(f'   ID: {vid} | Views: {views} | Duración: {dur_s // 60}m {dur_s % 60}s | Fecha: {date}')
    except Exception as e:
        print(f'{vid}: error {e}')
