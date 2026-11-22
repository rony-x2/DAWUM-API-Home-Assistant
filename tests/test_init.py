"""Einrichtung, Entitäten, Übernahme vom YAML-Paket, Ereignisse."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_capture_events, async_fire_time_changed
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.dawum.const import DOMAIN, EREIGNIS
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, issue_registry as ir

from .conftest import JETZT, daten_bereitstellen


@pytest.mark.freeze_time(JETZT)
async def test_entitaeten_wie_im_paket(
    hass: HomeAssistant, eintrag: MockConfigEntry, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    daten_bereitstellen(aioclient_mock, "umfragen.json")
    ereignisse = async_capture_events(hass, EREIGNIS)
    assert await hass.config_entries.async_setup(eintrag.entry_id)
    await hass.async_block_till_done()
    assert eintrag.state is ConfigEntryState.LOADED

    trend = hass.states.get("sensor.trend_bundestag_spd")
    assert trend.state == "15.0"
    assert trend.attributes["friendly_name"] == "DAWUM Bundestag Trend SPD"
    assert trend.attributes["unit_of_measurement"] == "%"
    assert trend.attributes["state_class"] == "measurement"
    assert trend.attributes["umfragen"] == 2
    umfrage = hass.states.get("sensor.umfrage_bundestag_cdu_csu")
    assert umfrage.state == "30.0" and umfrage.attributes["institut"] == "Institut A"
    assert hass.states.get("sensor.umfrage_bayern_bsw").state == "unavailable"
    assert hass.states.get("sensor.trend_bundestag_grune") is None  # Partei nicht gewählt
    assert hass.states.get("event.dawum_bundestag_neue_umfrage").state == "unknown"
    assert ereignisse == []

    daten_bereitstellen(aioclient_mock, "umfragen_neu.json")
    freezer.tick(timedelta(minutes=61))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(ereignisse) == 1
    assert ereignisse[0].data["parlament"] == "Bundestag"
    assert ereignisse[0].data["institut"] == "Institut C" and ereignisse[0].data["befragte"] == 2001
    assert ereignisse[0].data["text"].startswith("CDU/CSU 28 · SPD 15")
    assert hass.states.get("event.dawum_bundestag_neue_umfrage").attributes["event_type"] == "umfrage"
    assert hass.states.get("sensor.umfrage_bundestag_spd").state == "15.0"


@pytest.mark.freeze_time(JETZT)
async def test_uebernimmt_ids_vom_paket(
    hass: HomeAssistant, eintrag: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    register = er.async_get(hass)
    alt = register.async_get_or_create(
        "sensor", "rest", "dawum_trend_bundestag_spd", suggested_object_id="trend_bundestag_spd"
    )
    assert alt.entity_id == "sensor.trend_bundestag_spd"
    daten_bereitstellen(aioclient_mock, "umfragen.json")
    assert await hass.config_entries.async_setup(eintrag.entry_id)
    await hass.async_block_till_done()
    neu = register.async_get("sensor.trend_bundestag_spd")
    assert neu.platform == DOMAIN
    assert register.async_get_entity_id("sensor", "rest", "dawum_trend_bundestag_spd") is None
    assert ir.async_get(hass).async_get_issue(DOMAIN, "yaml_paket_aktiv") is None


@pytest.mark.freeze_time(JETZT)
async def test_paket_noch_aktiv(
    hass: HomeAssistant, eintrag: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    register = er.async_get(hass)
    register.async_get_or_create("sensor", "rest", "dawum_bundestag_spd", suggested_object_id="umfrage_bundestag_spd")
    hass.states.async_set("sensor.umfrage_bundestag_spd", "14")  # läuft noch
    daten_bereitstellen(aioclient_mock, "umfragen.json")
    assert await hass.config_entries.async_setup(eintrag.entry_id)
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, "yaml_paket_aktiv") is not None
    assert register.async_get_entity_id("sensor", "rest", "dawum_bundestag_spd") == "sensor.umfrage_bundestag_spd"


async def test_abruf_scheitert(
    hass: HomeAssistant, eintrag: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    from custom_components.dawum.const import API_URL

    aioclient_mock.get(API_URL, status=500)
    await hass.config_entries.async_setup(eintrag.entry_id)
    assert eintrag.state is ConfigEntryState.SETUP_RETRY
