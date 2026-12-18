/*
  Isala info screen – shared weather core.
  Every module page loads this file and calls IsalaWeather.start(render).
  One place for: settings, fetching, unit conversions, icons, stale handling and scaling.

  URL parameters (work on every module page):
    ?bg=3B3B7E      background colour (hex, no #). Default: transparent
    ?limit=5        Beaufort limit for "niet roeien"
    ?hours=4        number of forecast hours (forecast module)
*/
(function () {
  const params = new URLSearchParams(location.search);

  const CONFIG = {
    lat: 52.14, lon: 6.20,                       // Zutphen
    limitBft: Number(params.get('limit')) || 5,  // Boten- en Roeireglement 2.6
    forecastHours: Number(params.get('hours')) || 4,
    refreshMinutes: 10,
    staleAfterMinutes: 45,                       // older data is dimmed and flagged
    timezone: 'Europe/Amsterdam'
  };

  // ---------- conversions ----------
  const BFT_UPPER = [1, 6, 12, 20, 29, 39, 50, 62, 75, 89, 103, 118]; // km/h
  const toBft = (kmh) => { const i = BFT_UPPER.findIndex((u) => kmh < u); return i === -1 ? 12 : i; };
  const DIRS = ['N','NNO','NO','ONO','O','OZO','ZO','ZZO','Z','ZZW','ZW','WZW','W','WNW','NW','NNW'];
  const toDir = (deg) => DIRS[Math.round(deg / 22.5) % 16];
  const hm = (d) => d.toLocaleTimeString('nl-NL', { timeZone: CONFIG.timezone, hour: '2-digit', minute: '2-digit' });

  // ---------- WMO weather codes ----------
  const ICONS = {
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    moon: '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/>',
    partly: '<path d="M8 3.5v1.5M3.5 8H5M4.8 4.8l1 1M11.2 4.8l-1 1"/><path d="M5.6 11A3 3 0 1 1 10.9 8"/><path d="M9 20h8.5a3.5 3.5 0 0 0 .4-7A5 5 0 0 0 8.5 13.6 3.2 3.2 0 0 0 9 20z"/>',
    cloud: '<path d="M7 18h10a4 4 0 0 0 .6-7.95A6 6 0 0 0 6.2 11 3.5 3.5 0 0 0 7 18z"/>',
    fog: '<path d="M4 9h16M3 13h18M5 17h14M8 21h8"/>',
    rain: '<path d="M7 14h10a4 4 0 0 0 .6-7.95A6 6 0 0 0 6.2 7 3.5 3.5 0 0 0 7 14z"/><path d="M8 17l-1 3M12 17l-1 3M16 17l-1 3"/>',
    snow: '<path d="M7 14h10a4 4 0 0 0 .6-7.95A6 6 0 0 0 6.2 7 3.5 3.5 0 0 0 7 14z"/><path d="M8 18h.01M12 20h.01M16 18h.01M10 21.5h.01M14 21.5h.01"/>',
    storm: '<path d="M7 14h10a4 4 0 0 0 .6-7.95A6 6 0 0 0 6.2 7 3.5 3.5 0 0 0 7 14z"/><path d="M12.5 15l-2 3.5h3l-2 3.5"/>'
  };
  function describe(code, isDay) {
    if (code === 0) return { text: 'Helder', icon: isDay ? 'sun' : 'moon' };
    if (code === 1) return { text: 'Overwegend helder', icon: isDay ? 'partly' : 'moon' };
    if (code === 2) return { text: 'Half bewolkt', icon: 'partly' };
    if (code === 3) return { text: 'Bewolkt', icon: 'cloud' };
    if (code === 45 || code === 48) return { text: 'Mist', icon: 'fog' };
    if (code >= 51 && code <= 57) return { text: 'Motregen', icon: 'rain' };
    if (code >= 61 && code <= 67) return { text: 'Regen', icon: 'rain' };
    if (code >= 71 && code <= 77) return { text: 'Sneeuw', icon: 'snow' };
    if (code >= 80 && code <= 82) return { text: 'Buien', icon: 'rain' };
    if (code === 85 || code === 86) return { text: 'Sneeuwbuien', icon: 'snow' };
    if (code >= 95) return { text: 'Onweer', icon: 'storm' };
    return { text: '–', icon: 'cloud' };
  }

  // ---------- data model handed to every module ----------
  function toModel(raw) {
    const c = raw.current;
    const now = Date.now() / 1000;
    const hours = [];
    for (let i = 0; i < raw.hourly.time.length && hours.length < CONFIG.forecastHours; i++) {
      if (raw.hourly.time[i] <= now) continue;
      const bft = toBft(raw.hourly.wind_speed_10m[i]);
      hours.push({ time: hm(new Date(raw.hourly.time[i] * 1000)), bft, overLimit: bft >= CONFIG.limitBft });
    }
    const bft = toBft(c.wind_speed_10m);
    return {
      temp: Math.round(c.temperature_2m),
      feels: Math.round(c.apparent_temperature),
      ...describe(c.weather_code, c.is_day === 1),
      wind: { bft, dir: toDir(c.wind_direction_10m), gustBft: toBft(c.wind_gusts_10m), overLimit: bft >= CONFIG.limitBft },
      hours,
      overLimitSoon: hours.some((h) => h.overLimit),
      limitBft: CONFIG.limitBft
    };
  }

  // ---------- fetching + stale handling ----------
  const URL_API = 'https://api.open-meteo.com/v1/forecast'
    + '?latitude=' + CONFIG.lat + '&longitude=' + CONFIG.lon
    + '&current=temperature_2m,apparent_temperature,is_day,weather_code,wind_speed_10m,wind_direction_10m,wind_gusts_10m'
    + '&hourly=wind_speed_10m&forecast_days=2&timeformat=unixtime&timezone=' + encodeURIComponent(CONFIG.timezone);

  const state = { model: null, updatedAt: null, error: false };

  function isStale() {
    return !state.updatedAt || (Date.now() - state.updatedAt) / 60000 > CONFIG.staleAfterMinutes;
  }

  async function load() {
    try {
      const res = await fetch(URL_API, { cache: 'no-store' });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      state.model = toModel(await res.json());
      state.updatedAt = Date.now();
      state.error = false;
    } catch (e) {
      console.warn('[IsalaWeather] laden mislukt', e);
      state.error = true;
    }
  }

  // ---------- scaling: each module has a fixed design box that is scaled to fit its zone ----------
  function fit() {
    const box = document.querySelector('[data-box]');
    if (!box) return;
    const [w, h] = box.dataset.box.split('x').map(Number);
    const s = Math.min(innerWidth / w, innerHeight / h);
    box.style.width = w + 'px';
    box.style.height = h + 'px';
    box.style.transform = 'scale(' + s + ')';
  }

  function applyBackground() {
    const bg = params.get('bg');
    if (bg && /^[0-9a-fA-F]{3,8}$/.test(bg)) document.documentElement.style.background = '#' + bg;
  }

  // ---------- public API ----------
  function start(render) {
    applyBackground();
    fit();
    addEventListener('resize', fit);
    const draw = () => {
      document.body.classList.toggle('stale', isStale() && !!state.model);
      render(state.model, { stale: isStale(), updatedAt: state.updatedAt ? hm(new Date(state.updatedAt)) : null, error: state.error, config: CONFIG });
    };
    const cycle = async () => { await load(); draw(); };
    draw();
    cycle();
    setInterval(cycle, CONFIG.refreshMinutes * 60000);
    setInterval(draw, 60000); // re-evaluate staleness between fetches
  }

  window.IsalaWeather = { start, ICONS, CONFIG, toBft, toDir };
})();
