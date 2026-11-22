"""Einrichtung über die Oberfläche: Parlamente, Parteien, Trend-Zeitraum und Abrufabstand."""

from __future__ import annotations

from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlowWithReload
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import (
    API_URL,
    CONF_INTERVALL,
    CONF_PARLAMENTE,
    CONF_PARTEIEN,
    CONF_TREND_TAGE,
    DOMAIN,
    MAX_INTERVALL,
    MIN_INTERVALL,
    NAME,
    PARLAMENTE,
    PARTEIEN,
    STANDARD_INTERVALL,
    STANDARD_PARLAMENTE,
    STANDARD_PARTEIEN,
    STANDARD_TREND_TAGE,
)


def _schema(werte: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_PARLAMENTE, default=werte.get(CONF_PARLAMENTE, STANDARD_PARLAMENTE)): SelectSelector(
                SelectSelectorConfig(
                    options=[SelectOptionDict(value=p.uid, label=p.name) for p in PARLAMENTE],
                    multiple=True,
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(CONF_PARTEIEN, default=werte.get(CONF_PARTEIEN, STANDARD_PARTEIEN)): SelectSelector(
                SelectSelectorConfig(
                    options=[SelectOptionDict(value=p.uid, label=p.name) for p in PARTEIEN],
                    multiple=True,
                    mode=SelectSelectorMode.LIST,
                )
            ),
            vol.Required(CONF_TREND_TAGE, default=werte.get(CONF_TREND_TAGE, STANDARD_TREND_TAGE)): NumberSelector(
                NumberSelectorConfig(min=3, max=60, step=1, mode=NumberSelectorMode.BOX, unit_of_measurement="d")
            ),
            vol.Required(CONF_INTERVALL, default=werte.get(CONF_INTERVALL, STANDARD_INTERVALL)): NumberSelector(
                NumberSelectorConfig(
                    min=MIN_INTERVALL, max=MAX_INTERVALL, step=1, mode=NumberSelectorMode.BOX, unit_of_measurement="min"
                )
            ),
        }
    )


def _bereinigt(eingabe: dict[str, Any]) -> dict[str, Any]:
    return {
        CONF_PARLAMENTE: [p.uid for p in PARLAMENTE if p.uid in eingabe[CONF_PARLAMENTE]],
        CONF_PARTEIEN: [p.uid for p in PARTEIEN if p.uid in eingabe[CONF_PARTEIEN]],
        CONF_TREND_TAGE: int(eingabe[CONF_TREND_TAGE]),
        CONF_INTERVALL: int(eingabe[CONF_INTERVALL]),
    }


def _pruefen(werte: dict[str, Any]) -> dict[str, str]:
    fehler = {}
    if not werte[CONF_PARLAMENTE]:
        fehler[CONF_PARLAMENTE] = "kein_parlament"
    if not werte[CONF_PARTEIEN]:
        fehler[CONF_PARTEIEN] = "keine_partei"
    return fehler


class DawumConfigFlow(ConfigFlow, domain=DOMAIN):
    """Einrichtung von DAWUM."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        fehler: dict[str, str] = {}
        if user_input is not None:
            werte = _bereinigt(user_input)
            fehler = _pruefen(werte) or await self._erreichbar()
            if not fehler:
                return self.async_create_entry(title=NAME, data={}, options=werte)
        return self.async_show_form(
            step_id="user",
            data_schema=_schema(user_input or {}),
            errors=fehler,
            description_placeholders={"seite": "https://dawum.de"},
        )

    async def _erreichbar(self) -> dict[str, str]:
        try:
            async with async_get_clientsession(self.hass).get(API_URL, timeout=aiohttp.ClientTimeout(total=20)) as a:
                a.raise_for_status()
                daten = await a.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError):
            return {"base": "nicht_erreichbar"}
        return {} if isinstance(daten, dict) and "Surveys" in daten else {"base": "ungueltig"}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> DawumOptionsFlow:
        return DawumOptionsFlow()


class DawumOptionsFlow(OptionsFlowWithReload):
    """Auswahl nachträglich ändern."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        fehler: dict[str, str] = {}
        if user_input is not None:
            werte = _bereinigt(user_input)
            fehler = _pruefen(werte)
            if not fehler:
                return self.async_create_entry(data=werte)
        return self.async_show_form(
            step_id="init",
            data_schema=_schema(user_input or {**self.config_entry.data, **self.config_entry.options}),
            errors=fehler,
        )
