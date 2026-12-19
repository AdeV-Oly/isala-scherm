#!/usr/bin/env python3
"""
Isala info screen – fetch the IJssel water level at Zutphen from Rijkswaterstaat.

Runs in GitHub Actions every 15 minutes (see .github/workflows/waterstand.yml) and writes
one JSON file that the screen reads. Standard library only, no installs needed.

Usage:  python3 scripts/waterstand.py <output.json>
Env:    STATION       – location code for the water level (optional). Without it, the script
                        reuses the previous code, or looks Zutphen up in the catalogue.
        TEMP_STATION  – location code for water temperature (optional). Without it: the level
                        station, else the nearest IJssel station with recent data.

API docs: https://ddapi20-waterwebservices.rijkswaterstaat.nl/swagger-ui/index.html
"""
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request

BASE = "https://ddapi20-waterwebservices.rijkswaterstaat.nl"
SEARCH = "zutphen"            # catalogue lookup: location name or code contains this
PREFER = "noord"              # club rules refer to "Zutphen Noord"; preferred when present
MISSING = 99999               # Rijkswaterstaat marks missing values with 999999999
UTC = dt.timezone.utc


def log(*a):
    print(*a, flush=True)


def post(path, body):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json",
                 "User-Agent": "isala-scherm (github.com/AdeV-Oly/isala-scherm)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            raw = r.read()
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        text = e.read().decode(errors="replace")[:500]
        log(f"HTTP {e.code} on {path}: {text}")
        if e.code in (204, 404) or "geen" in text.lower():   # "Geen gegevens gevonden"
            return {}
        raise


def iso(t):
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.000+00:00")


def parse_time(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(UTC)


# ---------- station lookup ----------
def walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


_catalogue = None


def find_candidates(search=(SEARCH,)):
    global _catalogue
    if _catalogue is None:
        log("Downloading the catalogue (can take ~30 s)…")
        _catalogue = post("/METADATASERVICES/OphalenCatalogus",
                          {"CatalogusFilter": {"Grootheden": True, "Hoedanigheden": True, "Eenheden": True, "Compartimenten": True}})
    cat = _catalogue
    seen, out = set(), []
    for d in walk(cat):
        code, name = d.get("Code"), d.get("Naam")
        if isinstance(code, str) and isinstance(name, str) and code not in seen:
            hit = next((i for i, q in enumerate(search) if q in name.lower() or q in code.lower()), None)
            if hit is not None:
                seen.add(code)
                out.append({"code": code, "name": name, "_rank": hit})
    out.sort(key=lambda c: (c["_rank"], PREFER not in c["name"].lower() and PREFER not in c["code"].lower(), c["code"]))
    for c in out:
        c.pop("_rank")
    log("Candidates:", json.dumps(out, ensure_ascii=False))
    return out


# Water temperature isn't measured everywhere: try Zutphen first, then the nearest IJssel stations.
TEMP_SEARCH = ("zutphen", "deventer", "olst", "wijhe", "doesburg", "westervoort", "lobith")
# Loose filter on purpose: only compartment + quantity. Unit/reference codes differ per station,
# and a wrong one silently returns nothing. The response tells us the real codes.
TEMP_FILTER = {"Compartiment": {"Code": "OW"}, "Grootheid": {"Code": "T"}}


def latest_temperatures(codes):
    """One request: latest water temperature for each location code that has one."""
    resp = post("/ONLINEWAARNEMINGENSERVICES/OphalenLaatsteWaarnemingen", {
        "LocatieLijst": [{"Code": c} for c in codes],
        "AquoPlusWaarnemingMetadataLijst": [{"AquoMetadata": TEMP_FILTER}],
    })
    found = {}
    for w in resp.get("WaarnemingenLijst", []) or []:
        meta = w.get("AquoMetadata") or {}
        code = (w.get("Locatie") or {}).get("Code")
        g = (meta.get("Grootheid") or {}).get("Code")
        unit = (meta.get("Eenheid") or {}).get("Code")
        if g != "T" or not code:
            continue
        for m in w.get("MetingenLijst", []) or []:
            v = (m.get("Meetwaarde") or {}).get("Waarde_Numeriek")
            t = m.get("Tijdstip")
            if v is None or t is None or abs(v) >= MISSING or not (-5 < v < 40):
                continue
            t = parse_time(t)
            if code not in found or t > found[code][0]:
                found[code] = (t, float(v), unit)
    if not found:
        log("Temperature: nothing usable. Response (first 1500 chars):", json.dumps(resp, ensure_ascii=False)[:1500])
    for code, (t, v, unit) in found.items():
        log(f"Temperature {code}: {v} {unit} at {iso(t)}")
    return found


def water_temperature(station, previous, now):
    prev = (previous.get("temperature") or {}).get("station") or {}
    pinned = os.environ.get("TEMP_STATION") or prev.get("code")
    names = {station["code"]: station["name"]}
    if pinned:
        # Reuse the stored name only if it belongs to this code; else derive one ("eefde.sluis.beneden" -> "Eefde")
        names.setdefault(pinned, prev.get("name") if prev.get("code") == pinned else pinned.split(".")[0].title())
        order = [pinned]
    else:
        cands = find_candidates(TEMP_SEARCH)
        names.update({c["code"]: c["name"] for c in cands})
        order = [station["code"]] + [c["code"] for c in cands if c["code"] != station["code"]]

    found = latest_temperatures(order)
    recent = [c for c in order if c in found and found[c][0] > now - dt.timedelta(hours=12)]
    if not recent and pinned:
        log(f"Temperature: {pinned} has no recent value" + ("; TEMP_STATION is pinned, so leaving it out" if os.environ.get("TEMP_STATION") else "; searching again"))
        return water_temperature(station, {}, now) if not os.environ.get("TEMP_STATION") else None
    if not recent:
        log("No water temperature found nearby; leaving it out.")
        return None
    code = recent[0]                     # first in order = closest to Zutphen
    t, v, unit = found[code]
    log(f"Using water temperature from {code}")
    return {"station": {"code": code, "name": names.get(code, code)}, "time": iso(t), "celsius": round(v, 1), "unit": unit}


# ---------- measurements ----------
LEVEL = {"Compartiment": {"Code": "OW"}, "Grootheid": {"Code": "WATHTE"},
         "Eenheid": {"Code": "cm"}, "Hoedanigheid": {"Code": "NAP"}}


def series(code, proces, start, end, meta=LEVEL):
    body = {"Locatie": {"Code": code},
            "AquoPlusWaarnemingMetadata": {"AquoMetadata": dict(meta, ProcesType=proces)},
            "Periode": {"Begindatumtijd": iso(start), "Einddatumtijd": iso(end)}}
    try:
        resp = post("/ONLINEWAARNEMINGENSERVICES/OphalenWaarnemingen", body)
    except urllib.error.HTTPError:
        log(f"Retrying {code}/{proces} with a looser filter")
        loose = {k: v for k, v in meta.items() if k in ("Compartiment", "Grootheid")}
        body["AquoPlusWaarnemingMetadata"]["AquoMetadata"] = loose
        try:
            resp = post("/ONLINEWAARNEMINGENSERVICES/OphalenWaarnemingen", body)
        except urllib.error.HTTPError:
            return []
    want = meta["Grootheid"]["Code"]

    points = {}
    for w in resp.get("WaarnemingenLijst", []) or []:
        pt = (w.get("AquoMetadata") or {}).get("ProcesType")
        if isinstance(pt, dict):
            pt = pt.get("Code")
        if pt and str(pt).lower() != proces:
            continue
        g = ((w.get("AquoMetadata") or {}).get("Grootheid") or {}).get("Code")
        if g and g != want:
            continue
        for m in w.get("MetingenLijst", []) or []:
            v = (m.get("Meetwaarde") or {}).get("Waarde_Numeriek")
            t = m.get("Tijdstip")
            if v is None or t is None or abs(v) >= MISSING:
                continue
            points[parse_time(t)] = float(v)
    return sorted(points.items())


def hourly(points):
    """Keep the last value per hour: plenty for a chart, small file."""
    buckets = {}
    for t, v in points:
        buckets[t.replace(minute=0, second=0, microsecond=0)] = (t, v)
    return [[iso(t), round(v)] for t, v in sorted(buckets.values())]


def main(out_path):
    now = dt.datetime.now(UTC)
    previous = {}
    if os.path.exists(out_path):
        try:
            previous = json.load(open(out_path))
        except Exception:
            pass

    code = os.environ.get("STATION") or (previous.get("station") or {}).get("code")
    candidates = previous.get("candidates") or []
    tried = [{"code": code, "name": (previous.get("station") or {}).get("name", code)}] if code else []
    if not code:
        candidates = find_candidates()
        tried = candidates

    station, past = None, []
    for c in tried:
        past = series(c["code"], "meting", now - dt.timedelta(hours=48), now)
        log(f"{c['code']}: {len(past)} measurements in the last 48 h")
        if past and past[-1][0] > now - dt.timedelta(hours=24):
            station = c
            break
    if not station:
        log("No recent water level found. Set STATION in the workflow to a code from the candidates above.")
        sys.exit(1)

    future = series(station["code"], "verwachting", now, now + dt.timedelta(hours=72))
    future = [(t, v) for t, v in future if t > past[-1][0]]
    log(f"{station['code']}: {len(future)} forecast values")

    try:                                   # temperature is optional: never lose the level over it
        temperature = water_temperature(station, previous, now)
    except Exception as e:
        log(f"Temperature lookup failed ({e!r}); keeping the previous value if any")
        temperature = previous.get("temperature")

    t_last, v_last = past[-1]
    ref = [v for t, v in past if t <= t_last - dt.timedelta(hours=6)]
    change6h = round(v_last - ref[-1]) if ref else None

    data = {
        "source": "Rijkswaterstaat (waterinfo.rws.nl), CC0",
        "fetchedAt": iso(now),
        "station": station,
        "candidates": candidates,
        "unit": "cm NAP",
        "latest": {"time": iso(t_last), "cm": round(v_last)},
        "change6h": change6h,
        "past": [p for p in hourly(past) if p[0] != iso(t_last)] + [[iso(t_last), round(v_last)]],
        "forecast": hourly(future),
        "temperature": temperature,
    }
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    log(f"Latest {station['code']}: {v_last:.0f} cm NAP at {iso(t_last)}; change 6 h: {change6h}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "waterstand.json")
