"""Konstanten der Integration DAWUM."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

DOMAIN: Final = "dawum"
NAME: Final = "DAWUM"
API_URL: Final = "https://api.dawum.de/newest_surveys.json"
QUELLE: Final = "Daten: DAWUM (dawum.de), Lizenz ODC-ODbL"

CONF_PARLAMENTE: Final = "parlamente"
CONF_PARTEIEN: Final = "parteien"
CONF_TREND_TAGE: Final = "trend_tage"
CONF_INTERVALL: Final = "intervall"

STANDARD_TREND_TAGE: Final = 14
STANDARD_INTERVALL: Final = 60  # Minuten, wie im früheren YAML-Paket
MIN_INTERVALL: Final = 30
MAX_INTERVALL: Final = 720

EREIGNIS: Final = "dawum_neue_umfrage"
GEMERKT_MAX: Final = 1000
KARTE_URL: Final = "/dawum_static/dawum-card.js"


@dataclass(frozen=True, slots=True)
class Parlament:
    id: str  # Parliament_ID bei DAWUM
    name: str
    uid: str  # Teil der unique_id (wie im früheren Paket)
    slug: str  # Teil der Entitäts-ID (wie Home Assistant sie aus dem Namen des Pakets gebildet hat)


@dataclass(frozen=True, slots=True)
class Partei:
    name: str
    uid: str
    slug: str
    icon: str
    kuerzel: tuple[str, ...]  # DAWUM-Kürzel; mehrere werden je Umfrage addiert (z. B. CDU + CSU)
    farbe: str


PARLAMENTE: Final[tuple[Parlament, ...]] = (
    Parlament("0", "Bundestag", "bundestag", "bundestag"),
    Parlament("1", "Baden-Württemberg", "baden_wuerttemberg", "baden_wurttemberg"),
    Parlament("2", "Bayern", "bayern", "bayern"),
    Parlament("3", "Berlin", "berlin", "berlin"),
    Parlament("4", "Brandenburg", "brandenburg", "brandenburg"),
    Parlament("5", "Bremen", "bremen", "bremen"),
    Parlament("6", "Hamburg", "hamburg", "hamburg"),
    Parlament("7", "Hessen", "hessen", "hessen"),
    Parlament("8", "Mecklenburg-Vorpommern", "mecklenburg_vorpommern", "mecklenburg_vorpommern"),
    Parlament("9", "Niedersachsen", "niedersachsen", "niedersachsen"),
    Parlament("10", "Nordrhein-Westfalen", "nordrhein_westfalen", "nordrhein_westfalen"),
    Parlament("11", "Rheinland-Pfalz", "rheinland_pfalz", "rheinland_pfalz"),
    Parlament("12", "Saarland", "saarland", "saarland"),
    Parlament("13", "Sachsen", "sachsen", "sachsen"),
    Parlament("14", "Sachsen-Anhalt", "sachsen_anhalt", "sachsen_anhalt"),
    Parlament("15", "Schleswig-Holstein", "schleswig_holstein", "schleswig_holstein"),
    Parlament("16", "Thüringen", "thueringen", "thuringen"),
)

# Reihenfolge und Farben wie in lovelace/examples.yaml
PARTEIEN: Final[tuple[Partei, ...]] = (
    Partei("CDU/CSU", "cdu_csu", "cdu_csu", "mdi:alpha-c-circle", ("CDU/CSU", "CDU", "CSU"), "#555555"),
    Partei("SPD", "spd", "spd", "mdi:alpha-s-circle", ("SPD",), "#E3000F"),
    Partei("Grüne", "gruene", "grune", "mdi:leaf", ("Grüne", "GRÜNE", "Grune"), "#1AA037"),
    Partei("FDP", "fdp", "fdp", "mdi:alpha-f-circle", ("FDP",), "#FFEF00"),
    Partei("AfD", "afd", "afd", "mdi:alpha-a-circle", ("AfD",), "#0489DB"),
    Partei("Linke", "linke", "linke", "mdi:alpha-l-circle", ("Linke", "LINKE", "PDS"), "#BE3075"),
    Partei("BSW", "bsw", "bsw", "mdi:alpha-b-circle", ("BSW",), "#792351"),
)

PARLAMENT_NACH_ID: Final = {p.id: p for p in PARLAMENTE}
PARLAMENT_NACH_UID: Final = {p.uid: p for p in PARLAMENTE}
PARTEI_NACH_UID: Final = {p.uid: p for p in PARTEIEN}
STANDARD_PARLAMENTE: Final = [p.uid for p in PARLAMENTE]
STANDARD_PARTEIEN: Final = [p.uid for p in PARTEIEN]
