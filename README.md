# Isala info screen – weather modules

Live weather modules for the canteen screen. Each module is its own web page, placed as a
separate zone in PlaySignage (Website plugin). PlaySignage provides the background, logo,
title and wave; these pages only show data.

Data: [Open-Meteo](https://open-meteo.com), no account or API key. Refreshed every 10 minutes.

## Files

| File | Shows | Design size (scales to the zone) |
|---|---|---|
| `now.html` | Weather icon, temperature, conditions, feels-like | 760 × 520 |
| `wind.html` | Wind in Bft, direction, gusts, Beaufort scale with the limit marked | 760 × 380 |
| `forecast.html` | Wind in Bft for the coming hours; red at or above the limit | 760 × 220 |
| `advice.html` | "Vanaf 5 Bft niet roeien", red warning when the limit is reached now or expected | 900 × 120 |
| `status.html` | Source and last update; red when the data is old or missing | 900 × 64 |
| `core/weather.js` | Shared: settings, fetching, conversions, icons, stale handling, scaling | – |
| `core/base.css` | Shared: colours and fonts | – |
| `preview.html` | Test page: all modules on a blue background in a suggested layout | – |

Upload the whole folder; the module pages load `core/` by relative path.

## URL parameters (every module)

- `?bg=3B3B7E` – background colour (hex without #). Default is transparent.
- `?limit=5` – Beaufort limit for "niet roeien".
- `?hours=4` – number of forecast hours (forecast module).

Combine with `&`, e.g. `forecast.html?hours=6&bg=3B3B7E`.

## Settings in code

Location, refresh time and the stale threshold (45 min) are in `CONFIG` at the top of `core/weather.js`.

## Safety behaviour

- Data older than 45 minutes is dimmed and the status module turns red.
- The advice module never shows a warning based on old data; it falls back to the plain rule.
- Weather models don't see river fog or local gusts. The screen is indicative; the reglement and
  the steersperson decide.

## Suggested zones on a 1920 × 1080 layout

| Module | x | y | width | height |
|---|---|---|---|---|
| now | 140 | 215 | 760 | 520 |
| wind | 980 | 215 | 800 | 380 |
| forecast | 980 | 610 | 800 | 220 |
| advice | 980 | 840 | 800 | 100 |
| status | 1100 | 975 | 680 | 50 |

Open `preview.html?outline` to see these zones.

## To check on the real screen

- Whether PlaySignage's Website plugin shows a transparent page as transparent. If it shows white,
  add `?bg=3B3B7E` to each URL.
- Credit Open-Meteo somewhere on the screen (the status module does this).
