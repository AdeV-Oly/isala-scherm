# Isala info screen

Live web pages for the canteen screen (PlaySignage, Website plugin), hosted with GitHub Pages:
`https://adev-oly.github.io/isala-scherm/<folder>/<file>.html`

## Structure

```
core/            shared by every page – keep this folder at the top of the repo
  base.css       colours and fonts
  weather.js     weather: settings, Open-Meteo fetch, conversions, icons, stale handling, scaling
  sun.js         sunrise/sunset for Zutphen, calculated locally (no internet needed)
weer/            weather slide + its modules
klok/            "Vandaag" slide (clock + sun) + its modules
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

Full slides have their own background, title, wave and ISALA, because a Website zone is drawn on
top of other PlaySignage layers. Module pages are transparent, for use in separate zones.

## URL parameters

- `?v=2` – changes nothing on the page, but makes PlaySignage load it fresh. Raise it after every update.
- `?bg=3B3B7E` – background colour (hex without #). Modules default to transparent.
- `?limit=5` – Beaufort limit for "niet roeien" (weather pages).
- `?hours=4` – number of forecast hours (forecast module).
- `?outline` – show module borders (full slides and preview).

## Safety behaviour

- Weather data older than 45 minutes is dimmed and the status module turns red.
- The advice module never warns or reassures on old data; it falls back to the plain rule.
- Weather models don't see river fog or local gusts. The screen is indicative; the reglement and
  the steersperson decide.

## Credits

Weather data: [Open-Meteo](https://open-meteo.com). Keep the status module (or another credit) visible.
