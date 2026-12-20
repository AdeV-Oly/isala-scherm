#!/usr/bin/env python3
"""
Isala info screen – latest club news from zrzv-isala.nl (e-Captain).

Runs in GitHub Actions every hour (see .github/workflows/nieuws.yml) and writes one JSON file
with the newest articles: title, date, category, intro, photo, link. Standard library only.

Usage:  python3 scripts/nieuws.py <output.json>
Env:    NEWS_COUNT – number of articles (default 3)

The site has no RSS feed, so this reads the HTML. Photo, in order of preference:
  1. a photo inside the article that isn't part of the site layout (logo, sponsor, header)
  2. the article's share image (og:image), unless it's the site-wide default
  3. the thumbnail next to the article on the news overview
  4. none – the slide then shows a plain tile
If e-Captain changes its layout, this script fails loudly (red badge) instead of publishing junk.
"""
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

SITE = "https://www.zrzv-isala.nl"
OVERVIEW = SITE + "/nieuws/overzicht"
COUNT = int(os.environ.get("NEWS_COUNT") or 3)
SUFFIX = re.compile(r"\s*-\s*ZRZV Isala.*$", re.I)          # " - ZRZV Isala (powered by e-captain.nl)"
NOT_ARTICLES = {"overzicht", "archief", "rss"}
MONTHS = {m: i + 1 for i, m in enumerate(
    "januari februari maart april mei juni juli augustus september oktober november december".split())}


def log(*a):
    print(*a, flush=True)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "isala-scherm (github.com/AdeV-Oly/isala-scherm)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", errors="replace")


def exists(url):
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "isala-scherm"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status == 200 and r.headers.get_content_type().startswith("image/")
    except Exception:
        return False


class Page(HTMLParser):
    """Collects what we need from a page: links (in order), images, meta tags, h1 text, plain text."""

    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base, self.links, self.imgs, self.meta = base, [], [], {}
        self.h1, self.text, self._in_h1, self._skip = [], [], False, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self._skip += 1
        elif tag == "a" and a.get("href"):
            self.links.append(urllib.parse.urljoin(self.base, a["href"]))
        elif tag == "img" and (a.get("src") or a.get("data-src")):
            src = urllib.parse.urljoin(self.base, a.get("data-src") or a["src"])
            self.imgs.append({"src": src, "alt": a.get("alt") or "", "pos": len(self.links)})
        elif tag == "meta" and a.get("content"):
            key = a.get("property") or a.get("name")
            if key:
                self.meta.setdefault(key.lower(), a["content"])
        elif tag == "h1":
            self._in_h1 = True

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)
        elif tag == "h1":
            self._in_h1 = False

    def handle_data(self, data):
        if self._skip:
            return
        if self._in_h1:
            self.h1.append(data)
        self.text.append(data)

    @property
    def plain(self):
        return re.sub(r"\s+", " ", " ".join(self.text))


def parse(url, body):
    p = Page(url)
    p.feed(body)
    return p


def article_slug(href):
    path = urllib.parse.urlparse(href).path.rstrip("/")
    m = re.fullmatch(r"/nieuws/([^/?#]+)", path)
    return m.group(1) if m and m.group(1).lower() not in NOT_ARTICLES else None


def parse_date(text):
    m = re.search(r"Geplaatst op (\d{1,2})-(\d{1,2})-(\d{4})", text)
    if m:
        d, mo, y = map(int, m.groups())
        return dt.date(y, mo, d)
    m = re.search(r"(\d{1,2}) (" + "|".join(MONTHS) + r") (\d{4})", text, re.I)
    if m:
        return dt.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)))
    return None


def better_size(src):
    """e-Captain keeps sizes side by side (…-small.jpg, …-full.jpg): prefer the full one."""
    m = re.match(r"(.*?)-(?:\d+-)?(?:small|medium|thumb|large)(\.\w+)$", src)
    if m:
        full = m.group(1) + "-full" + m.group(2)
        if full != src and exists(full):
            return full
    return src


def main(out_path):
    overview = parse(OVERVIEW, get(OVERVIEW))
    site_default = overview.meta.get("og:image")

    # Articles in page order, with the thumbnail (if any) that sits just before or at each link
    order, thumbs = [], {}
    for i, href in enumerate(overview.links):
        slug = article_slug(href)
        if slug and slug not in order:
            order.append(slug)
            near = [im for im in overview.imgs if im["pos"] in (i, i + 1)]
            if near:
                thumbs[slug] = near[0]["src"]
    log(f"Overview: {len(order)} articles found; first {COUNT}: {order[:COUNT]}")
    if len(order) < COUNT:
        log("Too few articles found: the page layout may have changed.")
        sys.exit(1)

    pages = {}
    for slug in order[:COUNT]:
        url = f"{SITE}/nieuws/{slug}"
        pages[slug] = (url, parse(url, get(url)))

    # Images on every article page are site layout (logo, sponsor, header): ignore those
    sets = [set(im["src"] for im in p.imgs) for _, p in pages.values()]
    layout = set.intersection(*sets) if len(sets) > 1 else set()
    layout |= set(im["src"] for im in overview.imgs) - set(thumbs.values())

    items = []
    for slug in order[:COUNT]:
        url, p = pages[slug]
        title = SUFFIX.sub("", html.unescape(p.meta.get("og:title") or "".join(p.h1) or slug)).strip()
        body_imgs = [im["src"] for im in p.imgs if im["src"] not in layout and not re.search(r"logo|icon|sponsor|banner", im["src"], re.I)]
        og = p.meta.get("og:image")
        if body_imgs:
            image, how = body_imgs[0], "article photo"
        elif og and og != site_default:
            image, how = urljoin(url, og), "og:image"
        elif slug in thumbs:
            image, how = thumbs[slug], "overview thumbnail"
        else:
            image, how = None, "none"
        if image:
            image = better_size(image)
        cat = re.search(r"Categorie:\s*([A-Za-zÀ-ÿ' -]{2,40}?)(?:\s{2,}|$|\s[A-Z«])", p.plain)
        date = parse_date(p.plain)
        intro = html.unescape(p.meta.get("og:description") or p.meta.get("description") or "").strip()
        items.append({
            "title": title,
            "date": date.isoformat() if date else None,
            "category": cat.group(1).strip() if cat else None,
            "intro": (intro[:157] + "…") if len(intro) > 160 else intro,
            "url": url,
            "image": image,
        })
        log(f"- {title} | {date} | photo: {how} -> {image}")

    data = {"source": OVERVIEW, "fetchedAt": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "items": items}
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def urljoin(base, url):
    return urllib.parse.urljoin(base, url)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "nieuws.json")
