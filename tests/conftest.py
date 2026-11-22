"""Gemeinsame Hilfen für die Tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.dawum.const import API_URL, CONF_PARLAMENTE, CONF_PARTEIEN, DOMAIN
from homeassistant.core import HomeAssistant

FIXTURES = Path(__file__).parent / "fixtures"
JETZT = "2026-11-21 20:00:00+00:00"


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def daten_bereitstellen(aioclient_mock: AiohttpClientMocker, datei: str) -> None:
    aioclient_mock.clear_requests()
    aioclient_mock.get(API_URL, text=fixture(datei), headers={"Content-Type": "application/json"})


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
def eintrag(hass: HomeAssistant) -> MockConfigEntry:
    e = MockConfigEntry(
        domain=DOMAIN,
        title="DAWUM",
        data={},
        options={
            CONF_PARLAMENTE: ["bundestag", "bayern"],
            CONF_PARTEIEN: ["cdu_csu", "spd", "bsw"],
            "trend_tage": 14,
            "intervall": 60,
        },
    )
    e.add_to_hass(hass)
    return e
