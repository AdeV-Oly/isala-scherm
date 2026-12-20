/*
  Isala info screen – shared news core.
  Reads nieuws.json (written every hour by the GitHub Action, see scripts/nieuws.py).
  Pages call IsalaNews.start(render).

  URL parameters (every news module):
    ?i=0         which article: 0 = newest (item module)
    ?bg=3B3B7E   background colour (hex, no #). Default: transparent
    ?data=URL    other location of nieuws.json (for testing)
*/
(function () {
  const params = new URLSearchParams(location.search);
  const CONFIG = {
    dataUrl: params.get('data') || 'https://raw.githubusercontent.com/AdeV-Oly/isala-scherm/data-nieuws/nieuws.json',
    refreshMinutes: 10,
    newForDays: 7,                 // "Nieuw" tag on articles at most this old
    timezone: 'Europe/Amsterdam'
  };

  const fmtDate = (iso) => new Date(iso + 'T12:00:00').toLocaleDateString('nl-NL', { timeZone: CONFIG.timezone, day: 'numeric', month: 'long' });

  function toModel(raw) {
    return (raw.items || []).map((it) => {
      const ageDays = it.date ? (Date.now() - new Date(it.date + 'T12:00:00')) / 864e5 : null;
      return Object.assign({}, it, {
        dateText: it.date ? fmtDate(it.date) : '',
        isNew: ageDays != null && ageDays <= CONFIG.newForDays
      });
    });
  }

  let items = null, error = false;
  async function load() {
    try {
      const res = await fetch(CONFIG.dataUrl + (CONFIG.dataUrl.includes('?') ? '&' : '?') + 't=' + Date.now(), { cache: 'no-store' });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      items = toModel(await res.json());
      error = false;
    } catch (e) {
      console.warn('[IsalaNews] laden mislukt', e);
      error = true;                // keep showing the last news we had
    }
  }

  function start(render) {
    const bg = params.get('bg');
    if (bg && /^[0-9a-fA-F]{3,8}$/.test(bg)) document.documentElement.style.background = '#' + bg;
    const draw = () => render(items, { error, config: CONFIG, index: Number(params.get('i') || 0) });
    const cycle = async () => { await load(); draw(); };
    draw();
    cycle();
    setInterval(cycle, CONFIG.refreshMinutes * 60000);
  }

  window.IsalaNews = { start, CONFIG };
})();
