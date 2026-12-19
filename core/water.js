/*
  Isala info screen – shared water-level core.
  Reads waterstand.json (written every 15 min by the GitHub Action, see scripts/waterstand.py)
  and hands each module a ready-to-draw model. Pages call IsalaWater.start(render).

  URL parameters (every water module):
    ?bg=3B3B7E   background colour (hex, no #). Default: transparent
    ?data=URL    other location of waterstand.json (for testing)
*/
(function () {
  const params = new URLSearchParams(location.search);

  const CONFIG = {
    dataUrl: params.get('data') || 'https://raw.githubusercontent.com/AdeV-Oly/isala-scherm/data/waterstand.json',
    limits: {                     // cm NAP, Boten- en Roeireglement 2.2
      ijssel: 650,                // above: not on the IJssel
      ban: 700                    // above: no rowing at all
    },
    tempLimits: {                 // °C water temperature (check against the reglement)
      vest: 15,                   // below: steersperson wears a life vest
      winter: 10                  // below: extra rules for skiffs and two-person boats
    },
    tempStaleAfterHours: 6,
    refreshMinutes: 5,
    staleAfterMinutes: 90,        // measurement older than this: dimmed + flagged
    timezone: 'Europe/Amsterdam'
  };

  const TZ = CONFIG.timezone;
  const hm = (d) => d.toLocaleTimeString('nl-NL', { timeZone: TZ, hour: '2-digit', minute: '2-digit' });
  const dayHm = (d) => d.toLocaleDateString('nl-NL', { timeZone: TZ, weekday: 'short' }) + ' ' + hm(d);
  const metres = (cm) => (cm / 100).toFixed(2).replace('.', ',') + ' m';

  function toModel(raw) {
    const L = CONFIG.limits;
    const cm = raw.latest.cm;
    const measuredAt = new Date(raw.latest.time);
    const past = raw.past.map(([t, v]) => ({ t: new Date(t), cm: v }));
    const forecast = (raw.forecast || []).map(([t, v]) => ({ t: new Date(t), cm: v }));

    // First forecast moment above a limit we're currently below
    const crossing = (limit) => (cm < limit ? forecast.find((p) => p.cm >= limit) : null);
    const soonBan = crossing(L.ban), soonIjssel = crossing(L.ijssel);

    let state = 'normal';
    if (cm >= L.ban) state = 'ban';
    else if (cm >= L.ijssel) state = 'ijssel';
    else if (soonIjssel) state = 'soon';

    const ch = raw.change6h;
    const trend = ch == null ? null
      : Math.abs(ch) < 3 ? { dir: 'flat', text: 'Gelijk gebleven (6 uur)' }
      : ch > 0 ? { dir: 'up', text: 'Gestegen: +' + ch + ' cm in 6 uur' }
      : { dir: 'down', text: 'Gedaald: ' + ch + ' cm in 6 uur' };

    const T = raw.temperature;
    const temp = T ? (() => {
      const c = T.celsius, at = new Date(T.time), TL = CONFIG.tempLimits;
      return {
        celsius: c, text: c.toFixed(1).replace('.', ',') + ' °C', at, atText: hm(at),
        station: T.station.name, local: /zutphen/i.test(T.station.code),
        stale: (Date.now() - at) / 3600e3 > CONFIG.tempStaleAfterHours,
        state: c < TL.winter ? 'winter' : c < TL.vest ? 'vest' : 'none'
      };
    })() : null;

    return {
      temp,
      cm, level: metres(cm), measuredAt, measuredText: hm(measuredAt),
      station: raw.station, past, forecast, trend, state,
      soonBan: soonBan && { at: dayHm(soonBan.t), cm: soonBan.cm },
      soonIjssel: soonIjssel && { at: dayHm(soonIjssel.t), cm: soonIjssel.cm },
      peak: forecast.length ? forecast.reduce((a, b) => (b.cm > a.cm ? b : a)) : null,
      limits: L, metres
    };
  }

  const state = { model: null, error: false };
  const isStale = () => !state.model || (Date.now() - state.model.measuredAt) / 60000 > CONFIG.staleAfterMinutes;

  async function load() {
    try {
      const res = await fetch(CONFIG.dataUrl + (CONFIG.dataUrl.includes('?') ? '&' : '?') + 't=' + Date.now(), { cache: 'no-store' });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      state.model = toModel(await res.json());
      state.error = false;
    } catch (e) {
      console.warn('[IsalaWater] laden mislukt', e);
      state.error = true;
    }
  }

  function fit() {
    const box = document.querySelector('[data-box]');
    if (!box) return;
    const [w, h] = box.dataset.box.split('x').map(Number);
    box.style.width = w + 'px';
    box.style.height = h + 'px';
    box.style.transform = 'scale(' + Math.min(innerWidth / w, innerHeight / h) + ')';
  }

  function start(render) {
    const bg = params.get('bg');
    if (bg && /^[0-9a-fA-F]{3,8}$/.test(bg)) document.documentElement.style.background = '#' + bg;
    fit();
    addEventListener('resize', fit);
    const draw = () => {
      document.body.classList.toggle('stale', isStale() && !!state.model);
      render(state.model, { stale: isStale(), error: state.error, config: CONFIG });
    };
    const cycle = async () => { await load(); draw(); };
    draw();
    cycle();
    setInterval(cycle, CONFIG.refreshMinutes * 60000);
    setInterval(draw, 60000);
  }

  window.IsalaWater = { start, CONFIG, hm, metres };
})();
