/*
  Isala info screen – sunrise/sunset, calculated locally (no internet needed).
  Standard astronomical formula (sun centre 0.833° below the horizon), accurate to about a minute.
*/
(function () {
  const LAT = 52.14, LON = 6.20;               // Zutphen
  const TZ = 'Europe/Amsterdam';
  const rad = Math.PI / 180, J1970 = 2440588, J2000 = 2451545, DAY = 864e5;

  function times(date, lat = LAT, lon = LON) {
    const d = date.valueOf() / DAY - 0.5 + J1970 - J2000;
    const lw = rad * -lon, phi = rad * lat;
    const n = Math.round(d - 0.0009 - lw / (2 * Math.PI));
    const ds = 0.0009 + lw / (2 * Math.PI) + n;
    const M = rad * (357.5291 + 0.98560028 * ds);
    const C = rad * (1.9148 * Math.sin(M) + 0.02 * Math.sin(2 * M) + 0.0003 * Math.sin(3 * M));
    const L = M + C + rad * 102.9372 + Math.PI;
    const dec = Math.asin(Math.sin(rad * 23.4397) * Math.sin(L));
    const noon = J2000 + ds + 0.0053 * Math.sin(M) - 0.0069 * Math.sin(2 * L);
    const w = Math.acos((Math.sin(rad * -0.833) - Math.sin(phi) * Math.sin(dec)) / (Math.cos(phi) * Math.cos(dec)));
    const a = 0.0009 + (w + lw) / (2 * Math.PI) + n;
    const set = J2000 + a + 0.0053 * Math.sin(M) - 0.0069 * Math.sin(2 * L);
    const rise = noon - (set - noon);
    const toDate = (j) => new Date((j + 0.5 - J1970) * DAY);
    return { rise: toDate(rise), set: toDate(set) };
  }

  const hm = (d) => d.toLocaleTimeString('nl-NL', { timeZone: TZ, hour: '2-digit', minute: '2-digit' });

  // What the screen should say right now
  function status(now = new Date()) {
    const today = times(now);
    if (now < today.rise) {
      return { phase: 'night', label: 'Zonsopkomst', time: hm(today.rise), line: 'Nog donker', dark: true };
    }
    if (now < today.set) {
      const m = Math.round((today.set - now) / 60000);
      const left = (m >= 60 ? Math.floor(m / 60) + ' u ' : '') + (m % 60) + ' min';
      return { phase: 'day', label: 'Zonsondergang', time: hm(today.set), line: 'Nog ' + left + ' daglicht', soon: m < 60 };
    }
    const tomorrow = times(new Date(now.valueOf() + DAY));
    return { phase: 'night', label: 'Zonsopkomst morgen', time: hm(tomorrow.rise), line: 'Het is donker', dark: true };
  }

  window.IsalaSun = { times, status, hm, TZ };
})();
