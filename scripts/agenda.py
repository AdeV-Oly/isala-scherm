#!/usr/bin/env python3
"""
Isala info screen – upcoming club activities from zrzv-isala.nl/totale-kalender (e-Captain).

Runs in GitHub Actions every hour (see .github/workflows/agenda.yml) and writes one JSON file
with the next activities. Standard library only.

Usage:  python3 scripts/agenda.py <output.json>
Env:    AGENDA_COUNT – number of activities to keep (default 10; the slide shows 5)

The page is one table: month rows ("januari") and activity rows. An activity row has:
  1. a narrow cell whose hover text (title attribute) is the category; coloured only for Wedstrijd
  2. the day number   3. month + weekday   4. "16:00 tot 18:00" (empty if no time)
  5. the activity link + location   6. icons (details, register)
The year is in the table header; it goes up by one when the months wrap around (december → januari).
If e-Captain changes this layout, the script fails loudly (red badge) instead of publishing junk.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from zoneinfo import ZoneInfo

URL = "https://www.zrzv-isala.nl/totale-kalender"
COUNT = int(os.environ.get("AGENDA_COUNT") or 10)
TZ = ZoneInfo("Europe/Amsterdam")
MONTHS = {m: i + 1 for i, m in enumerate(
    "januari februari maart april mei juni juli augustus september oktober november december".split())}
ACTIVITY = re.compile(r"/activiteiten/(\d+)/([^/?#]+)/?$")


def log(*a):
    print(*a, flush=True)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "isala-scherm (github.com/AdeV-Oly/isala-scherm)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", errors="replace")


class Table(HTMLParser):
    """Turns every <tr> into a list of cells; each cell keeps its text pieces (split at <br>),
    links and title attributes. Also remembers header text (for the year)."""

    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base, self.rows, self.headers = base, [], []
        self.row = self.cell = None
        self._a = None
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self._skip += 1
            return
        if tag == "tr":
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell = {"tag": tag, "parts": [""], "links": [], "titles": []}
            self.row.append(self.cell)
        if self.cell is None:
            return
        if a.get("title"):
            self.cell["titles"].append(a["title"].strip())
        if tag == "br":
            self.cell["parts"].append("")
        elif tag == "a" and a.get("href"):
            self._a = {"href": urllib.parse.urljoin(self.base, a["href"]), "text": ""}
            self.cell["links"].append(self._a)

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)
        elif tag == "a":
            self._a = None
        elif tag in ("td", "th"):
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = self.cell = None

    def handle_data(self, data):
        if self._skip:
            return
        if self.cell is not None:
            self.cell["parts"][-1] += data
            if self._a is not None:
                self._a["text"] += data
            if self.cell["tag"] == "th":
                self.headers.append(data)
        else:
            self.headers.append(data) if re.fullmatch(r"\s*20\d\d\s*", data) else None


def clean(s):
    return re.sub(r"\s+", " ", s.replace("\u00ad", "")).strip()       # also drop soft hyphens


def parse(body, today):
    t = Table(URL)
    t.feed(body)
    years = [int(y) for y in re.findall(r"\b(20\d\d)\b", " ".join(t.headers))]
    year = years[0] if years else today.year
    log(f"Table: {len(t.rows)} rows; year from header: {years[:1] or 'none, using ' + str(year)}")

    items, last_month = [], None
    for row in t.rows:
        texts = [clean(" ".join(c["parts"])) for c in row]
        link = next((l for c in row for l in c["links"] if ACTIVITY.search(urllib.parse.urlparse(l["href"]).path)), None)
        if not link:
            continue
        joined = " ".join(texts).lower()
        day = next((int(x) for x in texts if re.fullmatch(r"\d{1,2}", x)), None)
        month = next((MONTHS[w] for w in re.findall(r"[a-z]+", joined) if w in MONTHS), None)
        if not day or not month:
            log(f"  skipped (no date): {texts}")
            continue
        if last_month and month < last_month:
            year += 1                                  # december -> januari
        last_month = month
        try:
            date = dt.date(year, month, day)
            if date < today - dt.timedelta(days=60):   # page lists upcoming items: header year must be off
                year += 1
                date = dt.date(year, month, day)
        except ValueError:
            log(f"  skipped (bad date {year}-{month}-{day}): {texts}")
            continue

        times = re.findall(r"\b(\d{1,2}:\d{2})\b", joined)
        name_cell = next(c for c in row if link in c["links"])
        parts = [clean(p) for p in name_cell["parts"] if clean(p)]
        name = clean(link["text"]) or (parts[0] if parts else "")
        location = next((p for p in parts if p != name), None)
        category = next((ti for ti in row[0]["titles"] if ti), None) if row else None

        items.append({
            "date": date.isoformat(),
            "start": times[0].zfill(5) if times else None,
            "end": times[1].zfill(5) if len(times) > 1 else None,
            "title": name,
            "location": location,
            "category": category,
            "url": link["href"].split("/inschrijven")[0],
        })
    return items


def main(out_path):
    today = dt.datetime.now(TZ).date()
    items = parse(get(URL), today)
    upcoming = [i for i in items if i["date"] >= today.isoformat()][:COUNT]
    log(f"Found {len(items)} activities, {len(upcoming)} from today on:")
    for i in upcoming:
        log(f"- {i['date']} {i['start'] or '     '} {i['title']} | {i['location']} | {i['category']}")
    if not items:
        log("No activities found: the page layout may have changed.")
        sys.exit(1)

    data = {"source": URL, "fetchedAt": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "items": upcoming}
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "agenda.json")
