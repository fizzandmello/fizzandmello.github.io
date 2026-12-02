#!/usr/bin/env python3
"""Fizz & Mello homepage: refresh 'Latest video' + 'More on YouTube' tiles from the channel feed.
Runs in GitHub Actions (no Claude). Thumbnails are downloaded into img/ so visitors load nothing from Google."""
import html, os, re, sys, urllib.request, xml.etree.ElementTree as ET

CHANNEL = "UCZi0GPs0B698y4F_juT4ZdA"
FEED = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL}"
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
UA = {"User-Agent": "Mozilla/5.0 (fizzandmello.com tile updater)"}

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read()

def thumb(vid):
    # portrait Shorts thumbnail first, then landscape fallbacks
    for name in ("oardefault.jpg", "oar2.jpg", "maxresdefault.jpg", "hqdefault.jpg"):
        try:
            data = get(f"https://i.ytimg.com/vi/{vid}/{name}")
            if len(data) > 3000:
                return data
        except Exception:
            pass
    return None

def main():
    root = ET.fromstring(get(FEED))
    vids = []
    for e in root.findall("a:entry", NS)[:3]:
        vid = e.find("yt:videoId", NS).text
        title = e.find("a:title", NS).text or ""
        title = re.sub(r"\s*\|\s*Fizz\s*&\s*Mello\s*$", "", title).strip()
        vids.append((vid, title))
    if not vids:
        print("feed empty - nothing changed"); return
    page = open("index.html", encoding="utf-8").read()
    tiles = []
    for i, (vid, title) in enumerate(vids):
        data = thumb(vid)
        img = f"img/yt-{vid}.jpg"
        if data:
            open(img, "wb").write(data)
        elif not os.path.exists(img):
            img = "img/profil.jpg"  # never show a broken tile
        t = html.escape(title)
        lazy = "" if i == 0 else ' loading="lazy"'
        tiles.append(f'<a class="tile" href="https://www.youtube.com/shorts/{vid}"><img src="{img}" alt="Video: {t}" width="394" height="700"{lazy}><span class="t">{t}</span></a>')
    latest = tiles[0].replace(' loading="lazy"', "")
    new_page = re.sub(r"(<!-- LATEST-VIDEO:START.*?-->).*?(<!-- LATEST-VIDEO:END -->)",
                      lambda m: m.group(1) + "\n      " + latest + "\n      " + m.group(2), page, flags=re.S)
    new_page = re.sub(r'(<p class="ltitle">).*?(</p>)', lambda m: m.group(1) + html.escape(vids[0][1]) + m.group(2), new_page, count=1, flags=re.S)
    new_page = re.sub(r"(<!-- NEW-ON-YOUTUBE:START.*?-->).*?(<!-- NEW-ON-YOUTUBE:END -->)",
                      lambda m: m.group(1) + '\n  <div class="tiles">\n    ' + "\n    ".join(tiles) + "\n  </div>\n  " + m.group(2), new_page, flags=re.S)
    if new_page != page:
        open("index.html", "w", encoding="utf-8").write(new_page)
        print("index.html updated:", [v for v, _ in vids])
    else:
        print("no change:", [v for v, _ in vids])

if __name__ == "__main__":
    main()
