"""Diagnosedaten (die Daten sind öffentlich)."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .coordinator import DawumConfigEntry


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: DawumConfigEntry) -> dict[str, Any]:
    koordinator = entry.runtime_data
    return {
        "optionen": dict(entry.options),
        "letzter_abruf_erfolgreich": koordinator.last_update_success,
        "datenbank": koordinator.datenbank,
        "parlamente": {
            p.name: {
                "umfragen": len(stand.umfragen),
                "neueste": stand.neueste.datum if stand.neueste else None,
            }
            for p in koordinator.parlamente
            if (stand := (koordinator.data or {}).get(p.id))
        },
    }
