import json
import re
import urllib.request

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "es-419,es;q=0.9,en;q=0.8",
}


def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=12).read().decode("utf-8", errors="ignore")


def main():
    base = "https://www.youtube.com/@Sapiens360-w4d"
    h_home = fetch(base)
    subs = re.findall(r"([0-9.,]+\s*(?:K|M)?\s*(?:suscriptores|subscribers))", h_home, re.I)
    desc = re.search(r'"description":"([^"]{10,500})"', h_home)
    print("Subs:", subs[:3])
    print("Bio:", desc.group(1) if desc else "N/A")

    h_vids = fetch(base + "/videos")
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", h_vids)
    s = m.group(1) if m else h_vids
    vid_titles = re.findall(r'"videoId":"([a-zA-Z0-9_-]{11})".*?"title":\{"runs":\[\{"text":"([^"]+)"\}\]', s)
    print(f"Videos largos en /videos ({len(vid_titles)}):")
    for vid, t in vid_titles[:15]:
        print(f"  [{vid}] {t}")

    print("\nMuestra de Shorts (duración, vistas, descripción):")
    for sid in ["lo0ZTyVPAuE", "IrTXmQAFpwM", "mHJ3od5hItY", "Ca8uLVb73LI", "iXFos-stBZk"]:
        vh = fetch(f"https://www.youtube.com/shorts/{sid}")
        vw = re.search(r'"viewCount":"(\d+)"', vh)
        dur = re.search(r'"lengthSeconds":"(\d+)"', vh)
        dm = re.search(r'"shortDescription":"([^"]*)"', vh)
        tm = re.search(r'<title>(.*?)</title>', vh)
        print(f"  [{sid}] {dur.group(1) if dur else '?'}s | {vw.group(1) if vw else '?'} vistas | {tm.group(1) if tm else '?'}")
        if dm:
            print(f"      desc: {dm.group(1).replace(chr(92)+'n', ' ')[:200]}")


if __name__ == "__main__":
    main()
