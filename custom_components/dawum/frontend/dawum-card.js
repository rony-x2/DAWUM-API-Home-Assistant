/* DAWUM-Karte für das Home-Assistant-Dashboard.
 * Zeigt für ein Parlament die Werte aller Parteien als Balken – wahlweise den Trend (Mittelwert der letzten
 * Tage) oder die jüngste Umfrage. Liest die Sensoren der Integration „DAWUM Wahlumfragen“.
 * Ohne Abhängigkeiten: eigenes Element mit Shadow DOM, Farben aus dem aktiven Theme. Daten: DAWUM, ODC-ODbL. */

const VERSION = "6.0.0";

const PARLAMENTE = [
  ["bundestag", "Bundestag"], ["baden_wurttemberg", "Baden-Württemberg"], ["bayern", "Bayern"], ["berlin", "Berlin"],
  ["brandenburg", "Brandenburg"], ["bremen", "Bremen"], ["hamburg", "Hamburg"], ["hessen", "Hessen"],
  ["mecklenburg_vorpommern", "Mecklenburg-Vorpommern"], ["niedersachsen", "Niedersachsen"],
  ["nordrhein_westfalen", "Nordrhein-Westfalen"], ["rheinland_pfalz", "Rheinland-Pfalz"], ["saarland", "Saarland"],
  ["sachsen", "Sachsen"], ["sachsen_anhalt", "Sachsen-Anhalt"], ["schleswig_holstein", "Schleswig-Holstein"], ["thuringen", "Thüringen"],
];
// Reihenfolge und Farben wie in lovelace/examples.yaml; die Farbe trägt nie allein die Aussage (Name steht daneben)
const PARTEIEN = [
  ["cdu_csu", "CDU/CSU", "#555555"], ["spd", "SPD", "#E3000F"], ["grune", "Grüne", "#1AA037"], ["fdp", "FDP", "#FFEF00"],
  ["afd", "AfD", "#0489DB"], ["linke", "Linke", "#BE3075"], ["bsw", "BSW", "#792351"],
];

const TEXTE = {
  de: { trend: "Trend", umfrage: "Umfrage", tage: "Tage", keine: "Keine Werte – zu diesem Parlament gibt es gerade keine Umfrage im Zeitraum.",
    mittel: (n, seit) => `Mittel aus ${n} ${n === 1 ? "Umfrage" : "Umfragen"} seit ${seit}`, befragte: "Befragte", quelle: "Daten: DAWUM, ODC-ODbL",
    f_parlament: "Parlament", f_art: "Werte", f_umschalter: "Umschalter Trend/Umfrage", f_auswahl: "Parlament in der Karte wählbar", f_titel: "Überschrift",
    name: "DAWUM Wahlumfragen", beschreibung: "Umfragewerte und Trend je Parlament als Balken" },
  en: { trend: "Trend", umfrage: "Poll", tage: "days", keine: "No values – there is currently no poll for this parliament in the period.",
    mittel: (n, seit) => `Average of ${n} ${n === 1 ? "poll" : "polls"} since ${seit}`, befragte: "respondents", quelle: "Data: DAWUM, ODC-ODbL",
    f_parlament: "Parliament", f_art: "Values", f_umschalter: "Trend/poll switch", f_auswahl: "Parliament selectable in the card", f_titel: "Heading",
    name: "DAWUM polls", beschreibung: "Poll values and trend per parliament as bars" },
};
const sprache = (hass) => ((hass?.locale?.language || hass?.language || navigator.language || "de").startsWith("de") ? "de" : "en");
const maskiere = (w) => String(w ?? "").replace(/[&<>"']/g, (z) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[z]);
const datum = (iso, sp) => { if (!iso) return ""; const d = new Date(`${iso}T12:00:00`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString(sp, { day: "numeric", month: "short", year: "numeric" }); };

const STIL = `
ha-card { overflow: hidden; height: 100%; padding: 14px 16px 12px; box-sizing: border-box; display: flex; flex-direction: column; gap: 10px; }
.kopf { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
h2 { margin: 0; font-size: var(--ha-card-header-font-size, 1.15rem); font-weight: 500; color: var(--ha-card-header-color, var(--primary-text-color)); }
select { font: inherit; font-size: 1rem; min-height: 36px; padding: 0 8px; border-radius: 8px; border: 1px solid var(--divider-color);
  background: var(--card-background-color, var(--ha-card-background)); color: var(--primary-text-color); max-width: 100%; }
.schalter { display: inline-flex; border: 1px solid var(--divider-color); border-radius: 999px; padding: 2px; }
.schalter button { font: inherit; font-size: .85rem; border: 0; background: none; color: var(--secondary-text-color); border-radius: 999px; padding: 0 12px; min-height: 30px; cursor: pointer; }
.schalter button[aria-pressed="true"] { background: var(--primary-color); color: var(--text-primary-color, #fff); }
button:focus-visible, select:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 7px; }
li { display: grid; grid-template-columns: 4.6em minmax(0, 1fr) 3.6em; align-items: center; gap: 10px; }
.name { font-size: .9rem; color: var(--primary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.bahn { display: block; height: 14px; border-radius: 4px; background: color-mix(in srgb, var(--primary-text-color) 7%, transparent); overflow: hidden; }
.balken { display: block; height: 100%; width: var(--w); background: var(--farbe); border-radius: 4px; transition: width .6s cubic-bezier(.2,.7,.2,1); }
.wert { text-align: right; font-variant-numeric: tabular-nums; font-size: .9rem; color: var(--primary-text-color); }
li.leer .wert { color: var(--secondary-text-color); }
.meta, .quelle { margin: 0; font-size: .78rem; color: var(--secondary-text-color); }
.quelle a { color: inherit; }
.hinweis { margin: 0; color: var(--secondary-text-color); }
@media (prefers-reduced-motion: reduce) { .balken { transition: none; } }
`;

class DawumCard extends HTMLElement {
  static getConfigForm() {
    const de = document.documentElement.lang?.startsWith("de") !== false;
    return {
      schema: [
        { name: "parlament", selector: { select: { mode: "dropdown", options: PARLAMENTE.map(([value, label]) => ({ value, label })) } } },
        { name: "art", selector: { select: { mode: "list", options: [{ value: "trend", label: "Trend" }, { value: "umfrage", label: de ? "Umfrage" : "Poll" }] } } },
        { name: "titel", selector: { text: {} } },
        { type: "grid", name: "", schema: [{ name: "umschalter", selector: { boolean: {} } }, { name: "auswahl", selector: { boolean: {} } }] },
      ],
      computeLabel: (s) => TEXTE[de ? "de" : "en"]["f_" + s.name] ?? s.name,
    };
  }

  static getStubConfig() { return { parlament: "bundestag", art: "trend", umschalter: true, auswahl: false }; }

  setConfig(config) {
    this._config = { parlament: "bundestag", art: "trend", umschalter: true, auswahl: false, ...config };
    this._parlament = this._config.parlament;
    this._art = this._config.art === "umfrage" ? "umfrage" : "trend";
    this._abdruck = null;
    this._zeichne();
  }

  set hass(hass) {
    this._hass = hass;
    const abdruck = this._ids().map((e) => hass.states[e]?.last_updated).join("|") + this._art + this._parlament + sprache(hass);
    if (abdruck === this._abdruck) return;
    this._abdruck = abdruck;
    this._zeichne();
  }

  _ids(art = this._art) { return PARTEIEN.map(([p]) => `sensor.${art}_${this._parlament}_${p}`); }

  getCardSize() { return 5; }

  getGridOptions() { return { columns: 12, min_columns: 4, rows: "auto" }; }

  _zeichne() {
    if (!this._config) return;
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.addEventListener("click", (e) => {
        const k = e.target.closest("button[data-art]");
        if (k) { this._art = k.dataset.art; this._abdruck = null; this._zeichne(); }
      });
      this.shadowRoot.addEventListener("change", (e) => {
        if (e.target.matches("select")) { this._parlament = e.target.value; this._abdruck = null; this._zeichne(); }
      });
    }
    const hass = this._hass, cfg = this._config, sp = sprache(hass), t = TEXTE[sp];
    const name = (PARLAMENTE.find(([s]) => s === this._parlament) || [, this._parlament])[1];
    const zeilen = PARTEIEN.map(([p, label, farbe]) => {
      const z = hass?.states[`sensor.${this._art}_${this._parlament}_${p}`];
      const v = z && z.state !== "unavailable" && z.state !== "unknown" ? Number(z.state) : null;
      return { p, label, farbe, v: Number.isFinite(v) ? v : null, z };
    }).filter((r) => r.z);
    const max = Math.max(40, ...zeilen.map((r) => r.v ?? 0));
    const erste = zeilen.find((r) => r.v !== null)?.z?.attributes || {};
    let meta = "";
    if (this._art === "umfrage" && erste.datum) {
      meta = [erste.institut, erste.auftraggeber, datum(erste.datum, sp), erste.befragte ? `${Number(erste.befragte).toLocaleString(sp)} ${t.befragte}` : ""].filter(Boolean).join(" · ");
    } else if (this._art === "trend" && erste.umfragen) {
      meta = t.mittel(erste.umfragen, datum(erste.seit, sp));
    }
    const liste = zeilen.some((r) => r.v !== null)
      ? `<ul aria-label="${maskiere(`${name}, ${t[this._art]}`)}">${zeilen.map((r) => `<li class="${r.v === null ? "leer" : ""}">
          <span class="name" title="${maskiere(r.label)}">${maskiere(r.label)}</span>
          <span class="bahn"><span class="balken" style="--w:${r.v === null ? 0 : (r.v / max) * 100}%;--farbe:${r.farbe}"></span></span>
          <span class="wert">${r.v === null ? "–" : `${r.v.toLocaleString(sp, { minimumFractionDigits: this._art === "trend" ? 1 : 0, maximumFractionDigits: 1 })} %`}</span></li>`).join("")}</ul>`
      : `<p class="hinweis">${t.keine}</p>`;
    const auswahl = cfg.auswahl
      ? `<select aria-label="Parlament">${PARLAMENTE.filter(([s]) => hass?.states[`sensor.trend_${s}_spd`] || hass?.states[`sensor.umfrage_${s}_spd`] || s === this._parlament)
          .map(([s, n]) => `<option value="${s}"${s === this._parlament ? " selected" : ""}>${maskiere(n)}</option>`).join("")}</select>`
      : `<h2>${maskiere(cfg.titel ?? name)}</h2>`;
    const schalter = cfg.umschalter
      ? `<div class="schalter" role="group">${["trend", "umfrage"].map((a) => `<button type="button" data-art="${a}" aria-pressed="${a === this._art}">${t[a]}</button>`).join("")}</div>`
      : "";
    // Balken von der alten Breite aus wachsen lassen
    const alt = [...(this.shadowRoot.querySelectorAll(".balken") || [])].map((b) => b.style.getPropertyValue("--w"));
    this.shadowRoot.innerHTML = `<style>${STIL}</style><ha-card><div class="kopf">${auswahl}${schalter}</div>${liste}
      ${meta ? `<p class="meta">${maskiere(meta)}</p>` : ""}<p class="quelle"><a href="https://dawum.de/" target="_blank" rel="noopener">${t.quelle}</a></p></ha-card>`;
    const neu = this.shadowRoot.querySelectorAll(".balken");
    if (alt.length === neu.length) {
      neu.forEach((b, i) => { const ziel = b.style.getPropertyValue("--w"); b.style.setProperty("--w", alt[i]); requestAnimationFrame(() => requestAnimationFrame(() => b.style.setProperty("--w", ziel))); });
    }
  }
}

if (!customElements.get("dawum-card")) {
  customElements.define("dawum-card", DawumCard);
  window.customCards = window.customCards || [];
  const de = (document.documentElement.lang || navigator.language || "de").startsWith("de");
  window.customCards.push({ type: "dawum-card", name: TEXTE[de ? "de" : "en"].name, description: TEXTE[de ? "de" : "en"].beschreibung,
    preview: true, documentationURL: "https://github.com/rony-x2/DAWUM-API-Home-Assistant" });
  console.info(`%c DAWUM-KARTE %c ${VERSION} `, "background:#6e78b4;color:#fff;font-weight:600", "");
}
