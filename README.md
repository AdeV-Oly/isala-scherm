# Isala info screen

[![Waterstand Zutphen](https://github.com/AdeV-Oly/isala-scherm/actions/workflows/waterstand.yml/badge.svg)](https://github.com/AdeV-Oly/isala-scherm/actions/workflows/waterstand.yml)

Live web pages for the canteen screen (PlaySignage, Website plugin), hosted with GitHub Pages:
`https://adev-oly.github.io/isala-scherm/<folder>/<file>.html`

## Structure

```
core/            shared by every page – keep this folder at the top of the repo
  base.css       colours and fonts
  weather.js     weather: settings, Open-Meteo fetch, conversions, icons, stale handling, scaling
  sun.js         sunrise/sunset for Zutphen, calculated locally (no internet needed)
  water.js       water level: reads waterstand.json, limits, trend, stale handling, scaling
weer/            weather slide + its modules
klok/            "Vandaag" slide (clock + sun) + its modules
water/           water-level slide + its modules
scripts/
  waterstand.py  fetches the IJssel level at Zutphen from Rijkswaterstaat (run by GitHub Actions)
.github/workflows/
  waterstand.yml runs waterstand.py every 15 min and publishes waterstand.json on the "data" branch
```

Every page loads `../core/…`, so pages must sit exactly one folder below `core/`.

## Pages

| Page | What it is | Design size (scales to the zone) |
|---|---|---|
| `weer/slide.html` | Complete weather slide (chrome + all weather modules). One full-screen zone | 1920 × 1080 |
| `weer/now.html` | Icon, temperature, conditions, feels-like | 760 × 520 |
| `weer/wind.html` | Wind in Bft, direction, gusts, scale with the limit marked | 760 × 380 |
| `weer/forecast.html` | Wind in Bft for the coming hours; red at or above the limit | 760 × 220 |
| `weer/advice.html` | "Vanaf 5 Bft niet roeien", red when the limit is reached now or expected | 900 × 120 |
| `weer/status.html` | Source and last update; red when data is old or missing | 900 × 64 |
| `weer/preview.html` | Test page only | – |
| `klok/vandaag.html` | Complete "Vandaag" slide (chrome + clock + sun card). One full-screen zone | 1920 × 1080 |
| `klok/clock.html` | Time and date from the screen's own clock | 760 × 480 |
| `klok/sun.html` | Sunset (sunrise when dark), daylight left; red in the last hour and when dark | 800 × 560 |
| `water/slide.html` | Complete water-level slide (chrome + level + chart). One full-screen zone | 1920 × 1080 |
| `water/level.html` | Level in m +NAP, 6-hour trend, red above 6,50 / 7,00 m or when the forecast crosses 6,50 m | 780 × 620 |
| `water/temp.html` | Water temperature (nearest station with data); red below 15 °C and below 10 °C | 780 × 180 |
| `water/chart.html` | Last 2 days measured + Rijkswaterstaat forecast, with the 6,50 and 7,00 m lines | 800 × 600 |

Full slides have their own background, title, wave and ISALA, because a Website zone is drawn on
top of other PlaySignage layers. Module pages are transparent, for use in separate zones.

## URL parameters

- `?v=2` – changes nothing on the page, but makes PlaySignage load it fresh. Raise it after every update.
- `?bg=3B3B7E` – background colour (hex without #). Modules default to transparent.
- `?limit=5` – Beaufort limit for "niet roeien" (weather pages).
- `?hours=4` – number of forecast hours (forecast module).
- `?outline` – show module borders (full slides and preview).

## Water-level data (GitHub Actions)

The screen can't reliably call Rijkswaterstaat directly, so a scheduled GitHub Action does it:

1. Every 15 minutes `scripts/waterstand.py` asks Rijkswaterstaat for the last 48 h of measurements
   and the forecast at Zutphen (water height, cm +NAP).
2. It writes `waterstand.json` to the `data` branch (one commit, force-pushed, so no history builds up).
3. The pages read `https://raw.githubusercontent.com/AdeV-Oly/isala-scherm/data/waterstand.json`.

First run: the script looks up all locations with "zutphen" in the catalogue, prefers "Zutphen Noord",
and uses the first one with recent data. The log lists the candidates. To force a station, set `STATION`
in `.github/workflows/waterstand.yml`. Limits (6,50 and 7,00 m) are in `CONFIG` in `core/water.js`.

Water temperature isn't measured at every gauge. The script tries the level station first, then the
nearest IJssel stations (Deventer, Olst, Doesburg, Westervoort, Lobith) and remembers the first with recent
data; the slide names that station when it isn't Zutphen. Force one with `TEMP_STATION` in the workflow.
Temperature limits (15 and 10 °C) are in `CONFIG.tempLimits` in `core/water.js`.

Data: Rijkswaterstaat, public domain (CC0).

## Safety behaviour

- Weather data older than 45 minutes is dimmed and the status module turns red.
- A water-level measurement older than 90 minutes is dimmed and flagged; warnings and reassurances are hidden.
- The advice module never warns or reassures on old data; it falls back to the plain rule.
- Weather models don't see river fog or local gusts. The screen is indicative; the reglement and
  the steersperson decide.

## Credits

Weather data: [Open-Meteo](https://open-meteo.com). Keep the status module (or another credit) visible.
