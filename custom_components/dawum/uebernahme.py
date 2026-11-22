"""Umstieg vom YAML-Paket: dessen Registry-Einträge freigeben, damit die Entitäts-IDs (und damit die
Langzeitstatistiken) an die Integration übergehen.

Das Paket legte die Sensoren über die REST-Plattform mit unique_ids „dawum_…“ an. Ist das Paket entfernt,
bleiben diese Einträge als „nicht mehr bereitgestellt“ in der Registry und belegen die IDs. Sie werden nur
entfernt, wenn die Entität gerade nicht von der REST-Plattform bereitgestellt wird; läuft das Paket noch,
meldet eine Reparatur, dass es entfernt werden sollte.
"""

from __future__ import annotations

import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, issue_registry as ir

from .const import DOMAIN
from .coordinator import DawumKoordinator

_LOGGER = logging.getLogger(__name__)
PROBLEM = "yaml_paket_aktiv"


def alte_eintraege_freigeben(hass: HomeAssistant, koordinator: DawumKoordinator) -> None:
    register = er.async_get(hass)
    gesucht = {
        f"sensor.{art}_{parlament.slug}_{partei.slug}"
        for parlament in koordinator.parlamente
        for partei in koordinator.parteien
        for art in ("umfrage", "trend")
    }
    aktiv = 0
    for eintrag in list(register.entities.values()):
        if eintrag.platform != "rest" or not (eintrag.unique_id or "").startswith("dawum_"):
            continue
        if eintrag.entity_id not in gesucht:
            continue
        zustand = hass.states.get(eintrag.entity_id)
        if zustand is not None and not zustand.attributes.get("restored"):
            aktiv += 1
            continue
        register.async_remove(eintrag.entity_id)
    if aktiv:
        _LOGGER.warning(
            "Das YAML-Paket für DAWUM ist noch aktiv (%s Sensoren); bitte packages/dawum_umfragen.yaml entfernen", aktiv
        )
        ir.async_create_issue(
            hass,
            DOMAIN,
            PROBLEM,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=PROBLEM,
            translation_placeholders={"anzahl": str(aktiv)},
        )
    else:
        ir.async_delete_issue(hass, DOMAIN, PROBLEM)
