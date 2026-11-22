/* DAWUM-Wahlumfragen für Home Assistant – Kopieren, Menü, Vorführung der Karte */
for (const b of document.querySelectorAll('[data-kopie]')) {
  b.addEventListener('click', async () => {
    const t = document.getElementById(b.dataset.kopie)?.textContent ?? '';
    const vorher = b.dataset.vorher ??= b.textContent;
    try { await navigator.clipboard.writeText(t); b.textContent = 'Kopiert'; setTimeout(() => { b.textContent = vorher; }, 1800); } catch {}
  });
}

// Menü auf dem Smartphone
(() => {
  const kopf = document.querySelector('.kopf'), knopf = kopf?.querySelector('.menue-knopf');
  if (!knopf) return;
  const setze = (auf) => { kopf.classList.toggle('offen', auf); knopf.setAttribute('aria-expanded', String(auf)); };
  knopf.addEventListener('click', () => {
    const auf = !kopf.classList.contains('offen');
    setze(auf);
    if (auf) kopf.querySelector('nav a')?.focus({ preventScroll: true });
  });
  kopf.querySelectorAll('nav a').forEach((a) => a.addEventListener('click', () => setze(false)));
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && kopf.classList.contains('offen')) { setze(false); knopf.focus(); } });
  document.addEventListener('click', (e) => { if (!kopf.contains(e.target)) setze(false); });
})();

/* Vorführung: die echte Karte der Integration mit einem nachgebildeten Home-Assistant-Zustand aus den aktuellen
   DAWUM-Daten. Die Rechnung folgt custom_components/dawum/auswertung.py: „Umfrage“ ist die jüngste Umfrage je
   Parlament, „Trend“ der Mittelwert aller Umfragen der letzten 14 Tage; CDU und CSU werden je Umfrage addiert. */
(() => {
  const karte = document.querySelector('dawum-card[data-demo]');
  if (!karte) return;
  const fuss = document.getElementById('demo-stand');
  const TAGE = 14;
  const PARLAMENTE = [['0', 'Bundestag', 'bundestag'], ['1', 'Baden-Württemberg', 'baden_wurttemberg'], ['2', 'Bayern', 'bayern'],
    ['3', 'Berlin', 'berlin'], ['4', 'Brandenburg', 'brandenburg'], ['5', 'Bremen', 'bremen'], ['6', 'Hamburg', 'hamburg'],
    ['7', 'Hessen', 'hessen'], ['8', 'Mecklenburg-Vorpommern', 'mecklenburg_vorpommern'], ['9', 'Niedersachsen', 'niedersachsen'],
    ['10', 'Nordrhein-Westfalen', 'nordrhein_westfalen'], ['11', 'Rheinland-Pfalz', 'rheinland_pfalz'], ['12', 'Saarland', 'saarland'],
    ['13', 'Sachsen', 'sachsen'], ['14', 'Sachsen-Anhalt', 'sachsen_anhalt'], ['15', 'Schleswig-Holstein', 'schleswig_holstein'],
    ['16', 'Thüringen', 'thuringen']];
  const PARTEIEN = [['CDU/CSU', 'cdu_csu', ['CDU/CSU', 'CDU', 'CSU']], ['SPD', 'spd', ['SPD']], ['Grüne', 'grune', ['Grüne', 'GRÜNE', 'Grune']],
    ['FDP', 'fdp', ['FDP']], ['AfD', 'afd', ['AfD']], ['Linke', 'linke', ['Linke', 'LINKE', 'PDS']], ['BSW', 'bsw', ['BSW']]];

  const isoTag = (d) => d.toLocaleDateString('sv-SE', { timeZone: 'Europe/Berlin' });
  const name = (tabelle, id) => (tabelle && tabelle[String(id)] && tabelle[String(id)].Name) || null;
  const summe = (ergebnisse, ids) => {
    const w = Object.entries(ergebnisse || {}).filter(([k, v]) => ids.has(k) && typeof v === 'number').map(([, v]) => v);
    return w.length ? w.reduce((a, b) => a + b, 0) : null;
  };

  function zustaende(daten) {
    const parteienApi = daten.Parties || {};
    const ids = PARTEIEN.map(([, , kuerzel]) => new Set(Object.entries(parteienApi).filter(([, p]) => kuerzel.includes(p && p.Shortcut)).map(([id]) => id)));
    const heute = new Date();
    const seit = isoTag(new Date(heute.getTime() - TAGE * 86400000));
    const je = {};
    for (const [sid, u] of Object.entries(daten.Surveys || {})) {
      if (u && u.Date && u.Results && typeof u.Results === 'object') (je[String(u.Parliament_ID)] ??= []).push([sid, u]);
    }
    const states = {};
    for (const [pid, pname, pslug] of PARLAMENTE) {
      // jüngste zuerst; bei gleichem Datum wie in der API (dort absteigende Kennung)
      const roh = (je[pid] || []).sort((a, b) => (a[1].Date < b[1].Date ? 1 : a[1].Date > b[1].Date ? -1 : Number(b[0]) - Number(a[0])));
      const neu = roh[0] && roh[0][1];
      const zeitraum = roh.filter(([, u]) => u.Date >= seit).map(([, u]) => u);
      const kopf = neu ? {
        umfrage_id: roh[0][0], datum: neu.Date, institut: name(daten.Institutes, neu.Institute_ID), auftraggeber: name(daten.Taskers, neu.Tasker_ID),
        methode: name(daten.Methods, neu.Method_ID), befragte: /^\d+$/.test(String(neu.Surveyed_Persons ?? '')) ? Number(neu.Surveyed_Persons) : null,
        zeitraum_von: neu.Survey_Period?.Date_Start ?? null, zeitraum_bis: neu.Survey_Period?.Date_End ?? null,
      } : null;
      PARTEIEN.forEach(([partei, slug], i) => {
        const wert = neu ? summe(neu.Results, ids[i]) : null;
        const reihe = zeitraum.map((u) => summe(u.Results, ids[i])).filter((w) => w !== null);
        const trend = reihe.length ? Math.round((reihe.reduce((a, b) => a + b, 0) / reihe.length) * 10) / 10 : null;
        const u = `sensor.umfrage_${pslug}_${slug}`, t = `sensor.trend_${pslug}_${slug}`;
        states[u] = { entity_id: u, state: wert === null ? 'unavailable' : String(Math.round(wert * 10) / 10), last_updated: 'demo',
          attributes: kopf ? { parlament: pname, partei, ...kopf, unit_of_measurement: '%' } : { unit_of_measurement: '%' } };
        states[t] = { entity_id: t, state: trend === null ? 'unavailable' : String(trend), last_updated: 'demo',
          attributes: { parlament: pname, partei, umfragen: reihe.length, seit, tage: TAGE, unit_of_measurement: '%' } };
      });
    }
    return states;
  }

  const zeit = (iso) => { const d = new Date(iso); return Number.isNaN(d.getTime()) ? '' : d.toLocaleString('de-DE', { day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Berlin' }) + ' Uhr'; };

  async function laden(url) {
    const r = await fetch(url, { headers: { Accept: 'application/json' } });
    if (!r.ok) throw new Error(String(r.status));
    const d = await r.json();
    if (!d || typeof d.Surveys !== 'object') throw new Error('ohne Umfragen');
    return d;
  }

  (async () => {
    let daten = null, ersatz = false;
    try { daten = await laden('umfragen.php'); } catch {
      try { daten = await laden('umfragen-stand.json'); ersatz = true; } catch {}
    }
    await customElements.whenDefined('dawum-card');
    if (!daten) {
      if (fuss) fuss.textContent = 'Die Daten von DAWUM sind gerade nicht erreichbar; im eigenen Home Assistant stehen hier die aktuellen Werte.';
      return;
    }
    karte.setConfig({ parlament: 'bundestag', art: 'trend', umschalter: true, auswahl: true });
    karte.hass = { states: zustaende(daten), locale: { language: 'de' }, language: 'de' };
    const stand = zeit(daten.Database?.Last_Update);
    if (fuss && stand) fuss.textContent = `Die echte Karte aus der Integration mit den Daten von DAWUM, ${ersatz ? 'Stand beim Erstellen der Seite' : 'Stand der Datenbank'}: ${stand}. Parlament und Werte lassen sich umschalten wie im Dashboard.`;
  })();
})();
