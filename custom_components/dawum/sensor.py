"""Sensoren je Parlament und Partei: neueste Umfrage und Trend (gleiche Entitäts-IDs wie das frühere YAML-Paket)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import Parlament, Partei
from .coordinator import DawumConfigEntry, DawumKoordinator
from .entity import DawumEntitaet
from .uebernahme import alte_eintraege_freigeben

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: DawumConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    koordinator = entry.runtime_data
    alte_eintraege_freigeben(hass, koordinator)
    entitaeten: list[SensorEntity] = []
    for parlament in koordinator.parlamente:
        for partei in koordinator.parteien:
            entitaeten.append(UmfrageSensor(koordinator, parlament, partei))
            entitaeten.append(TrendSensor(koordinator, parlament, partei))
    async_add_entities(entitaeten)


class _ParteiSensor(DawumEntitaet, SensorEntity):
    _attr_has_entity_name = True
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1
    art = ""

    def __init__(self, koordinator: DawumKoordinator, parlament: Parlament, partei: Partei) -> None:
        super().__init__(koordinator, parlament)
        self.partei = partei
        # unique_id und Entitäts-ID wie im früheren Paket (sensor.trend_bundestag_spd); angezeigt wird
        # „DAWUM Bundestag Trend SPD“ (Gerät + Name)
        self._attr_name = f"{self.art.capitalize()} {partei.name}"
        self._attr_icon = partei.icon
        mitte = "trend_" if self.art == "trend" else ""
        self._attr_unique_id = f"dawum_{mitte}{parlament.uid}_{partei.uid}"
        self.entity_id = f"sensor.{self.art}_{parlament.slug}_{partei.slug}"

    @property
    def available(self) -> bool:
        return super().available and self.native_value is not None


class UmfrageSensor(_ParteiSensor):
    """Wert der jüngsten Umfrage im Parlament."""

    art = "umfrage"

    @property
    def native_value(self) -> float | None:
        stand = self.stand
        return stand.werte.get(self.partei.uid) if stand else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        stand = self.stand
        if not stand or not stand.neueste:
            return None
        return {"parlament": self.parlament.name, "partei": self.partei.name, **stand.neueste.als_dict()}


class TrendSensor(_ParteiSensor):
    """Mittelwert aller Umfragen der letzten Tage."""

    art = "trend"

    @property
    def native_value(self) -> float | None:
        stand = self.stand
        trend = stand.trends.get(self.partei.uid) if stand else None
        return trend.wert if trend else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        stand = self.stand
        trend = stand.trends.get(self.partei.uid) if stand else None
        if not trend:
            return None
        return {
            "parlament": self.parlament.name,
            "partei": self.partei.name,
            "umfragen": trend.umfragen,
            "seit": stand.seit,
            "tage": self.coordinator.trend_tage,
        }
