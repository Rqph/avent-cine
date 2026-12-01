"""Lit une liste Letterboxd (URL complète ou lien boxd.it) et écrit data/imported.json.

Usage : python scripts/import_list.py <url>
"""
import html as H, json, re, sys, time
from pathlib import Path
from curl_cffi import requests

ROOT = Path(__file__).resolve().parent.parent
s = requests.Session(impersonate="chrome")

url = sys.argv[1].strip()
r = s.get(url, timeout=30, allow_redirects=True)
base = re.sub(r"/page/\d+/?$", "", str(r.url).split("?")[0]).rstrip("/") + "/"
print("Liste :", base, r.status_code)
first = r.text

def meta(page, prop):
    m = re.search(rf'<meta (?:property|name)="{prop}" content="([^"]*)"', page)
    return H.unescape(m.group(1)) if m else ""

slugs, page, n = [], first, 1
while True:
    found = re.findall(r'data-(?:film|item)-slug="([a-z0-9-]+)"', page)
    if not found:
        found = re.findall(r'data-target-link="/film/([a-z0-9-]+)/"', page)
    for sl in found:
        if sl not in slugs:
            slugs.append(sl)
    if f'/page/{n + 1}/' not in page:
        break
    n += 1
    time.sleep(1.5)
    page = s.get(f"{base}page/{n}/", timeout=30).text

notes = {}
for m in re.finditer(r'data-(?:film|item)-slug="([a-z0-9-]+)".*?(?=data-(?:film|item)-slug=|$)', first, re.S):
    blk = m.group(0)
    d = re.search(r'<div class="body-text[^"]*"[^>]*>(.*?)</div>', blk, re.S)
    if d:
        notes[m.group(1)] = re.sub(r"<[^>]+>", "", H.unescape(d.group(1))).strip()

films = []
for sl in slugs:
    time.sleep(1.2)
    p = s.get(f"https://letterboxd.com/film/{sl}/", timeout=30).text
    t = meta(p, "og:title")
    m = re.match(r"^(.*?)\s*\((\d{4})\)$", t)
    title, year = (m.group(1), int(m.group(2))) if m else (t or sl, 0)
    films.append({"slug": sl, "title": title, "year": year, "note": notes.get(sl, "")})
    print(f"- {title} ({year}) [{sl}]")

out = {"url": base, "title": meta(first, "og:title"), "description": meta(first, "og:description"), "films": films}
(ROOT / "data" / "imported.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(len(films), "films")
