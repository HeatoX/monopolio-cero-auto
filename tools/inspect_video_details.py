import json
import re
import urllib.request

video_ids = [
    "8fJd_SDDPOs", # 10 views (Palantir)
    "sedlsez3uy0", # 1 view (CIA)
    "0RZ5F9bbIFQ", # 3 views (Conspiracion automotriz)
    "2vLVPaWmIwc", # 1.2K views (Boeing)
    "Y_sQV8ceEtE", # 1.1K views (Coca Cola vs Pepsi)
    "KTezywdAG0g", # 810 views (Cooper)
]

for vid in video_ids:
    url = f"https://www.youtube.com/shorts/{vid}"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0 Safari/537.36"}
    )
    try:
        html = urllib.request.urlopen(req, timeout=10).read().decode("utf-8", errors="ignore")
        title_m = re.search(r'<title>(.*?)</title>', html)
        desc_m = re.search(r'"description":\{"simpleText":"(.*?)"\}', html)
        date_m = re.search(r'"uploadDate":"(.*?)"', html)
        date_pub = re.search(r'"publishDate":"(.*?)"', html)
        keywords = re.findall(r'"keywords":(\[.*?\])', html)
        
        print(f"=== VIDEO: {vid} ===")
        print("Title:", title_m.group(1) if title_m else "N/A")
        print("UploadDate:", date_m.group(1) if date_m else "N/A", "| PublishDate:", date_pub.group(1) if date_pub else "N/A")
        if desc_m:
            print("Description:", desc_m.group(1)[:200])
        if keywords:
            print("Keywords:", keywords[0][:200])
        print()
    except Exception as e:
        print(f"Error {vid}: {e}")
