"""Einrichtung über die Oberfläche."""

from __future__ import annotations

from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.dawum.const import DOMAIN
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from .conftest import daten_bereitstellen


async def test_einrichten(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    daten_bereitstellen(aioclient_mock, "umfragen.json")
    ergebnis = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert ergebnis["type"] is FlowResultType.FORM
    eingabe = {"parlamente": [], "parteien": ["spd"], "trend_tage": 14, "intervall": 60}
    ergebnis = await hass.config_entries.flow.async_configure(ergebnis["flow_id"], eingabe)
    assert ergebnis["errors"] == {"parlamente": "kein_parlament"}
    eingabe = {
        "parlamente": ["bayern", "bundestag"],
        "parteien": ["spd", "cdu_csu"],
        "trend_tage": 21.0,
        "intervall": 60,
    }
    ergebnis = await hass.config_entries.flow.async_configure(ergebnis["flow_id"], eingabe)
    assert ergebnis["type"] is FlowResultType.CREATE_ENTRY
    assert ergebnis["options"] == {
        "parlamente": ["bundestag", "bayern"],
        "parteien": ["cdu_csu", "spd"],
        "trend_tage": 21,
        "intervall": 60,
    }
    await hass.async_block_till_done()
