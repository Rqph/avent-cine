"""Récupère affiche, réalisateur et note Letterboxd des films du calendrier par défaut.

Lit les slugs Letterboxd dans index.html (bloc DEFAULT) et écrit data/films.json.
Tourne dans GitHub Actions (voir .github/workflows/scrape.yml).
Repli facultatif sur TMDB si le secret TMDB_API_KEY est défini.
"""
import json, os, re, sys, time
from pathlib import Path

from curl_cffi import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "films.json"
TMDB_KEY = os.environ.get("TMDB_API_KEY", "").strip()

html = (ROOT / "index.html").read_text(encoding="utf-8")
films = re.findall(r'\["([^"]+)",(\d{4}),"([a-z0-9-]+)"', html)
if not films:
    sys.exit("Aucun film trouvé dans index.html")

data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
session = requests.Session(impersonate="chrome")


def from_letterboxd(slug):
    r = session.get(f"https://letterboxd.com/film/{slug}/", timeout=30)
    if r.status_code != 200:
        print(f"  letterboxd {slug}: HTTP {r.status_code}")
        return None
    page = r.text
    info = {}
    m = re.search(r'<script type="application/ld\+json">\s*(?:/\*.*?\*/)?\s*(\{.*?\})\s*(?:/\*.*?\*/)?\s*</script>', page, re.S)
    if m:
        try:
            ld = json.loads(m.group(1))
            if ld.get("image"):
                info["poster"] = ld["image"]
            d = ld.get("director") or []
            if isinstance(d, dict):
                d = [d]
            names = [x.get("name") for x in d if x.get("name")]
            if names:
                info["director"] = ", ".join(names)
            rating = (ld.get("aggregateRating") or {}).get("ratingValue")
            if rating:
                info["rating"] = round(float(rating), 2)
        except (ValueError, AttributeError):
            pass
    if "poster" not in info:
        og = re.search(r'<meta property="og:image" content="([^"]+)"', page)
        if og:
            info["poster"] = og.group(1)
    t = re.search(r'data-tmdb-id="(\d+)"', page)
    if t:
        info["tmdb"] = int(t.group(1))
    return info or None


def from_tmdb(title, year):
    if not TMDB_KEY:
        return None
    r = requests.get("https://api.themoviedb.org/3/search/movie",
                     params={"api_key": TMDB_KEY, "query": title, "year": year, "language": "fr-FR"}, timeout=30)
    res = (r.json().get("results") or []) if r.status_code == 200 else []
    if not res or not res[0].get("poster_path"):
        return None
    return {"poster": "https://image.tmdb.org/t/p/w500" + res[0]["poster_path"], "tmdb": res[0]["id"]}


ok = 0
for title, year, slug in films:
    print(f"- {slug}")
    info = None
    try:
        info = from_letterboxd(slug)
    except Exception as e:  # réseau, Cloudflare…
        print(f"  erreur letterboxd: {e}")
    if not info or "poster" not in info:
        try:
            extra = from_tmdb(title, year)
            if extra:
                info = {**(info or {}), **extra}
        except Exception as e:
            print(f"  erreur tmdb: {e}")
    if info:
        data[slug] = {**data.get(slug, {}), **info}
        ok += 1
    time.sleep(1.5)

OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
print(f"{ok}/{len(films)} films enrichis")
