/*
  Isala info screen – shared agenda core.
  Reads agenda.json (written every hour by the GitHub Action, see scripts/agenda.py) and works out,
  for the moment it is drawn: which activities are still ahead, "Vandaag"/"Morgen", and the countdown.
  Pages call IsalaAgenda.start(render).

  URL parameters:
    ?n=5         number of activities to show (list module)
    ?bg=3B3B7E   background colour (hex, no #). Default: transparent
    ?data=URL    other location of agenda.json (for testing)
*/
(function () {
  const params = new URLSearchParams(location.search);
  const CONFIG = {
    dataUrl: params.get('data') || 'https://raw.githubusercontent.com/AdeV-Oly/isala-scherm/data-agenda/agenda.json',
    count: Number(params.get('n')) || 5,
    daysUntilWeeks: 21,            // countdown in days up to 3 weeks, then in weeks
    refreshMinutes: 15,
    timezone: 'Europe/Amsterdam'
  };
  const TZ = CONFIG.timezone;
  const MONTHS = ['JAN', 'FEB', 'MRT', 'APR', 'MEI', 'JUN', 'JUL', 'AUG', 'SEP', 'OKT', 'NOV', 'DEC'];
  const WEEKDAYS = ['Zondag', 'Maandag', 'Dinsdag', 'Woensdag', 'Donderdag', 'Vrijdag', 'Zaterdag'];

  // Today's date in Amsterdam as YYYY-MM-DD, independent of the screen's own time zone
  const todayIso = () => new Date().toLocaleDateString('sv-SE', { timeZone: TZ });
  const dayNumber = (iso) => Date.UTC(+iso.slice(0, 4), +iso.slice(5, 7) - 1, +iso.slice(8, 10)) / 864e5;

  function toModel(raw) {
    const today = todayIso(), t0 = dayNumber(today);
    return (raw.items || [])
      .filter((it) => it.date >= today)
      .slice(0, CONFIG.count)
      .map((it) => {
        const days = dayNumber(it.date) - t0;
        const d = new Date(Date.UTC(+it.date.slice(0, 4), +it.date.slice(5, 7) - 1, +it.date.slice(8, 10)));
        const when = days === 0 ? 'Vandaag' : days === 1 ? 'Morgen' : null;
        const rel = when ? null
          : days <= CONFIG.daysUntilWeeks ? 'over ' + days + ' dagen'
          : 'over ' + Math.round(days / 7) + ' weken';
        const time = it.start ? it.start + (it.end ? '–' + it.end : '') : null;
        return Object.assign({}, it, {
          day: d.getUTCDate(), month: MONTHS[d.getUTCMonth()], weekday: WEEKDAYS[d.getUTCDay()],
          time, when, rel
        });
      });
  }

  let raw = null, error = false;
  async function load() {
    try {
      const res = await fetch(CONFIG.dataUrl + (CONFIG.dataUrl.includes('?') ? '&' : '?') + 't=' + Date.now(), { cache: 'no-store' });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      raw = await res.json();
      error = false;
    } catch (e) {
      console.warn('[IsalaAgenda] laden mislukt', e);
      error = true;                // keep the last data; the date logic still moves on
    }
  }

  function fit() {
    const box = document.querySelector('[data-box]');
    if (!box) return;
    const [w, h] = box.dataset.box.split('x').map(Number);
    box.style.width = w + 'px'; box.style.height = h + 'px';
    box.style.transform = 'scale(' + Math.min(innerWidth / w, innerHeight / h) + ')';
  }

  function start(render) {
    const bg = params.get('bg');
    if (bg && /^[0-9a-fA-F]{3,8}$/.test(bg)) document.documentElement.style.background = '#' + bg;
    fit();
    addEventListener('resize', fit);
    // Recompute every minute, so "Morgen" becomes "Vandaag" at midnight without new data
    const draw = () => render(raw ? toModel(raw) : null, { error, config: CONFIG });
    const cycle = async () => { await load(); draw(); };
    draw();
    cycle();
    setInterval(cycle, CONFIG.refreshMinutes * 60000);
    setInterval(draw, 60000);
  }

  window.IsalaAgenda = { start, CONFIG };
})();
