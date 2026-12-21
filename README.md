# Isala info screen

[![Waterstand Zutphen](https://github.com/AdeV-Oly/isala-scherm/actions/workflows/waterstand.yml/badge.svg)](https://github.com/AdeV-Oly/isala-scherm/actions/workflows/waterstand.yml)
[![Nieuws Isala](https://github.com/AdeV-Oly/isala-scherm/actions/workflows/nieuws.yml/badge.svg)](https://github.com/AdeV-Oly/isala-scherm/actions/workflows/nieuws.yml)
[![Agenda Isala](https://github.com/AdeV-Oly/isala-scherm/actions/workflows/agenda.yml/badge.svg)](https://github.com/AdeV-Oly/isala-scherm/actions/workflows/agenda.yml)

Live web pages for the canteen screen (PlaySignage, Website plugin), hosted with GitHub Pages:
`https://adev-oly.github.io/isala-scherm/<folder>/<file>.html`

## Structure

```
core/            shared by every page – keep this folder at the top of the repo
  base.css       colours and fonts
  weather.js     weather: settings, Open-Meteo fetch, conversions, icons, stale handling, scaling
  sun.js         sunrise/sunset for Zutphen, calculated locally (no internet needed)
  water.js       water level: reads waterstand.json, limits, trend, stale handling, scaling
  news.js        news: reads nieuws.json, dates, "Nieuw" tag
  agenda.js      agenda: reads agenda.json, "Vandaag"/"Morgen", countdown
weer/            weather slide + its modules
klok/            "Vandaag" slide (clock + sun) + its modules
water/           water-level slide + its modules
news/            news slide + its tile module
agenda/          agenda slide + its list module
scripts/
  waterstand.py  fetches the IJssel level at Zutphen from Rijkswaterstaat (run by GitHub Actions)
  nieuws.py      reads the latest news from zrzv-isala.nl (run by GitHub Actions)
  agenda.py      reads upcoming activities from zrzv-isala.nl/totale-kalender (run by GitHub Actions)
.github/workflows/
  waterstand.yml runs waterstand.py every 15 min and publishes waterstand.json on the "data" branch
  nieuws.yml     runs nieuws.py every hour and publishes nieuws.json on the "data-nieuws" branch
  agenda.yml     runs agenda.py every hour and publishes agenda.json on the "data-agenda" branch
```

Every page loads `../core/…`, so pages must sit exactly one folder below `core/`.

## Pages

| Page | What it is | Design size (scales to the zone) |
|---|---|---|
| [weer/slide.html](https://adev-oly.github.io/isala-scherm/weer/slide.html) | Complete weather slide (chrome + all weather modules). One full-screen zone | 1920 × 1080 |
| [weer/now.html](https://adev-oly.github.io/isala-scherm/weer/now.html) | Icon, temperature, conditions, feels-like | 760 × 520 |
| [weer/wind.html](https://adev-oly.github.io/isala-scherm/weer/wind.html) | Wind in Bft, direction, gusts, scale with the limit marked | 760 × 380 |
| [weer/forecast.html](https://adev-oly.github.io/isala-scherm/weer/forecast.html) | Wind in Bft for the coming hours; red at or above the limit | 760 × 220 |
| [weer/advice.html](https://adev-oly.github.io/isala-scherm/weer/advice.html) | "Vanaf 5 Bft niet roeien", red when the limit is reached now or expected | 900 × 120 |
| [weer/status.html](https://adev-oly.github.io/isala-scherm/weer/status.html) | Source and last update; red when data is old or missing | 900 × 64 |
| [weer/preview.html](https://adev-oly.github.io/isala-scherm/weer/preview.html) | Test page only | – |
| [klok/vandaag.html](https://adev-oly.github.io/isala-scherm/klok/vandaag.html) | Complete "Vandaag" slide (chrome + clock + sun card). One full-screen zone | 1920 × 1080 |
| [klok/clock.html](https://adev-oly.github.io/isala-scherm/klok/clock.html) | Time and date from the screen's own clock | 760 × 480 |
| [klok/sun.html](https://adev-oly.github.io/isala-scherm/klok/sun.html) | Sunset (sunrise when dark), daylight left; red in the last hour and when dark | 800 × 560 |
| [water/slide.html](https://adev-oly.github.io/isala-scherm/water/slide.html) | Complete water-level slide (chrome + level + chart). One full-screen zone | 1920 × 1080 |
| [water/level.html](https://adev-oly.github.io/isala-scherm/water/level.html) | Level in m +NAP, 6-hour trend, red above 6,50 / 7,00 m or when the forecast crosses 6,50 m | 780 × 620 |
| [water/temp.html](https://adev-oly.github.io/isala-scherm/water/temp.html) | Water temperature at Eefde (`TEMP_STATION` in the workflow); red below 15 °C and below 10 °C | 780 × 180 |
| [water/chart.html](https://adev-oly.github.io/isala-scherm/water/chart.html) | Last 2 days measured + Rijkswaterstaat forecast, with the 6,50 and 7,00 m lines | 800 × 600 |
| [news/slide.html](https://adev-oly.github.io/isala-scherm/news/slide.html) | Complete news slide: newest article large on the left, 2nd and 3rd on the right. One full-screen zone | 1920 × 1080 |
| [news/item.html](https://adev-oly.github.io/isala-scherm/news/item.html?i=0) | One news tile: photo with title over it. `?i=0` newest, `?i=1` second…; `?size=l` for a large tile. Fills its zone | any |
| [agenda/slide.html](https://adev-oly.github.io/isala-scherm/agenda/slide.html) | Complete agenda slide: next 5 activities. One full-screen zone | 1920 × 1080 |
| [agenda/list.html](https://adev-oly.github.io/isala-scherm/agenda/list.html) | The activity rows: red date block, category tag, day/time and place, countdown; today and tomorrow highlighted. `?n=5` rows | 1640 × 715 |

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

## News (GitHub Actions)

The club site has no RSS feed, so `scripts/nieuws.py` reads its HTML once an hour:
`/nieuws/overzicht` for the newest articles, then each article page for title, date, category and photo.
Photo, in order: a photo in the article, its share image (unless it's the site-wide default),
the thumbnail on the overview, else a plain tile. The log shows which source each photo came from.
If e-Captain changes its layout the job fails (red badge) and the slide keeps the last news it had.

## Agenda (GitHub Actions)

`scripts/agenda.py` reads `/totale-kalender` once an hour: date, times, name, location and link per row.
The category is the hover text of the coloured strip at the start of each row (only Wedstrijd is coloured
on the site; the screen shows all categories as neutral tags, because yellow means safety there).
The year comes from the table header and goes up when the months wrap around (december → januari).
The slide works out "Vandaag", "Morgen" and the countdown itself, every minute, so it stays right
between runs. Countdown: in days up to 3 weeks, then in weeks (`CONFIG` in `core/agenda.js`).

## Safety behaviour

- Weather data older than 45 minutes is dimmed and the status module turns red.
- A water-level measurement older than 480 minutes is dimmed and flagged; warnings and reassurances are hidden.
- The advice module never warns or reassures on old data; it falls back to the plain rule.
- Weather models don't see river fog or local gusts. The screen is indicative; the reglement and
  the steersperson decide.

## Credits

Weather data: [Open-Meteo](https://open-meteo.com). Keep the status module (or another credit) visible.
