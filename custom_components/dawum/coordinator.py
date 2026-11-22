"""Abruf der DAWUM-Daten und Erkennung neuer Umfragen."""

from __future__ import annotations

from datetime import timedelta
import logging

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .auswertung import DatenFehler, ParlamentStand, Umfrage, auswerten, ergebnis_text
from .const import (
    API_URL,
    CONF_INTERVALL,
    CONF_PARLAMENTE,
    CONF_PARTEIEN,
    CONF_TREND_TAGE,
    DOMAIN,
    EREIGNIS,
    GEMERKT_MAX,
    PARLAMENT_NACH_UID,
    PARTEI_NACH_UID,
    STANDARD_INTERVALL,
    STANDARD_PARLAMENTE,
    STANDARD_PARTEIEN,
    STANDARD_TREND_TAGE,
    Parlament,
    Partei,
)

_LOGGER = logging.getLogger(__name__)

ZEITLIMIT = aiohttp.ClientTimeout(total=30)
SPEICHER_VERSION = 1
# Ältere Umfragen gelten nie als neu (etwa wenn ein Institut eine alte Umfrage nachträgt)
NEU_TAGE = 3

type DawumConfigEntry = ConfigEntry[DawumKoordinator]


class DawumKoordinator(DataUpdateCoordinator[dict[str, ParlamentStand]]):
    """Ein Abruf für alle Parlamente."""

    config_entry: DawumConfigEntry

    def __init__(self, hass: HomeAssistant, entry: DawumConfigEntry) -> None:
        optionen = {**entry.data, **entry.options}
        self.parlamente: list[Parlament] = [
            PARLAMENT_NACH_UID[u] for u in optionen.get(CONF_PARLAMENTE, STANDARD_PARLAMENTE) if u in PARLAMENT_NACH_UID
        ]
        self.parteien: list[Partei] = [
            PARTEI_NACH_UID[u] for u in optionen.get(CONF_PARTEIEN, STANDARD_PARTEIEN) if u in PARTEI_NACH_UID
        ]
        self.trend_tage = int(optionen.get(CONF_TREND_TAGE, STANDARD_TREND_TAGE))
        self.neu: dict[str, list[Umfrage]] = {}
        self.datenbank: dict = {}
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(minutes=optionen.get(CONF_INTERVALL, STANDARD_INTERVALL)),
        )
        self._speicher: Store[dict[str, list[str]]] = Store(hass, SPEICHER_VERSION, f"{DOMAIN}.{entry.entry_id}")
        self._gemerkt: dict[str, list[str]] = {}

    async def _async_setup(self) -> None:
        self._gemerkt = await self._speicher.async_load() or {}

    async def _async_update_data(self) -> dict[str, ParlamentStand]:
        try:
            async with async_get_clientsession(self.hass).get(API_URL, timeout=ZEITLIMIT) as antwort:
                antwort.raise_for_status()
                daten = await antwort.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise UpdateFailed(translation_domain=DOMAIN, translation_key="abruf_fehlgeschlagen") from err
        heute = dt_util.now().date()
        try:
            stand = auswerten(daten, heute, self.trend_tage)
        except DatenFehler as err:
            raise UpdateFailed(translation_domain=DOMAIN, translation_key="abruf_fehlgeschlagen") from err
        self.datenbank = daten.get("Database") or {}
        self._neue_umfragen(stand, heute)
        return stand

    def _neue_umfragen(self, stand: dict[str, ParlamentStand], heute) -> None:
        # Nach einem Neustart nur Umfragen von heute melden, statt alles Verpasste auf einmal
        grenze = (heute - timedelta(days=NEU_TAGE if self.data is not None else 0)).isoformat()
        self.neu = {}
        geaendert = False
        for parlament in self.parlamente:
            umfragen = stand[parlament.id].umfragen
            ids = [u.id for u in umfragen]
            bekannt = self._gemerkt.get(parlament.uid)
            if bekannt is not None:
                bekannte = set(bekannt)
                neu = [u for u in umfragen if u.id not in bekannte and u.datum >= grenze]
                if neu:
                    self.neu[parlament.id] = list(reversed(neu))
            if bekannt is None or not set(ids) <= set(bekannt):
                aktuell = set(ids)
                self._gemerkt[parlament.uid] = (ids + [i for i in (bekannt or []) if i not in aktuell])[:GEMERKT_MAX]
                geaendert = True
        if geaendert:
            self._speicher.async_delay_save(lambda: self._gemerkt, 10)
        for parlament in self.parlamente:
            for umfrage in self.neu.get(parlament.id, []):
                self.hass.bus.async_fire(EREIGNIS, ereignis_daten(parlament, umfrage, self.parteien))


def ereignis_daten(parlament: Parlament, umfrage: Umfrage, parteien: list[Partei]) -> dict:
    return {
        "parlament": parlament.name,
        "parlament_id": parlament.uid,
        **umfrage.als_dict(),
        "ergebnisse": umfrage.ergebnisse,
        "text": ergebnis_text(umfrage, tuple(parteien)),
    }
