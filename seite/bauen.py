#!/usr/bin/env python3
"""
bauen.py – baut die Projektseite „DAWUM-Wahlumfragen für Home Assistant“ nach seite/dist/.

  python3 seite/bauen.py                Seite, Zeichen und Vorschaubild schreiben
  python3 seite/bauen.py --ohne-bilder  nur die Seite

Die Vorführung zeigt die echte Karte aus custom_components/dawum/frontend mit den aktuellen Daten von DAWUM:
im Browser über umfragen.php (Zwischenspeicher auf dem Server), ersatzweise mit dem Stand beim Bauen
(umfragen-stand.json). Die Werte rechnet seite.js genau wie die Integration (auswertung.py).
umfragen.php braucht PHP 8.6 auf dem Webserver; die Integration selbst braucht kein PHP.
"""

import asyncio
from datetime import date
import hashlib
import html
import json
from pathlib import Path
import re
import shutil
import sys
import urllib.parse
import urllib.request

from beispiele import BEISPIELE, IDEEN

HIER = Path(__file__).resolve().parent
WURZEL = HIER.parent
ZIEL = HIER / "dist"
SEITE = "https://poc.deutschkaemer.info/dawum-home-assistant/"
GITHUB = "https://github.com/rony-x2/DAWUM-API-Home-Assistant"
KOMPONENTE = WURZEL / "custom_components" / "dawum"
KARTE = KOMPONENTE / "frontend" / "dawum-card.js"
API = "https://api.dawum.de/newest_surveys.json"
V_CSS, V_JS = 1, 2
BESCHREIBUNG = (
    "Wahlumfragen aus der DAWUM-Datenbank in Home Assistant: jüngste Umfrage und 14-Tage-Trend je Parlament "
    "und Partei als Sensoren, mit Balkenkarte fürs Dashboard und Ereignis bei jeder neuen Umfrage."
)
BEFEHL_ZEILEN = (
    "cd /config && mkdir -p custom_components && \\\n"
    f"  curl -fsSL {GITHUB}/archive/refs/heads/main.tar.gz | \\\n"
    "  tar xz --strip-components=2 -C custom_components \\\n"
    "  DAWUM-API-Home-Assistant-main/custom_components/dawum && \\\n"
    "  ha core restart"
)
BEFEHL = re.sub(r"\s*\\\n\s*", " ", BEFEHL_ZEILEN)

FARBE, LINIE = "#6e78b4", "#ffffff"
GLYPHE = '<path d="M5.5 18.5h13"/><path d="M8.5 15.5V11.5M12 15.5V7M15.5 15.5V9.5" stroke-width="2.6"/>'

IKONEN = {
    "menue": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "schliessen": '<path d="M6 6l12 12M18 6L6 18"/>',
    "code": '<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M13.5 4.5l-3 15"/>',
    "haken": '<circle cx="12" cy="12" r="9"/><path d="M8 12.4l2.8 2.8L16.2 9.6"/>',
    "karte": '<rect x="3.5" y="4" width="17" height="16" rx="2.5"/><path d="M7 8.5h10M7 12h10M7 15.5h6"/>',
    "blitz": '<path d="M13 3L5.5 13.5H11L10 21l7.5-10.5H12z"/>',
    "glocke": '<path d="M6.5 16.5V11a5.5 5.5 0 0 1 11 0v5.5l1.5 1.5H5z"/><path d="M10 20.5a2.2 2.2 0 0 0 4 0"/>',
    "rss": '<path d="M5 11a8 8 0 0 1 8 8M5 5a14 14 0 0 1 14 14"/><circle cx="6" cy="18" r="1.4"/>',
    "regler": '<path d="M5 7h9M18 7h1M5 17h3M12 17h7"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>',
    "datei": '<path d="M7 3.5h7l4 4v13H7z"/><path d="M14 3.5v4h4M9.5 12h6M9.5 15.5h6"/>',
    "zaehler": '<path d="M4 17V7M8 17V7M12 17V7M16 17V7"/><path d="M3 12h18"/>',
    "lupe": '<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5.5 5.5"/>',
    "lautsprecher": '<path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z"/><path d="M15.5 9a4 4 0 0 1 0 6M18 6.5a7.5 7.5 0 0 1 0 11"/>',
    "paket": '<path d="M12 3.5l8 4.5v8l-8 4.5-8-4.5V8z"/><path d="M4 8l8 4.5L20 8M12 12.5v8.5"/>',
    "konsole": '<rect x="3" y="4.5" width="18" height="15" rx="2"/><path d="M7 9.5l3 2.5-3 2.5M12.5 15h4.5"/>',
    "pfeil": '<path d="M7 17L17 7M9 7h8v8"/>',
    "schwelle": '<path d="M3.5 13.5h17" stroke-dasharray="2 2.4"/><path d="M6 19V11M10 19V8M14 19V15M18 19V6"/>',
    "sprung": '<path d="M4 17l5-5 3.5 3.5L20 7.5"/><path d="M15 7.5h5v5"/>',
    "kalender": '<rect x="4" y="5.5" width="16" height="14.5" rx="2"/><path d="M4 10h16M8.5 3.5v4M15.5 3.5v4"/>',
    "bildschirm": '<rect x="3.5" y="5" width="17" height="11.5" rx="1.5"/><path d="M9 20h6M12 16.5V20"/>',
    "balken": '<path d="M4.5 19.5h15"/><path d="M7.5 17V11M12 17V6M16.5 17V9" stroke-width="2.2"/>',
    "parlament": '<path d="M4 9.5L12 5l8 4.5"/><path d="M5.5 10v7M9.5 10v7M14.5 10v7M18.5 10v7M3.5 19.5h17"/>',
    "mikrofon": '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21"/>',
}

h = lambda s: html.escape(str(s), quote=True)  # noqa: E731


def ikon(name: str, klasse: str = "ikon") -> str:
    return (
        f'<svg class="{klasse}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{IKONEN[name]}</svg>'
    )


def zeichen(klasse: str = "projektzeichen kachelzeichen", eckig: bool = False) -> str:
    """Projektzeichen: drei Balken auf neutralem Schieferblau (keine Parteifarbe, kein Logo von DAWUM)."""
    return (
        f'<svg class="{klasse}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
        f'<rect width="24" height="24" rx="{0 if eckig else 5.5}" fill="{FARBE}"/>'
        f'<g fill="none" stroke="{LINIE}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'
        f"{GLYPHE}</g></svg>"
    )


def code(text: str) -> str:
    """Für <pre>: maskiert, geschweifte Klammern als Zeichenreferenz (die Vorlage nutzt {{…}})."""
    return h(text.rstrip("\n")).replace("{", "&#123;").replace("}", "&#125;")


def beispiele_html() -> str:
    return "\n".join(
        f"""        <article class="kachel code-kachel beispiel">
          <h3 class="mit-logo">{ikon(name, "ikon logo")}{h(titel)}</h3>
          <p class="unter">{h(text)}</p>
          <pre class="code">{code(yaml)}</pre>
        </article>"""
        for name, titel, text, yaml in BEISPIELE
    )


def ideen_html() -> str:
    return "\n".join(
        f"""        <article class="kachel idee">
          <h3 class="mit-logo">{ikon(name, "ikon logo")}{h(titel)}</h3>
          <p>{h(text)}</p>
        </article>"""
        for name, titel, text in IDEEN
    )


def slugs_html(art: str) -> str:
    """Parlamente oder Parteien mit ihrem Slug in den Entitäts-IDs, gelesen aus const.py."""
    quelle = (KOMPONENTE / "const.py").read_text(encoding="utf-8")
    if art == "parlamente":
        eintraege = re.findall(r'Parlament\("\d+", "([^"]+)", "[^"]+", "([^"]+)"\)', quelle)
        anzahl = 17
    else:
        eintraege = re.findall(r'Partei\("([^"]+)", "[^"]+", "([^"]+)"', quelle)
        anzahl = 7
    assert len(eintraege) == anzahl, eintraege
    return "".join(f"<li>{h(n)} <code>{h(slug)}</code></li>" for n, slug in eintraege)


def import_link(datei: str) -> str:
    quelle = f"{GITHUB}/blob/main/custom_components/dawum/blueprints/{datei}"
    return "https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=" + urllib.parse.quote(
        quelle, safe=""
    )


def stand_holen() -> None:
    """Stand beim Bauen als Ersatz, falls umfragen.php nicht antwortet (etwa beim lokalen Prüfen)."""
    try:
        anfrage = urllib.request.Request(API, headers={"User-Agent": "poc.deutschkaemer.info (Projektseite DAWUM)"})
        with urllib.request.urlopen(anfrage, timeout=20) as antwort:
            roh = antwort.read()
        assert isinstance(json.loads(roh).get("Surveys"), dict)
        (ZIEL / "umfragen-stand.json").write_bytes(roh)
    except Exception as fehler:
        print("Stand nicht geholt:", fehler)


def schema() -> str:
    person = {
        "@type": "Person",
        "@id": "https://deutschkaemer.info/#person",
        "name": "Dennis Deutschkämer",
        "url": "https://deutschkaemer.info",
    }
    daten = {
        "@type": "Dataset",
        "@id": "https://dawum.de/#datenbank",
        "name": "DAWUM – Darstellung und Auswertung von Wahlumfragen",
        "url": "https://dawum.de/",
        "license": "https://opendatacommons.org/licenses/odbl/1-0/",
        "creator": {"@type": "Person", "name": "Philipp Guttmann"},
    }
    software = {
        "@type": "SoftwareApplication",
        "@id": SEITE + "#paket",
        "name": "DAWUM-Wahlumfragen für Home Assistant",
        "description": BESCHREIBUNG,
        "applicationCategory": "UtilitiesApplication",
        "operatingSystem": "Home Assistant",
        "isAccessibleForFree": True,
        "inLanguage": ["de", "en"],
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
        "softwareVersion": "6.0.0",
        "downloadUrl": GITHUB,
        "license": "https://opensource.org/license/mit",
        "author": {"@id": person["@id"]},
        "about": {"@id": daten["@id"]},
    }
    quelltext = {
        "@type": "SoftwareSourceCode",
        "@id": SEITE + "#quelltext",
        "name": "DAWUM-API-Home-Assistant",
        "codeRepository": GITHUB,
        "programmingLanguage": ["Python", "JavaScript"],
        "license": "https://opensource.org/license/mit",
        "author": {"@id": person["@id"]},
        "targetProduct": {"@id": software["@id"]},
    }
    seite = {
        "@type": "WebPage",
        "@id": SEITE + "#seite",
        "url": SEITE,
        "name": "DAWUM-Wahlumfragen für Home Assistant",
        "description": BESCHREIBUNG,
        "inLanguage": "de",
        "dateModified": date.today().isoformat(),
        "isPartOf": {
            "@type": "WebSite",
            "@id": "https://poc.deutschkaemer.info/#website",
            "name": "Proof of Concepts – Dennis Deutschkämer",
            "url": "https://poc.deutschkaemer.info/",
            "author": {"@id": person["@id"]},
        },
        "about": {"@id": daten["@id"]},
        "mainEntity": {"@id": software["@id"]},
        "author": {"@id": person["@id"]},
        "primaryImageOfPage": SEITE + "og.png",
        "breadcrumb": {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": 1,
                    "name": "Proof of Concepts",
                    "item": "https://poc.deutschkaemer.info/",
                },
                {"@type": "ListItem", "position": 2, "name": "DAWUM-Wahlumfragen für Home Assistant", "item": SEITE},
            ],
        },
    }
    graph = {"@context": "https://schema.org", "@graph": [seite, software, quelltext, daten, person]}
    return (
        '  <script type="application/ld+json">\n'
        + json.dumps(graph, ensure_ascii=False, indent=1).replace("</", "<\\/")
        + "\n  </script>"
    )


def vorschau_html() -> str:
    """Vorschaubild ohne echte Werte und ohne Parteinamen: neutrale Balken."""
    balken = "".join(
        f'<div class="z"><i></i><span><b style="width:{w}%"></b></span></div>' for w in (78, 52, 64, 30, 44, 22, 36)
    )
    return f"""<html><head><style>
body {{ margin:0; width:1200px; height:630px; background:#0f1115; color:#e8eaf0; font-family: system-ui, sans-serif;
  display:grid; grid-template-columns: 1fr 1fr; align-items:center; gap:56px; padding:0 72px; box-sizing:border-box; }}
.k {{ font-size:22px; letter-spacing:.12em; text-transform:uppercase; color:#9aa3d8; margin:0 0 18px; }}
h1 {{ font-size:60px; line-height:1.05; margin:0 0 22px; }}
p {{ font-size:26px; line-height:1.4; color:#aab0bd; margin:0; }}
.karte {{ background:#1a1d24; border:1px solid #2a2f3a; border-radius:20px; padding:26px 28px; display:grid; gap:16px; }}
.schalter {{ display:flex; gap:8px; margin-bottom:6px; }} .schalter i {{ width:96px; height:30px; border-radius:15px; border:1px solid #2a2f3a; }}
.schalter i:first-child {{ background:#6e78b4; border-color:#6e78b4; }}
.z {{ display:grid; grid-template-columns: 70px 1fr; gap:16px; align-items:center; }}
.z i {{ height:12px; border-radius:6px; background:#2f3440; }}
.z span {{ height:20px; border-radius:5px; background:#232733; overflow:hidden; }}
.z b {{ display:block; height:100%; background:linear-gradient(90deg,#6e78b4,#9aa3d8); border-radius:5px; }}
.zeichen svg {{ width:88px; height:88px; margin-bottom:22px; }}
</style></head><body>
<div><div class="zeichen">{zeichen("")}</div><p class="k">Proof of Concept · Home Assistant</p>
<h1>DAWUM-Wahlumfragen für Home Assistant</h1><p>Umfrage und Trend je Parlament und Partei, als Sensoren und als Karte.</p></div>
<div class="karte"><div class="schalter"><i></i><i></i></div>{balken}</div>
</body></html>"""


async def bilder() -> None:
    from playwright.async_api import async_playwright

    (ZIEL / "favicon.svg").write_text(zeichen("").replace(' class=""', ' xmlns="http://www.w3.org/2000/svg"') + "\n")
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, px, eckig in (
            ("favicon-32.png", 32, False),
            ("icon-192.png", 192, False),
            ("icon-512.png", 512, False),
            ("apple-touch-icon.png", 180, True),
        ):
            pg = await b.new_page(viewport={"width": px, "height": px})
            svg = zeichen("", eckig).replace("<svg ", f'<svg width="{px}" height="{px}" ', 1)
            await pg.set_content(f'<html><body style="margin:0;background:transparent">{svg}</body></html>')
            await pg.screenshot(path=str(ZIEL / name), omit_background=True)
            await pg.close()
        pg = await b.new_page(viewport={"width": 1200, "height": 630})
        await pg.set_content(vorschau_html())
        await pg.screenshot(path=str(ZIEL / "og.png"))
        await b.close()


def main() -> None:
    ZIEL.mkdir(exist_ok=True)
    ersetzen = {
        "SEITE": SEITE,
        "GITHUB": GITHUB,
        "BESCHREIBUNG": h(BESCHREIBUNG),
        "SCHEMA": schema(),
        "BEFEHL": h(BEFEHL),
        "BEFEHL_ZEILEN": h(BEFEHL_ZEILEN),
        "ZEICHEN": zeichen(),
        "IMPORT_UMFRAGE": h(import_link("neue_umfrage.yaml")),
        "V_KARTE": hashlib.sha256(KARTE.read_bytes()).hexdigest()[:10],
        "PARLAMENTE": slugs_html("parlamente"),
        "PARTEIEN": slugs_html("parteien"),
        "BEISPIELE": beispiele_html(),
        "IDEEN": ideen_html(),
        "V_CSS": str(V_CSS),
        "V_JS": str(V_JS),
    }
    text = (HIER / "vorlage.html").read_text(encoding="utf-8")
    for k, v in ersetzen.items():
        text = text.replace("{{" + k + "}}", v)
    text = re.sub(r"\{\{ikon:([^:}]+)(?::([^}]+))?\}\}", lambda m: ikon(m[1], m[2] or "ikon"), text)
    assert "{{" not in text, re.findall(r"\{\{[^}]*\}\}", text)
    assert "—" not in text, "Geviertstrich gefunden"
    (ZIEL / "index.html").write_text(text, encoding="utf-8")
    for datei in ("seite.css", "seite.js", "umfragen.php"):
        shutil.copyfile(HIER / datei, ZIEL / datei)
    shutil.copyfile(KARTE, ZIEL / "dawum-card.js")
    stand_holen()
    if "--ohne-bilder" not in sys.argv:
        asyncio.run(bilder())
    print("geschrieben:", ZIEL)


if __name__ == "__main__":
    main()
