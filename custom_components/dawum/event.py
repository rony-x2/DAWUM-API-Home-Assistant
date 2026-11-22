"""Event-Entitäten: lösen bei jeder neuen Umfrage zu einem Parlament aus."""

from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import Parlament
from .coordinator import DawumConfigEntry, DawumKoordinator, ereignis_daten
from .entity import DawumEntitaet

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: DawumConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    koordinator = entry.runtime_data
    async_add_entities(NeueUmfrage(koordinator, p) for p in koordinator.parlamente)


class NeueUmfrage(DawumEntitaet, EventEntity):
    """Löst je neuer Umfrage einmal aus; Institut, Datum und Ergebnisse stehen in den Attributen."""

    _attr_has_entity_name = True
    _attr_translation_key = "neue_umfrage"
    _attr_event_types = ["umfrage"]  # noqa: RUF012

    def __init__(self, koordinator: DawumKoordinator, parlament: Parlament) -> None:
        super().__init__(koordinator, parlament)
        self._attr_unique_id = f"{koordinator.config_entry.entry_id}_{parlament.uid}_neue_umfrage"
        self.entity_id = f"event.dawum_{parlament.slug}_neue_umfrage"

    @callback
    def _handle_coordinator_update(self) -> None:
        for umfrage in self.coordinator.neu.get(self.parlament.id, []):
            self._trigger_event("umfrage", ereignis_daten(self.parlament, umfrage, self.coordinator.parteien))
            self.async_write_ha_state()
        self.async_write_ha_state()
