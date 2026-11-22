"""Gemeinsame Grundlage der Entitäten: ein Gerät je Parlament."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .auswertung import ParlamentStand
from .const import DOMAIN, NAME, QUELLE, Parlament
from .coordinator import DawumKoordinator


def geraet(eintrag_id: str, parlament: Parlament) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, f"{eintrag_id}_{parlament.uid}")},
        name=f"{NAME} {parlament.name}",
        manufacturer="DAWUM (dawum.de)",
        model="Wahlumfragen",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://dawum.de/",
    )


class DawumEntitaet(CoordinatorEntity[DawumKoordinator]):
    """Entität eines Parlaments."""

    _attr_attribution = QUELLE

    def __init__(self, koordinator: DawumKoordinator, parlament: Parlament) -> None:
        super().__init__(koordinator)
        self.parlament = parlament
        self._attr_device_info = geraet(koordinator.config_entry.entry_id, parlament)

    @property
    def stand(self) -> ParlamentStand | None:
        return (self.coordinator.data or {}).get(self.parlament.id)
