"""DAWUM: Wahlumfragen aus der freien DAWUM-Datenbank in Home Assistant."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path
import shutil

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN, KARTE_URL
from .coordinator import SPEICHER_VERSION, DawumConfigEntry, DawumKoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.EVENT]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
HIER = Path(__file__).parent


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Dashboard-Karte bereitstellen und Automations-Vorlagen ablegen."""
    await _karte_anmelden(hass)
    await hass.async_add_executor_job(_vorlagen_ablegen, Path(hass.config.path("blueprints", "automation", DOMAIN)))
    return True


async def _karte_anmelden(hass: HomeAssistant) -> None:
    if hass.http is None or "frontend" not in hass.config.components:  # etwa in Tests
        return
    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    ordner = KARTE_URL.rsplit("/", 1)[0]
    await hass.http.async_register_static_paths([StaticPathConfig(ordner, str(HIER / "frontend"), True)])
    inhalt = await hass.async_add_executor_job((HIER / "frontend" / "dawum-card.js").read_bytes)
    add_extra_js_url(hass, f"{KARTE_URL}?v={hashlib.sha256(inhalt).hexdigest()[:10]}")


def _vorlagen_ablegen(ziel: Path) -> None:
    try:
        ziel.mkdir(parents=True, exist_ok=True)
        for quelle in sorted((HIER / "blueprints").glob("*.yaml")):
            datei = ziel / quelle.name
            if not datei.exists():
                shutil.copyfile(quelle, datei)
    except OSError as err:
        _LOGGER.warning("Automations-Vorlagen konnten nicht abgelegt werden: %s", err)


async def async_setup_entry(hass: HomeAssistant, entry: DawumConfigEntry) -> bool:
    koordinator = DawumKoordinator(hass, entry)
    await koordinator.async_config_entry_first_refresh()
    entry.runtime_data = koordinator
    _abgewaehlte_entfernen(hass, entry, koordinator)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


def _abgewaehlte_entfernen(hass: HomeAssistant, entry: DawumConfigEntry, koordinator: DawumKoordinator) -> None:
    geraete = dr.async_get(hass)
    gewaehlt = {p.uid for p in koordinator.parlamente}
    for geraet in dr.async_entries_for_config_entry(geraete, entry.entry_id):
        uids = {k.removeprefix(f"{entry.entry_id}_") for d, k in geraet.identifiers if d == DOMAIN}
        if uids and not uids & gewaehlt:
            geraete.async_update_device(geraet.id, remove_config_entry_id=entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: DawumConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: DawumConfigEntry) -> None:
    await Store(hass, SPEICHER_VERSION, f"{DOMAIN}.{entry.entry_id}").async_remove()
